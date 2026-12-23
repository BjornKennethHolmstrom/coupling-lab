<!-- The idea in one picture: a life as four rooms, with open doors and with fire doors. -->
<script>
	import { t } from '#lib/i18n.svelte.js';

	const rooms = [
		{
			x: 10,
			y: 10,
			name: { en: 'Income', sv: 'Inkomst' },
			open: { en: 'job lost', sv: 'jobbet borta' },
			heat: 1
		},
		{
			x: 160,
			y: 10,
			name: { en: 'Home', sv: 'Bostad' },
			open: { en: 'rent unpaid', sv: 'obetald hyra' },
			heat: 0.7
		},
		{
			x: 10,
			y: 120,
			name: { en: 'Health', sv: 'Hälsa' },
			open: { en: 'sleepless nights', sv: 'sömnlösa nätter' },
			heat: 0.7
		},
		{
			x: 160,
			y: 120,
			name: { en: 'Recovery', sv: 'Återhämtning' },
			open: { en: 'exhaustion', sv: 'utmattning' },
			heat: 0.45
		}
	];
	const safe = { en: 'holds', sv: 'håller' };

	const panels = [
		{
			open: true,
			title: { en: 'Open doors', sv: 'Öppna dörrar' },
			text: {
				en: 'A lost job becomes unpaid rent, sleepless nights and exhaustion.',
				sv: 'Ett förlorat jobb blir till obetald hyra, sömnlösa nätter och utmattning.'
			}
		},
		{
			open: false,
			title: { en: 'Fire doors', sv: 'Branddörrar' },
			text: {
				en: 'The job is still lost, but the rest of life holds.',
				sv: 'Jobbet är fortfarande borta, men resten av livet håller.'
			}
		}
	];

	const label = {
		en: 'Two floor plans of the same four rooms: income, home, health and recovery. In both, a fire has started in the income room because a job was lost. In the first the doors are open, and the fire spreads to the other three rooms. In the second the fire doors are closed, and the other rooms are untouched.',
		sv: 'Två planritningar av samma fyra rum: inkomst, bostad, hälsa och återhämtning. I båda har en brand startat i inkomstrummet, för att ett jobb gått förlorat. I den första är dörrarna öppna och elden sprider sig till de tre andra rummen. I den andra är branddörrarna stängda och de andra rummen orörda.'
	};
</script>

{#snippet flame(x, y, size)}
	<g transform={`translate(${x} ${y}) scale(${size})`}>
		<path
			d="M0 0 C-14 0 -20 -10 -17 -21 C-15 -28 -9 -31 -8 -40 C-1 -36 3 -30 3 -24 C7 -27 8 -31 7 -35 C15 -28 19 -19 17 -11 C15 -4 9 0 0 0 Z"
			fill="#dc5a0e"
		/>
		<path
			d="M0 -1 C-7 -1 -10 -7 -7 -13 C-5 -17 -2 -18 -1 -23 C5 -18 9 -13 8 -8 C7 -3 4 -1 0 -1 Z"
			fill="#fbbf24"
		/>
	</g>
{/snippet}

<figure class="not-prose my-8" role="group" aria-label={t(label)}>
	<div class="grid gap-8 sm:grid-cols-2 sm:gap-6" aria-hidden="true">
		{#each panels as panel (panel.open)}
			<div>
				<svg viewBox="0 0 320 240" class="block h-auto w-full">
					{#each rooms as room, i (room.name.en)}
						{@const burning = panel.open || i === 0}
						<rect
							x={room.x}
							y={room.y}
							width="150"
							height="110"
							fill={burning ? '#f59e0b' : '#ecfdf5'}
							fill-opacity={burning ? 0.55 * room.heat : 1}
						/>
						<text x={room.x + 13} y={room.y + 23} font-size="14" font-weight="600" fill="#1c1917">
							{t(room.name)}
						</text>
						<text x={room.x + 13} y={room.y + 39} font-size="12" fill="#44403c">
							{t(burning ? room.open : safe)}
						</text>
						{#if burning}
							{@render flame(room.x + 48, room.y + 98, 0.5 + 0.55 * room.heat)}
						{/if}
					{/each}

					<!-- walls, with gaps where the doors are -->
					<g stroke="#44403c" stroke-width="5" stroke-linecap="square" fill="none">
						<rect x="10" y="10" width="300" height="220" />
						<path d="M160 10 V52 M160 92 V164 M160 204 V230" />
						<path d="M10 120 H102 M142 120 H262 M302 120 H310" />
					</g>

					{#if panel.open}
						<g stroke="#a8a29e" stroke-width="3" stroke-linecap="round">
							<path d="M160 91 L133 108 M160 203 L133 220 M142 120 L154 149 M302 120 L305 90" />
						</g>
						<g stroke="#b93c07" stroke-width="2.5" fill="none" stroke-linecap="round">
							<path d="M132 74 H184 M178 68 L185 74 L178 80" />
							<path d="M122 98 V142 M116 136 L122 143 L128 136" />
							<path d="M283 98 V142 M277 136 L283 143 L289 136" />
							<path d="M132 184 H184 M178 178 L185 184 L178 190" />
						</g>
					{:else}
						<path
							d="M160 54 V90 M160 166 V202 M104 120 H140 M264 120 H300"
							stroke="#065f46"
							stroke-width="9"
						/>
					{/if}
				</svg>
				<p class="mt-3 text-sm leading-relaxed text-stone-700">
					<strong class="font-semibold text-stone-900">{t(panel.title)}.</strong>
					{t(panel.text)}
				</p>
			</div>
		{/each}
	</div>
</figure>
