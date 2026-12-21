<script>
	import { site } from '#lib/site.js';
	import { journal } from '#lib/journal.js';

	const badge = {
		discovery: 'bg-emerald-50 text-emerald-800',
		mistake: 'bg-amber-50 text-amber-800',
		direction: 'bg-sky-50 text-sky-800'
	};
</script>

<h1>Research journal</h1>
<p class="lead">
	What we learned, where we were wrong and when we changed course. Mistakes are part of the record:
	an inquiry you can trust is one that shows its corrections.
</p>

{#each journal as j}
	<article class="not-prose my-8">
		<p class="text-xs text-stone-500">
			{j.when}
			<span class={`ml-2 rounded px-1.5 py-0.5 ${badge[j.kind]}`}>{j.kind}</span>
		</p>
		<h2 class="mt-1 text-lg font-semibold text-stone-900">{j.title}</h2>
		<p class="mt-2 leading-relaxed text-stone-700">{j.text}</p>
	</article>
{/each}

<h2>The full conversation</h2>
<p>
	The project grew out of a conversation between Björn and three AI systems (DeepSeek, ChatGPT and
	Claude), each version reviewed before the next. The whole exchange is in the repository, in order:
	<a href={`${site.repo}/tree/main/journal/dialogue`}>read the dialogue</a>.
</p>
