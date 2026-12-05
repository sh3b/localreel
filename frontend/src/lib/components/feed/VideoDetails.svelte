<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { VideoCard } from '#lib/api/client.ts';
	import ExternalLink from '#lib/components/ExternalLink.svelte';
	import UploaderName from '#lib/components/feed/UploaderName.svelte';
	import VideoTags from '#lib/components/VideoTags.svelte';
	import VideoTitle from '#lib/components/VideoTitle.svelte';
	import { formatDate, formatDuration, webPageUrl } from '#lib/videos/format.ts';

	// `editor`, while tagging, takes the place of the tags row. In a narrow
	// panel (the Feed's is the container) it sits under its label, full width.
	type Props = { video: VideoCard; onfilter: () => void; editor?: Snippet<['page']> };

	let { video, onfilter, editor }: Props = $props();
</script>

<div class="flex flex-col gap-3.5">
	<VideoTitle
		title={video.title}
		lines={3}
		as="h1"
		hover
		class="font-title text-xl leading-snug font-medium text-fg-strong"
	/>
	<!-- Baseline: each label sits on the first line of its value, whatever its height. -->
	<dl
		class="grid grid-cols-[4.5rem_1fr] items-baseline gap-x-3 gap-y-1.5 leading-relaxed text-muted"
	>
		{#if video.uploader}
			<dt>by</dt>
			<dd class="text-fg">
				<UploaderName {video} {onfilter} />
			</dd>
		{/if}
		{#if video.duration_sec !== null}
			<dt>length</dt>
			<dd class="text-fg">{formatDuration(video.duration_sec)}</dd>
		{/if}
		<dt>saved</dt>
		<dd class="text-fg">{formatDate(video.saved_at)}</dd>
		<!-- No source row without a link: "open original" as plain text means nothing. -->
		{#if webPageUrl(video.source_url)}
			<dt>source</dt>
			<dd class="text-fg">
				<ExternalLink href={video.source_url}>open original</ExternalLink>
			</dd>
		{/if}
		<!-- Last, so opening the editor in its place moves no other row. -->
		{#if editor}
			<dt class="col-span-2 @md:col-span-1">tags</dt>
			<dd class="col-span-2 min-w-0 @md:col-span-1">{@render editor('page')}</dd>
		{:else if video.tags.length > 0}
			<dt>tags</dt>
			<dd><VideoTags tags={video.tags} /></dd>
		{/if}
	</dl>
</div>
