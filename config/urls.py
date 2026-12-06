from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from django_ratelimit.decorators import ratelimit

from store import views

# at most 5 password-reset emails a minute from one IP address
reset_form = ratelimit(key="ip", rate="5/m", method="POST", block=True)(
    auth_views.PasswordResetView.as_view()
)

urlpatterns = [
    path("admin/", admin.site.urls),

    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("signup/", views.signup, name="signup"),

    #Forgot Password
    path("password-reset/", reset_form, name="password_reset"),
    path("password-reset/sent/", auth_views.PasswordResetDoneView.as_view(), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(), name="password_reset_complete"),

    path("", views.home, name="home"),

    path("shop/", views.shop, name="shop"),
    path("cart/", views.cart, name="cart"),
    path("checkout/", views.checkout, name="checkout"),
    path("orders/", views.my_orders, name="my_orders"),
    path("orders/<int:order_id>/cancel/", views.cancel_order, name="cancel_order"),
    path("orders/<int:order_id>/modify/", views.modify_order, name="modify_order"),
    path("address/", views.address, name="address"),
    path("card/", views.card, name="card"),

    path("owner/", views.owner, name="owner"),
    path("wholesaler/", views.wholesaler, name="wholesaler"),
    path("load/", views.load_list, name="load_list"),
    path("delivery/", views.delivery_list, name="delivery_list"),
]
