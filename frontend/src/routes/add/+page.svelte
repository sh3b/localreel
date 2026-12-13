<script lang="ts">
	import { onMount } from 'svelte';
	import { checkLines, linksToSend, MAX_LINKS, type PastedLine } from '#lib/add/links.ts';
	import { AddQueue } from '#lib/add/queue.svelte.ts';
	import type { SubmitResult } from '#lib/api/client.ts';
	import QueueList from '#lib/components/add/QueueList.svelte';
	import { primaryButton } from '#lib/components/buttons.ts';
	import { fieldLook } from '#lib/components/fields.ts';
	import { bar } from '#lib/components/rows.ts';
	import TagBox from '#lib/components/TagBox.svelte';
	import VideoTags from '#lib/components/VideoTags.svelte';
	import { isTyping } from '#lib/shell/keyboard.ts';
	import { shell } from '#lib/shell/shell.svelte.ts';
	import { TagList } from '#lib/tags/list.svelte.ts';
	import { suggestTags } from '#lib/tags/tags.ts';

	const queue = new AddQueue();

	let pasted = $state('');
	// For every link sent; cleared with the links, so the next paste starts bare.
	let tags = $state<string[]>([]);
	let results = $state<SubmitResult[] | null>(null);
	// The tags the results were sent with.
	let sentTags = $state<string[]>([]);
	const yours = new TagList();
	let skipped = $state(0);
	let textarea = $state<HTMLTextAreaElement>();
	let tagBox = $state<ReturnType<typeof TagBox>>();

	const lines = $derived(checkLines(pasted));
	const toSend = $derived(linksToSend(lines));

	const NOTE: Record<PastedLine['check'], { text: (line: PastedLine) => string; tone: string }> = {
		ok: { text: () => 'ok', tone: 'text-faint' },
		repeat: { text: (line) => `same as line ${line.repeatOf}`, tone: 'text-warn' },
		'not-a-link': { text: () => 'not a link', tone: 'text-danger' },
		'over-limit': { text: () => `over ${MAX_LINKS}, send it next time`, tone: 'text-danger' }
	};

	const RESULT: Record<SubmitResult['result'], { label: string; tone: string }> = {
		added: { label: 'added', tone: 'text-ok' },
		queued: { label: 'already in the queue', tone: 'text-warn' },
		ready: { label: 'already in your library', tone: 'text-warn' },
		failed: { label: 'failed earlier, retry it in the queue', tone: 'text-danger' },
		unsupported: { label: 'not supported', tone: 'text-danger' }
	};

	onMount(() => {
		shell.hints = [
			{ keys: 'ctrl+enter', action: 'add' },
			{ keys: 'n', action: 'add more after sending' }
		];
		textarea?.focus();
		void yours.load(null);
		const stop = queue.watch();
		return () => {
			stop();
			shell.hints = [];
		};
	});

	async function send() {
		if (toSend.length === 0 || queue.sending) return;
		tagBox?.takeTyped();
		// The box stays editable while sending, so count from what was sent.
		const links = toSend;
		const notSent = lines.length - links.length;
		const sent = await queue.send(links, tags);
		if (!sent) return;
		skipped = notSent;
		results = sent;
		sentTags = tags;
		pasted = '';
		tags = [];
		// A tag made with these links is suggested next time.
		void yours.load(null);
	}

	function addMore() {
		results = null;
		queueMicrotask(() => textarea?.focus());
	}

	function onkeydown(event: KeyboardEvent) {
		if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
			event.preventDefault();
			void send();
		} else if (event.key === 'n' && results && !isTyping(event)) {
			event.preventDefault();
			addMore();
		}
	}
</script>

<svelte:window {onkeydown} />

<div
	class="h-full overflow-y-auto md:grid md:grid-cols-[minmax(0,34rem)_minmax(0,1fr)] md:overflow-hidden"
