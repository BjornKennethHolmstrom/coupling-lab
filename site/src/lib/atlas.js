// The Structural Systems Atlas, page one. Plain words here; the numbers come from
// atlas-results.json, which model/atlas.py writes (copy v093_atlas.json here after a new run),
// and fingerprints.json, which model/fingerprints.py writes (copy v020_atlas.json here).
// The `key`s are the names used by the model. Each text has en and sv versions.

export const setbacks = [
	{
		key: 'job loss',
		name: { en: 'you lose your job', sv: 'man förlorar jobbet' },
		reading: {
			en: 'Costs about two months of basic security with Swedish-style rules. A job guarantee takes away most of that and a basic income nearly all. Trusting people’s own word takes away about a third.',
			sv: 'Kostar ungefär två månader av grundtrygghet med regler i svensk stil. En jobbgaranti tar bort det mesta av det och en basinkomst nästan allt. Att lita på människors eget ord tar bort ungefär en tredjedel.'
		}
	},
	{
		key: 'illness',
		name: { en: 'you fall ill', sv: 'man blir sjuk' },
		reading: {
			en: 'With sick pay, an illness stays mostly an illness. Without it, the income lost is almost three times as large, and it begins to eat into basic security.',
			sv: 'Med sjukpenning förblir sjukdomen till största delen en sjukdom. Utan den blir inkomstförlusten nästan tre gånger så stor, och den börjar tära på grundtryggheten.'
		}
	},
	{
		key: 'care need',
		name: { en: 'a relative needs care', sv: 'en anhörig behöver vård' },
		reading: {
			en: 'Takes time and income rather than security. Where families have to carry the care themselves, they lose about twice as much income.',
			sv: 'Tar tid och inkomst snarare än trygghet. Där familjerna själva får bära omsorgen förlorar de ungefär dubbelt så mycket inkomst.'
		}
	},
	{
		key: 'lost home',
		name: { en: 'you lose your home', sv: 'man förlorar hemmet' },
		reading: {
			en: 'The hardest blow in all nine. Getting a new home at once helps most. Money without conditions does not help here.',
			sv: 'Det hårdaste slaget i alla nio. Att få ett nytt hem direkt hjälper mest. Pengar utan villkor hjälper inte här.'
		}
	},
	{
		key: 'recession',
		name: { en: 'a recession comes', sv: 'det blir lågkonjunktur' },
		reading: {
			en: 'One job in ten disappears at once, and these are the people who lose theirs. In our model it hurts about as much as an ordinary job loss. A long and deep recession may be another matter; we have not tried one.',
			sv: 'Vart tionde jobb försvinner på en gång, och det här är de som förlorar sitt. I vår modell gör det ungefär lika ont som att förlora jobbet annars. En lång och djup lågkonjunktur kan vara en annan sak; den har vi inte prövat.'
		}
	}
];

export const troubles = [
	{ key: 'not secure', name: { en: 'Not secure', sv: 'Otrygg' } },
	{ key: 'ill or exhausted', name: { en: 'Ill or worn out', sv: 'Sjuk eller utmattad' } },
	{ key: 'too long days', name: { en: 'Too long days', sv: 'För långa dagar' } },
	{ key: 'income lost', name: { en: 'Income lost', sv: 'Förlorad inkomst' } }
];

