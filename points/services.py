"""The only code that may change a user's balance or reputation.

Every function here updates the database, not the `user` object in memory.
Call `user.refresh_from_db()` if you need the new balance afterwards.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from questions.models import Solution

from .models import PointRequest, PointTransaction


class PointsError(Exception):
    """Base class. The message is written for the user to read."""


class NotEnoughPoints(PointsError):
    pass


class CannotAccept(PointsError):
    pass


class CannotReview(PointsError):
    pass


@transaction.atomic
def add_points(user, amount, kind, *, reputation=0, solution=None, note=""):
    if amount <= 0 or reputation < 0:
        raise ValueError("amount must be positive")
    get_user_model().objects.filter(pk=user.pk).update(
        balance=F("balance") + amount, reputation=F("reputation") + reputation
    )
    return PointTransaction.objects.create(user=user, amount=amount, kind=kind, solution=solution, note=note)


@transaction.atomic
def spend_points(user, amount, kind, note=""):
    if amount <= 0:
        raise ValueError("amount must be positive")
    # Check and subtract in one step, so two requests can't spend the same points.
    updated = get_user_model().objects.filter(pk=user.pk, balance__gte=amount).update(balance=F("balance") - amount)
    if updated == 0:
        raise NotEnoughPoints(f"You need {amount} points for this.")
    return PointTransaction.objects.create(user=user, amount=-amount, kind=kind, note=note)


def accept_solution(solution, by):
    """Accept a solution and pay its author. This is final."""
    if solution.question.author_id != by.pk:
        raise CannotAccept("Only the person who asked can accept a solution.")
    if solution.author_id == by.pk:
        raise CannotAccept("You can't accept your own solution.")
    try:
        with transaction.atomic():
            changed = Solution.objects.filter(pk=solution.pk, is_accepted=False).update(is_accepted=True)
            if changed != 1:
                raise CannotAccept("This solution is already accepted.")
            add_points(
                solution.author,
                settings.ACCEPTED_REWARD,
                PointTransaction.Kind.ACCEPTED,
                reputation=settings.ACCEPTED_REWARD,
                solution=solution,
                note=solution.question.title,
            )
    except IntegrityError:  # the one_accepted_solution constraint
        raise CannotAccept("This question already has an accepted solution.") from None


def _review(point_request, by, status, note):
    if point_request.user_id == by.pk:
        raise CannotReview("You can't review your own request.")
    # Only one review can change a pending row, so a request is never paid twice.
    changed = PointRequest.objects.filter(pk=point_request.pk, status=PointRequest.Status.PENDING).update(
        status=status, reviewed_by=by, reviewed_at=timezone.now(), admin_note=note
    )
    if changed != 1:
        raise CannotReview("This request was already reviewed.")


@transaction.atomic
def approve_request(point_request, by, note=""):
    _review(point_request, by, PointRequest.Status.APPROVED, note)
    add_points(point_request.user, point_request.amount, PointTransaction.Kind.REQUEST, note=note)


@transaction.atomic
def reject_request(point_request, by, note=""):
    _review(point_request, by, PointRequest.Status.REJECTED, note)
