<script>
	import { i18n } from '#lib/i18n.svelte.js';
	import En from './model.en.svelte';
	import Sv from './model.sv.svelte';
</script>

{#if i18n.lang === 'sv'}<Sv />{:else}<En />{/if}
