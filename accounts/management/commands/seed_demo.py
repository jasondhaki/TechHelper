"""Fill an empty development site with example content.

Points move only through points/services.py, so every balance matches its history.
"""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from assistant.models import ChatMessage, ChatSession
from listings.models import Listing
from notes.models import Note
from points.models import PointRequest, PointTransaction
from points.services import accept_solution, add_points, approve_request, spend_points
from questions.models import Language, Question

PASSWORD = "demo-only-password"
STAFF = "demo_staff"
MEMBERS = {
    "demo_amina": ("Second-year student learning web development.", "Python, SQL"),
    "demo_ben": ("Front-end developer. I like small, readable components.", "JavaScript, CSS"),
    "demo_chloe": ("Backend developer who writes a lot of queries.", "Java, Go, SQL"),
    "demo_daniel": ("Systems programmer, slowly learning the web.", "C, Bash"),
}

# Each solution is (author, explanation, code, accepted).
QUESTIONS = [
    {
        "author": "demo_amina",
        "language": Language.PYTHON,
        "title": "Why does my list keep items from the previous call?",
        "body": "I expected a new list each time, but the second call prints ['a', 'b'] instead of ['b'].",
        "code": """def add_item(item, items=[]):
    items.append(item)
    return items


print(add_item("a"))
print(add_item("b"))""",
        "solutions": [
            (
                "demo_ben",
                "You could pass a new list each time you call the function. That works, but it is easy to forget.",
                """def add_item(item, items):
    items.append(item)
    return items


print(add_item("a", []))
print(add_item("b", []))""",
                False,
            ),
            (
                "demo_chloe",
                "Python creates default values once, when it reads the def line, so every call shares one list. "
                "Use None as the default and create the list inside the function.",
                """def add_item(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items


print(add_item("a"))  # ['a']
print(add_item("b"))  # ['b']""",
                True,
            ),
        ],
    },
    {
        "author": "demo_chloe",
        "language": Language.JAVASCRIPT,
        "title": "await inside forEach doesn't wait",
        "body": "\"Done\" is printed before any of the items are saved. How do I make the loop wait?",
        "code": """const save = (item) =>
  new Promise((resolve) => setTimeout(() => { console.log("Saved", item); resolve(); }, 100));

async function saveAll(items) {
  items.forEach(async (item) => {
    await save(item);
  });
  console.log("Done");
}

saveAll([1, 2, 3]);""",
        "solutions": [
            (
                "demo_ben",
                "forEach ignores the promises your callback returns, so nothing waits for them. "
                "A for...of loop saves one item at a time. If the order doesn't matter, "
                "await Promise.all(items.map(save)) runs them together.",
                """async function saveAll(items) {
  for (const item of items) {
    await save(item);
  }
  console.log("Done");
}""",
                True,
            ),
        ],
    },
    {
        "author": "demo_amina",
        "language": Language.SQL,
        "title": "Authors with no books are missing from my count",
        "body": "I want every author with their number of books, including 0. Authors without books don't appear.",
        "code": """SELECT authors.name, COUNT(*) AS book_count
FROM authors
JOIN books ON books.author_id = authors.id
GROUP BY authors.id, authors.name;""",
        "solutions": [
            (
                "demo_chloe",
                "JOIN keeps only authors that have a match. Use LEFT JOIN, and count books.id instead of *: "
                "COUNT(*) would count the empty row as 1, while COUNT(books.id) skips NULLs and gives 0.",
                """SELECT authors.name, COUNT(books.id) AS book_count
FROM authors
LEFT JOIN books ON books.author_id = authors.id
GROUP BY authors.id, authors.name;""",
                True,
            ),
        ],
    },
    {
        "author": "demo_daniel",
        "language": Language.CSS,
        "title": "Long code makes my flex layout wider than the screen",
        "body": "The main column has a <pre> with long lines. It should scroll, but the whole page scrolls instead.",
        "code": """.layout { display: flex; }
.sidebar { flex: 0 0 200px; }
.main { flex: 1; }
.main pre { overflow-x: auto; }""",
        "solutions": [
            (
                "demo_ben",
                "A flex item won't shrink below the width of its content by default, because its min-width is auto. "
                "Set min-width to 0 on the column, and the <pre> can then scroll.",
                """.main {
  flex: 1;
  min-width: 0;
}""",
                False,
            ),
        ],
    },
    {
        "author": "demo_ben",
        "language": Language.JAVA,
        "title": "Two equal strings are not equal with ==",
        "body": "Both variables contain \"yes\", but this prints false.",
        "code": """public class Main {
    public static void main(String[] args) {
        String expected = "yes";
        String answer = new String("yes");
        System.out.println(expected == answer);
    }
}""",
        "solutions": [
            (
                "demo_chloe",
                "== checks whether both variables point to the same object. equals() compares the text. "
                "Calling it on the constant also avoids an error when answer is null.",
                """System.out.println(expected.equals(answer));  // true""",
                True,
            ),
        ],
    },
    {
        "author": "demo_ben",
        "language": Language.BASH,
        "title": "Counter is still 0 after a while loop",
        "body": "The loop runs once for each line, but the last line always prints 0.",
        "code": """count=0
printf 'a\\nb\\nc\\n' | while read -r line; do
  count=$((count + 1))
done
echo "$count\"""",
        "solutions": [
            (
                "demo_daniel",
                "Bash runs each part of a pipe in a subshell, so the loop changes its own copy of count. "
                "Feed the loop with process substitution instead, and it runs in your current shell.",
                """count=0
while read -r line; do
  count=$((count + 1))
done < <(printf 'a\\nb\\nc\\n')
echo "$count"  # 3""",
                False,
            ),
        ],
    },
    {
        "author": "demo_chloe",
        "language": Language.C,
        "title": "Copied string sometimes ends with random characters",
        "body": "This usually works, but a memory checker reports an invalid write. What am I missing?",
        "code": """#include <stdlib.h>
#include <string.h>

char *copy(const char *text) {
    char *result = malloc(strlen(text));
    strcpy(result, text);
    return result;
}""",
        "solutions": [
            (
                "demo_daniel",
                "strlen doesn't count the zero byte that ends a C string, but strcpy writes it. "
                "Allocate one more byte, check that malloc worked, and remember to free the result.",
                """char *copy(const char *text) {
    size_t size = strlen(text) + 1;
    char *result = malloc(size);
    if (result != NULL) {
        memcpy(result, text, size);
    }
    return result;
}""",
                True,
            ),
        ],
    },
    {
        "author": "demo_daniel",
        "language": Language.GO,
        "title": "panic: assignment to entry in nil map",
        "body": "I declared the map, so why does writing to it crash?",
        "code": """package main

import "fmt"

func main() {
	var scores map[string]int
	scores["amina"] = 10
	fmt.Println(scores)
}""",
        "solutions": [],
    },
]


