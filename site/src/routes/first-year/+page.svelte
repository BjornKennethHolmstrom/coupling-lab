<script>
	import { asset, resolve } from '$app/paths';
	import { gh, site } from '#lib/site.js';
	import { t } from '#lib/i18n.svelte.js';
	import { before, cases, choices, during } from '#lib/first-year.js';
	import Deeper from '#lib/components/Deeper.svelte';
	import TooLate from '#lib/components/TooLate.svelte';

	let chosen = $state({});

	const title = { en: 'The first hard year', sv: 'Det första svåra året' };
	const suggest = $derived(
		`${site.repo}/issues/new?title=${encodeURIComponent(t({ en: 'A reform to look at: ', sv: 'En reform att titta på: ' }))}&body=${encodeURIComponent(
			t({
				en: 'Which reform, where and when?\n\nWhat could be seen in the first two years?\n\nHow did it turn out?\n\nSources:\n',
				sv: 'Vilken reform, var och när?\n\nVad kunde man se de två första åren?\n\nHur gick det?\n\nKällor:\n'
			})
		)}`
	);
</script>

<svelte:head>
	<title>{t(title)} · {site.name}</title>
	<meta property="og:title" content="The first hard year of a reform" />
	<meta
		property="og:description"
		content="A reform that will work and one that will fail can look the same in their first year. Six questions to ask, and five real reforms to judge."
	/>
	<meta property="og:type" content="article" />
	<meta property="og:url" content={`${site.url}/first-year`} />
	<meta property="og:image" content={`${site.url}/images/first-year-card.png`} />
	<meta name="twitter:card" content="summary_large_image" />
</svelte:head>

<h1>{t(title)}</h1>
<p class="lead">
	{t({
		en: 'A reform that will work and a reform that will fail can look the same in their first year. Both are expensive, untidy and disliked. If we stop too early we lose the good ones. If we wait until we are sure, it may be too late for the others.',
		sv: 'En reform som kommer att fungera och en som kommer att misslyckas kan se likadana ut under det första året. Båda är dyra, röriga och illa omtyckta. Slutar vi för tidigt förlorar vi de bra. Väntar vi tills vi är säkra kan det vara för sent för de andra.'
	})}
</p>
<p>
	{t({
		en: 'Nobody we know of has a sure way to tell them apart in time, and neither do we. But there are questions that make the choice less blind. This page is for anyone who starts, judges or lives through a reform, whatever politics lies behind it.',
		sv: 'Ingen vi känner till har ett säkert sätt att skilja dem åt i tid, och det har inte vi heller. Men det finns frågor som gör valet mindre blint. Den här sidan är för alla som startar, bedömer eller lever genom en reform, vilken politik som än ligger bakom.'
	})}
</p>

<h2>{t({ en: 'The trouble with being sure', sv: 'Det svåra med att vara säker' })}</h2>
<div class="not-prose">
	<TooLate />
	<p class="mt-1 text-xs text-stone-500">
		{t({
			en: 'Simulated societies where a reform is failing. Green: how often the sign “how many people are secure” picks out the failing reform when it is compared with one that works, times in 100 (50 is a coin toss). Brown: how many of 100 failing societies recover if the reform is undone that year.',
			sv: 'Simulerade samhällen där en reform håller på att misslyckas. Grönt: hur ofta tecknet ”hur många som är trygga” pekar ut den misslyckade reformen när den jämförs med en som fungerar, gånger av 100 (50 är som att singla slant). Brunt: hur många av 100 sådana samhällen som återhämtar sig om reformen görs ogjord det året.'
		})}
	</p>
</div>
<p>
	{t({
		en: 'How people actually have it is the sign that matters most. In our simulations it was also slow to speak. When it was clear, almost half of the failing societies could no longer be saved by turning back. Some signs came earlier, such as prices running away. But a government that used the best of them after two years still missed more than half of the failures, and undid one good reform in eight.',
		sv: 'Hur människor faktiskt har det är det tecken som betyder mest. I våra simuleringar var det också långsamt att tala. När det var tydligt gick nästan hälften av de samhällen som höll på att misslyckas inte längre att rädda genom att vända om. Några tecken kom tidigare, som priser som skenade. Men en regering som använde det bästa av dem efter två år missade ändå mer än hälften av misslyckandena och rev upp en av åtta bra reformer.'
	})}
</p>

