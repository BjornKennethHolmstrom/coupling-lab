<script>
	import { asset, resolve } from '$app/paths';
	import { site } from '#lib/site.js';
	import Deeper from '#lib/components/Deeper.svelte';
	import Zoomable from '#lib/components/Zoomable.svelte';
</script>

<h1>{site.question.en}</h1>

<p class="lead">
	When someone loses a job, does it stay a money problem? Or does it spread: to their home, their
	health, their family, their sense of what is still possible? We think the answer depends less on
	the person than on how our institutions are wired together.
</p>

<h2>The idea in one picture</h2>
<p>
	Picture a life as a set of rooms: income, housing, health, energy to recover. In some societies
	the doors between the rooms are wide open. A fire in one spreads to the rest. In others there are
	fire doors: losing income doesn't cost you your home, and illness doesn't cost you your job.
</p>
<p>
	We call the open doors <strong>coupling</strong>. Much hardship is not a lack of effort or
	character. It comes from couplings: rules that tie one part of life to another, so that one setback
	pulls down the next.
</p>

<h2>What we're asking</h2>
<ul>
	<li>Which rules spread hardship, and which absorb it?</li>
	<li>Who ends up carrying the burden: the person, their family, the state, or nobody?</li>
	<li>
		Can people step off the expected path (to rest, care, learn or create) and still find a way
		back?
	</li>
	<li>
		What does a society actually need to produce, and how much work, freedom and nature does that
		cost?
	</li>
	<li>
		Can shared resources (commons) and new forms of money make security cheaper, or do they run into
		real limits?
	</li>
</ul>

<h2>How we explore it</h2>
<p>
	We build small simulated societies on a computer: thousands of made-up households living under
	different rules. Then we disturb them, with a job loss, an illness, a recession or a shortage, and
	watch what spreads where. Every experiment runs twice, once with the disturbance and once
	without, so the difference is caused by the disturbance alone.
</p>
<p>
	This is not a forecast. Some of the numbers are fitted to Swedish figures and real trials, others are
	still guesses, and we try to say which. What the model can do is show
	<em>mechanisms</em>: how a rule produces an outcome, and which assumptions a conclusion depends on.
	When a result surprises us, we look for the mechanism, and often for our own mistake.
</p>

<Deeper label="For the technically curious">
	<p>
		The model is agent-based, written in Python. Institutions are written as rules in Elinor Ostrom's
		ADICO grammar (who, may or must, what, under which condition, or else what). Effects are measured
		with twin runs that share random numbers, so differences are causal within the model. Each
		version is tested against earlier ones, and every assumption has an ID in the
		<a href={resolve('/model')}>design log</a>.
	</p>
</Deeper>

<h2>Where it's going</h2>
<p>
	We're not starting from a finished vision of a better society and trying to prove it right. We're
	discovering, step by step, what questions a better society would have to answer well. The larger
	hope is simple to say: ways of meeting everyone's needs that leave people freer, not more managed,
	and that live within what the earth can give.
</p>
<figure>
	<Zoomable
		src={asset('images/coupling-lab-roadmap.png')}
		alt="Roadmap: from the versions built so far, through consolidation (v0.6.2, v0.7), grounding in real data (v0.8) and a wider model (v0.9 to v0.11), to a modest and later a comprehensive Structural Systems Atlas, with an interactive explorer and collaborators alongside."
		class="rounded-lg border border-stone-200"
	/>
	<figcaption>
		The road ahead, as we see it now. The goal is a <strong>Structural Systems Atlas</strong>: a map of
		how different societies' rules pass hardship from one part of life to another.
	</figcaption>
</figure>

<p>
	<a href={resolve('/explorations')}>See what we've found so far →</a><br />
	<a href={resolve('/atlas')}>Open the first page of the atlas →</a>
</p>
