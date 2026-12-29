from unittest.mock import patch

from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from points.models import PointTransaction
from points.services import accept_solution

from .forms import SolutionForm
from .models import Question, Solution

SCRIPT = "<script>alert(1)</script>"
ESCAPED = "&lt;script&gt;alert(1)&lt;/script&gt;"


class QuestionTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.asker = User.objects.create_user("asker")
        cls.solver = User.objects.create_user("solver")
        cls.other = User.objects.create_user("other")
        cls.question = Question.objects.create(author=cls.asker, title="Loop never ends", body="Help", code="x = 1")
        cls.solution = Solution.objects.create(question=cls.question, author=cls.solver, body="Add a break")

    def url(self, name, obj):
        return reverse(f"questions:{name}", args=[obj.pk])

    def message(self, response):
        return [str(message) for message in get_messages(response.wsgi_request)][-1]


class ListTests(QuestionTestCase):
    def titles(self, **params):
        page = self.client.get(reverse("questions:list"), params)
        self.assertEqual(page.status_code, 200)
        return [question.title for question in page.context["page_obj"]]

    def test_search_and_language_filter(self):
        Question.objects.create(author=self.asker, title="Slow join", body="My LOOP query", language="sql")
        Question.objects.create(author=self.asker, title="Borrow checker", body="Help", language="rust")
        self.assertEqual(self.titles(q="loop"), ["Slow join", "Loop never ends"])
        self.assertEqual(self.titles(language="rust"), ["Borrow checker"])
        self.assertEqual(self.titles(q="loop", language="sql"), ["Slow join"])
        self.assertEqual(len(self.titles(language="klingon")), 3)
        self.assertEqual(self.titles(q="a" * 60_000), [])

    def test_pages_keep_filters_and_accept_bad_numbers(self):
        Question.objects.bulk_create(
            Question(author=self.asker, title=f"Loop {n}", body="x", language="go") for n in range(21)
        )
        page = self.client.get(reverse("questions:list"), {"q": "loop", "language": "go"})
        self.assertEqual(len(page.context["page_obj"]), 20)
        self.assertContains(page, "?q=loop&amp;language=go&amp;page=2")
        self.assertEqual(len(self.titles(language="go", page=999)), 1)
        self.assertEqual(len(self.titles(language="go", page="abc")), 20)

    def test_row_shows_count_and_solved(self):
        Solution.objects.create(question=self.question, author=self.other, body="Or return")
        page = self.client.get(reverse("questions:list"))
        self.assertContains(page, "<strong>2</strong> solutions")
        self.assertNotContains(page, "Solved")
        accept_solution(self.solution, by=self.asker)
        self.assertContains(self.client.get(reverse("questions:list")), "Solved")

    def test_empty_states(self):
        self.assertContains(self.client.get(reverse("questions:list"), {"q": "zzz"}), "Clear the filters")
        Question.objects.all().delete()
        self.assertContains(self.client.get(reverse("questions:list")), "Ask the first one")

    def test_query_count_does_not_grow(self):
        with self.assertNumQueries(2):  # count, then one page of rows
            self.client.get(reverse("questions:list"))
        for user in (self.solver, self.other):
            question = Question.objects.create(author=user, title="More", body="x")
            Solution.objects.create(question=question, author=self.asker, body="x")
        with self.assertNumQueries(2):
            self.client.get(reverse("questions:list"))


