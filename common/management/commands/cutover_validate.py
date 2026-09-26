import hashlib
import json
import os
import sqlite3
import subprocess
from pathlib import Path
import psycopg
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


import decimal
import datetime
import uuid


def normalize_val(val):
    if val is None:
        return '__NULL__'
    if isinstance(val, bool):
        return '1' if val else '0'
    if isinstance(val, (int,)):
        return str(val)
    if isinstance(val, (float, decimal.Decimal)):
        f = float(val)
        return f'{f:.6f}'.rstrip('0').rstrip('.')
    if isinstance(val, (datetime.datetime, datetime.date)):
        if isinstance(val, datetime.datetime):
            return val.strftime('%Y-%m-%d %H:%M:%S')
        return val.strftime('%Y-%m-%d')
    if isinstance(val, uuid.UUID):
        return val.hex
    if isinstance(val, str):
        val = val.strip()
        if len(val) == 36 and val.count('-') == 4:
            return val.replace('-', '').lower()
        if len(val) >= 19 and val[4] == '-' and val[7] == '-' and (val[10] == ' ' or val[10] == 'T'):
            try:
                dt = datetime.datetime.fromisoformat(val.replace(' ', 'T').rstrip('Z'))
                return dt.strftime('%Y-%m-%d %H:%M:%S')
            except Exception:
                pass
        return val
    return str(val)


def canonical_row_hash(rows, col_types=None):
    """Compute a canonical SHA-256 hash over rows with cross-engine type normalization."""
    h = hashlib.sha256()
    for row in rows:
        normalized = [normalize_val(val) for val in row]
        row_str = "\x1f".join(normalized) + "\x1e"
        h.update(row_str.encode('utf-8'))
    return h.hexdigest()


