from types import SimpleNamespace
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.db.models import Sum
from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from google.genai.interactions import Interaction

from points.models import PointTransaction
from points.services import add_points

from . import gemini
from .gemini import AIBusy, AIError
from .models import ChatMessage, ChatSession
from .services import ChatError, end_session, refund_if_unanswered, send_message, start_session
from .templatetags.ai_markdown import ai_markdown

STEPS = [{"type": "thought", "signature": "c2ln"}, {"type": "model_output", "content": [{"type": "text", "text": "Hi"}]}]
LIST = reverse("assistant:list")


def make_user(username="ada", points=100):
    user = get_user_model().objects.create_user(username)
    if points:
        add_points(user, points, "signup")
    return user


class AssistantTestCase(TestCase):
    """Replaces Gemini in every test, so nothing here can reach the network."""

    def setUp(self):
        patcher = patch("assistant.services.ask", return_value=("Use a **list**.", STEPS))
        self.ask = patcher.start()
        self.addCleanup(patcher.stop)
        self.user = make_user()
        self.client.force_login(self.user)

    def assertBalance(self, expected):
        self.user.refresh_from_db()
        self.assertEqual(self.user.balance, expected)
        self.assertEqual(self.user.point_transactions.aggregate(total=Sum("amount"))["total"] or 0, expected)

    def make_session(self, pairs=0, status="active"):
        """A paid session with `pairs` answered messages."""
        session = ChatSession.objects.create(user=self.user, title="Lists", cost=50, status=status)
        for number in range(pairs):
            session.messages.create(role="user", text=f"Question {number}")
            session.messages.create(role="assistant", text="Answer", raw_steps=STEPS)
        return session

    def url(self, session, name="chat"):
        return reverse(f"assistant:{name}", args=[session.pk])


class StartTests(AssistantTestCase):
    def test_start_costs_50_and_saves_both_messages(self):
        response = self.client.post(LIST, {"text": "How do\nlists work?"})
        session = ChatSession.objects.get()
        self.assertRedirects(response, self.url(session))
        self.assertBalance(50)
        self.assertEqual((session.status, session.cost, session.title), ("active", 50, "How do lists work?"))
        self.assertEqual([m.role for m in session.messages.all()], ["user", "assistant"])
        self.assertEqual(session.messages.last().raw_steps, STEPS)

    def test_staff_visible_history_has_no_chat_text(self):
        self.client.post(LIST, {"text": "my secret question"})
        self.assertFalse(PointTransaction.objects.filter(note__contains="secret").exists())

    def test_too_few_points(self):
        self.client.force_login(make_user("poor", points=49))
        page = self.client.get(LIST)
        self.assertContains(page, "You need 50 points to start a session. You have 49.")
        self.assertContains(page, " disabled>Start session (50 points)")
        page = self.client.post(LIST, {"text": "keep me"})
        self.assertContains(page, "keep me")
        self.assertFalse(ChatSession.objects.exists())
        self.ask.assert_not_called()

    def test_failed_first_reply_refunds_and_keeps_text(self):
        self.ask.side_effect = AIError
        page = self.client.post(LIST, {"text": "keep my text"})
        # assertContains treats the text as already escaped, so match the escaped quote.
        self.assertContains(page, "The assistant couldn&#x27;t reply. Please try again. Your 50 points were returned.")
        self.assertContains(page, "keep my text</textarea>")
        self.assertContains(page, ">100 points</a>")  # navbar
        self.assertBalance(100)
        session = ChatSession.objects.get()
        self.assertEqual(session.status, "failed")
        self.assertFalse(session.messages.exists())

    def test_rate_limit_message(self):
        self.ask.side_effect = AIBusy
        page = self.client.post(LIST, {"text": "hello"})
        self.assertContains(
            page, "The assistant is busy, please try again in a minute. Your 50 points were returned."
        )

    def test_length_limit(self):
        page = self.client.post(LIST, {"text": "x" * 4001})
        self.assertContains(page, "at most 4000 characters")
        self.assertBalance(100)
        self.ask.assert_not_called()

    def test_browser_line_endings_count_once(self):
        self.client.post(LIST, {"text": "a\r\n" * 1999 + "bc"})  # 4000 characters in the browser
        self.assertEqual(len(ChatMessage.objects.first().text), 4000)

    def test_empty_message_is_refused(self):
        self.client.post(LIST, {"text": "  "})
        self.assertBalance(100)
        self.ask.assert_not_called()


