from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import User
from assistant.models import ChatSession
from listings.models import Listing
from points.models import PointRequest
from points.services import PointsError, approve_request, reject_request
from questions.models import Question


def home(request):
    context = {
        "questions": Question.objects.with_status()[:5],
        "listings": Listing.objects.open()[:5],
        "reward": settings.ACCEPTED_REWARD,
    }
    return render(request, "home.html", context)


def check_staff(user):
    if not user.is_staff:
        raise PermissionDenied


def check_reviewer(user):
    """Being staff is not enough to give out points. The admin asks for the same permission."""
    check_staff(user)
    if not user.has_perm("points.change_pointrequest"):
        raise PermissionDenied


@login_required
def staff(request):
    check_staff(request.user)
    week_ago = timezone.now() - timedelta(days=7)
    pending = PointRequest.objects.filter(status=PointRequest.Status.PENDING)
    context = {
        "user_count": User.objects.count(),
        "question_count": Question.objects.filter(created_at__gte=week_ago).count(),
        "session_count": ChatSession.objects.filter(created_at__gte=week_ago).count(),
        "pending": pending.select_related("user").order_by("created_at"),  # longest wait first
    }
    return render(request, "staff/dashboard.html", context)


@require_POST
@login_required
def staff_approve(request, pk):
    check_reviewer(request.user)
    point_request = get_object_or_404(PointRequest, pk=pk)
    try:
        approve_request(point_request, request.user)
    except PointsError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f"Approved. {point_request.user} received {point_request.amount} points.")
    return redirect("staff")


@require_POST
@login_required
def staff_reject(request, pk):
    check_reviewer(request.user)
    point_request = get_object_or_404(PointRequest, pk=pk)
    try:
        reject_request(point_request, request.user)
    except PointsError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f"Rejected the request from {point_request.user}.")
    return redirect("staff")
