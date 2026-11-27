from django.core.management.base import BaseCommand

from store.jobs import run_jobs


class Command(BaseCommand):
    help = "Open this month, close past months, mark placed orders paid"

    def handle(self, *args, **options):
        closed, paid = run_jobs()
        self.stdout.write(f"Closed {closed} month(s), marked {paid} order(s) paid.")
