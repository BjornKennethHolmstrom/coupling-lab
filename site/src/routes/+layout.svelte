<script>
	// Keep the CSS import line that `sv create` put in this file (e.g. './layout.css' or '../app.css').
	import './layout.css';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import { site } from '#lib/site.js';

	let { children } = $props();

	const nav = [
		['/', 'The inquiry'],
		['/explorations', 'Explorations'],
		['/model', 'Model and assumptions'],
		['/journal', 'Research journal'],
		['/collaborate', 'Collaborate']
	];
	const here = (path) => page.url.pathname === resolve(path);
</script>

<svelte:head>
	<title>{site.name}</title>
	<meta name="description" content={site.tagline} />
</svelte:head>

<div class="min-h-screen bg-white text-stone-800">
	<header class="border-b border-stone-200">
		<div class="mx-auto max-w-3xl px-5 py-6">
			<a href={resolve('/')} class="text-lg font-semibold text-stone-900">{site.name}</a>
			<p class="text-sm text-stone-500">{site.tagline}</p>
			<nav class="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm">
				{#each nav as [path, label]}
					<a
						href={resolve(path)}
						class={here(path)
							? 'font-medium text-emerald-800 underline underline-offset-4'
							: 'text-stone-600 hover:text-stone-900'}>{label}</a
					>
				{/each}
			</nav>
		</div>
	</header>

	<main class="prose prose-stone mx-auto max-w-3xl px-5 py-10">
		{@render children()}
	</main>

	<footer class="border-t border-stone-200">
		<div class="mx-auto max-w-3xl px-5 py-6 text-xs text-stone-500">
			An open, evolving inquiry. Simulated results from invented parameters: they show how
			mechanisms behave, not how any real society works.
			<a href={site.repo} class="underline">Source on GitHub</a>.
		</div>
	</footer>
</div>
