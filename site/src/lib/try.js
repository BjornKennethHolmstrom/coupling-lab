// The choices on the page "Try it yourself". Keys must match CHOICES and EVENTS in
// ../model/browser.py; the first letters of the choices name a saved society.
export const events = [
	{ key: 'calm', name: { en: 'Nothing special', sv: 'Inget särskilt' } },
	{ key: 'like', name: { en: 'A slump, as in 2009', sv: 'En svacka, som 2009' } },
	{ key: 'deep', name: { en: 'A deep slump', sv: 'En djup svacka' } }
];

export const questions = [
	{
		key: 'support',
		ask: { en: 'What if you lack an income?', sv: 'Vad händer om du saknar inkomst?' },
		options: [
			['sweden', { en: 'Rules like Sweden’s', sv: 'Regler som Sveriges' }],
			['little', { en: 'Hardly any help', sv: 'Knappt någon hjälp' }],
			['half', { en: 'Smaller basic income', sv: 'Mindre basinkomst' }],
			['base', { en: 'A base for all, more if you need it', sv: 'En bas för alla, mer vid behov' }],
			['full', { en: 'Full basic income', sv: 'Full basinkomst' }]
		]
	},
	{
		key: 'jobs',
		ask: { en: 'Is there a right to work?', sv: 'Finns det en rätt till arbete?' },
		options: [
			['none', { en: 'No', sv: 'Nej' }],
			['guarantee', { en: 'Yes, a job guarantee', sv: 'Ja, en jobbgaranti' }]
		]
	},
	{
		key: 'owners',
		ask: { en: 'Who owns the companies?', sv: 'Vem äger företagen?' },
		options: [
			['few', { en: 'A few', sv: 'Några få' }],
			['workers', { en: 'Those who work there', sv: 'De som arbetar där' }],
			['all', { en: 'Everyone, equally', sv: 'Alla, lika mycket' }],
			['mixed', { en: 'Half each: workers and everyone', sv: 'Hälften var: de anställda och alla' }]
		]
	},
	{
		key: 'hours',
		ask: { en: 'If there is less work to do?', sv: 'Om det finns mindre att göra?' },
		options: [
			['keep', { en: 'Some lose their job', sv: 'Några förlorar jobbet' }],
			['share', { en: 'The work is shared', sv: 'Arbetet delas' }]
		]
	},
	{
		key: 'money',
		ask: { en: 'What limits public money?', sv: 'Vad begränsar offentliga pengar?' },
		options: [
			['budget', { en: 'A balanced budget', sv: 'En budget i balans' }],
			['resources', { en: 'Real resources', sv: 'Verkliga resurser' }]
		]
	}
];

const usual = {
	support: 'sweden',
	jobs: 'none',
	owners: 'few',
	hours: 'keep',
	money: 'budget'
};
export const ideas = [
	{
		name: { en: 'A right to work', sv: 'En rätt till arbete' },
		event: 'deep',
		b: { jobs: 'guarantee' }
	},
	{
		name: { en: 'A basic income', sv: 'En basinkomst' },
		event: 'calm',
		b: { support: 'half' }
	},
	{
		name: { en: 'Everyone owns the companies', sv: 'Alla äger företagen' },
		event: 'calm',
		b: { owners: 'all' }
	},
	{
		name: { en: 'A base and a share for all', sv: 'En bas och en andel till alla' },
		event: 'deep',
		b: { support: 'base', owners: 'mixed' }
	},
	{
		name: { en: 'Hardly any safety net', sv: 'Knappt något skyddsnät' },
		event: 'like',
		b: { support: 'little' }
	},
	{
		name: { en: 'Resources, not budget', sv: 'Resurser, inte budget' },
		event: 'deep',
		b: { money: 'resources' }
	}
].map((x) => ({ ...x, a: usual, b: { ...usual, ...x.b } }));

