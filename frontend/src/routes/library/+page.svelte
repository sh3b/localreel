<script lang="ts">
	import { onMount, tick } from 'svelte';
	import { SvelteSet } from 'svelte/reactivity';
	import type { VideoCard, VideoKind, VideoSort } from '#lib/api/client.ts';
	import {
		primaryButton,
		secondaryButton,
		textButton,
		tileButton
	} from '#lib/components/buttons.ts';
	import Editor from '#lib/components/Editor.svelte';
	import TagBar from '#lib/components/library/TagBar.svelte';
	import TileContent from '#lib/components/library/TileContent.svelte';
	import NoVideosInFilter from '#lib/components/NoVideosInFilter.svelte';
	import NoVideosOfKind from '#lib/components/NoVideosOfKind.svelte';
	import RemoveVideoDialog from '#lib/components/RemoveVideoDialog.svelte';
	import { bar, controlRow } from '#lib/components/rows.ts';
	import StatePanel from '#lib/components/StatePanel.svelte';
	import TagBox from '#lib/components/TagBox.svelte';
	import TextChip from '#lib/components/TextChip.svelte';
	import TextSwitch from '#lib/components/TextSwitch.svelte';
	import { isTyping } from '#lib/shell/keyboard.ts';
	import { shell } from '#lib/shell/shell.svelte.ts';
	import { TagList } from '#lib/tags/list.svelte.ts';
	import { suggestFilter } from '#lib/tags/tags.ts';
	import { listFrom, listParams } from '#lib/videos/address.ts';
	import { titleOf, uploaderOf } from '#lib/videos/format.ts';
	import { gridMove } from '#lib/videos/grid.ts';
	import { ALL_VIDEOS, isFiltered, type VideoList } from '#lib/videos/list.ts';
	import { stream } from '#lib/videos/stream.svelte.ts';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { navigating } from '$app/state';

	let focused = $state(0);
	let grid = $state<HTMLElement>();
	let scroller = $state<HTMLElement>();
	let sentinel = $state<HTMLElement>();
	const tiles: HTMLElement[] = [];
	// The video waiting for "remove" to be confirmed.
	let confirming = $state<VideoCard | null>(null);
	// The tag filter is open, over the bar.
	let filtering = $state(false);
	let filterBox = $state<ReturnType<typeof TagBox>>();
	const tagList = new TagList();
	// The untagged videos are offered while no tag is picked.
	const offerUntagged = $derived(
		stream.list.tags.length === 0 && !stream.list.untagged && tagList.untagged > 0
	);
	// Videos picked to be tagged together, by id, with the bar to tag them.
	let selecting = $state(false);
	const selected = new SvelteSet<string>();
	const selectedVideos = $derived(stream.items.filter((video) => selected.has(video.id)));
	let selectingAll = $state(false);
	let allFailed = $state(false);
	// The bar's own last change, not one made in the Feed.
	let changeFailed = $state(false);
	let tagBar = $state<ReturnType<typeof TagBar>>();
	const yours = new TagList();

	onMount(() => {
		void openList().then(async () => {
			// Read after loading: a reload resets the position, and a stale one
			// would leave no tile reachable by keyboard.
			focused = stream.position;
			await tick();
			// Coming back from the Feed lands on the video that was playing.
			tiles[focused]?.scrollIntoView({ block: 'center' });
		});
		return () => {
			shell.hints = [];
			shell.status = '';
		};
	});

	// A bare `/library`, as from the nav, keeps the list shown last.
	// `location`, not `page.url`, which keeps the address the page opened with.
	function openList(): Promise<void> {
		if (!location.search) return stream.refresh();
		return stream.open(listFrom(new URL(location.href).searchParams));
	}

	// So a reload or a bookmark opens this list again. Replaced, not pushed, so
	// Back still leaves the Library. Left alone during a navigation, which a
	// write would cancel; a write is one itself, hence only when it differs.
	// Keep this below `onMount`, which reads the address first.
	$effect(() => {
		if (navigating.to) return;
		const list = listParams(stream.list).toString();
		const address = list ? resolve(`/library?${list}`) : resolve('/library');
		if (location.pathname + location.search === address) return;
		void goto(address, { shallow: true, replace: true });
	});

	$effect(() => {
		shell.hints = [
			{ keys: 'arrows', action: 'move' },
			{ keys: 'enter', action: selecting ? 'select' : 'open in feed' },
			{ keys: 'space', action: 'select' },
			{ keys: 'a', action: 'select all' },
			...(selecting
				? [
						{ keys: 't', action: 'tag them' },
						{ keys: 'esc', action: 'stop selecting' }
					]
				: []),
			{ keys: 's', action: 'change order' },
			{ keys: 'v', action: 'shorts or videos' },
			{ keys: '/', action: 'filter by tag' },
			...(stream.list.uploader ? [{ keys: 'u', action: 'every uploader' }] : []),
			{ keys: 'x', action: 'remove' }
		];
	});

	// The counts of the list shown: for the top bar and the filter's suggestions.
	$effect(() => {
		void tagList.load($state.snapshot(stream.list));
	});

	$effect(() => {
		const { videos, untagged } = tagList;
		const ofThem = untagged > 0 ? ` · ${untagged} untagged` : '';
		const noun = videos === 1 ? 'video' : 'videos';
		shell.status = videos > 0 ? `${videos} ${noun}${ofThem} · ${stream.list.sort}` : '';
	});

	// `root` is the scrolling box: measured from the window, the margin would
	// never apply. Rebuilt after every page: an observer only reports changes,
	// so on a tall screen the end never comes back into view and loading stops.
	$effect(() => {
		void stream.items.length;
		if (!sentinel || !scroller) return;
		const observer = new IntersectionObserver(
			(entries) => {
				if (entries.some((entry) => entry.isIntersecting)) void stream.loadMore();
			},
			{ root: scroller, rootMargin: '600px' }
		);
		observer.observe(sentinel);
		return () => observer.disconnect();
	});

	function open(index: number) {
		void stream.go(index);
		void goto(resolve('/'));
	}

	// Every change of order, kind or filter starts at the first tile, with
	// nothing selected: the selected videos may no longer be in the list.
	function show(list: VideoList) {
		focused = 0;
		stopSelecting();
		void stream.restart(list);
	}

	function changeOrder(sort: VideoSort) {
		show({ ...stream.list, sort });
	}

	// Many small tall tiles for Shorts; fewer, bigger wide ones for Videos,
	// one per row on a phone.
	const GRID: Record<VideoKind, string> = {
		short:
			'grid-cols-[repeat(auto-fill,minmax(6.5rem,1fr))] md:grid-cols-[repeat(auto-fill,minmax(9.5rem,1fr))]',
		video: 'grid-cols-[repeat(auto-fill,minmax(16rem,1fr))]'
	};

	function changeKind(kind: VideoKind) {
		show({ ...stream.list, kind });
	}

	function showEveryone() {
		show({ ...stream.list, uploader: null });
	}

	function filterBy(tag: string) {
		show({ ...stream.list, tags: [...stream.list.tags, tag].sort(), untagged: false });
	}

	function unfilter(tag: string) {
		show({ ...stream.list, tags: stream.list.tags.filter((other) => other !== tag) });
	}

	function showUntagged() {
		filtering = false;
		show({ ...stream.list, tags: [], untagged: true });
	}

	async function openFilter() {
		filtering = true;
		await tick();
		filterBox?.focus();
	}

	// Your tags are loaded each time, so a tag made meanwhile is suggested.
	function startSelecting() {
		selecting = true;
		void yours.load(null);
	}

	function stopSelecting() {
		selecting = false;
		allFailed = false;
		changeFailed = false;
		selected.clear();
	}

	function toggle(id: string) {
		if (!selecting) startSelecting();
		if (selected.has(id)) selected.delete(id);
		else selected.add(id);
	}

	// Every video of the list, also the ones not scrolled to yet.
	async function selectAll() {
		if (!selecting) startSelecting();
		selectingAll = true;
		allFailed = false;
		const loaded = await stream.loadAll();
		selectingAll = false;
		// Stopped meanwhile, or another list is shown.
		if (!selecting) return;
		if (!loaded) {
			allFailed = true;
			return;
		}
		for (const video of stream.items) selected.add(video.id);
	}

	async function changeTags(add: string[], remove: string[]) {
		const ids = selectedVideos.map((video) => video.id);
		await stream.changeTags(ids, add, remove);
		changeFailed = stream.tagChangeFailed;
		void tagList.load($state.snapshot(stream.list));
		void yours.load(null);
	}

	async function removeConfirmed(id: string) {
		confirming = null;
		await stream.remove(id);
		void tagList.load($state.snapshot(stream.list));
		// Stay on the tile that moved into this place, or the last one.
		focused = Math.max(0, Math.min(focused, stream.items.length - 1));
		await tick();
		tiles[focused]?.focus();
	}

	function columns(): number {
		if (!grid) return 1;
		return getComputedStyle(grid).gridTemplateColumns.split(' ').length;
	}

	function onkeydown(event: KeyboardEvent) {
		// The dialog handles its own keys; the grid must not move under it.
		if (confirming) return;
		if (isTyping(event) || event.metaKey || event.ctrlKey || event.altKey) return;
		if (event.key === 's') {
			event.preventDefault();
			changeOrder(stream.list.sort === 'newest' ? 'oldest' : 'newest');
			return;
		}
		if (event.key === 'v') {
			event.preventDefault();
			changeKind(stream.list.kind === 'short' ? 'video' : 'short');
			return;
		}
		if (event.key === 'u' && stream.list.uploader) {
			event.preventDefault();
			showEveryone();
			return;
		}
		if (event.key === '/') {
			event.preventDefault();
			void openFilter();
			return;
		}
		if (event.key === 'a') {
			event.preventDefault();
			void selectAll();
			return;
		}
		if (event.key === 't' && selectedVideos.length > 0) {
			event.preventDefault();
			tagBar?.focus();
			return;
		}
		if (event.key === 'Escape' && selecting) {
			event.preventDefault();
			stopSelecting();
			return;
		}
		if (!grid?.contains(document.activeElement)) {
			// The first arrow press moves into the grid.
			if (event.key.startsWith('Arrow') && stream.items.length > 0) {
				event.preventDefault();
				tiles[focused]?.focus();
			}
			return;
		}
		if (event.key === 'x') {
			event.preventDefault();
			confirming = stream.items[focused] ?? null;
			return;
		}
		// Not the button's own space, which would open the video.
		if (event.key === ' ') {
			event.preventDefault();
			const video = stream.items[focused];
			if (video) toggle(video.id);
			return;
		}
		const cols = columns();
		const target = gridMove(focused, event.key, cols, stream.items.length);
		if (target === null) return;
		event.preventDefault();
		focused = target;
		tiles[target]?.focus();
		tiles[target]?.scrollIntoView({ block: 'nearest' });
		if (stream.items.length - target <= cols * 2) void stream.loadMore();
	}
