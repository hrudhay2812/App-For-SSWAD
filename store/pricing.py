from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Sum

from .models import Item, Profile

CENT = Decimal("0.01")
CUSTOMER_SHARE = Decimal("0.5")
LATE_CANCEL_FEE = Decimal("0.10")


def to_cents(amount):
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def route_miles():
    """Round trip from the warehouse to every customer with a measured address."""
    one_way = Profile.objects.filter(role="customer").aggregate(total=Sum("miles"))["total"]
    return (one_way or Decimal("0")) * 2


def van_weight(items):
    weight = Decimal("0")
    for item in items:
        weight += item.weight * item.expected_qty
    return weight


def item_price(item, month, miles, total_weight):
    if total_weight and month.mpg:
        fuel = miles / month.mpg * month.fuel_price * item.weight / total_weight
    else:
        fuel = Decimal("0")

    loading = item.load_minutes * month.loader_pay / 60
    carrying = item.carry_minutes * month.driver_pay / 60
    cost = fuel + loading + carrying + item.shipping
    margin = item.store_price - item.wholesale_price - cost

    # cost stays unrounded here, rounding it first puts some prices a cent off (dal came out 5.26)
    price = to_cents(item.store_price - CUSTOMER_SHARE * margin)
    profit = price - item.wholesale_price - cost

    return {
        "item": item,
        "cost": to_cents(cost),
        "price": price,
        "saving": item.store_price - price,
        "profit": to_cents(profit),
        "ok": margin > 0,
    }


def all_prices(month):
    items = list(Item.objects.filter(active=True).order_by("name"))
    miles = route_miles()
    total_weight = van_weight(items)
    prices = {}
    for item in items:
        prices[item.id] = item_price(item, month, miles, total_weight)
    return prices


def late_refund(line):
    per_unit = line.price - line.cost - LATE_CANCEL_FEE * line.profit
    return to_cents(max(per_unit * line.qty, Decimal("0")))
