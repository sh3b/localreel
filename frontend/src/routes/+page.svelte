<script lang="ts">
	import { onMount } from 'svelte';
	import type { VideoCard, VideoShape } from '#lib/api/client.ts';
	import { controlButton, primaryButton, secondaryButton } from '#lib/components/buttons.ts';
	import FeedVideo from '#lib/components/feed/FeedVideo.svelte';
	import Filmstrip from '#lib/components/feed/Filmstrip.svelte';
	import PlayerControls from '#lib/components/feed/PlayerControls.svelte';
	import TagEditor from '#lib/components/feed/TagEditor.svelte';
	import VideoDetails from '#lib/components/feed/VideoDetails.svelte';
	import VideoOverlay from '#lib/components/feed/VideoOverlay.svelte';
	import NoVideosInFilter from '#lib/components/NoVideosInFilter.svelte';
	import NoVideosOfKind from '#lib/components/NoVideosOfKind.svelte';
	import RemoveVideoDialog from '#lib/components/RemoveVideoDialog.svelte';
	import StatePanel from '#lib/components/StatePanel.svelte';
	import { isTyping } from '#lib/shell/keyboard.ts';
	import { shell } from '#lib/shell/shell.svelte.ts';
	import { TagList } from '#lib/tags/list.svelte.ts';
	import { listFrom, listParams } from '#lib/videos/address.ts';
	import { uploaderOf } from '#lib/videos/format.ts';
	import { ALL_VIDEOS, isFiltered, type Uploader } from '#lib/videos/list.ts';
	import { readSoundOn, saveSoundOn } from '#lib/videos/sound.ts';
	import { stream } from '#lib/videos/stream.svelte.ts';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { navigating } from '$app/state';

	const SKIP_SEC = 5;
	// The keys of the panels that take the video's place.
	const PANEL_KEYS = new Set(['j', 'ArrowDown', 'k', 'ArrowUp', 'g', 'v']);

	let muted = $state(true);
	let paused = $state(false);
	let finished = $state(false);
	// A link is being opened; then, whether it named a video that is no
	// longer in the library.
	let opening = $state(false);
	let missing = $state(false);
	// Opening the link failed, so "try again" opens it again.
	let linkFailed = false;
	let fullscreen = $state(false);
	// iPhone Safari has no element fullscreen: no button, and f does nothing.
	let canFullscreen = $state(false);
	let controlsVisible = $state(true);
	// The video waiting for "remove" to be confirmed.
	let confirming = $state<VideoCard | null>(null);
	let stage = $state<HTMLElement>();
	let player = $state<ReturnType<typeof FeedVideo>>();
	let hideTimer: ReturnType<typeof setTimeout> | undefined;
	// The tag editor is open, beside the video or over it.
	let tagging = $state(false);
	const tagList = new TagList();
	const yours = $derived(tagList.tags.map((tag) => tag.name));

	const video = $derived(stream.current);
	const shape = $derived(video?.shape ?? 'portrait');

	// From tablet width up, an upright video stands beside its details and a
	// landscape one above them; on phones and in fullscreen they go over it.
	const SHAPE_LAYOUT: Record<VideoShape, 'upright' | 'landscape'> = {
		portrait: 'upright',
		square: 'upright',
		landscape: 'landscape'
	};
	const layout = $derived(fullscreen ? 'fullscreen' : SHAPE_LAYOUT[shape]);
	const LAYOUT = {
		fullscreen: { stage: '', video: '', details: '', overlay: '' },
		upright: {
			stage: 'md:gap-16 md:p-6',
			video: 'md:aspect-(--ratio) md:w-auto md:max-w-[60%]',
			details: 'w-80',
			overlay: 'md:hidden'
		},
		// The video takes the height left above the details and letterboxes
		// inside it, so the column never overflows.
		landscape: {
			stage: 'md:flex-col md:gap-16 md:p-6',
			video: 'md:aspect-(--ratio) md:min-h-0 md:w-auto md:max-w-full md:flex-1',
			details: 'w-full max-w-5xl justify-between md:flex-row md:items-end',
			overlay: 'md:hidden'
		}
	};
	const overlayIdle = $derived(fullscreen && !controlsVisible && !paused && !tagging);

	onMount(() => {
		muted = !readSoundOn();
		canFullscreen = document.fullscreenEnabled === true;
		shell.hints = [
			{ keys: 'j k', action: 'next / previous' },
			{ keys: 'space', action: 'play / pause' },
			{ keys: '← →', action: `${SKIP_SEC}s back / forward` },
			...(canFullscreen ? [{ keys: 'f', action: 'fullscreen' }] : []),
			{ keys: 'm', action: 'sound' },
			{ keys: 'u', action: 'videos by this uploader' },
			{ keys: 't', action: 'tags' },
			{ keys: 'v', action: 'shorts or videos' },
			{ keys: 'x', action: 'remove' }
		];
		void open();
		return () => {
			clearTimeout(hideTimer);
			clearTimeout(wheelQuiet);
			shell.hints = [];
			shell.status = '';
		};
	});

	// While Videos or a filtered list plays, the top bar says which.
	$effect(() => {
		const { kind, uploader, tags, untagged } = stream.list;
		const parts = tags.map((tag) => `#${tag}`);
		if (uploader) parts.unshift(`by ${uploaderOf(stream.uploaderName)}`);
		if (kind === 'video') parts.unshift('videos');
		if (untagged) parts.push('untagged');
		shell.status = parts.join(' · ');
	});

	// Without a video in the address, the Feed shows what it showed last.
	// `location`, not `page.url`, which keeps the address the page opened with.
	async function open() {
		const link = new URL(location.href).searchParams;
		const id = link.get('v');
		if (!id) return stream.ensureLoaded();
		opening = true;
		const opened = await stream.openAt(id, listFrom(link));
		opening = false;
		missing = opened === 'gone';
		linkFailed = opened === 'failed';
	}

	// Retries what failed: the link, or the list from the top.
	function tryAgain() {
		if (linkFailed) void open();
		else void stream.restart(stream.list);
	}

	// So a reload or a bookmark opens this video again. Replaced, not pushed, so
	// Back still leaves the Feed. Left alone while a link opens or its video is
	// missing, and during a navigation, which a write would cancel; a write is
	// one itself, hence only when the address differs.
	$effect(() => {
		if (!video || opening || missing || navigating.to) return;
		const list = listParams(stream.list).toString();
		const address = list ? resolve(`/?v=${video.id}&${list}`) : resolve(`/?v=${video.id}`);
		if (location.pathname + location.search === address) return;
		void goto(address, { shallow: true, replace: true });
	});

	async function next() {
		if (missing) {
			missing = false;
			return;
		}
		if (stream.atEnd) {
			finished = true;
			return;
		}
		await stream.step(1);
	}

	async function previous() {
		if (missing || finished) {
			missing = false;
			finished = false;
			return;
		}
		await stream.step(-1);
	}

	// While tagging, a video that ends stays: moving on would take the editor,
	// and the tag being typed, to the next video.
	function ended() {
		if (!tagging) void next();
	}

	// Reloads rather than rewinds: videos that finished downloading since the
	// list loaded show up, without the Feed polling the server.
	function startOver() {
		finished = false;
		void stream.restart(stream.list);
	}

	// Opens the Library on the videos of this video's uploader.
	function showUploader() {
		if (!video?.uploader_id) return;
		const uploader: Uploader = {
			source: video.source,
			uploader_id: video.uploader_id,
			name: video.uploader
		};
		const list = { ...stream.list, uploader };
		void stream.restart(list);
		void goto(resolve(`/library?${listParams(list)}`));
	}

	function showAll() {
		void stream.restart({ ...ALL_VIDEOS, sort: stream.list.sort, kind: stream.list.kind });
	}

	function switchKind() {
		missing = false;
		finished = false;
		linkFailed = false;
		void stream.restart({ ...stream.list, kind: stream.list.kind === 'short' ? 'video' : 'short' });
	}

	function togglePlay() {
		player?.togglePlay();
	}

	function toggleSound() {
		muted = !muted;
		saveSoundOn(!muted);
	}

	// A refused request (no user gesture, a permissions policy) leaves the page
	// as it was, and fullscreenchange never fires, so there is nothing to undo.
	function toggleFullscreen() {
		if (!canFullscreen) return;
		const change = document.fullscreenElement
			? document.exitFullscreen()
			: stage?.requestFullscreen();
		change?.catch(() => {});
	}

	// Your tags are loaded each time, so a tag made meanwhile is suggested.
	function editTags() {
		tagging = true;
		void tagList.load(null);
	}

	function toggleTags() {
		if (tagging) tagging = false;
		else editTags();
	}

	function askToRemove() {
		if (video) confirming = video;
	}

	function removeConfirmed(id: string) {
		confirming = null;
		void stream.remove(id);
	}

	// In fullscreen the details fade out while playing and come back on input.
	function wake() {
		controlsVisible = true;
		clearTimeout(hideTimer);
		hideTimer = setTimeout(() => (controlsVisible = false), 2500);
	}

	function onkeydown(event: KeyboardEvent) {
		// The dialog handles its own keys; the Feed must not move under it.
		if (confirming) return;
		if (isTyping(event) || event.metaKey || event.ctrlKey || event.altKey) return;
		const actions: Record<string, () => void | Promise<void>> = {
			j: next,
			ArrowDown: next,
			k: previous,
			ArrowUp: previous,
			' ': togglePlay,
			ArrowLeft: () => player?.skip(-SKIP_SEC),
			ArrowRight: () => player?.skip(SKIP_SEC),
			f: toggleFullscreen,
			m: toggleSound,
			u: showUploader,
			t: editTags,
			x: askToRemove,
			// Not in fullscreen: the list empties while it loads, and the browser
			// leaves fullscreen with the video it showed.
			v: () => {
				if (!fullscreen) switchKind();
			},
			g: () => {
				if (finished) startOver();
			}
		};
		// Tab moves through the controls, so they show again first.
		if (fullscreen && event.key === 'Tab') wake();
		// A panel covers the video: only its keys work, so none acts on a video
		// that is not shown.
		if ((missing || finished) && !PANEL_KEYS.has(event.key)) return;
		const action = actions[event.key];
		// With no video shown, only switching to the other kind has a meaning.
		if (!action || (stream.items.length === 0 && !missing && event.key !== 'v')) return;
		event.preventDefault();
		void action();
		if (fullscreen) wake();
	}

	// One scroll gesture moves one video. A trackpad fling keeps sending wheel
	// events for a second or more while it slows down, so a gesture only ends
	// once the events stop for a moment.
	let wheelGesture = false;
	let wheelQuiet: ReturnType<typeof setTimeout> | undefined;
	function onwheel(event: WheelEvent) {
		clearTimeout(wheelQuiet);
		wheelQuiet = setTimeout(() => (wheelGesture = false), 200);
		if (wheelGesture || Math.abs(event.deltaY) < 30) return;
		wheelGesture = true;
		void (event.deltaY > 0 ? next() : previous());
	}

	let touchStartY: number | null = null;
	function ontouchstart(event: TouchEvent) {
		touchStartY = event.touches[0].clientY;
	}
	function ontouchend(event: TouchEvent) {
		if (touchStartY === null) return;
		const distance = touchStartY - event.changedTouches[0].clientY;
		touchStartY = null;
		if (Math.abs(distance) > 60) void (distance > 0 ? next() : previous());
	}

	function onfullscreenchange() {
		fullscreen = document.fullscreenElement === stage;
		if (fullscreen) wake();
	}
