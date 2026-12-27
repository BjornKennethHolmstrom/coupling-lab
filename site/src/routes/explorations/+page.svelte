<script>
	import { asset, resolve } from '$app/paths';
	import { gh } from '#lib/site.js';
	import { i18n, t } from '#lib/i18n.svelte.js';
	import { explorations } from '#lib/explorations.js';
	import Deeper from '#lib/components/Deeper.svelte';
	import Linked from '#lib/components/Linked.svelte';
	import { findings } from '#lib/findings.js';
	import { themes } from '#lib/themes.js';

	const newest = explorations[0];
	const byVersion = Object.fromEntries(explorations.map((e) => [e.version, e]));
	const placed = themes.flatMap((theme) => theme.versions);
	const lost = explorations.filter((e) => placed.filter((v) => v === e.version).length !== 1);
	if (lost.length || placed.length !== explorations.length)
		throw new Error(`Give each exploration one theme in themes.js: ${lost.map((e) => e.version)}`);
	const groups = themes.map((theme) => ({
		...theme,
		explorations: theme.versions.map((v) => byVersion[v])
	}));
</script>

<h1>{t({ en: 'Explorations', sv: 'Utforskningar' })}</h1>
<p class="lead">
	{t({
		en: 'Each version of the model asks one new question. Here they are by theme. The findings describe simulated societies, so read them as "here is a mechanism worth checking", not as facts about the world.',
		sv: 'Varje version av modellen ställer en ny fråga. Här är de ordnade efter tema. Resultaten beskriver simulerade samhällen, så läs dem som "här är en mekanism värd att pröva", inte som fakta om världen.'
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

<nav
	id="overview"
	class="not-prose mt-8 scroll-mt-4 rounded-lg border border-stone-200 bg-stone-50 p-4"
	aria-label={t({ en: 'Themes', sv: 'Teman' })}
>
	<p class="text-sm font-medium text-stone-900">
		{t({ en: 'Choose a theme', sv: 'Välj ett tema' })}
	</p>
	<div class="mt-2 divide-y divide-stone-200">
		{#each groups as group (group.key)}
			<details class="py-2">
				<summary class="cursor-pointer text-stone-900">
					<span class="font-medium">{t(group.name)}</span>
					<span class="text-sm text-stone-500">({group.explorations.length})</span>
				</summary>
				<ul class="mt-2 space-y-2 pl-4">
					{#each group.explorations as e (e.version)}
						<li>
							<a
								class="text-sm leading-snug text-stone-800 underline decoration-stone-300 underline-offset-2 hover:decoration-stone-800"
								href={`#${e.version}`}
							>
								{t(e.question)}
							</a>
						</li>
					{/each}
				</ul>
			</details>
		{/each}
	</div>
	<p class="mt-3 text-sm text-stone-600">
		{t({ en: 'The newest:', sv: 'Den senaste:' })}
		<a class="text-stone-800 underline" href={`#${newest.version}`}>{t(newest.question)}</a>
	</p>
</nav>

<p class="text-sm text-stone-600">
	{t({
		en: 'The number at each question, such as v0.9, is the version of the model that answered it. Higher numbers are newer and know more. Up to v0.7.1 all numbers in the model were invented. From v0.8 they are fitted to Swedish figures and real trials where we have found any. Within a theme the newer ones usually come first.',
		sv: 'Siffran vid varje fråga, till exempel v0.9, är den version av modellen som svarade på den. Högre siffror är nyare och kan mer. Till och med v0.7.1 var alla siffror i modellen påhittade. Från v0.8 är de anpassade till svenska uppgifter och verkliga försök där vi har hittat några. Inom ett tema kommer de nyare oftast först.'
	})}
</p>

{#each groups as group (group.key)}
	<div id={group.key} class="not-prose mt-16 scroll-mt-4 rounded-lg bg-emerald-50 px-5 py-4">
		<h2 class="text-2xl font-bold text-stone-900">{t(group.name)}</h2>
		<p class="mt-1 leading-relaxed text-stone-700">{t(group.about)}</p>
		{#if findings[group.key]}
			<p class="mt-2 text-sm">
				<a class="text-emerald-900 underline" href={`${resolve('/findings')}#${group.key}`}>
					{t({ en: 'In short: what we think we know', sv: 'I korthet: vad vi tror oss veta' })}
				</a>
			</p>
		{/if}
	</div>
	{#each group.explorations as e, k (e.version)}
		{@render exploration(e, k)}
	{/each}
{/each}

{#snippet exploration(e, k)}
	<section
		id={e.version}
		class={['not-prose scroll-mt-4', k ? 'my-12 border-t border-stone-200 pt-8' : 'mt-8 mb-12']}
	>
		<h3 class="text-xl font-semibold text-stone-900">{t(e.question)}</h3>
		<p class="mt-1 text-xs text-stone-500">
			{e.version}
			<a class="ml-3 hover:text-stone-900" href="#overview">
				{t({ en: '↑ To the themes', sv: '↑ Till temana' })}
			</a>
		</p>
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
{/snippet}
