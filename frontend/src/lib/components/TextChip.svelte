<script lang="ts">
	import { textButton } from '#lib/components/buttons.ts';

	// A chosen value as text in a bar (the list's filters: `by: jawed`,
	// `tag: cooking`, `untagged`), with an x that removes it. While it is
	// edited, a chosen tag is one of TagBox's chips instead.
	type Props = { label?: string; value: string; removeLabel: string; onremove: () => void };

	let { label, value, removeLabel, onremove }: Props = $props();
</script>

<span class="flex min-w-0 items-center gap-1">
	{#if label}
		<span class="text-faint">{label}</span>
	{/if}
	<span class="truncate text-accent">{value}</span>
	<button
		type="button"
		onclick={onremove}
		aria-label={removeLabel}
		title={removeLabel}
		class={[textButton, 'px-2']}
	>
		×
	</button>
</span>
