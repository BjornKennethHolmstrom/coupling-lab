<script>
	// A header link that opens a short list of pages. It also works before the scripts have loaded.
	import { afterNavigate } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { t } from '#lib/i18n.svelte.js';

	let { label, items, here } = $props();
	let open = $state(false);
	let menu;

	afterNavigate(() => (open = false));
</script>

<svelte:window
	onclick={(event) => {
		if (!menu.contains(event.target)) open = false;
	}}
	onkeydown={(event) => {
		if (event.key !== 'Escape' || !open) return;
		open = false;
		menu.querySelector('summary').focus();
	}}
/>

<details class="relative" bind:this={menu} bind:open>
	<summary
		class={[
			'cursor-pointer list-none [&::-webkit-details-marker]:hidden',
			items.some(([path]) => here(path))
				? 'font-medium text-emerald-800 underline underline-offset-4'
				: 'text-stone-600 hover:text-stone-900'
		]}
	>
		{t(label)}<span class="ml-1 inline-block text-xs" aria-hidden="true">▾</span>
	</summary>
	<ul
		class="absolute left-0 z-10 mt-2 w-max rounded-lg border border-stone-200 bg-white py-1 shadow-lg"
	>
		{#each items as [path, words] (path)}
			<li>
				<a
					href={resolve(path)}
					aria-current={here(path) ? 'page' : undefined}
					onclick={() => (open = false)}
					class={[
						'block px-4 py-2 hover:bg-stone-50',
						here(path) ? 'font-medium text-emerald-800' : 'text-stone-700'
					]}
				>
					{t(words)}
				</a>
			</li>
		{/each}
	</ul>
</details>