// `basis`: how much the entry rests on. `prediction`: what would show that we are wrong.
export const entries = [
	{
		key: 'Swedish-like',
		name: { en: 'Swedish-style rules', sv: 'Regler i svensk stil' },
		what: {
			en: 'Unemployment insurance, sick pay, and support with demands to look for work.',
			sv: 'A-kassa, sjukpenning och ett försörjningsstöd med krav på att söka arbete.'
		},
		basis: {
			en: 'Fitted to eighteen Swedish figures and six real trials.',
			sv: 'Anpassat till arton svenska siffror och sex verkliga försök.'
		},
		prediction: {
			en: 'Losing the home does more lasting harm than losing the job, also three years later.',
			sv: 'Att förlora hemmet gör mer bestående skada än att förlora jobbet, även tre år senare.'
		},
		version: 'v0.8'
	},
	{
		key: 'stricter demands',
		name: { en: 'Stricter demands', sv: 'Strängare krav' },
		what: {
			en: 'Ill people have to look for work too, and a missed demand costs three months of support.',
			sv: 'Även sjuka måste söka arbete, och ett missat krav kostar tre månaders stöd.'
		},
		basis: {
			en: 'The Swedish-style society with one change. Real evidence on the effects is thin.',
			sv: 'Samhället i svensk stil med en ändring. De verkliga beläggen för effekterna är tunna.'
		},
		prediction: {
			en: 'More people are ill or exhausted, but not more are in work.',
			sv: 'Fler är sjuka eller utmattade, men inte fler arbetar.'
		},
		version: 'v0.8.3'
	},
	{
		key: 'families carry the care',
		name: { en: 'Families carry the care', sv: 'Familjerna bär omsorgen' },
		what: {
			en: 'No public preschool, no paid parental leave and very little public elder care.',
			sv: 'Ingen offentlig förskola, ingen föräldrapenning och mycket lite offentlig äldreomsorg.'
		},
		basis: {
			en: 'How people respond is fitted to Sweden. A society this different is an extrapolation.',
			sv: 'Hur människor reagerar är anpassat till Sverige. Ett så annorlunda samhälle är en gissning utifrån det.'
		},
		prediction: {
			en: 'When a parent grows frail, the one who helps loses about twice as much income as in Sweden.',
			sv: 'När en förälder blir skör förlorar den som hjälper ungefär dubbelt så mycket inkomst som i Sverige.'
		},
		version: 'v0.9'
	},
	{
		key: 'Housing First',
		name: { en: 'Housing First', sv: 'Bostad först' },
		what: {
			en: 'Someone who loses their home gets a new one without having to get well first.',
			sv: 'Den som förlorar hemmet får ett nytt utan att först behöva bli frisk.'
		},
		basis: {
			en: 'Agrees with four real trials, after we had corrected our hopes for health.',
			sv: 'Stämmer med fyra verkliga försök, sedan vi rättat våra förhoppningar om hälsan.'
		},
		prediction: {
			en: 'People are housed much sooner, but hardly more of them find work.',
			sv: 'Människor får bostad mycket tidigare, men knappt fler får arbete.'
		},
		version: 'v0.8.2'
	},
	{
		key: 'Hearts to carers',
		name: { en: 'A local currency for care', sv: 'En lokal valuta för omsorg' },
		what: {
			en: 'Those who carry most care get Hearts to buy help with. Helpers are paid in ordinary money.',
			sv: 'De som bär mest omsorg får Hearts att köpa hjälp för. De som hjälper får betalt i vanliga pengar.'
		},
		basis: {
			en: 'Mostly guesses. Nobody has tried it, and the idea is our own.',
			sv: 'Mest gissningar. Ingen har prövat det, och idén är vår egen.'
		},
		prediction: {
			en: 'Without money for the helpers, such a currency never gives more than a few minutes of help per inhabitant and week.',
			sv: 'Utan pengar till dem som hjälper ger en sådan valuta aldrig mer än några minuters hjälp per invånare och vecka.'
		},
		version: 'v0.9.1'
	},
	{
		key: 'own word is enough',
		name: { en: 'One’s own word is enough', sv: 'Ens eget ord räcker' },
		what: {
			en: 'A plan of one’s own, such as care, study or art, counts instead of looking for work.',
			sv: 'En egen plan, som omsorg, studier eller konst, godtas i stället för att söka arbete.'
		},
		basis: {
			en: 'Partly supported by Dutch trials. How many have a calling of their own is a guess.',
			sv: 'Stöds delvis av nederländska försök. Hur många som har ett eget kall är en gissning.'
		},
		prediction: {
			en: 'Fewer become ill after losing a job, and about one in twenty leaves paid work.',
			sv: 'Färre blir sjuka efter att ha förlorat jobbet, och ungefär en av tjugo lämnar lönearbetet.'
		},
		version: 'v0.8.3'
	},
	{
		key: 'job guarantee',
		name: { en: 'A job guarantee', sv: 'En jobbgaranti' },
		what: {
			en: 'Everyone who looks for work and is well enough can have a public job.',
			sv: 'Alla som söker arbete och är friska nog kan få ett offentligt jobb.'
		},
		basis: {
			en: 'The cost comes from a small Austrian pilot. The effects are the model’s own.',
			sv: 'Kostnaden kommer från ett litet försök i Österrike. Effekterna är modellens egna.'
		},
		prediction: {
			en: 'Losing a job hardly makes people ill any more, although they lose almost as much income.',
			sv: 'Att förlora jobbet gör knappt människor sjuka längre, trots att de förlorar nästan lika mycket inkomst.'
		},
		version: 'v0.8.3'
	},
	{
		key: 'full basic income',
		name: { en: 'A full basic income', sv: 'En full basinkomst' },
		what: {
			en: 'Money for almost all basic needs to everyone, without conditions, paid for with high taxes.',
			sv: 'Pengar till nästan alla grundbehov åt alla, utan villkor, betalt med hög skatt.'
		},
		basis: {
			en: 'Agrees with small trials. A full one has never been tried, and in 7% of our versions of the model the economy cannot bear it.',
			sv: 'Stämmer med små försök. En full har aldrig prövats, och i 7 % av våra varianter av modellen klarar ekonomin den inte.'
		},
		prediction: {
			en: 'Clearly fewer people do paid work, and those who lose their home are no better off.',
			sv: 'Tydligt färre lönearbetar, och de som förlorar hemmet får det inte bättre.'
		},
		version: 'v0.8.1'
	},
	{
		key: 'no sick pay',
		name: { en: 'Without sick pay', sv: 'Utan sjukpenning' },
		what: {
			en: 'Those who fall ill lose their pay, and can lose their job. Other support remains.',
			sv: 'Den som blir sjuk förlorar sin lön och kan förlora jobbet. Övrigt stöd finns kvar.'
		},
		basis: {
			en: 'Resembles what has been seen after hospital stays in the Netherlands and the United States, though it was not fitted to that. How many lose their job is a guess.',
			sv: 'Liknar vad man sett efter sjukhusvistelser i Nederländerna och USA, trots att det inte anpassats till det. Hur många som förlorar jobbet är en gissning.'
		},
		prediction: {
			en: 'More people are ill, and about as much is produced, although many go to work ill.',
			sv: 'Fler är sjuka, och det produceras ungefär lika mycket, trots att många går sjuka till jobbet.'
		},
		version: 'v0.9.3'
	}
];

