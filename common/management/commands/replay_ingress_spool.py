import json
import os
from datetime import datetime, timezone
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.test import RequestFactory


class Command(BaseCommand):
    help = "Replay spooled ingress events (e.g. VoIP webhooks) after cutover when fence is disabled."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Simulate replay without modifying state or marking items as replayed",
        )

    def handle(self, *args, **options):
        dry_run = options.get("dry_run", False)
        spool_dir = Path(getattr(settings, "INGRESS_SPOOL_DIR", settings.BASE_DIR / "media" / "ingress_spool"))

        if not spool_dir.exists():
            self.stdout.write(self.style.WARNING(f"Spool directory does not exist: {spool_dir}"))
            return

        spool_files = sorted(spool_dir.glob("*.json"))
        if not spool_files:
            self.stdout.write(self.style.SUCCESS(f"No spooled events found in {spool_dir}."))
            return

        replayed_count = 0
        skipped_count = 0

        for file_path in spool_files:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                if data.get("replayed", False):
                    skipped_count += 1
                    continue

                source = data.get("source", "unknown")
                payload = data.get("payload", {})
                headers = data.get("headers", {})
                client_ip = data.get("client_ip")

                self.stdout.write(f"Replaying {file_path.name} (Source: {source})...")

                if source == "voip":
                    from voip.views.voipwebhook import VoIPWebHook, extract_voip_data_string, is_authenticated
                    backend = next((b for b in settings.VOIP if b['PROVIDER'] == 'Zadarma'), None)
                    zadarma_ip = backend['IP'] if backend else '185.45.152.42'
                    effective_ip = client_ip or zadarma_ip

                    factory = RequestFactory()
                    req = factory.post("/voip/webhook/", data=payload, headers=headers, REMOTE_ADDR=effective_ip)

                    data_str = extract_voip_data_string(payload)
                    # Verify authentication in reconstructed request
                    if not is_authenticated(req, data_str):
                        raise CommandError(
                            f"Authentication failed during replay of {file_path.name} "
                            f"(IP: {effective_ip}, Event: {payload.get('event')})"
                        )

                    response = VoIPWebHook.post(req)
                    if response.status_code not in (200, 204):
                        raise CommandError(f"VoIP webhook handler returned error status: {response.status_code}")

                    self.stdout.write(f"  - Successfully processed voip event: status={response.status_code}")

                if not dry_run:
                    data["replayed"] = True
                    data["replayed_at"] = datetime.now(timezone.utc).isoformat()
                    with open(file_path, "w", encoding="utf-8") as f:
                        json.dump(data, f, ensure_ascii=False, indent=2)
                        f.flush()
                        os.fsync(f.fileno())

                replayed_count += 1

            except Exception as e:
                self.stderr.write(self.style.ERROR(f"Failed to replay {file_path.name}: {e}"))
                raise

        self.stdout.write(
            self.style.SUCCESS(
                f"Replay complete: {replayed_count} events replayed, {skipped_count} previously replayed."
            )
        )
