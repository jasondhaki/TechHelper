from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from points.services import NotEnoughPoints

from .forms import MessageForm
from .models import ChatSession
from .services import LIMIT_REACHED, ChatError, count_user_messages, end_session, send_message, start_session


@login_required
def session_list(request):
    form = MessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            session = start_session(request.user, form.cleaned_data["text"])
        except (ChatError, NotEnoughPoints) as exc:
            form.add_error(None, str(exc))
        else:
            return redirect(session)
    return render_list(request, form)


def render_list(request, form):
    # Services change the balance in the database, not on request.user.
    request.user.refresh_from_db()
    sessions = Paginator(request.user.chat_sessions.all(), 20)
    context = {
        "form": form,
        "cost": settings.AI_SESSION_COST,
        "max_messages": settings.AI_MAX_MESSAGES,
        "can_start": request.user.balance >= settings.AI_SESSION_COST,
        "page_obj": sessions.get_page(request.GET.get("page")),
    }
    return render(request, "assistant/list.html", context)


@login_required
def chat(request, pk):
    session = get_object_or_404(ChatSession, pk=pk, user=request.user)
    form = MessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            send_message(session, form.cleaned_data["text"])
        except ChatError as exc:
            form.add_error(None, str(exc))
        else:
            return redirect(f"{session.get_absolute_url()}#latest")

    session.refresh_from_db()
    if request.method == "POST" and session.status != ChatSession.Status.ACTIVE:
        # A closed chat has no form, so keep the text in the "new session" form.
        return render_list(request, form)

    chat_messages = list(session.messages.all())
    context = {
        "session": session,
        "chat_messages": chat_messages,
        "messages_left": max(settings.AI_MAX_MESSAGES - count_user_messages(chat_messages), 0),
        "limit_reached": LIMIT_REACHED,
        "form": form,
    }
    return render(request, "assistant/chat.html", context)


@login_required
@require_POST
def end(request, pk):
    session = get_object_or_404(ChatSession, pk=pk, user=request.user)
    if end_session(session):
        messages.success(request, "Session ended.")
    return redirect(session)
