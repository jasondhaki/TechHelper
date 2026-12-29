# Design

How TechHelper looks. Page contents and behaviour are in `frontend.md`.

The plan only says "Bootstrap 5", so **everything here is our own choice**. Change it freely, but change it here first. The exact values live in `static/css/site.css`.

## Principles

1. **Code is the picture.** The site has no stock images or icons. Questions show a piece of their own code, large on the home page and small in lists.
2. **Glass over one calm backdrop.** Cards, lists, forms and the navbar are frosted, see-through panes. The backdrop behind them is ice blue with three soft discs, and it stays still while the page scrolls.
   Every language and section has a tint, seen in the top right disc and in its tiles. Don't use the tints as solid blocks of colour.
3. **Broken beside fixed.** The home page example and the question page both put the problem on the left and the fix on the right.
4. **Points are always explained.** Show the cost before an action and the reason after it.
5. **Use Bootstrap first** for layout, forms and the navbar. All custom CSS goes in `static/css/site.css`.

## Colour

Light theme only. Dark mode is on the plan's "Later" list.

| Token | Value | Use |
|---|---|---|
| `--th-ink` | `#10233F` | Text |
| `--th-accent` | `#1B4DB3` | Main buttons, focus outlines, chosen tab |
| `--th-page` | `#DFEAF6` | Plain colour under the backdrop |
| `--th-muted`, `--th-line` | `#3C5070`, ink at 14% | Small details, dividers |
| `--th-accepted`, `--th-danger` | `#0A5C46`, `#A81E2B` | Solved, points gained; errors, delete, points spent |
| `--glass`, `--glass-strong` | white at 50% and 72% | Panes; inputs |
| `--glass-dark` | navy at 82% | Code panels |
| `--field` | set by a class | The tint |

`--field` is set by `lang-…` or `field-…` classes. `base.html` puts `field-<app name>` on `<body>`, and a page can replace it with the `field` block.

| Tint | Languages | Sections |
|---|---|---|
| Sky | Python | Home, notes, staff |
| Aqua | SQL, TypeScript, Go | Questions, accounts and profiles |
| Blue | C, C++, C#, PHP | Jobs and internships |
| Lilac (`--pink`) | CSS, Rust | AI assistant |
| Green | Bash | Points, accepted solutions |
| Yellow | JavaScript, JSON | |
| Coral | Java, Ruby, HTML | |
| Stone | Other | |

**Making a new pane:** add its selector to the "Every pane of glass" rule in `site.css`. That rule holds the fill, edge, shadow and blur.

**Contrast on glass:** what is behind the text changes as the page scrolls, and tools such as axe can't measure it. Check the lightest and darkest pixels behind the text, or keep `--glass` at 50% or more under small text.

People who ask their system for less transparency get solid panes (`prefers-reduced-transparency`).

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
- The navbar is a floating bar that stays at the top from `lg` up.
- Most pages: a head (`.page-head`, in the `head` block) with the title and main action straight on the backdrop, then content in panes.
- Short forms (`.narrow`): one centred pane.
- Must work at 360px wide. Code scrolls inside its own box and the page never scrolls sideways.

## Components

| Component | Design |
|---|---|
| Home example | Four languages as radio buttons. Choosing one fades to its example and its tint. CSS only, no JavaScript |
| Question tile | Home page. Glass with the language's tint, code first, then title, language, solution count, "Solved" |
| Question row | Lists. Small code picture, title and details, solution count on the right |
| Question page | Problem on the left and solutions on the right from `lg`; stacked below that |
| Accepted solution | Shown first, tinted green, with an "Accepted" label |
| Code block | Dark glass, language on the left, "Copy code" on the right |
| Job row | Title and company, location, type, deadline in columns |
| Chat | Your messages on the right with a tint, the assistant's on the left in plain glass |
| Label (`.tag`, `.solved`) | Always contains a word |
| Empty state | One sentence and one action |

**Buttons:** `btn-primary` (solid accent) for the main action, outlined for the rest, `btn-outline-danger` for delete. Use a filled `btn-danger` only on the delete confirmation page.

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
