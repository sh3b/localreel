<script lang="ts">
	import type { VideoKind } from '#lib/api/client.ts';
	import { primaryButton } from '#lib/components/buttons.ts';
	import StatePanel from '#lib/components/StatePanel.svelte';

	type Props = { kind: VideoKind; onshowall: () => void };

	let { kind, onshowall }: Props = $props();

	const noun = $derived(kind === 'short' ? 'shorts' : 'videos');
</script>

<StatePanel title="No {noun} match this filter.">
	The others are still in your library.
	{#snippet actions()}
		<button type="button" class={primaryButton} onclick={onshowall}>show all {noun}</button>
	{/snippet}
</StatePanel>
