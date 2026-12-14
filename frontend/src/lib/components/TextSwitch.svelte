<script lang="ts" generics="T extends string">
	import { textButton } from '#lib/components/buttons.ts';

	// A choice of one in a bar: the order shown, Shorts or Videos.
	type Props = {
		label: string;
		options: Array<{ value: T; label: string }>;
		value: T;
		onchange: (value: T) => void;
	};

	let { label, options, value, onchange }: Props = $props();

	const index = $derived(options.findIndex((option) => option.value === value));
	const next = $derived(options[(index + 1) % options.length]);
</script>

<div role="group" aria-label={label} class="hidden gap-1 md:flex">
	{#each options as option (option.value)}
		{@const active = option.value === value}
		<button
			type="button"
			aria-pressed={active}
			onclick={() => {
				if (!active) onchange(option.value);
			}}
			class={[textButton, 'px-2']}
		>
			{option.label}
		</button>
	{/each}
</div>
<!-- On a phone the bar has no room for every choice: it shows the current
     one, and a tap moves to the next. -->
<button
	type="button"
	data-current
	aria-label="{label}: {options[index].label}, tap for {next.label}"
	onclick={() => onchange(next.value)}
	class={[textButton, 'px-2 md:hidden']}
>
	{options[index].label}
</button>
