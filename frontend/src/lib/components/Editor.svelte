<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { ClassValue } from 'svelte/elements';

	// A place where something is edited: the Feed's tag editor, the Library's
	// tag filter and tag bar. A click in it (a chip's x, a button) keeps the
	// cursor in its box, as the suggestion rows do. Leaving it ends the editing
	// (`onleave`), as leaving any field does: a click elsewhere or tab, not a
	// switch to another app.
	type Props = { label: string; class?: ClassValue; onleave?: () => void; children: Snippet };

	let { label, class: extra, onleave, children }: Props = $props();

	function leave(event: FocusEvent & { currentTarget: HTMLElement }) {
		const to = event.relatedTarget;
		if (to instanceof Node && event.currentTarget.contains(to)) return;
		if (document.hasFocus()) onleave?.();
	}

	function keepCursor(event: MouseEvent) {
		if (!(event.target instanceof HTMLInputElement)) event.preventDefault();
	}
</script>

<!-- keepCursor acts for the mouse only; the keys need no counterpart. -->
<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<section aria-label={label} class={extra} onfocusout={leave} onmousedown={keepCursor}>
	{@render children()}
</section>