{#snippet questions(list, start)}
	<ol class="not-prose space-y-5" {start}>
		{#each list as q, i (q.ask.en)}
			<li class="flex gap-4">
				<span
					class="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-emerald-800 text-sm font-medium text-white"
					aria-hidden="true"
				>
					{start + i}
				</span>
				<div>
					<p class="text-lg leading-snug font-semibold text-stone-900">{t(q.ask)}</p>
					<p class="mt-1 leading-relaxed text-stone-700">{t(q.why)}</p>
					<p class="mt-1 text-xs text-stone-500">
						{t({ en: 'Rests on', sv: 'Vilar på' })}
						{t(q.rests)}.
					</p>
				</div>
			</li>
		{/each}
	</ol>
{/snippet}

<h2>{t({ en: 'Before it starts', sv: 'Innan den börjar' })}</h2>
{@render questions(before, 1)}

<h2>{t({ en: 'In the first hard year', sv: 'Under det första svåra året' })}</h2>
{@render questions(during, 4)}

<h2>{t({ en: 'What would you have done?', sv: 'Vad skulle du ha gjort?' })}</h2>
<p>
	{t({
		en: 'Five real reforms, as they looked early on. Choose first, then see what happened. There are no points: some of these are still argued about.',
		sv: 'Fem verkliga reformer, som de såg ut tidigt. Välj först och se sedan vad som hände. Det finns inga poäng: om några av dem tvistar man fortfarande.'
	})}
</p>
<div class="not-prose space-y-4">
	{#each cases as c, i (c.name.en)}
		<section class="rounded-lg border border-stone-200 p-4">
			<p class="leading-relaxed text-stone-900">{t(c.seen)}</p>
			<p class="mt-3 text-sm text-stone-500">
				{t({ en: 'What would you do?', sv: 'Vad skulle du göra?' })}
			</p>
			<div class="mt-2 flex flex-wrap gap-2">
				{#each choices as choice (choice.key)}
					<button
						type="button"
						aria-pressed={chosen[i] === choice.key}
						onclick={() => (chosen[i] = choice.key)}
						class={[
							'rounded-full border px-3 py-2 text-sm',
							chosen[i] === choice.key
								? 'border-emerald-800 bg-emerald-800 text-white'
								: 'border-stone-300 text-stone-700 hover:border-stone-500'
						]}
					>
						{t(choice.name)}
					</button>
				{/each}
			</div>
			<div aria-live="polite">
				{#if chosen[i]}
					<p class="mt-4 leading-relaxed text-stone-700">
						<strong class="text-stone-900">{t(c.name)}.</strong>
						{t(c.then)}
					</p>
					<p class="mt-2 text-xs text-stone-500">
						{t({ en: 'Sources:', sv: 'Källor:' })}
						{#each c.sources as [address, words], k (address)}{k ? ', ' : ' '}<a
								class="underline"
								href={address}
							>
								{t(words)}
							</a>{/each}.
					</p>
				{/if}
			</div>
		</section>
	{/each}
</div>

<h2>{t({ en: 'How sure is this?', sv: 'Hur säkert är det här?' })}</h2>
<p>
	{t({
		en: 'Not very. It is a set of questions, not a finding. It comes from simulated societies, where almost all politics is missing, and from seventeen real reforms that we chose and judged ourselves, knowing roughly how most of them had ended. For six of them we could not tell what the first two years had shown.',
		sv: 'Inte särskilt. Det är en uppsättning frågor, inte ett resultat. Den kommer från simulerade samhällen, där nästan all politik saknas, och från sjutton verkliga reformer som vi själva valde och bedömde, och där vi ungefär visste hur de flesta hade slutat. För sex av dem gick det inte att säga vad de två första åren hade visat.'
	})}
</p>
<Deeper label={t({ en: 'Where it all comes from', sv: 'Var allt kommer ifrån' })}>
	<ul class="list-disc space-y-1 pl-5">
		<li>
			<a class="underline" href={`${resolve('/explorations')}#v0.11.3`}>
				{t({
					en: 'A rough start or a real failure?',
					sv: 'En svår början eller ett misslyckande?'
				})}
			</a>
			(v0.11.3)
		</li>
		<li>
			<a class="underline" href={`${resolve('/explorations')}#v0.11.2`}>
				{t({ en: 'From one system to another', sv: 'Från ett system till ett annat' })}
			</a>
			(v0.11.2)
		</li>
		<li>
			<a class="underline" href={gh('model/real_reforms.py')}>
				{t({
					en: 'All seventeen reforms, with sources and how we judged them',
					sv: 'Alla sjutton reformer, med källor och hur vi bedömde dem'
				})}
			</a>
			{t({ en: '', sv: '(på engelska)' })}
		</li>
	</ul>
</Deeper>

<h2>{t({ en: 'Help us be wrong', sv: 'Hjälp oss att ha fel' })}</h2>
<p>
	{t({
		en: 'Do you know a reform that does not fit? One where something was being used up and it still ended well, or where the trouble was only new and it never passed? Those are worth the most to us.',
		sv: 'Känner du till en reform som inte passar in? En där något höll på att ta slut och det ändå gick bra, eller där svårigheterna bara var nya och ändå aldrig gick över? De är värda mest för oss.'
	})}
	<a href={suggest}>{t({ en: 'Tell us about it', sv: 'Berätta om den' })}</a>
	{t({ en: '(on GitHub).', sv: '(på GitHub).' })}
</p>
