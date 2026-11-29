from decimal import Decimal


from auditlog.registry import auditlog
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models


class Profile(models.Model):
    ROLE_CHOICES = [
        ("customer", "Customer"),
        ("owner", "Owner"),
        ("wholesaler", "Wholesaler"),
        ("loader", "Loading agent"),
        ("driver", "Delivery agent"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="customer")
    address = models.CharField(max_length=200, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    miles = models.DecimalField(
        max_digits=6, decimal_places=1, null=True, blank=True,
        help_text="One-way road miles from the warehouse",
    )

    def __str__(self):
        return f"{self.user.username} ({self.role})"
class Item(models.Model):
    name = models.CharField(max_length=100)
    picture = models.CharField(max_length=100, default="box.png", help_text="File name in static/img/items")
    unit = models.CharField(max_length=50)
    store_price = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    wholesale_price = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    weight = models.DecimalField(max_digits=6, decimal_places=2, help_text="Pounds per unit", validators=[MinValueValidator(Decimal("0"))])
    load_minutes = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    carry_minutes = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    shipping = models.DecimalField(
        max_digits=8, decimal_places=2, default=0, help_text="Wholesaler shipping per unit", validators=[MinValueValidator(Decimal("0"))],
    )
    expected_qty = models.PositiveIntegerField(default=10, help_text="Expected units this month, used for the van weight")
    depot_stock = models.PositiveIntegerField(default=0)
    wholesaler_stock = models.PositiveIntegerField(default=0)
    cancellable = models.BooleanField(default=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

class Month(models.Model):
    start = models.DateField(unique=True)
    fuel_price = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("3.20"), validators=[MinValueValidator(Decimal("0"))],
    )
    # MPG is divided by in the fuel share, so it has to stay above 0
    mpg = models.DecimalField(
        "Van MPG", max_digits=5, decimal_places=2, default=Decimal("16"), validators=[MinValueValidator(Decimal("0.1"))],
    )
    loader_pay = models.DecimalField(
        max_digits=6, decimal_places=2, default=Decimal("18"), validators=[MinValueValidator(Decimal("0"))],
    )
    driver_pay = models.DecimalField(
        max_digits=6, decimal_places=2, default=Decimal("18"), validators=[MinValueValidator(Decimal("0"))],
    )
    closed = models.BooleanField(default=False)

    def __str__(self):
        return self.start.strftime("%B %Y")


class Warehouse(models.Model):
    address = models.CharField(max_length=200)
    latitude = models.FloatField()
    longitude = models.FloatField()

    def __str__(self):
        return self.address

class Order(models.Model):
    STATUS_CHOICES = [
        ("cart", "In cart"),
        ("placed", "Placed"),
        ("cancelled", "Cancelled"),
        ("delivered", "Delivered"),
        ("not_delivered", "Not delivered"),
    ]

    customer = models.ForeignKey(User, on_delete=models.CASCADE)
    month = models.ForeignKey(Month, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="cart")
    paid = models.BooleanField(default=False)
    address = models.CharField(max_length=200, blank=True)
    miles = models.DecimalField(max_digits=6, decimal_places=1, null=True, blank=True)

    def __str__(self):
        return f"Order {self.id} by {self.customer.username}"

    def total(self):
        total = Decimal("0.00")
        for line in self.lines.filter(cancelled=False):
            total += line.subtotal
        return total


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(Item, on_delete=models.PROTECT)
    qty = models.PositiveIntegerField()
    # Snapshot of the numbers when the item was added, so editing
    # the item later doesn't change orders that already exist.
    price = models.DecimalField(max_digits=8, decimal_places=2)
    cost = models.DecimalField(max_digits=8, decimal_places=2)
    profit = models.DecimalField(max_digits=8, decimal_places=2)
    cancelled = models.BooleanField(default=False)
    refund = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    loaded = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.qty} x {self.item.name}"

    @property
    def subtotal(self):
        return self.price * self.qty


# every change to these goes into the audit log, which the admin can read but not edit or delete
auditlog.register(Item)
auditlog.register(Month)
auditlog.register(Profile, include_fields=["role"])
auditlog.register(OrderLine, include_fields=["loaded", "qty", "cancelled"])
