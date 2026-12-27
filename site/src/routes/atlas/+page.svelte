<script>
	import { asset, resolve } from '$app/paths';
	import { gh, site } from '#lib/site.js';
	import { i18n, t } from '#lib/i18n.svelte.js';
	import { setbacks, troubles, entries, next } from '#lib/atlas.js';
	import results from '#lib/atlas-results.json';
	import Deeper from '#lib/components/Deeper.svelte';
	import Zoomable from '#lib/components/Zoomable.svelte';

	let chosen = $state(setbacks[0]);

	const most = Object.fromEntries(
		troubles.map(({ key }) => [
			key,
			Math.max(...Object.values(results).flatMap((s) => Object.values(s).map((x) => x[key][0])))
		])
	);
	const shade = (value, key) =>
		`background-color: rgb(217 119 6 / ${(0.6 * Math.max(0, value / most[key])).toFixed(2)})`;
	const number = (value) =>
		value.toLocaleString(i18n.lang === 'sv' ? 'sv-SE' : 'en-GB', {
			minimumFractionDigits: value === 0 ? 0 : 1
		});
	const whole = (value) =>
		(Math.abs(value) >= 10 ? Math.round(value) : value)
			.toLocaleString(i18n.lang === 'sv' ? 'sv-SE' : 'en-GB')
			.replace('-', '−');
	const between = (low, high) => `${whole(low)}…${whole(high)}`;
</script>

<h1>Structural Systems Atlas</h1>
<p class="lead">
	{t({
		en: 'The same setback can stay small in one society and spread through a whole life in another. This atlas will show how different rules pass hardship on, or stop it. Here is its first page: nine sets of rules, tried on the same people with the same bad luck.',
		sv: 'Samma motgång kan stanna vid något litet i ett samhälle och sprida sig genom ett helt liv i ett annat. Den här atlasen ska visa hur olika regler för svårigheter vidare, eller stoppar dem. Här är dess första sida: nio uppsättningar regler, prövade på samma människor med samma otur.'
	})}
</p>

