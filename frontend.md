# Frontend

Templates, forms, JavaScript and page content. Visual choices are in `design.md`; URLs and access rules are in `backend.md`.

Pages are rendered by Django. There is no build step, npm or frontend framework, and every form works without JavaScript.

## Files

```text
templates/
├── base.html              # head, navbar, messages, footer
├── home.html  404.html  403.html  500.html
├── includes/              # shared pieces
│   ├── code_block.html    # code + language
│   ├── form.html          # form fields with labels and errors
│   ├── pagination.html
│   └── empty.html
├── accounts/              # signup, login, profile, edit
├── questions/             # list, detail, form, solution_form
├── points/                # history, request
├── notes/                 # list, form
├── listings/              # list, detail
├── assistant/             # list, chat
└── staff/                 # dashboard
static/
├── css/site.css           # all custom CSS
├── js/site.js             # all custom JavaScript
├── vendor/fonts/          # Mona Sans, Red Hat Mono and their licence
└── vendor/prism/          # prism.js, prism.css
```

Delete pages share `templates/confirm_delete.html`. `500.html` must not extend `base.html`, because Django renders it without the request context.

## Libraries

- **Bootstrap 5:** pinned version from jsDelivr, with the `integrity` and `crossorigin` attributes from the Bootstrap docs.
- **Prism:** one custom download from prismjs.com, saved in `static/vendor/prism/`. Select the languages in `LANGUAGES` (`backend.md`); the download page adds the ones they depend on. `plain` needs no language file.
- **No jQuery and no icon library.**

- **Fonts:** Mona Sans and Red Hat Mono, two `.woff2` files saved in `static/vendor/fonts/`, so nothing loads from Google.

`base.html` blocks: `title`, `field` (the class on `<body>` that sets the page's tint), `head` (full width, above the content), `content`, `scripts`.

`site.css` is linked with `?v=4`. Raise the number when you change the file, so browsers don't pair new pages with an old copy.

## Forms

- Use `ModelForm` or `Form`, always with `{% csrf_token %}`. Never read `request.POST` directly.
- `includes/form.html` shows the label, field, help text and errors. Link errors to their field with `aria-describedby`, and add `is-invalid`.
- Add Bootstrap classes through form widgets, not template hacks.
- After a successful POST, redirect and show a Django message. After an error, show the form again with the user's text.
- Use native inputs: `type="date"` for deadlines, `type="url"`, `type="number"`, `maxlength`.
- Code fields: monospace `<textarea>` with `spellcheck="false"`.
- Logout is a small POST form styled as a link. Django 5 doesn't allow logging out with GET.

## Showing user content

```html
<pre><code class="language-{{ language }}">{{ code }}</code></pre>
```

- Let Django escape everything. For plain text with line breaks, use `{{ body|linebreaks }}`, which also escapes.
- Assistant replies use `{{ message.text|ai_markdown }}` and nothing else does.
- Listing links use `rel="noopener noreferrer nofollow"`.

## JavaScript

`site.js` is loaded with `defer` and does only this:

| Feature | How |
|---|---|
| Copy code | A button calls `navigator.clipboard.writeText` with the code's `textContent`, then says "Copied" for 2 seconds |
| Prevent double submit | On `submit`, disable the form's button and show its `data-busy` text, such as "Waiting for a reply…" |
| Character counter | Counts chat message length against `maxlength` |

Double-submit protection matters most on "Start session": the server stops overspending, but a user with 100 points who double-clicks could still buy two sessions. Re-enable buttons on `pageshow`, so the browser's Back button doesn't leave them disabled.

Chat is an ordinary form post and page reload. There is no streaming or `fetch` in version 1.

## Pages

| Page | Shows | Empty or special state |
|---|---|---|
| Home | Latest 5 questions and 5 listings. Guests see the headline and example; members see a search box and "Ask a question" | "No questions yet. Ask the first one." |
| Questions | Search box, language and tag filters, results, pagination | "No questions match. Clear the filters." Filters stay in pagination links |
| Question | Body, code, tags, solutions with upvotes, answer form | Guests see "Log in to answer". The asker sees no answer form. "Accept solution" shows only to the asker, on others' solutions, while none is accepted. "Upvote" is hidden from guests and the solution's author |
| Ask / edit | Title, body, language, tags, code | |
| Profile | Username, bio, expertise, reputation, recent questions and solutions | Never shows balance or email |
| Points | Balance, reputation, history, pending request | Rows without a solution show the note only |
| Request points | Amount, reason | If one is pending, show it instead of the form |
| Notes | Titles with last updated date | "No notes yet. Write one." |
| Listings | Job or internship filter, active listings | "No open listings right now." |
| Listing | Details, deadline, "Apply on company site" | Expired: 404 |
| Assistant | Balance, cost, first-message form, past sessions with status | Too few points: disable the button, say how many are needed, link to "Request points" |
| Chat | Messages, messages left, message form, "End session" | Ended or failed: read-only, with the reason |
| Staff | Four counts, pending requests with Approve and Reject | "No pending requests." |

**Accepting is final**, so say so beside the button: "This can't be changed later."

**Next to every AI message form:** "Don't paste passwords, keys or private code. Google may use what you send to improve its products."

## AI error messages

| Case | Message |
|---|---|
| Rate limit | "The assistant is busy, please try again in a minute." |
| Any other failure | "The assistant couldn't reply. Please try again." |
| First reply failed | Add "Your 50 points were returned." Use the session's `cost`, not a fixed number |
| 20 messages used | "This session has reached its 20-message limit. Start a new one to continue." |

## Before a page is finished

- [ ] Works at 360px wide, and long code scrolls inside its box
- [ ] Works with only the keyboard, and every field has a label
- [ ] Empty, error and logged-out states checked
- [ ] Code containing `<script>alert(1)</script>` shows as text
