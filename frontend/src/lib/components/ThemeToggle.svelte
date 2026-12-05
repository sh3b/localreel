<script lang="ts">
	import { onMount } from 'svelte';
	import { textButton } from '#lib/components/buttons.ts';
	import { applyTheme, nextTheme, resolveTheme, THEMES, type ThemeId } from '#lib/theme/themes.ts';

	let theme = $state<ThemeId>(THEMES[0].id);
	const label = $derived(THEMES.find((t) => t.id === theme)?.label ?? theme);

	// static/theme.js has already applied the saved theme; show that one.
	onMount(() => {
		theme = resolveTheme(document.documentElement.dataset.theme ?? null);
	});

	function toggle() {
		theme = nextTheme(theme);
		applyTheme(theme);
	}
</script>

<button
	type="button"
	onclick={toggle}
	class={[textButton, 'shrink-0']}
	aria-label="Switch theme, now {label}"
>
	theme: {label}
</button>
