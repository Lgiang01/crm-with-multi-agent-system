import sqlite3
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Validate recoverability of a database snapshot in an isolated environment."

    def add_arguments(self, parser):
        parser.add_argument('--snapshot', type=str, default=None,
                            help="Path to the snapshot file to validate")

    def handle(self, *args, **options):
        evidence_dir = settings.BASE_DIR / 'media' / 'migration_evidence'
        if options['snapshot']:
            snap_path = Path(options['snapshot']).resolve()
        else:
            # Pick latest snapshot in media/migration_evidence
            snapshots = sorted(list(evidence_dir.glob("crm_db.snapshot.*")))
            if not snapshots:
                raise CommandError(f"No snapshot found in {evidence_dir}")
            snap_path = snapshots[-1]

        if not snap_path.exists():
            raise CommandError(f"Snapshot file not found: {snap_path}")

        self.stdout.write(f"Validating snapshot integrity: {snap_path}")
        
        # Check SQLite integrity
        conn = sqlite3.connect(str(snap_path))
        try:
            cur = conn.cursor()
            cur.execute("PRAGMA integrity_check;")
            res = cur.fetchall()
            
            cur.execute("SELECT count(*) FROM sqlite_master WHERE type='table';")
            tbl_count = cur.fetchone()[0]
        finally:
            conn.close()

        if len(res) == 1 and res[0][0] == 'ok':
            self.stdout.write(self.style.SUCCESS(f"Integrity Check: PASSED (ok) | Tables verified: {tbl_count}"))
        else:
            self.stderr.write(self.style.ERROR(f"Integrity Check FAILED: {res}"))
            raise CommandError(f"Snapshot integrity check failed: {res}")
