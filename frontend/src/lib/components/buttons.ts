// Shared button looks, so every page's actions match.
export const primaryButton =
	'inline-flex min-h-control items-center gap-2 border border-accent bg-accent px-4 font-bold text-on-accent hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50';

export const secondaryButton =
	'inline-flex min-h-control items-center gap-2 border border-line-strong px-4 text-fg hover:border-accent hover:text-fg-strong disabled:cursor-not-allowed disabled:opacity-50';

// Player controls, half see-through so they also sit over the video. Less
// padding on phones, so four fit on one row at 360 px with their usual labels:
// the Feed's on an iPhone, which has no fullscreen. Where fullscreen makes a
// fifth, they take two rows.
export const controlButton =
	'min-h-control border border-line-strong bg-bg/60 px-2 text-fg md:px-3 hover:border-accent hover:text-fg-strong disabled:cursor-not-allowed disabled:opacity-50';

// An action in a bar, among its text (filter, select, the order, theme):
// plain text; accent and underlined while it is on (`aria-pressed`), or
// while it names the current choice (`data-current`).
export const textButton =
	'inline-flex items-center gap-1 py-1 text-faint hover:text-fg aria-pressed:text-accent aria-pressed:underline aria-pressed:underline-offset-4 data-current:text-accent data-current:underline data-current:underline-offset-4 disabled:cursor-not-allowed disabled:opacity-50';

// A small action on a tile, quiet until hovered (the Library's remove).
export const tileButton =
	'min-h-6 px-1 text-caption text-faint hover:text-danger disabled:cursor-not-allowed disabled:opacity-50';
