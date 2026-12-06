from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import BaseCommand

from store import dates
from store.models import Item, Profile, Warehouse

DEMO_PASSWORD = "root"
DEMO_FIRST_NAME = "8470"

DEMO_USERS = [
    ("admin", "owner"),
    ("customer", "customer"),
    ("customer2", "customer"),
    ("wholesaler", "wholesaler"),
    ("loader", "loader"),
    ("driver", "driver"),
]

# Fixed coordinates and miles so seeding works without calling the map services
WAREHOUSE = {"address": "1110 S 67th St, Omaha, 68182", "latitude": 41.2477, "longitude": -96.0161}
DEMO_ADDRESSES = {
    "customer": ("6001 Dodge St, Omaha, 68182", 41.2587, -96.0105, Decimal("1.6")),
    "customer2": ("1200 Douglas St, Omaha, 68102", 41.2585, -95.9318, Decimal("6.8")),
}


class Command(BaseCommand):
    help = "Add demo users, demo items, this month and the warehouse"

    def handle(self, *args, **options):
        if not Item.objects.exists():
            call_command("loaddata", "items")

        dates.open_month()

        if not Warehouse.objects.exists():
            Warehouse.objects.create(**WAREHOUSE)

        for username, role in DEMO_USERS:
            user, _ = User.objects.get_or_create(username=username)
            user.first_name = DEMO_FIRST_NAME
            # fake email for forgot password (.test emails don't go anywhere)
            user.email = f"{username}@sswad.test"
            user.set_password(DEMO_PASSWORD)
            user.is_staff = role == "owner"
            user.is_superuser = role == "owner"
            user.save()
            Profile.objects.update_or_create(user=user, defaults={"role": role})

        for username, (address, lat, lon, miles) in DEMO_ADDRESSES.items():
            Profile.objects.filter(user__username=username, address="").update(
                address=address, latitude=lat, longitude=lon, miles=miles,
            )

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
