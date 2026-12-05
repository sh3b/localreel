<script lang="ts">
	import type { VideoCard } from '#lib/api/client.ts';
	import { controlButton } from '#lib/components/buttons.ts';
	import Editor from '#lib/components/Editor.svelte';
	import TagBox from '#lib/components/TagBox.svelte';
	import { suggestTags } from '#lib/tags/tags.ts';

	// Tags one video; each change is saved at once. `yours` is your tags, most
	// used first; the video's site tags are suggested after them.
	type Props = {
		video: VideoCard;
		yours: string[];
		yoursFailed: boolean;
		// The last change was refused and taken back.
		failed: boolean;
		on?: 'page' | 'media';
		drop?: 'down' | 'up';
		onadd: (tag: string) => void;
		onremove: (tag: string) => void;
		onclose: () => void;
	};

	let {
		video,
		yours,
		yoursFailed,
		failed,
		on = 'page',
		drop = 'down',
		onadd,
		onremove,
		onclose
	}: Props = $props();

	let box = $state<ReturnType<typeof TagBox>>();

	// A tag still typed is taken, as a form's send takes its text; esc and a
	// click elsewhere drop it.
	function done() {
		box?.takeTyped();
		onclose();
	}

	const NOTE = { page: 'text-faint', media: 'text-on-media-muted' } as const;
</script>

<Editor label="Tags" class="flex flex-col gap-2.5" onleave={onclose}>
	{#if failed}
		<p class="text-danger">That change could not be saved, so it was taken back.</p>
	{/if}
	{#if yoursFailed}
		<p class={NOTE[on]}>Your tags could not be loaded; only the site's are suggested.</p>
	{/if}
	<p class={['hidden keyboard:block', NOTE[on]]}>
		<kbd>enter</kbd> adds · <kbd>backspace</kbd> removes the last · <kbd>esc</kbd> closes
	</p>
	<!-- Last, so "done" lines up with the player buttons, which align to the
	     bottom; beside the box, where the floating suggestions never cover it,
	     at its bottom edge as the box grows with the tags in it. -->
	<div class="flex items-end gap-2">
		<TagBox
			bind:this={box}
			label="Add a tag"
			chips={video.tags.map((tag) => ({ tag, note: null }))}
			chipsLabel="This video's tags"
			suggest={(typed) => suggestTags(typed, yours, video.source_tags, video.tags)}
			taken={video.tags}
			create
			autofocus
			{on}
			{drop}
			ontake={onadd}
			{onremove}
			{onclose}
		/>
		<button type="button" class={controlButton} onclick={done}>done</button>
	</div>
</Editor>
