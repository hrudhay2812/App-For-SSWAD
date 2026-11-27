import logging
from datetime import timedelta

from apscheduler.schedulers.blocking import BlockingScheduler
from django.core.management.base import BaseCommand
from django.utils import timezone

from store.jobs import run_jobs

logger = logging.getLogger(__name__)


def safe_run_jobs():
    try:
        closed, paid = run_jobs()
        print(f"Monthly jobs: closed {closed} month(s), marked {paid} order(s) paid")
    except Exception:
        logger.exception("Monthly jobs failed")


class Command(BaseCommand):
    help = "Run the monthly jobs every 15 minutes"

    def handle(self, *args, **options):
        scheduler = BlockingScheduler(timezone="America/Chicago")
        # let the web app start first
        scheduler.add_job(
            safe_run_jobs, "interval", minutes=15,
            next_run_time=timezone.now() + timedelta(minutes=1),
        )
        self.stdout.write("Scheduler started.")
        scheduler.start()
