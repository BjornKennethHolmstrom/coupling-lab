// One entry per step of the inquiry. Plain words in `finding`; numbers in `details`.
// `figure` is relative to results/ (copied to static/figures/ by scripts/sync-figures.mjs).
export const explorations = [
	{
		version: 'v0.6.1',
		question: 'What if guaranteed jobs built shared resources instead?',
		finding:
			'A job guarantee whose workers build and care for commons leaves behind twice as much shared provision after ten years, for slightly more inflation. Where a basic income asks for more than the economy produces, this was the only route that brought some security back, though slowly and with prices still out of control.',
		details: [
			'Commons after ten years (share of need, means-tested setting): 9% vs 5% in the lean economy, 12% vs 6% in the affluent one.',
			'Inflation about one percentage point a year higher; security unchanged at 99%.',
			'Lean economy, basic income at 95% of need: 38% physically secure in year 15 with job-guarantee commons work, 0% when the same workers produce goods.',
			'A supply shock in year 8 added the same shortfall (22% of need) whatever the job guarantee did: commons of this size do not yet buffer it.'
		],
		figure: 'v0.6.1/v061_commons.png',
		code: 'model/structural_coupling_v061.py',
		results: 'results/v0.6.1/v061_results.txt'
	},
	{
		version: 'v0.6',
		question: 'Can money create security, or only real production can?',
		finding:
			'Money can put idle people to work, but it cannot create goods that are not there. Where a guarantee asks for more than the economy produces, every way of financing it ends in runaway prices. A job guarantee was the clearest improvement for the means-tested system.',
		details: [
			'Four fiscal regimes: balanced budget, countercyclical, functional finance (MMT-inspired) and functional finance with a job guarantee.',
			'Job guarantee: physically secure 89% → 99% under the means-tested system, and it roughly halved the damage of a demand slump.',
			'A supply shock hit all regimes about equally; a demand slump is where the regime matters.'
		],
		figure: 'v0.6/v06_money.png',
		code: 'model/structural_coupling_v06.py',
		results: 'results/v0.6/v06_results.txt'
	},
	{
		version: 'v0.5.2',
		question: 'Is having money the same as having what you need?',
		finding:
			'No. When we made goods actually have to be produced, several earlier successes turned out to be illusions: people had money, but not enough had been made. Who bears a shortage is itself a choice: shared out evenly, or landing entirely on the poorest.',
		details: [
			'Lean economy, top-up guarantee: 100% secure in money terms, 6% physically.',
			'Basic income in the lean economy: balancing its budget (an 80% tax) is what broke it; with a deficit allowed people kept working and everyone was physically secure.',
			'Rationing by purchasing power: 78% fully served, the shortage falling on the poorest 22%.'
		],
		figure: 'v0.5.2/v052_resources.png',
		code: 'model/structural_coupling_v052.py',
		results: 'results/v0.5.2/v052_results.txt'
	},
	{
		version: 'v0.5.1',
		question: 'Who should get the gains from automation?',
		finding:
			'Automation cut the work society needs by about a fifth, whoever received the gain. What people experienced depended on where it went. Taking it as shorter hours was the only route that stayed within ecological limits everywhere, and the freed time kept shared resources alive.',
		details: [
			'To owners: the top 10% income share doubled (15% → 29%) and unemployment rose.',
			'To wages or lower prices: guarantees became self-financing or nearly so, but consumption overshot the ecological ceiling.',
			'As shorter hours: free time doubled and commons grew from 9% to 15% of basic need.'
		],
		figure: 'v0.5.1/v051_automation.png',
		code: 'model/structural_coupling_v051.py',
		results: 'results/v0.5.1/v051_results.txt'
	},
	{
		version: 'v0.5',
		question: 'Can commons make security cheaper?',
		finding:
			'Yes, if people have the secure free time to keep them up. Shared resources decayed where people were busy surviving and held or grew where they were secure. Commons open to everyone worked better than members-only ones, which excluded many and barely helped members.',
		details: [
			'Commons fell from 18% to 9–11% of basic need over ten years under means-tested and family systems; they held at 23–27% under guarantees.',
			'Commons, together with automation, cut the financing gap of a full guarantee by 85–90% in the lean economy.',
			'Members-only access excluded about 40% of people.'
		],
		figure: 'v0.5/v05_commons.png',
		code: 'model/structural_coupling_v05.py',
		results: 'results/v0.5/v05_results.txt'
	},
	{
		version: 'v0.4.1',
		question: 'Can a guarantee pay for itself?',
		finding:
			'It depends mostly on how productive the economy is compared with what people need. In a lean economy, no full guarantee financed itself. In a richer one, every form did, at very different tax rates.',
		details: [
			'Affluent economy, flat tax needed: top-up 7%, tapered 7%, services plus floor 21%, basic income 44%.',
			'People chose their hours by weighing consumption against time, so taxes do reduce work in the model.'
		],
		figure: 'v0.4.1/v041_forms_of_security_affluent.png',
		code: 'model/structural_coupling_v041.py',
		results: 'results/v0.4.1/v041_results.txt'
	},
	{
		version: 'v0.4',
		question: 'Is stepping off the path reversible?',
		finding:
			'Under means-tested rules, a year out of paid work by choice was nearly a one-way door: no benefit, savings gone, home lost. With a floor near need, most people found their way back. Assumptions about character mattered far less than the rules.',
		details: [
			'Two years after a year out: 2–3% back on their feet under the means-tested system, about 90% under a universal floor.',
			'People had preferred hours, job fit, paperwork friction and seven ways of responding to security.'
		],
		figure: 'v0.4/v04_reversibility.png',
		code: 'model/structural_coupling_v04.py',
		results: 'results/v0.4/v04_results.txt'
	},
	{
		version: 'v0.3',
		question: 'Does helping job-seekers create jobs, or reshuffle them?',
		finding:
			'When jobs are scarce, helping some people compete mostly moves jobs from others. Then only income protection reduces hardship. Each system also had its own dangerous pair of shocks: one setback plus the failure of its main protection.',
		details: [
			'Share of jobs gained that others lost: about 73–82% when jobs were gone for good, about 62% while they recovered.',
			'Means-tested: job loss plus illness. Universal: job loss plus losing entitlement. Family: job loss plus eviction.'
		],
		figure: 'v0.3.1/v031_buffers_compound.png',
		code: 'model/structural_coupling_v031.py',
		results: 'results/v0.3.1/v031_results.txt'
	},
	{
		version: 'v0.2',
		question: 'Which rules spread hardship?',
		finding:
			'Losing one’s savings, with nothing else happening, caused more later harm under means-tested rules than a month without income did. The safety net drains the fallbacks people would need to recover. And rules do not simply add up: combinations behave differently from their parts.',
		details: [
			'A housing allowance was the biggest single lever (about 70% less deprivation), because it was the one support still reaching people who had been sanctioned.',
			'Each system had one weak point: savings for the means-tested one, kin ties for the family-based one.'
		],
		figure: 'v0.2.2/v022_four_objectives.png',
		code: 'model/structural_coupling_v022.py',
		results: 'results/v0.2.2/v022_results.txt'
	},
	{
		version: 'v0.1',
		question: 'Does the same setback spread differently under different rules?',
		finding:
			'Yes. Under means-tested rules a job loss cascaded into housing and health. Under a universal floor it mostly stayed a money problem. Family support worked for one-off setbacks but broke down when a whole region was hit, because the helpers were hit too.',
		details: [
			'Deprivation-months per household over five years: means-tested 44 (one-off) and 88 (regional); universal 1–2; family 1 and 37.'
		],
		figure: 'v0.1/structural_coupling.png',
		code: 'model/structural_coupling.py',
		results: null
	}
];
