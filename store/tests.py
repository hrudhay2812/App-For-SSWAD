from datetime import date, datetime
from decimal import Decimal
from unittest import mock

import requests
from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from . import maps, orders
from .dates import close_day, delivery_day
from .jobs import run_jobs
from .models import Item, Month, Order, OrderLine, Profile
from .orders import RuleError, check_stock
from .pricing import all_prices, item_price, late_refund

PASSWORD = "Blue-Ocean-Van-77"
D = Decimal


def make_month():
    return Month(start=date(2026, 11, 1), fuel_price=D("3.20"), mpg=D("16"), loader_pay=D("18"), driver_pay=D("18"))


def make_item(**fields):
    defaults = {
        "name": "Rice", "unit": "10 lb", "store_price": D("20.00"), "wholesale_price": D("12.00"),
        "weight": D("10"), "load_minutes": D("1"), "carry_minutes": D("1.5"), "shipping": D("0.50"),
    }
    defaults.update(fields)
    return Item(**defaults)


def chicago(year, month, day, hour=0, minute=0):
    return timezone.make_aware(datetime(year, month, day, hour, minute))


# times in November 2026 for each ordering stage
ORDERING = chicago(2026, 11, 10, 12)
FREE_CANCEL = chicago(2026, 11, 26, 9)
LATE_CANCEL = chicago(2026, 11, 27, 15)


# ---------- sign-up, login, access ----------

class SignUpTests(TestCase):
    def test_signup_always_makes_a_customer(self):
        self.client.post("/signup/", {
            "username": "newbie",
            "first_name": "Sam",
            "password1": PASSWORD,
            "password2": PASSWORD,
            "role": "owner",
        })
        self.assertEqual(User.objects.get(username="newbie").profile.role, "customer")

    def test_signup_with_mismatched_passwords_creates_no_user(self):
        response = self.client.post("/signup/", {
            "username": "newbie",
            "first_name": "Sam",
            "password1": PASSWORD,
            "password2": "something-else-99",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="newbie").exists())

    def test_signup_refuses_a_common_password(self):
        self.client.post("/signup/", {
            "username": "newbie",
            "first_name": "Sam",
            "password1": "password123",
            "password2": "password123",
        })
        self.assertFalse(User.objects.filter(username="newbie").exists())


class LoginTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(username="cust", password=PASSWORD)
        Profile.objects.create(user=user, role="customer")

    def test_right_password_logs_in(self):
        self.client.post("/login/", {"username": "cust", "password": PASSWORD})
        self.assertIn("_auth_user_id", self.client.session)

    def test_wrong_password_shows_an_error(self):
        response = self.client.post("/login/", {"username": "cust", "password": "wrong-one"})
        self.assertContains(response, "Wrong username or password")
        self.assertNotIn("_auth_user_id", self.client.session)


class AccessTests(TestCase):
    def test_logged_out_user_is_sent_to_login(self):
        response = self.client.get("/")
        self.assertRedirects(response, "/login/?next=/", fetch_redirect_response=False)

    def test_user_without_a_role_gets_403(self):
        user = User.objects.create_user(username="norole", password=PASSWORD)
        self.client.force_login(user)
        self.assertEqual(self.client.get("/").status_code, 403)


# ---------- prices and calendar ----------

class PricingTests(TestCase):
    def test_worked_example(self):
        # brief section 5: 40 route miles, 2,000 lb on the van
        rice = item_price(make_item(), make_month(), D("40"), D("2000"))
        self.assertEqual(rice["cost"], D("1.29"))
        self.assertEqual(rice["price"], D("16.65"))
        self.assertEqual(rice["profit"], D("3.36"))

    def test_dal_price_not_a_cent_off(self):
        # rounding the cost to 0.51 before the price gave 5.26
        dal = make_item(name="Dal", store_price=D("6.00"), wholesale_price=D("4.00"), weight=D("2"),
                        load_minutes=D("0.5"), carry_minutes=D("0.5"), shipping=D("0.20"))
        dal = item_price(dal, make_month(), D("40"), D("2000"))
        self.assertEqual(dal["price"], D("5.25"))
        self.assertEqual(dal["profit"], D("0.74"))

    def test_item_with_no_margin_is_not_for_sale(self):
        water = item_price(make_item(store_price=D("5.00"), wholesale_price=D("4.90")), make_month(), D("40"), D("2000"))
        self.assertFalse(water["ok"])

    def test_late_refund(self):
        line = OrderLine(price=D("16.65"), cost=D("1.29"), profit=D("3.36"), qty=1)
        self.assertEqual(late_refund(line), D("15.02"))


class CalendarTests(TestCase):
    def test_february_closes_on_the_23rd(self):
        self.assertEqual(close_day(date(2027, 2, 1)), 23)
        self.assertEqual(close_day(date(2026, 11, 1)), 25)

    def test_december_delivers_on_january_3rd(self):
        self.assertEqual(delivery_day(Month(start=date(2026, 12, 1))), date(2027, 1, 3))


