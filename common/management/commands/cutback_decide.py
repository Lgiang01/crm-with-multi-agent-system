import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Record an operator sign-off decision (PROCEED or ABORT). Does NOT automatically switch network traffic."

    def add_arguments(self, parser):
        parser.add_argument('--decision', type=str, required=True, choices=['PROCEED', 'ABORT'],
                            help="Cutover decision: PROCEED with cutover, or ABORT and stay on source.")
        parser.add_argument('--operator', type=str, default="nhattu",
                            help="Operator identity for audit sign-off")
        parser.add_argument('--reason', type=str, default="",
                            help="Operational justification or rationale")
        parser.add_argument('--manifest', type=str,
                            default=str(settings.BASE_DIR / 'media' / 'migration_evidence' / 'migration_manifest.json'),
                            help="Path to migration_manifest.json")

    def handle(self, *args, **options):
        decision = options['decision']
        operator = options['operator']
        reason = options['reason']
        manifest_path = Path(options['manifest']).resolve()

        if not manifest_path.exists():
            raise CommandError(f"Manifest file not found: {manifest_path}")

        h = hashlib.sha256()
        with open(manifest_path, 'rb') as f:
            while chunk := f.read(65536):
                h.update(chunk)
        manifest_sha256 = h.hexdigest()

        evidence_dir = settings.BASE_DIR / 'media' / 'migration_evidence'
        evidence_dir.mkdir(parents=True, exist_ok=True)

        timestamp_str = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        decision_file = evidence_dir / f"cutback_decision_{timestamp_str}.json"

        record = {
            "schema_version": "1.0",
            "decision": decision,
            "operator_identity": operator,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "manifest_file": str(manifest_path.name),
            "manifest_sha256": manifest_sha256,
            "reason": reason,
            "traffic_switch_notice": "NO_AUTOMATIC_TRAFFIC_SWITCH: Operator must execute external proxy/routing actions manually according to runbook."
        }

        with open(decision_file, 'w', encoding='utf-8') as f:
            json.dump(record, f, indent=2, ensure_ascii=False)

        self.stdout.write(self.style.SUCCESS(f"Cutback decision [{decision}] recorded at {decision_file}"))
        self.stdout.write(f"Operator-recorded decision linked by SHA-256 | Operator: {operator} | Manifest SHA: {manifest_sha256}")
        if decision == 'PROCEED':
            self.stdout.write("Next Runbook Step: Enable pgvector extension, replay ingress spool, and switch network traffic to PostgreSQL target.")
        else:
            self.stdout.write("Next Runbook Step: Keep source SQLite authoritative. Revert target migrations and un-fence source.")