</script>

<svelte:window {onkeydown} />

<div class="flex h-full flex-col">
	<!-- While filtering, the filter lies over the bar, with the tags it filters
	     by inside its box. Over it, not in its place: opening and closing it
	     never moves the videos, so a click on one lands where it was aimed. -->
	<div class="relative shrink-0">
		<div class={[bar, 'flex overflow-x-auto border-b whitespace-nowrap']}>
			<span class="text-accent" aria-hidden="true">&gt;</span>
			{#if stream.list.uploader}
				<TextChip
					label="by:"
					value={uploaderOf(stream.uploaderName)}
					removeLabel="Show every uploader's videos"
					onremove={showEveryone}
				/>
			{/if}
			{#each stream.list.tags as tag (tag)}
				<TextChip
					label="tag:"
					value={tag}
					removeLabel="Stop filtering by #{tag}"
					onremove={() => unfilter(tag)}
				/>
			{/each}
			{#if stream.list.untagged}
				<TextChip
					value="untagged"
					removeLabel="Show the tagged videos too"
					onremove={() => show({ ...stream.list, untagged: false })}
				/>
			{/if}
			<button type="button" class={textButton} onclick={openFilter} aria-expanded={filtering}>
				<kbd>/</kbd> filter
			</button>
			<button
				type="button"
				class={textButton}
				onclick={() => (selecting ? stopSelecting() : startSelecting())}
				aria-pressed={selecting}
			>
				select
			</button>
			<span class="hidden text-faint md:inline">show:</span>
			<TextSwitch
				label="Shorts or videos"
				options={[
					{ value: 'short', label: 'shorts' },
					{ value: 'video', label: 'videos' }
				]}
				value={stream.list.kind}
				onchange={changeKind}
			/>
			<span class="hidden text-faint md:inline">sort:</span>
			<TextSwitch
				label="Order"
				options={[
					{ value: 'newest', label: 'newest' },
					{ value: 'oldest', label: 'oldest' }
				]}
				value={stream.list.sort}
				onchange={changeOrder}
			/>
			{#if stream.removeFailed}
				<p class="ml-auto truncate text-danger">The video could not be removed; try again.</p>
			{/if}
		</div>
		{#if filtering}
			<Editor
				label="Filter by tag"
				class={[controlRow, 'absolute inset-x-0 top-0 z-30 flex border-b bg-bg']}
				onleave={() => (filtering = false)}
			>
				{#if stream.list.uploader}
					<TextChip
						label="by:"
						value={uploaderOf(stream.uploaderName)}
						removeLabel="Show every uploader's videos"
						onremove={showEveryone}
					/>
				{/if}
				{#if stream.list.untagged}
					<TextChip
						value="untagged"
						removeLabel="Show the tagged videos too"
						onremove={() => show({ ...stream.list, untagged: false })}
					/>
				{/if}
				<TagBox
					bind:this={filterBox}
					label="Filter by tag"
					chips={stream.list.tags.map((tag) => ({ tag, note: null }))}
					chipsLabel="Filtered by"
					suggest={(typed) => suggestFilter(typed, tagList.tags, stream.list.tags)}
					taken={stream.list.tags}
					create={false}
					untagged={offerUntagged ? { count: tagList.untagged, onpick: showUntagged } : undefined}
					ontake={filterBy}
					onremove={unfilter}
					onclose={() => (filtering = false)}
				/>
			</Editor>
		{/if}
	</div>

	<div bind:this={scroller} class="min-h-0 flex-1 overflow-y-auto">
		{#if stream.items.length === 0}
			{#if stream.loadFailed}
				<StatePanel title="The library could not be loaded.">
					The server did not answer. Check that it is running.
					{#snippet actions()}
						<button type="button" class={primaryButton} onclick={() => stream.restart(stream.list)}>
							try again
						</button>
					{/snippet}
				</StatePanel>
			{:else if stream.complete && isFiltered(stream.list)}
				<NoVideosInFilter
					kind={stream.list.kind}
					onshowall={() => show({ ...ALL_VIDEOS, sort: stream.list.sort, kind: stream.list.kind })}
				/>
			{:else if stream.complete}
				<NoVideosOfKind
					kind={stream.list.kind}
					onswitch={() => changeKind(stream.list.kind === 'short' ? 'video' : 'short')}
				/>
			{:else}
				<p class="flex h-full items-center justify-center text-faint">Loading the library…</p>
			{/if}
		{:else}
			<ul
				bind:this={grid}
				aria-label="Videos"
				class={['grid gap-3 p-3 md:gap-tile md:p-4', GRID[stream.list.kind]]}
			>
				{#each stream.items as video, index (video.id)}
					<li class="flex flex-col gap-1">
						<button
							bind:this={tiles[index]}
							type="button"
							tabindex={index === focused ? 0 : -1}
							onclick={() => (selecting ? toggle(video.id) : open(index))}
							onfocus={() => (focused = index)}
							aria-label={selecting
								? `Select ${titleOf(video.title)}`
								: `Play ${titleOf(video.title)} in the feed`}
							aria-pressed={selecting ? selected.has(video.id) : undefined}
							class="relative block w-full outline-offset-2"
						>
							<TileContent {video} kind={stream.list.kind} />
							<!-- A border, not an outline: the outline shows the focus. -->
							{#if selected.has(video.id)}
								<span class="absolute inset-0 border-4 border-accent" aria-hidden="true"></span>
							{/if}
						</button>
						<!-- Out of the tab order: the grid is one stop, and x removes the focused tile. -->
						<button
							type="button"
							tabindex="-1"
							disabled={stream.removing}
							onclick={() => (confirming = video)}
							aria-label="Remove {titleOf(video.title)}"
							class={[tileButton, 'self-end']}
						>
							remove
						</button>
					</li>
				{/each}
			</ul>
			<div bind:this={sentinel} class="h-px" aria-hidden="true"></div>
			{#if stream.loading}
				<p class="pb-6 text-center text-faint">Loading more…</p>
			{:else if stream.loadFailed}
				<p class="pb-6 text-center text-danger">
					The next videos could not be loaded.
					<button type="button" class={secondaryButton} onclick={() => stream.loadMore()}>
						try again
					</button>
				</p>
			{/if}
		{/if}
	</div>

	{#if selecting}
		<TagBar
			bind:this={tagBar}
			videos={selectedVideos}
			yours={yours.tags.map((tag) => tag.name)}
			yoursFailed={yours.loadFailed}
			failed={changeFailed}
			{selectingAll}
			{allFailed}
			onselectall={selectAll}
			onadd={(tag) => changeTags([tag], [])}
			onremove={(tag) => changeTags([], [tag])}
			onleave={() => tiles[focused]?.focus()}
			ondone={stopSelecting}
		/>
	{/if}
</div>

{#if confirming}
	<RemoveVideoDialog
		video={confirming}
		onconfirm={() => confirming && removeConfirmed(confirming.id)}
		oncancel={() => (confirming = null)}
	/>
{/if}
