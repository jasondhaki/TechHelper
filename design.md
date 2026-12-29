# Design

How TechHelper looks. Page contents and behaviour are in `frontend.md`.

The plan only says "Bootstrap 5", so **everything here is our own choice**. Change it freely, but change it here first. The exact values live in `static/css/site.css`.

## Principles

1. **Code is the picture.** The site has no stock images or icons. Questions show a piece of their own code, large on the home page and small in lists.
2. **Colour has a meaning.** Every language has a colour, and a question's page takes it. Other sections have a colour of their own, so you can tell where you are. Don't add colour just for decoration.
3. **Broken beside fixed.** The home page example and the question page both put the problem on the left and the fix on the right.
4. **Points are always explained.** Show the cost before an action and the reason after it.
5. **Use Bootstrap first** for layout, forms and the navbar. All custom CSS goes in `static/css/site.css`.

## Colour

Light theme only. Dark mode is on the plan's "Later" list.

| Token | Value | Use |
|---|---|---|
| `--th-ink` | `#0E2B29` | Text, main buttons, code panels, footer |
| `--th-page`, `--th-soft` | `#FFFFFF`, `#EEF4F2` | Page, and forms or empty states on it |
| `--th-muted`, `--th-line` | `#4B6360`, `#CBD8D5` | Small details, dividers |
| `--th-accepted`, `--th-danger` | `#0A6B4B`, `#B3261E` | Points gained; errors, delete, points spent |
| `--field` | set by a class | The page or tile colour |

`--field` is set by `lang-…` or `field-…` classes. `base.html` puts `field-<app name>` on `<body>`, and a page can replace it with the `field` block. Always put `--th-ink` text on it; every colour passes 4.5:1 with ink.

| Colour | Languages | Sections |
|---|---|---|
| Yellow | Python | Home, notes, staff |
| Orange | JavaScript, JSON | Points |
| Coral | Java, Ruby, HTML | |
| Pink | CSS, Rust | AI assistant |
| Sky | SQL, TypeScript | Jobs and internships |
| Blue | C, C++, C#, PHP | |
| Aqua | Go | Questions |
| Green | Bash | Accounts and profiles |
| Stone | Other | |

Never use colour alone. The language name, "Solved", "Accepted" and `+` or `-` are always written out.

## Type

Mona Sans (GitHub's typeface) for everything except code, which uses Red Hat Mono. Both are open source and saved in `static/vendor/fonts/`, 120 KB together.

| Use | Size and weight |
|---|---|
| Home headline | 2.375 to 4.875rem, 850, wide |
| Page title (`h1`) | 2 to 3.25rem, 800, wide |
| Section title (`h2`) | 1.5rem, 750, wide |
| Big numbers (`.big-number`) | 3 to 5.5rem, 800: balance, reputation, staff counts |
| Body | 1rem, 400, line height 1.6 |
| Code | Red Hat Mono, 0.875rem |

One `h1` per page. Sentence case everywhere, including buttons.

Prism puts its own class names on code, such as `number` and `tag`. Don't reuse them as bare class names.

## Layout

- Bootstrap `container-xl`. Prose is limited to about `68ch`.
- Most pages: a coloured head (`.field.page-head`, in the `head` block) with the title and main action, then content on white.
- Short forms (`.narrow`): the whole page takes the colour and the form sits on white.
- Must work at 360px wide. Code scrolls inside its own box and the page never scrolls sideways.

## Components

| Component | Design |
|---|---|
| Home example | Four languages as radio buttons. Choosing one fades to its example and its colour. CSS only, no JavaScript |
| Question tile | Home page. Code on the language's colour, then title, language, solution count, "Solved" |
| Question row | Lists. Small code picture, title and details, solution count on the right |
| Question page | Problem on the left and solutions on the right from `lg`; stacked below that |
| Accepted solution | Shown first, on the language's colour, with an "Accepted" label |
| Code block | Dark panel, language on the left, "Copy code" on the right |
| Job row | Title and company, location, type, deadline in columns |
| Chat | Your messages on the right in colour, the assistant's on the left with no box |
| Label (`.tag`, `.solved`) | Always contains a word |
| Empty state | One sentence and one action |

**Buttons:** `btn-primary` (solid ink) for the main action, outlined for the rest, `btn-outline-danger` for delete. Use a filled `btn-danger` only on the delete confirmation page.

## Motion

- Only as an answer to something the reader does: switching the example, hovering over a tile, changing page.
- Animate `opacity`, `transform` and `--field`, never sizes, so nothing jumps.
- All motion is off with `prefers-reduced-motion`.

## Wording

- Name the action: "Post question", "Start session (50 points)", "Accept solution". Avoid "Submit" and "OK".
- An error says what happened and what to do next: "You need 50 points to start a session. You have 25. Request more points."
- Describe the assistant as a guide that can be wrong. Don't promise that it always stays on topic.

## Accessibility

- Text contrast of at least 4.5:1 (WCAG AA).
- Every input has a visible `<label>`. A placeholder is not a label.
- Keep focus outlines visible, and make everything work by keyboard.
- Icon-only buttons need an `aria-label`. Prefer text buttons.
