<script>
	import { gh } from '#lib/site.js';
	import Deeper from '#lib/components/Deeper.svelte';
</script>

<h1>Modell och antaganden</h1>
<p class="lead">
	En modell är en samling antaganden, gjorda så exakta att de går att köra. Alla våra antaganden är
	nedskrivna, så att vem som helst kan se vad en slutsats vilar på, och ifrågasätta den.
</p>

<h2>Vad som finns i det simulerade samhället</h2>
<ul>
	<li>
		<strong>Hushåll</strong> med olika löner, sparande, hälsa och ork, som lever i familjer och regioner.
	</li>
	<li>
		<strong>Fyra delar av livet</strong> som var och en kan gå snett: inkomst, bostad, hälsa och förmågan
		att återhämta sig.
	</li>
	<li>
		<strong>Regler</strong>: ersättningar och deras villkor, vräkning, sjukvård, familjens
		skyldigheter, skatter, en jobbgaranti. Varje regel kan slås av eller på för att se vad den gör.
	</li>
	<li>
		<strong>Människor som väljer</strong>: hur många timmar de vill arbeta, om de söker jobb, vilar,
		utbildar sig eller tar en annan väg.
	</li>
	<li>
		<strong>Barn som växer upp</strong>, tar över efter de gamla och bär med sig en del av sin
		barndom.
	</li>
	<li>
		<strong>Hem och skulder</strong>: några äger, andra hyr av dem, och människor lånar till hem och
		för att klara sig.
	</li>
	<li>
		<strong>Företag</strong>: de anställer och säger upp, köper maskiner och ägs av några få, av dem
		som arbetar där, av alla eller av en blandning.
	</li>
	<li>
		<strong>En verklig ekonomi</strong>: varor måste produceras, gemensamma resurser måste byggas
		och underhållas, och pengar har priser.
	</li>
</ul>

<h2>Vad den kan och inte kan säga oss</h2>
<p>
	Den kan visa hur en regel leder till ett utfall, vilka antaganden en slutsats hänger på och var
	vår intuition hade fel. Den kan inte säga hur ett verkligt land skulle reagera: siffrorna i den är
	valda för att vara rimliga, inte uppmätta.
</p>

<h2>Våra vanor</h2>
<ul>
	<li>Varje antagande får ett ID och en notering om vad som skulle visa att det är fel.</li>
	<li>Varje ny version måste återskapa de tidigare exakt när dess nya delar är avstängda.</li>
	<li>
		Fel vi hittar, även sådana som gynnade en slutsats vi tyckte om, skrivs in i loggen i stället
		för att döljas.
	</li>
</ul>

<Deeper label="För den tekniskt nyfikna">
	<p>
		Agentbaserad modell i Python (numpy). Institutioner som regler i Ostroms ADICO-grammatik.
		Tvillingkörningar med gemensamma slumptal; parade 95-procentiga konfidensintervall över
		slumpfrön. Kontrollerna omfattar regressionstester mot tidigare versioner, bevarande av varor
		och arbetstillfällen, prisneutralitet och att penningflöden går ihop (stock-flow consistency).
	</p>
	<p class="mt-2">
		<a class="underline" href={gh('model/DESIGN_LOG.md')}>Designloggen</a> (alla antaganden, mätval
		och fel, på engelska) ·
		<a class="underline" href={gh('model/GUIDE.md')}>Senaste modellkoden</a>
	</p>
</Deeper>
