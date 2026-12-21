<!-- A fold-out for details: plain words stay on the page, numbers and method go inside. -->
<script>
	let { label = 'The details', children } = $props();
</script>

<details class="group my-4 rounded-lg border border-stone-200 bg-stone-50 px-4 py-2">
	<summary class="cursor-pointer select-none text-sm font-medium text-stone-600 group-open:mb-2">
		{label}
	</summary>
	<div class="text-sm text-stone-700">
		{@render children()}
	</div>
</details>
