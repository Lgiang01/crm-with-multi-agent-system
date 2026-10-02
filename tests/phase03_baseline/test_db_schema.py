"""
Phase 03 Baseline - Database Schema & Structural Invariants Characterisation.
Verifies:
- All Django migrations are applied across all apps.
- Core public tables exist (crm_*, tasks_*, common_*, auth_*).
- Invariant TASK-01: tasks_task has NO department / department_id column.
- Invariant REQ-02 / DEAL-03: crm_request and crm_deal relational foreign keys, Output intermediary.
- Migration baseline: crm 0013_add_pgvector_extension applied.
"""
from django.db import connection
from django.db.migrations.loader import MigrationLoader
from django.db.migrations.recorder import MigrationRecorder
from django.test import TestCase


class DatabaseSchemaBaselineTestCase(TestCase):
    def test_all_migrations_applied(self):
        """Verifies that all migrations across all registered apps are applied."""
        loader = MigrationLoader(connection)
        graph = loader.graph

        applied_migrations = MigrationRecorder(connection).applied_migrations()

        # Find unapplied migrations
        unapplied = []
        for key in graph.nodes.keys():
            if key not in applied_migrations:
                unapplied.append(f"{key[0]}.{key[1]}")

        self.assertEqual(
            len(unapplied), 0,
            f"Found unapplied migrations before Phase 03 Control Plane: {unapplied}"
        )

    def test_core_public_tables_presence(self):
        """Verifies presence of core Phase 02 tables in the database."""
        with connection.cursor() as cursor:
            tables = set(connection.introspection.table_names(cursor))

        expected_tables = [
            'auth_user',
            'auth_group',
            'common_department',
            'common_userprofile',
            'crm_city',
            'crm_closingreason',
            'crm_company',
            'crm_contact',
            'crm_country',
            'crm_crmemail',
            'crm_currency',
            'crm_deal',
            'crm_lead',
            'crm_output',
            'crm_payment',
            'crm_product',
            'crm_request',
            'crm_request_products',
            'crm_stage',
            'tasks_project',
            'tasks_task',
            'tasks_task_responsible',
            'tasks_taskstage',
        ]

        for table in expected_tables:
            self.assertIn(
                table, tables,
                f"Core table '{table}' is missing from database schema!"
            )

    def test_db_invariant_task_has_no_department_column_task01(self):
        """
        TASK-01: TaskBase has NO department field.
        Assert neither 'department' nor 'department_id' column exists in tasks_task.
        """
        with connection.cursor() as cursor:
            columns = [
                col.name for col in connection.introspection.get_table_description(cursor, 'tasks_task')
            ]

        self.assertNotIn('department', columns, "Invariant violation: tasks_task has 'department' column!")
        self.assertNotIn('department_id', columns, "Invariant violation: tasks_task has 'department_id' column!")

    def test_db_invariant_request_columns(self):
        """Verifies Request table schema columns required by Phase 02 services."""
        with connection.cursor() as cursor:
            columns = set(
                col.name for col in connection.introspection.get_table_description(cursor, 'crm_request')
            )

        expected_cols = {'id', 'request_for', 'deal_id', 'pending', 'duplicate', 'case', 'ticket', 'department_id'}
        for col in expected_cols:
            self.assertIn(col, columns, f"crm_request missing required column: {col}")

    def test_db_invariant_deal_columns(self):
        """Verifies Deal table schema columns required by Phase 02 services."""
        with connection.cursor() as cursor:
            columns = set(
                col.name for col in connection.introspection.get_table_description(cursor, 'crm_deal')
            )

        expected_cols = {'id', 'name', 'request_id', 'stage_id', 'closing_reason_id', 'win_closing_date', 'ticket', 'active'}
        for col in expected_cols:
            self.assertIn(col, columns, f"crm_deal missing required column: {col}")

    def test_db_invariant_output_intermediary_deal03(self):
        """
        DEAL-03: Deal links Product via Output intermediary table.
        Asserts Output has deal_id and product_id, and NO direct crm_deal_products table exists.
        """
        with connection.cursor() as cursor:
            tables = set(connection.introspection.table_names(cursor))
            columns = set(
                col.name for col in connection.introspection.get_table_description(cursor, 'crm_output')
            )

        self.assertIn('deal_id', columns)
        self.assertIn('product_id', columns)
        self.assertIn('quantity', columns)

        # Assert no direct M2M crm_deal_products table
        self.assertNotIn('crm_deal_products', tables)

    def test_pgvector_migration_baseline(self):
        """Verifies crm 0013_add_pgvector_extension migration is in applied migrations."""
        applied_migrations = MigrationRecorder(connection).applied_migrations()
        self.assertIn(('crm', '0013_add_pgvector_extension'), applied_migrations)
