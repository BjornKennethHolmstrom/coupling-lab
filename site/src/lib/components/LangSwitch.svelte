<script>
	import { i18n, setLang } from '#lib/i18n.svelte.js';

	const options = [
		{ lang: 'en', short: 'EN', name: 'English' },
		{ lang: 'sv', short: 'SV', name: 'Svenska' }
	];
</script>

<div
	class="inline-flex shrink-0 overflow-hidden rounded-md border border-stone-300 text-xs"
	role="group"
	aria-label={i18n.lang === 'sv' ? 'Språk' : 'Language'}
>
	{#each options as o}
		<button
			type="button"
			lang={o.lang}
			title={o.name}
			aria-pressed={i18n.lang === o.lang}
			onclick={() => setLang(o.lang)}
			class={i18n.lang === o.lang
				? 'bg-stone-800 px-3 py-2 font-medium text-white'
				: 'bg-white px-3 py-2 text-stone-600 hover:bg-stone-100'}>{o.short}</button
		>
	{/each}
</div>
