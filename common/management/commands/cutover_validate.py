import json
import os
from pathlib import Path
import psycopg
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Validate PostgreSQL target against migration manifest (row counts, PKs, FK integrity, sequences)."

    def add_arguments(self, parser):
        parser.add_argument('--manifest', type=str,
                            default=str(settings.BASE_DIR / 'media' / 'migration_evidence' / 'migration_manifest.json'),
                            help="Path to migration_manifest.json")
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

        conn_str = f"postgresql://{options['pg_user']}:{options['pg_password']}@{options['pg_host']}:{options['pg_port']}/{options['pg_db']}"
        self.stdout.write(f"Connecting to target PostgreSQL: {options['pg_user']}@{options['pg_host']}:{options['pg_port']}/{options['pg_db']}")
        
        try:
            conn = psycopg.connect(conn_str)
        except Exception as e:
            raise CommandError(f"Could not connect to target PostgreSQL: {e}")

        try:
            cur = conn.cursor()
            
            # 1. Row counts comparison
            self.stdout.write("Validating table row counts...")
            row_mismatches = []
            for table, exp_count in expected_rows.items():
                # Check if table exists in PostgreSQL public schema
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

            # 3. Foreign key integrity check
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

            # 4. Sequence assertion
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

        finally:
            conn.close()

        # Summary
        self.stdout.write("================ CUTOVER VALIDATION REPORT ================")
        self.stdout.write(f"Tables checked: {len(expected_rows)}")
        self.stdout.write(f"Row count mismatches: {len(row_mismatches)}")
        self.stdout.write(f"Max PK mismatches: {len(pk_mismatches)}")
        self.stdout.write(f"Foreign Key violations: {len(fk_violations)}")
        self.stdout.write(f"Sequence errors: {len(sequence_errors)}")

        has_error = False
        for m in row_mismatches:
            self.stderr.write(f"[ROW_ERROR] {m}")
            has_error = True
        for m in pk_mismatches:
            self.stderr.write(f"[PK_ERROR] {m}")
            has_error = True
        for m in fk_violations:
            self.stderr.write(f"[FK_ERROR] {m}")
            has_error = True
        for m in sequence_errors:
            self.stderr.write(f"[SEQ_ERROR] {m}")
            has_error = True

        if has_error:
            raise CommandError("CUTOVER VALIDATION FAILED! Target database is NOT authoritative.")
        else:
            self.stdout.write(self.style.SUCCESS("ALL VALIDATION CHECKS PASSED: Target PostgreSQL is 100% authoritative and ready."))
