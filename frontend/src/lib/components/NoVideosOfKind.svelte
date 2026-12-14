<script lang="ts">
	import type { VideoKind } from '#lib/api/client.ts';
	import { primaryButton, secondaryButton } from '#lib/components/buttons.ts';
	import StatePanel from '#lib/components/StatePanel.svelte';
	import { resolve } from '$app/paths';

	// The list of one kind is empty; the other may not be.
	type Props = { kind: VideoKind; onswitch: () => void };

	let { kind, onswitch }: Props = $props();
</script>

<StatePanel title={kind === 'short' ? 'No shorts yet.' : 'No videos yet.'}>
	{kind === 'short'
		? 'Wide ones, if any, are under videos.'
		: 'Tall or square ones, if any, are under shorts.'}
	New ones show up once they are downloaded and ready to play.
	{#snippet actions()}
		<button type="button" class={primaryButton} onclick={onswitch}>
			<kbd>v</kbd> show {kind === 'short' ? 'videos' : 'shorts'}
		</button>
		<a href={resolve('/add')} class={secondaryButton}><kbd>3</kbd> add videos</a>
	{/snippet}
</StatePanel>