// The coupling fingerprints (v0.20): areas of life, and the setback that begins in each of them.
export const areas = [
	{
		name: { en: 'work', sv: 'arbete' },
		setback: { en: 'You lose your job', sv: 'Man förlorar jobbet' }
	},
	{
		name: { en: 'money', sv: 'pengar' },
		setback: { en: 'You get a large bill', sv: 'Man får en stor räkning' }
	},
	{
		name: { en: 'home', sv: 'hem' },
		setback: { en: 'You lose your home', sv: 'Man förlorar hemmet' }
	},
	{
		name: { en: 'health', sv: 'hälsa' },
		setback: { en: 'You fall ill', sv: 'Man blir sjuk' }
	},
	{
		name: { en: 'time', sv: 'tid' },
		setback: { en: 'A relative needs care', sv: 'En anhörig behöver vård' }
	}
];

// A tenth society, only for comparison: it has no entry of its own yet.
export const noNet = {
	key: 'hardly any safety net',
	name: { en: 'Hardly any safety net', sv: 'Knappt något skyddsnät' }
};

export const next = [
	{
		en: 'What the nine sets of rules do to nature, to children who grow up in them, and to debts and ownership. The model has learnt all this since the table was made (v0.10 to v0.17), and there is an exploration of each, but the table has not been run again with it.',
		sv: 'Vad de nio uppsättningarna regler gör med naturen, med barn som växer upp i dem, och med skulder och ägande. Allt detta har modellen lärt sig sedan tabellen gjordes (v0.10 till v0.17), och det finns en utforskning av var och en, men tabellen har inte körts om med det.'
	},
	{
		en: 'The same table under rival ideas of how people and companies behave (v0.19).',
		sv: 'Samma tabell med rivaliserande idéer om hur människor och företag beter sig (v0.19).'
	}
];
