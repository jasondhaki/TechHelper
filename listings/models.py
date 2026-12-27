from django.conf import settings
from django.core.validators import URLValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone


class ListingQuerySet(models.QuerySet):
    def open(self):
        """Active listings whose deadline has not passed."""
        return self.filter(Q(deadline__isnull=True) | Q(deadline__gte=timezone.localdate()), is_active=True)


class Listing(models.Model):
    class Kind(models.TextChoices):
        JOB = "job", "Job"
        INTERNSHIP = "internship", "Internship"

    kind = models.CharField(max_length=12, choices=Kind, default=Kind.JOB)
    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    location = models.CharField(max_length=200)
    description = models.TextField(max_length=10_000)
    apply_url = models.URLField("apply link", validators=[URLValidator(schemes=["http", "https"])])
    deadline = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, editable=False, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = ListingQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return f"{self.title} at {self.company}"

    def get_absolute_url(self):
        return reverse("listings:detail", args=[self.pk])
