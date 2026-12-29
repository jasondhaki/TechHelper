# Systems

Architecture, settings, deployment, security and failure handling.

## Architecture

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| W[PythonAnywhere<br>1 worker]
    W --> D[Django]
    D --> S[(SQLite file)]
    D -->|assistant/gemini.py| G[Gemini API]
    B -->|CSS and JS| C[jsDelivr<br>Bootstrap]
```

One Django process, one database file and one outside API. There is no queue, cache or background worker.

**Starting a chat session**

```mermaid
sequenceDiagram
    participant U as User
    participant V as Django
    participant DB as SQLite
    participant G as Gemini
    U->>V: POST /ai/ with first message
    V->>DB: Transaction 1: spend 50, create session
    V->>G: ask(history), up to 30 s, no open transaction
    alt Reply
        V->>DB: Transaction 2: save both messages
        V-->>U: Redirect to chat
    else Failure
        V->>DB: Transaction 2: mark failed, refund 50
        V-->>U: Error, with their text kept
    end
```

## Dependencies

| Package | Why |
|---|---|
| `Django~=5.2.0` | Framework, LTS |
| `google-genai` | Gemini. Pin the exact version you test: 3.12.0 was checked for these docs |
| `python-dotenv` | Loads `.env` |
| `Markdown` | AI replies to HTML |
| `nh3` | Cleans that HTML |

The plan didn't name `python-dotenv` or `Markdown`; they are the simplest fit. Pin exact versions in `requirements.txt`. Django 5.2 needs Python 3.10 or later, and PythonAnywhere's newest system image offers up to 3.13 (checked December 2026).

## Environment variables

`.env` holds real values and is never committed. `.env.example` holds the names only.

| Name | Local | Live |
|---|---|---|
| `SECRET_KEY` | Any generated key | A different generated key |
| `DEBUG` | `True` | `False` (also the default if missing) |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | `<username>.pythonanywhere.com` |
| `GEMINI_API_KEY` | From AI Studio | Same or separate |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` (stable with a free tier in December 2026; `gemini-3.8-flash` timed out after 30 s in testing) | Same |

`DEBUG` is text in the environment, and `bool("False")` is `True`. Compare it: `os.environ.get("DEBUG", "False") == "True"`.

If `SECRET_KEY` is missing, the app should fail at startup.

## Settings

```python
SIGNUP_BONUS = 100
ACCEPTED_REWARD = 25
AI_SESSION_COST = 50
MAX_POINT_REQUEST = 200

AI_MAX_MESSAGES = 20
AI_MAX_MESSAGE_CHARS = 4000
AI_MAX_OUTPUT_TOKENS = 4000  # includes hidden thinking tokens
AI_THINKING_LEVEL = "low"
AI_TIMEOUT_SECONDS = 30

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        # Take the write lock at the start, so two writers wait instead of failing.
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 20},
    }
}
```

- Leave `ATOMIC_REQUESTS` off. Otherwise the Gemini call would hold the database lock for up to 30 seconds.
- Set `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL`, `STATIC_ROOT`, and `TIME_ZONE` for listing deadlines. Keep `USE_TZ = True`.
- When `DEBUG` is off: `SESSION_COOKIE_SECURE = True` and `CSRF_COOKIE_SECURE = True`.

## Deployment: PythonAnywhere free plan

**First time**

1. Clone the repo in a Bash console, create a virtual environment, and install `requirements.txt`.
2. Create `.env` on the server with the live values.
3. Add a web app with **manual configuration**. Set the source folder and virtual environment.
4. Edit the WSGI file so it adds the project folder to `sys.path` and uses `config.settings`.
5. Run `migrate`, `createsuperuser` and `collectstatic`. From Phase 5, also run `setup_staff_group`.
6. Map `/static/` to `STATIC_ROOT`, turn on **Force HTTPS**, and reload.
7. Make one real Gemini call from the server. Free accounts reach only approved sites, so do this in Phase 1.
8. Sign up through the live form. If it returns a CSRF 403, check PythonAnywhere's guidance on `CSRF_TRUSTED_ORIGINS` and `SECURE_PROXY_SSL_HEADER`.

In step 7, include a long coding question. Thinking tokens count towards `max_output_tokens`. If replies are often cut short, raise `AI_MAX_OUTPUT_TOKENS`.

Load `.env` by its full path (`BASE_DIR / ".env"`), because the web app doesn't start in the project folder.

**Every update**

1. Run the tests locally.
2. Back up the database: `cp db.sqlite3 ~/backup-$(date +%F).sqlite3`. Delete old copies to stay within the disk limit.
3. `git pull`, install requirements, `migrate`, `collectstatic --noinput`, then reload.
4. Open the site, log in and load a question.

**To undo:** check out the previous commit and reload. If a migration changed data, restore the backup too.

**Limits** (from the plan; check the current ones when you sign up)

| Limit | Effect |
|---|---|
| 1 worker | An AI reply blocks every other visitor, so keep the timeout at 30 s and SDK retries off |
| 512 MB disk | No file uploads |
| 100 CPU seconds | Avoid heavy scripts |
| Web app expires after 1 month | Must be renewed by hand |

### Renewal reminder

Use Zapier: **Schedule by Zapier** on the 7th and 21st of each month, then an email to yourself with a link to the Web tab. It only reminds you; you still press the renew button.

Renewing is expected to give one month from the day you press it, so the expiry date moves. One reminder a month could arrive on the expiry day itself; two can't. The first expiry date is 28 January 2027.

## Security

Work through the plan's section 11 checklist before every release. Also:

| Risk | Protection |
|---|---|
| Scripts in user content | Django escaping. AI replies cleaned with `nh3` |
| Reading private data | Queries filter by owner and return 404 |
| Spending the same points twice | Conditional updates and database constraints |
| Moderator taking over an admin account | Moderators can't change users (`backend.md`) |
| Prompt injection | The assistant has no tools and sees only that user's chat, so the worst case is an off-topic or wrong answer |
| Leaked key | Revoke it in AI Studio, create a new one, update `.env`, reload. Deleting the commit is not enough |

`check --deploy` will warn about `SECURE_SSL_REDIRECT` and HSTS. PythonAnywhere's Force HTTPS handles the redirect. Leave HSTS off for the demo, because browsers remember it.

Log errors only. Never log keys, chat text or notes.

**Known limits for version 1:** no rate limit on login or signup, no email verification, and one person can open several accounts to collect points. List these in the README.

## When something fails

| Failure | What happens |
|---|---|
| Gemini down, slow, or wrong key | Clear message. Refund if it was the first reply |
| Gemini rate limit | "Busy" message, same refund rule |
| Server stops during the first AI call | Points spent, session empty but active. The user can send again |
| Database locked | Waits up to 20 s, then a 500 page. Nothing is half-saved |
| Web app expired | The site is offline until renewed. Check that the data is still there |

## Moving to PostgreSQL

Consider it when there are several workers or regular "database is locked" errors. The conditional updates and constraints work there unchanged. Remove the SQLite `OPTIONS` and move the data with `dumpdata` and `loaddata`.
