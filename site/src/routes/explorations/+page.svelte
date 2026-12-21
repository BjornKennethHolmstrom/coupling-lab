<script>
	import { asset } from '$app/paths';
	import { gh } from '#lib/site.js';
	import { i18n, t } from '#lib/i18n.svelte.js';
	import { explorations } from '#lib/explorations.js';
	import Deeper from '#lib/components/Deeper.svelte';
</script>

<h1>{t({ en: 'Explorations', sv: 'Utforskningar' })}</h1>
<p class="lead">
	{t({
		en: 'Each version of the model asks one new question. Newest first. The findings describe the simulated societies, built from invented numbers, so read them as "here is a mechanism worth checking", not as facts about the world.',
		sv: 'Varje version av modellen ställer en ny fråga. Senaste först. Resultaten beskriver de simulerade samhällena, byggda på påhittade siffror, så läs dem som "här är en mekanism värd att pröva", inte som fakta om världen.'
	})}
</p>

{#each explorations as e}
	<section class="not-prose my-12 border-t border-stone-200 pt-8">
		<p class="text-xs font-medium uppercase tracking-wide text-emerald-800">{e.version}</p>
		<h2 class="mt-1 text-xl font-semibold text-stone-900">{t(e.question)}</h2>
		<p class="mt-3 leading-relaxed text-stone-700">{t(e.finding)}</p>

		<Deeper label={t({ en: 'Numbers, figure and code', sv: 'Siffror, figur och kod' })}>
			<ul class="list-disc space-y-1 pl-5">
				{#each t(e.details) as d}
					<li>{d}</li>
				{/each}
			</ul>
			{#if e.figure}
				<img
					src={asset(`/figures/${e.figure}`)}
					alt={`${e.version}: ${t(e.question)}`}
					class="mt-4 w-full rounded border border-stone-200 bg-white"
					loading="lazy"
				/>
				{#if i18n.lang === 'sv'}
					<p class="mt-1 text-xs text-stone-500">Figurernas text är på engelska.</p>
				{/if}
			{/if}
			<p class="mt-3">
				<a class="underline" href={gh(e.code)}>{t({ en: 'Model code', sv: 'Modellkod' })}</a>
				{#if e.results}
					· <a class="underline" href={gh(e.results)}
						>{t({ en: 'All result tables', sv: 'Alla resultattabeller' })}</a
					>
				{/if}
			</p>
		</Deeper>
	</section>
{/each}
