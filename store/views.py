from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render

from .context import role_of
from .forms import SignUpForm

HOME_PAGES = {
    "customer": "shop",
    "owner": "owner",
    "wholesaler": "wholesaler",
    "loader": "load_list",
    "driver": "delivery_list",
}


@login_required
def home(request):
    page = HOME_PAGES.get(role_of(request.user))
    if page is None:
        raise PermissionDenied
    return redirect(page)


def signup(request):
    form = SignUpForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Account created. You can log in now.")
        return redirect("login")
    return render(request, "signup.html", {"form": form})