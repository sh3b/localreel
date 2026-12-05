// Shared row looks, so every page's rows match (frontend-patterns: Look and
// layout). Each is a full-width row with a line across. The caller adds the
// line's side (`border-b` under, `border-t` over) and the display: `flex`, a
// `grid`, or `flex` only from `md:` for a row hidden on a phone.

// Text only: the status, text buttons, chips as text.
export const bar = 'h-bar shrink-0 items-center gap-3 border-line px-4';

// Controls side by side, each `min-h-control`.
export const controlRow = 'shrink-0 items-center gap-3 border-line px-4 py-2';
