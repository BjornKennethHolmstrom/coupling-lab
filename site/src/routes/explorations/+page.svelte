<script>
	import { asset, resolve } from '$app/paths';
	import { gh } from '#lib/site.js';
	import { i18n, t } from '#lib/i18n.svelte.js';
	import { explorations } from '#lib/explorations.js';
	import Deeper from '#lib/components/Deeper.svelte';
	import Linked from '#lib/components/Linked.svelte';
	import Overview from '#lib/components/Overview.svelte';

	const items = explorations.map((e) => ({ id: e.version, tag: e.version, text: e.question }));
</script>

<h1>{t({ en: 'Explorations', sv: 'Utforskningar' })}</h1>
<p class="lead">
	{t({
		en: 'Each version of the model asks one new question. Newest first. The findings describe simulated societies, so read them as "here is a mechanism worth checking", not as facts about the world. Until v0.7.1 all numbers were invented. Since v0.8 they are fitted to Swedish figures and real trials where we have found any.',
		sv: 'Varje version av modellen ställer en ny fråga. Senaste först. Resultaten beskriver simulerade samhällen, så läs dem som "här är en mekanism värd att pröva", inte som fakta om världen. Till och med v0.7.1 var alla siffror påhittade. Sedan v0.8 är de anpassade till svenska uppgifter och verkliga försök där vi har hittat några.'
	})}
</p>
<p>
	{t({
		en: 'If you would rather have the short version, read ',
		sv: 'Den som hellre vill ha den korta versionen kan läsa '
	})}<a href={resolve('/findings')}>
		{t({ en: 'what we think we know', sv: 'vad vi tror oss veta' })}
	</a>. {t({ en: 'For use outside the lab: ', sv: 'Att använda utanför labbet: ' })}<a
		href={resolve('/first-year')}
	>
		{t({
			en: 'six questions for the first hard year of a reform',
			sv: 'sex frågor för en reforms första svåra år'
		})}
	</a>.
</p>

<Overview {items} />

{#each explorations as e}
	<section id={e.version} class="not-prose my-12 scroll-mt-4 border-t border-stone-200 pt-8">
		<p class="text-xs font-medium tracking-wide text-emerald-800 uppercase">
			{e.version}
			<a class="ml-3 text-stone-500 normal-case hover:text-stone-900" href="#overview">
				{t({ en: '↑ To the list', sv: '↑ Till listan' })}
			</a>
		</p>
		<h2 class="mt-1 text-xl font-semibold text-stone-900">{t(e.question)}</h2>
		<p class="mt-3 leading-relaxed text-stone-700"><Linked text={t(e.finding)} /></p>

		<Deeper label={t({ en: 'Numbers, figure and code', sv: 'Siffror, figur och kod' })}>
			<ul class="list-disc space-y-1 pl-5">
				{#each t(e.details) as d}
					<li><Linked text={d} /></li>
				{/each}
			</ul>
			{#if e.figure}
				<img
					src={asset(`figures/${e.figure}`)}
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
					· <a class="underline" href={gh(e.results)}>
						{t({ en: 'All result tables', sv: 'Alla resultattabeller' })}
					</a>
				{/if}
			</p>
		</Deeper>
	</section>
{/each}