<h2>{t({ en: 'What happens when…', sv: 'Vad händer när…' })}</h2>
<div class="not-prose">
	<div class="flex flex-wrap gap-2">
		{#each setbacks as s (s.key)}
			<button
				type="button"
				aria-pressed={chosen.key === s.key}
				onclick={() => (chosen = s)}
				class={[
					'rounded-full border px-3 py-1.5 text-sm',
					chosen.key === s.key
						? 'border-emerald-800 bg-emerald-800 text-white'
						: 'border-stone-300 text-stone-700 hover:border-stone-500'
				]}
			>
				{t(s.name)}
			</button>
		{/each}
	</div>
	<p class="mt-4 leading-relaxed text-stone-700" aria-live="polite">{t(chosen.reading)}</p>

	<table class="mt-4 w-full table-fixed border-collapse text-sm">
		<thead>
			<tr class="align-bottom text-xs text-stone-600">
				<th class="w-[34%] py-2 text-left font-medium">{t({ en: 'Rules', sv: 'Regler' })}</th>
				{#each troubles as tr (tr.key)}
					<th class="py-2 text-center font-medium">{t(tr.name)}</th>
				{/each}
			</tr>
		</thead>
		<tbody>
			{#each entries as e (e.key)}
				<tr class="border-t border-white">
					<th class="py-1 pr-2 text-left font-normal text-stone-800">
						<a href={`#${e.key.replaceAll(' ', '-')}`} class="hover:underline">{t(e.name)}</a>
					</th>
					{#each troubles as tr (tr.key)}
						{@const [value, low, high] = results[chosen.key][e.key][tr.key]}
						<td
							class="border-l border-white px-1 py-2 text-center tabular-nums"
							style={shade(value, tr.key)}
						>
							{number(value)}
							{#if low !== high}
								<span class="block text-[0.65rem] leading-tight text-stone-600">
									{between(low, high)}
								</span>
							{/if}
						</td>
					{/each}
				</tr>
			{/each}
		</tbody>
	</table>
	<p class="mt-2 text-xs text-stone-500">
		{t({
			en: 'Extra months of trouble during the three years after the setback, per person hit. Not secure means that basic needs, the rent or the home are not safe. Income is counted in months of basic need. The small numbers show between what nine of ten versions of the model lie. Darker is worse, and a minus means less than without the setback: someone without a job has shorter days.',
			sv: 'Extra månader av svårigheter under de tre åren efter motgången, per drabbad person. Otrygg betyder att grundbehoven, hyran eller hemmet inte är säkrade. Inkomst räknas i månader av grundbehov. De små siffrorna visar mellan vilka värden nio av tio varianter av modellen ligger. Mörkare är värre, och minus betyder mindre än utan motgången: den som saknar jobb har kortare dagar.'
		})}
	</p>
</div>

<Deeper label={t({ en: 'How sure is this?', sv: 'Hur säkert är det här?' })}>
	<ul class="list-disc space-y-1 pl-5">
		<li>
			{t({
				en: 'The large numbers are medians over 200 versions of the model, all of which fit Sweden and the real trials we know of, and the small ones show how much the versions differ. That is only the uncertainty in our numbers. If our ideas of how people behave are wrong, the truth can lie outside them.',
				sv: 'De stora siffrorna är medianer från 200 varianter av modellen, som alla stämmer med Sverige och de verkliga försök vi känner till, och de små visar hur mycket varianterna skiljer sig åt. Det är bara osäkerheten i våra siffror. Om våra idéer om hur människor beter sig är fel kan sanningen ligga utanför dem.'
			})}
		</li>
		<li>
			{t({
				en: 'The differences named in the text hold in at least 95% of the versions, except that a basic income does not help those who lose their home (78%).',
				sv: 'Skillnaderna som nämns i texten håller i minst 95 % av varianterna, utom att en basinkomst inte hjälper dem som förlorar hemmet (78 %).'
			})}
		</li>
		<li>
			{t({
				en: 'The table shows what a new setback does. It does not show how many already have a hard time, or what each society costs. Those figures are in the result tables.',
				sv: 'Tabellen visar vad en ny motgång gör. Den visar inte hur många som redan har det svårt, eller vad varje samhälle kostar. De siffrorna finns i resultattabellerna.'
			})}
		</li>
	</ul>
	<div class="mt-4">
		<Zoomable
			src={asset('figures/v0.9.3/v093_atlas.png')}
			alt={t({
				en: 'Four tables with nine societies and five setbacks: months without basic security, months ill, income lost and months of too long days.',
				sv: 'Fyra tabeller med nio samhällen och fem motgångar: månader utan grundtrygghet, månader som sjuk, förlorad inkomst och månader med för långa dagar. Texten är på engelska.'
			})}
			class="rounded border border-stone-200 bg-white"
		/>
	</div>
	<p class="mt-3">
		<a class="underline" href={gh('model/atlas.py')}>{t({ en: 'Model code', sv: 'Modellkod' })}</a>
		·
		<a class="underline" href={gh('results/v0.9.3/v093_atlas_results.txt')}>
			{t({ en: 'All result tables', sv: 'Alla resultattabeller' })}
		</a>
	</p>
</Deeper>

<h2>{t({ en: 'The nine entries', sv: 'De nio uppslagen' })}</h2>
<p>
	{t({
		en: 'Every entry says what the rules are, what it rests on, and one thing that could show us to be wrong.',
		sv: 'Varje uppslag säger vilka reglerna är, vad det vilar på, och en sak som skulle kunna visa att vi har fel.'
	})}
</p>
<div class="not-prose grid gap-4 sm:grid-cols-2">
	{#each entries as e (e.key)}
		<section
			id={e.key.replaceAll(' ', '-')}
			class="scroll-mt-4 rounded-lg border border-stone-200 p-4 text-sm text-stone-700"
		>
			<h3 class="text-base font-semibold text-stone-900">{t(e.name)}</h3>
			<p class="mt-1">{t(e.what)}</p>
			<p class="mt-3">
				<span class="font-medium text-stone-900">{t({ en: 'Rests on:', sv: 'Vilar på:' })}</span>
				{t(e.basis)}
			</p>
			<p class="mt-2">
				<span class="font-medium text-stone-900">
					{t({ en: 'If we are right:', sv: 'Om vi har rätt:' })}
				</span>
				{t(e.prediction)}
			</p>
			<p class="mt-3">
				<a class="text-emerald-800 underline" href={`${resolve('/explorations')}#${e.version}`}>
					{t({ en: 'The exploration behind it', sv: 'Utforskningen bakom' })} ({e.version})
				</a>
			</p>
		</section>
	{/each}
</div>

<h2>{t({ en: 'Next', sv: 'Härnäst' })}</h2>
<ul>
	{#each next as n (n.en)}
		<li>{t(n)}</li>
	{/each}
</ul>

<h2>{t({ en: 'Further away', sv: 'Längre fram' })}</h2>
<p>
	{t({
		en: 'An atlas should also hold what has been and what people dream of: the English Poor Laws, company towns, the post-war welfare states, citizens’ assemblies, community land trusts, a shorter working week. Not everything can be simulated. So each entry will carry one of three labels: modelled, when it has been tried in the model, like the nine above; mapped, when we describe the connections from research and history; or wished for, when it is a proposal nobody has tested.',
		sv: 'En atlas borde också rymma det som har varit och det människor drömmer om: de engelska fattiglagarna, brukssamhällen, efterkrigstidens välfärdsstater, medborgarråd, gemensamt ägd mark, kortare arbetsvecka. Allt går inte att simulera. Därför ska varje uppslag ha en av tre etiketter: modellerat, när det har prövats i modellen, som de nio ovan; kartlagt, när vi beskriver sambanden utifrån forskning och historia; eller önskat, när det är ett förslag som ingen har prövat.'
	})}
</p>
<p>
	{t({
		en: 'Which society should we look at next?',
		sv: 'Vilket samhälle borde vi titta på härnäst?'
	})}
	<a href={`${site.repo}/issues`}>{t({ en: 'Suggest one', sv: 'Föreslå ett' })}</a>.
</p>
