# Design

How TechHelper looks. Page contents and behaviour are in `frontend.md`.

The plan only says "Bootstrap 5", so **everything here is a proposed default**. Change it freely, but change it here first.

## Principles

1. **Code is the main content.** Give code blocks width and contrast, and keep everything around them quiet.
2. **Points are always explained.** Show the cost before an action and the reason after it.
3. **Use Bootstrap first.** Write custom CSS only when no Bootstrap class does the job. All of it goes in `static/css/site.css`.

## Colour

Light theme only. Dark mode is on the plan's "Later" list.

| Token | Value | Use |
|---|---|---|
| `--th-ink` | `#1B2430` | Body text, navbar background |
| `--th-muted` | `#556070` | Dates, authors, help text |
| `--th-page` | `#F6F7F9` | Page background |
| `--th-surface` | `#FFFFFF` | Cards, forms |
| `--th-line` | `#D9DEE5` | Borders |
| `--th-primary` | `#1F5FBF` | Links, main button, focus |
| `--th-primary-dark` | `#184C99` | Hover and pressed |
| `--th-accepted` | `#1B6E44` | Accepted solution, points gained |
| `--th-points` | `#8A5200` | Cost, pending, balance on light backgrounds only |
| `--th-danger` | `#B3261E` | Delete, errors, points spent |

Never use colour alone. Accepted solutions also say "Accepted", and point changes also show `+` or `-`.

Setting `--bs-primary` alone does not recolour buttons, because Bootstrap's compiled `.btn-primary` has its own variables:

```css
:root {
  --th-ink: #1B2430;      --th-muted: #556070;
  --th-page: #F6F7F9;     --th-surface: #FFFFFF;  --th-line: #D9DEE5;
  --th-primary: #1F5FBF;  --th-primary-dark: #184C99;
  --th-accepted: #1B6E44; --th-points: #8A5200;   --th-danger: #B3261E;

  --bs-body-color: var(--th-ink);
  --bs-body-bg: var(--th-page);
  --bs-border-color: var(--th-line);
  --bs-link-color-rgb: 31, 95, 191;
  --bs-link-hover-color-rgb: 24, 76, 153;
}

.btn-primary {
  --bs-btn-bg: var(--th-primary);
  --bs-btn-border-color: var(--th-primary);
  --bs-btn-hover-bg: var(--th-primary-dark);
  --bs-btn-hover-border-color: var(--th-primary-dark);
  --bs-btn-active-bg: var(--th-primary-dark);
  --bs-btn-active-border-color: var(--th-primary-dark);
  --bs-btn-disabled-bg: var(--th-primary);
  --bs-btn-disabled-border-color: var(--th-primary);
}

/* Bootstrap's own grey and red are too light on --th-page. */
.btn-outline-secondary {
  --bs-btn-color: var(--th-muted);
  --bs-btn-border-color: var(--th-muted);
  --bs-btn-hover-bg: var(--th-muted);
  --bs-btn-hover-border-color: var(--th-muted);
  --bs-btn-active-bg: var(--th-muted);
  --bs-btn-active-border-color: var(--th-muted);
}

.btn-outline-danger {
  --bs-btn-color: var(--th-danger);
  --bs-btn-border-color: var(--th-danger);
  --bs-btn-hover-bg: var(--th-danger);
  --bs-btn-hover-border-color: var(--th-danger);
  --bs-btn-active-bg: var(--th-danger);
  --bs-btn-active-border-color: var(--th-danger);
}

.btn-danger {
  --bs-btn-bg: var(--th-danger);
  --bs-btn-border-color: var(--th-danger);
}
```

**Code highlighting:** Prism's default colours are too light, so `site.css` replaces them with darker ones that pass 4.5:1 on white.

## Type

System fonts, so nothing extra is downloaded.

| Use | Font | Size and weight |
|---|---|---|
| Page title (`h1`) | Bootstrap system stack | 1.75rem, 600 |
| Section title (`h2`) | Same | 1.25rem, 600 |
| Body | Same | 1rem, 400, line height 1.6 |
| Meta text | Same | 0.875rem, `--th-muted` |
| Code | `ui-monospace, "Cascadia Code", Consolas, Menlo, monospace` | 0.875rem, line height 1.55 |

One `h1` per page. Sentence case everywhere, including buttons.

## Layout

- Bootstrap `container-lg`. Limit prose to about `70ch`; let code use the full column.
- Use Bootstrap spacing classes only: `2` inside groups, `3` between items, `5` between sections.
- Corners: `0.375rem` (the Bootstrap default). Borders instead of shadows.
- Two columns only on Home (questions, then listings), stacking below `lg`.
- Must work at 360px wide. Code scrolls inside its own box and the page never scrolls sideways.

## Components

| Component | Design |
|---|---|
| Navbar | `--th-ink` background with `data-bs-theme="dark"`. All text is white or near-white, including the balance. Brand left, links, then balance and username. Collapses below `lg` |
| Balance | Text such as "120 points", linking to `/points/`. No coin icon |
| Question row | Title link, language badge, author, date, solution count, and "Solved" if one is accepted |
| Code block | Surface background, 1px border, language label on the left, "Copy code" button on the right |
| Accepted solution | Shown first, 2px `--th-accepted` border, "Accepted" label |
| Points history row | Reason, date and signed amount, with amounts right-aligned using `tabular-nums` |
| Listing row | Title, company, location, "Job" or "Internship" badge, deadline |
| Chat message | Full-width rows labelled "You" and "Assistant", no bubbles, so code keeps its width |
| Status badge | Pending `--th-points`, approved `--th-accepted`, rejected `--th-danger`, always with the word |
| Empty state | One sentence and one action |

**Buttons:** one `btn-primary` per form or section, `btn-outline-secondary` for the rest, `btn-outline-danger` for delete. Use a filled `btn-danger` only on the delete confirmation page.

## Wording

- Name the action: "Post question", "Start session (50 points)", "Accept solution". Avoid "Submit" and "OK".
- An error says what happened and what to do next: "You need 50 points to start a session. You have 25. Request more points."
- Describe the assistant as a guide that can be wrong. Don't promise that it always stays on topic.

## Accessibility

- Text contrast of at least 4.5:1 (WCAG AA).
- Every input has a visible `<label>`. A placeholder is not a label.
- Keep focus outlines visible, and make everything work by keyboard.
- Icon-only buttons need an `aria-label`. Prefer text buttons.
- Respect `prefers-reduced-motion`. No decorative animation.
