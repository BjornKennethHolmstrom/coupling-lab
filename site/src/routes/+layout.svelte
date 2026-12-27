<script>
	import './layout.css';
	import { onMount } from 'svelte';
	import { asset, resolve } from '$app/paths';
	import { page } from '$app/state';
	import { gh, site } from '#lib/site.js';
	import { i18n, t, initLang } from '#lib/i18n.svelte.js';
	import LangSwitch from '#lib/components/LangSwitch.svelte';
	import NavMenu from '#lib/components/NavMenu.svelte';

	let { children } = $props();

	onMount(initLang);

	const nav = [
		['/', { en: 'The inquiry', sv: 'Frågan' }],
		[
			'/explorations',
			{ en: 'Explorations', sv: 'Utforskningar' },
			[
				['/explorations', { en: 'All explorations', sv: 'Alla utforskningar' }],
				['/first-year', { en: 'The first hard year', sv: 'Det första svåra året' }]
			]
		],
		['/findings', { en: 'What we think we know', sv: 'Vad vi tror oss veta' }],
		['/try', { en: 'Try it yourself', sv: 'Prova själv' }],
		['/atlas', { en: 'Atlas', sv: 'Atlas' }],
		['/model', { en: 'Model and assumptions', sv: 'Modell och antaganden' }],
		['/journal', { en: 'Research journal', sv: 'Forskningsjournal' }],
		['/collaborate', { en: 'Collaborate', sv: 'Medverka' }]
	];
	const here = (path) => page.url.pathname === resolve(path);
</script>

<svelte:head>
	<title>{site.name}</title>
	<meta name="description" content={t(site.tagline)} />
	<link rel="icon" href={asset('logo-coupling-lab.svg')} type="image/svg+xml" />
</svelte:head>

<div class="min-h-screen bg-white text-stone-800">
	<header class="border-b border-stone-200">
		<div class="mx-auto max-w-3xl px-5 py-6">
			<div class="flex items-start justify-between gap-4">
				<div>
					<a
						href={resolve('/')}
						class="flex items-center gap-2 text-lg font-semibold text-stone-900"
					>
						<img src={asset('logo-coupling-lab.svg')} alt="" class="h-8 w-8" />
						{site.name}
					</a>
					<p class="text-sm text-stone-500">{t(site.tagline)}</p>
				</div>
				<LangSwitch />
			</div>
			<nav class="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm">
				{#each nav as [path, label, items] (path)}
					{#if items}
						<NavMenu {label} {items} {here} />
					{:else}
						<a
							href={resolve(path)}
							class={here(path)
								? 'font-medium text-emerald-800 underline underline-offset-4'
								: 'text-stone-600 hover:text-stone-900'}
						>
							{t(label)}
						</a>
					{/if}
				{/each}
			</nav>
		</div>
	</header>

	<main class="mx-auto prose max-w-3xl px-5 py-10 prose-stone" lang={i18n.lang}>
		{@render children()}
	</main>

	<footer class="border-t border-stone-200">
		<div class="mx-auto max-w-3xl px-5 py-6 text-xs text-stone-500">
			{t({
				en: 'An open, evolving inquiry. The results are simulated, with numbers that are partly fitted to real figures and partly guesses. They show how mechanisms behave, not how any real society works.',
				sv: 'En öppen undersökning under utveckling. Resultaten är simulerade, med siffror som dels är anpassade till verkliga uppgifter, dels är gissningar. De visar hur mekanismer beter sig, inte hur något verkligt samhälle fungerar.'
			})}
			<a href={site.repo} class="underline">
				{t({ en: 'Source on GitHub', sv: 'Källkod på GitHub' })}
			</a>. {t({ en: 'Free to use, change and share:', sv: 'Fritt att använda, ändra och dela:' })}
			<a href={gh('LICENSE')} class="underline">{t({ en: 'code AGPL', sv: 'kod AGPL' })}</a>,
			<a href={gh('LICENSE-CC-BY-SA-4.0.txt')} class="underline">
				{t({ en: 'texts and figures CC BY-SA', sv: 'texter och figurer CC BY-SA' })}
			</a>.
		</div>
	</footer>
</div>
