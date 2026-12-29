from django.conf import settings
from django.db import models
from django.urls import reverse


class Language(models.TextChoices):
    """Values are Prism.js names, so templates can use them as CSS classes."""

    PYTHON = "python", "Python"
    JAVASCRIPT = "javascript", "JavaScript"
    TYPESCRIPT = "typescript", "TypeScript"
    JAVA = "java", "Java"
    C = "c", "C"
    CPP = "cpp", "C++"
    CSHARP = "csharp", "C#"
    PHP = "php", "PHP"
    RUBY = "ruby", "Ruby"
    GO = "go", "Go"
    RUST = "rust", "Rust"
    SQL = "sql", "SQL"
    HTML = "html", "HTML"
    CSS = "css", "CSS"
    BASH = "bash", "Bash"
    JSON = "json", "JSON"
    PLAIN = "plain", "Other"


class Tag(models.Model):
    """A topic such as "django". Names are cleaned by QuestionForm."""

    name = models.CharField(max_length=30, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class QuestionQuerySet(models.QuerySet):
    def with_status(self):
        """Add what a question row shows, so a list doesn't run extra queries per row."""
        accepted = Solution.objects.filter(question=models.OuterRef("pk"), is_accepted=True)
        return (
            self.select_related("author")
            .annotate(solution_count=models.Count("solutions"), is_solved=models.Exists(accepted))
            # Django ignores Meta.ordering when a query counts related rows.
            .order_by("-created_at", "-pk")
        )


class Question(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="questions")
    title = models.CharField(max_length=200)
    body = models.TextField("details", max_length=10_000)
    language = models.CharField(max_length=20, choices=Language, default=Language.PYTHON)
    code = models.TextField("source code", max_length=30_000, blank=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name="questions")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = QuestionQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("questions:detail", args=[self.pk])


class Solution(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="solutions")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="solutions")
    body = models.TextField("explanation", max_length=10_000)
    code = models.TextField("source code", max_length=30_000, blank=True)
    # Only points/services.py may change this.
    is_accepted = models.BooleanField(default=False, editable=False)
    # Django stores one row per solution and user, so nobody can vote twice.
    upvoters = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, editable=False, related_name="upvoted_solutions"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_accepted", "created_at", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["question"], condition=models.Q(is_accepted=True), name="one_accepted_solution"
            ),
        ]

    def __str__(self):
        return f"Solution {self.pk} to question {self.question_id}"

    def get_absolute_url(self):
        return f"{reverse('questions:detail', args=[self.question_id])}#solution-{self.pk}"
