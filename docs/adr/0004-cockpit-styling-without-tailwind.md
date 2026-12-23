# 0004 Cockpit styling without Tailwind

Status: Accepted

## Context

`/workspace` and `/self-assessment` used Tailwind utility classes, but Tailwind is not a dependency, so both pages rendered unstyled. The cockpit home uses plain classes in `web/app/globals.css`.

## Decision

Move both pages to a small set of plain classes in `globals.css` on the existing cockpit tokens. Do not add Tailwind.

Text on tinted surfaces uses a new `--muted-on-tint` token, because `--muted` on `--surface-muted` measured 4.48:1, below WCAG AA. Update of 23 November 2026: `--muted` changed from `#64717f` to `#63707e` and now measures 4.54:1 on `--surface-muted`; `--muted-on-tint` stays for the text on tinted surfaces.

Update of 22 December 2026 (token convergence, owner decision 7 in the adaptation plan): the cockpit's colour tokens are no longer hand-written. `design/tokens.json` holds the colour roles of both surfaces with a light and a dark value each, and `scripts/build_tokens.py` writes the three token blocks of `globals.css` (light, dark by system setting, dark by stored choice) and of the playground's `styles.css` from it, between generated-region comments. The roles both surfaces share (page and panel surfaces, text, muted text, divider, control and field lines, focus ring, accent, the four tier tones and their tints) take the playground's values; the cockpit keeps its own variable names through a name map in the JSON, and its own roles (`--muted-on-tint`, the pill border tones, `--info-bg-soft`, `--info-text`, `--info-muted`, `--violet`, `--code-bg`, `--code-text`, `--shadow`, `--print-ink`) stay in the JSON as cockpit-only entries with their earlier values. New cockpit tokens `--focus` (the focus ring) and `--accent` with `--accent-tint` (the primary button, the selected inventory item, the active tri-state button, checkboxes and the page eyebrow) take over two of the three roles `--blue` had; `--blue` now draws only the limited-risk badge, as D2 did for the playground. `tests/test_tokens.py` checks that both generated regions are current and that a shared role has one value on both surfaces; `web/lib/theme.test.ts` keeps its contrast thresholds.

## Consequences

- No new dependency, no build configuration change.
- One stylesheet for the cockpit; a later dark mode redefines the tokens once.
- Colour values change in `design/tokens.json`, never by hand in `globals.css`; `uv run python scripts/build_tokens.py` rewrites the token blocks of both stylesheets.
