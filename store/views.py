import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit

from . import dates, maps, orders
from .context import role_of
from .forms import AddressForm, MonthForm, SignUpForm, StockFormSet
from .models import Item, Order, OrderLine, Profile, Warehouse
from .pricing import all_prices, route_miles

# writes to logs/security.log
security_log = logging.getLogger("store.security")

HOME_PAGES = {
    "customer": "shop",
    "owner": "owner",
    "wholesaler": "wholesaler",
    "loader": "load_list",
    "driver": "delivery_list",
}


def role_required(*roles):
    """Wrong role raises 403, plain user_passes_test would send a logged-in user back to the login page."""
    def check(user):
        if role_of(user) in roles:
            return True
        security_log.warning(f"Access denied for {user.username} (role: {role_of(user)})")
        raise PermissionDenied

    def decorator(view):
        return login_required(user_passes_test(check)(view))

    return decorator


@login_required
def home(request):
    page = HOME_PAGES.get(role_of(request.user))
    if page is None:
        raise PermissionDenied
    return redirect(page)


# only 5 sign-ups a minute from one IP, so a bot can't make lots of accounts
@ratelimit(key="ip", rate="5/m", method="POST", block=True)
def signup(request):
    form = SignUpForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Account created. You can log in now.")
        return redirect("login")
    return render(request, "signup.html", {"form": form})


# shown when a rate limit is hit
def too_many_requests(request, exception):
    ip = request.META.get("REMOTE_ADDR")
    security_log.warning(f"Too many requests on {request.path} from {ip}")
    return render(request, "too_many.html", status=429)


def update_cart_from_post(request, month):
    try:
        orders.set_qty(request.user, month, int(request.POST["item"]), int(request.POST["qty"]))
    except (KeyError, ValueError):
        messages.error(request, "Enter a whole number.")
    except orders.RuleError as e:
        messages.error(request, str(e))


@role_required("customer")
def shop(request):
    month = dates.current_month()
    if month is None:
        return render(request, "shop.html", {"month": None})

    if request.method == "POST":
        update_cart_from_post(request, month)
        return redirect("shop")

    cart = orders.get_cart(request.user, month)
    in_cart = dict(cart.lines.values_list("item_id", "qty")) if cart else {}

    tiles = []
    for item_id, p in all_prices(month).items():
        if p["ok"]:
            tiles.append({**p, "qty": in_cart.get(item_id, 0)})

    return render(request, "shop.html", {
        "month": month,
        "tiles": tiles,
        "open": dates.stage(month) == "ordering",
        "closes": dates.close_time(month),
        "delivery": dates.delivery_day(month),
    })


@role_required("customer")
def cart(request):
    month = dates.current_month()
    if month is None:
        return render(request, "cart.html", {"cart": None})

    if request.method == "POST":
        update_cart_from_post(request, month)
        return redirect("cart")

    return render(request, "cart.html", {
        "cart": orders.get_cart(request.user, month),
        "open": dates.stage(month) == "ordering",
    })


@role_required("customer")
def checkout(request):
    month = dates.current_month()
    cart = orders.get_cart(request.user, month) if month else None
    if cart is None or not cart.lines.exists():
        return redirect("cart")

    if request.method == "POST":
        try:
            orders.place(request.user, month)
            messages.success(request, "Order placed. You'll find it under My orders.")
            return redirect("my_orders")
        except orders.RuleError as e:
            messages.error(request, str(e))

    return render(request, "checkout.html", {"cart": cart, "profile": request.user.profile})


@role_required("customer")
def my_orders(request):
    rows = []
    for order in Order.objects.filter(customer=request.user).exclude(status="cart").order_by("-id"):
        rows.append({
            "order": order,
            "can_cancel": orders.can_cancel_order(order),
            "can_modify": any(orders.can_cancel_line(line) for line in order.lines.all()),
        })
    return render(request, "orders.html", {"rows": rows})


@require_POST
@role_required("customer")
def cancel_order(request, order_id):
    order = get_object_or_404(Order, id=order_id, customer=request.user)
    try:
        orders.cancel_order(order)
        messages.success(request, "Order cancelled.")
    except orders.RuleError as e:
        messages.error(request, str(e))
    return redirect("my_orders")


@role_required("customer")
def modify_order(request, order_id):
    order = get_object_or_404(Order, id=order_id, customer=request.user)
    if order.status != "placed":
        messages.error(request, "This order can't be changed any more.")
        return redirect("my_orders")

    if request.method == "POST":
        line = get_object_or_404(OrderLine, id=request.POST.get("line"), order=order)
        try:
            if request.POST.get("remove"):
                orders.cancel_line(line)
                messages.success(request, f"{line.item.name} removed.")
            else:
                orders.change_qty(line, int(request.POST["qty"]))
        except (KeyError, ValueError):
            messages.error(request, "Enter a whole number.")
        except orders.RuleError as e:
            messages.error(request, str(e))

        order.refresh_from_db()
        if order.status == "cancelled":
            return redirect("my_orders")
        return redirect("modify_order", order_id=order.id)

    rows = []
    for line in order.lines.filter(cancelled=False):
        rows.append({"line": line, "can_remove": orders.can_cancel_line(line)})
    return render(request, "modify.html", {
        "order": order,
        "rows": rows,
        "can_change": dates.stage(order.month) == "ordering",
    })


