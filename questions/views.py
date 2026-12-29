from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from points.services import PointsError, accept_solution

from .forms import QuestionForm, SolutionForm
from .models import Language, Question, Solution

PER_PAGE = 20


def question_list(request):
    questions = Question.objects.with_status().prefetch_related("tags")
    # SQLite refuses very long search patterns, so cut the text to the input's maxlength.
    q = request.GET.get("q", "").strip()[:200]
    language = request.GET.get("language", "")
    if language not in Language.values:
        language = ""
    tag = request.GET.get("tag", "").strip().lower()[:30]
    if q:
        questions = questions.filter(Q(title__icontains=q) | Q(body__icontains=q))
    if language:
        questions = questions.filter(language=language)
    if tag:
        questions = questions.filter(tags__name=tag)
    context = {
        # get_page() shows the nearest real page when the number is wrong.
        "page_obj": Paginator(questions, PER_PAGE).get_page(request.GET.get("page")),
        "q": q,
        "language": language,
        "tag": tag,
        "languages": Language.choices,
    }
    return render(request, "questions/list.html", context)


def render_detail(request, question, form):
    """Shared by `detail` and by `solve` when the answer has errors."""
    my_votes = Solution.upvoters.through.objects.filter(solution=OuterRef("pk"), user=request.user.pk)
    solutions = list(
        question.solutions.select_related("author")
        .annotate(vote_count=Count("upvoters"), has_voted=Exists(my_votes))
        .order_by("-is_accepted", "-vote_count", "created_at", "pk")
    )
    context = {
        "question": question,
        "tags": question.tags.all(),
        "solutions": solutions,
        "is_solved": any(solution.is_accepted for solution in solutions),
        "is_asker": question.author_id == request.user.pk,
        "form": form,
    }
    return render(request, "questions/detail.html", context)


def detail(request, pk):
    question = get_object_or_404(Question.objects.select_related("author"), pk=pk)
    return render_detail(request, question, SolutionForm())


@login_required
def create(request):
    form = QuestionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.instance.author = request.user
        question = form.save()
        messages.success(request, "Question posted.")
        return redirect(question)
    return render(request, "questions/form.html", {"form": form})


def get_own_question(request, pk):
    question = get_object_or_404(Question, pk=pk)
    if question.author_id != request.user.pk:
        raise PermissionDenied
    return question


@login_required
def edit(request, pk):
    question = get_own_question(request, pk)
    form = QuestionForm(request.POST or None, instance=question)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Question saved.")
        return redirect(question)
    return render(request, "questions/form.html", {"form": form, "question": question})


@login_required
def delete(request, pk):
    question = get_own_question(request, pk)
    if request.method == "POST":
        # Lock first, so nobody can add or accept a solution halfway through.
        with transaction.atomic():
            question.delete()
        messages.success(request, "Question deleted.")
        return redirect("questions:list")
    context = {
        "heading": "Delete this question?",
        "warning": f"“{question.title}” and all its solutions will be deleted. This can't be undone.",
        "cancel_url": question.get_absolute_url(),
    }
    return render(request, "confirm_delete.html", context)


# require_POST comes first, so a GET is a 405 even when logged out.
@require_POST
@login_required
def solve(request, pk):
    question = get_object_or_404(Question.objects.select_related("author"), pk=pk)
    if question.author_id == request.user.pk:
        raise PermissionDenied
    form = SolutionForm(request.POST)
    if form.is_valid():
        solution = form.save(commit=False)
        solution.question = question
        solution.author = request.user
        solution.save()
        messages.success(request, "Solution posted.")
        return redirect(solution)
    return render_detail(request, question, form)


def get_own_open_solution(request, pk):
    """The user's own solution, while it can still be changed."""
    solution = get_object_or_404(Solution.objects.select_related("question"), pk=pk)
    if solution.author_id != request.user.pk or solution.is_accepted:
        raise PermissionDenied
    return solution


@login_required
def solution_edit(request, pk):
    solution = get_own_open_solution(request, pk)
    form = SolutionForm(request.POST or None, instance=solution)
    if request.method == "POST" and form.is_valid():
        # Not form.save(): the solution may have been accepted since we loaded it,
        # and a full save would also write the old is_accepted back.
        changed = Solution.objects.filter(pk=solution.pk, is_accepted=False).update(**form.cleaned_data)
        if changed != 1:
            raise PermissionDenied
        messages.success(request, "Solution saved.")
        return redirect(solution)
    return render(request, "questions/solution_form.html", {"form": form, "solution": solution})


@login_required
def solution_delete(request, pk):
    solution = get_own_open_solution(request, pk)
    if request.method == "POST":
        # Django selects the rows, then deletes them. The transaction locks the
        # database first, so the solution can't be accepted between those steps.
        with transaction.atomic():
            deleted, _ = Solution.objects.filter(pk=solution.pk, is_accepted=False).delete()
        if not deleted:
            raise PermissionDenied
        messages.success(request, "Solution deleted.")
        return redirect(solution.question)
    context = {"heading": "Delete this solution?", "cancel_url": solution.get_absolute_url()}
    return render(request, "confirm_delete.html", context)


@require_POST
@login_required
def accept(request, pk):
    solution = get_object_or_404(Solution.objects.select_related("question", "author"), pk=pk)
    try:
        accept_solution(solution, by=request.user)
    except PointsError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f"Solution accepted. {solution.author.username} earned points for it.")
    return redirect(solution)


# Two URLs instead of one toggle, so sending the same form twice changes nothing.
@require_POST
@login_required
def upvote(request, pk):
    solution = get_object_or_404(Solution, pk=pk)
    if solution.author_id == request.user.pk:
        raise PermissionDenied
    solution.upvoters.add(request.user)
    return redirect(solution)


@require_POST
@login_required
def remove_upvote(request, pk):
    solution = get_object_or_404(Solution, pk=pk)
    solution.upvoters.remove(request.user)
    return redirect(solution)
