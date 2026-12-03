<script lang="ts">
	import type { ClassValue } from 'svelte/elements';
	import { titleOf } from '#lib/videos/format.ts';

	// Clamped: a Facebook or Instagram title is the whole caption. Wraps
	// anywhere: a link as a title would run out of the line. `hover` only in the
	// Feed details: over tiles it pops up on every move, and over the video the
	// mouse is for the video.
	type Props = {
		title: string | null;
		lines: 2 | 3;
		as?: 'h1' | 'p' | 'span';
		hover?: boolean;
		class?: ClassValue;
	};

	let { title, lines, as = 'p', hover = false, class: extra }: Props = $props();

	// Whole class names, so Tailwind finds them.
	const CLAMP = { 2: 'line-clamp-2', 3: 'line-clamp-3' } as const;
</script>

<svelte:element
	this={as}
	title={hover ? (title ?? undefined) : undefined}
	class={[CLAMP[lines], 'wrap-anywhere', extra]}
>
	{titleOf(title)}
</svelte:element>
