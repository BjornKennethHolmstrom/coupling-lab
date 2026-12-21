<script>
	import { i18n } from '#lib/i18n.svelte.js';
	import En from './collaborate.en.svelte';
	import Sv from './collaborate.sv.svelte';
</script>

{#if i18n.lang === 'sv'}<Sv />{:else}<En />{/if}