/** What the page shows. `at` is the place in SEEN in browser.py. */
export const measures = [
	{
		key: 'secure',
		at: 0,
		name: { en: 'Secure basics', sv: 'Trygga grundbehov' },
		unit: { en: 'of 100 people', sv: 'av 100 personer' },
		range: [50, 100]
	},
	{
		key: 'work',
		at: 1,
		name: { en: 'In work', sv: 'I arbete' },
		unit: { en: 'of 100 people', sv: 'av 100 personer' },
		range: [50, 100]
	},
	{
		key: 'rich',
		at: 2,
		name: { en: 'What the richest tenth own', sv: 'Vad den rikaste tiondelen äger' },
		unit: { en: '% of all private wealth', sv: '% av alla privata förmögenheter' },
		range: [0, 100]
	},
	{
		key: 'poor',
		at: 3,
		name: {
			en: 'What poorer tenants have left after rent',
			sv: 'Vad fattigare hyresgäster har kvar efter hyran'
		},
		unit: { en: '% of a month’s basic needs', sv: '% av en månads grundbehov' },
		range: [-25, 150]
	}
];
const PRICES = 5;

export const nameOf = (society) => questions.map((q) => society[q.key][0]).join('');
const fromName = (name) =>
	Object.fromEntries(
		questions.map((q, i) => [
			q.key,
			q.options.find(([key]) => key[0] === name[i])?.[0] ?? usual[q.key]
		])
	);

export const toHash = (a, b, event) => `#${nameOf(a)}-${nameOf(b)}-${event}`;
export function fromHash(hash) {
	const found = hash.match(/^#(\w{5})-(\w{5})-(calm|like|deep)$/);
	return found && { a: fromName(found[1]), b: fromName(found[2]), event: found[3] };
}

const middle = (list) => {
	const x = [...list].sort((p, q) => p - q);
	const half = x.length >> 1;
	return x.length % 2 ? x[half] : (x[half - 1] + x[half]) / 2;
};

/** Saved results are whole numbers in tenths of a percent. */
export const saved = (entry) => {
	const down = (x) => x.map((row) => row.map((v) => v / 10));
	return {
		mid: down(entry.mid),
		low: down(entry.low),
		high: down(entry.high),
		each: down(entry.each)
	};
};

/** The same for runs in the browser: versions × years × what we see. Matches `summary` in
 * browser.py. */
export function summary(runs, before) {
	const edge = runs.length > 4 ? 1 : 0;
	const [years, seen] = [runs[0].length, runs[0][0].length];
	const all = (pick) =>
		Array.from({ length: seen }, (_, m) =>
			Array.from({ length: years }, (_, y) =>
				pick(runs.map((r) => 100 * (r[y][m] ?? 0)).sort((p, q) => p - q))
			)
		);
	return {
		mid: all(middle),
		low: all((x) => x[edge]),
		high: all((x) => x[x.length - 1 - edge]),
		each: Array.from({ length: seen }, (_, m) =>
			runs.map(
				(r) => r.slice(before).reduce((sum, y) => sum + 100 * (y[m] ?? 0), 0) / (years - before)
			)
		)
	};
}

/** In how many versions does this society fall apart? The same line as in slumps.py: fewer than
 * 60 of 100 secure, or prices that rise by more than 10% a year. */
export const broken = (result) =>
	result.each[0].filter((secure, i) => secure <= 60 || result.each[PRICES][i] >= 10).length;

/** Which one has more, and in how many of the versions? Differences too small to matter to
 * anybody (less than 0.3 of 100) count for neither. */
export function compare(a, b, at) {
	const by = a.each[at].map((x, i) => b.each[at][i] - x);
	const [more, less] = [by.filter((x) => x > 0.3).length, by.filter((x) => x < -0.3).length];
	return {
		a: middle(a.each[at]),
		b: middle(b.each[at]),
		of: by.length,
		who: Math.max(more, less) >= 0.8 * by.length ? (more > less ? 'B' : 'A') : null,
		times: Math.max(more, less)
	};
}

/** Years of work lost per 100 people in the ten years after a slump begins. */
export const workLost = (hit, spared) =>
	middle(hit.each[1].map((x, i) => 10 * (spared.each[1][i] - x)));
