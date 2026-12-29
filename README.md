# TechHelper

A Q&A web app for developers. Post a question with your source code, get solutions from other people, and earn points when yours is accepted. Spend points on chat sessions with an AI assistant that only helps with programming.

Built with **Python, Django 5.2, SQLite, Bootstrap 5 and the Google Gemini API**.

**Live demo:** https://jasondhaki.pythonanywhere.com

![Home page with the latest questions and job listings](docs/screenshots/home.png)

## Features

- **Questions with code:** syntax highlighting for 16 languages, a copy button, tags, search and a language filter
- **Solutions:** the person who asked can accept one, which is final and pays its author 25 points. Upvotes move the most helpful ones up
- **Points and reputation:** every change has a history row, and spending points never lowers reputation
- **AI assistant:** a session costs 50 points and allows 20 messages. If the first reply fails, the points come back
- **Private notes:** nobody else can open them, including staff
- **Jobs and internships:** listings disappear after their deadline
- **Staff tools:** a dashboard, point request reviews, and a Django admin with a limited "Moderators" role

| Question and accepted solution | AI assistant |
|---|---|
| ![A solved question with highlighted code](docs/screenshots/question.png) | ![A chat about lists and tuples in Python](docs/screenshots/chat.png) |

| Staff dashboard | Phone layout |
|---|---|
| ![Dashboard with counts and a pending request](docs/screenshots/staff.png) | <img src="docs/screenshots/mobile.png" alt="A question on a phone" width="260"> |

## Run it on your computer

You need Python 3.10 or newer and Git.

**1. Get the code and install the packages**

Windows (PowerShell):

```powershell
git clone https://github.com/jasondhaki/TechHelper.git
cd TechHelper
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

macOS or Linux:

```bash
git clone https://github.com/jasondhaki/TechHelper.git
cd TechHelper
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

**2. Fill in `.env`**

Create a secret key, then paste it after `SECRET_KEY=`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

For the AI assistant, add a free key from [Google AI Studio](https://aistudio.google.com/apikey) after `GEMINI_API_KEY=`. Everything else works without it.

**3. Create the database and start the site**

```bash
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open http://127.0.0.1:8000.

On a live site, use `python manage.py add_starter_content` instead. It adds labelled sample questions and listings, and its accounts have no password, so nobody can log in to them.

`seed_demo` is optional. It adds sample content and these accounts, and runs only when `DEBUG=True`. The password for all of them is `demo-only-password`.

| Account | Role |
|---|---|
| `demo_amina`, `demo_ben`, `demo_chloe`, `demo_daniel` | Members |
| `demo_staff` | Moderator, can open `/staff/` and `/admin/` |

To make your own administrator, run `python manage.py createsuperuser`. To make someone a moderator, run `python manage.py setup_staff_group`, then tick "Staff status" and add the "Moderators" group on their user page in the admin.

## Run the tests

```bash
python manage.py test
```

There are 150 tests. They use a fake AI reply, so they work offline and don't use your Gemini quota.

## How it works

```mermaid
erDiagram
    USER ||--o{ QUESTION : asks
    USER ||--o{ SOLUTION : writes
    QUESTION ||--o{ SOLUTION : has
    USER ||--o{ POINT_TRANSACTION : has
    USER ||--o{ POINT_REQUEST : makes
    USER ||--o{ NOTE : owns
    USER ||--o{ LISTING : posts
    USER ||--o{ CHAT_SESSION : starts
    CHAT_SESSION ||--o{ CHAT_MESSAGE : contains
```

- **Points can't be spent twice.** Checking and subtracting happen in one database update, and only `points/services.py` changes a balance.
- **A slow AI reply doesn't lock the database.** Gemini is called after the payment is saved, never inside a transaction.
- **User content is always escaped.** AI replies are converted from Markdown, then cleaned before they are shown.

| Folder | Contains |
|---|---|
| `accounts` | Users, signup, profiles, setup commands |
| `questions` | Questions and solutions |
| `points` | History, requests and all balance changes |
| `notes`, `listings` | Private notes, job board |
| `assistant` | Chat sessions and the Gemini call |
| `config` | Settings, home page, staff dashboard |

More detail: [plan](TechHelper-Plan.md), [backend](backend.md), [frontend](frontend.md), [design](design.md), [systems and deployment](systems.md).

## Known limits

- **The assistant can be wrong or go off topic.** Its instructions are a strong guide, not a guarantee. See the [prompt test](docs/ai-prompt-test.md).
- **Google may use free-tier messages** to improve its products, so the chat page warns against pasting passwords, keys or private code.
- **One person can open several accounts** to collect points. Signup has no email check or rate limit, and neither does login.
- **There is no password reset yet.** An administrator can set a new password in the admin.
- **SQLite and one server worker** suit a demo, not heavy traffic. [systems.md](systems.md) explains when to move to PostgreSQL.
