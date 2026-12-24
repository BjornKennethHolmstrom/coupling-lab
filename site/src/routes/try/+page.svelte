<script>
	import { onDestroy, onMount } from 'svelte';
	import { asset, resolve } from '$app/paths';
	import { replaceState } from '$app/navigation';
	import { gh, site } from '#lib/site.js';
	import { i18n, t } from '#lib/i18n.svelte.js';
	import * as lab from '#lib/try.js';
	import results from '#lib/try-results.json';
	import Deeper from '#lib/components/Deeper.svelte';
	import TwoLives from '#lib/components/TwoLives.svelte';

	const RUNS = 5; // versions in each go in the browser

	let event = $state(lab.ideas[0].event);
	let society = $state({ a: { ...lab.ideas[0].a }, b: { ...lab.ideas[0].b } });
	let year = $state(null);
	let ready = $state(false);

	// a run in the visitor's own browser
	let own = $state(null); // { a, b, count }: shown instead of the saved results
	let running = $state(null); // how far it has come, 0 to 1
	let failed = $state('');
	let basic = $state({ a: null, b: null }); // size of the basic income, % of need
	let depth = $state(100);
	let late = $state(6);
	let worker;
	let runs = 0;

	const spared = $derived({
		a: lab.saved(results.societies[lab.nameOf(society.a)].calm),
		b: lab.saved(results.societies[lab.nameOf(society.b)].calm)
	});
	const stored = $derived({
		a: lab.saved(results.societies[lab.nameOf(society.a)][event]),
		b: lab.saved(results.societies[lab.nameOf(society.b)][event])
	});
	const shown = $derived(own ?? stored);
	const same = $derived(!own && lab.nameOf(society.a) === lab.nameOf(society.b));
	const lost = $derived(
		event === 'calm' || own
			? null
			: { a: lab.workLost(stored.a, spared.a), b: lab.workLost(stored.b, spared.b) }
	);
	const troubles = $derived(
		['a', 'b']
			.map((k) => ({ k: k.toUpperCase(), times: lab.broken(shown[k]) }))
			.filter((x) => x.times > 0)
	);
	const usualIncome = { half: 60, base: 60, full: 95 };

	const number = (value, digits = 0) =>
		(Object.is(Math.round(value * 10 ** digits), -0) ? 0 : value).toLocaleString(
			i18n.lang === 'sv' ? 'sv-SE' : 'en-GB',
			{ minimumFractionDigits: digits, maximumFractionDigits: digits }
		);
	/** One decimal only when the whole numbers would look the same. */
	const pair = (a, b) => {
		const digits = Math.round(a) === Math.round(b) && Math.abs(a - b) >= 0.1 ? 1 : 0;
		return [number(a, digits), number(b, digits)];
	};

	function verdict(m) {
		const c = lab.compare(shown.a, shown.b, m.at);
		if (same) return t({ en: 'The same society twice.', sv: 'Samma samhälle två gånger.' });
		if (!c.who) {
			return t({
				en: 'No clear difference: the versions disagree, or differ very little.',
				sv: 'Ingen tydlig skillnad: varianterna är oense, eller skiljer sig mycket lite.'
			});
		}
		return t({
			en: `${c.who} has more in ${c.times} of ${c.of} versions.`,
			sv: `${c.who} har mer i ${c.times} av ${c.of} varianter.`
		});
	}

	function changed() {
		stop();
		own = null;
		basic = { a: null, b: null };
		if (ready) replaceState(lab.toHash(society.a, society.b, event), {});
	}

	function pick(idea) {
		event = idea.event;
		society = { a: { ...idea.a }, b: { ...idea.b } };
		changed();
	}

	const chosen = (idea) =>
		idea.event === event && lab.toHash(idea.a, idea.b, '') === lab.toHash(society.a, society.b, '');

	function fromAddress() {
		const found = lab.fromHash(location.hash);
		if (!found) return;
		event = found.event;
		society = { a: found.a, b: found.b };
		stop();
		own = null;
	}

	function stop() {
		worker?.postMessage({ stop: true });
		runs += 1;
		running = null;
	}

	function start() {
		stop();
		failed = '';
		own = null;
		running = 0;
		const run = runs;
		const done = { a: [], b: [] };
		if (!worker) {
			worker = new Worker(new URL('../../lib/model-worker.js', import.meta.url), {
				type: 'module'
			});
			worker.onerror = () => {
				failed = 'worker';
				running = null;
			};
		}
		worker.onmessage = ({ data }) => {
			if (data.run !== run || run !== runs) return;
			if (data.error) {
				failed = data.error;
				running = null;
			} else if (data.rows) {
				done.a.push(data.rows[0]);
				done.b.push(data.rows[1]);
				own = {
					a: lab.summary(done.a, results.before),
					b: lab.summary(done.b, results.before),
					count: done.a.length
				};
				if (data.last) running = null;
			} else {
				running = data.done;
			}
		};
		const income = (k) => (basic[k] === null ? {} : { guarantee: basic[k] / 100 });
		worker.postMessage({
			run,
			from: new URL(asset('run/model.json'), location.href).href.replace('model.json', ''),
			event,
			versions: RUNS,
			seed: 1000 + Math.floor(Math.random() * 20000),
			worry: depth / 100,
			societies: ['a', 'b'].map((k) => ({
				choice: { ...society[k] },
				changes: { tax_delay: late, ...income(k) }
			}))
		});
	}

	onMount(() => {
		fromAddress();
		ready = true;
	});
	onDestroy(() => worker?.terminate());

	const title = { en: 'Try it yourself', sv: 'Prova själv' };
	const pill = (on) => [
		'rounded-full border px-3 py-1.5 text-sm',
		on
			? 'border-emerald-800 bg-emerald-800 text-white'
			: 'border-stone-300 text-stone-700 hover:border-stone-500'
	];
	const names = { a: 'text-[#1f6fd1]', b: 'text-[#b03a05]' };
