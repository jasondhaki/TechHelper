# TechHelper

Q&A web app for developers: post questions with code, earn points for accepted solutions, spend points on a programming-only AI assistant. Also has private notes and a job/internship board.

**Stack:** Python, Django 5.2 LTS, SQLite, Django templates, Bootstrap 5, plain JavaScript, Google Gemini API. One developer, free tiers only.

**Status:** version 1 is built and tested. Live at https://jasondhaki.pythonanywhere.com; update steps are in `systems.md`.

## Where to look

| When you are | Read |
|---|---|
| Checking scope, phase checklists or "done when" | `TechHelper-Plan.md` |
| Touching models, views, URLs, permissions, points, Gemini or tests | `backend.md` |
| Touching templates, forms, JavaScript or page content | `frontend.md` |
| Choosing colours, type, spacing or components | `design.md` |
| Touching settings, `.env`, deployment, security or limits | `systems.md` |

The plan owns scope. The other docs own the details and fill gaps in the plan. If code and a doc disagree, say so and fix whichever is wrong in the same change.

## Commands

This folder is the project root.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env                # then fill in SECRET_KEY and GEMINI_API_KEY
python manage.py migrate
python manage.py setup_staff_group    # permissions for staff accounts
python manage.py seed_demo            # optional sample data, DEBUG only
python manage.py add_starter_content  # labelled sample content for a live site
python manage.py runserver
python manage.py test                 # everything
python manage.py test points          # one app
python manage.py makemigrations --check --dry-run
python manage.py check --deploy
```

## Rules that must not break

1. **The custom `User` model exists before the first `migrate`.**
2. **Points change only in `points/services.py`.** Every change writes a `PointTransaction` in the same transaction, so a user's balance always equals the sum of their rows.
3. **`User.save()` never writes points for an existing user**, so an old copy can't undo a newer balance. Don't bypass it. Call `refresh_from_db()` after a service call if you need the new balance.
4. **Gemini is called only in `assistant/gemini.py`, and never inside a database transaction.** Keep `ATOMIC_REQUESTS` off.
5. **Private objects are fetched by owner:** `get_object_or_404(Note, pk=pk, owner=request.user)`. Someone else's object is a 404.
6. **Anything that changes data is POST only, with `{% csrf_token %}`.**
7. **No `|safe` or `mark_safe` on user content.** The only exception is AI Markdown after `nh3` has cleaned it.
8. **Secrets live only in `.env`.** Never print or commit them.
9. **Tests never call the real Gemini API.**

## How to work here

- Build one plan phase at a time. Pass its **Check** before starting the next.
- Don't build anything from the plan's "Later" or "Not building" lists unless asked.
- The developer is learning Django and must be able to explain this code (plan, section 13). Prefer plain, standard Django over clever code, and briefly explain any new concept you introduce.
- Views handle request and response. Validation goes in forms, point changes in services.
- Ask before adding a dependency. The approved list is in `systems.md`.
- Every points, permission or AI rule needs a test. The list is in `backend.md`.
