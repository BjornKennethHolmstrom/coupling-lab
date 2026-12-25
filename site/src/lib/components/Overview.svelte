<script>
	// A list of everything on a long page: one line each, with a link to its place further down.
	import { t } from '#lib/i18n.svelte.js';
	let { items, first = 10 } = $props(); // items: [{ id, tag, text }], the newest first
</script>

{#snippet lines(some)}
	<ol class="space-y-1">
		{#each some as item (item.id)}
			<li class="flex gap-3">
				<span class="w-14 shrink-0 pt-0.5 text-xs text-stone-500">{item.tag}</span>
				<a
					class="text-sm leading-snug text-stone-800 underline decoration-stone-300 underline-offset-2 hover:decoration-stone-800"
					href={`#${item.id}`}
				>
					{t(item.text)}
				</a>
			</li>
		{/each}
	</ol>
{/snippet}

<nav
	id="overview"
	class="not-prose mt-8 scroll-mt-4 rounded-lg border border-stone-200 bg-stone-50 p-4"
	aria-label={t({ en: 'On this page', sv: 'På den här sidan' })}
>
	<p class="mb-3 text-sm font-medium text-stone-900">
		{t({ en: 'On this page', sv: 'På den här sidan' })}
	</p>
	{@render lines(items.slice(0, first))}
	{#if items.length > first}
		<details class="mt-3">
			<summary class="mb-2 cursor-pointer text-sm font-medium text-stone-600">
				{t({
					en: `${items.length - first} earlier ones`,
					sv: `${items.length - first} tidigare`
				})}
			</summary>
			{@render lines(items.slice(first))}
		</details>
	{/if}
</nav>