class QuestionTests(QuestionTestCase):
    def test_create_needs_login(self):
        url = reverse("questions:create")
        self.assertRedirects(self.client.get(url), f"{reverse('accounts:login')}?next={url}")

    def test_create_sets_author_and_keeps_indentation(self):
        self.client.force_login(self.other)
        self.assertContains(self.client.get(reverse("questions:create")), "Post question")
        data = {"title": "New", "body": "Why?", "language": "python", "code": "    return 1\n", "author": self.asker.pk}
        response = self.client.post(reverse("questions:create"), data)
        question = Question.objects.get(title="New")
        self.assertRedirects(response, question.get_absolute_url())
        self.assertEqual((question.author, question.code), (self.other, "    return 1"))

    def test_invalid_question_keeps_text(self):
        self.client.force_login(self.other)
        page = self.client.post(reverse("questions:create"), {"title": "", "body": "My text", "language": "python"})
        self.assertContains(page, "My text")
        self.assertContains(page, "This field is required.")
        self.assertEqual(Question.objects.count(), 1)

    def test_only_the_author_can_edit_or_delete(self):
        self.client.force_login(self.other)
        for name in ("edit", "delete"):
            self.assertEqual(self.client.get(self.url(name, self.question)).status_code, 403)
            self.assertEqual(self.client.post(self.url(name, self.question)).status_code, 403)
        self.assertTrue(Question.objects.filter(pk=self.question.pk).exists())

    def test_author_edits(self):
        self.client.force_login(self.asker)
        self.assertContains(self.client.get(self.url("edit", self.question)), "Save question")
        data = {"title": "Fixed title", "body": "Help", "language": "go"}
        self.assertRedirects(self.client.post(self.url("edit", self.question), data), self.question.get_absolute_url())
        self.question.refresh_from_db()
        self.assertEqual((self.question.title, self.question.language), ("Fixed title", "go"))

    def test_invalid_edit_keeps_text_and_saves_nothing(self):
        self.client.force_login(self.asker)
        page = self.client.post(self.url("edit", self.question), {"title": "", "body": "My text", "language": "go"})
        self.assertContains(page, "My text")
        self.assertContains(page, "Save question")
        self.question.refresh_from_db()
        self.assertEqual((self.question.title, self.question.body), ("Loop never ends", "Help"))

    def test_delete_confirms_then_deletes(self):
        self.client.force_login(self.asker)
        self.assertContains(self.client.get(self.url("delete", self.question)), "Loop never ends")
        self.assertTrue(Question.objects.exists())
        self.assertRedirects(self.client.post(self.url("delete", self.question)), reverse("questions:list"))
        self.assertFalse(Question.objects.exists())

    def test_user_content_is_escaped(self):
        question = Question.objects.create(author=self.asker, title=SCRIPT, body=SCRIPT, code=SCRIPT)
        Solution.objects.create(question=question, author=self.solver, body=SCRIPT, code=SCRIPT)
        for url in (question.get_absolute_url(), reverse("questions:list")):
            page = self.client.get(url)
            self.assertNotContains(page, SCRIPT)
            self.assertContains(page, ESCAPED)
        self.assertContains(
            self.client.get(question.get_absolute_url()), f'<code class="language-python">{ESCAPED}</code>', count=2
        )

    def test_detail_for_each_visitor(self):
        url = self.question.get_absolute_url()
        guest = self.client.get(url)
        self.assertContains(guest, f"{reverse('accounts:login')}?next={url}")
        self.assertNotContains(guest, "Post solution")
        self.assertNotContains(guest, "Accept solution")

        self.client.force_login(self.asker)
        page = self.client.get(url)
        self.assertContains(page, "Accept solution")
        self.assertContains(page, "Edit question")
        self.assertNotContains(page, "Post solution")
        self.assertNotContains(page, "Edit solution")

        self.client.force_login(self.solver)
        page = self.client.get(url)
        self.assertContains(page, "Post solution")
        self.assertContains(page, "Edit solution")
        self.assertNotContains(page, "Accept solution")
        self.assertNotContains(page, "Edit question")

        accept_solution(self.solution, by=self.asker)
        self.assertNotContains(self.client.get(url), "Edit solution")
        self.client.force_login(self.asker)
        page = self.client.get(url)
        self.assertContains(page, "solution-accepted")
        self.assertNotContains(page, "Accept solution")

    def test_missing_question_is_404(self):
        self.assertEqual(self.client.get(reverse("questions:detail", args=[9999])).status_code, 404)

    def test_detail_query_count_does_not_grow(self):
        with self.assertNumQueries(2):  # question, then its solutions
            self.client.get(self.question.get_absolute_url())
        for n in range(3):
            author = User.objects.create_user(f"user{n}")
            Solution.objects.create(question=self.question, author=author, body="x")
        with self.assertNumQueries(2):
            self.client.get(self.question.get_absolute_url())


