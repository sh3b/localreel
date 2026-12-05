<script lang="ts">
	import { onMount } from 'svelte';
	import { fieldLook } from '#lib/components/fields.ts';
	import { tagOf, type Suggestion } from '#lib/tags/tags.ts';

	// The one box to type a tag in (frontend-patterns: Look and layout): the
	// chosen tags inside it, before the cursor, and suggestions floating by it.
	// Arrows move, tab completes, enter takes the highlighted row. `create` also
	// offers a new tag (an editor), not only the suggested ones (a filter).
	type Props = {
		label: string;
		// The chosen tags; `note` beside one is a count.
		chips: Array<{ tag: string; note: string | null }>;
		chipsLabel: string;
		suggest: (typed: string) => Suggestion[];
		taken: string[];
		create: boolean;
		// Offered first in a filter: the videos with no tags, and how many.
		untagged?: { count: number; onpick: () => void };
		on?: 'page' | 'media';
		// The suggestions float over the page, so the layout never moves while
		// typing; `up` where there is no room below the box.
		drop?: 'down' | 'up';
		// Takes the focus when it shows (the Feed's editor, opened by a key).
		autofocus?: boolean;
		// Backspace in an empty box removes the last chip; off where one chip
		// stands for many videos (the Library's tag bar).
		backspaceRemoves?: boolean;
		ontake: (tag: string) => void;
		// A chip's ×, or backspace in an empty box for the last chip.
		onremove: (tag: string) => void;
		onclose: () => void;
	};

	let {
		label,
		chips,
		chipsLabel,
		suggest,
		taken,
		create,
		untagged,
		on = 'page',
		drop = 'down',
		autofocus = false,
		backspaceRemoves = true,
		ontake,
		onremove,
		onclose
	}: Props = $props();

	const id = $props.id();

	const LOOK = {
		page: {
			chip: 'border-line-strong text-accent',
			list: 'border-line bg-surface',
			row: 'text-muted',
			active: 'bg-bg text-fg-strong',
			note: 'text-faint',
			remove: 'text-faint hover:text-fg'
		},
		media: {
			chip: 'border-on-media-muted bg-scrim/60 text-media-accent',
			list: 'border-on-media-muted bg-scrim',
			row: 'text-on-media-muted',
			active: 'bg-on-media/15 text-on-media',
			note: 'text-on-media-muted',
			remove: 'text-on-media-muted hover:text-on-media'
		}
	} as const;

	const DROP = { down: 'top-full mt-1', up: 'bottom-full mb-1' } as const;

	type Row = Suggestion & { kind: 'tag' | 'new' | 'untagged' };
	const ROW_TEXT = {
		tag: (tag: string) => `#${tag}`,
		new: (tag: string) => `create #${tag}`,
		untagged: () => 'untagged'
	} as const;

	let input = $state<HTMLInputElement>();
	// The suggestions show only while the box has the focus: they float over
	// what is around it, and clicking elsewhere uncovers it.
	let open = $state(false);
	let text = $state('');
	let highlighted = $state(0);

	const suggestions = $derived(suggest(text));
	const typed = $derived(tagOf(text));
	const offerNew = $derived(
		create &&
			typed !== null &&
			!taken.includes(typed) &&
			!suggestions.some((suggestion) => suggestion.tag === typed)
	);
	const word = $derived(text.trim().replace(/^#/, '').toLowerCase());
	const rows: Row[] = $derived([
		...(untagged && 'untagged'.startsWith(word)
			? [{ kind: 'untagged' as const, tag: '', note: String(untagged.count), fillsBox: false }]
			: []),
		...suggestions.map((suggestion) => ({ kind: 'tag' as const, ...suggestion })),
		...(offerNew && typed !== null
			? [{ kind: 'new' as const, tag: typed, note: null, fillsBox: false }]
			: [])
	]);
	const active = $derived(Math.min(highlighted, rows.length - 1));
	const invalid = $derived(text.trim() !== '' && typed === null);
	const rowButtons: HTMLButtonElement[] = [];

	// The list scrolls; the highlighted row stays in view as the arrows move.
	$effect(() => {
		rowButtons[active]?.scrollIntoView({ block: 'nearest' });
	});

	// The Feed draws one box beside the video and one over it; only the one
	// on screen takes focus.
	onMount(() => {
		if (autofocus && input?.offsetParent) input.focus();
	});

	// For a page that opens the box by a key while it is already there.
	export function focus() {
		input?.focus();
	}

	// For a send or a `done` while a tag is still typed, not yet taken: takes
	// it, as a field's text goes with a form.
	export function takeTyped() {
		if (!create || typed === null || taken.includes(typed)) return;
		ontake(typed);
		text = '';
	}

	// A row that fills the box is picked like typed text, so the suggestions
	// that come before it show; picked again from the box, it is taken.
	function pick(row: Row) {
		if (row.fillsBox && text !== row.tag) {
			text = row.tag;
		} else {
			if (row.kind === 'untagged') untagged?.onpick();
			else ontake(row.tag);
			text = '';
		}
		highlighted = 0;
		input?.focus();
	}

	function onkeydown(event: KeyboardEvent) {
		const row = rows[active];
		if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
			event.preventDefault();
			const step = event.key === 'ArrowDown' ? 1 : -1;
			highlighted = Math.max(0, Math.min(rows.length - 1, active + step));
		} else if (event.key === 'Enter' && !event.ctrlKey && !event.metaKey) {
			// Not with ctrl or cmd: that enter is the page's (the Add page sends).
			event.preventDefault();
			if (row) pick(row);
		} else if (event.key === 'Tab' && row?.kind === 'tag' && text !== row.tag) {
			event.preventDefault();
			text = row.tag;
		} else if (event.key === 'Backspace' && text === '' && backspaceRemoves) {
			const last = chips.at(-1);
			if (last) onremove(last.tag);
		} else if (event.key === 'Escape') {
			event.preventDefault();
			onclose();
		}
	}
</script>

<!-- Takes the room its row leaves. -->
<div class="relative min-w-0 flex-1">
	<div
		class={['flex min-h-control flex-wrap items-center gap-x-2.5 gap-y-1 px-3 py-1', fieldLook[on]]}
	>
		<label for={id} class="text-accent">tag&gt;</label>
		{#if chips.length > 0}
			<!-- `contents`: the chips flow in the box's row, before the cursor. -->
			<ul aria-label={chipsLabel} class="contents">
				{#each chips as chip (chip.tag)}
					<li class={['inline-flex items-center border pl-2', LOOK[on].chip]}>
						#{chip.tag}
						{#if chip.note}
							<span class={['ml-1.5', LOOK[on].note]}>{chip.note}</span>
						{/if}
						<!-- The mousedown keeps the cursor in the box, as for the rows. -->
						<button
							type="button"
							onmousedown={(event) => event.preventDefault()}
							onclick={() => onremove(chip.tag)}
							aria-label="Remove #{chip.tag}"
							class={['min-h-8 px-2', LOOK[on].remove]}
						>
							×
						</button>
					</li>
				{/each}
			</ul>
		{/if}
		<input
			{id}
			bind:this={input}
			bind:value={text}
			{onkeydown}
			oninput={() => (highlighted = 0)}
			onfocus={() => (open = true)}
			onblur={() => (open = false)}
			aria-label={label}
			autocomplete="off"
			autocapitalize="none"
			spellcheck="false"
			enterkeyhint="done"
			class="min-w-24 flex-1 bg-transparent outline-none"
		/>
	</div>
	{#if open && invalid}
		<p class={['absolute inset-x-0 z-20 border px-3 py-2 text-danger', DROP[drop], LOOK[on].list]}>
			A tag is letters, digits, - and _ only, at most 40.
		</p>
	{:else if open && rows.length > 0}
		<ul
			aria-label="Suggestions"
			class={['absolute inset-x-0 z-20 max-h-72 overflow-y-auto border', DROP[drop], LOOK[on].list]}
		>
			{#each rows as row, index (`${row.kind}:${row.tag}`)}
				<li>
					<!-- Out of the tab order: the box's arrows move through these. The
					     mousedown keeps the focus in the box, which keeps the list open. -->
					<button
						bind:this={rowButtons[index]}
						type="button"
						tabindex="-1"
						onmousedown={(event) => event.preventDefault()}
						onclick={() => pick(row)}
						class={[
							'flex w-full items-baseline gap-2 px-3 py-2 text-left',
							index === active ? LOOK[on].active : LOOK[on].row
						]}
					>
						<span class="min-w-0">{ROW_TEXT[row.kind](row.tag)}</span>
						{#if row.note}
							<span class={['ml-auto shrink-0 text-caption whitespace-nowrap', LOOK[on].note]}>
								{row.note}
							</span>
						{/if}
					</button>
				</li>
			{/each}
		</ul>
	{/if}
</div>
