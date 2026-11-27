from . import dates
from .models import Month


def run_jobs():
    """Runs every 15 min from the scheduler, safe to run twice."""
    dates.open_month()

    closed = 0
    for month in Month.objects.filter(closed=False):
        if dates.stage(month) in ("not_open", "ordering"):
            continue
        month.order_set.filter(status="cart").update(status="cancelled")
        month.closed = True
        month.save()
        closed += 1

    # no payment step, so passing the cutoff is what marks an order paid
    paid = 0
    for month in Month.objects.filter(closed=True):
        if dates.now() >= dates.cutoff(month):
            paid += month.order_set.filter(status="placed", paid=False).update(paid=True)

    return closed, paid
