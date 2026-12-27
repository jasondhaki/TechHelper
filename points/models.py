from django.conf import settings
from django.db import models


class PointTransaction(models.Model):
    """One row for every balance change. Rows are never edited."""

    class Kind(models.TextChoices):
        SIGNUP = "signup", "Welcome bonus"
        ACCEPTED = "accepted", "Solution accepted"
        REQUEST = "request", "Point request approved"
        SESSION = "session", "AI chat session"
        REFUND = "refund", "AI session refund"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="point_transactions")
    amount = models.IntegerField()
    kind = models.CharField(max_length=20, choices=Kind)
    # SET_NULL: deleting a question must never delete points history.
    solution = models.ForeignKey(
        "questions.Solution", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return f"{self.user}: {self.amount:+d} ({self.get_kind_display()})"


class PointRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="point_requests")
    amount = models.PositiveIntegerField()
    reason = models.TextField(max_length=1000)
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDING)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    admin_note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["user"], condition=models.Q(status="pending"), name="one_pending_request"
            ),
        ]

    def __str__(self):
        return f"{self.user} asks for {self.amount} ({self.status})"
