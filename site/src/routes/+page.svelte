<script>
	import { i18n } from '#lib/i18n.svelte.js';
	import En from './inquiry.en.svelte';
	import Sv from './inquiry.sv.svelte';
</script>

{#if i18n.lang === 'sv'}<Sv />{:else}<En />{/if}
