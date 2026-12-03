<script lang="ts">
	import { primaryButton } from '#lib/components/buttons.ts';
	import StatePanel from '#lib/components/StatePanel.svelte';

	type Props = { onshowall: () => void };

	let { onshowall }: Props = $props();
</script>

<StatePanel title="No videos by this uploader are left.">
	The others are still in your library.
	{#snippet actions()}
		<button type="button" class={primaryButton} onclick={onshowall}>show all videos</button>
	{/snippet}
</StatePanel>
