# Backend

Models, rules, routes, AI and tests. Scope and phases are in `TechHelper-Plan.md`; settings and deployment are in `systems.md`. Items marked **(added)** fill a gap in the plan.

## Apps

| App | Owns |
|---|---|
| `config` | Settings, root URLs, home page, `/staff/` dashboard |
| `accounts` | `User`, signup, login, logout, profile |
| `questions` | `Question`, `Solution` |
| `points` | `PointTransaction`, `PointRequest`, `services.py` |
| `notes` | `Note` |
| `listings` | `Listing` |
| `assistant` | `ChatSession`, `ChatMessage`, `gemini.py`, `services.py` |

A view checks access, validates with a form, calls a service if one exists, and returns a response.

## Models

Fields are listed in section 4 of the plan. Details it leaves open:

| Model | Details |
|---|---|
| `User` | `balance` and `reputation` are `IntegerField(default=0)`. `AUTH_USER_MODEL = "accounts.User"` |
| `Question` | `author` CASCADE. `language` uses `LANGUAGES` below. `code` may be blank. Newest first |
| `Solution` | `question` CASCADE, `author` CASCADE. `code` may be blank. Accepted first, then oldest first. No language field, so it uses the question's |
| `PointTransaction` | `user` CASCADE. `solution` **SET_NULL**, so deleting a question never deletes history rows. Newest first |
| `PointRequest` | `user` CASCADE, `reviewed_by` SET_NULL. `status`: `pending`, `approved`, `rejected`. The form accepts amounts from 1 to `MAX_POINT_REQUEST` |
| `Note` | `owner` CASCADE. Most recently updated first |
| `Listing` | `posted_by` SET_NULL. `deadline` is an optional `DateField`. `apply_url` is a `URLField` limited to `http` and `https` |
| `ChatSession` | `user` CASCADE. `status`: `active`, `ended`, `failed`. `cost` records the price paid. `title` is the first 60 characters of the first message |
| `ChatMessage` | `session` CASCADE. `role`: `user`, `assistant`. `raw_steps` is a nullable `JSONField`. Oldest first |

Transaction kinds: `signup`, `accepted`, `request`, `session`, `refund`.

`LANGUAGES` values are Prism names, so templates can use them directly: `python`, `javascript`, `typescript`, `java`, `c`, `cpp`, `csharp`, `php`, `ruby`, `go`, `rust`, `sql`, `html`, `css`, `bash`, `json`, `plain`.

Constraints (Django 5.2 uses `condition=`; `check=` is deprecated):

```python
# User
models.CheckConstraint(condition=models.Q(balance__gte=0), name="balance_not_negative")
# Solution
models.UniqueConstraint(fields=["question"], condition=models.Q(is_accepted=True),
                        name="one_accepted_solution")
# PointRequest
models.UniqueConstraint(fields=["user"], condition=models.Q(status="pending"),
                        name="one_pending_request")
```

`User` must subclass `AbstractUser.Meta` when it adds a `Meta` class.

## Points: `points/services.py`

Amounts come from settings (`systems.md`). Every function is `@transaction.atomic`.

| Function | Does | Refuses when |
|---|---|---|
| `add_points(user, amount, kind, *, reputation=0, solution=None, note="")` | Adds with `F()`, writes a row | Amount is not positive |
| `spend_points(user, amount, kind, note="")` | Conditional subtract, writes a row (plan 7.1) | Balance is too low: `NotEnoughPoints` |
| `accept_solution(solution, by)` | Marks it accepted, pays its author | `by` isn't the asker, the author is the asker, or one is already accepted |
| `approve_request(point_request, by, note="")` | Marks it approved, pays the user | It isn't pending, or `by` made it |
| `reject_request(point_request, by, note="")` | Marks it rejected | It isn't pending, or `by` made it |

**The pattern for "only once":** change the state with a conditional update, and pay only if exactly one row changed.

```python
changed = PointRequest.objects.filter(pk=point_request.pk, status="pending").update(
    status="approved", reviewed_by=by, reviewed_at=timezone.now(), admin_note=note)
if changed != 1:
    raise AlreadyReviewed
add_points(point_request.user, point_request.amount, "request")
```

Watch for:

