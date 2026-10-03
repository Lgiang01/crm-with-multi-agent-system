import logging
import time
from django.core.management.base import BaseCommand
from agent_runtime.outbox.dispatcher import DispatcherWorker

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Run transactional outbox event dispatcher worker with safe leasing and zombie recovery."

    def add_arguments(self, parser):
        parser.add_argument(
            '--once',
            action='store_true',
            dest='once',
            default=False,
            help='Run a single dispatch cycle (including zombie recovery) and exit.'
        )
        parser.add_argument(
            '--lease-duration',
            type=int,
            dest='lease_duration',
            default=60,
            help='Lease duration in seconds (default: 60).'
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            dest='batch_size',
            default=50,
            help='Batch size of events to process per iteration (default: 50).'
        )
        parser.add_argument(
            '--max-retries',
            type=int,
            dest='max_retries',
            default=5,
            help='Maximum number of dispatch retries before dead letter queue (default: 5).'
        )
        parser.add_argument(
            '--sleep-interval',
            type=float,
            dest='sleep_interval',
            default=1.0,
            help='Sleep interval in seconds when idle (default: 1.0).'
        )

    def handle(self, *args, **options):
        once = options['once']
        lease_duration = options['lease_duration']
        batch_size = options['batch_size']
        max_retries = options['max_retries']
        sleep_interval = options['sleep_interval']

        worker = DispatcherWorker(
            batch_size=batch_size,
            lease_duration=lease_duration,
            max_retries=max_retries,
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Starting Outbox Dispatcher (once={once}, lease_duration={lease_duration}s, batch_size={batch_size})"
            )
        )

        if once:
            cycle = worker.run_once()
            self.stdout.write(
                self.style.SUCCESS(
                    f"Outbox Dispatcher cycle complete: recovered={cycle.recovered_count}, "
                    f"dead_letter_recovered={cycle.dead_letter_recovery_count}, "
                    f"processed={cycle.processed_count}, failed={cycle.failed_count}, "
                    f"dead_letter={cycle.dead_letter_count}"
                )
            )
            return

        try:
            while True:
                cycle = worker.run_once()
                if cycle.total_activity == 0:
                    time.sleep(sleep_interval)
                else:
                    self.stdout.write(
                        f"Cycle activity: recovered={cycle.recovered_count}, "
                        f"processed={cycle.processed_count}, failed={cycle.failed_count}, "
                        f"dead_letter={cycle.dead_letter_count}"
                    )
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("Outbox Dispatcher stopped by operator."))
