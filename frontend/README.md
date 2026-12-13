# localreel web UI

SvelteKit (client-only, built to static files) + Tailwind.

## Develop

```bash
make fe-install          # once
make fe-dev              # http://localhost:5173
```

Checks: see [`docs/reference/workflow.md`](../docs/reference/workflow.md).

## Where things are

Where each kind of code lives, and the rules it follows:
[`docs/reference/frontend-patterns.md`](../docs/reference/frontend-patterns.md).

## Change the look

Colours, fonts and UI text sizes live in `src/lib/theme/tokens.css`. The
rules are under _Look_ in
[`frontend-patterns.md`](../docs/reference/frontend-patterns.md).

- **Tweak the current theme:** edit its block in `tokens.css`.
- **Add a theme:** copy a `[data-theme]` block in `tokens.css`, rename it,
  change the values, then add it to `THEMES` in `src/lib/theme/themes.ts`. The
  theme button in the top bar cycles through `THEMES`; `static/theme.js`
  applies the saved one before the first paint and needs no change.
- **Add a token:** define `--lr-name` in every theme block (a font or size
  token only in the first, which the others inherit), then map it in the
  `@theme inline` block in `src/app.css` (`--color-name: var(--lr-name);`, or
  `--text-name` for a type size, `--spacing-name` for a length).
