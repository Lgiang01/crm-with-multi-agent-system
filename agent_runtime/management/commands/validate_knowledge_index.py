import json
from django.core.management.base import BaseCommand, CommandError

from agent_runtime.services.graphrag import StagingValidationGate


class Command(BaseCommand):
    help = "Validates a staged GraphRAG KnowledgeIndexRun against 4 quality gate dimensions."

    def add_arguments(self, parser):
        parser.add_argument(
            '--run-id',
            type=str,
            required=True,
            help='UUID of the KnowledgeIndexRun to validate.'
        )
        parser.add_argument(
            '--json',
            action='store_true',
            help='Output validation evidence formatted as JSON.'
        )

    def handle(self, *args, **options):
        run_id = options['run_id']
        output_json = options.get('json', False)

        self.stdout.write(self.style.NOTICE(f"Validating KnowledgeIndexRun '{run_id}'..."))

        try:
            evidence = StagingValidationGate.evaluate_run(run_id)
        except LookupError as e:
            raise CommandError(str(e))

        verdict = evidence.get('overall_verdict', 'FAIL')
        eligible = evidence.get('eligible_for_cas_promotion', False)

        if output_json:
            self.stdout.write(json.dumps(evidence, indent=2))
        else:
            if verdict == 'PASS':
                self.stdout.write(self.style.SUCCESS(
                    f"Validation Result: {verdict}. Eligible for CAS promotion: {eligible}."
                ))
            else:
                self.stdout.write(self.style.ERROR(
                    f"Validation Result: {verdict}. Eligible for CAS promotion: {eligible}."
                ))

        return verdict
