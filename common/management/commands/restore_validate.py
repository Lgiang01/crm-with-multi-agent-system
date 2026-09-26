import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
import psycopg
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connections


class Command(BaseCommand):
    help = "Execute true restore rehearsal of a snapshot into an isolated PostgreSQL target."

    def add_arguments(self, parser):
        parser.add_argument('--snapshot', type=str, default=None,
                            help="Path to the snapshot file to validate")
        parser.add_argument('--rehearsal-db', type=str, default='crm_restore_rehearsal',
                            help="Name of isolated PostgreSQL database for rehearsal")
        parser.add_argument('--pg-user', type=str, default=os.environ.get('POSTGRES_USER', 'crm_user'))
        parser.add_argument('--pg-password', type=str, default=os.environ.get('POSTGRES_PASSWORD', 'crm_rehearsal_password'))
        parser.add_argument('--pg-host', type=str, default=os.environ.get('POSTGRES_HOST', '127.0.0.1'))
        parser.add_argument('--pg-port', type=str, default=os.environ.get('POSTGRES_PORT', '5432'))
        parser.add_argument('--keep-db', action='store_true',
                            help="Keep isolated rehearsal database instead of dropping it on finish")

    def handle(self, *args, **options):
        evidence_dir = settings.BASE_DIR / 'media' / 'migration_evidence'
        if options['snapshot']:
            snap_path = Path(options['snapshot']).resolve()
        else:
            snapshots = sorted(list(evidence_dir.glob("crm_db.snapshot.*")))
            if not snapshots:
                raise CommandError(f"No snapshot found in {evidence_dir}")
            snap_path = snapshots[-1]

        if not snap_path.exists():
            raise CommandError(f"Snapshot file not found: {snap_path}")

        rehearsal_db = options['rehearsal_db']
        pg_user = options['pg_user']
        pg_password = options['pg_password']
        pg_host = options['pg_host']
        pg_port = options['pg_port']

        self.stdout.write(f"--- STEP 1: Validating SQLite snapshot integrity: {snap_path} ---")
        conn = sqlite3.connect(str(snap_path))
        try:
            cur = conn.cursor()
            cur.execute("PRAGMA integrity_check;")
            res = cur.fetchall()
            cur.execute("SELECT count(*) FROM sqlite_master WHERE type='table';")
            tbl_count = cur.fetchone()[0]
        finally:
            conn.close()

        if not (len(res) == 1 and res[0][0] == 'ok'):
            raise CommandError(f"Snapshot SQLite integrity check failed: {res}")
        self.stdout.write(self.style.SUCCESS(f"Snapshot integrity PASSED: {tbl_count} tables verified."))

        self.stdout.write(f"--- STEP 2: Setting up isolated PostgreSQL database: {rehearsal_db} ---")
        admin_conn = psycopg.connect(
            dbname='postgres',
            user=pg_user,
            password=pg_password,
            host=pg_host,
            port=pg_port,
            autocommit=True
        )
        try:
            with admin_conn.cursor() as admin_cur:
                admin_cur.execute(f'DROP DATABASE IF EXISTS "{rehearsal_db}" WITH (FORCE);')
                admin_cur.execute(f'CREATE DATABASE "{rehearsal_db}";')
            self.stdout.write(f"Created isolated rehearsal database: {rehearsal_db}")
        finally:
            admin_conn.close()

        try:
            self.stdout.write("--- STEP 3: Applying Django migrations to isolated target ---")
            rehearsal_conf = settings.DATABASES['default'].copy()
            rehearsal_conf.update({
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': rehearsal_db,
                'USER': pg_user,
                'PASSWORD': pg_password,
                'HOST': pg_host,
                'PORT': pg_port,
                'OPTIONS': {},
                'CONN_MAX_AGE': 0,
                'AUTOCOMMIT': True,
                'TIME_ZONE': None,
                'ATOMIC_REQUESTS': False,
            })
            settings.DATABASES['restore_rehearsal'] = rehearsal_conf

            call_command('migrate', database='restore_rehearsal', interactive=False, verbosity=0)
            self.stdout.write(self.style.SUCCESS("Migrations applied cleanly to isolated rehearsal target."))

            self.stdout.write("--- STEP 4: Running data pipeline into isolated target ---")
            call_command(
                'migrate_to_postgres',
                snapshot=str(snap_path),
                pg_db=rehearsal_db,
                pg_user=pg_user,
                pg_password=pg_password,
                pg_host=pg_host,
                pg_port=pg_port,
                verbosity=0
            )
            self.stdout.write(self.style.SUCCESS("Data imported successfully into isolated target."))

            self.stdout.write("--- STEP 5: Running cutover validation against isolated target ---")
            call_command(
                'cutover_validate',
                snapshot=str(snap_path),
                pg_db=rehearsal_db,
                pg_user=pg_user,
                pg_password=pg_password,
                pg_host=pg_host,
                pg_port=pg_port
            )
            self.stdout.write(self.style.SUCCESS("Full content and relational validation PASSED on isolated target!"))

            timestamp_str = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
            proof_file = evidence_dir / f"restore_rehearsal_proof_{timestamp_str}.json"
            proof_data = {
                "schema_version": "1.0",
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "snapshot_file": str(snap_path.name),
                "rehearsal_target_db": rehearsal_db,
                "rehearsal_status": "RESTORE_VERIFIED",
                "checks_passed": [
                    "sqlite_pragma_integrity_check",
                    "isolated_pg_schema_migration",
                    "atomic_data_pipeline_import",
                    "cutover_validation_content_checksums",
                    "foreign_key_and_sequences_verified"
                ]
            }
            with open(proof_file, 'w', encoding='utf-8') as f:
                json.dump(proof_data, f, ensure_ascii=False, indent=2)

            self.stdout.write(self.style.SUCCESS(f"Recorded restore rehearsal proof at: {proof_file}"))

        finally:
            if not options['keep_db']:
                self.stdout.write(f"--- STEP 6: Cleaning up isolated database: {rehearsal_db} ---")
                try:
                    connections['restore_rehearsal'].close()
                except Exception:
                    pass

                admin_conn = psycopg.connect(
                    dbname='postgres',
                    user=pg_user,
                    password=pg_password,
                    host=pg_host,
                    port=pg_port,
                    autocommit=True
                )
                try:
                    with admin_conn.cursor() as admin_cur:
                        admin_cur.execute(f'DROP DATABASE IF EXISTS "{rehearsal_db}" WITH (FORCE);')
                    self.stdout.write(f"Dropped isolated database {rehearsal_db}")
                finally:
                    admin_conn.close()
