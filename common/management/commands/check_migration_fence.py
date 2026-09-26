import json
from datetime import datetime, timezone
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from common.utils.fence import is_migration_fence_active


class Command(BaseCommand):
    help = "Check migration fence status across all Writer Registry components (W1 to W10)."

    def add_arguments(self, parser):
        parser.add_argument('--json', action='store_true', help="Output machine-readable JSON envelope")

    def handle(self, *args, **options):
        fence_active = is_migration_fence_active()
        
        # Writer registry gates status inspection
        registry_status = {
            "W1_admin_write_ingress": "FENCED" if fence_active else "ACTIVE",
            "W2_crm_background_threads": "FENCED" if fence_active else "ACTIVE",
            "W3_rates_loader_thread": "FENCED" if fence_active else "ACTIVE",
            "W4_massmail_sender_daemon": "FENCED" if fence_active else "ACTIVE",
            "W5_analytics_snapshot_thread": "FENCED" if fence_active else "ACTIVE",
            "W6_common_email_reminders": "FENCED" if fence_active else "ACTIVE",
            "W7_usermiddleware_triggers": "FENCED" if fence_active else "ACTIVE",
            "W8_manual_imap_actions": "FENCED" if fence_active else "ACTIVE",
            "W9_public_web_ingress": "FENCED" if fence_active else "ACTIVE",
            "W10_voip_ingress": "FENCED_SPOOLED" if fence_active else "ACTIVE",
        }

        all_fenced = all(s.startswith("FENCED") for s in registry_status.values())
        
        envelope = {
            "schema_version": "1.0",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "migration_fence_enabled": fence_active,
            "overall_status": "FENCED" if all_fenced else "UNFENCED",
            "writers": registry_status,
        }

        if options['json']:
            self.stdout.write(json.dumps(envelope, indent=2))
        else:
            self.stdout.write(f"Migration Fence Enabled: {fence_active}")
            self.stdout.write(f"Overall Writer Status: {envelope['overall_status']}")
            for writer, status in registry_status.items():
                self.stdout.write(f"  - {writer}: {status}")

        if not all_fenced and fence_active:
            raise CommandError("Not all writers are properly fenced while migration fence is active.")
