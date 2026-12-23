<!-- Plain text where [words](https://address) becomes a link. -->
<script>
	let { text } = $props();
	// splits into: text, words, address, text, words, address, ... text
	const parts = $derived(text.split(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/));
</script>

{#each parts as part, i}{#if i % 3 === 0}{part}{:else if i % 3 === 1}<a
			class="underline"
			href={parts[i + 1]}
		>
			{part}
		</a>{/if}{/each}