class Command(BaseCommand):
    help = "Add demo users and content. For development only."

    @transaction.atomic
    def handle(self, *args, **options):
        # The demo password is public, so these accounts must never reach a live site.
        if not settings.DEBUG:
            raise CommandError("seed_demo only runs when DEBUG is True.")
        if User.objects.filter(username__in=[*MEMBERS, STAFF]).exists():
            raise CommandError("Demo users already exist. Nothing was added.")

        users = self.create_users()
        self.create_questions(users)
        self.create_point_requests(users)
        self.create_listings(users[STAFF])
        self.create_notes(users)
        self.create_chat(users["demo_amina"])

        self.stdout.write(self.style.SUCCESS("Demo content added."))
        self.stdout.write(f"Members: {', '.join(MEMBERS)}")
        self.stdout.write(f"Staff: {STAFF}")
        self.stdout.write(f"Password for all of them (demo only): {PASSWORD}")

    def create_users(self):
        users = {}
        for username, (bio, expertise) in MEMBERS.items():
            users[username] = User.objects.create_user(username, password=PASSWORD, bio=bio, expertise=expertise)
        call_command("setup_staff_group", stdout=self.stdout)
        users[STAFF] = User.objects.create_user(STAFF, password=PASSWORD, is_staff=True)
        users[STAFF].groups.add(Group.objects.get(name="Moderators"))
        for user in users.values():
            add_points(user, settings.SIGNUP_BONUS, PointTransaction.Kind.SIGNUP)
        return users

    def create_questions(self, users):
        for item in QUESTIONS:
            question = Question.objects.create(
                author=users[item["author"]],
                title=item["title"],
                body=item["body"],
                language=item["language"],
                code=item["code"],
            )
            for author, body, code, accepted in item["solutions"]:
                solution = question.solutions.create(author=users[author], body=body, code=code)
                if accepted:
                    accept_solution(solution, by=question.author)

    def create_point_requests(self, users):
        approved = PointRequest.objects.create(
            user=users["demo_ben"], amount=50, reason="I'd like to use the assistant while learning TypeScript."
        )
        approve_request(approved, by=users[STAFF], note="Good luck with TypeScript.")
        PointRequest.objects.create(
            user=users["demo_daniel"], amount=100, reason="I'm preparing for an exam and want two more AI sessions."
        )

    def create_listings(self, staff):
        today = timezone.localdate()
        job, internship = Listing.Kind.JOB, Listing.Kind.INTERNSHIP
        rows = [
            # (kind, title, company, location, days until the deadline or None, description)
            (job, "Junior Python developer", "Bluefinch Software", "Remote", 30,
             "Help build and test Django apps with a small team. One year of Python, or good personal projects."),
            (internship, "Front-end intern", "Paperlane Studio", "Lisbon, Portugal", 21,
             "Three months working on accessible pages with HTML, CSS and JavaScript. You will have a mentor."),
            (job, "Backend developer (Go)", "Northgate Parcel", "Berlin, Germany", None,
             "Work on delivery tracking services in Go and PostgreSQL. Open until we find the right person."),
            (internship, "Data engineering intern", "Tidewell Analytics", "Remote", 45,
             "Write SQL and Python to clean and check data. Suits a student in their last two years."),
            # Already past its deadline, to show that the site hides it.
            (job, "Support engineer", "Oakbridge Hosting", "Dublin, Ireland", -3,
             "Answer technical questions from customers and fix small problems with Bash and Python."),
        ]
        for kind, title, company, location, days, description in rows:
            Listing.objects.create(
                kind=kind,
                title=title,
                company=company,
                location=location,
                description=description,
                apply_url=f"https://example.com/careers/{company.split()[0].lower()}",
                deadline=None if days is None else today + timedelta(days=days),
                posted_by=staff,
            )

    def create_notes(self, users):
        amina, ben = users["demo_amina"], users["demo_ben"]
        Note.objects.create(
            owner=amina, title="Python traps", body="Never use a list or dict as a default value. Use None instead."
        )
        Note.objects.create(
            owner=amina, title="SQL joins", body="JOIN: only matches.\nLEFT JOIN: every row on the left, matched or not."
        )
        Note.objects.create(
            owner=ben, title="Internship checklist", body="Update CV\nPick two projects to show\nAsk for a reference"
        )

    def create_chat(self, user):
        messages = [
            (ChatMessage.Role.USER, "What is the difference between a list and a tuple in Python?"),
            (
                ChatMessage.Role.ASSISTANT,
                "Both hold items in order. The main difference is that a **list can change** and a **tuple can't**.\n\n"
                "```python\npoint = (3, 4)\nscores = [10, 20]\nscores.append(30)\n```\n\n"
                "What do you think happens if you run `point.append(5)`?",
            ),
            (ChatMessage.Role.USER, "An error, because tuples can't change?"),
            (
                ChatMessage.Role.ASSISTANT,
                "Yes, an `AttributeError`: tuples have no `append` method. Use a tuple for a fixed group of values, "
                "such as coordinates, and a list when items will be added or removed.",
            ),
        ]
        title = messages[0][1][:60]
        spend_points(user, settings.AI_SESSION_COST, PointTransaction.Kind.SESSION)
        # Already ended, so these messages are never sent to Gemini.
        session = ChatSession.objects.create(
            user=user,
            title=title,
            cost=settings.AI_SESSION_COST,
            status=ChatSession.Status.ENDED,
            ended_at=timezone.now(),
        )
        for role, text in messages:
            session.messages.create(role=role, text=text)
