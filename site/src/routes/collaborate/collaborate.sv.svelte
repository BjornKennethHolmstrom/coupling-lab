<script>
	import { gh, site } from '#lib/site.js';
</script>

<h1>Medverka</h1>
<p class="lead">
	Den här undersökningen blir bättre varje gång någon visar oss var den har fel. Du behöver inte
	kunna programmera eller vara forskare för att bidra.
</p>

<h2>Sätt att bidra</h2>
<ul>
	<li>
		<strong>Ifrågasätt ett antagande.</strong> Varje antagande har ett ID i
		<a href={gh('model/DESIGN_LOG.md')}>designloggen</a> (till exempel A54). Berätta vilket du tvivlar
		på och varför.
	</li>
	<li>
		<strong>Dela levd erfarenhet.</strong> Om en mekanism inte stämmer med det du har sett på
		myndigheter, i bostadsköer, i familjer eller i lokalsamhällen, är det också kunskap.
	</li>
	<li>
		<strong>Bidra med expertis.</strong> Ekonomer, socialarbetare, ekologer, människor som förvaltar
		allmänningar: hjälp oss att sätta verkliga siffror där vi har påhittade.
	</li>
	<li>
		<strong>Ställ en fråga som modellen borde besvara.</strong> Några av våra bästa vändningar kom från
		frågor, inte svar.
	</li>
	<li><strong>Kör den själv.</strong> Koden är öppen, och README-filen beskriver hur.</li>
</ul>

<p>
	Enklast är att <a href={`${site.repo}/issues`}>öppna ett ärende (issue) på GitHub</a>. Det går bra
	att skriva på svenska.
</p>
