from datetime import datetime, time, timedelta

from django.utils import timezone

from .models import Month

CLOSE_DAY = 25
FEB_CLOSE_DAY = 23
CANCEL_CUTOFF_HOUR = 12
DELIVERY_DAY = 3


def now():
    return timezone.localtime()


def at(day, hour=0, minute=0, second=0):
    return timezone.make_aware(datetime.combine(day, time(hour, minute, second)))


def close_day(start):
    return FEB_CLOSE_DAY if start.month == 2 else CLOSE_DAY


def close_time(month):
    return at(month.start.replace(day=close_day(month.start)), 23, 59, 59)


def cutoff(month):
    day_after_close = month.start.replace(day=close_day(month.start)) + timedelta(days=1)
    return at(day_after_close, CANCEL_CUTOFF_HOUR)


def next_month(start):
    # day 28 is always in the same month
    return (start.replace(day=28) + timedelta(days=4)).replace(day=1)


def late_cancel_end(month):
    return at(next_month(month.start), 23, 59, 59)


def delivery_day(month):
    return next_month(month.start).replace(day=DELIVERY_DAY)


def stage(month, when=None):
    when = when or now()
    if when < at(month.start):
        return "not_open"
    if when <= close_time(month):
        return "ordering"
    if when < cutoff(month):
        return "free_cancel"
    if when <= late_cancel_end(month):
        return "late_cancel"
    return "locked"


def first_of_this_month():
    return now().date().replace(day=1)


def current_month():
    return Month.objects.filter(start=first_of_this_month()).first()


def open_month():
    """Get or create this month's row, carrying the costs over from last month."""
    first = first_of_this_month()
    defaults = {}
    last = Month.objects.filter(start__lt=first).order_by("-start").first()
    if last:
        defaults = {
            "fuel_price": last.fuel_price,
            "mpg": last.mpg,
            "loader_pay": last.loader_pay,
            "driver_pay": last.driver_pay,
        }
    month, _ = Month.objects.get_or_create(start=first, defaults=defaults)
    return month


def delivery_month():
    return Month.objects.filter(closed=True).order_by("-start").first()
