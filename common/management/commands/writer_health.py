import json
from datetime import datetime, timezone
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from common.utils.fence import is_migration_fence_active


class Command(BaseCommand):
    help = "Report health and drain status of all 10 writers based on durable disk evidence."

    def add_arguments(self, parser):
        parser.add_argument('--json', action='store_true', help="Output machine-readable JSON")

    def handle(self, *args, **options):
        fence_active = is_migration_fence_active()
        evidence_dir = settings.BASE_DIR / 'media' / 'migration_evidence'
        cursor_file = evidence_dir / 'durable_cursors.json'
        shutdown_proof_file = evidence_dir / 'shutdown_proof.json'
        spool_dir = Path(getattr(settings, 'INGRESS_SPOOL_DIR', settings.BASE_DIR / 'media' / 'ingress_spool'))

        cursors_persisted = False
        cursors_detail = {}
        if cursor_file.exists():
            try:
                with open(cursor_file, 'r', encoding='utf-8') as f:
                    cursors_detail = json.load(f)
                    cursors_persisted = cursors_detail.get('queues_empty', False) is True
            except Exception as e:
                self.stderr.write(f"Warning: could not parse durable_cursors.json: {e}")

        shutdown_verified = False
        shutdown_detail = {}
        if shutdown_proof_file.exists():
            try:
                with open(shutdown_proof_file, 'r', encoding='utf-8') as f:
                    shutdown_detail = json.load(f)
                    shutdown_verified = bool(shutdown_detail.get('services_stopped'))
            except Exception as e:
                self.stderr.write(f"Warning: could not parse shutdown_proof.json: {e}")

        spool_count = len(list(spool_dir.glob("*.json"))) if spool_dir.exists() else 0

        # Detailed status evaluation based on durable evidence
        writer_states = {}
        bg_workers = [
            "W2_crm_background_threads",
            "W3_rates_loader_thread",
            "W4_massmail_sender_daemon",
            "W5_analytics_snapshot_thread",
            "W6_common_email_reminders",
        ]
        interactive_writers = [
            "W1_admin_write_ingress",
            "W7_usermiddleware_triggers",
            "W8_manual_imap_actions",
            "W9_public_web_ingress",
        ]

        # Evaluate interactive writers
        for w in interactive_writers:
            if not fence_active:
                writer_states[w] = {"state": "ACTIVE", "drained": False}
            else:
                writer_states[w] = {"state": "FENCED", "drained": True}

        # Evaluate background workers (requires fence + shutdown proof + cursors persisted)
        for w in bg_workers:
            if not fence_active:
                writer_states[w] = {"state": "ACTIVE", "drained": False}
            elif shutdown_verified and cursors_persisted:
                writer_states[w] = {"state": "DRAINED_CONFIRMED", "drained": True}
            else:
                missing = []
                if not shutdown_verified:
                    missing.append("shutdown_proof")
                if not cursors_persisted:
                    missing.append("empty_durable_cursors")
                writer_states[w] = {
                    "state": f"PENDING_EVIDENCE ({', '.join(missing)})",
                    "drained": False
                }

        # Evaluate W10 VoIP ingress
        if not fence_active:
            writer_states["W10_voip_ingress"] = {"state": "ACTIVE", "drained": False}
        else:
            writer_states["W10_voip_ingress"] = {
                "state": "FENCED_SPOOLED",
                "drained": True,
                "spooled_count": spool_count
            }

        all_drained = all(v["drained"] for v in writer_states.values())
        overall = "DRAINED" if (fence_active and shutdown_verified and cursors_persisted and all_drained) else "ACTIVE_OR_DEGRADED"

        report = {
            "schema_version": "1.0",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "fence_enabled": fence_active,
            "overall_status": overall,
            "durable_evidence": {
                "cursors_file_present": cursor_file.exists(),
                "cursors_queues_empty": cursors_persisted,
                "shutdown_proof_present": shutdown_proof_file.exists(),
                "shutdown_verified": shutdown_verified,
                "spooled_ingress_count": spool_count,
            },
            "writers": writer_states,
        }

        if options['json']:
            self.stdout.write(json.dumps(report, indent=2))
        else:
            self.stdout.write(f"Fence Active: {fence_active} | Overall Status: {overall}")
            self.stdout.write("Durable Evidence:")
            self.stdout.write(f"  - Cursors Queues Empty: {cursors_persisted}")
            self.stdout.write(f"  - Shutdown Verified: {shutdown_verified}")
            self.stdout.write(f"  - Spooled Ingress Files: {spool_count}")
            self.stdout.write("Writers Health:")
            for w, data in writer_states.items():
                self.stdout.write(f"  - {w}: {data['state']} (Drained: {data['drained']})")

        if overall != "DRAINED":
            raise CommandError(
                f"Writers are not fully drained (Status: {overall}). "
                f"Missing durable evidence (Shutdown: {shutdown_verified}, Cursors: {cursors_persisted})."
            )
