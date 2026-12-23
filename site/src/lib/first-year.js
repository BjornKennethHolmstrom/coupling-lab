// Texts for the page about the first hard year of a reform (routes/first-year).

// `rests` says what each question rests on.
const model = { en: 'our simulations', sv: 'våra simuleringar' };
const real = { en: 'real reforms', sv: 'verkliga reformer' };
const both = {
	en: 'our simulations and real reforms',
	sv: 'våra simuleringar och verkliga reformer'
};

export const before = [
	{
		ask: {
			en: 'What would count as failure, and when can it be judged?',
			sv: 'Vad skulle räknas som ett misslyckande, och när går det att bedöma?'
		},
		why: {
			en: 'Write it down while nobody has anything to defend. Some things cannot show in a year: when Mexico gave poor families health insurance, better health could be seen only after about three.',
			sv: 'Skriv ner det medan ingen har något att försvara. En del kan inte synas på ett år: när Mexiko gav fattiga familjer sjukförsäkring syntes bättre hälsa först efter ungefär tre.'
		},
		rests: both
	},
	{
		ask: { en: 'Who pays for the start?', sv: 'Vem betalar för starten?' },
		why: {
			en: 'Help costs the most in the beginning, when it meets everyone who has long been without. In the simulations, governments that turned back when prices rose gave up nearly every new safety net, though almost all would have worked.',
			sv: 'Hjälp kostar som mest i början, när den möter alla som länge har varit utan. I simuleringarna gav regeringar som vände om när priserna steg upp nästan varje nytt skyddsnät, fast nästan alla skulle ha fungerat.'
		},
		rests: model
	},
	{
		ask: {
			en: 'What comes first, and could it be made smaller without being ended?',
			sv: 'Vad kommer först, och går det att göra mindre utan att avsluta?'
		},
		why: {
			en: 'Ten small steps did nearly as well as one leap when protection came first. And making a reform a little smaller early on saved almost half of those that were failing, at little cost to the others.',
			sv: 'Tio små steg gick nästan lika bra som ett språng när skyddet kom först. Och att tidigt göra en reform lite mindre räddade nästan hälften av dem som höll på att misslyckas, till liten kostnad för de andra.'
		},
		rests: model
	}
];

export const during = [
	{
		ask: {
			en: 'Is this hard because we are learning, or because something is being used up?',
			sv: 'Är det svårt för att vi håller på att lära oss, eller för att något håller på att ta slut?'
		},
		why: {
			en: 'In the reforms we looked at, queues, broken websites and unfamiliar rules got better with practice. Where money, harvests or credit kept shrinking, it did not pass by itself.',
			sv: 'I de reformer vi såg på blev köer, trasiga webbplatser och ovana regler bättre med övning. Där pengar, skördar eller kredit fortsatte att krympa gick det inte över av sig självt.'
		},
		rests: {
			en: 'real reforms, but only a few. This is our best guess',
			sv: 'verkliga reformer, men bara några få. Det här är vår bästa gissning'
		}
	},
	{
		ask: {
			en: 'Did something else happen at the same time?',
			sv: 'Hände något annat samtidigt?'
		},
		why: {
			en: 'A sign can be true and still point at the wrong cause. Look at places that had the same trouble without the reform.',
			sv: 'Ett tecken kan vara sant och ändå peka på fel orsak. Titta på platser som hade samma svårigheter utan reformen.'
		},
		rests: real
	},
	{
		ask: {
			en: 'What would it cost to wait another year, and what would it cost to stop?',
			sv: 'Vad skulle det kosta att vänta ett år till, och vad skulle det kosta att sluta?'
		},
		why: {
			en: 'Those who stop early lose reforms that would have worked. Those who wait to be sure may find that it is too late to turn back. There is no answer without a price.',
			sv: 'Den som slutar tidigt förlorar reformer som skulle ha fungerat. Den som väntar på att vara säker kan upptäcka att det är för sent att vända om. Det finns inget svar utan pris.'
		},
		rests: model
	}
];

// What can be seen of a reform that is failing, and whether it can still be undone (v0.11.3).
export const years = [1, 2, 3, 5];
export const clear = [65, 79, 94, 97]; // how many are secure: right in how many pairs of 100
export const saved = [97, 75, 54, 33]; // failing societies that recover if it is undone, of 100

export const choices = [
	{ key: 'on', name: { en: 'Keep going', sv: 'Fortsätt' } },
	{ key: 'change', name: { en: 'Change it', sv: 'Ändra den' } },
	{ key: 'back', name: { en: 'Turn back', sv: 'Vänd om' } }
];

