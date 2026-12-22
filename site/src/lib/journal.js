// Short entries: discoveries, mistakes and changes of direction. Newest first.
// kind: 'discovery' | 'mistake' | 'direction'. Each text has en and sv versions.
export const journal = [
	{
		when: 'v0.8',
		kind: 'direction',
		title: {
			en: 'We had been comparing a guarantee with a caricature',
			sv: 'Vi hade jämfört en garanti med en karikatyr'
		},
		text: {
			en: 'For seven versions our guarantees looked splendid, partly because we compared them with a system harsher than any real one. Against Swedish-style rules the advantage is still there, but it is small, and it has a price in work that we had not seen. It is less exciting and more useful. The question has changed from “which system is best?” to “which protections do the work, and what do they cost?”',
			sv: 'I sju versioner såg våra garantier lysande ut, delvis för att vi jämförde dem med ett system hårdare än något verkligt. Mot regler i svensk stil finns fördelen kvar, men den är liten, och den har ett pris i arbete som vi inte hade sett. Det är mindre spännande och mer användbart. Frågan har ändrats från ”vilket system är bäst?” till ”vilka skydd gör nytta, och vad kostar de?”'
		}
	},
	{
		when: 'v0.7.1',
		kind: 'mistake',
		title: {
			en: 'Our means-tested society was harsher than any real one',
			sv: 'Vårt behovsprövade samhälle var hårdare än något verkligt'
		},
		text: {
			en: 'When we looked at who actually got help, the answer was almost no one, and one person in six ended up homeless. The model lets health fall to zero and hardly ever lets anyone recover. It has done so since the early versions, and it makes the differences between our societies look larger than they should. Varying our numbers did not reveal it, because every variation contained the same trap. Only comparing with the real world did.',
			sv: 'När vi tittade efter vem som faktiskt fick hjälp var svaret nästan ingen, och var sjätte person blev hemlös. Modellen låter hälsan sjunka till noll och låter nästan aldrig någon återhämta sig. Så har det varit sedan de tidiga versionerna, och det får skillnaderna mellan våra samhällen att se större ut än de borde. Att variera siffrorna avslöjade det inte, eftersom alla variationer innehöll samma fälla. Det gjorde först en jämförelse med verkligheten.'
		}
	},
	{
		when: 'v0.7',
		kind: 'discovery',
		title: {
			en: 'The conditions mattered more than the amount',
			sv: 'Villkoren betydde mer än beloppet'
		},
		text: {
			en: 'We had compared means-testing with a guarantee many times without noticing that they differ in several ways at once: the amount, the conditions, protection against eviction and access to health care. When we changed one thing at a time, a higher benefit with the same conditions helped surprisingly little. A low one without conditions helped a lot. This is what our model says with our usual numbers, not yet a fact about the world.',
			sv: 'Vi hade jämfört behovsprövning med en garanti många gånger utan att lägga märke till att de skiljer sig åt på flera sätt samtidigt: beloppet, villkoren, skyddet mot vräkning och tillgången till vård. När vi ändrade en sak i taget hjälpte ett högre bidrag med samma villkor förvånansvärt lite. Ett lågt utan villkor hjälpte mycket. Det är vad vår modell säger med våra vanliga siffror, ännu inte ett faktum om världen.'
		}
	},
	{
		when: 'v0.6.2',
		kind: 'mistake',
		title: {
			en: 'We blamed the economy for what our tax rule did',
			sv: 'Vi skyllde på ekonomin för det vår skatteregel gjorde'
		},
		text: {
			en: 'Two versions said that a lean economy cannot carry a basic income because it produces too little. But every run had started with an 80% tax. When we finally tried lower taxes, nearly everyone’s needs were met. An earlier version had already hinted at this, and we missed the contradiction. We now vary the starting point before we call something impossible.',
			sv: 'Två versioner sade att en knapp ekonomi inte kan bära en basinkomst eftersom den producerar för lite. Men varje körning hade börjat med 80 % skatt. När vi till slut prövade lägre skatter möttes nästan allas behov. En tidigare version hade redan antytt det, och vi missade motsägelsen. Nu varierar vi utgångsläget innan vi kallar något omöjligt.'
		}
	},
	{
		when: 'v0.6.1',
		kind: 'mistake',
		title: {
			en: 'Our shortfall measure hid what the commons protect',
			sv: 'Vårt bristmått dolde vad allmänningarna skyddar'
		},
		text: {
			en: 'We first measured shortages relative to what people buy on the market. But commons keep providing during a supply shock, so their protection disappeared from the numbers. We now measure shortfall against total need.',
			sv: 'Först mätte vi brist i förhållande till det människor köper på marknaden. Men allmänningar fortsätter att ge under en utbudschock, så deras skydd försvann ur siffrorna. Nu mäter vi bristen mot hela behovet.'
		}
	},
	{
		when: 'v0.6',
		kind: 'discovery',
		title: {
			en: 'A badly tuned rule is not the same as a bad idea',
			sv: 'En dåligt inställd regel är inte samma sak som en dålig idé'
		},
		text: {
			en: 'Our first version of functional finance reacted only to inflation, so it overshot. Rather than conclude that the idea fails, we retuned it to watch real capacity first, which is what its proponents actually propose.',
			sv: 'Vår första version av funktionell finansiering reagerade bara på inflationen och slog därför över. I stället för att dra slutsatsen att idén inte fungerar ställde vi om den till att först följa den verkliga kapaciteten, vilket är vad dess förespråkare faktiskt föreslår.'
		}
	},
	{
		when: 'v0.5.2',
		kind: 'direction',
		title: {
			en: 'Money is not the same as goods',
			sv: 'Pengar är inte samma sak som varor'
		},
		text: {
			en: 'A reviewer noticed that households could meet their needs with money even when not enough had been produced. Fixing that turned several earlier "successes" into illusions and set the direction for the monetary version.',
			sv: 'En granskare märkte att hushållen kunde möta sina behov med pengar även när det inte hade producerats tillräckligt. När vi rättade det blev flera tidigare "framgångar" illusioner, och det satte riktningen för versionen med pengar.'
		}
	},
	{
		when: 'v0.5',
		kind: 'mistake',
		title: {
			en: 'Shared work was ten times too productive',
			sv: 'Det gemensamma arbetet var tio gånger för produktivt'
		},
		text: {
			en: 'Our first commons made unpaid shared work far more productive than paid work, so every scenario looked wonderful. The result was built in. We replaced the numbers with housing-like orders of magnitude.',
			sv: 'Våra första allmänningar gjorde obetalt gemensamt arbete mycket mer produktivt än betalt arbete, så varje scenario såg underbart ut. Resultatet var inbyggt. Vi bytte ut siffrorna mot storleksordningar som liknar bostadsbyggande.'
		}
	},
	{
		when: 'v0.4.1',
		kind: 'mistake',
		title: {
			en: 'Four errors, all in the same direction',
			sv: 'Fyra fel, alla åt samma håll'
		},
		text: {
			en: 'Building the tax-financing version, we found four errors that all made generous guarantees look better than they should. Finding them changed our habits: we now look hardest at results we like.',
			sv: 'När vi byggde versionen med skattefinansiering hittade vi fyra fel som alla fick generösa garantier att se bättre ut än de borde. Det ändrade våra vanor: nu granskar vi hårdast de resultat vi tycker om.'
		}
	},
	{
		when: 'v0.4',
		kind: 'discovery',
		title: {
			en: 'Character mattered less than rules',
			sv: 'Karaktär betydde mindre än regler'
		},
		text: {
			en: 'We tested pessimistic and optimistic assumptions about how people respond to security. They barely changed the results. Whether the rules made people secure mattered far more.',
			sv: 'Vi prövade pessimistiska och optimistiska antaganden om hur människor reagerar på trygghet. De ändrade knappt resultaten. Om reglerna gjorde människor trygga betydde betydligt mer.'
		}
	},
	{
		when: 'v0.2',
		kind: 'direction',
		title: {
			en: 'From correlation to cause',
			sv: 'Från samvariation till orsak'
		},
		text: {
			en: 'The first version measured what follows a setback, not what it causes. From v0.2 every experiment runs twice, with and without the disturbance, sharing the same randomness.',
			sv: 'Den första versionen mätte vad som följer på ett bakslag, inte vad det orsakar. Från v0.2 körs varje experiment två gånger, med och utan störningen, med samma slumptal.'
		}
	}
];

export const kinds = {
	discovery: { en: 'discovery', sv: 'upptäckt' },
	mistake: { en: 'mistake', sv: 'misstag' },
	direction: { en: 'direction', sv: 'riktning' }
};
