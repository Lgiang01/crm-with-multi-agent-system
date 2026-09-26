import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


def compute_file_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, 'rb') as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


class Command(BaseCommand):
    help = "Generate an immutable migration manifest with SQLite snapshot and media tree SHA-256."

    def add_arguments(self, parser):
        parser.add_argument('--source-db', type=str, default=str(settings.BASE_DIR / 'crm_db'),
                            help="Path to source SQLite database file")
        parser.add_argument('--operator', type=str, default="nhattu",
                            help="Operator identity for audit manifest")
        parser.add_argument('--output', type=str, default=None,
                            help="Output path for migration_manifest.json")
        parser.add_argument('--skip-fence-check', action='store_true',
                            help="Bypass migration fence requirement (rehearsal only, dangerous)")

    def handle(self, *args, **options):
        # Enforce Source Quiescence (Fence must be active)
        from common.utils.fence import is_migration_fence_active
        if not options['skip_fence_check'] and not is_migration_fence_active():
            raise CommandError(
                "Source is NOT quiesced! MIGRATION_FENCE_ENABLED must be active before taking an authoritative snapshot."
            )

        source_db_path = Path(options['source_db']).resolve()
        if not source_db_path.exists():
            raise CommandError(f"Source database file does not exist: {source_db_path}")

        operator_identity = options['operator']
        evidence_dir = settings.BASE_DIR / 'media' / 'migration_evidence'
        evidence_dir.mkdir(parents=True, exist_ok=True)

        # Enforce Writer Drain Proof (shutdown_proof.json & durable_cursors.json)
        shutdown_proof = evidence_dir / 'shutdown_proof.json'
        durable_cursors_file = evidence_dir / 'durable_cursors.json'
        if not options['skip_fence_check']:
            if not shutdown_proof.exists() or not durable_cursors_file.exists():
                raise CommandError(
                    f"Writers are not proven drained! Missing evidence in {evidence_dir} "
                    f"(shutdown_proof: {shutdown_proof.exists()}, durable_cursors: {durable_cursors_file.exists()}). "
                    f"Stop workers, record cursors, and verify with writer_health before snapshotting."
                )

        timestamp_str = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        snapshot_filename = f"crm_db.snapshot.{timestamp_str}"
        snapshot_path = evidence_dir / snapshot_filename

        self.stdout.write(f"Connecting directly to source SQLite: {source_db_path}")
        conn = sqlite3.connect(str(source_db_path))
        cur = conn.cursor()

        # Step 1: WAL Checkpoint TRUNCATE
        self.stdout.write("Executing PRAGMA wal_checkpoint(TRUNCATE)...")
        cur.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        checkpoint_result = cur.fetchone()
        self.stdout.write(f"Checkpoint result (busy, log, checkpointed): {checkpoint_result}")
        
        # Checkpoint tuple is (busy, log, checkpointed)
        if checkpoint_result and checkpoint_result[0] != 0:
            conn.close()
            raise CommandError(f"WAL Checkpoint failed with busy={checkpoint_result[0]}. Database is busy or locked.")

        # Step 2: Create immutable SQLite backup via Backup API
        self.stdout.write(f"Creating immutable snapshot: {snapshot_path}...")
        backup_conn = sqlite3.connect(str(snapshot_path))
        conn.backup(backup_conn)
        backup_conn.close()
        conn.close()

        # Step 3: Compute SHA-256 of immutable snapshot
        snapshot_sha256 = compute_file_sha256(snapshot_path)
        self.stdout.write(f"Snapshot SHA-256: {snapshot_sha256}")

        # Step 4: Scan and hash media tree
        self.stdout.write("Scanning and hashing local media files...")
        media_root = Path(settings.MEDIA_ROOT)
        media_tree = {}
        total_media_bytes = 0
        if media_root.exists():
            for root, dirs, files in os.walk(media_root):
                # Skip internal migration and spool directories from media content manifest
                dirs[:] = [d for d in dirs if d not in ('migration_evidence', 'ingress_spool', 'locks')]
                for file in files:
                    full_p = Path(root) / file
                    rel_p = str(full_p.relative_to(media_root))
                    file_sha = compute_file_sha256(full_p)
                    file_size = full_p.stat().st_size
                    media_tree[rel_p] = file_sha
                    total_media_bytes += file_size

        self.stdout.write(f"Hashed {len(media_tree)} media files ({total_media_bytes} bytes).")

        # Step 5: Read tables, row counts and max(id) from snapshot
        snap_conn = sqlite3.connect(str(snapshot_path))
        snap_cur = snap_conn.cursor()
        snap_cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
        tables = [r[0] for r in snap_cur.fetchall()]
        
        row_counts = {}
        max_pks = {}
        for tbl in sorted(tables):
            snap_cur.execute(f'SELECT count(*) FROM "{tbl}"')
            cnt = snap_cur.fetchone()[0]
            row_counts[tbl] = cnt
            
            # Check if 'id' column exists
            snap_cur.execute(f'PRAGMA table_info("{tbl}")')
            cols = [c[1] for c in snap_cur.fetchall()]
            if 'id' in cols and cnt > 0:
                snap_cur.execute(f'SELECT max("id") FROM "{tbl}"')
                max_id = snap_cur.fetchone()[0]
                max_pks[tbl] = max_id
            else:
                max_pks[tbl] = None
        snap_conn.close()

        # Step 6: Durable cursors
        durable_cursors = {}
        cursor_file = evidence_dir / 'durable_cursors.json'
        if cursor_file.exists():
            try:
                with open(cursor_file, 'r', encoding='utf-8') as f:
                    durable_cursors = json.load(f)
            except Exception as e:
                self.stderr.write(f"Warning: could not read durable_cursors.json: {e}")

        # Assemble manifest
        manifest = {
            "schema_version": "1.0",
            "operator_identity": operator_identity,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "source_db": str(source_db_path),
            "snapshot_file": str(snapshot_path.name),
            "snapshot_sha256": snapshot_sha256,
            "media_summary": {
                "file_count": len(media_tree),
                "total_bytes": total_media_bytes,
            },
            "media_file_tree_sha256": media_tree,
            "row_counts": row_counts,
            "max_pks": max_pks,
            "durable_cursors": durable_cursors,
        }

        output_path = Path(options['output']) if options['output'] else evidence_dir / 'migration_manifest.json'
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)

        self.stdout.write(self.style.SUCCESS(f"Successfully generated migration manifest at {output_path}"))
        self.stdout.write(f"Tables tracked: {len(row_counts)} | Total rows: {sum(row_counts.values())}")
