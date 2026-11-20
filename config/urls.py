from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from store import views

urlpatterns = [
    path("admin/", admin.site.urls),

    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("signup/", views.signup, name="signup"),

    path("", views.home, name="home"),
]