class Command(BaseCommand):
    help = "Validate PostgreSQL target against migration manifest (content checksums, rows, PKs, FKs, sequences, media, migrations)."

    def add_arguments(self, parser):
        parser.add_argument('--manifest', type=str,
                            default=str(settings.BASE_DIR / 'media' / 'migration_evidence' / 'migration_manifest.json'),
                            help="Path to migration_manifest.json")
        parser.add_argument('--snapshot', type=str, default=None,
                            help="Path to immutable SQLite snapshot file for content checksum comparison")
        parser.add_argument('--pg-db', type=str, default=os.environ.get('POSTGRES_DB', 'crm_db'))
        parser.add_argument('--pg-user', type=str, default=os.environ.get('POSTGRES_USER', 'crm_user'))
        parser.add_argument('--pg-password', type=str, default=os.environ.get('POSTGRES_PASSWORD', 'crm_rehearsal_password'))
        parser.add_argument('--pg-host', type=str, default=os.environ.get('POSTGRES_HOST', '127.0.0.1'))
        parser.add_argument('--pg-port', type=str, default=os.environ.get('POSTGRES_PORT', '5432'))

    def handle(self, *args, **options):
        manifest_path = Path(options['manifest']).resolve()
        if not manifest_path.exists():
            raise CommandError(f"Manifest file not found: {manifest_path}")

        with open(manifest_path, 'r', encoding='utf-8') as f:
            manifest = json.load(f)

        expected_rows = manifest.get('row_counts', {})
        expected_pks = manifest.get('max_pks', {})

        evidence_dir = settings.BASE_DIR / 'media' / 'migration_evidence'
        if options['snapshot']:
            snap_path = Path(options['snapshot']).resolve()
        else:
            snapshots = sorted(list(evidence_dir.glob("crm_db.snapshot.*")))
            snap_path = snapshots[-1] if snapshots else None

        pg_db = options['pg_db']
        pg_user = options['pg_user']
        pg_password = options['pg_password']
        pg_host = options['pg_host']
        pg_port = options['pg_port']

        self.stdout.write(f"Connecting to target PostgreSQL: {pg_user}@{pg_host}:{pg_port}/{pg_db}")
        try:
            conn = psycopg.connect(
                dbname=pg_db,
                user=pg_user,
                password=pg_password,
                host=pg_host,
                port=pg_port,
            )
        except Exception as e:
            raise CommandError(f"Could not connect to target PostgreSQL: {e}")

        try:
            cur = conn.cursor()

            # 1. Row counts comparison
            self.stdout.write("Validating table row counts...")
            row_mismatches = []
            for table, exp_count in expected_rows.items():
                cur.execute("SELECT to_regclass(%s)", (table,))
                reg = cur.fetchone()[0]
                if not reg:
                    row_mismatches.append(f"Table missing in PostgreSQL: {table} (expected {exp_count} rows)")
                    continue

                cur.execute(f'SELECT count(*) FROM "{table}"')
                act_count = cur.fetchone()[0]
                if act_count != exp_count:
                    row_mismatches.append(f"Row count mismatch for {table}: expected {exp_count}, got {act_count}")

            # 2. Max PK comparison
            self.stdout.write("Validating max Primary Keys...")
            pk_mismatches = []
            for table, exp_max_pk in expected_pks.items():
                if exp_max_pk is None:
                    continue
                cur.execute("SELECT to_regclass(%s)", (table,))
                if not cur.fetchone()[0]:
                    continue
                cur.execute(f'SELECT max("id") FROM "{table}"')
                act_max_pk = cur.fetchone()[0]
                if act_max_pk != exp_max_pk:
                    pk_mismatches.append(f"Max PK mismatch for {table}: expected {exp_max_pk}, got {act_max_pk}")

            # 3. Canonical Content Checksums comparison (H6)
            self.stdout.write("Validating canonical content checksums against SQLite snapshot...")
            content_mismatches = []
            tables_content_verified = 0
            if snap_path and snap_path.exists():
                sqlite_conn = sqlite3.connect(str(snap_path))
                sqlite_cur = sqlite_conn.cursor()
                try:
                    for table, exp_count in expected_rows.items():
                        if table == 'django_migrations' or exp_count == 0:
                            continue

                        cur.execute("SELECT to_regclass(%s)", (table,))
                        if not cur.fetchone()[0]:
                            continue

                        # Get columns from SQLite
                        sqlite_cur.execute(f'PRAGMA table_info("{table}")')
                        cols = [c[1] for c in sqlite_cur.fetchall()]
                        order_clause = 'ORDER BY "id"' if 'id' in cols else f'ORDER BY "{cols[0]}"'

                        # SQLite rows
                        col_names = ", ".join(f'"{c}"' for c in cols)
                        sqlite_cur.execute(f'SELECT {col_names} FROM "{table}" {order_clause}')
                        sq_rows = sqlite_cur.fetchall()
                        sq_hash = canonical_row_hash(sq_rows)

                        # PostgreSQL rows
                        cur.execute(f'SELECT {col_names} FROM "{table}" {order_clause}')
                        pg_rows = cur.fetchall()
                        pg_hash = canonical_row_hash(pg_rows)

                        if sq_hash != pg_hash:
                            content_mismatches.append(
                                f"Content hash mismatch for {table}: SQLite {sq_hash[:12]} != PG {pg_hash[:12]}"
                            )
                        else:
                            tables_content_verified += 1
                finally:
                    sqlite_conn.close()
            else:
                self.stdout.write(self.style.WARNING("Snapshot file not provided or found; skipping content checksums."))

            # 4. Foreign key integrity check
            self.stdout.write("Checking Foreign Key integrity on target PostgreSQL...")
            fk_violations = []
            cur.execute("""
                SELECT
                    tc.table_name, kcu.column_name,
                    ccu.table_name AS foreign_table_name,
                    ccu.column_name AS foreign_column_name
                FROM information_schema.table_constraints AS tc
                JOIN information_schema.key_column_usage AS kcu
                  ON tc.constraint_name = kcu.constraint_name
                  AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage AS ccu
                  ON ccu.constraint_name = tc.constraint_name
                  AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY' AND tc.table_schema = 'public';
            """)
            fks = cur.fetchall()
            for tbl, col, f_tbl, f_col in fks:
                cur.execute(f"""
                    SELECT count(*) FROM "{tbl}" t
                    WHERE t."{col}" IS NOT NULL
                      AND NOT EXISTS (SELECT 1 FROM "{f_tbl}" f WHERE f."{f_col}" = t."{col}")
                """)
                orphan_count = cur.fetchone()[0]
                if orphan_count > 0:
                    fk_violations.append(f"FK violation: {tbl}.{col} -> {f_tbl}.{f_col} has {orphan_count} orphaned rows!")

            # 5. Sequence assertion
            self.stdout.write("Asserting sequences next-value > MAX(id)...")
            sequence_errors = []
            cur.execute("""
                SELECT 
                    t.relname AS table_name,
                    a.attname AS column_name,
                    s.relname AS sequence_name
                FROM pg_class s
                JOIN pg_depend d ON d.objid = s.oid AND d.classid = 'pg_class'::regclass
                JOIN pg_class t ON t.oid = d.refobjid AND d.refclassid = 'pg_class'::regclass
                JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = d.refobjsubid
                WHERE s.relkind = 'S';
            """)
            seq_mappings = cur.fetchall()
            for tbl, col, seq in sorted(seq_mappings, key=lambda x: x[2]):
                cur.execute(f'SELECT coalesce(max("{col}"), 0) FROM "{tbl}"')
                max_val = cur.fetchone()[0]
                
                cur.execute(f'SELECT last_value, is_called FROM "{seq}"')
                last_val, is_called = cur.fetchone()
                effective_next = (last_val + 1) if is_called else last_val
                
                if max_val > 0 and effective_next <= max_val:
                    sequence_errors.append(f"Sequence {seq} for {tbl}.{col} has effective next value {effective_next} <= max {max_val}")

            # 6. Django migrations ledger parity (M5)
            self.stdout.write("Verifying migration ledger parity...")
            migration_errors = []
            cur.execute("SELECT app, name FROM django_migrations")
            pg_migrations = set(cur.fetchall())
            if snap_path and snap_path.exists():
                sqlite_conn = sqlite3.connect(str(snap_path))
                sqlite_cur = sqlite_conn.cursor()
                try:
                    sqlite_cur.execute("SELECT app, name FROM django_migrations")
                    sq_migrations = set(sqlite_cur.fetchall())
                    missing_migrations = sq_migrations - pg_migrations
                    if missing_migrations:
                        migration_errors.append(f"Target PostgreSQL missing migrations from source: {missing_migrations}")
                finally:
                    sqlite_conn.close()

            # 7. Media file reference check (H6)
            self.stdout.write("Checking media references in database against local disk...")
            media_errors = []
            cur.execute("SELECT to_regclass('common_thefile')")
            if cur.fetchone()[0]:
                cur.execute("SELECT id, file FROM common_thefile WHERE file IS NOT NULL AND file != ''")
                file_rows = cur.fetchall()
                media_root = Path(settings.MEDIA_ROOT)
                for fid, fpath in file_rows:
                    disk_file = media_root / fpath
                    if not disk_file.exists() or disk_file.stat().st_size == 0:
                        media_errors.append(f"TheFile #{fid} points to missing/empty file on disk: {fpath}")

        finally:
            conn.close()

        # Summary
        self.stdout.write("================ CUTOVER VALIDATION REPORT ================")
        self.stdout.write(f"Tables checked: {len(expected_rows)}")
        self.stdout.write(f"Tables with content checksum verified: {tables_content_verified}")
        self.stdout.write(f"Row count mismatches: {len(row_mismatches)}")
        self.stdout.write(f"Max PK mismatches: {len(pk_mismatches)}")
        self.stdout.write(f"Content hash mismatches: {len(content_mismatches)}")
        self.stdout.write(f"Foreign Key violations: {len(fk_violations)}")
        self.stdout.write(f"Sequence errors: {len(sequence_errors)}")
        self.stdout.write(f"Migration errors: {len(migration_errors)}")
        self.stdout.write(f"Media reference errors: {len(media_errors)}")

        has_error = False
        for m in row_mismatches:
            self.stderr.write(f"[ROW_ERROR] {m}")
            has_error = True
        for m in pk_mismatches:
            self.stderr.write(f"[PK_ERROR] {m}")
            has_error = True
        for m in content_mismatches:
            self.stderr.write(f"[CONTENT_ERROR] {m}")
            has_error = True
        for m in fk_violations:
            self.stderr.write(f"[FK_ERROR] {m}")
            has_error = True
        for m in sequence_errors:
            self.stderr.write(f"[SEQ_ERROR] {m}")
            has_error = True
        for m in migration_errors:
            self.stderr.write(f"[MIGRATION_ERROR] {m}")
            has_error = True
        for m in media_errors:
            self.stderr.write(f"[MEDIA_ERROR] {m}")
            has_error = True

        if has_error:
            raise CommandError("CUTOVER VALIDATION FAILED! Target database is NOT authoritative.")
        else:
            self.stdout.write(self.style.SUCCESS("ALL VALIDATION CHECKS PASSED: Target PostgreSQL is 100% authoritative and ready."))
