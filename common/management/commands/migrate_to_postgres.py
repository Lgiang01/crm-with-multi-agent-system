import os
import sqlite3
from pathlib import Path
import psycopg
from django.apps import apps
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Execute canonical data pipeline from SQLite snapshot to PostgreSQL target."

    def add_arguments(self, parser):
        parser.add_argument('--snapshot', type=str, default=None,
                            help="Path to immutable SQLite snapshot file")
        parser.add_argument('--pg-db', type=str, default=os.environ.get('POSTGRES_DB', 'crm_db'))
        parser.add_argument('--pg-user', type=str, default=os.environ.get('POSTGRES_USER', 'crm_user'))
        parser.add_argument('--pg-password', type=str, default=os.environ.get('POSTGRES_PASSWORD', 'crm_rehearsal_password'))
        parser.add_argument('--pg-host', type=str, default=os.environ.get('POSTGRES_HOST', '127.0.0.1'))
        parser.add_argument('--pg-port', type=str, default=os.environ.get('POSTGRES_PORT', '5432'))

    def handle(self, *args, **options):
        evidence_dir = settings.BASE_DIR / 'media' / 'migration_evidence'
        if options['snapshot']:
            snap_path = Path(options['snapshot']).resolve()
        else:
            snapshots = sorted(list(evidence_dir.glob("crm_db.snapshot.*")))
            if not snapshots:
                raise CommandError("No SQLite snapshot found. Run `migration_manifest` first.")
            snap_path = snapshots[-1]

        if not snap_path.exists():
            raise CommandError(f"Snapshot not found at: {snap_path}")

        pg_db = options['pg_db']
        pg_user = options['pg_user']
        pg_password = options['pg_password']
        pg_host = options['pg_host']
        pg_port = options['pg_port']

        conn_str = f"postgresql://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_db}"
        self.stdout.write(f"Connecting to target PostgreSQL: {pg_user}@{pg_host}:{pg_port}/{pg_db}")
        
        try:
            pg_conn = psycopg.connect(conn_str, autocommit=True)
        except Exception as e:
            raise CommandError(f"Failed to connect to PostgreSQL: {e}")

        try:
            pg_cur = pg_conn.cursor()

            # Step 1: Open SQLite snapshot to discover tables
            self.stdout.write(f"Reading tables from SQLite snapshot: {snap_path}")
            sqlite_conn = sqlite3.connect(str(snap_path))
            sqlite_conn.row_factory = sqlite3.Row
            try:
                sqlite_cur = sqlite_conn.cursor()
                sqlite_cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
                tables = [r[0] for r in sqlite_cur.fetchall()]

                # Step 2: Disable FK checks/triggers and truncate all target tables up-front
                self.stdout.write("Setting session_replication_role = 'replica' on PostgreSQL...")
                pg_cur.execute("SET session_replication_role = 'replica';")

                self.stdout.write("Truncating all target tables in PostgreSQL up-front...")
                for tbl in tables:
                    pg_cur.execute("SELECT to_regclass(%s)", (tbl,))
                    if pg_cur.fetchone()[0]:
                        pg_cur.execute(f'TRUNCATE TABLE "{tbl}" CASCADE;')

                total_rows_copied = 0
                copied_tables = 0

                try:
                    for tbl in tables:
                        # Check if table exists in PostgreSQL
                        pg_cur.execute("SELECT to_regclass(%s)", (tbl,))
                        if not pg_cur.fetchone()[0]:
                            self.stdout.write(self.style.WARNING(f"Skipping {tbl}: does not exist in PostgreSQL schema"))
                            continue

                        # Get columns from SQLite
                        sqlite_cur.execute(f'PRAGMA table_info("{tbl}")')
                        cols = [c[1] for c in sqlite_cur.fetchall()]
                        
                        # Fetch all rows from SQLite
                        sqlite_cur.execute(f'SELECT * FROM "{tbl}"')
                        rows = [list(r) for r in sqlite_cur.fetchall()]

                        if not rows:
                            continue

                        # Query target column types in PostgreSQL to coerce SQLite integer booleans
                        pg_cur.execute("""
                            SELECT column_name, data_type 
                            FROM information_schema.columns 
                            WHERE table_name = %s AND table_schema = 'public';
                        """, (tbl,))
                        col_types = {r[0]: r[1] for r in pg_cur.fetchall()}
                        bool_indices = [i for i, c in enumerate(cols) if col_types.get(c) == 'boolean']

                        if bool_indices:
                            for row in rows:
                                for idx in bool_indices:
                                    if row[idx] is not None:
                                        row[idx] = bool(row[idx])

                        col_names = ", ".join(f'"{c}"' for c in cols)
                        placeholders = ", ".join(["%s"] * len(cols))
                        insert_sql = f'INSERT INTO "{tbl}" ({col_names}) VALUES ({placeholders})'

                        pg_cur.executemany(insert_sql, rows)
                        total_rows_copied += len(rows)
                        copied_tables += 1
                        self.stdout.write(f"  - Copied {len(rows)} rows into {tbl}")

                finally:
                    # Step 4: Restore triggers & FK checks
                    self.stdout.write("Restoring session_replication_role = 'origin'...")
                    pg_cur.execute("SET session_replication_role = 'origin';")

            finally:
                sqlite_conn.close()

            # Step 5: Execute PostgreSQL sequence resets
            self.stdout.write("Executing PostgreSQL sequence resets...")
            pg_cur.execute("""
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
            seq_mappings = pg_cur.fetchall()

            for tbl, col, seq in seq_mappings:
                reset_sql = f"""
                    SELECT setval(%s, coalesce(max("{col}"), 1), coalesce(max("{col}"), 0) > 0) FROM "{tbl}";
                """
                pg_cur.execute(reset_sql, (seq,))
                val = pg_cur.fetchone()[0]
                self.stdout.write(f"  - Reset sequence {seq} for {tbl}.{col} -> {val}")

            # Step 6: Assert all sequences nextval > MAX(id)
            self.stdout.write("Asserting sequences nextval > MAX(id)...")
            for tbl, col, seq in seq_mappings:
                pg_cur.execute(f'SELECT coalesce(max("{col}"), 0) FROM "{tbl}"')
                max_id = pg_cur.fetchone()[0]
                
                pg_cur.execute(f'SELECT last_value, is_called FROM "{seq}"')
                last_val, is_called = pg_cur.fetchone()
                effective_next = (last_val + 1) if is_called else last_val
                
                if max_id > 0 and effective_next <= max_id:
                    raise CommandError(f"Sequence {seq} next {effective_next} <= max {max_id}")

        finally:
            pg_conn.close()

        self.stdout.write(self.style.SUCCESS(
            f"DATA PIPELINE COMPLETED: Copied {total_rows_copied} rows across {copied_tables} tables."
        ))
