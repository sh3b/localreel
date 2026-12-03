<script lang="ts">
	import type { ClassValue } from 'svelte/elements';
	import type { VideoCard } from '#lib/api/client.ts';
	import ExternalLink from '#lib/components/ExternalLink.svelte';
	import { linkLook } from '#lib/components/links.ts';
	import { webPageUrl } from '#lib/videos/format.ts';

	// `class` goes on the name and ↗, not the gap: in the overlay, a tap
	// there must reach the video.
	type Props = {
		video: VideoCard;
		on?: 'page' | 'media';
		class?: ClassValue;
		onfilter: () => void;
	};

	let { video, on = 'page', class: extra, onfilter }: Props = $props();
</script>

{#if video.uploader_id}
	<span class="inline-flex flex-wrap items-baseline gap-x-2">
		<button
			type="button"
			onclick={onfilter}
			class={['text-left', linkLook[on], extra]}
			title="Videos by {video.uploader}"
		>
			{video.uploader}
		</button>
		{#if webPageUrl(video.uploader_url)}
			<!-- Padded: a lone arrow is too small a target for a finger. -->
			<ExternalLink href={video.uploader_url} {on} class={['px-1.5 py-1', extra]}>
				<span aria-hidden="true">↗</span><span class="sr-only">{video.uploader}'s page</span>
			</ExternalLink>
		{/if}
	</span>
{:else}
	<ExternalLink href={video.uploader_url} {on} class={extra}>{video.uploader}</ExternalLink>
{/if}
