<script>
	import { site } from '#lib/site.js';
	import { t } from '#lib/i18n.svelte.js';
	import { journal, kinds } from '#lib/journal.js';
	import Linked from '#lib/components/Linked.svelte';
	import Overview from '#lib/components/Overview.svelte';

	const badge = {
		discovery: 'bg-emerald-50 text-emerald-800',
		mistake: 'bg-amber-50 text-amber-800',
		direction: 'bg-sky-50 text-sky-800'
	};

	// Some versions have two entries. Counted from the oldest, so that old links keep working.
	const ids = journal.map((j, k) => {
		const older = journal.slice(k + 1).filter((other) => other.when === j.when).length;
		return older ? `${j.when}-${older + 1}` : j.when;
	});
	const items = journal.map((j, k) => ({ id: ids[k], tag: j.when, text: j.title }));
</script>

<h1>{t({ en: 'Research journal', sv: 'Forskningsjournal' })}</h1>
<p class="lead">
	{t({
		en: 'What we learned, where we were wrong and when we changed course. Mistakes are part of the record: an inquiry you can trust is one that shows its corrections.',
		sv: 'Vad vi har lärt oss, var vi hade fel och när vi bytte kurs. Misstagen hör till redovisningen: en undersökning man kan lita på är en som visar sina rättelser.'
	})}
</p>

<Overview {items} />

{#each journal as j, k (ids[k])}
	<article id={ids[k]} class="not-prose my-8 scroll-mt-4">
		<p class="text-xs text-stone-500">
			{j.when}
			<span class={`ml-2 rounded px-1.5 py-0.5 ${badge[j.kind]}`}>{t(kinds[j.kind])}</span>
			<a class="ml-3 text-stone-500 normal-case hover:text-stone-900" href="#overview">
				{t({ en: '↑ To the list', sv: '↑ Till listan' })}
			</a>
		</p>
		<h2 class="mt-1 text-lg font-semibold text-stone-900">{t(j.title)}</h2>
		<p class="mt-2 leading-relaxed text-stone-700"><Linked text={t(j.text)} /></p>
	</article>
{/each}

<h2>{t({ en: 'The full conversation', sv: 'Hela samtalet' })}</h2>
<p>
	{t({
		en: 'The project grew out of a conversation between Björn and three AI systems (DeepSeek, ChatGPT and Claude), each version reviewed before the next. The whole exchange is in the repository, in order:',
		sv: 'Projektet växte fram ur ett samtal mellan Björn och tre AI-system (DeepSeek, ChatGPT och Claude), där varje version granskades före nästa. Hela utbytet finns i repot, i ordning (på engelska):'
	})}
	<a href={`${site.repo}/tree/main/journal/dialogue`}>
		{t({ en: 'read the dialogue', sv: 'läs samtalet' })}
	</a>.
</p>
