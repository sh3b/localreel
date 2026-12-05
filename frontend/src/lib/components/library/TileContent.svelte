<script lang="ts">
	import type { VideoCard } from '#lib/api/client.ts';
	import VideoTags from '#lib/components/VideoTags.svelte';
	import VideoTitle from '#lib/components/VideoTitle.svelte';
	import { formatDuration, shapeOf } from '#lib/videos/format.ts';

	// The inside of a Library tile. Tall for every video: wide ones are cropped
	// to fill it and marked "wide" so the crop is no surprise.
	type Props = { video: VideoCard };

	let { video }: Props = $props();
	const wide = $derived(shapeOf(video.width, video.height) === 'landscape');
</script>

<span class="relative block aspect-[3/4] w-full overflow-hidden bg-surface">
	{#if video.thumbnail_url}
		<img
			src={video.thumbnail_url}
			alt=""
			loading="lazy"
			decoding="async"
			class="h-full w-full object-cover"
		/>
	{/if}
	{#if wide}
		<span class="absolute top-1.5 left-1.5 border border-on-media/80 px-1 text-label text-on-media">
			wide
		</span>
	{/if}
	{#if video.duration_sec !== null}
		<span class="absolute top-1.5 right-1.5 bg-scrim/70 px-1.5 text-label text-on-media">
			{formatDuration(video.duration_sec)}
		</span>
	{/if}
	<!-- The clamp sits on an inner element: on the padded one, the third line
	     showed through the bottom padding. -->
	<span
		class="absolute inset-x-0 bottom-0 bg-gradient-to-t from-scrim/90 to-transparent px-2 pt-7 pb-1.5 text-left text-caption leading-tight text-on-media"
	>
		<VideoTitle title={video.title} lines={2} as="span" />
		<VideoTags tags={video.tags} on="media" class="block truncate" />
	</span>
</span>
