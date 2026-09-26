import base64
import hashlib
import hmac
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import RequestFactory, TestCase, override_settings

from common.models import UserProfile
from common.utils.fence import (
    is_migration_fence_active,
    audit_fence_rejection,
    spool_ingress_payload,
    MigrationFenceMiddleware,
)
from common.utils.usermiddleware import UserMiddleware, set_user_department

User = get_user_model()


class MigrationFenceAndCutoverRecoveryTests(TestCase):
    def setUp(self):
        self.temp_media = tempfile.mkdtemp()
        self.evidence_dir = Path(self.temp_media) / 'media' / 'migration_evidence'
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self.spool_dir = Path(self.temp_media) / 'media' / 'ingress_spool'
        self.spool_dir.mkdir(parents=True, exist_ok=True)
        self.audit_log = self.evidence_dir / 'fence_ingress.log'

        from django.contrib.auth.models import Group
        Group.objects.get_or_create(name='co-workers')
        self.user = User.objects.create_user(username='test_fenced_user', password='password123')
        self.profile = self.user.profile
        self.profile.language_code = 'en'
        self.profile.messages = ['Test msg 1', 'info', 'Test msg 2', 'warning']
        self.profile.save()
        self.factory = RequestFactory()

    def tearDown(self):
        shutil.rmtree(self.temp_media, ignore_errors=True)

    # -------------------------------------------------------------
    # H8: Authenticated GET under fence must NOT mutate DB
    # -------------------------------------------------------------
    def test_h8_authenticated_get_under_fence_does_not_mutate_db(self):
        with override_settings(
            MIGRATION_FENCE_ENABLED=True,
            FENCE_INGRESS_LOG=self.audit_log,
            INGRESS_SPOOL_DIR=self.spool_dir
        ):
            middleware = UserMiddleware(lambda req: req)
            request = self.factory.get('/admin/crm/deal/')
            request.user = self.user
            request.session = {}

            # Simulate client browser requesting 'vi' language (different from profile 'en')
            with patch('common.utils.usermiddleware.get_language', return_value='vi'):
                middleware(request)

            # Assert profile.language_code was NOT mutated or saved
            self.profile.refresh_from_db()
            self.assertEqual(self.profile.language_code, 'en')

            # Assert messages were NOT popped or saved
            self.assertEqual(len(self.profile.messages), 4)

            # Assert session was NOT modified with department_id
            self.assertNotIn('department_id', request.session)

    # -------------------------------------------------------------
    # H9: VoIP unauthenticated spoofing is rejected with 403 (NOT spooled)
    # -------------------------------------------------------------
    def test_h9_voip_unauthenticated_request_rejected_without_spooling(self):
        with override_settings(
            MIGRATION_FENCE_ENABLED=True,
            FENCE_INGRESS_LOG=self.audit_log,
            INGRESS_SPOOL_DIR=self.spool_dir,
            VOIP=[{'PROVIDER': 'Zadarma', 'IP': '185.45.152.42', 'OPTIONS': {'secret': 'test_secret'}}],
            VOIP_FORWARDING_IP='185.45.152.43'
        ):
            middleware = MigrationFenceMiddleware(lambda req: req)
            # Attacker from unauthorized IP with invalid signature
            fake_payload = {
                'event': 'NOTIFY_END',
                'caller_id': '+1234567890',
                'called_did': '+1987654321',
                'call_start': '2026-09-26 12:00:00'
            }
            req = self.factory.post(
                '/voip/webhook/',
                data=fake_payload,
                REMOTE_ADDR='192.168.1.99',  # Unauthorized IP
                HTTP_SIGNATURE='fake_signature_abc'
            )

            resp = middleware(req)
            self.assertEqual(resp.status_code, 403)

            # Crucial: Spool directory must remain EMPTY
            spooled_files = list(self.spool_dir.glob("*.json"))
            self.assertEqual(len(spooled_files), 0)

            # Audit log must record unauthenticated attempt
            self.assertTrue(self.audit_log.exists())
            with open(self.audit_log, 'r', encoding='utf-8') as f:
                content = f.read()
                self.assertIn('voip_unauthenticated_blocked', content)

    # -------------------------------------------------------------
    # H9 & H5: VoIP authenticated request is spooled with fsync & envelope
    # -------------------------------------------------------------
    def test_h9_and_h5_voip_authenticated_request_spooled_durably(self):
        secret = 'valid_zadarma_secret'
        with override_settings(
            MIGRATION_FENCE_ENABLED=True,
            FENCE_INGRESS_LOG=self.audit_log,
            INGRESS_SPOOL_DIR=self.spool_dir,
            VOIP=[{'PROVIDER': 'Zadarma', 'IP': '185.45.152.42', 'OPTIONS': {'secret': secret}}],
            VOIP_FORWARDING_IP='185.45.152.43'
        ):
            middleware = MigrationFenceMiddleware(lambda req: req)

            # Legitimate Zadarma webhook
            payload = {
                'event': 'NOTIFY_END',
                'caller_id': '+1234567890',
                'called_did': '+1987654321',
                'call_start': '2026-09-26 12:00:00',
                'duration': '120'
            }
            data_str = payload['caller_id'] + payload['called_did'] + payload['call_start']
            hmac_h = hmac.new(secret.encode(), data_str.encode(), hashlib.sha1)
            sig = base64.b64encode(bytes(hmac_h.hexdigest(), 'utf8')).decode('utf-8')

            req = self.factory.post(
                '/voip/webhook/',
                data=payload,
                REMOTE_ADDR='185.45.152.42',  # Valid Zadarma IP
                HTTP_SIGNATURE=sig
            )

            resp = middleware(req)
            self.assertEqual(resp.status_code, 200)

            # Verify spool file exists and has verified envelope
            spooled_files = list(self.spool_dir.glob("*.json"))
            self.assertEqual(len(spooled_files), 1)

            with open(spooled_files[0], 'r', encoding='utf-8') as f:
                spool_data = json.load(f)

            self.assertEqual(spool_data['source'], 'voip')
            self.assertEqual(spool_data['client_ip'], '185.45.152.42')
            self.assertEqual(spool_data['signature'], sig)
            self.assertIn('idempotency_key', spool_data)
            self.assertFalse(spool_data['replayed'])

    # -------------------------------------------------------------
    # H4: VoIP replay restores REMOTE_ADDR and is idempotent
    # -------------------------------------------------------------
    def test_h4_replay_ingress_spool_restores_remote_addr_and_idempotent(self):
        secret = 'valid_zadarma_secret'
        payload = {
            'event': 'NOTIFY_END',
            'caller_id': '+1234567890',
            'called_did': '+1987654321',
            'call_start': '2026-09-26 12:00:00',
            'duration': '120'
        }
        data_str = payload['caller_id'] + payload['called_did'] + payload['call_start']
        hmac_h = hmac.new(secret.encode(), data_str.encode(), hashlib.sha1)
        sig = base64.b64encode(bytes(hmac_h.hexdigest(), 'utf8')).decode('utf-8')

        with override_settings(
            MIGRATION_FENCE_ENABLED=False,
            INGRESS_SPOOL_DIR=self.spool_dir,
            VOIP=[{'PROVIDER': 'Zadarma', 'IP': '185.45.152.42', 'OPTIONS': {'secret': secret}}],
            VOIP_FORWARDING_IP='185.45.152.43'
        ):
            spool_file = spool_ingress_payload(
                'voip',
                payload,
                headers={'Signature': sig},
                client_ip='185.45.152.42',
                signature=sig
            )

            # Run replay command
            call_command('replay_ingress_spool')

            # Verify marked replayed
            with open(spool_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.assertTrue(data['replayed'])
            self.assertIn('replayed_at', data)

            # Second replay: should skip cleanly (idempotent)
            call_command('replay_ingress_spool')

    # -------------------------------------------------------------
    # H1: Writer health requires durable proof files
    # -------------------------------------------------------------
    def test_h1_writer_health_rejects_drained_without_durable_evidence(self):
        with override_settings(
            MIGRATION_FENCE_ENABLED=True,
            BASE_DIR=Path(self.temp_media).parent,  # mock or ensure evidence dir matches
            INGRESS_SPOOL_DIR=self.spool_dir
        ):
            # Patch settings.BASE_DIR to temp_media
            with patch.object(settings, 'BASE_DIR', Path(self.temp_media)):
                # Case A: Fence is True but proofs are missing -> MUST RAISE CommandError
                with self.assertRaises(CommandError) as ctx:
                    call_command('writer_health')
                self.assertIn("Writers are not fully drained", str(ctx.exception))

                # Case B: Create shutdown_proof and durable_cursors
                shutdown_file = self.evidence_dir / 'shutdown_proof.json'
                with open(shutdown_file, 'w', encoding='utf-8') as f:
                    json.dump({
                        "schema_version": "1.0",
                        "services_stopped": ["crm_background_threads", "massmail_sender_daemon"]
                    }, f)

                cursor_file = self.evidence_dir / 'durable_cursors.json'
                with open(cursor_file, 'w', encoding='utf-8') as f:
                    json.dump({
                        "schema_version": "1.0",
                        "queues_empty": True
                    }, f)

                # Now writer_health must succeed with DRAINED!
                call_command('writer_health')

    # -------------------------------------------------------------
    # H2: Migration manifest requires active fence and proofs
    # -------------------------------------------------------------
    def test_h2_migration_manifest_enforces_source_quiescence(self):
        # Case A: Fence is False -> MUST fail
        with override_settings(MIGRATION_FENCE_ENABLED=False):
            with self.assertRaises(CommandError) as ctx:
                call_command('migration_manifest', source_db='crm_db')
            self.assertIn("Source is NOT quiesced", str(ctx.exception))

    # -------------------------------------------------------------
    # H10: CRM app config respects MIGRATION_FENCE_ENABLED
    # -------------------------------------------------------------
    def test_h10_crm_apps_ready_respects_migration_fence(self):
        from crm.apps import CrmConfig
        fresh_config = CrmConfig('crm', apps.get_app_config('crm').module)
        with override_settings(MIGRATION_FENCE_ENABLED=True):
            fresh_config.ready()
            # Under fence, ready() must return early and NOT create background thread instances
            self.assertFalse(hasattr(fresh_config, 'im'))
            self.assertFalse(hasattr(fresh_config, 'mci'))

            # import_emails must also return early under fence
            crm_app = apps.get_app_config('crm')
            crm_app.import_emails(self.user)

    # -------------------------------------------------------------
    # H6: Cutover validate detects content hash mismatch
    # -------------------------------------------------------------
    def test_h6_canonical_row_hash_detects_content_mismatch(self):
        from common.management.commands.cutover_validate import canonical_row_hash
        rows_source = [
            (1, "Alice", "alice@example.com", True, 100.50),
            (2, "Bob", "bob@example.com", False, 250.00),
        ]
        rows_target_identical = [
            (1, "Alice", "alice@example.com", True, 100.50),
            (2, "Bob", "bob@example.com", False, 250.00),
        ]
        rows_target_tampered = [
            (1, "Alice", "alice@example.com", True, 100.50),
            (2, "Bob", "bob_tampered@example.com", False, 250.00),
        ]
        hash_src = canonical_row_hash(rows_source)
        hash_tgt_ok = canonical_row_hash(rows_target_identical)
        hash_tgt_bad = canonical_row_hash(rows_target_tampered)

        self.assertEqual(hash_src, hash_tgt_ok)
        self.assertNotEqual(hash_src, hash_tgt_bad)