class SolutionTests(QuestionTestCase):
    def test_member_posts_a_solution(self):
        self.client.force_login(self.other)
        response = self.client.post(self.url("solve", self.question), {"body": "Use for", "is_accepted": "on"})
        solution = Solution.objects.get(author=self.other)
        self.assertRedirects(response, solution.get_absolute_url())
        self.assertEqual((solution.question, solution.is_accepted), (self.question, False))

    def test_asker_cannot_answer_own_question(self):
        self.client.force_login(self.asker)
        response = self.client.post(self.url("solve", self.question), {"body": "Me"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Solution.objects.count(), 1)

    def test_guest_cannot_post(self):
        for url in (self.url("solve", self.question), self.url("accept", self.solution)):
            self.assertRedirects(self.client.post(url, {"body": "x"}), f"{reverse('accounts:login')}?next={url}")
        self.assertEqual(Solution.objects.count(), 1)

    def test_failed_solution_keeps_text_on_the_question_page(self):
        self.client.force_login(self.other)
        page = self.client.post(self.url("solve", self.question), {"body": "", "code": "my_code()"})
        self.assertTemplateUsed(page, "questions/detail.html")
        self.assertContains(page, "my_code()")
        self.assertContains(page, "This field is required.")
        self.assertContains(page, "Loop never ends")

    def test_get_is_refused_for_post_only_pages(self):
        for user in (None, self.asker):
            if user:
                self.client.force_login(user)
            self.assertEqual(self.client.get(self.url("solve", self.question)).status_code, 405)
            self.assertEqual(self.client.get(self.url("accept", self.solution)).status_code, 405)

    def test_author_edits_and_deletes_until_accepted(self):
        self.client.force_login(self.solver)
        edit, delete = self.url("solution_edit", self.solution), self.url("solution_delete", self.solution)
        self.assertContains(self.client.get(edit), "Add a break")
        self.assertRedirects(self.client.post(edit, {"body": "Better"}), self.solution.get_absolute_url())
        self.solution.refresh_from_db()
        self.assertEqual(self.solution.body, "Better")
        self.assertContains(self.client.get(delete), "Delete this solution?")
        self.assertRedirects(self.client.post(delete), self.question.get_absolute_url())
        self.assertFalse(Solution.objects.exists())

    def test_invalid_solution_edit_keeps_text_and_saves_nothing(self):
        self.client.force_login(self.solver)
        page = self.client.post(self.url("solution_edit", self.solution), {"body": "", "code": "kept()"})
        self.assertContains(page, "kept()")
        self.assertContains(page, "This field is required.")
        self.solution.refresh_from_db()
        self.assertEqual((self.solution.body, self.solution.code), ("Add a break", ""))

    def test_others_and_accepted_solutions_are_403(self):
        def check():
            for name in ("solution_edit", "solution_delete"):
                url = self.url(name, self.solution)
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {"body": "Changed"}).status_code, 403)
            self.solution.refresh_from_db()
            self.assertEqual(self.solution.body, "Add a break")

        self.client.force_login(self.asker)
        check()
        accept_solution(self.solution, by=self.asker)
        self.client.force_login(self.solver)
        check()

    def test_accept_during_an_edit_wins(self):
        real_is_valid = SolutionForm.is_valid

        def accept_then_validate(form):
            accept_solution(self.solution, by=self.asker)
            return real_is_valid(form)

        self.client.force_login(self.solver)
        with patch.object(SolutionForm, "is_valid", accept_then_validate):
            response = self.client.post(self.url("solution_edit", self.solution), {"body": "Changed"})
        self.assertEqual(response.status_code, 403)
        self.solution.refresh_from_db()
        self.assertEqual((self.solution.body, self.solution.is_accepted), ("Add a break", True))

    def test_accept_during_a_delete_wins(self):
        accept_solution(self.solution, by=self.asker)
        self.client.force_login(self.solver)
        # self.solution was loaded before the accept, so it is what a slow request would hold.
        with patch("questions.views.get_own_open_solution", return_value=self.solution):
            response = self.client.post(self.url("solution_delete", self.solution))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Solution.objects.filter(pk=self.solution.pk, is_accepted=True).exists())


class AcceptTests(QuestionTestCase):
    def accept(self, solution, user):
        self.client.force_login(user)
        response = self.client.post(self.url("accept", solution))
        self.assertRedirects(response, solution.get_absolute_url(), fetch_redirect_response=False)
        return self.message(response)

    def assertPaid(self, user, points):
        user.refresh_from_db()
        self.assertEqual((user.balance, user.reputation), (points, points))
        self.assertEqual(sum(row.amount for row in user.point_transactions.all()), points)

    def test_accepted_solution_pays_exactly_once(self):
        self.assertIn("Solution accepted", self.accept(self.solution, self.asker))
        self.assertIn("already accepted", self.accept(self.solution, self.asker))
        self.assertPaid(self.solver, 25)
        self.assertEqual(PointTransaction.objects.count(), 1)

    def test_second_solution_cannot_be_accepted(self):
        second = Solution.objects.create(question=self.question, author=self.other, body="Or return")
        self.accept(self.solution, self.asker)
        self.assertIn("already has an accepted solution", self.accept(second, self.asker))
        second.refresh_from_db()
        self.assertFalse(second.is_accepted)
        self.assertPaid(self.other, 0)

    def test_only_the_asker_accepts(self):
        for user in (self.solver, self.other):
            self.assertIn("Only the person who asked", self.accept(self.solution, user))
        self.assertPaid(self.solver, 0)

    def test_cannot_accept_own_solution(self):
        # The site refuses these, but one could exist through the admin or old data.
        own = Solution.objects.create(question=self.question, author=self.asker, body="Me")
        self.assertIn("your own solution", self.accept(own, self.asker))
        self.assertPaid(self.asker, 0)

    def test_deleting_the_question_keeps_points_and_history(self):
        self.accept(self.solution, self.asker)
        self.client.post(self.url("delete", self.question))
        self.assertFalse(Question.objects.exists())
        self.assertPaid(self.solver, 25)
        row = PointTransaction.objects.get()
        self.assertEqual((row.solution, row.note), (None, "Loop never ends"))
