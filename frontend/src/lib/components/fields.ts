// The look of a field to type in (the Add box, the tag box), on the page or
// over the video: the accent border on focus. A one-line field adds
// `min-h-control`, so it lines up with the buttons beside it.
export const fieldLook = {
	page: 'border border-line-strong bg-surface focus-within:border-accent',
	media: 'border border-on-media-muted bg-scrim/70 focus-within:border-media-accent'
} as const;
