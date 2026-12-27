<script>
	import { resolve } from '$app/paths';
	import { gh, site } from '#lib/site.js';
	import { t } from '#lib/i18n.svelte.js';
	import { findings, kinds } from '#lib/findings.js';
	import { themes as every } from '#lib/themes.js';
	import Linked from '#lib/components/Linked.svelte';

	let shown = $state('all');
	const themes = every
		.filter((theme) => findings[theme.key])
		.map((theme) => ({ ...theme, findings: findings[theme.key] }));
	const all = themes.flatMap((theme) => theme.findings);
	const count = (kind) => all.filter((f) => f.kind === kind).length;
	const visible = $derived(
		themes
			.map((theme) => ({
				...theme,
				findings: theme.findings.filter((f) => shown === 'all' || f.kind === shown)
			}))
			.filter((theme) => theme.findings.length)
	);
</script>

<svelte:head>
	<title>{t({ en: 'What we think we know', sv: 'Vad vi tror oss veta' })} · {site.name}</title>
</svelte:head>

<h1>{t({ en: 'What we think we know', sv: 'Vad vi tror oss veta' })}</h1>
<p class="lead">
	{t({
		en: 'The short version of the whole journey: what still stands, what we have changed our minds about, and what fell. Everything here is about simulated societies. That something stands means that we have tried to break it and failed, not that it is true.',
		sv: 'Den korta versionen av hela resan: vad som fortfarande står, vad vi har ändrat oss om, och vad som föll. Allt här handlar om simulerade samhällen. Att något står betyder att vi har försökt välta det utan att lyckas, inte att det är sant.'
	})}
</p>

<div class="not-prose flex flex-wrap gap-2">
	{#each ['all', ...Object.keys(kinds)] as kind (kind)}
		<button
			type="button"
			aria-pressed={shown === kind}
			onclick={() => (shown = kind)}
			class={[
				'rounded-full border px-3 py-1.5 text-sm',
				shown === kind
					? 'border-emerald-800 bg-emerald-800 text-white'
					: 'border-stone-300 text-stone-700 hover:border-stone-500'
			]}
		>
			{kind === 'all' ? t({ en: 'All', sv: 'Alla' }) : t(kinds[kind].name)}
			({kind === 'all' ? all.length : count(kind)})
		</button>
	{/each}
</div>
<p class="text-sm text-stone-600" aria-live="polite">
	{shown === 'all'
		? t({
				en: 'Choose one to see what it means.',
				sv: 'Välj en för att se vad den betyder.'
			})
		: t(kinds[shown].means)}
</p>

{#each visible as theme (theme.key)}
	<h2 id={theme.key} class="scroll-mt-4">{t(theme.name)}</h2>
	<p class="text-sm">
		<a href={`${resolve('/explorations')}#${theme.key}`}>
			{t({ en: 'The explorations behind this', sv: 'Utforskningarna bakom det här' })}
		</a>
	</p>
	<div class="not-prose space-y-3">
		{#each theme.findings as f (f.claim.en)}
			<section class="rounded-lg border border-stone-200 p-4">
				<p class="text-xs font-medium text-stone-600">
					<span aria-hidden="true" class={kinds[f.kind].color}>{kinds[f.kind].sign}</span>
					{t(kinds[f.kind].name)}
				</p>
				<h3 class="mt-1 font-semibold text-stone-900">{t(f.claim)}</h3>
				<p class="mt-2 text-sm leading-relaxed text-stone-700"><Linked text={t(f.why)} /></p>
				<p class="mt-2 text-xs text-stone-500">
					{t({ en: 'More:', sv: 'Mer:' })}
					{#each f.versions as version, k (version)}{k ? ', ' : ''}<a
							class="underline"
							href={`${resolve('/explorations')}#${version}`}
						>
							{version}
						</a>{/each}
				</p>
			</section>
		{/each}
	</div>
{/each}

<h2>{t({ en: 'What we have not tried', sv: 'Det vi inte har prövat' })}</h2>
<p>
	{t({
		en: 'Nothing here says anything about loneliness, meaning, violence, discrimination, democracy between elections, war or new technology. They are not in the model, though they may matter more than much that is. And we have built the model, chosen the questions and tried to break the answers ourselves. The next step is that someone else does.',
		sv: 'Inget här säger något om ensamhet, mening, våld, diskriminering, demokrati mellan valen, krig eller ny teknik. Det finns inte i modellen, fast det kan betyda mer än mycket som gör det. Och vi har själva byggt modellen, valt frågorna och försökt välta svaren. Nästa steg är att någon annan gör det.'
	})}
	<a href={resolve('/collaborate')}>{t({ en: 'You are welcome to try', sv: 'Försök gärna' })}</a>.
	<a href={gh('model/DESIGN_LOG.md')}>
		{t({ en: 'All assumptions are listed here', sv: 'Alla antaganden finns här' })}
	</a>.
</p>