@role_required("customer")
def address(request):
    profile = request.user.profile
    form = AddressForm(request.POST or None)

    if form.is_valid():
        depot = Warehouse.objects.first()
        full = form.full_address()
        try:
            if depot is None:
                raise maps.MapError("The warehouse hasn't been set yet.")
            lat, lon = maps.find(full)
            profile.miles = maps.road_miles(depot.latitude, depot.longitude, lat, lon)
            profile.address = full
            profile.latitude = lat
            profile.longitude = lon
            profile.save()
            messages.success(request, "Address saved.")
            return redirect("address")
        except maps.MapError as e:
            form.add_error(None, str(e))

    return render(request, "address.html", {"form": form, "profile": profile})


@role_required("customer")
def card(request):
    return render(request, "card.html")


def ordered_units(month):
    rows = (
        OrderLine.objects.filter(order__month=month, order__status="placed", cancelled=False)
        .values("item")
        .annotate(total=Sum("qty"))
    )
    units = {}
    for row in rows:
        units[row["item"]] = row["total"]
    return units


def save_warehouse(request, form):
    full = form.full_address()
    lat, lon = maps.find(full)
    depot = Warehouse.objects.first() or Warehouse()
    depot.address = full
    depot.latitude = lat
    depot.longitude = lon
    depot.save()

    # update saved distances
    failed = 0
    for profile in Profile.objects.filter(role="customer", latitude__isnull=False):
        try:
            profile.miles = maps.road_miles(lat, lon, profile.latitude, profile.longitude)
        except maps.MapError:
            profile.miles = None
            failed += 1
        profile.save()

    if failed:
        messages.error(request, f"{failed} customer address(es) could not be measured.")


@role_required("owner")
def owner(request):
    month = dates.current_month()
    if month is None:
        return render(request, "owner.html", {"month": None})

    warehouse_form = AddressForm(prefix="w")
    cost_form = MonthForm(instance=month)

    if request.method == "POST":
        if request.POST.get("which") == "warehouse":
            warehouse_form = AddressForm(request.POST, prefix="w")
            if warehouse_form.is_valid():
                try:
                    save_warehouse(request, warehouse_form)
                    messages.success(request, "Warehouse saved. Prices updated.")
                    return redirect("owner")
                except maps.MapError as e:
                    warehouse_form.add_error(None, str(e))
        else:
            cost_form = MonthForm(request.POST, instance=month)
            if cost_form.is_valid():
                cost_form.save()
                messages.success(request, "Costs saved. Prices updated.")
                return redirect("owner")

    ordered = ordered_units(month)
    rows = []
    for item_id, p in all_prices(month).items():
        units = ordered.get(item_id, 0)
        rows.append({**p, "units": units, "to_buy": max(units - p["item"].depot_stock, 0)})

    return render(request, "owner.html", {
        "month": month,
        "rows": rows,
        "warehouse_form": warehouse_form,
        "cost_form": cost_form,
        "depot": Warehouse.objects.first(),
        "miles": route_miles(),
        "stage": dates.stage(month),
    })


@role_required("wholesaler")
def wholesaler(request):
    items = Item.objects.filter(active=True).order_by("name")
    formset = StockFormSet(request.POST or None, queryset=items)

    if formset.is_valid():
        formset.save()
        messages.success(request, "Stock saved.")
        return redirect("wholesaler")

    month = dates.current_month()
    ordered = ordered_units(month) if month else {}
    for form in formset:
        item = form.instance
        form.needed = max(ordered.get(item.id, 0) - item.depot_stock, 0)

    return render(request, "wholesaler.html", {"formset": formset, "month": month})


def paid_stops(month):
    return (
        Order.objects.filter(month=month, paid=True)
        .exclude(status="cancelled")
        .select_related("customer")
        .prefetch_related("lines__item")
        .order_by("miles", "id")
    )


@role_required("loader", "owner")
def load_list(request):
    month = dates.delivery_month()

    if request.method == "POST":
        line = get_object_or_404(OrderLine, id=request.POST.get("line"), order__month=month)
        item = line.item
        if not line.loaded and item.depot_stock < line.qty:
            # ticking used to stop at 0, so un-ticking then added stock that was never there
            messages.error(request, f"Only {item.depot_stock} {item.name} left in the depot.")
            return redirect("load_list")

        line.loaded = not line.loaded
        line.save()
        item.depot_stock += -line.qty if line.loaded else line.qty
        item.save()
        return redirect("load_list")

    # load the farthest stops first
    stops = list(paid_stops(month))[::-1] if month else []
    return render(request, "load_list.html", {"month": month, "stops": stops})


@role_required("driver", "owner")
def delivery_list(request):
    month = dates.delivery_month()

    if request.method == "POST":
        order = get_object_or_404(Order, id=request.POST.get("order"), month=month, paid=True)
        order.status = "delivered" if request.POST.get("result") == "delivered" else "not_delivered"
        order.save()
        return redirect("delivery_list")

    stops = paid_stops(month) if month else []
    return render(request, "delivery_list.html", {"month": month, "stops": stops})