>
	<section class="flex flex-col border-line md:min-h-0 md:overflow-y-auto md:border-r">
		{#if results}
			<div class="flex flex-col gap-4 p-4">
				<h1 class="font-title text-xl font-medium text-fg-strong">
					{results.length}
					{results.length === 1 ? 'link' : 'links'} sent
				</h1>
				{#if sentTags.length > 0}
					<p class="text-faint">Tagged <VideoTags tags={sentTags} /></p>
				{/if}
				<ul class="border-t border-line">
					{#each results as result (result.url)}
						<li class="flex flex-col gap-0.5 border-b border-line py-2.5">
							<span class="flex justify-between gap-4">
								<span class="truncate text-fg">{result.url}</span>
								<span class={['shrink-0', RESULT[result.result].tone]}>
									{RESULT[result.result].label}
								</span>
							</span>
							{#if result.reason}<span class="text-faint">{result.reason}</span>{/if}
						</li>
					{/each}
				</ul>
				{#if skipped > 0}
					<p class="text-faint">
						{skipped}
						{skipped === 1 ? 'line was' : 'lines were'} not sent: not a link, a repeat, or over the limit.
					</p>
				{/if}
				<div>
					<button type="button" class={primaryButton} onclick={addMore}>
						<kbd>n</kbd> add more
					</button>
				</div>
			</div>
		{:else}
			<form
				class="flex flex-col gap-3 p-4"
				onsubmit={(event) => {
					event.preventDefault();
					void send();
				}}
			>
				<label for="links" class="text-faint">Paste links, one per line</label>
				<textarea
					id="links"
					bind:this={textarea}
					bind:value={pasted}
					rows="8"
					spellcheck="false"
					autocomplete="off"
					placeholder="https://www.youtube.com/watch?v=…"
					class={[
						fieldLook.page,
						'min-h-40 resize-y p-3 leading-relaxed text-fg placeholder:text-faint focus:outline-none'
					]}></textarea>

				{#if lines.length > 0}
					<ol aria-label="What will be sent" class="flex flex-col gap-0.5">
						{#each lines as line (line.number)}
							<li class="grid grid-cols-[2rem_minmax(0,1fr)_auto] gap-3">
								<span class="text-right text-faint">{line.number}</span>
								<span class={['truncate', line.check === 'ok' ? 'text-fg' : 'text-muted']}>
									{line.text}
								</span>
								<span class={NOTE[line.check].tone}>{NOTE[line.check].text(line)}</span>
							</li>
						{/each}
					</ol>
				{/if}

				<!-- Its suggestions float up, over the links: below, they would cover
				     the button. ctrl+enter sends from here too. -->
				<div class="flex flex-col gap-1.5">
					<p class="text-faint">Tags for every link, if you want them</p>
					{#if yours.loadFailed}
						<p class="text-faint">Your tags could not be loaded, so none are suggested.</p>
					{/if}
					<div class="flex">
						<TagBox
							bind:this={tagBox}
							label="Tags for every link"
							chips={tags.map((tag) => ({ tag, note: null }))}
							chipsLabel="Tags for every link"
							suggest={(typed) =>
								suggestTags(
									typed,
									yours.tags.map((tag) => tag.name),
									[],
									tags
								)}
							taken={tags}
							create
							drop="up"
							ontake={(tag) => (tags = [...tags, tag].sort())}
							onremove={(tag) => (tags = tags.filter((other) => other !== tag))}
							onclose={() => textarea?.focus()}
						/>
					</div>
				</div>

				{#if queue.sendFailed}
					<p class="text-danger">
						The links could not be sent. Try again; if it keeps failing, check the server.
					</p>
				{/if}

				<div class="flex flex-wrap items-center gap-4">
					<button
						type="submit"
						class={primaryButton}
						disabled={toSend.length === 0 || queue.sending}
					>
						{#if queue.sending}
							sending…
						{:else if toSend.length === 0}
							add links
						{:else}
							add {toSend.length}
							{toSend.length === 1 ? 'link' : 'links'}
						{/if}
					</button>
					<span class="hidden text-faint md:keyboard:inline"
						><kbd>ctrl+enter</kbd> from the box</span
					>
				</div>
				<p class="leading-relaxed text-faint">
					Links download in the background and appear in the feed once they are ready to play.
					YouTube, TikTok, Facebook and Instagram links are supported.
				</p>
			</form>
		{/if}
	</section>

	<section
		aria-label="Queue"
		class="border-t border-line md:min-h-0 md:overflow-y-auto md:border-t-0"
	>
		<h2 class={[bar, 'flex border-b text-faint']}>queue</h2>
		{#if queue.loadFailed}
			<p class="p-4 text-danger">The queue could not be loaded. Retrying every few seconds.</p>
		{/if}
		<QueueList
			items={queue.items}
			waitingNotShown={queue.waitingNotShown}
			failedCount={queue.totals.failed}
			retrying={queue.retrying}
			retryingAll={queue.retryingAll}
			removing={queue.removing}
			onretry={(id) => queue.retry(id)}
			onretryall={() => queue.retryAll()}
			onremove={(id) => queue.remove(id)}
		/>
	</section>
</div>
