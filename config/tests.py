from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from listings.models import Listing
from questions.models import Question


class HomeTests(TestCase):
    def add_content(self, count):
        user = User.objects.create_user("ada")
        for n in range(count):
            Question.objects.create(author=user, title=f"Question {n}", body="Help")
            Listing.objects.create(
                title=f"Role {n}", company="Acme", location="Remote", description="x", apply_url="https://a.example"
            )

    def test_guest_sees_what_the_site_does_and_empty_states(self):
        page = self.client.get(reverse("home"))
        self.assertContains(page, "Post programming questions")
        self.assertContains(page, "No questions yet.")
        self.assertContains(page, "No open listings right now.")

    def test_shows_the_latest_five_of_each(self):
        self.add_content(6)
        Listing.objects.create(
            title="Closed role", company="A", location="B", description="x", apply_url="https://a.example", is_active=False
        )
        page = self.client.get(reverse("home"))
        for name in ["Question", "Role"]:
            self.assertContains(page, f"{name} 5")
            self.assertContains(page, f"{name} 1")
            self.assertNotContains(page, f"{name} 0")
        self.assertNotContains(page, "Closed role")

    def test_member_sees_ask_a_question(self):
        self.client.force_login(User.objects.create_user("bob"))
        page = self.client.get(reverse("home"))
        self.assertContains(page, "Ask a question")
        self.assertNotContains(page, "Post programming questions")

    def test_rows_do_not_add_queries(self):
        self.add_content(5)
        with self.assertNumQueries(2):
            self.client.get(reverse("home"))
