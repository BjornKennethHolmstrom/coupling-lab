<script>
	import { gh } from '#lib/site.js';
	import Deeper from '#lib/components/Deeper.svelte';
</script>

<h1>Model and assumptions</h1>
<p class="lead">
	A model is a set of assumptions made precise enough to run. Ours are all written down, so anyone
	can see what a conclusion rests on, and argue with it.
</p>

<h2>What's in the simulated society</h2>
<ul>
	<li>
		<strong>Households</strong> with different wages, savings, health and energy, living in families and
		regions.
	</li>
	<li>
		<strong>Four parts of life</strong> that can each go wrong: income, housing, health and the capacity
		to recover.
	</li>
	<li>
		<strong>Rules</strong>: benefits and their conditions, eviction, health care, family
		obligations, taxes, a job guarantee. Each rule can be switched on or off to see what it does.
	</li>
	<li>
		<strong>People who choose</strong>: how many hours to work, whether to search, rest, retrain or
		take another path.
	</li>
	<li>
		<strong>Children who grow up</strong>, take over from the old, and carry some of their childhood
		with them.
	</li>
	<li>
		<strong>Homes and debts</strong>: some own, others rent from them, and people borrow for homes
		and to get by.
	</li>
	<li>
		<strong>Companies</strong>: they hire and let go, buy machines, and are owned by a few, by those
		who work there, by everyone, or by a mix of them.
	</li>
	<li>
		<strong>A real economy</strong>: goods have to be produced, shared resources have to be built
		and maintained, and money has prices attached.
	</li>
</ul>

<h2>What it can and can't tell us</h2>
<p>
	It can show how a rule produces an outcome, which assumptions a conclusion depends on, and where
	our intuitions were wrong. It can't tell us how a real country would respond: the numbers inside
	are chosen to be plausible, not measured.
</p>

<h2>Our habits</h2>
<ul>
	<li>Every assumption gets an ID and a note on what would show it to be wrong.</li>
	<li>
		Every new version must reproduce the earlier ones exactly when its new parts are switched off.
	</li>
	<li>
		Bugs we find, including ones that flattered a conclusion we liked, are recorded, not hidden.
	</li>
</ul>

<Deeper label="For the technically curious">
	<p>
		Agent-based model in Python (numpy). Institutions as rules in Ostrom's ADICO grammar. Twin runs
		with common random numbers; paired 95% confidence intervals over seeds. Checks include
		regression against earlier versions, conservation of goods and job slots, price neutrality and
		stock-flow consistency of money.
	</p>
	<p class="mt-2">
		<a class="underline" href={gh('model/DESIGN_LOG.md')}>Design log</a> (all assumptions,
		measurement choices and bugs) ·
		<a class="underline" href={gh('model/GUIDE.md')}>Latest model code</a>
	</p>
</Deeper>
