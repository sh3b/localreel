<script lang="ts">
	import type { ClassValue } from 'svelte/elements';

	// A video's tags as text: #cooking #pasta. `on` is what it is drawn over,
	// as for ExternalLink.
	type Props = { tags: string[]; on?: 'page' | 'media'; class?: ClassValue };

	let { tags, on = 'page', class: extra }: Props = $props();

	const COLOUR = { page: 'text-accent', media: 'text-media-accent' } as const;
</script>

{#if tags.length > 0}
	<span class={[COLOUR[on], extra]}>{tags.map((tag) => `#${tag}`).join(' ')}</span>
{/if}
