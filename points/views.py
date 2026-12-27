from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render

from .forms import PointRequestForm
from .models import PointRequest


def get_pending(user):
    return user.point_requests.filter(status=PointRequest.Status.PENDING).first()


@login_required
def history(request):
    rows = request.user.point_transactions.select_related("solution")
    page_obj = Paginator(rows, 20).get_page(request.GET.get("page"))
    context = {
        "page_obj": page_obj,
        "pending": get_pending(request.user),
        # Newest first. Lets the user see that a request was rejected, and why.
        "latest_request": request.user.point_requests.first(),
    }
    return render(request, "points/history.html", context)


@login_required
def request_points(request):
    form = PointRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        point_request = form.save(commit=False)
        point_request.user = request.user
        try:
            # The one_pending_request constraint refuses a second request, even if
            # two arrive together. Catch the error outside atomic(), after its rollback.
            with transaction.atomic():
                point_request.save()
        except IntegrityError:
            messages.error(request, "You already have a pending request. Wait for a review before sending another.")
            return redirect("points:request")
        messages.success(request, "Request sent. A staff member will review it.")
        return redirect("points:history")
    return render(request, "points/request.html", {"form": form, "pending": get_pending(request.user)})