# ---------- order rules ----------

class OrderRuleTests(TestCase):
    def setUp(self):
        self.month = make_month()
        self.month.save()
        self.rice = make_item(depot_stock=2, wholesaler_stock=3)
        self.rice.save()
        self.user = User.objects.create_user(username="cust", password=PASSWORD)
        Profile.objects.create(user=self.user, role="customer", address="6001 Dodge St, Omaha, 68182", miles=D("1.6"))

    def place_one_rice(self):
        with mock.patch("store.dates.now", return_value=ORDERING):
            orders.set_qty(self.user, self.month, self.rice.id, 1)
            return orders.place(self.user, self.month)

    def test_cannot_order_more_than_stock(self):
        with self.assertRaisesMessage(RuleError, "Only 5 left this month"):
            check_stock(self.rice, self.month, 6)

    def test_price_comes_from_the_server(self):
        with mock.patch("store.dates.now", return_value=ORDERING):
            cart = orders.set_qty(self.user, self.month, self.rice.id, 2)
        line = cart.lines.get()
        self.assertEqual(line.price, all_prices(self.month)[self.rice.id]["price"])

    def test_cannot_change_cart_after_ordering_closes(self):
        with mock.patch("store.dates.now", return_value=FREE_CANCEL):
            with self.assertRaisesMessage(RuleError, "Ordering for this month is closed."):
                orders.set_qty(self.user, self.month, self.rice.id, 1)

    def test_cannot_place_order_without_an_address(self):
        Profile.objects.filter(user=self.user).update(address="", miles=None)
        self.user.refresh_from_db()
        with mock.patch("store.dates.now", return_value=ORDERING):
            orders.set_qty(self.user, self.month, self.rice.id, 1)
            with self.assertRaisesMessage(RuleError, "Add your address on the Address page first."):
                orders.place(self.user, self.month)

    def test_cancel_before_noon_cutoff_gives_full_refund(self):
        line = self.place_one_rice().lines.get()
        with mock.patch("store.dates.now", return_value=FREE_CANCEL):
            refund = orders.cancel_line(line)
        self.assertEqual(refund, line.subtotal)

    def test_late_cancel_keeps_delivery_cost_and_fee(self):
        line = self.place_one_rice().lines.get()
        with mock.patch("store.dates.now", return_value=LATE_CANCEL):
            refund = orders.cancel_line(line)
        self.assertEqual(refund, late_refund(line))
        self.assertLess(refund, line.subtotal)

    def test_non_cancellable_item_is_locked_after_cutoff(self):
        Item.objects.filter(pk=self.rice.pk).update(cancellable=False)
        line = self.place_one_rice().lines.get()
        with mock.patch("store.dates.now", return_value=LATE_CANCEL):
            with self.assertRaisesMessage(RuleError, "This item can't be cancelled now."):
                orders.cancel_line(line)


# ---------- map services (faked, so tests never call the internet) ----------

class MapTests(TestCase):
    def test_road_miles_converts_meters_and_sends_lon_lat(self):
        answer = mock.Mock(**{"json.return_value": {"routes": [{"distance": 16093.44}]}})
        with mock.patch("store.maps.requests.get", return_value=answer) as get:
            miles = maps.road_miles(41.0, -96.0, 41.1, -96.1)
        self.assertEqual(miles, D("10.0"))
        self.assertIn("/-96.0,41.0;-96.1,41.1", get.call_args.args[0])

    def test_map_service_down_raises_map_error(self):
        with mock.patch("store.maps.requests.get", side_effect=requests.ConnectionError):
            with self.assertRaises(maps.MapError):
                maps.road_miles(41.0, -96.0, 41.1, -96.1)

    def test_unknown_address_raises_map_error(self):
        with mock.patch("store.maps.geocode", return_value=None):
            with self.assertRaises(maps.MapError):
                maps.find("1 Nowhere St, Nowhere, 00000")


# ---------- monthly jobs ----------

class JobTests(TestCase):
    def setUp(self):
        self.month = make_month()
        self.month.save()
        self.user = User.objects.create_user(username="cust", password=PASSWORD)

    def test_jobs_close_the_month_and_cancel_unplaced_carts(self):
        cart = Order.objects.create(customer=self.user, month=self.month, status="cart")
        with mock.patch("store.dates.now", return_value=FREE_CANCEL):
            run_jobs()
        self.month.refresh_from_db()
        cart.refresh_from_db()
        self.assertTrue(self.month.closed)
        self.assertEqual(cart.status, "cancelled")

    def test_orders_are_only_marked_paid_after_the_noon_cutoff(self):
        order = Order.objects.create(customer=self.user, month=self.month, status="placed")
        with mock.patch("store.dates.now", return_value=FREE_CANCEL):
            run_jobs()
        order.refresh_from_db()
        self.assertFalse(order.paid)

        with mock.patch("store.dates.now", return_value=LATE_CANCEL):
            run_jobs()
        order.refresh_from_db()
        self.assertTrue(order.paid)