from django.test import TestCase
from django.urls import reverse

from .models import User


class AccountTests(TestCase):
    def signup(self, username="ada"):
        return self.client.post(
            reverse("accounts:signup"), {"username": username, "password1": "tr1cky-pass", "password2": "tr1cky-pass"}
        )

    def test_signup_gives_bonus_with_history_and_logs_in(self):
        self.assertRedirects(self.signup(), reverse("home"))
        user = User.objects.get(username="ada")
        self.assertEqual((user.balance, user.reputation), (100, 0))
        self.assertEqual([t.amount for t in user.point_transactions.all()], [100])
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))

    def test_failed_signup_creates_nothing(self):
        self.signup()
        self.client.logout()
        self.assertEqual(self.signup().status_code, 200)
        self.assertEqual(User.objects.count(), 1)

    def test_logout_needs_post(self):
        self.signup()
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.client.post(reverse("accounts:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_profile_edit_cannot_change_points(self):
        self.signup()
        self.client.post(reverse("accounts:edit"), {"bio": "Hi", "expertise": "SQL", "balance": 999, "reputation": 9})
        user = User.objects.get(username="ada")
        self.assertEqual((user.bio, user.balance, user.reputation), ("Hi", 100, 0))

    def test_public_profile_hides_balance_and_email(self):
        user = User.objects.create_user("bob", email="bob@example.com", bio="<script>x</script>")
        User.objects.filter(pk=user.pk).update(balance=7311)
        page = self.client.get(reverse("accounts:profile", args=["bob"]))
        self.assertNotContains(page, "7311")
        self.assertNotContains(page, "bob@example.com")
        self.assertNotContains(page, "<script>x</script>")

    def test_blocked_user_is_locked_out_at_once(self):
        self.signup()
        User.objects.update(is_active=False)
        self.assertEqual(self.client.get(reverse("accounts:edit")).status_code, 302)

    def test_saving_an_out_of_date_user_keeps_new_points(self):
        self.signup()
        old = User.objects.get(username="ada")
        User.objects.update(balance=150, reputation=25)
        old.bio = "Changed"
        old.save()
        user = User.objects.get(username="ada")
        self.assertEqual((user.bio, user.balance, user.reputation), ("Changed", 150, 25))
