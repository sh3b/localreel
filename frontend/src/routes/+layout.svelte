<script lang="ts">
	import '../app.css';
	import { bar } from '#lib/components/rows.ts';
	import ThemeToggle from '#lib/components/ThemeToggle.svelte';
	import { isTyping } from '#lib/shell/keyboard.ts';
	import { isActive, NAV } from '#lib/shell/nav.ts';
	import { shell } from '#lib/shell/shell.svelte.ts';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();

	function onkeydown(event: KeyboardEvent) {
		if (event.metaKey || event.ctrlKey || event.altKey) return;
		const item = NAV.find((n) => n.key === event.key);
		if (!item) return;
		// The Add page opens with the cursor in its link box. While the box is
		// empty a digit can't be the start of a link, so it still switches pages.
		const field = event.target;
		const emptyBox = field instanceof HTMLTextAreaElement && field.value === '';
		if (isTyping(event) && !emptyBox) return;
		event.preventDefault();
		void goto(resolve(item.href));
	}
</script>

<svelte:window {onkeydown} />

<div class="flex h-dvh flex-col bg-bg text-fg">
	<header class={[bar, 'flex border-b']}>
		<a href={resolve('/')} class="text-ui font-bold text-accent">localreel</a>
		<nav aria-label="Main" class="ml-3 hidden h-full items-stretch gap-6 md:flex">
			{#each NAV as item (item.href)}
				{@const active = isActive(item.href, page.url.pathname)}
				<a
					href={resolve(item.href)}
					aria-current={active ? 'page' : undefined}
					class={[
						'flex items-center border-b-2',
						active ? 'border-accent text-fg-strong' : 'border-transparent text-faint hover:text-fg'
					]}
				>
					<kbd class="mr-1.5 text-faint">{item.key}</kbd>{item.label}
				</a>
			{/each}
		</nav>
		<p class="ml-auto truncate text-faint">{shell.status}</p>
		<ThemeToggle />
	</header>

	<main class="min-h-0 flex-1">
		{@render children()}
	</main>

	{#if shell.hints.length > 0}
		<footer
			class={[bar, 'hidden border-t text-faint md:keyboard:flex']}
			aria-label="Keyboard shortcuts"
		>
			<!-- Wider apart than the bar's items: each hint is two words. -->
			<div class="flex gap-6">
				{#each shell.hints as hint (hint.keys)}
					<span><kbd class="font-ui font-bold text-fg">{hint.keys}</kbd> {hint.action}</span>
				{/each}
			</div>
		</footer>
	{/if}

	<nav aria-label="Main" class="grid h-tabs shrink-0 grid-cols-3 border-t border-line md:hidden">
		{#each NAV as item (item.href)}
			{@const active = isActive(item.href, page.url.pathname)}
			<a
				href={resolve(item.href)}
				aria-current={active ? 'page' : undefined}
				class={[
					'flex items-center justify-center border-b-2 text-ui',
					active ? 'border-accent text-accent' : 'border-transparent text-faint'
				]}
			>
				{item.label}
			</a>
		{/each}
	</nav>
</div>