export const cases = [
	{
		seen: {
			en: 'A new health insurance covers everyone. After half a year only 25 to 40% are satisfied with it.',
			sv: 'En ny sjukförsäkring gäller alla. Efter ett halvår är bara 25 till 40 % nöjda med den.'
		},
		name: { en: 'Taiwan, 1995', sv: 'Taiwan 1995' },
		then: {
			en: 'They kept going. After one year 60% were satisfied, after two years more than 70%. Deaths that care can prevent, which had almost stopped falling, then fell quickly for some years. The study cannot prove that the insurance was the cause.',
			sv: 'De fortsatte. Efter ett år var 60 % nöjda, efter två år mer än 70 %. Dödsfall som vård kan förhindra hade nästan slutat minska, men minskade sedan snabbt under några år. Studien kan inte bevisa att försäkringen var orsaken.'
		},
		sources: [
			['https://www.help.senate.gov/download/yeh1', { en: 'satisfaction', sv: 'nöjdhet' }],
			['https://doi.org/10.1186/1472-6963-10-225', { en: 'deaths', sv: 'dödsfall' }]
		]
	},
	{
		seen: {
			en: 'A state lowers its taxes to create jobs. In the first budget year its income tax is a quarter below that of comparable states, in the second almost half.',
			sv: 'En delstat sänker skatterna för att skapa jobb. Det första budgetåret är inkomstskatten en fjärdedel lägre än i jämförbara delstater, det andra nästan hälften.'
		},
		name: { en: 'Kansas, 2012', sv: 'Kansas 2012' },
		then: {
			en: 'They kept going. The gap stopped growing but did not close, and schools and other services were cut. Studies found no more jobs than in comparable states. After five years most of it was undone.',
			sv: 'De fortsatte. Avståndet slutade växa men försvann inte, och skolor och annan service fick skära ner. Studier fann inte fler jobb än i jämförbara delstater. Efter fem år togs det mesta tillbaka.'
		},
		sources: [
			['https://hayes.camden.rutgers.edu/files/kansas_paper.pdf', { en: 'taxes', sv: 'skatter' }],
			['https://jesmccloskey.github.io/pdf/mccloskey_kstax.pdf', { en: 'jobs', sv: 'jobb' }],
			[
				'https://taxpolicycenter.org/taxvox/brownback-tax-cut-experiment-ends-kansas',
				{ en: 'the end', sv: 'slutet' }
			]
		]
	},
	{
		seen: {
			en: 'Poor families get health insurance. A large, careful trial finds no effect on their health after ten months.',
			sv: 'Fattiga familjer får sjukförsäkring. Ett stort och noggrant försök hittar ingen effekt på deras hälsa efter tio månader.'
		},
		name: { en: 'Mexico, 2004', sv: 'Mexiko 2004' },
		then: {
			en: 'They kept going. The insurance had already saved many families from ruinous costs. About three years in, infant deaths in poor municipalities had fallen, by about a tenth. It was closed after 16 years, and the share of households without insurance nearly doubled, in the same years as the pandemic.',
			sv: 'De fortsatte. Försäkringen hade redan räddat många familjer från ruinerande kostnader. Efter ungefär tre år hade spädbarnsdödligheten i fattiga kommuner minskat, med omkring en tiondel. Den lades ner efter 16 år, och andelen hushåll utan försäkring nästan fördubblades, under samma år som pandemin.'
		},
		sources: [
			['https://gking.harvard.edu/files/pubpolforpoor.pdf', { en: 'the trial', sv: 'försöket' }],
			[
				'https://doi.org/10.3368/jhr.58.3.1117-9157R2',
				{ en: 'later effects', sv: 'senare effekter' }
			],
			[
				'https://doi.org/10.7189/jogh.13.06044',
				{ en: 'after it closed', sv: 'efter nedläggningen' }
			]
		]
	},
	{
		seen: {
			en: 'Every citizen gets a share of the country’s mining income in cash. Poverty is falling. But twice as much is paid out as the mines bring in.',
			sv: 'Varje medborgare får en del av landets gruvinkomster i kontanter. Fattigdomen minskar. Men dubbelt så mycket betalas ut som gruvorna ger.'
		},
		name: { en: 'Mongolia, 2010', sv: 'Mongoliet 2010' },
		then: {
			en: 'They borrowed the rest. Foreign public debt rose from 31 to 48% of the economy in two years, and the payments to everyone ended after two and a half. Payments for children came back.',
			sv: 'De lånade resten. Den offentliga utlandsskulden steg från 31 till 48 % av ekonomin på två år, och utbetalningarna till alla upphörde efter två och ett halvt. Utbetalningarna för barn kom tillbaka.'
		},
		sources: [
			[
				'https://s3.amazonaws.com/rgi-documents/0744e3abafa11c28ba597206418a67c0aea56aa5.pdf',
				{ en: 'study', sv: 'studie' }
			]
		]
	},
	{
		seen: {
			en: 'Having drugs for one’s own use stops being a crime. Within a year deaths from overdoses rise by 41%, against 13% in the whole country.',
			sv: 'Att ha narkotika för eget bruk slutar vara ett brott. Inom ett år ökar dödsfallen i överdoser med 41 %, mot 13 % i hela landet.'
		},
		name: { en: 'Oregon, 2021', sv: 'Oregon 2021' },
		then: {
			en: 'They turned back after three and a half years. But a very strong drug, fentanyl, had reached the state at the same time. One study had blamed the law. A later one that took fentanyl into account found no link between the law and the deaths. Not all researchers are convinced.',
			sv: 'De vände om efter tre och ett halvt år. Men en mycket stark drog, fentanyl, hade nått delstaten samtidigt. En studie hade lagt skulden på lagen. En senare, som räknade med fentanylet, fann inget samband mellan lagen och dödsfallen. Alla forskare är inte övertygade.'
		},
		sources: [
			['https://doi.org/10.1001/jamanetworkopen.2024.31612', { en: 'the study', sv: 'studien' }],
			[
				'https://www.scientificamerican.com/article/did-decriminalizing-drugs-such-as-fentanyl-cause-opioid-overdose-increase/',
				{ en: 'background', sv: 'bakgrund' }
			]
		]
	}
];
