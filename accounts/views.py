from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from points.models import PointTransaction
from points.services import add_points

from .forms import ProfileForm, SignupForm
from .models import User


def signup(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        # Both or neither: no account without its bonus, no bonus without a history row.
        with transaction.atomic():
            user = form.save()
            add_points(user, settings.SIGNUP_BONUS, PointTransaction.Kind.SIGNUP)
        # login() saves last_login with update_fields, so it can't undo the bonus.
        login(request, user)
        messages.success(request, f"Welcome! You have {settings.SIGNUP_BONUS} points to start with.")
        return redirect("home")
    return render(request, "accounts/signup.html", {"form": form, "bonus": settings.SIGNUP_BONUS})


def profile(request, username):
    person = get_object_or_404(User, username=username)
    context = {
        "person": person,
        "questions": person.questions.all()[:5],
        "solutions": person.solutions.select_related("question").order_by("-created_at")[:5],
    }
    return render(request, "accounts/profile.html", context)


@login_required
def edit(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        # A plain save() would also write the old balance back.
        user.save(update_fields=["bio", "expertise"])
        messages.success(request, "Profile saved.")
        return redirect(user)
    return render(request, "accounts/edit.html", {"form": form})
