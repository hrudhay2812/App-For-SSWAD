from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import SignUpForm


def signup(request):
    form = SignUpForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Account created. You can log in now.")
        return redirect("login")
    return render(request, "signup.html", {"form": form})