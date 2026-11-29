from django.db.models import Sum

from . import dates, orders


def role_of(user):
    if not user.is_authenticated:
        return ""
    if hasattr(user, "profile"):
        return user.profile.role
    return "owner" if user.is_superuser else ""


def top_bar(request):
    role = role_of(request.user)
    count = 0
    if role == "customer":
        month = dates.current_month()
        cart = orders.get_cart(request.user, month) if month else None
        if cart:
            count = cart.lines.aggregate(total=Sum("qty"))["total"] or 0
    return {"role": role, "cart_count": count}