</script>

<svelte:window {onkeydown} />
<svelte:document {onfullscreenchange} />

{#if missing}
	<StatePanel title="That video is no longer in your library.">
		It was removed, or the link is not one of yours.
		{#snippet actions()}
			<button type="button" class={primaryButton} onclick={() => (missing = false)}>
				<kbd>j</kbd> go to the Feed
			</button>
		{/snippet}
	</StatePanel>
{:else if stream.items.length === 0}
	{#if stream.loadFailed || stream.earlierFailed}
		<StatePanel title="The videos could not be loaded.">
			The server did not answer. Check that it is running.
			{#snippet actions()}
				<button type="button" class={primaryButton} onclick={tryAgain}> try again </button>
			{/snippet}
		</StatePanel>
	{:else if stream.complete && isFiltered(stream.list)}
		<NoVideosInFilter kind={stream.list.kind} onshowall={showAll} />
	{:else if stream.complete}
		<NoVideosOfKind kind={stream.list.kind} onswitch={switchKind} />
	{:else}
		<p class="flex h-full items-center justify-center text-faint">Loading videos…</p>
	{/if}
{:else if finished}
	<StatePanel title="You're all caught up.">
		That was the last video. Nothing repeats until you start again.
		{#snippet actions()}
			<button type="button" class={primaryButton} onclick={startOver}>
				<kbd>g</kbd> back to the start
			</button>
			<a href={resolve('/library')} class={secondaryButton}><kbd>2</kbd> library</a>
		{/snippet}
	</StatePanel>
{:else if video}
	{#snippet controls()}
		<PlayerControls
			{paused}
			{muted}
			{fullscreen}
			{canFullscreen}
			removing={stream.removing}
			{tagging}
			onplay={togglePlay}
			onsound={toggleSound}
			onfullscreen={toggleFullscreen}
			ontags={toggleTags}
			onremove={askToRemove}
		/>
	{/snippet}

	<!-- The suggestions open upward where the box sits low: below a wide video, and over the video. -->
	{#snippet editor(on: 'page' | 'media')}
		<TagEditor
			{video}
			{yours}
			yoursFailed={tagList.loadFailed}
			failed={stream.tagChangeFailed}
			{on}
			drop={on === 'media' || layout === 'landscape' ? 'up' : 'down'}
			onadd={(tag) => void stream.changeTags([video.id], [tag], [])}
			onremove={(tag) => void stream.changeTags([video.id], [], [tag])}
			onclose={() => (tagging = false)}
		/>
	{/snippet}

	<div class="flex h-full">
		<div
			bind:this={stage}
			class={[
				'relative flex min-h-0 min-w-0 flex-1 overflow-hidden',
				fullscreen ? 'bg-media' : 'bg-bg'
			]}
			role="region"
			aria-label="Feed"
			{onwheel}
			{ontouchstart}
			{ontouchend}
			onmousemove={fullscreen ? wake : undefined}
		>
			{#if stream.removeFailed}
				<p class="absolute inset-x-0 top-0 z-10 bg-bg/80 p-3 text-center text-danger">
					The video could not be removed; try again.
				</p>
			{:else if stream.loadFailed || (stream.earlierFailed && stream.nearStart)}
				<!-- A page after or before the list failed; without this the feed just stops at the last loaded video. -->
				<p class="absolute inset-x-0 top-0 z-10 bg-bg/80 p-3 text-center text-danger">
					{stream.loadFailed ? 'The next' : 'The earlier'} videos could not be loaded.
					<button
						type="button"
						class={controlButton}
						onclick={() => (stream.loadFailed ? stream.loadMore() : stream.loadEarlier())}
					>
						try again
					</button>
				</p>
			{/if}
			<div class={['flex h-full w-full items-center justify-center', LAYOUT[layout].stage]}>
				<div
					class={['relative h-full w-full', LAYOUT[layout].video]}
					style:--ratio="{video.width ?? 9} / {video.height ?? 16}"
				>
					{#key video.id}
						<FeedVideo
							bind:this={player}
							{video}
							{muted}
							onpausedchange={(value) => (paused = value)}
							onmute={() => (muted = true)}
							onended={ended}
						/>
					{/key}
					<!-- Phones always; fullscreen fades it out while playing untouched. -->
					<VideoOverlay
						{video}
						onfilter={showUploader}
						editor={tagging ? editor : undefined}
						class={[LAYOUT[layout].overlay, overlayIdle && 'opacity-0 [&_*]:pointer-events-none']}
					>
						{@render controls()}
					</VideoOverlay>
				</div>

				{#if !fullscreen}
					<!-- A container: the details lay out by the panel's width, not the window's. -->
					<aside
						class={['@container hidden shrink-0 flex-col gap-6 md:flex', LAYOUT[layout].details]}
					>
						<VideoDetails {video} onfilter={showUploader} editor={tagging ? editor : undefined} />
						{@render controls()}
					</aside>
				{/if}
			</div>
		</div>

		{#if !fullscreen}
			<aside class="hidden w-46 shrink-0 overflow-hidden border-l border-line bg-bg p-3 xl:block">
				<Filmstrip
					items={stream.items}
					position={stream.position}
					kind={stream.list.kind}
					onpick={(i) => stream.go(i)}
				/>
			</aside>
		{/if}

		{#if stream.next}
			<!-- Warm the next video so the step forward starts at once. -->
			<video
				src={stream.next.playback_url}
				preload="auto"
				muted
				aria-hidden="true"
				tabindex="-1"
				class="pointer-events-none absolute h-px w-px opacity-0"
			></video>
		{/if}
	</div>
{/if}

{#if confirming}
	<RemoveVideoDialog
		video={confirming}
		onconfirm={() => confirming && removeConfirmed(confirming.id)}
		oncancel={() => (confirming = null)}
	/>
{/if}