class ChatTests(AssistantTestCase):
    def test_history_is_sent_back_unchanged(self):
        session = self.make_session(pairs=1)
        response = self.client.post(self.url(session), {"text": "And tuples?"})
        self.assertRedirects(response, self.url(session) + "#latest")

        def turn(text):
            return {"type": "user_input", "content": [{"type": "text", "text": text}]}

        self.ask.assert_called_once_with([turn("Question 0"), *STEPS, turn("And tuples?")])
        self.assertBalance(100)  # only starting a session costs points

    def test_later_failure_gives_no_refund_and_saves_nothing(self):
        session = self.make_session(pairs=1)
        self.ask.side_effect = AIError
        page = self.client.post(self.url(session), {"text": "keep my text"})
        self.assertContains(page, "keep my text</textarea>")
        self.assertContains(page, "Please try again.")
        self.assertNotContains(page, "were returned")
        self.assertBalance(100)
        session.refresh_from_db()
        self.assertEqual((session.status, session.messages.count()), ("active", 2))

    def test_retry_of_an_unanswered_session_can_still_refund(self):
        session = self.make_session()
        self.assertContains(self.client.get(self.url(session)), "no reply yet")
        self.ask.side_effect = AIError
        page = self.client.post(self.url(session), {"text": "keep my text"})
        self.assertTemplateUsed(page, "assistant/list.html")
        self.assertContains(page, "Your 50 points were returned.")
        self.assertContains(page, "keep my text</textarea>")
        self.assertContains(page, f'action="{LIST}"')
        self.assertBalance(150)

    def test_refund_happens_once(self):
        session = self.make_session()
        self.assertTrue(refund_if_unanswered(session))
        self.assertFalse(refund_if_unanswered(session))
        self.assertBalance(150)

    def test_message_20_ends_the_session(self):
        session = self.make_session(pairs=19)
        self.assertContains(self.client.get(self.url(session)), "1 message left")
        self.client.post(self.url(session), {"text": "last"})
        session.refresh_from_db()
        self.assertEqual((session.status, session.messages.count()), ("ended", 40))
        self.assertIsNotNone(session.ended_at)
        page = self.client.get(self.url(session))
        self.assertContains(page, "reached its 20-message limit")
        self.assertNotContains(page, "<textarea")

    def test_message_21_is_refused(self):
        session = self.make_session(pairs=20)  # still active, so only the count can refuse it
        page = self.client.post(self.url(session), {"text": "one more"})
        self.assertContains(page, "reached its 20-message limit")
        self.assertEqual(session.messages.count(), 40)
        self.ask.assert_not_called()

    def test_long_message_is_refused(self):
        session = self.make_session(pairs=1)
        page = self.client.post(self.url(session), {"text": "x" * 4001})
        self.assertContains(page, "at most 4000 characters")
        self.ask.assert_not_called()

    def test_closed_session_is_read_only(self):
        for status, reason in [("ended", "This session has ended."), ("failed", "50 points were returned")]:
            with self.subTest(status):
                session = self.make_session(status=status)
                page = self.client.get(self.url(session))
                self.assertContains(page, reason)
                self.assertNotContains(page, "<textarea")
                page = self.client.post(self.url(session), {"text": "keep my text"})
                self.assertContains(page, "This session is closed.")
                self.assertContains(page, "keep my text</textarea>")
                self.ask.assert_not_called()

    def test_reply_is_kept_if_user_ended_session_meanwhile(self):
        session = self.make_session(pairs=1)

        def end_then_reply(history):
            end_session(session)
            return "Late reply", STEPS

        self.ask.side_effect = end_then_reply
        send_message(session, "question")
        session.refresh_from_db()
        self.assertEqual((session.status, session.messages.count()), ("ended", 4))

    def test_reply_is_dropped_if_session_was_refunded_meanwhile(self):
        session = self.make_session()

        def refund_then_reply(history):
            refund_if_unanswered(session)
            return "Late reply", STEPS

        self.ask.side_effect = refund_then_reply
        with self.assertRaises(ChatError):
            send_message(session, "question")
        self.assertFalse(session.messages.exists())
        self.assertBalance(150)

    def test_no_refund_is_claimed_if_session_ended_during_first_failure(self):
        session = self.make_session()

        def end_then_fail(history):
            end_session(session)
            raise AIError

        self.ask.side_effect = end_then_fail
        with self.assertRaises(ChatError) as caught:
            send_message(session, "question")
        self.assertNotIn("returned", str(caught.exception))
        self.assertBalance(100)

    def test_messages_are_shown_safely(self):
        session = self.make_session()
        session.messages.create(role="user", text="<script>alert(1)</script>\n    **indented**")
        session.messages.create(role="assistant", text="**bold** <script>alert(2)</script>", raw_steps=STEPS)
        page = self.client.get(self.url(session))
        self.assertContains(page, "&lt;script&gt;alert(1)&lt;/script&gt;\n    **indented**")
        self.assertContains(page, "<strong>bold</strong>")
        self.assertNotContains(page, "alert(2)")
        self.assertContains(page, "paste passwords, keys or private code.")


