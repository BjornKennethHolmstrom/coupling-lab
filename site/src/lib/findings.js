// What we think we know, after all versions so far: the page /findings.
// After a new version: go through the list, move what no longer stands, and say why.
export const kinds = {
	holds: {
		sign: '●',
		color: 'text-emerald-700',
		name: { en: 'Still stands', sv: 'Står kvar' },
		means: {
			en: 'We have tried to break it, by changing the numbers and often also the ideas behind them, and it held.',
			sv: 'Vi har försökt välta det, genom att ändra siffrorna och ofta också idéerna bakom dem, och det höll.'
		}
	},
	changed: {
		sign: '◆',
		color: 'text-amber-700',
		name: { en: 'Changed our minds', sv: 'Vi ändrade oss' },
		means: {
			en: 'There was something in it, but not as we first said. This is what we think now.',
			sv: 'Det låg något i det, men inte så som vi först sa. Så här tror vi nu.'
		}
	},
	open: {
		sign: '○',
		color: 'text-sky-700',
		name: { en: 'Depends on what we assume', sv: 'Beror på vad vi antar' },
		means: {
			en: 'Two reasonable ideas of how people behave give different answers. Only studies of real people can settle it.',
			sv: 'Två rimliga idéer om hur människor beter sig ger olika svar. Bara studier av verkliga människor kan avgöra det.'
		}
	},
	fell: {
		sign: '✕',
		color: 'text-rose-700',
		name: { en: 'Fell', sv: 'Föll' },
		means: {
			en: 'We said it or believed it, and the model did not bear it out.',
			sv: 'Vi sa det eller trodde det, och modellen höll inte med.'
		}
	}
};

