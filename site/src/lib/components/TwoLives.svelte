<!-- One thing we follow in two societies, year by year: the middle version, and how far the other
versions spread. A is blue and whole, B is red-brown and dashed. -->
<script>
	import { t } from '#lib/i18n.svelte.js';

	let { a, b, at, range, before, event, year = $bindable(null), label } = $props();

	const colours = { A: '#1f6fd1', B: '#b03a05' };
	const count = $derived(a.mid[at].length);
	const all = $derived([...a.mid[at], ...b.mid[at]]);
	const low = $derived(Math.min(range[0], Math.floor(Math.min(...all) / 25) * 25));
	const high = $derived(Math.max(range[1], Math.ceil(Math.max(...all) / 25) * 25));
	const step = $derived(high - low > 50 ? 50 : 25);
	const ticks = $derived(
		Array.from(
			{ length: Math.floor(high / step) - Math.ceil(low / step) + 1 },
			(_, i) => step * (Math.ceil(low / step) + i)
		)
	);
	const x = (i) => 34 + (i * 262) / (count - 1);
	const y = (value) => 132 - (Math.min(high, Math.max(low, value)) - low) * (120 / (high - low));
	const line = (values) => values.map((v, i) => `${x(i)},${y(v)}`).join(' ');
	const band = (s) =>
		`${line(s.low[at])} ${s.high[at]
			.map((v, i) => `${x(i)},${y(v)}`)
			.reverse()
			.join(' ')}`;
	// the letters at the ends of the lines must not cover each other
	const ends = $derived.by(() => {
		const [p, q] = [y(a.mid[at][count - 1]), y(b.mid[at][count - 1])];
		if (Math.abs(p - q) >= 13) return { A: p, B: q };
		const middle = (p + q) / 2;
		return p <= q ? { A: middle - 6.5, B: middle + 6.5 } : { A: middle + 6.5, B: middle - 6.5 };
	});

	function point(e) {
		const box = e.currentTarget.getBoundingClientRect();
		const i = Math.round((((e.clientX - box.left) / box.width) * 320 - 34) / (262 / (count - 1)));
		year = Math.min(count - 1, Math.max(0, i));
	}
</script>

<!-- the same numbers are in a table further down the page -->
<svg
	viewBox="0 0 320 160"
	class="w-full touch-pan-y"
	role="img"
	aria-label={label}
	onpointermove={point}
	onpointerdown={point}
	onpointerleave={() => (year = null)}
>
	{#each ticks as tick (tick)}
		<line x1="34" x2="296" y1={y(tick)} y2={y(tick)} stroke="#e7e5e4" />
		<text x="28" y={y(tick) + 4} text-anchor="end" font-size="11" fill="#57534e">
			{Math.round(tick)}
		</text>
	{/each}
	{#if event !== 'calm'}
		<line x1={x(before - 0.5)} x2={x(before - 0.5)} y1="12" y2="132" stroke="#a8a29e" />
		<text x={x(before - 0.5) + 4} y="129" font-size="10" fill="#57534e">
			{t({ en: 'the slump begins', sv: 'svackan börjar' })}
		</text>
	{/if}
	{#if year !== null}
		<line x1={x(year)} x2={x(year)} y1="12" y2="132" stroke="#d6d3d1" stroke-dasharray="2 2" />
	{/if}
	<polygon points={band(a)} fill={colours.A} opacity="0.13" />
	<polygon points={band(b)} fill={colours.B} opacity="0.13" />
	<polyline points={line(a.mid[at])} fill="none" stroke={colours.A} stroke-width="2.5" />
	<polyline
		points={line(b.mid[at])}
		fill="none"
		stroke={colours.B}
		stroke-width="2.5"
		stroke-dasharray="6 3"
	/>
	{#if year !== null}
		<circle cx={x(year)} cy={y(a.mid[at][year])} r="4" fill={colours.A} stroke="white" />
		<circle cx={x(year)} cy={y(b.mid[at][year])} r="4" fill={colours.B} stroke="white" />
	{/if}
	{#each Object.entries(ends) as [name, place] (name)}
		<text x="302" y={place + 4} font-size="13" font-weight="700" fill={colours[name]}>{name}</text>
	{/each}
	{#each [before, before + 4, count - 1] as i (i)}
		<text x={x(i)} y="150" text-anchor="middle" font-size="11" fill="#57534e">
			{t({ en: 'year', sv: 'år' })}
			{i - before + 1}
		</text>
	{/each}
</svg>
