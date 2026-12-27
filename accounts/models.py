from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse


class User(AbstractUser):
    bio = models.TextField(max_length=1000, blank=True)
    expertise = models.CharField(max_length=200, blank=True, help_text="For example: Python, SQL, React")
    # Only points/services.py may change these two.
    balance = models.IntegerField(default=0, editable=False)
    reputation = models.IntegerField(default=0, editable=False)

    class Meta(AbstractUser.Meta):
        constraints = [
            models.CheckConstraint(condition=models.Q(balance__gte=0), name="balance_not_negative"),
        ]

    def save(self, **kwargs):
        """Never write points when saving an existing user.

        This object may hold an old balance, and saving it would undo a newer one.
        """
        if not self._state.adding and kwargs.get("update_fields") is None:
            skip = {"id", "balance", "reputation"}
            kwargs["update_fields"] = [f.name for f in self._meta.concrete_fields if f.name not in skip]
        super().save(**kwargs)

    def get_absolute_url(self):
        return reverse("accounts:profile", args=[self.username])
