<script>
	import { asset, resolve } from '$app/paths';
	import { site } from '#lib/site.js';
	import { explorations } from '#lib/explorations.js';
	import Deeper from '#lib/components/Deeper.svelte';
	import Rooms from '#lib/components/Rooms.svelte';
	import Zoomable from '#lib/components/Zoomable.svelte';
</script>

<h1>{site.question.sv}</h1>

<p class="lead">
	När någon förlorar jobbet, förblir det då ett pengaproblem? Eller sprider det sig: till bostaden,
	hälsan, familjen, känslan av vad som fortfarande är möjligt? Vi tror att svaret beror mindre på
	personen än på hur våra institutioner är sammankopplade.
</p>
<p class="text-sm text-stone-500">
	Pågående forskning. Senaste version: <a href={resolve('/explorations')}>
		{explorations[0].version}
	</a>.
</p>

<h2>Idén i en bild</h2>
<p>
	Tänk dig ett liv som ett antal rum: inkomst, bostad, hälsa, kraft att återhämta sig. I vissa
	samhällen står dörrarna mellan rummen vidöppna. En brand i ett rum sprider sig till resten. I
	andra finns branddörrar: förlorad inkomst kostar dig inte bostaden, och sjukdom kostar dig inte
	jobbet.
</p>

<Rooms />

<p>
	De öppna dörrarna kallar vi <strong>koppling</strong>. Mycket av det som är svårt i människors liv
	beror inte på brist på ansträngning eller karaktär. Det kommer från kopplingar: regler som binder
	en del av livet till en annan, så att ett bakslag drar med sig nästa.
</p>
<p>
	Ett exempel från vår modell: med regler som liknar Sveriges leder ett förlorat jobb till ungefär
	två extra månader utan grundtrygghet under de tre följande åren, jämfört med samma människor om de
	hade haft jobbet kvar. Med en jobbgaranti är det mindre än en månad. Samma människor, samma otur,
	olika regler.
	<a href={resolve('/atlas')}>Jämför nio samhällen i atlasen</a>.
</p>

<h2>Vad vi frågar oss</h2>
<ul>
	<li>Vilka regler sprider svårigheter, och vilka fångar upp dem?</li>
	<li>Vem bär till slut bördan: personen, familjen, staten eller ingen?</li>
	<li>
		Kan man kliva av den förväntade vägen (för att vila, vårda, lära eller skapa) och ändå hitta
		tillbaka?
	</li>
</ul>
<p>Och två frågor som når längre:</p>
<ul>
	<li>
		Vad behöver ett samhälle egentligen producera, och vad kostar det i arbete, frihet och natur?
	</li>
	<li>
		Kan sådant som människor äger och sköter tillsammans (allmänningar), och nya former av pengar,
		göra trygghet billigare? Eller stöter de på verkliga gränser?
	</li>
</ul>

<h2>Hur vi undersöker det</h2>
<p>
	Vi bygger små simulerade samhällen i datorn: tusentals påhittade hushåll som lever under olika
	regler. Sedan utsätter vi dem för störningar, som en uppsägning, en sjukdom, en lågkonjunktur
	eller en bristsituation, och ser vad som sprider sig vart. Varje experiment körs två gånger, en
	gång med störningen och en gång utan. Inom modellen beror skillnaden därför på störningen och
	inget annat.
</p>
<p>
	Det här är ingen prognos. En del av siffrorna är anpassade till svenska uppgifter och verkliga
	försök, andra är fortfarande gissningar, och vi försöker säga vilka. Det modellen kan visa är
	<em>mekanismer</em>: hur en regel leder till ett utfall, och vilka antaganden en slutsats vilar
	på. När ett resultat överraskar oss letar vi efter mekanismen, och ofta efter vårt eget misstag.
</p>

<Deeper label="För den tekniskt nyfikna">
	<p>
		Modellen är agentbaserad och skriven i Python. Institutionerna är skrivna som regler i Elinor
		Ostroms ADICO-grammatik (vem, får eller måste, vad, under vilket villkor, annars vad). Effekter
		mäts med tvillingkörningar som delar slumptal, så att skillnaderna är orsakssamband inom
		modellen. Varje version testas mot de tidigare, och varje antagande har ett ID i
		<a href={resolve('/model')}>designloggen</a>.
	</p>
</Deeper>

<h2>Vart det är på väg</h2>
<p>
	Vi utgår inte från en färdig vision av ett bättre samhälle som vi försöker bevisa. Vi upptäcker,
	steg för steg, vilka frågor ett bättre samhälle skulle behöva besvara väl. Den större
	förhoppningen är enkel att säga: sätt att möta allas behov som gör människor friare, inte mer
	styrda, och som ryms inom vad jorden kan ge.
</p>
<p>
	Vi driver inte kampanj för något särskilt system. En del av idéerna vi prövar är våra egna, och de
	måste klara samma prov som de andra.
</p>
<figure>
	<Zoomable
		src={asset('images/coupling-lab-roadmap.png')}
		alt="Färdplan: från versionerna hittills, via konsolidering (v0.6.2, v0.7), förankring i verkliga data (v0.8) och en bredare modell (v0.9 till v0.11), till en första och senare en heltäckande Structural Systems Atlas, med en interaktiv utforskare och medarbetare vid sidan om."
		class="rounded-lg border border-stone-200"
	/>
	<figcaption>
		Vägen framåt, som vi ser den nu. Målet är en <strong>Structural Systems Atlas</strong>: en karta
		över hur olika samhällens regler låter svårigheter spridas från en del av livet till en annan.
		(Bilden är på engelska.)
	</figcaption>
</figure>

<h2>Systerprojekt</h2>
<p>
	<a href="https://svensksubsidiaritet.se">Svensk Subsidiaritet</a> undersöker hur beslut, kunskap och
	ansvar fördelas i svensk styrning. Där är frågan på vilken nivå beslut bör fattas. Här är frågan vad
	reglerna gör med människors liv när de väl gäller.
</p>

<p>
	<a href={resolve('/try')}>Prova själv: välj reglerna för två samhällen →</a><br />
	<a href={resolve('/explorations')}>Se vad vi har hittat hittills →</a><br />
	<a href={resolve('/first-year')}>
		Det första svåra året: frågor till den som bedömer en reform →
	</a><br />
	<a href={resolve('/atlas')}>Öppna atlasens första sida →</a><br />
	<a href={resolve('/model')}>Titta in i modellen och dess antaganden →</a><br />
	<a href={resolve('/collaborate')}>Medverka, eller berätta var vi har fel →</a>
</p>
