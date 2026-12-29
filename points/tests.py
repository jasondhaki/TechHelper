from django.db.models import Sum
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from questions.models import Question, Solution

from .models import PointRequest, PointTransaction
from .services import (
    CannotAccept,
    CannotReview,
    NotEnoughPoints,
    accept_solution,
    add_points,
    approve_request,
    reject_request,
    spend_points,
)

Kind = PointTransaction.Kind


class PointsTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.asker = User.objects.create_user("asker")
        cls.solver = User.objects.create_user("solver")
        cls.staff = User.objects.create_user("staff", is_staff=True)
        cls.question = Question.objects.create(author=cls.asker, title="Why?", body="Help")
        cls.solution = Solution.objects.create(question=cls.question, author=cls.solver, body="Because")

    def assertPoints(self, user, balance, reputation):
        """Check both numbers, and that the balance equals the sum of the history rows."""
        user.refresh_from_db()
        self.assertEqual((user.balance, user.reputation), (balance, reputation))
        total = user.point_transactions.aggregate(total=Sum("amount"))["total"] or 0
        self.assertEqual(total, balance)


class ServiceTests(PointsTestCase):
    def ask_for(self, amount, user=None):
        return PointRequest.objects.create(user=user or self.solver, amount=amount, reason="Please")

    def test_add_points_writes_a_row(self):
        add_points(self.solver, 100, Kind.SIGNUP, note="Hello")
        self.assertPoints(self.solver, 100, 0)
        row = self.solver.point_transactions.get()
        self.assertEqual((row.amount, row.kind, row.note), (100, "signup", "Hello"))

    def test_spending_does_not_change_reputation(self):
        add_points(self.solver, 100, Kind.ACCEPTED, reputation=25)
        spend_points(self.solver, 100, Kind.SESSION)  # the whole balance is allowed
        self.assertPoints(self.solver, 0, 25)
        self.assertEqual(self.solver.point_transactions.first().amount, -100)

    def test_cannot_overspend(self):
        add_points(self.solver, 49, Kind.SIGNUP)
        with self.assertRaises(NotEnoughPoints):
            spend_points(self.solver, 50, Kind.SESSION)
        self.assertPoints(self.solver, 49, 0)
        self.assertEqual(self.solver.point_transactions.count(), 1)

    def test_spending_checks_the_database_not_the_object_in_memory(self):
        add_points(self.solver, 50, Kind.SIGNUP)
        self.solver.refresh_from_db()
        stale = User.objects.get(pk=self.solver.pk)
        spend_points(self.solver, 50, Kind.SESSION)
        self.assertEqual(stale.balance, 50)
        with self.assertRaises(NotEnoughPoints):
            spend_points(stale, 50, Kind.SESSION)
        self.assertPoints(self.solver, 0, 0)

    def test_zero_and_negative_amounts_are_refused(self):
        for change in [add_points, spend_points]:
            for amount in [0, -5]:
                with self.subTest(change=change.__name__, amount=amount), self.assertRaises(ValueError):
                    change(self.solver, amount, Kind.REQUEST)
        with self.assertRaises(ValueError):
            add_points(self.solver, 5, Kind.ACCEPTED, reputation=-1)
        self.assertPoints(self.solver, 0, 0)

    def test_accepted_solution_pays_exactly_once(self):
        accept_solution(self.solution, self.asker)
        with self.assertRaises(CannotAccept):
            accept_solution(self.solution, self.asker)
        self.assertPoints(self.solver, 25, 25)
        self.assertPoints(self.asker, 0, 0)
        row = self.solver.point_transactions.get()
        self.assertEqual((row.kind, row.solution), ("accepted", self.solution))

    def test_question_can_have_only_one_accepted_solution(self):
        second = Solution.objects.create(question=self.question, author=self.staff, body="No, because")
        accept_solution(self.solution, self.asker)
        with self.assertRaises(CannotAccept):
            accept_solution(second, self.asker)
        second.refresh_from_db()
        self.assertFalse(second.is_accepted)
        self.assertPoints(self.staff, 0, 0)

    def test_only_the_asker_can_accept(self):
        for user in [self.solver, self.staff]:
            with self.subTest(user=user.username), self.assertRaises(CannotAccept):
                accept_solution(self.solution, user)
        self.solution.refresh_from_db()
        self.assertFalse(self.solution.is_accepted)
        self.assertPoints(self.solver, 0, 0)

    def test_cannot_accept_your_own_solution(self):
        own = Solution.objects.create(question=self.question, author=self.asker, body="Never mind")
        with self.assertRaises(CannotAccept):
            accept_solution(own, self.asker)
        own.refresh_from_db()
        self.assertFalse(own.is_accepted)
        self.assertPoints(self.asker, 0, 0)

    def test_deleting_the_question_keeps_points_and_history(self):
        accept_solution(self.solution, self.asker)
        self.question.delete()
        self.assertPoints(self.solver, 25, 25)
        self.assertIsNone(self.solver.point_transactions.get().solution)
        self.client.force_login(self.solver)
        self.assertContains(self.client.get(reverse("points:history")), "Why?")

    def test_approving_pays_once_and_records_the_review(self):
        point_request = self.ask_for(80)
        approve_request(point_request, self.staff, "Fine")
        # point_request still says "pending" in memory, like a second staff member's page.
        for review in [approve_request, reject_request]:
            with self.subTest(review.__name__), self.assertRaises(CannotReview):
                review(point_request, self.staff)
        self.assertPoints(self.solver, 80, 0)
        point_request.refresh_from_db()
        self.assertEqual(
            (point_request.status, point_request.reviewed_by, point_request.admin_note), ("approved", self.staff, "Fine")
        )
        self.assertIsNotNone(point_request.reviewed_at)

    def test_rejected_request_pays_nothing_and_cannot_be_approved(self):
        point_request = self.ask_for(80)
        reject_request(point_request, self.staff, "No")
        with self.assertRaises(CannotReview):
            approve_request(point_request, self.staff)
        point_request.refresh_from_db()
        self.assertEqual((point_request.status, point_request.admin_note), ("rejected", "No"))
        self.assertPoints(self.solver, 0, 0)

    def test_staff_cannot_review_their_own_request(self):
        point_request = self.ask_for(80, user=self.staff)
        for review in [approve_request, reject_request]:
            with self.subTest(review.__name__), self.assertRaises(CannotReview):
                review(point_request, self.staff)
        point_request.refresh_from_db()
        self.assertEqual(point_request.status, "pending")
        self.assertPoints(self.staff, 0, 0)

    def test_balance_equals_history_after_a_mix_of_events(self):
        add_points(self.solver, 100, Kind.SIGNUP)
        spend_points(self.solver, 50, Kind.SESSION)
        add_points(self.solver, 50, Kind.REFUND)
        accept_solution(self.solution, self.asker)
        approve_request(self.ask_for(40), self.staff)
        reject_request(self.ask_for(200), self.staff)
        spend_points(self.solver, 50, Kind.SESSION)
        with self.assertRaises(NotEnoughPoints):
            spend_points(self.solver, 1000, Kind.SESSION)
        self.assertPoints(self.solver, 115, 25)


