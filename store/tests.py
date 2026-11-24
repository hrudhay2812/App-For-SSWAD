from django.contrib.auth.models import User
from django.test import TestCase

from .models import Profile

PASSWORD = "Blue-Ocean-Van-77"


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