<script lang="ts">
	import type { VideoCard } from '#lib/api/client.ts';
	import { secondaryButton } from '#lib/components/buttons.ts';
	import Editor from '#lib/components/Editor.svelte';
	import { controlRow } from '#lib/components/rows.ts';
	import TagBox from '#lib/components/TagBox.svelte';
	import { countTags, suggestTags } from '#lib/tags/tags.ts';

	// Tags the selected videos at once; each change is saved at once. A tag's
	// count is how many of them carry it.
	type Props = {
		videos: VideoCard[];
		yours: string[];
		yoursFailed: boolean;
		// The last change was refused for some videos, which show as before.
		failed: boolean;
		selectingAll: boolean;
		// Not every video could be loaded, so none were selected.
		allFailed: boolean;
		onselectall: () => void;
		onadd: (tag: string) => void;
		onremove: (tag: string) => void;
		// `esc` in the box: back to the videos.
		onleave: () => void;
		ondone: () => void;
	};

	let {
		videos,
		yours,
		yoursFailed,
		failed,
		selectingAll,
		allFailed,
		onselectall,
		onadd,
		onremove,
		onleave,
		ondone
	}: Props = $props();

	let box = $state<ReturnType<typeof TagBox>>();

	const counts = $derived(countTags(videos));
	// Suggested still while some of them lack it.
	const onEvery = $derived(
		counts.filter(({ count }) => count === videos.length).map(({ name }) => name)
	);

	export function focus() {
		box?.focus();
	}

	// A tag still typed is taken first, as in the Feed's editor.
	function done() {
		box?.takeTyped();
		ondone();
	}
</script>

<Editor label="Tag the selected videos" class="shrink-0 border-t border-line">
	{#if failed}
		<p class="px-4 pt-2 text-danger">
			That change could not be saved for some videos, so they show as before.
		</p>
	{/if}
	{#if allFailed}
		<p class="px-4 pt-2 text-danger">Not every video could be loaded, so none were selected.</p>
	{/if}
	{#if yoursFailed}
		<p class="px-4 pt-2 text-faint">Your tags could not be loaded, so none are suggested.</p>
	{/if}
	<!-- One row: the count, the box, its buttons. On a phone the box takes a
	     line of its own above them; its suggestions float up, over the videos. -->
	<div class={[controlRow, 'grid grid-cols-[auto_1fr_auto_auto]']}>
		<div class="col-span-full md:col-span-1 md:col-start-2 md:row-start-1">
			{#if videos.length > 0}
				<TagBox
					bind:this={box}
					label="Tag the selected videos"
					chips={counts.map(({ name, count }) => ({ tag: name, note: String(count) }))}
					chipsLabel="Their tags"
					suggest={(typed) => suggestTags(typed, yours, [], onEvery)}
					taken={onEvery}
					create
					drop="up"
					backspaceRemoves={false}
					ontake={onadd}
					{onremove}
					onclose={onleave}
				/>
			{:else}
				<p class="text-faint">
					Pick the videos to tag: tap or click them<span class="hidden keyboard:inline"
						>, or press <kbd>space</kbd> on each</span
					>.
				</p>
			{/if}
		</div>
		<span class="md:col-start-1 md:row-start-1" aria-live="polite">{videos.length} selected</span>
		<button
			type="button"
			class={[secondaryButton, 'col-start-3 md:row-start-1']}
			onclick={onselectall}
			disabled={selectingAll}
		>
			<kbd class="text-faint">a</kbd>
			{selectingAll ? 'selecting all…' : 'select all'}
		</button>
		<button type="button" class={[secondaryButton, 'col-start-4 md:row-start-1']} onclick={done}>
			<kbd class="text-faint">esc</kbd>
			done
		</button>
	</div>
</Editor>
