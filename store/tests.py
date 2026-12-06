import os
import re
import subprocess
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from unittest import mock

import requests
from auditlog.models import LogEntry
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core import mail
from django.core.cache import cache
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


# signup, login, access

class SignUpTests(TestCase):
    def test_signup_always_makes_a_customer(self):
        self.client.post("/signup/", {
            "username": "newbie",
            "first_name": "Sam",
            "email": "sam@sswad.test",
            "password1": PASSWORD,
            "password2": PASSWORD,
            "role": "owner",
        })
        self.assertEqual(User.objects.get(username="newbie").profile.role, "customer")

    def test_signup_with_mismatched_passwords_creates_no_user(self):
        response = self.client.post("/signup/", {
            "username": "newbie",
            "first_name": "Sam",
            "email": "sam@sswad.test",
            "password1": PASSWORD,
            "password2": "something-else-99",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="newbie").exists())

    def test_signup_refuses_a_common_password(self):
        self.client.post("/signup/", {
            "username": "newbie",
            "first_name": "Sam",
            "email": "sam@sswad.test",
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


# prices and calendar 

class PricingTests(TestCase):
    def test_worked_example(self):
        rice = item_price(make_item(), make_month(), D("40"), D("2000"))
        self.assertEqual(rice["cost"], D("1.29"))
        self.assertEqual(rice["price"], D("16.65"))
        self.assertEqual(rice["profit"], D("3.36"))

    def test_dal_price_not_a_cent_off(self):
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


# rules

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


# map services (faked, so tests never call the internet)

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


# monthly jobs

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

# customer pages

class CustomerPageTests(TestCase):
    def setUp(self):
        self.month = make_month()
        self.month.save()
        self.rice = make_item(depot_stock=10, wholesaler_stock=10)
        self.rice.save()
        self.water = make_item(name="Water", store_price=D("5.00"), wholesale_price=D("4.90"))
        self.water.save()
        self.user = User.objects.create_user(username="cust", password=PASSWORD)
        Profile.objects.create(user=self.user, role="customer", address="6001 Dodge St, Omaha, 68182", miles=D("1.6"))
        self.client.force_login(self.user)
        patcher = mock.patch("store.dates.now", return_value=ORDERING)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_shop_shows_sswad_price_and_hides_no_margin_items(self):
        response = self.client.get("/shop/")
        price = all_prices(self.month)[self.rice.id]["price"]
        self.assertContains(response, f"${price}")
        self.assertNotContains(response, "Water")

    def test_price_sent_by_the_browser_is_ignored(self):
        self.client.post("/shop/", {"item": self.rice.id, "qty": 2, "price": "0.01"})
        line = OrderLine.objects.get(item=self.rice)
        self.assertEqual(line.price, all_prices(self.month)[self.rice.id]["price"])
        self.assertNotEqual(line.price, D("0.01"))

    def test_asking_for_too_many_shows_only_n_left(self):
        response = self.client.post("/shop/", {"item": self.rice.id, "qty": 25}, follow=True)
        self.assertContains(response, "Only 20 left this month")

    def test_non_number_quantity_is_refused(self):
        response = self.client.post("/shop/", {"item": self.rice.id, "qty": "abc"}, follow=True)
        self.assertContains(response, "Enter a whole number.")
        self.assertFalse(OrderLine.objects.exists())

    def test_place_order_moves_cart_to_my_orders(self):
        self.client.post("/shop/", {"item": self.rice.id, "qty": 1})
        response = self.client.post("/checkout/", follow=True)
        self.assertContains(response, "Order placed")
        self.assertEqual(Order.objects.get(customer=self.user).status, "placed")

    def test_cannot_open_someone_elses_order(self):
        other = User.objects.create_user(username="other", password=PASSWORD)
        theirs = Order.objects.create(customer=other, month=self.month, status="placed")
        self.assertEqual(self.client.get(f"/orders/{theirs.id}/modify/").status_code, 404)
        self.assertEqual(self.client.post(f"/orders/{theirs.id}/cancel/").status_code, 404)
        theirs.refresh_from_db()
        self.assertEqual(theirs.status, "placed")

    def test_cancel_only_works_as_a_post(self):
        order = Order.objects.create(customer=self.user, month=self.month, status="placed")
        self.assertEqual(self.client.get(f"/orders/{order.id}/cancel/").status_code, 405)

    def test_bad_zip_code_is_refused_before_any_lookup(self):
        with mock.patch("store.maps.find") as find:
            response = self.client.post("/address/", {"street": "1 Main St", "city": "Omaha", "zip_code": "abc"})
        find.assert_not_called()
        self.assertContains(response, "errorlist")


# owner and staff pages

def make_user(username, role):
    user = User.objects.create_user(username=username, password=PASSWORD, first_name="8470")
    Profile.objects.create(user=user, role=role)
    return user


class StaffPageTests(TestCase):
    def setUp(self):
        self.month = make_month()
        self.month.save()
        self.rice = make_item(depot_stock=5, wholesaler_stock=10)
        self.rice.save()
        self.customer = User.objects.create_user(username="cust", password=PASSWORD, first_name="8470")
        Profile.objects.create(user=self.customer, role="customer", address="6001 Dodge St, Omaha, 68182", miles=D("1.6"))
        patcher = mock.patch("store.dates.now", return_value=ORDERING)
        patcher.start()
        self.addCleanup(patcher.stop)

    def paid_order(self, qty):
        self.month.closed = True
        self.month.save()
        order = Order.objects.create(customer=self.customer, month=self.month, status="placed", paid=True,
                                     address="6001 Dodge St, Omaha, 68182", miles=D("1.6"))
        line = OrderLine.objects.create(order=order, item=self.rice, qty=qty, price=D("16.65"), cost=D("1.29"), profit=D("3.36"))
        return order, line

    def test_customer_gets_403_on_owner_page(self):
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get("/owner/").status_code, 403)

    def test_logged_out_user_is_sent_to_login_from_owner_page(self):
        response = self.client.get("/owner/")
        self.assertRedirects(response, "/login/?next=/owner/", fetch_redirect_response=False)

    def test_wholesaler_cannot_open_the_shop(self):
        self.client.force_login(make_user("whole", "wholesaler"))
        self.assertEqual(self.client.get("/shop/").status_code, 403)

    def test_owner_saving_costs_changes_prices(self):
        self.client.force_login(make_user("boss", "owner"))
        before = all_prices(self.month)[self.rice.id]["price"]
        self.client.post("/owner/", {"which": "costs", "fuel_price": "3.20", "mpg": "16", "loader_pay": "40", "driver_pay": "40"})
        self.month.refresh_from_db()
        self.assertGreater(all_prices(self.month)[self.rice.id]["price"], before)

    def test_wholesaler_stock_must_be_a_whole_number_of_0_or_more(self):
        self.client.force_login(make_user("whole", "wholesaler"))
        form = {"form-TOTAL_FORMS": "1", "form-INITIAL_FORMS": "1", "form-0-id": self.rice.id}
        self.client.post("/wholesaler/", {**form, "form-0-wholesaler_stock": "-5"})
        self.client.post("/wholesaler/", {**form, "form-0-wholesaler_stock": "2.5"})
        self.rice.refresh_from_db()
        self.assertEqual(self.rice.wholesaler_stock, 10)

        self.client.post("/wholesaler/", {**form, "form-0-wholesaler_stock": "40"})
        self.rice.refresh_from_db()
        self.assertEqual(self.rice.wholesaler_stock, 40)

    def test_ticking_a_line_lowers_depot_stock_and_unticking_puts_it_back(self):
        _, line = self.paid_order(qty=3)
        self.client.force_login(make_user("load", "loader"))
        self.client.post("/load/", {"line": line.id})
        self.rice.refresh_from_db()
        self.assertEqual(self.rice.depot_stock, 2)
        self.client.post("/load/", {"line": line.id})
        self.rice.refresh_from_db()
        self.assertEqual(self.rice.depot_stock, 5)

    def test_cannot_tick_more_than_the_depot_has(self):
        _, line = self.paid_order(qty=8)
        self.client.force_login(make_user("load", "loader"))
        response = self.client.post("/load/", {"line": line.id}, follow=True)
        self.assertContains(response, "Only 5")
        line.refresh_from_db()
        self.rice.refresh_from_db()
        self.assertFalse(line.loaded)
        self.assertEqual(self.rice.depot_stock, 5)

    def test_load_list_shows_no_prices(self):
        self.paid_order(qty=1)
        self.client.force_login(make_user("load", "loader"))
        response = self.client.get("/load/")
        self.assertContains(response, "6001 Dodge St")
        self.assertNotContains(response, "16.65")

    def test_driver_marks_a_stop_delivered(self):
        order, _ = self.paid_order(qty=1)
        self.client.force_login(make_user("drive", "driver"))
        self.client.post("/delivery/", {"order": order.id, "result": "delivered"})
        order.refresh_from_db()
        self.assertEqual(order.status, "delivered")

    def test_loader_cannot_open_the_delivery_list(self):
        self.client.force_login(make_user("load", "loader"))
        self.assertEqual(self.client.get("/delivery/").status_code, 403)


# security 

class SecurityTests(TestCase):
    def setUp(self):
        self.month = make_month()
        self.month.save()
        self.rice = make_item(depot_stock=5, wholesaler_stock=10)
        self.rice.save()

    def test_five_wrong_passwords_lock_the_account(self):
        make_user("boss", "owner")
        for _ in range(5):
            self.client.post("/login/", {"username": "boss", "password": "wrong-one"})
        response = self.client.post("/login/", {"username": "boss", "password": PASSWORD})
        self.assertContains(response, "Account locked", status_code=429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_password_shorter_than_10_is_refused(self):
        self.client.post("/signup/", {
            "username": "newbie",
            "first_name": "Sam",
            "email": "sam@sswad.test",
            "password1": "Ab3$xY9!q",
            "password2": "Ab3$xY9!q",
        })
        self.assertFalse(User.objects.filter(username="newbie").exists())

    def test_owner_cannot_save_an_mpg_of_zero_or_less(self):
        self.client.force_login(make_user("boss", "owner"))
        with mock.patch("store.dates.now", return_value=ORDERING):
            self.client.post("/owner/", {"which": "costs", "fuel_price": "3.20", "mpg": "0", "loader_pay": "18", "driver_pay": "18"})
        self.month.refresh_from_db()
        self.assertEqual(self.month.mpg, D("16"))

    def test_item_price_change_is_written_to_the_audit_log(self):
        self.rice.store_price = D("25.00")
        self.rice.save()
        entry = LogEntry.objects.get_for_object(self.rice).latest("timestamp")
        self.assertIn("store_price", entry.changes_dict)

    def test_audit_log_cannot_be_edited_or_deleted_in_the_admin(self):
        boss = User.objects.create_superuser("boss", password=PASSWORD)
        self.client.force_login(boss)
        self.rice.store_price = D("25.00")
        self.rice.save()
        entry = LogEntry.objects.get_for_object(self.rice).latest("timestamp")
        self.assertEqual(self.client.get(f"/admin/auditlog/logentry/{entry.id}/delete/").status_code, 403)
        self.client.post(f"/admin/auditlog/logentry/{entry.id}/change/", {"changes": "{}"})
        self.assertTrue(LogEntry.objects.filter(pk=entry.pk, changes=entry.changes).exists())

    def test_load_tick_is_logged_with_who_did_it(self):
        customer = User.objects.create_user(username="cust", password=PASSWORD)
        self.month.closed = True
        self.month.save()
        order = Order.objects.create(customer=customer, month=self.month, status="placed", paid=True, miles=D("1.6"))
        line = OrderLine.objects.create(order=order, item=self.rice, qty=1, price=D("16.65"), cost=D("1.29"), profit=D("3.36"))
        loader = make_user("load", "loader")
        self.client.force_login(loader)
        self.client.post("/load/", {"line": line.id})
        entry = LogEntry.objects.get_for_object(line).latest("timestamp")
        self.assertEqual(entry.actor, loader)
        self.assertIn("loaded", entry.changes_dict)

    def test_https_and_cookie_settings_pass_djangos_deploy_check(self):
        env = {**os.environ, "DEBUG": "0", "ALLOWED_HOSTS": "example.com",
               "SECRET_KEY": "deploy-check-" + "x7Kq2Lm9Pz4Rt8Vw1Ny5Bc3Df6Gh0Js" * 2}
        result = subprocess.run(
            [sys.executable, "manage.py", "check", "--deploy", "--fail-level", "WARNING"],
            cwd=settings.BASE_DIR, env=env, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
class ExtraSecurityTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_idle_session_ends_after_30_minutes(self):
        self.client.force_login(make_user("cust", "customer"))
        self.client.get("/shop/")
        session = Session.objects.get()
        minutes_left = (session.expire_date - timezone.now()).total_seconds() / 60
        self.assertAlmostEqual(minutes_left, 30, delta=1)
        # pretend 30 minutes passed without a click
        Session.objects.update(expire_date=timezone.now() - timedelta(seconds=1))
        response = self.client.get("/shop/")
        self.assertRedirects(response, "/login/?next=/shop/", fetch_redirect_response=False)

    def test_session_cookie_ends_when_the_browser_closes(self):
        self.client.post("/login/", {"username": make_user("cust", "customer").username, "password": PASSWORD})
        cookie = self.client.cookies[settings.SESSION_COOKIE_NAME]
        self.assertEqual(cookie["max-age"], "")
        self.assertEqual(cookie["expires"], "")

    def test_failed_login_is_written_to_the_security_log(self):
        make_user("boss", "owner")
        with self.assertLogs("axes", level="WARNING") as logs:
            self.client.post("/login/", {"username": "boss", "password": "wrong-one"})
        self.assertTrue(any("boss" in line for line in logs.output))

    def test_sixth_signup_in_a_minute_is_blocked_and_logged(self):
        for n in range(5):
            self.client.post("/signup/", {
                "username": f"bot{n}", "first_name": "Bot", "email": f"bot{n}@sswad.test",
                "password1": PASSWORD, "password2": PASSWORD,
            })
        with self.assertLogs("store.security", level="WARNING"):
            response = self.client.post("/signup/", {
                "username": "bot5", "first_name": "Bot", "email": "bot5@sswad.test",
                "password1": PASSWORD, "password2": PASSWORD,
            })
        self.assertContains(response, "Too many tries", status_code=429)
        self.assertEqual(User.objects.filter(username__startswith="bot").count(), 5)

    def test_signup_needs_an_email(self):
        self.client.post("/signup/", {
            "username": "newbie", "first_name": "Sam", "password1": PASSWORD, "password2": PASSWORD,
        })
        self.assertFalse(User.objects.filter(username="newbie").exists())

    def test_password_reset_email_link_sets_a_new_password(self):
        user = make_user("cust", "customer")
        user.email = "cust@sswad.test"
        user.save()
        response = self.client.post("/password-reset/", {"email": "cust@sswad.test"})
        self.assertRedirects(response, "/password-reset/sent/")
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(r"http://testserver(/reset/\S+/)", mail.outbox[0].body).group(1)
        # Django swaps the token in the link for a hidden one and redirects to the form
        form_page = self.client.get(link, follow=True)
        new_password = "Green-River-Truck-42"
        self.client.post(form_page.redirect_chain[-1][0], {"new_password1": new_password, "new_password2": new_password})
        user.refresh_from_db()
        self.assertTrue(user.check_password(new_password))
        # the same link can't be used twice
        self.assertContains(self.client.get(link, follow=True), "not valid")

    def test_password_reset_does_not_say_which_emails_exist(self):
        response = self.client.post("/password-reset/", {"email": "nobody@sswad.test"})
        self.assertRedirects(response, "/password-reset/sent/")
        self.assertEqual(len(mail.outbox), 0)

    def test_sixth_reset_request_in_a_minute_is_blocked(self):
        for _ in range(5):
            self.client.post("/password-reset/", {"email": "nobody@sswad.test"})
        response = self.client.post("/password-reset/", {"email": "nobody@sswad.test"})
        self.assertEqual(response.status_code, 429)

    def test_wrong_role_is_written_to_the_security_log(self):
        self.client.force_login(make_user("cust", "customer"))
        with self.assertLogs("store.security", level="WARNING") as logs:
            self.assertEqual(self.client.get("/owner/").status_code, 403)
        self.assertIn("Access denied for cust (role: customer)", logs.output[0])
