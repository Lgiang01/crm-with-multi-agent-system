from django.core.management.base import BaseCommand, CommandError

from agent_runtime.services.graphrag import (
    CASPromotionService,
    StagingValidationNotPassedError,
    VersionTokenMismatchError,
)


class Command(BaseCommand):
    help = "Promotes a validated KnowledgeIndexRun atomically using CAS version token matching."

    def add_arguments(self, parser):
        parser.add_argument(
            '--run-id',
            type=str,
            required=True,
            help='UUID of the validated KnowledgeIndexRun to promote.'
        )
        parser.add_argument(
            '--scope',
            type=str,
            default='global',
            help='Retrieval partition scope (default: global).'
        )
        parser.add_argument(
            '--expected-token',
            type=str,
            default=None,
            help='Expected CAS version_token for optimistic concurrency check.'
        )
        parser.add_argument(
            '--actor',
            type=str,
            default='cli_operator',
            help='Username of the operator triggering promotion.'
        )

    def handle(self, *args, **options):
        run_id = options['run_id']
        scope = options['scope']
        expected_token = options.get('expected_token')
        actor = options.get('actor', 'cli_operator')

        self.stdout.write(self.style.NOTICE(
            f"Promoting KnowledgeIndexRun '{run_id}' for scope '{scope}'..."
        ))

        try:
            result = CASPromotionService.promote_run(
                index_run_id=run_id,
                scope=scope,
                expected_version_token=expected_token,
                actor_username=actor,
            )
            self.stdout.write(self.style.SUCCESS(
                f"Successfully promoted run {run_id} to ACTIVE! "
                f"Scope: '{scope}', Version: v{result['version']}, New Token: {result['new_version_token']}."
            ))
            return result['new_version_token']

        except VersionTokenMismatchError as e:
            raise CommandError(f"CAS Conflict: {e}")
        except StagingValidationNotPassedError as e:
            raise CommandError(f"Validation Gate Violation: {e}")
        except LookupError as e:
            raise CommandError(f"Lookup Error: {e}")
        except Exception as e:
            raise CommandError(f"Promotion failed: {e}")
