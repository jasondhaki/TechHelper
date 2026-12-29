# Design

How TechHelper looks. Page contents and behaviour are in `frontend.md`.

The plan only says "Bootstrap 5", so **everything here is our own choice**. Change it freely, but change it here first. The exact values live in `static/css/site.css`.

## Principles

1. **Code is the main content.** All code sits on dark navy panels, like an editor. Everything around it stays light and quiet.
2. **The idea is broken code becoming fixed code.** The home page banner shows that as a diff, with the points it earned. It is the one bold element, so don't add others.
3. **Points are always explained.** Show the cost before an action and the reason after it.
4. **Use Bootstrap first.** Write custom CSS only when no Bootstrap class does the job. All of it goes in `static/css/site.css`.

## Colour

Light theme only. Dark mode is on the plan's "Later" list.

| Token | Value | Use |
|---|---|---|
| `--th-ink` | `#101B33` | Body text, navbar, home banner, code panels |
| `--th-muted` | `#55617A` | Dates, authors, help text |
| `--th-page` | `#F3F5FA` | Page background |
| `--th-surface` | `#FFFFFF` | Panels, rows, forms |
| `--th-line` | `#D5DBE8` | Borders |
| `--th-primary` | `#2546E0` | Links, main button, focus, logo |
| `--th-primary-dark` | `#1B36B5` | Hover and pressed |
| `--th-accepted` | `#0B6B46` | Accepted or solved, points gained |
| `--th-points` | `#7A4700` | Pending |
| `--th-danger` | `#B3261E` | Delete, errors, points spent |
| `--th-code`, `--th-code-muted`, `--th-code-line` | `#E4EAF8`, `#A3B0CC`, `#2E3D61` | Text, labels and borders on dark navy |

Never use colour alone. Accepted solutions also say "Accepted", point changes also show `+` or `-`, and diff lines start with `+` or `-`.

Setting `--bs-primary` alone does not recolour buttons, because Bootstrap's compiled `.btn-primary` has its own variables. `site.css` sets those.

**Code highlighting:** Prism's default colours are made for a light background, so `site.css` replaces them with lighter ones that pass 4.5:1 on `--th-ink`.

## Type

The Red Hat family, saved in `static/vendor/fonts/` (SIL Open Font License, 83 KB in total). One family covers headings, text and code.

| Use | Font | Size and weight |
|---|---|---|
| Home banner headline | Red Hat Display | 2.25 to 3.5rem, 800 |
| Page title (`h1`) | Red Hat Display | 2rem (1.625rem on phones), 700 |
| Section title (`h2`) | Red Hat Display | 1.3125rem, 700 |
| Body | Red Hat Text | 1rem, 450, line height 1.6 |
| Meta text | Red Hat Text | 0.875rem, `--th-muted` |
| Code only | Red Hat Mono | 0.875rem, line height 1.6 |

One `h1` per page. Sentence case everywhere, including buttons.

## Layout

- Bootstrap `container-lg`. Limit prose to about `70ch`; let code use the full column.
- Short forms (sign up, notes, point requests) use `.narrow` and are centred. Longer forms use `.form-panel`.
- Use Bootstrap spacing classes: `2` inside groups, `3` between items, `5` between sections.
- Corners: panels `0.625rem`, code `0.5rem`, buttons and fields `0.375rem`, labels `0.25rem`. Borders instead of shadows.
- Two columns only on Home, stacking below `lg`.
- Must work at 360px wide. Code scrolls inside its own box and the page never scrolls sideways.

## Components

| Component | Design |
|---|---|
| Navbar | Dark navy with the logo, links, then balance and username. The current section is bold and underlined. Collapses below `lg` |
| Home banner | Guests only. Headline and two buttons on the left, the diff on the right. Members see a greeting and a search box instead |
| Balance | Text such as "120 points", linking to `/points/`. No coin icon |
| Question row | Solution count in a box on the left, green when solved. Then title, language, "Solved", author and date |
| Code block | Dark panel, language on the left, "Copy code" on the right. Code fields in forms look the same |
| Accepted solution | Shown first, 2px `--th-accepted` border, "Accepted" label |
| Points history row | Reason, date and signed amount, with amounts right-aligned using `tabular-nums` |
| Listing row | Title, company, then type, location and deadline |
| Chat message | Full-width panels labelled "You" (blue tint) and "Assistant" (white), so code keeps its width |
| Label (`.tag`) | Tinted background, always with a word: pending, accepted, danger or neutral |
| Row details (`.facts`) | Small facts in a row with space between them, no dots |
| Empty state | One sentence and one action |

**Buttons:** one `btn-primary` per form or section, `btn-outline-secondary` for the rest, `btn-on-dark` on navy, `btn-outline-danger` for delete. Use a filled `btn-danger` only on the delete confirmation page.

## Wording

- Name the action: "Post question", "Start session (50 points)", "Accept solution". Avoid "Submit" and "OK".
- An error says what happened and what to do next: "You need 50 points to start a session. You have 25. Request more points."
- Describe the assistant as a guide that can be wrong. Don't promise that it always stays on topic.

## Accessibility

- Text contrast of at least 4.5:1 (WCAG AA).
- Every input has a visible `<label>`. A placeholder is not a label.
- Keep focus outlines visible, and make everything work by keyboard.
- Icon-only buttons need an `aria-label`. Prefer text buttons.
- Respect `prefers-reduced-motion`. The only animation is the home banner's diff, which plays once when the page opens.