class AccessTests(AssistantTestCase):
    def test_other_users_session_is_404(self):
        session = self.make_session(pairs=1)
        self.client.force_login(make_user("eve"))
        self.assertEqual(self.client.get(self.url(session)).status_code, 404)
        self.assertEqual(self.client.post(self.url(session), {"text": "hi"}).status_code, 404)
        self.assertEqual(self.client.post(self.url(session, "end")).status_code, 404)
        self.assertNotContains(self.client.get(LIST), self.url(session))
        session.refresh_from_db()
        self.assertEqual(session.status, "active")
        self.ask.assert_not_called()

    def test_login_is_required(self):
        session = self.make_session()
        self.client.logout()
        for url in (LIST, self.url(session), self.url(session, "end")):
            self.assertRedirects(self.client.post(url), f"{reverse('accounts:login')}?next={url}")

    def test_end_needs_post(self):
        session = self.make_session(pairs=1)
        self.assertEqual(self.client.get(self.url(session, "end")).status_code, 405)
        page = self.client.post(self.url(session, "end"), follow=True)
        self.assertContains(page, "Session ended.")
        session.refresh_from_db()
        self.assertEqual(session.status, "ended")
        self.assertIsNotNone(session.ended_at)

    def test_list_shows_every_status(self):
        self.assertContains(self.client.get(LIST), "No sessions yet.")
        for status in ("active", "ended", "failed"):
            self.make_session(status=status)
        page = self.client.get(LIST)
        for text in ("Active</span>", "Ended</span>", "Failed</span>", "50 points returned"):
            self.assertContains(page, text)


class NoOpenTransactionTests(TransactionTestCase):
    """TestCase wraps each test in a transaction, so this check needs TransactionTestCase."""

    def test_gemini_is_called_outside_a_transaction(self):
        def check(history):
            self.assertFalse(connection.in_atomic_block)
            return "Hi", STEPS

        user = make_user()
        with patch("assistant.services.ask", side_effect=check) as ask:
            session = start_session(user, "first")
            send_message(session, "second")
        self.assertEqual(ask.call_count, 2)


