<script lang="ts">
	import type { VideoCard } from '#lib/api/client.ts';
	import { controlButton } from '#lib/components/buttons.ts';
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

	const CHIP = {
		page: 'border-line-strong text-accent',
		media: 'border-on-media-muted bg-scrim/60 text-media-accent'
	} as const;
	const NOTE = { page: 'text-faint', media: 'text-on-media-muted' } as const;

	function removeLast() {
		const last = video.tags.at(-1);
		if (last) onremove(last);
	}

	// Leaving the editor ends the editing, as leaving any field does: a click
	// elsewhere or tab. Switching to another app does not.
	function leave(event: FocusEvent & { currentTarget: HTMLElement }) {
		const to = event.relatedTarget;
		if (to instanceof Node && event.currentTarget.contains(to)) return;
		if (document.hasFocus()) onclose();
	}

	// A click in the editor (a tag's x, done) keeps the cursor in the box, as
	// the suggestion rows do.
	function keepCursor(event: MouseEvent) {
		if (!(event.target instanceof HTMLInputElement)) event.preventDefault();
	}
</script>

<!-- keepCursor acts for the mouse only; the keys need no counterpart. -->
<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<section
	aria-label="Tags"
	class="flex flex-col gap-2.5"
	onfocusout={leave}
	onmousedown={keepCursor}
>
	{#if failed}
		<p class="text-danger">That change could not be saved, so it was taken back.</p>
	{/if}
	{#if yoursFailed}
		<p class={NOTE[on]}>Your tags could not be loaded; only the site's are suggested.</p>
	{/if}
	<p class={['hidden keyboard:block', NOTE[on]]}>
		<kbd>enter</kbd> adds · <kbd>backspace</kbd> removes the last · <kbd>esc</kbd> done
	</p>
	<!-- Last, so "done" lines up with the player buttons, which align to the
	     bottom; beside the box, where the floating suggestions never cover it,
	     at its bottom edge as the box grows with the tags in it. -->
	<div class="flex items-end gap-2">
		<div class="min-w-0 flex-1">
			<TagBox
				label="Add a tag"
				suggest={(typed) => suggestTags(typed, yours, video.source_tags, video.tags)}
				taken={video.tags}
				create
				{on}
				{drop}
				ontake={onadd}
				onbackspace={removeLast}
				{onclose}
			>
				{#if video.tags.length > 0}
					<!-- `contents`: the tags flow in the box's row, before the cursor. -->
					<ul aria-label="This video's tags" class="contents">
						{#each video.tags as tag (tag)}
							<li class={['inline-flex items-center border pl-2', CHIP[on]]}>
								#{tag}
								<button
									type="button"
									onclick={() => onremove(tag)}
									aria-label="Remove #{tag}"
									class={['min-h-8 px-2 hover:text-danger', NOTE[on]]}
								>
									x
								</button>
							</li>
						{/each}
					</ul>
				{/if}
			</TagBox>
		</div>
		<button type="button" class={controlButton} onclick={onclose}>done</button>
	</div>
</section>