</script>

<svelte:head>
	<title>{t(title)} · {site.name}</title>
	<meta property="og:title" content="Try it yourself: two societies, the same people" />
	<meta
		property="og:description"
		content="Choose the rules for two societies and see how the same people fare in good times and in a slump."
	/>
</svelte:head>
<svelte:window onhashchange={fromAddress} />

<h1>{t(title)}</h1>
<p class="lead">
	{t({
		en: 'Choose the rules for two societies. The same people live in both, with the same luck. How do they fare in ordinary times, and when a slump comes?',
		sv: 'Välj regler för två samhällen. Samma människor bor i båda, med samma tur och otur. Hur går det för dem i vanliga tider, och när en svacka kommer?'
	})}
</p>

<div class="not-prose">
	<p class="text-sm font-medium text-stone-600">
		{t({ en: 'Something to start with', sv: 'Något att börja med' })}
	</p>
	<div class="mt-2 flex flex-wrap gap-2">
		{#each lab.ideas as idea (idea.name.en)}
			<button
				type="button"
				aria-pressed={chosen(idea)}
				onclick={() => pick(idea)}
				class={pill(chosen(idea))}
			>
				{t(idea.name)}
			</button>
		{/each}
	</div>

	<div class="mt-8 rounded-xl border border-stone-200 bg-stone-50 p-4">
		<div class="grid grid-cols-2 gap-x-3 gap-y-1">
			{#each ['a', 'b'] as k (k)}
				<p class={['font-semibold', names[k]]}>
					{t({ en: 'Society', sv: 'Samhälle' })}
					{k.toUpperCase()}
				</p>
			{/each}
			{#each lab.questions as q (q.key)}
				<p class="col-span-2 mt-2 text-sm text-stone-600">{t(q.ask)}</p>
				{#each ['a', 'b'] as k (k)}
					<!-- the select lies unseen on top, so that long answers can wrap on a phone -->
					<div
						class={[
							'relative flex min-h-11 items-center justify-between gap-1 rounded-md border bg-white px-2.5 py-1.5 text-sm leading-snug text-stone-900 focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-emerald-800',
							society.a[q.key] === society.b[q.key]
								? 'border-stone-300'
								: 'border-stone-600 font-medium'
						]}
					>
						<span aria-hidden="true">
							{t(q.options.find(([value]) => value === society[k][q.key])[1])}
						</span>
						<span class="text-xs text-stone-500" aria-hidden="true">▾</span>
						<select
							bind:value={society[k][q.key]}
							onchange={changed}
							aria-label={`${k.toUpperCase()}: ${t(q.ask)}`}
							class="absolute inset-0 h-full w-full cursor-pointer text-base opacity-0"
						>
							{#each q.options as [value, words] (value)}
								<option {value}>{t(words)}</option>
							{/each}
						</select>
					</div>
				{/each}
			{/each}
		</div>
		<p class="mt-5 text-sm text-stone-600">{t({ en: 'What happens?', sv: 'Vad händer?' })}</p>
		<div class="mt-1 flex flex-wrap gap-2">
			{#each lab.events as e (e.key)}
				<button
					type="button"
					aria-pressed={event === e.key}
					onclick={() => {
						event = e.key;
						changed();
					}}
					class={[...pill(event === e.key), event === e.key ? '' : 'bg-white']}
				>
					{t(e.name)}
				</button>
			{/each}
		</div>
	</div>
</div>

<h2>{t({ en: 'How it went', sv: 'Så gick det' })}</h2>
<div class="not-prose">
	<p class="text-sm text-stone-600" aria-live="polite">
		{#if own}
			{t({
				en: `Your own run, with new people: ${own.count} of ${RUNS} versions done.`,
				sv: `Din egen körning, med nya människor: ${own.count} av ${RUNS} varianter klara.`
			})}
			<button type="button" class="underline" onclick={changed}>
				{t({ en: 'Back to the saved results', sv: 'Tillbaka till de sparade resultaten' })}
			</button>
		{:else}
			{t({
				en: `The average of ten years, in the middle one of ${results.versions} versions of the model. The shaded areas show how far the versions spread.`,
				sv: `Genomsnittet av tio år, i den mittersta av ${results.versions} varianter av modellen. De skuggade fälten visar hur mycket varianterna skiljer sig åt.`
			})}
		{/if}
	</p>
	{#each troubles as x (x.k)}
		<p class="mt-3 rounded-md border-l-4 border-amber-600 bg-amber-50 px-3 py-2 text-sm">
			{t({
				en: `Society ${x.k} falls apart in ${x.times} of ${shown.a.each[0].length} versions: prices run away, or very many lose what they need.`,
				sv: `Samhälle ${x.k} faller samman i ${x.times} av ${shown.a.each[0].length} varianter: priserna skenar, eller så förlorar väldigt många det de behöver.`
			})}
		</p>
	{/each}

	<div class="mt-5 grid gap-x-8 gap-y-8 sm:grid-cols-2">
		{#each lab.measures as m (m.key)}
			{@const c = lab.compare(shown.a, shown.b, m.at)}
			{@const [a, b] =
				year === null ? pair(c.a, c.b) : pair(shown.a.mid[m.at][year], shown.b.mid[m.at][year])}
			<section>
				<h3 class="font-semibold text-stone-900">{t(m.name)}</h3>
				<p class="mt-1 text-sm text-stone-600">
					<span class={['text-xl font-semibold tabular-nums', names.a]}>A {a}</span>
					<span class={['ml-3 text-xl font-semibold tabular-nums', names.b]}>B {b}</span>
					<span class="ml-2">{t(m.unit)}</span>
				</p>
				<TwoLives
					a={shown.a}
					b={shown.b}
					at={m.at}
					range={m.range}
					before={results.before}
					{event}
					bind:year
					label={`${t(m.name)}: A ${a}, B ${b} ${t(m.unit)}`}
				/>
				<p class="text-sm text-stone-700">
					{verdict(m)}
					{#if m.key === 'work' && lost}
						{@const [p, q] = pair(lost.a, lost.b)}
						{t({
							en: `The slump cost ${p} years of work per 100 people in A and ${q} in B, over ten years.`,
							sv: `Svackan kostade ${p} års arbete per 100 personer i A och ${q} i B, under tio år.`
						})}
					{/if}
				</p>
			</section>
		{/each}
	</div>
</div>

<h2>{t({ en: 'Run the model yourself', sv: 'Kör modellen själv' })}</h2>
<p>
	{t({
		en: 'What you see above was saved in advance. You can also let the model itself run here, on your phone or computer, with a thousand new people. If the differences are still there, they were not just luck. You can change some numbers, too.',
		sv: 'Det du ser ovan är sparat i förväg. Du kan också låta själva modellen köra här, på din telefon eller dator, med tusen nya människor. Om skillnaderna finns kvar var de inte bara tur. Du kan ändra några siffror också.'
	})}
</p>
<div class="not-prose rounded-xl border border-stone-200 p-4">
	<div class="space-y-4 text-sm text-stone-700">
		{#each ['a', 'b'].filter((k) => usualIncome[society[k].support]) as k (k)}
			<label class="block">
				<span class={['font-medium', names[k]]}>{k.toUpperCase()}:</span>
				{t({ en: 'basic income, % of basic needs:', sv: 'basinkomst, % av grundbehoven:' })}
				<strong class="tabular-nums">{basic[k] ?? usualIncome[society[k].support]}</strong>
				<input
					type="range"
					min="20"
					max="110"
					step="5"
					value={basic[k] ?? usualIncome[society[k].support]}
					oninput={(e) => (basic[k] = Number(e.currentTarget.value))}
					class="mt-1 block w-full accent-emerald-800"
				/>
			</label>
		{/each}
		{#if event !== 'calm'}
			<label class="block">
				{t({ en: 'How deep is the slump?', sv: 'Hur djup är svackan?' })}
				<strong class="tabular-nums">{depth} %</strong>
				{t({ en: 'of the one chosen', sv: 'av den valda' })}
				<input
					type="range"
					min="25"
					max="200"
					step="25"
					bind:value={depth}
					class="mt-1 block w-full accent-emerald-800"
				/>
			</label>
		{/if}
		<label class="block">
			{t({
				en: 'How late does the state see how things are going?',
				sv: 'Hur sent ser staten hur det går?'
			})}
			<strong class="tabular-nums">{late}</strong>
			{t({ en: late === 1 ? 'month' : 'months', sv: late === 1 ? 'månad' : 'månader' })}
			<input
				type="range"
				min="0"
				max="18"
				step="1"
				bind:value={late}
				class="mt-1 block w-full accent-emerald-800"
			/>
		</label>
	</div>
	<div class="mt-5 flex flex-wrap items-center gap-3">
		{#if running === null}
			<button
				type="button"
				onclick={start}
				disabled={!ready}
				class="rounded-md bg-emerald-800 px-4 py-2 font-medium text-white hover:bg-emerald-900"
			>
				{t({ en: 'Run it here', sv: 'Kör här' })}
			</button>
		{:else}
			<button
				type="button"
				onclick={stop}
				class="rounded-md border border-stone-400 px-4 py-2 font-medium text-stone-800"
			>
				{t({ en: 'Stop', sv: 'Stoppa' })}
			</button>
			<div class="min-w-40 flex-1">
				<progress class="h-2 w-full accent-emerald-800" max="1" value={running || undefined}
				></progress>
				<p class="text-xs text-stone-600">
					{running === 0
						? t({ en: 'Fetching the model…', sv: 'Hämtar modellen…' })
						: `${Math.round(100 * running)} %`}
				</p>
			</div>
		{/if}
	</div>
	{#if failed}
		<p class="mt-3 text-sm text-amber-900" role="alert">
			{t({
				en: 'The model could not run in this browser. The saved results above still work.',
				sv: 'Modellen kunde inte köra i den här webbläsaren. De sparade resultaten ovan fungerar ändå.'
			})}
		</p>
	{/if}
	<p class="mt-3 text-xs text-stone-500">
		{t({
			en: 'The first time, 10 to 17 MB are fetched. After that it takes up to a minute on a computer, and longer on a phone. Everything runs on your device, and nothing is sent from it. The results appear in the figures above.',
			sv: 'Första gången hämtas 10 till 17 MB. Sedan tar det upp till en minut på en dator, och längre på en telefon. Allt körs på din enhet, och ingenting skickas därifrån. Resultaten visas i figurerna ovan.'
		})}
	</p>
</div>

<h2>{t({ en: 'What this can and cannot tell', sv: 'Vad det här kan och inte kan säga' })}</h2>
<p>
	{t({
		en: 'These are made-up people in a made-up society. It resembles Sweden in the ways we have compared, but no real society will follow these lines. Look for large differences that hold in nearly all versions, and ask why they arise. That is where a mechanism worth checking may be.',
		sv: 'Det här är påhittade människor i ett påhittat samhälle. Det liknar Sverige på de sätt vi har jämfört, men inget verkligt samhälle kommer att följa de här linjerna. Titta efter stora skillnader som håller i nästan alla varianter, och fråga varför de uppstår. Där kan det finnas en mekanism som är värd att undersöka.'
	})}
</p>

<Deeper label={t({ en: 'What the choices mean', sv: 'Vad valen betyder' })}>
	<ul class="list-disc space-y-1 pl-5">
		<li>
			{t({
				en: 'Rules like Sweden’s: insurance for those who lose their job or fall ill, and social assistance for those who have nothing else and look for work.',
				sv: 'Regler som Sveriges: försäkring för den som förlorar jobbet eller blir sjuk, och försörjningsstöd för den som inte har något annat och söker arbete.'
			})}
		</li>
		<li>
			{t({
				en: 'Hardly any help: no insurance, sick pay or child benefit, and health care only with a job. Social assistance goes only to those who look for work, even if they are ill. Rents follow the market.',
				sv: 'Knappt någon hjälp: ingen försäkring, sjukpenning eller barnbidrag, och sjukvård bara för den som har jobb. Försörjningsstöd får bara den som söker arbete, även om man är sjuk. Hyrorna följer marknaden.'
			})}
		</li>
		<li>
			{t({
				en: 'Basic income: money for everyone, whatever they earn. The full one covers 95% of basic needs with rent, the smaller one 60%. They replace social assistance and come on top of insurance and sick pay.',
				sv: 'Basinkomst: pengar till alla, vad de än tjänar. Den fulla täcker 95 % av grundbehoven med hyra, den mindre 60 %. De ersätter försörjningsstödet och kommer utöver försäkring och sjukpenning.'
			})}
		</li>
		<li>
			{t({
				en: 'A base for all, more if you need it: everyone gets 60%. Insurance and sick pay only add what is lacking up to their usual level, and those who still have too little can ask for the rest. What everyone owns pays part of it.',
				sv: 'En bas för alla, mer vid behov: alla får 60 %. Försäkring och sjukpenning lägger bara till det som saknas upp till sin vanliga nivå, och den som ändå har för lite kan be om resten. Det som alla äger betalar en del av den.'
			})}
		</li>
		<li>
			{t({
				en: 'Job guarantee: a public job for everyone who seeks one.',
				sv: 'Jobbgaranti: ett offentligt jobb till alla som söker ett.'
			})}
		</li>
		<li>
			{t({
				en: 'Companies owned by those who work there already share the work when there is less of it, so for them the next question changes nothing. Where they own half, we guess that they save half as many jobs.',
				sv: 'Företag som ägs av dem som arbetar där delar redan på arbetet när det finns mindre av det, så för dem ändrar nästa fråga ingenting. Där de äger hälften gissar vi att de räddar hälften så många jobb.'
			})}
		</li>
		<li>
			{t({
				en: 'A balanced budget: taxes follow the state’s income and spending, and a central bank sets the interest. Real resources: taxes rise when prices rise too fast and fall when people and machines stand idle.',
				sv: 'En budget i balans: skatterna följer statens inkomster och utgifter, och en centralbank sätter räntan. Verkliga resurser: skatterna höjs när priserna stiger för fort och sänks när människor och maskiner står utan arbete.'
			})}
		</li>
		<li>
			{t({
				en: 'Guaranteed jobs count as work. Poorer tenants means that a fifth of all tenants have less left than this.',
				sv: 'Garanterade jobb räknas som arbete. Fattigare hyresgäster betyder att en femtedel av alla hyresgäster har mindre kvar än så här.'
			})}
		</li>
	</ul>
</Deeper>

<Deeper label={t({ en: 'The numbers, year by year', sv: 'Siffrorna, år för år' })}>
	<div class="overflow-x-auto">
		<table class="w-full text-right text-xs tabular-nums">
			<thead>
				<tr>
					<th class="text-left font-medium">{t({ en: 'Year', sv: 'År' })}</th>
					{#each shown.a.mid[0].keys() as i (i)}
						<th class="px-1 font-medium">{i - results.before + 1}</th>
					{/each}
				</tr>
			</thead>
			<tbody>
				{#each [...lab.measures, { key: 'debts', at: 4, name: { en: 'Debts collected by force, % of people', sv: 'Skulder som drivs in med tvång, % av alla' } }, { key: 'prices', at: 5, name: { en: 'Prices rise by, % a year', sv: 'Priserna stiger med, % per år' } }] as m (m.key)}
					<tr class="border-t border-stone-200">
						<th colspan={shown.a.mid[0].length + 1} class="pt-2 text-left font-medium">
							{t(m.name)}
						</th>
					</tr>
					{#each ['a', 'b'] as k (k)}
						<tr>
							<th class={['text-left', names[k]]}>{k.toUpperCase()}</th>
							{#each shown[k].mid[m.at] as value, i (i)}
								<td class="px-1">{number(value, m.at > 3 ? 1 : 0)}</td>
							{/each}
						</tr>
					{/each}
				{/each}
			</tbody>
		</table>
	</div>
</Deeper>

<Deeper label={t({ en: 'How it is made', sv: 'Så är det gjort' })}>
	<ul class="list-disc space-y-1 pl-5">
		<li>
			{t({
				en: `We ran all 160 combinations of rules beforehand, with ${results.people} people and ${results.versions} versions of the numbers we do not know. Every version is like Sweden in what we compare. Each society lived for 50 years before we looked.`,
				sv: `Vi körde alla 160 kombinationer av regler i förväg, med ${results.people} personer och ${results.versions} varianter av de siffror vi inte vet. Varje variant liknar Sverige i det vi jämför. Varje samhälle fick leva i 50 år innan vi tittade.`
			})}
		</li>
		<li>
			{t({
				en: 'The versions go back to only three kinds of people, so the shaded areas are too narrow.',
				sv: 'Varianterna går tillbaka till bara tre sorters människor, så de skuggade fälten är för smala.'
			})}
		</li>
		<li>
			{t({
				en: 'The model in your browser is not a simplified copy. It is the same Python files as in the lab, run with Pyodide.',
				sv: 'Modellen i din webbläsare är ingen förenklad kopia. Det är samma Pythonfiler som i labbet, körda med Pyodide.'
			})}
		</li>
		<li>
			{t({
				en: 'We say that one society has more only if it does in at least four of five versions, by at least 0.3 of 100.',
				sv: 'Vi säger att ett samhälle har mer bara om det har det i minst fyra av fem varianter, med minst 0,3 av 100.'
			})}
		</li>
	</ul>
	<p class="mt-3">
		<a class="underline" href={gh('model/browser.py')}>
			{t({ en: 'Model code', sv: 'Modellkod' })}
		</a>
		·
		<a class="underline" href={`${resolve('/explorations')}#v0.15`}>
			{t({ en: 'The exploration behind it', sv: 'Utforskningen bakom' })} (v0.15)
		</a>
	</p>
</Deeper>
<p>
	{t({
		en: 'The address of this page changes with your choices, so you can share what you found.',
		sv: 'Sidans adress ändras med dina val, så du kan dela det du har hittat.'
	})}
</p>
