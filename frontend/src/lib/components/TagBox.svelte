<script lang="ts">
	import { onMount, type Snippet } from 'svelte';
	import { tagOf, type Suggestion } from '#lib/tags/tags.ts';

	// A box to type a tag in, with suggestions floating by it: arrows move, tab
	// completes, enter takes the highlighted row. `create` also offers a new
	// tag (the editor), not only the suggested ones (a filter).
	type Props = {
		label: string;
		suggest: (typed: string) => Suggestion[];
		taken: string[];
		create: boolean;
		on?: 'page' | 'media';
		// The suggestions float over the page, so the layout never moves while
		// typing; `up` where there is no room below the box.
		drop?: 'down' | 'up';
		ontake: (tag: string) => void;
		// Backspace in an empty box.
		onbackspace: () => void;
		onclose: () => void;
		// Shown in the box before the cursor: the tags already chosen, so the
		// floating suggestions never cover them.
		children?: Snippet;
	};

	let {
		label,
		suggest,
		taken,
		create,
		on = 'page',
		drop = 'down',
		ontake,
		onbackspace,
		onclose,
		children
	}: Props = $props();

	const id = $props.id();

	const LOOK = {
		page: {
			box: 'border-line-strong bg-surface focus-within:border-accent',
			list: 'border-line bg-surface',
			row: 'text-muted',
			active: 'bg-bg text-fg-strong',
			note: 'text-faint'
		},
		media: {
			box: 'border-on-media-muted bg-scrim/70 focus-within:border-media-accent',
			list: 'border-on-media-muted bg-scrim',
			row: 'text-on-media-muted',
			active: 'bg-on-media/15 text-on-media',
			note: 'text-on-media-muted'
		}
	} as const;

	const DROP = { down: 'top-full mt-1', up: 'bottom-full mb-1' } as const;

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
	const rows = $derived([
		...suggestions.map((suggestion) => ({ ...suggestion, isNew: false })),
		...(offerNew && typed !== null
			? [{ tag: typed, note: null, fillsBox: false, isNew: true }]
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
		if (input?.offsetParent) input.focus();
	});

	// For a page that opens the box by a key while it is already there.
	export function focus() {
		input?.focus();
	}

	// A row that fills the box is picked like typed text, so the suggestions
	// that come before it show; picked again from the box, it is taken.
	function pick(row: (typeof rows)[number]) {
		if (row.fillsBox && text !== row.tag) {
			text = row.tag;
		} else {
			ontake(row.tag);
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
		} else if (event.key === 'Enter') {
			event.preventDefault();
			if (row) pick(row);
		} else if (event.key === 'Tab' && row && !row.isNew && text !== row.tag) {
			event.preventDefault();
			text = row.tag;
		} else if (event.key === 'Backspace' && text === '') {
			onbackspace();
		} else if (event.key === 'Escape') {
			event.preventDefault();
			onclose();
		}
	}
</script>

<div class="relative">
	<div
		class={[
			'flex min-h-control flex-wrap items-center gap-x-2.5 gap-y-1.5 border px-3 py-1.5',
			LOOK[on].box
		]}
	>
		<label for={id} class="text-accent">tag&gt;</label>
		{@render children?.()}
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
			{#each rows as row, index (row.tag)}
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
						<span class="min-w-0">{row.isNew ? `create #${row.tag}` : `#${row.tag}`}</span>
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
