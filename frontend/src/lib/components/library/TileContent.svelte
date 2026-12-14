<script lang="ts">
	import type { VideoCard, VideoKind } from '#lib/api/client.ts';
	import { tileAspect } from '#lib/components/tiles.ts';
	import VideoTags from '#lib/components/VideoTags.svelte';
	import VideoTitle from '#lib/components/VideoTitle.svelte';
	import { formatDuration } from '#lib/videos/format.ts';

	// The inside of a Library tile. A square Short fills its tall tile by
	// cropping the sides.
	type Props = { video: VideoCard; kind: VideoKind };

	let { video, kind }: Props = $props();
</script>

<span class={['relative block w-full overflow-hidden bg-surface', tileAspect[kind]]}>
	{#if video.thumbnail_url}
		<img
			src={video.thumbnail_url}
			alt=""
			loading="lazy"
			decoding="async"
			class="h-full w-full object-cover"
		/>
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