// By theme (see themes.js)
export const findings = {
	setbacks: [
		{
			kind: 'holds',
			claim: {
				en: 'The same setback spreads further under some rules than under others.',
				sv: 'Samma motgång sprider sig längre med vissa regler än med andra.'
			},
			why: {
				en: 'This is the idea that the lab began with. It has held in every version since, also when all numbers were changed at once, and after the model was fitted to Sweden.',
				sv: 'Det är tanken som labbet började med. Den har hållit i varje version sedan dess, också när alla siffror ändrades på en gång och efter att modellen anpassats till Sverige.'
			},
			versions: ['v0.1', 'v0.7', 'v0.9.2']
		},
		{
			kind: 'holds',
			claim: { en: 'No set of rules is good at everything.', sv: 'Inga regler är bra på allt.' },
			why: {
				en: 'A job guarantee and a basic income almost stop a lost job from spreading. But a basic income does nothing for someone who loses their home. There, a new home at once helps most, as real trials have also found.',
				sv: 'En jobbgaranti och en basinkomst stoppar nästan helt ett förlorat jobb från att sprida sig. Men en basinkomst gör ingenting för den som förlorar sitt hem. Där hjälper ett nytt hem direkt mest, och det har också verkliga försök visat.'
			},
			versions: ['v0.8.2', 'v0.9.2']
		},
		{
			kind: 'holds',
			claim: {
				en: 'There are two ways to protect someone: make the trouble shorter, or stop it from spreading.',
				sv: 'Det finns två sätt att skydda någon: göra svårigheterna kortare, eller hindra dem från att sprida sig.'
			},
			why: {
				en: 'A job guarantee does the first and a basic income the second. To find it we needed a measure of how far a setback spreads. We have tried it with other numbers, but not yet with other ideas or real data.',
				sv: 'En jobbgaranti gör det första och en basinkomst det andra. För att se det behövde vi ett mått på hur långt en motgång sprider sig. Vi har prövat det med andra siffror, men ännu inte med andra idéer eller verkliga data.'
			},
			versions: ['v0.20', 'v0.21']
		},
		{
			kind: 'changed',
			claim: {
				en: 'With rules like Sweden’s, a lost job leads to about two extra months of trouble.',
				sv: 'Med regler som liknar Sveriges leder ett förlorat jobb till ungefär två extra månader av svårigheter.'
			},
			why: {
				en: 'We first said about forty. That society had demands harsher than any real one, and changing the numbers never showed it. Real figures did.',
				sv: 'Först sa vi ungefär fyrtio. Det samhället hade hårdare krav än något verkligt, och det märktes aldrig när vi ändrade siffrorna. Det gjorde verkliga uppgifter.'
			},
			versions: ['v0.7.1', 'v0.8']
		}
	],
	support: [
		{
			kind: 'holds',
			claim: {
				en: 'Much of the harm in support systems comes from demands that those who need help most cannot meet.',
				sv: 'Mycket av skadan i stödsystem kommer av krav som de som mest behöver hjälp inte klarar.'
			},
			why: {
				en: 'People who are ill or worn out miss a demand, lose support, and get worse. How large the harm is depends on how strict the rules are: with rules like Sweden’s it is much smaller than where the ill also have to prove that they look for work.',
				sv: 'Människor som är sjuka eller utslitna missar ett krav, förlorar stödet och mår sämre. Hur stor skadan är beror på hur stränga reglerna är: med regler som liknar Sveriges är den mycket mindre än där också sjuka måste visa att de söker jobb.'
			},
			versions: ['v0.7.1', 'v0.8']
		},
		{
			kind: 'holds',
			claim: {
				en: 'Who decides whose path counts matters as much as the rule itself.',
				sv: 'Vem som avgör vems väg som räknas betyder lika mycket som själva regeln.'
			},
			why: {
				en: 'When an official decides, those whose path is easy to show gain, and those whose path is hard to show gain almost nothing. When one’s own word is enough, both gain. Then somewhat fewer are in paid work.',
				sv: 'När en tjänsteman avgör vinner de vars väg är lätt att visa, och de vars väg är svår att visa vinner nästan ingenting. När ens eget ord räcker vinner båda. Då är något färre i betalt arbete.'
			},
			versions: ['v0.8.1', 'v0.8.3']
		},
		{
			kind: 'changed',
			claim: {
				en: 'A basic income that is the same for everyone is worth less for those who live alone.',
				sv: 'En basinkomst som är lika för alla är mindre värd för den som bor ensam.'
			},
			why: {
				en: 'We used to say that a full basic income stops nearly all trouble from spreading. That is so for couples, but less for those who live alone, since a home of one’s own costs more. If it is higher for them it holds for both.',
				sv: 'Vi brukade säga att en full basinkomst hindrar nästan alla svårigheter från att sprida sig. Så är det för par, men mindre för den som bor ensam, eftersom ett eget hem kostar mer. Om den är högre för dem gäller det för båda.'
			},
			versions: ['v0.21']
		},
		{
			kind: 'open',
			claim: {
				en: 'How many work less when they get money without conditions?',
				sv: 'Hur många arbetar mindre när de får pengar utan villkor?'
			},
			why: {
				en: 'Much depends on this, and real trials have only lasted some years. In the model fewer work with a basic income. In Alaska a yearly dividend to everyone [did not lower employment](https://doi.org/10.1257/pol.20190299).',
				sv: 'Mycket beror på det, och verkliga försök har bara varat i några år. I modellen arbetar färre med en basinkomst. I Alaska [minskade inte sysselsättningen](https://doi.org/10.1257/pol.20190299) av en årlig utdelning till alla.'
			},
			versions: ['v0.8', 'v0.15', 'v0.19']
		},
		{
			kind: 'fell',
			claim: {
				en: 'We believed that a base for everyone would free people from having to ask for help.',
				sv: 'Vi trodde att en bas för alla skulle befria människor från att be om hjälp.'
			},
			why: {
				en: 'More people asked, not fewer, when other support was there to fill it up.',
				sv: 'Fler bad om hjälp, inte färre, när annat stöd fanns för att fylla på.'
			},
			versions: ['v0.15']
		}
	],
	care: [
		{
			kind: 'holds',
			claim: {
				en: 'Where the safety net is thin, the partner is the safety net.',
				sv: 'Där skyddsnätet är tunt är partnern skyddsnätet.'
			},
			why: {
				en: 'With hardly any support the partner pays more than six times as much as support does when someone loses a job. Those who live alone have the most trouble, and so do those whose partner has no work either. What the partner earns hardly matters. We have tried it with other numbers and with partners who resemble each other, but not yet with couples who do not share.',
				sv: 'Med knappt något stöd betalar partnern mer än sex gånger så mycket som stödet gör när någon förlorar jobbet. De som lever ensamma får mest svårigheter, och de vars partner inte heller har arbete. Vad partnern tjänar spelar knappt någon roll. Vi har prövat det med andra siffror och med partner som liknar varandra, men ännu inte med par som inte delar.'
			},
			versions: ['v0.21', 'v0.21.1']
		},
		{
			kind: 'holds',
			claim: {
				en: 'Without a safety net, insecurity is passed on from parents to children. With one it hardly is.',
				sv: 'Utan skyddsnät går otrygghet i arv från föräldrar till barn. Med ett skyddsnät gör den det knappt.'
			},
			why: {
				en: 'The harm is slow: nothing special can be seen for thirty years. How strongly childhood marks people is partly a guess.',
				sv: 'Skadan är långsam: på trettio år märks inget särskilt. Hur starkt barndomen präglar människor är delvis en gissning.'
			},
			versions: ['v0.12']
		},
		{
			kind: 'changed',
			claim: {
				en: 'A home at once gives people a home, but hardly better health.',
				sv: 'Ett hem direkt ger människor ett hem, men knappt bättre hälsa.'
			},
			why: {
				en: 'Our model had promised a large gain in health. The trials did not find one, and we corrected it.',
				sv: 'Vår modell hade lovat att hälsan skulle bli mycket bättre. Det såg man inte i försöken, och vi rättade modellen.'
			},
			versions: ['v0.8.2']
		}
	],
	nature: [
		{
			kind: 'holds',
			claim: {
				en: 'Limits from the start protect nature for a small price. Late ones cost people more.',
				sv: 'Gränser från början skyddar naturen för ett litet pris. Sena kostar människor mer.'
			},
			why: {
				en: 'Without limits nature is worn down in a third of the versions after fifty years. With limits from the start, in none. Neighbours who agree on them do almost as well as officials. It held again when nature had to share the world with companies, trade and a krona.',
				sv: 'Utan gränser är naturen utsliten i en tredjedel av varianterna efter femtio år. Med gränser från början, i ingen. Grannar som kommer överens om dem klarar sig nästan lika bra som tjänstemän. Det höll igen när naturen fick dela värld med företag, handel och en krona.'
			},
			versions: ['v0.10', 'v0.22']
		},
		{
			kind: 'open',
			claim: {
				en: 'Do people vote to keep what protects nature?',
				sv: 'Röstar människor för att behålla det som skyddar naturen?'
			},
			why: {
				en: 'It depends on how many want it from the start, and on whether people get used to it. With 50 of 100 for it, it lasts in 87 societies of 100 if they do and in 13 if they do not. Congestion charges and smoking bans suggest that they do, but how much is our guess.',
				sv: 'Det beror på hur många som vill ha det från början, och på om människor vänjer sig. Med 50 av 100 för det håller det i 87 samhällen av 100 om de gör det och i 13 om de inte gör det. Trängselskatter och rökförbud tyder på att de gör det, men hur mycket är vår gissning.'
			},
			versions: ['v0.22', 'v0.23']
		},
		{
			kind: 'open',
			claim: {
				en: 'When nature is worn down, do the poorest lose the most health?',
				sv: 'När naturen slits ut, är det de fattigaste som förlorar mest hälsa?'
			},
			why: {
				en: 'Yes in our model: 2.2 more of 100 in poor health in the poorest fifth, 0.1 in the best-off tenth. A study of England found the same direction. But most research on nature and health only follows people, so we cannot be sure what causes what.',
				sv: 'Ja i vår modell: 2,2 fler av 100 med dålig hälsa i den fattigaste femtedelen, 0,1 i den bäst ställda tiondelen. En studie av England visade åt samma håll. Men den mesta forskningen om natur och hälsa följer bara människor, så vi kan inte vara säkra på vad som orsakar vad.'
			},
			versions: ['v0.23']
		},
		{
			kind: 'fell',
			claim: {
				en: 'We hoped that love of nature would be enough to save it.',
				sv: 'Vi hoppades att kärleken till naturen skulle räcka för att rädda den.'
			},
			why: {
				en: 'Love keeps nature where it thrives. Where it thins out, people care less for what they no longer meet, and nature is lost somewhat more often than without it. What helps there is that people notice what is disappearing. How strong either is in real people we do not know.',
				sv: 'Kärleken håller naturen kvar där den mår bra. Där den glesnar bryr sig människor mindre om det de inte längre möter, och naturen går förlorad något oftare än utan den. Det som hjälper där är att människor märker vad som försvinner. Hur stark någon av dem är hos verkliga människor vet vi inte.'
			},
			versions: ['v0.23']
		},
		{
			kind: 'open',
			claim: {
				en: 'How much of what we spare here is taken somewhere else?',
				sv: 'Hur mycket av det vi sparar här tas någon annanstans?'
			},
			why: {
				en: 'About a third in our model, but that is mostly what we put in, from studies that disagree. What the model adds is that trade hides the harm: where nature at home is worn down, people buy from others and hardly notice. If we limit what we use, and not only what we take here, 85 to 90 of each 100 are spared in the world, and a little more with both.',
				sv: 'Ungefär en tredjedel i vår modell, men det är mest det vi har lagt in, från studier som är oense. Det modellen tillför är att handeln döljer skadan: där naturen hemma är utsliten köper människor av andra och märker det knappt. Om vi begränsar det vi använder, och inte bara det vi tar här, sparas 85 till 90 av varje 100 i världen, och lite mer med båda.'
			},
			versions: ['v0.22', 'v0.25']
		},
		{
			kind: 'open',
			claim: {
				en: 'Can we use half as much of nature and still live well?',
				sv: 'Kan vi använda hälften så mycket av naturen och ändå leva gott?'
			},
			why: {
				en: 'In our model yes, and those who have least even gain if what it costs to use nature is shared alike. A third is much harder. When people get richer and want more, half costs a fifth of the goods they could have had, though they still have more than today in four combinations of numbers out of five. Then the work has to be shared, too, or many are left without it. And it rests on goods taking a little less of nature every year by themselves.',
				sv: 'I vår modell ja, och de som har minst vinner till och med om det som det kostar att använda natur delas lika. En tredjedel är mycket svårare. När människor blir rikare och vill ha mer kostar hälften en femtedel av de varor de kunde ha haft, men de har ändå mer än i dag i fyra kombinationer av siffror av fem. Då måste arbetet delas också, annars blir många utan. Och det vilar på att varor tar lite mindre av naturen för varje år av sig själva.'
			},
			versions: ['v0.25', 'v0.26']
		},
		{
			kind: 'open',
			claim: {
				en: 'When people get richer, do they get nearer to enough?',
				sv: 'När människor blir rikare, kommer de närmare det som är nog?'
			},
			why: {
				en: 'Only a little in our model, since what they call enough moves almost as fast. It does so even if nobody compares or is shown anything, because each generation starts from what is usual when it grows up. That is mostly built on how people differ at one point in time, and on our own guess about the young. What we trust more is what follows from it: a gain becomes either goods or time, and a shorter week for all decides more than anything else we tried.',
				sv: 'Bara lite i vår modell, eftersom det de kallar nog flyttar sig nästan lika fort. Det gör det även om ingen jämför sig eller får något visat för sig, för varje generation börjar med det som är vanligt när den växer upp. Det bygger mest på hur människor skiljer sig åt vid en viss tid, och på vår egen gissning om de unga. Det vi litar mer på är vad som följer av det: en vinst blir antingen varor eller tid, och en kortare arbetsvecka för alla avgör mer än något annat vi prövade.'
			},
			versions: ['v0.26']
		},
		{
			kind: 'fell',
			claim: {
				en: 'We believed that old figures would be the great danger for nature.',
				sv: 'Vi trodde att gamla siffror skulle vara den stora faran för naturen.'
			},
			why: {
				en: 'Limits protected nature even with surveys ten years old. What did harm was to believe that there was more left than there was.',
				sv: 'Gränser skyddade naturen även när mätningarna var tio år gamla. Det som skadade var att tro att det fanns mer kvar än det gjorde.'
			},
			versions: ['v0.11']
		}
	],
	money: [
		{
			kind: 'holds',
			claim: {
				en: 'Money cannot give people what has not been made.',
				sv: 'Pengar kan inte ge människor det som inte har tillverkats.'
			},
			why: {
				en: 'Where more was promised than could be made, prices ran away, however it was paid for. This is nearly a law of arithmetic, but it is easy to forget: several of our early successes were illusions.',
				sv: 'Där mer lovades än som kunde tillverkas skenade priserna, hur det än betalades. Det är nästan ren räkning, men det är lätt att glömma: flera av våra tidiga framgångar var illusioner.'
			},
			versions: ['v0.5.2', 'v0.6', 'v0.13']
		},
		{
			kind: 'holds',
			claim: {
				en: 'A right to a job saves most of the work that is lost in a slump.',
				sv: 'En rätt till jobb räddar det mesta av arbetet som går förlorat i en svacka.'
			},
			why: {
				en: 'About four fifths, also after we had corrected how pay is set. What such jobs would be worth to those who have them is not in the model.',
				sv: 'Ungefär fyra femtedelar, också efter att vi rättat hur löner sätts. Vad sådana jobb skulle vara värda för dem som har dem finns inte i modellen.'
			},
			versions: ['v0.14', 'v0.19']
		},
		{
			kind: 'fell',
			claim: {
				en: 'We believed that a lean economy makes too little for a basic income.',
				sv: 'Vi trodde att en mager ekonomi tillverkar för lite för en basinkomst.'
			},
			why: {
				en: 'It was our own tax rule that caused the shortage. It fought rising prices by taxing until people stopped working.',
				sv: 'Det var vår egen skatteregel som orsakade bristen. Den bekämpade stigande priser genom att höja skatten tills människor slutade arbeta.'
			},
			versions: ['v0.6', 'v0.6.2']
		},
		{
			kind: 'fell',
			claim: {
				en: 'We said that fewer jobs are lost in a slump when money is limited by real resources and not by a budget.',
				sv: 'Vi sa att färre jobb går förlorade i en svacka när pengarna begränsas av verkliga resurser och inte av en budget.'
			},
			why: {
				en: 'It was never clear over ten years. When we corrected how pay is set it held in only 12 of 24 combinations, which is as good as chance. What still stands is that it matters to act early, and that in ordinary times the choice between the two hardly shows.',
				sv: 'Över tio år var det aldrig tydligt. När vi rättade hur löner sätts höll det bara i 12 av 24 kombinationer, vilket är som slumpen. Det som står kvar är att det är viktigt att handla tidigt, och att valet mellan de två knappt märks i vanliga tider.'
			},
			versions: ['v0.13', 'v0.14', 'v0.19']
		}
	],
	sharing: [
		{
			kind: 'holds',
			claim: {
				en: 'A base for everyone makes the poorest more secure.',
				sv: 'En bas för alla gör de fattigaste tryggare.'
			},
			why: {
				en: 'Their time without secure basics is cut in about half. This held in all 24 combinations of numbers under each of six rival ideas about how people work, how pay is set, where rents go and what limits public money.',
				sv: 'Deras tid utan grundtrygghet blir ungefär hälften så lång. Det höll i alla 24 kombinationer av siffror med var och en av sex rivaliserande idéer om hur människor arbetar, hur löner sätts, vart hyrorna går och vad som begränsar offentliga pengar.'
			},
			versions: ['v0.15', 'v0.16', 'v0.19']
		},
		{
			kind: 'holds',
			claim: {
				en: 'A milder tax on low pay helps the lowest paid more than a flat tax.',
				sv: 'En mildare skatt på låg lön hjälper dem med lägst lön mer än en platt skatt.'
			},
			why: {
				en: 'About five percentage points more, under every rival idea that we tried. The well-paid then pay more.',
				sv: 'Ungefär fem procentenheter mer, med varje rivaliserande idé som vi prövade. De välbetalda betalar då mer.'
			},
			versions: ['v0.17', 'v0.19']
		},
		{
			kind: 'holds',
			claim: {
				en: 'Who owns the companies decides who is rich, but hardly who is secure.',
				sv: 'Vem som äger företagen avgör vem som är rik, men knappt vem som är trygg.'
			},
			why: {
				en: 'When everyone owns them the richest tenth have about 23% of all private wealth, not 42. Where a safety net exists it hardly changes how many are secure. For that it takes a base.',
				sv: 'När alla äger dem har den rikaste tiondelen ungefär 23 % av all privat förmögenhet, inte 42. Där det finns ett skyddsnät ändrar det knappt hur många som är trygga. För det behövs en bas.'
			},
			versions: ['v0.14', 'v0.15', 'v0.19']
		},
		{
			kind: 'holds',
			claim: {
				en: 'To share more has a price: people on average can buy a little less.',
				sv: 'Att dela mer har ett pris: människor kan i genomsnitt köpa lite mindre.'
			},
			why: {
				en: 'About 2% less when a base and a fund have grown, and about 1% if people work as much as before. Most of the loss falls on the best-off. This part is one that we would have liked not to find.',
				sv: 'Ungefär 2 % mindre när en bas och en fond har vuxit fram, och ungefär 1 % om människor arbetar lika mycket som förut. Det mesta av förlusten faller på de bäst ställda. Det här är ett resultat som vi gärna hade sluppit hitta.'
			},
			versions: ['v0.16', 'v0.19']
		},
		{
			kind: 'changed',
			claim: {
				en: 'The poorest gain far more in security than in money.',
				sv: 'De fattigaste vinner mycket mer i trygghet än i pengar.'
			},
			why: {
				en: 'Over the rest of their working lives they gain about 2 to 4% when a tax on work pays for a base that slowly grows. We had expected more, but the tax is taken from their pay, too. In seven of 24 combinations they gain nothing.',
				sv: 'Under resten av arbetslivet vinner de ungefär 2 till 4 % när en skatt på arbete betalar för en bas som växer långsamt. Vi hade väntat oss mer, men skatten tas också från deras lön. I sju av 24 kombinationer vinner de ingenting.'
			},
			versions: ['v0.16', 'v0.17.1', 'v0.19']
		},
		{
			kind: 'changed',
			claim: {
				en: 'That owners can leave the country matters less than we feared, but it decides which tax one can lean on.',
				sv: 'Att ägare kan lämna landet betyder mindre än vi fruktade, men det avgör vilken skatt man kan luta sig mot.'
			},
			why: {
				en: 'A high tax on profits works badly when it is easy to leave, and better if other countries do the same. We found on the way that our owners had borne every loss for four versions, because pay did not follow what people make.',
				sv: 'En hög skatt på vinster fungerar dåligt när det är lätt att lämna landet, och bättre om andra länder gör likadant. På vägen upptäckte vi att ägarna hade burit varje förlust i fyra versioner, eftersom lönen inte följde vad människor tillverkar.'
			},
			versions: ['v0.17.1']
		},
		{
			kind: 'open',
			claim: {
				en: 'Does a tax on land hurt the poorest?',
				sv: 'Drabbar en skatt på mark de fattigaste?'
			},
			why: {
				en: 'In v0.17 we said yes: many of them own their home, and it got cheaper the day the tax was decided. But that rests on buyers who think of the tax at once. If they do not, a tax on land is as good for the poorest as a tax on work. When Sweden cut its property tax in 2008, the prices of [most houses did not move](https://ifn.se/media/1ypfa304/wp1029.pdf). It helps the poor who own their home if the first part of the land under every home is free of tax.',
				sv: 'I v0.17 sa vi ja: många av dem äger sitt hem, och det blev billigare den dag skatten bestämdes. Men det bygger på att köpare tänker på skatten direkt. Om de inte gör det är en skatt på mark lika bra för de fattigaste som en skatt på arbete. När Sverige sänkte fastighetsskatten 2008 rörde sig priserna på [de flesta hus inte](https://ifn.se/media/1ypfa304/wp1029.pdf). För de fattiga som äger sitt hem hjälper det om den första delen av marken under varje hem är fri från skatt.'
			},
			versions: ['v0.17', 'v0.18', 'v0.19', 'v0.24']
		},
		{
			kind: 'fell',
			claim: {
				en: 'We believed that a land tax would be kinder if it waited for the next owner.',
				sv: 'Vi trodde att en markskatt skulle bli snällare om den väntade på nästa ägare.'
			},
			why: {
				en: 'Buyers know that the tax is coming and pay less, so homes lose as much value as if everyone were taxed at once. It only spares the owners of today if the buyers have not understood, and then the buyers pay twice.',
				sv: 'Köpare vet att skatten kommer och betalar mindre, så hemmen förlorar lika mycket i värde som om alla beskattades direkt. Dagens ägare slipper bara undan om köparna inte har förstått, och då betalar köparna två gånger.'
			},
			versions: ['v0.24']
		}
	],
	change: [
		{
			kind: 'holds',
			claim: {
				en: 'Whether a reform is failing can be told with certainty only when it is nearly too late.',
				sv: 'Om en reform är på väg att misslyckas kan man vara säker på först när det nästan är för sent.'
			},
			why: {
				en: 'The clearest sign became reliable after three years, and by then almost half of the failing societies could no longer be saved by turning back. Seventeen real reforms point the same way, but do not settle it.',
				sv: 'Det tydligaste tecknet blev pålitligt efter tre år, och då kunde nästan hälften av de samhällen där reformen misslyckades inte längre räddas genom att vända tillbaka. Sjutton verkliga reformer pekar åt samma håll, men avgör det inte.'
			},
			versions: ['v0.11.2', 'v0.11.3']
		},
		{
			kind: 'holds',
			claim: {
				en: 'The first elections matter most for whether a change survives.',
				sv: 'De första valen betyder mest för om en förändring överlever.'
			},
			why: {
				en: 'We tried five ideas of how people vote. In four of them changes were undone, and most of those (65 to 98%) were voted away within eight years. In the fifth, where everyone has an idea of what is enough, nothing was undone.',
				sv: 'Vi prövade fem idéer om hur människor röstar. I fyra av dem revs förändringar upp, och de flesta av dem (65 till 98 %) röstades bort inom åtta år. I den femte, där var och en har en idé om vad som är lagom, revs ingenting upp.'
			},
			versions: ['v0.18', 'v0.19']
		},
		{
			kind: 'open',
			claim: {
				en: 'Does what people can see last longer than what works in silence?',
				sv: 'Håller det som människor kan se längre än det som verkar i tysthet?'
			},
			why: {
				en: 'Yes under four of our five ideas of how people vote. A fund that nobody noticed was voted away in nearly every society, sometimes to come back. But if everyone has an idea of what is enough, a half measure of anything survives.',
				sv: 'Ja, med fyra av våra fem idéer om hur människor röstar. En fond som ingen märkte av röstades bort i nästan varje samhälle, och kom ibland tillbaka. Men om var och en har en idé om vad som är lagom överlever hälften av vad som helst.'
			},
			versions: ['v0.18', 'v0.19']
		},
		{
			kind: 'open',
			claim: {
				en: 'Does a change get stuck half-way?',
				sv: 'Fastnar en förändring på halva vägen?'
			},
			why: {
				en: 'Often, if people defend what they have out of habit. Not if they change each other’s minds by talking: then it was carried through in two societies of three, and disappeared in the third.',
				sv: 'Ofta, om människor av vana försvarar det de har. Inte om de får varandra att ändra sig genom att prata: då genomfördes den i två samhällen av tre och försvann i det tredje.'
			},
			versions: ['v0.18', 'v0.19']
		},
		{
			kind: 'fell',
			claim: {
				en: 'We believed that an institution could be caught in a trap of distrust.',
				sv: 'Vi trodde att en institution kunde fastna i en fälla av misstro.'
			},
			why: {
				en: 'Trust came back after a scandal, even when we made every link sixteen times as strong. The trap may still be real for problems that grow by themselves when nobody acts.',
				sv: 'Förtroendet kom tillbaka efter en skandal, även när vi gjorde varje samband sexton gånger så starkt. Fällan kan ändå finnas för problem som växer av sig själva när ingen gör något.'
			},
			versions: ['v0.11.1']
		}
	]
};
