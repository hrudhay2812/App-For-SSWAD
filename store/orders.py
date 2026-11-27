from django.db.models import Sum

from . import dates
from .models import Order, OrderLine
from .pricing import all_prices, late_refund


class RuleError(Exception):
    pass


def get_cart(user, month):
    return Order.objects.filter(customer=user, month=month, status="cart").first()


def units_left(item, month, line=None):
    taken = OrderLine.objects.filter(
        item=item,
        order__month=month,
        order__status__in=["cart", "placed"],
        cancelled=False,
    )
    if line is not None:
        taken = taken.exclude(pk=line.pk)
    totals = taken.aggregate(total=Sum("qty"))
    taken_qty = totals["total"] or 0
    return max(item.depot_stock + item.wholesaler_stock - taken_qty, 0)


def check_stock(item, month, qty, line=None):
    left = units_left(item, month, line)
    if qty > left:
        raise RuleError(f"Only {left} left this month")


def set_qty(user, month, item_id, qty):
    """Only the item id and qty come from the browser."""
    if dates.stage(month) != "ordering":
        raise RuleError("Ordering for this month is closed.")
    if qty < 0:
        raise RuleError("Enter 0 or more.")

    p = all_prices(month).get(item_id)
    if p is None or not p["ok"]:
        raise RuleError("This item is not for sale.")
    item = p["item"]

    cart, _ = Order.objects.get_or_create(customer=user, month=month, status="cart")
    line = cart.lines.filter(item=item).first()

    if qty == 0:
        if line:
            line.delete()
        return cart

    check_stock(item, month, qty, line)

    if line is None:
        line = OrderLine(order=cart, item=item, price=p["price"], cost=p["cost"], profit=p["profit"])
    line.qty = qty
    line.save()
    return cart


def place(user, month):
    if dates.stage(month) != "ordering":
        raise RuleError("Ordering for this month is closed.")

    cart = get_cart(user, month)
    if cart is None or not cart.lines.exists():
        raise RuleError("Your cart is empty.")

    profile = user.profile
    if not profile.address or profile.miles is None:
        raise RuleError("Add your address on the Address page first.")

    cart.address = profile.address
    cart.miles = profile.miles
    cart.status = "placed"
    cart.save()
    return cart


def change_qty(line, qty):
    order = line.order
    if order.status != "placed" or line.cancelled:
        raise RuleError("This item is locked.")
    if dates.stage(order.month) != "ordering":
        raise RuleError("Ordering for this month is closed.")
    if qty < 1:
        raise RuleError("Use the trash button to remove an item.")

    check_stock(line.item, order.month, qty, line)
    line.qty = qty
    line.save()


def can_cancel_order(order):
    return order.status == "placed" and dates.stage(order.month) in ("ordering", "free_cancel")


def cancel_order(order):
    if not can_cancel_order(order):
        raise RuleError("The free cancel time is over.")

    for line in order.lines.filter(cancelled=False):
        line.cancelled = True
        line.refund = line.subtotal
        line.save()

    order.status = "cancelled"
    order.save()


def can_cancel_line(line):
    if line.cancelled or line.order.status != "placed":
        return False
    stage = dates.stage(line.order.month)
    if stage in ("ordering", "free_cancel"):
        return True
    return stage == "late_cancel" and line.item.cancellable


def cancel_line(line):
    if not can_cancel_line(line):
        raise RuleError("This item can't be cancelled now.")

    if dates.stage(line.order.month) == "late_cancel":
        line.refund = late_refund(line)
    else:
        line.refund = line.subtotal
    line.cancelled = True
    line.save()

    order = line.order
    if not order.lines.filter(cancelled=False).exists():
        order.status = "cancelled"
        order.save()
    return line.refund