class PageTests(PointsTestCase):
    def setUp(self):
        self.client.force_login(self.solver)
        self.url = reverse("points:request")

    def send(self, amount=50, reason="Testing the assistant", **kwargs):
        return self.client.post(self.url, {"amount": amount, "reason": reason}, **kwargs)

    def test_guests_are_sent_to_login(self):
        self.client.logout()
        for url in [reverse("points:history"), self.url]:
            self.assertRedirects(self.client.get(url), f"{reverse('accounts:login')}?next={url}")

    def test_empty_history(self):
        page = self.client.get(reverse("points:history"))
        self.assertContains(page, "No points history yet.")
        self.assertContains(page, "Request points")

    def test_history_shows_own_signed_rows(self):
        add_points(self.solver, 100, Kind.SIGNUP)
        spend_points(self.solver, 50, Kind.SESSION)
        accept_solution(self.solution, self.asker)
        add_points(self.asker, 77, Kind.SIGNUP)
        page = self.client.get(reverse("points:history"))
        for text in ["+100", "-50", "+25", self.solution.get_absolute_url(), '<div class="big-number">75</div>points to spend']:
            self.assertContains(page, text)
        self.assertNotContains(page, "+77")

    def test_history_is_paginated(self):
        for _ in range(21):
            add_points(self.solver, 1, Kind.REQUEST)
        page = self.client.get(reverse("points:history"))
        self.assertEqual(len(page.context["page_obj"]), 20)
        self.assertEqual(len(self.client.get(reverse("points:history"), {"page": 2}).context["page_obj"]), 1)

    def test_request_is_saved_as_pending_without_paying(self):
        self.assertRedirects(self.send(200), reverse("points:history"))
        point_request = PointRequest.objects.get()
        self.assertEqual((point_request.user, point_request.amount, point_request.status), (self.solver, 200, "pending"))
        self.assertPoints(self.solver, 0, 0)
        self.assertContains(self.client.get(reverse("points:history")), "You asked for 200 points")

    def test_bad_amounts_are_refused_and_keep_the_reason(self):
        for amount in [0, -5, 201, ""]:
            with self.subTest(amount=amount):
                page = self.send(amount)
                self.assertIn("amount", page.context["form"].errors)
                self.assertContains(page, "Testing the assistant")
        self.assertFalse(PointRequest.objects.exists())

    def test_pending_request_replaces_the_form(self):
        self.assertContains(self.client.get(self.url), "Send request")
        self.send()
        page = self.client.get(self.url)
        self.assertContains(page, "Testing the assistant")
        self.assertNotContains(page, "Send request")

    def test_second_pending_request_is_refused_with_a_message(self):
        # The view relies on the database constraint, so this is also the race case.
        self.send()
        self.assertContains(self.send(60, follow=True), "You already have a pending request.")
        self.assertEqual(PointRequest.objects.get().amount, 50)

    def test_can_ask_again_after_a_review(self):
        self.send()
        reject_request(PointRequest.objects.get(), self.staff)
        self.send(60)
        self.assertEqual(PointRequest.objects.filter(status="pending").get().amount, 60)

    def test_rejection_is_shown_with_the_staff_note(self):
        self.send()
        reject_request(PointRequest.objects.get(), self.staff, note="Answer a question first")
        page = self.client.get(reverse("points:history"))
        self.assertContains(page, "was not approved")
        self.assertContains(page, "Answer a question first")
