"""Chat session rules. Gemini is always called outside a database transaction,
because an open one would lock SQLite for every other visitor until the reply arrives.
"""

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from points.models import PointTransaction
from points.services import add_points, spend_points

from .gemini import AIBusy, AIError, ask
from .models import ChatMessage, ChatSession

Role = ChatMessage.Role
Status = ChatSession.Status

LIMIT_REACHED = (
    f"This session has reached its {settings.AI_MAX_MESSAGES}-message limit. Start a new one to continue."
)
CLOSED = "This session is closed. Start a new one to continue."


class ChatError(Exception):
    """The message was not answered. The error's text is written for the user to read."""


def start_session(user, text):
    """Charge the user, create a session and send its first message."""
    with transaction.atomic():
        # No note here: staff can read point history, but not chat text.
        spend_points(user, settings.AI_SESSION_COST, PointTransaction.Kind.SESSION)
        session = ChatSession.objects.create(
            user=user, title=" ".join(text.split())[:60], cost=settings.AI_SESSION_COST
        )
    send_message(session, text)
    return session


def send_message(session, text):
    """Send a message and save it with its reply, or raise ChatError and save neither."""
    earlier = list(session.messages.all())
    if count_user_messages(earlier) >= settings.AI_MAX_MESSAGES:
        raise ChatError(LIMIT_REACHED)
    if session.status != Status.ACTIVE:
        raise ChatError(CLOSED)

    try:
        reply, steps = ask(build_history(earlier, text))
    except AIError as exc:
        if isinstance(exc, AIBusy):
            message = "The assistant is busy, please try again in a minute."
        else:
            message = "The assistant couldn't reply. Please try again."
        if refund_if_unanswered(session):
            message += f" Your {session.cost} points were returned."
        raise ChatError(message) from exc

    with transaction.atomic():
        # Another tab may have changed the session while Gemini was replying.
        current = ChatSession.objects.select_for_update().get(pk=session.pk)
        if current.status == Status.FAILED:  # already refunded
            raise ChatError(CLOSED)
        used = count_user_messages(current.messages.all())
        if used >= settings.AI_MAX_MESSAGES:
            raise ChatError(LIMIT_REACHED)
        # If the user ended the session meanwhile, still keep the reply they paid for.
        current.messages.create(role=Role.USER, text=text)
        current.messages.create(role=Role.ASSISTANT, text=reply, raw_steps=steps)
        if used + 1 >= settings.AI_MAX_MESSAGES:
            end_session(current)


def end_session(session):
    """Return True if this call ended the session."""
    changed = ChatSession.objects.filter(pk=session.pk, status=Status.ACTIVE).update(
        status=Status.ENDED, ended_at=timezone.now()
    )
    return changed == 1


@transaction.atomic
def refund_if_unanswered(session):
    """Fail and refund a session that never got a reply. Return True if points were returned."""
    if session.messages.filter(role=Role.ASSISTANT).exists():
        return False
    # Only one call can change an active row, so a session is never refunded twice.
    changed = ChatSession.objects.filter(pk=session.pk, status=Status.ACTIVE).update(
        status=Status.FAILED, ended_at=timezone.now()
    )
    if changed != 1:
        return False
    add_points(session.user, session.cost, PointTransaction.Kind.REFUND)
    return True


def build_history(earlier, text):
    history = []
    for message in earlier:
        if message.role == Role.USER:
            history.append(user_turn(message.text))
        else:
            history.extend(message.raw_steps)
    history.append(user_turn(text))
    return history


def user_turn(text):
    return {"type": "user_input", "content": [{"type": "text", "text": text}]}


def count_user_messages(messages):
    return sum(message.role == Role.USER for message in messages)
