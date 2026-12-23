<!-- Two lines that cross: how clearly a failure can be seen, and whether it can still be undone. -->
<script>
	import { t } from '#lib/i18n.svelte.js';
	import { clear, saved, years } from '#lib/first-year.js';

	const x = (year) => 40 + (year - 1) * 72;
	const y = (value) => 210 - value * 1.9;
	const line = (values) => values.map((v, i) => `${x(years[i])},${y(v)}`).join(' ');
</script>

<svg
	viewBox="0 0 360 250"
	class="w-full max-w-lg"
	role="img"
	aria-label={t({
		en: 'Two lines cross just before year two. How clearly a failure can be seen rises from 65 to 97 of 100 between year one and year five. How many can still be saved falls from 97 to 33 of 100.',
		sv: 'Två linjer korsas strax före år två. Hur tydligt ett misslyckande syns stiger från 65 till 97 av 100 mellan år ett och år fem. Hur många som fortfarande går att rädda sjunker från 97 till 33 av 100.'
	})}
>
	<line x1="28" x2="340" y1={y(0)} y2={y(0)} stroke="#a8a29e" />
	{#each years as year (year)}
		<text x={x(year)} y="227" text-anchor="middle" font-size="12" fill="#57534e">
			{t({ en: 'year', sv: 'år' })}
			{year}
		</text>
	{/each}
	<polyline points={line(saved)} fill="none" stroke="#b45309" stroke-width="3" />
	<polyline points={line(clear)} fill="none" stroke="#065f46" stroke-width="3" />
	{#each years as year, i (year)}
		<circle cx={x(year)} cy={y(saved[i])} r="4.5" fill="#b45309" />
		<circle cx={x(year)} cy={y(clear[i])} r="4.5" fill="#065f46" />
	{/each}
	<g font-size="12" text-anchor="middle">
		{#each [0, 1, 2, 3] as i (i)}
			<text x={x(years[i])} y={y(saved[i]) + (i === 0 ? -9 : 19)} fill="#92400e">{saved[i]}</text>
			<text x={x(years[i])} y={y(clear[i]) + (i === 0 ? 19 : -9)} fill="#065f46">{clear[i]}</text>
		{/each}
	</g>
	<g font-size="13" font-weight="600">
		<text x="196" y="72" fill="#065f46">
			{t({ en: 'how clearly it shows', sv: 'hur tydligt det syns' })}
		</text>
		<text x="60" y="164" fill="#92400e">
			{t({ en: 'can still be saved', sv: 'går ännu att rädda' })}
		</text>
	</g>
</svg>
