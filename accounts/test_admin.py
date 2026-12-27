from io import StringIO
from types import SimpleNamespace

from django.contrib import admin
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from assistant.models import ChatSession
from listings.models import Listing
from notes.models import Note
from points.models import PointRequest, PointTransaction
from points.services import add_points
from questions.models import Question, Solution

from .models import User


def url(model, page, *args):
    return reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_{page}", args=args)


class AdminTests(TestCase):
    """Uses the demo content, so every admin page has something to show."""

    @classmethod
    def setUpTestData(cls):
        with override_settings(DEBUG=True):
            call_command("seed_demo", stdout=StringIO())
        cls.boss = User.objects.create_superuser("boss", password="tr1cky-pass")
        cls.moderator = User.objects.get(username="demo_staff")
        cls.member = User.objects.get(username="demo_chloe")

    def run_action(self, model, action, *objects):
        data = {"action": action, "_selected_action": [obj.pk for obj in objects]}
        return self.client.post(url(model, "changelist"), data, follow=True)

    def test_every_page_opens(self):
        models = [User, Question, Solution, Listing, PointRequest, PointTransaction, ChatSession]
        for user in (self.boss, self.moderator):
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)
            for model in models:
                with self.subTest(user=user.username, model=model.__name__):
                    self.assertEqual(self.client.get(url(model, "changelist")).status_code, 200)
                    self.assertEqual(self.client.get(url(model, "changelist"), {"q": "a"}).status_code, 200)
                    page = self.client.get(url(model, "change", model.objects.first().pk))
                    self.assertEqual(page.status_code, 200)

    def test_notes_are_not_registered(self):
        self.assertFalse(admin.site.is_registered(Note))

    def test_chat_text_is_never_shown(self):
        session = ChatSession.objects.get()
        self.client.force_login(self.boss)
        payment = PointTransaction.objects.get(kind="session")
        pages = [
            url(ChatSession, "changelist"),
            url(ChatSession, "change", session.pk),
            url(PointTransaction, "changelist"),
            url(PointTransaction, "change", payment.pk),
        ]
        for page in pages:
            self.assertNotContains(self.client.get(page), session.title)

    # Users

    def test_moderator_cannot_edit_users(self):
        self.client.force_login(self.moderator)
        page = url(User, "change", self.boss.pk)
        self.assertNotContains(self.client.get(page), 'name="_save"')
        self.assertEqual(self.client.post(page, {"username": "hacked"}).status_code, 403)
        password_page = reverse("admin:auth_user_password_change", args=[self.boss.pk])
        self.assertEqual(self.client.get(password_page).status_code, 403)
        self.assertEqual(self.client.post(password_page, {"password1": "x", "password2": "x"}).status_code, 403)

    def test_moderator_blocks_members_but_not_staff(self):
        self.client.force_login(self.moderator)
        page = self.run_action(User, "block_users", self.member, self.boss, self.moderator)
        self.assertContains(page, "Blocked: 1.")
        self.assertContains(page, "Staff accounts skipped: 2.")
        active = set(User.objects.filter(is_active=True).values_list("username", flat=True))
        self.assertNotIn("demo_chloe", active)
        self.assertLessEqual({"boss", "demo_staff"}, active)
        self.run_action(User, "unblock_users", self.member)
        self.member.refresh_from_db()
        self.assertTrue(self.member.is_active)

    def test_nobody_can_delete_users(self):
        self.client.force_login(self.boss)
        self.assertEqual(self.client.post(url(User, "delete", self.member.pk), {"post": "yes"}).status_code, 403)

    def test_edit_form_saves_fields_and_groups_but_not_points(self):
        group = Group.objects.get(name="Moderators")
        before = self.member.balance
        self.client.force_login(self.boss)
        data = {
            "username": "demo_chloe", "bio": "New bio", "expertise": "", "is_active": "on", "groups": [group.pk],
            "date_joined_0": "2026-01-01", "date_joined_1": "10:00:00", "last_login_0": "", "last_login_1": "",
            "balance": 9999, "reputation": 9999,
        }
        self.assertEqual(self.client.post(url(User, "change", self.member.pk), data).status_code, 302)
        user = User.objects.get(pk=self.member.pk)
        self.assertEqual((user.bio, list(user.groups.all()), user.balance), ("New bio", [group], before))

    def test_saving_an_out_of_date_user_keeps_new_points(self):
        user_admin = admin.site.get_model_admin(User)
        old = User.objects.get(pk=self.member.pk)
        add_points(old, 40, PointTransaction.Kind.REQUEST)  # happens while the form is being saved
        old.bio = "Edited"
        user_admin.save_model(None, old, SimpleNamespace(changed_data=["bio", "groups"]), change=True)
        form = user_admin.change_password_form(old, {"password1": "n3w-tricky", "password2": "n3w-tricky"})
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        user = User.objects.get(pk=self.member.pk)
        self.assertEqual((user.bio, user.balance), ("Edited", self.member.balance + 40))
        self.assertTrue(user.check_password("n3w-tricky"))

    def test_superuser_can_add_a_user_and_change_a_password(self):
        self.client.force_login(self.boss)
        data = {"username": "fresh", "usable_password": "true", "password1": "tr1cky-pass", "password2": "tr1cky-pass"}
        self.client.post(url(User, "add"), data)
        user = User.objects.get(username="fresh")
        data = {"usable_password": "true", "password1": "n3w-tricky", "password2": "n3w-tricky"}
        page = self.client.post(reverse("admin:auth_user_password_change", args=[user.pk]), data)
        self.assertEqual(page.status_code, 302)
        user.refresh_from_db()
        self.assertTrue(user.check_password("n3w-tricky"))

    # Points

    def test_history_is_read_only_for_superusers(self):
        row = PointTransaction.objects.first()
        self.client.force_login(self.boss)
        self.assertEqual(self.client.get(url(PointTransaction, "add")).status_code, 403)
        self.assertEqual(self.client.post(url(PointTransaction, "change", row.pk), {"amount": 1}).status_code, 403)
        self.assertEqual(self.client.post(url(PointTransaction, "delete", row.pk), {"post": "yes"}).status_code, 403)

    def test_request_actions_pay_once_and_explain_failures(self):
        pending = PointRequest.objects.get(status="pending")
        own = PointRequest.objects.create(user=self.moderator, amount=10, reason="Me")
        before = pending.user.balance
        self.client.force_login(self.moderator)
        page = self.run_action(PointRequest, "approve_requests", pending, own)
        self.assertContains(page, "Approved: 1.")
        # The page escapes the apostrophe in "You can't", so check the rest.
        self.assertContains(page, "review your own request")
        self.assertContains(self.run_action(PointRequest, "approve_requests", pending), "already reviewed")
        self.assertEqual(User.objects.get(pk=pending.user_id).balance, before + pending.amount)

    def test_reject_action(self):
        pending = PointRequest.objects.get(status="pending")
        self.client.force_login(self.moderator)
        self.run_action(PointRequest, "reject_requests", pending)
        pending.refresh_from_db()
        self.assertEqual((pending.status, pending.reviewed_by), ("rejected", self.moderator))

    def test_requests_cannot_be_added_edited_or_deleted(self):
        pending = PointRequest.objects.get(status="pending")
        self.client.force_login(self.boss)
        self.assertEqual(self.client.get(url(PointRequest, "add")).status_code, 403)
        self.assertEqual(self.client.post(url(PointRequest, "change", pending.pk), {"amount": 1}).status_code, 403)
        self.assertEqual(self.client.post(url(PointRequest, "delete", pending.pk), {"post": "yes"}).status_code, 403)

    # Content

    def test_moderator_deletes_questions_and_history_stays(self):
        first, second = PointTransaction.objects.filter(kind="accepted")[:2]
        balances = dict(User.objects.values_list("pk", "balance"))
        self.client.force_login(self.moderator)
        self.client.post(url(Question, "delete", first.solution.question_id), {"post": "yes"})
        data = {"action": "delete_selected", "_selected_action": second.solution.question_id, "post": "yes"}
        self.client.post(url(Question, "changelist"), data)
        for row in (first, second):
            self.assertFalse(Question.objects.filter(pk=row.solution.question_id).exists())
            row.refresh_from_db()
            self.assertIsNone(row.solution)
        self.assertEqual(dict(User.objects.values_list("pk", "balance")), balances)

    def test_listing_records_who_posted_it_and_can_be_closed(self):
        self.client.force_login(self.moderator)
        data = {
            "kind": "job", "title": "Tester", "company": "Acme", "location": "Remote", "description": "Test things.",
            "apply_url": "https://example.com/", "deadline": "", "is_active": "on",
        }
        self.client.post(url(Listing, "add"), data)
        listing = Listing.objects.get(title="Tester")
        self.assertEqual(listing.posted_by, self.moderator)
        self.client.force_login(self.boss)
        self.client.post(url(Listing, "change", listing.pk), data | {"title": "Senior tester"})
        self.run_action(Listing, "close_listings", listing)
        listing.refresh_from_db()
        self.assertEqual((listing.title, listing.posted_by, listing.is_active), ("Senior tester", self.moderator, False))