- **Signup bonus:** a new user starts at 0. The signup view saves the user and calls `add_points(..., "signup")` in one `atomic()` block. `createsuperuser` gives no bonus, and the balance still matches the history.
- **Stale users:** services update the database, not the `user` object in memory. A later plain `user.save()` would restore the old balance. Use `update_fields`. This includes the profile form, because `ModelForm.save()` writes every field: call `form.save(commit=False)`, then `user.save(update_fields=["bio", "expertise"])`.
- **Accepting twice:** update with `is_accepted=False` in the filter. If a different solution was accepted at the same moment, the constraint raises `IntegrityError`; catch it outside the `atomic()` block and show "already accepted".

## Routes

Names are `app:name`. "Owner" means a non-owner gets a 404.

| URL | Method | Name | Access |
|---|---|---|---|
| `/` | GET | `home` | Everyone |
| `/accounts/signup/` | GET, POST | `accounts:signup` | Everyone |
| `/accounts/login/` | GET, POST | `accounts:login` | Everyone |
| `/accounts/logout/` | POST | `accounts:logout` | Member |
| `/accounts/profile/` **(added)** | GET, POST | `accounts:edit` | Member |
| `/u/<username>/` | GET | `accounts:profile` | Everyone |
| `/questions/` | GET | `questions:list` | Everyone |
| `/questions/new/` | GET, POST | `questions:create` | Member |
| `/questions/<id>/` | GET | `questions:detail` | Everyone |
| `/questions/<id>/edit/`, `/delete/` | GET, POST | `questions:edit`, `questions:delete` | Author |
| `/questions/<id>/solutions/` **(added)** | POST | `questions:solve` | Member, not the asker |
| `/solutions/<id>/edit/`, `/delete/` **(added)** | GET, POST | `questions:solution_edit`, `questions:solution_delete` | Author, until accepted |
| `/solutions/<id>/accept/` | POST | `questions:accept` | Asker |
| `/points/` | GET | `points:history` | Member |
| `/points/request/` | GET, POST | `points:request` | Member |
| `/notes/`, `/notes/new/` | GET; GET, POST | `notes:list`, `notes:create` | Member, own notes |
| `/notes/<id>/edit/`, `/delete/` | GET, POST | `notes:edit`, `notes:delete` | Owner |
| `/listings/`, `/listings/<id>/` | GET | `listings:list`, `listings:detail` | Everyone |
| `/ai/` | GET, POST | `assistant:list` | Member. POST starts a session |
| `/ai/<id>/` | GET, POST | `assistant:chat` | Owner. POST sends a message |
| `/ai/<id>/end/` **(added)** | POST | `assistant:end` | Owner |
| `/staff/` | GET | `staff` | Staff |
| `/staff/requests/<id>/approve/`, `/reject/` **(added)** | POST | `staff_approve`, `staff_reject` | Staff |
| `/admin/` | | | Staff |

- Question search is `icontains` on title and body (`?q=`), plus `?language=`. Lists show 20 per page.
- Listings show only if `is_active` and the deadline is empty or not past. Filter with `?kind=job` or `?kind=internship`.
- Editing someone else's question or solution returns 403, because it is public. Notes and chats return 404, so their existence stays private.
- Delete pages use GET to confirm and POST to delete.
- Staff views use `@login_required` plus an `is_staff` check that returns 403.

## AI assistant

### `assistant/gemini.py`

The only file that imports `google.genai`. The request arguments, timeout unit, response shape and errors below were tested with `google-genai` 3.12.0 against a fake local server. **The real API and model have not been called yet**, so test them in Phase 1.

```python
import logging

from django.conf import settings
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """..."""  # copy from plan section 7.2

class AIError(Exception):
    """The assistant could not reply."""

class AIBusy(AIError):
    """Gemini rate limit (429)."""

def ask(history):
    """Return (text, steps) or raise AIError."""
    try:
        client = genai.Client(
            api_key=settings.GEMINI_API_KEY,
            # The SDK makes 5 attempts by default, which would block our only worker.
            http_options=types.HttpOptions(
                retry_options=types.HttpRetryOptions(attempts=1)
            ),
        )
        reply = client.interactions.create(
            model=settings.GEMINI_MODEL,
            system_instruction=SYSTEM_PROMPT,
            input=history,
            store=False,
            generation_config={"max_output_tokens": settings.AI_MAX_OUTPUT_TOKENS},
            timeout=settings.AI_TIMEOUT_SECONDS,  # seconds here, but ms in HttpOptions
        )
        text = reply.output_text
        steps = [step.model_dump(mode="json") for step in reply.steps]
    except Exception as exc:  # any failure here must lead to a clear message or a refund
        logger.warning("Gemini call failed: %s", type(exc).__name__)
        if getattr(exc, "status_code", None) == 429:
            raise AIBusy from exc
        raise AIError from exc
    if not text:
        raise AIError("empty reply")
    return text, steps
```

