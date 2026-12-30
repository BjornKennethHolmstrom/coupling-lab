// The themes of the pages /explorations and /findings, in the order in which they are shown.
// Every exploration belongs to one theme, usually with the newest first. The build stops if a new one has been forgotten here.
export const themes = [
	{
		key: 'setbacks',
		name: { en: 'When something goes wrong', sv: 'När något går fel' },
		about: {
			en: 'Someone loses their job or falls ill. Does it stay one problem, or does it spread to the home, the health and the family?',
			sv: 'Någon förlorar jobbet eller blir sjuk. Förblir det ett problem, eller sprider det sig till hemmet, hälsan och familjen?'
		},
		versions: ['v0.20', 'v0.9.2', 'v0.9.3', 'v0.2', 'v0.1']
	},
	{
		key: 'support',
		name: { en: 'Support and freedom', sv: 'Stöd och frihet' },
		about: {
			en: 'What does one have to do to get help, who decides, and is there room for those who live in another way?',
			sv: 'Vad måste man göra för att få hjälp, vem bestämmer, och finns det plats för den som lever på ett annat sätt?'
		},
		versions: ['v0.8.3', 'v0.8.1', 'v0.7.1', 'v0.4', 'v0.3']
	},
	{
		key: 'care',
		name: { en: 'Care, homes and children', sv: 'Omsorg, hem och barn' },
		about: {
			en: 'What is nearest to us: who looks after whom, how we live, and what children take with them.',
			sv: 'Det som är närmast oss: vem som tar hand om vem, hur vi bor och vad barnen får med sig.'
		},
		versions: ['v0.21.1', 'v0.21', 'v0.12', 'v0.9.1', 'v0.9', 'v0.8.2']
	},
	{
		key: 'nature',
		name: { en: 'Nature and what we share', sv: 'Naturen och det vi delar' },
		about: {
			en: 'Forests, water, tools and gardens: what happens to what belongs to nobody or to all?',
			sv: 'Skog, vatten, verktyg och trädgårdar: vad händer med det som tillhör ingen eller alla?'
		},
		versions: ['v0.26', 'v0.25', 'v0.23', 'v0.22', 'v0.10.1', 'v0.10', 'v0.6.1', 'v0.5']
	},
	{
		key: 'money',
		name: { en: 'What money can do', sv: 'Vad pengar kan göra' },
		about: {
			en: 'Money can be promised to everyone. But is there enough food, housing and work behind it?',
			sv: 'Pengar kan lovas till alla. Men finns det tillräckligt med mat, bostäder och arbete bakom dem?'
		},
		versions: ['v0.6.2', 'v0.6', 'v0.5.2', 'v0.5.1', 'v0.4.1']
	},
	{
		key: 'sharing',
		name: { en: 'Who owns and who pays', sv: 'Vem som äger och vem som betalar' },
		about: {
			en: 'Homes, debts, companies and taxes: if we share more, who gains, who loses and who can leave?',
			sv: 'Hem, skulder, företag och skatter: om vi delar mer, vem vinner, vem förlorar och vem kan lämna landet?'
		},
		versions: ['v0.24', 'v0.17.1', 'v0.17', 'v0.16', 'v0.15', 'v0.14', 'v0.13']
	},
	{
		key: 'change',
		name: { en: 'How change happens', sv: 'Hur förändring går till' },
		about: {
			en: 'From one system to another: what is seen too late, when to give up, and what people vote to keep.',
			sv: 'Från ett system till ett annat: vad man ser för sent, när man bör ge upp och vad människor röstar för att behålla.'
		},
		versions: ['v0.18', 'v0.11.3', 'v0.11.2', 'v0.11.1', 'v0.11']
	},
	{
		key: 'trust',
		name: { en: 'Can we trust the answers?', sv: 'Går svaren att lita på?' },
		about: {
			en: 'Here we test the model itself: against other numbers, other ideas and real Sweden.',
			sv: 'Här prövar vi själva modellen: mot andra siffror, andra idéer och det verkliga Sverige.'
		},
		versions: ['v0.19', 'v0.8', 'v0.7']
	}
];