@override_settings(GEMINI_API_KEY="test-key", GEMINI_MODEL="test-model")
class GeminiTests(SimpleTestCase):
    def setUp(self):
        patcher = patch("assistant.gemini.genai.Client")
        self.client_class = patcher.start()
        self.addCleanup(patcher.stop)
        self.create = self.client_class.return_value.interactions.create

    def reply(self, text="Hi", status="completed"):
        # Real SDK steps, to prove that saving and loading them changes nothing.
        steps = Interaction.model_validate(
            {"id": "", "status": status, "steps": STEPS, "created": "2026-01-01T00:00:00Z", "updated": "2026-01-01T00:00:00Z"}
        ).steps
        return SimpleNamespace(output_text=text, status=status, steps=steps)

    def test_reply_and_request(self):
        self.create.return_value = self.reply()
        self.assertEqual(gemini.ask(["history"]), ("Hi", STEPS))
        sent = self.create.call_args.kwargs
        self.assertEqual((sent["model"], sent["input"], sent["store"]), ("test-model", ["history"], False))
        self.assertEqual(sent["timeout"], settings.AI_TIMEOUT_SECONDS)
        self.assertEqual(
            sent["generation_config"],
            {"max_output_tokens": settings.AI_MAX_OUTPUT_TOKENS, "thinking_level": settings.AI_THINKING_LEVEL},
        )
        options = self.client_class.call_args.kwargs["http_options"]
        self.assertEqual(options.retry_options.attempts, 1)

    def test_incomplete_reply_says_so(self):
        self.create.return_value = self.reply("```python\nx = 1", status="incomplete")
        text, steps = gemini.ask([])
        self.assertTrue(text.startswith("```python\nx = 1\n```\n"))
        self.assertIn("cut short", text)
        self.assertEqual(steps, STEPS)  # the note is for the reader, not the model

    def test_errors(self):
        rate_limit = Exception("secret chat text")
        rate_limit.status_code = 429
        for error, expected in [(rate_limit, AIBusy), (TimeoutError("secret chat text"), AIError)]:
            with self.subTest(expected), self.assertLogs("assistant.gemini") as logs:
                self.create.side_effect = error
                with self.assertRaises(AIError) as caught:
                    gemini.ask([])
                self.assertIs(type(caught.exception), expected)
                self.assertNotIn("secret", "".join(logs.output))

    def test_empty_reply_is_an_error(self):
        for text in (None, "", "\n"):
            self.create.return_value = self.reply(text)
            with self.subTest(text), self.assertLogs("assistant.gemini"), self.assertRaises(AIError):
                gemini.ask([])

    def test_missing_settings(self):
        for name in ("GEMINI_API_KEY", "GEMINI_MODEL"):
            with self.subTest(name), override_settings(**{name: ""}), self.assertLogs("assistant.gemini"):
                with self.assertRaises(AIError):
                    gemini.ask([])
        self.client_class.assert_not_called()


class MarkdownTests(SimpleTestCase):
    def test_removes_unsafe_html(self):
        html = ai_markdown(
            "<script>alert(1)</script> ![x](https://evil.example/a.png) [a](javascript:alert(1)) "
            '<b onclick="x()">b</b> [ok](https://example.com)'
        )
        for bad in ("script", "<img", "onclick", "evil.example"):
            self.assertNotIn(bad, html)
        self.assertIn('href="https://example.com"', html)

    def test_keeps_code_language_and_escapes_code(self):
        html = ai_markdown("```python\nprint('<script>')\n```")
        self.assertIn('class="language-python"', html)
        self.assertIn("&lt;script&gt;", html)

    def test_code_inside_numbered_steps(self):
        html = ai_markdown("1. Do this:\n\n   ```python\n   if x:\n       y = 2\n   ```\n\n2. Then")
        self.assertIn('<pre><code class="language-python">if x:\n    y = 2\n</code></pre>', html)
        self.assertIn('<ol start="2">', html)

    def test_keeps_tables(self):
        self.assertIn("<td>1</td>", ai_markdown("| a |\n|---|\n| 1 |"))