Interactions errors are **not** subclasses of `google.genai.errors.APIError`, and their classes live in a private module. That is why this checks `status_code` instead of importing them.

### `assistant/services.py` **(added)**

| Function | Does |
|---|---|
| `start_session(user, text)` | In one transaction: spend points, create the session with its `cost`. After it commits: `send_message` |
| `send_message(session, text)` | Build the history, call `ask`, then save the user and assistant messages together |
| `end_session(session)` | `active` to `ended`, sets `ended_at` |

- The start form includes the first message, because the refund depends on the first reply.
- **History** is every earlier message in the session plus the new one. The 20-message limit keeps it bounded. User turns are built from `text`; assistant turns are the saved `raw_steps`, unchanged. If token limits become a problem, drop the oldest user and assistant pairs together.
- **Failure with no assistant message yet:** in one transaction, change `active` to `failed` with a conditional update, and refund `session.cost` only if one row changed. Keep the user's text in the form.
- **Failure later:** no refund and nothing saved. The session stays active and the text stays in the form.
- If the server dies during the first call, the session stays active and empty. The user can open it and send again, and the same refund rule applies.
- After the 20th user message is answered, the session ends automatically.
- Check status, message count and length on the server, not only in the browser.

### Showing replies

`text` is stored as Markdown and cleaned each time it is shown, by a template filter in `assistant/templatetags/`:

```python
ATTRIBUTES = {tag: set(names) for tag, names in nh3.ALLOWED_ATTRIBUTES.items()}
ATTRIBUTES.setdefault("code", set()).add("class")  # nh3 drops language-* otherwise

@register.filter
def ai_markdown(text):
    html = markdown.markdown(text, extensions=["fenced_code", "tables"])
    return mark_safe(nh3.clean(
        html,
        tags=nh3.ALLOWED_TAGS - {"img"},  # no remote images
        attributes=ATTRIBUTES,
        url_schemes={"http", "https", "mailto"},
    ))
```

Use it only on assistant messages. User messages are escaped normally.

## Admin

`is_staff` opens `/admin/` but grants no permissions. A `setup_staff_group` command **(added)** creates a "Moderators" group with the permissions below. Superusers can do everything the admin allows.

| Model | Moderators | Rules |
|---|---|---|
| User | View | Block and unblock actions set `is_active`, and skip staff accounts. Balance and reputation read-only. No delete: block instead |
| Question, Solution | View, delete | Search, language filter. `is_accepted` read-only |
| Listing | All | "Close selected listings" action. Sets `posted_by` automatically |
| PointRequest | View, change | All fields read-only. Approve and reject actions call the services for each row |
| PointTransaction | View | Nobody can add, change or delete, including superusers |
| ChatSession | View | No message text |
| Note | Not registered | The plan promises nobody else can open notes |

Moderators don't get "change user", because it would let them reset an administrator's password.

## Tests

Use Django's `TestCase`, with tests in each app's `tests.py`. Patch the Gemini call where it is used, for example `@patch("assistant.services.ask")`. Write every test in section 10 of the plan, plus:

| Area | Test |
|---|---|
| Points | After a mix of events, balance equals the sum of rows |
| Points | Deleting a question with an accepted solution keeps the history row |
| Points | Spending doesn't change reputation |
| Points | Staff can't approve their own request |
| Points | A second pending request is refused, and so is an amount of 0, -5 or 201 |
| Questions | An asker can't post a solution to their own question |
| Access | GET on accept, end, approve and reject returns 405 |
| Listings | Expired and inactive listings are hidden; a `javascript:` URL is refused |
| AI | A later failure gives no refund and saves nothing |
| AI | A refund can't happen twice |
| AI | Message 21 and a 4,001-character message are refused |
| AI | `ai_markdown` removes `<script>` and keeps `language-python` |

## Open decisions

The docs use these defaults until you choose otherwise.

| Question | Default |
|---|---|
| Can authors edit or delete solutions? | Yes, until accepted |
| Can an asker delete a question with an accepted solution? | Yes. The solver keeps the points |
| Largest point request? | 200 |
| Can staff approve their own request? | No. Another staff member must |
| Can staff see chat text? | No, only session details |
