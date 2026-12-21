<script>
	import { asset } from '$app/paths';
	import { gh } from '#lib/site.js';
	import { explorations } from '#lib/explorations.js';
	import Deeper from '#lib/components/Deeper.svelte';
</script>

<h1>Explorations</h1>
<p class="lead">
	Each version of the model asks one new question. Newest first. The findings describe the
	simulated societies, built from invented numbers, so read them as "here is a mechanism worth
	checking", not as facts about the world.
</p>

{#each explorations as e}
	<section class="not-prose my-12 border-t border-stone-200 pt-8">
		<p class="text-xs font-medium uppercase tracking-wide text-emerald-800">{e.version}</p>
		<h2 class="mt-1 text-xl font-semibold text-stone-900">{e.question}</h2>
		<p class="mt-3 leading-relaxed text-stone-700">{e.finding}</p>

		<Deeper label="Numbers, figure and code">
			<ul class="list-disc space-y-1 pl-5">
				{#each e.details as d}
					<li>{d}</li>
				{/each}
			</ul>
			{#if e.figure}
				<img
					src={asset(`/figures/${e.figure}`)}
					alt={`Figure for ${e.version}: ${e.question}`}
					class="mt-4 w-full rounded border border-stone-200 bg-white"
					loading="lazy"
				/>
			{/if}
			<p class="mt-3">
				<a class="underline" href={gh(e.code)}>Model code</a>
				{#if e.results}
					· <a class="underline" href={gh(e.results)}>All result tables</a>
				{/if}
			</p>
		</Deeper>
	</section>
{/each}
