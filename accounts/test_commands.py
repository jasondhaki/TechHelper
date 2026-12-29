from io import StringIO

from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from listings.models import Listing
from points.models import PointRequest

from .models import User


class SetupStaffGroupTests(TestCase):
    def test_running_twice_gives_exactly_the_listed_permissions(self):
        call_command("setup_staff_group", stdout=StringIO())
        call_command("setup_staff_group", stdout=StringIO())
        group = Group.objects.get()
        self.assertEqual(
            set(group.permissions.values_list("codename", flat=True)),
            {
                "view_user",
                "view_question", "delete_question", "view_solution", "delete_solution",
                "add_listing", "change_listing", "delete_listing", "view_listing",
                "view_pointrequest", "change_pointrequest", "view_pointtransaction",
                "view_chatsession",
            },
        )


class SeedDemoTests(TestCase):
    @override_settings(DEBUG=True)
    def test_balances_match_history_and_second_run_is_refused(self):
        out = StringIO()
        call_command("seed_demo", stdout=out)
        self.assertIn("demo only", out.getvalue())
        self.assertEqual(User.objects.count(), 5)
        for user in User.objects.all():
            self.assertEqual(user.balance, sum(row.amount for row in user.point_transactions.all()), user.username)
        self.assertEqual(set(PointRequest.objects.values_list("status", flat=True)), {"pending", "approved"})
        self.assertEqual((Listing.objects.count(), Listing.objects.open().count()), (5, 4))
        self.assertTrue(self.client.login(username="demo_staff", password="demo-only-password"))

        with self.assertRaises(CommandError):
            call_command("seed_demo", stdout=out)
        self.assertEqual(User.objects.count(), 5)

    @override_settings(DEBUG=False)
    def test_refuses_on_a_live_site(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo", stdout=StringIO())
        self.assertFalse(User.objects.exists())


class StarterContentTests(TestCase):
    @override_settings(DEBUG=False)
    def test_is_safe_for_a_live_site(self):
        call_command("add_starter_content", stdout=StringIO())
        self.assertEqual(User.objects.count(), 4)
        for user in User.objects.all():
            self.assertFalse(user.has_usable_password(), user.username)
            self.assertFalse(user.is_staff, user.username)
            self.assertEqual(user.balance, sum(row.amount for row in user.point_transactions.all()), user.username)
        for listing in Listing.objects.all():
            self.assertIn("(sample)", listing.title)
            self.assertIn("not a real vacancy", listing.description)

        with self.assertRaises(CommandError):
            call_command("add_starter_content", stdout=StringIO())
        self.assertEqual(User.objects.count(), 4)
