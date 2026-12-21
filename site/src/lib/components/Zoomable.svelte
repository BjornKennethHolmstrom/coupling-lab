<!-- An image that opens large when clicked. A click anywhere, or Esc, closes it. -->
<script>
	import { t } from '#lib/i18n.svelte.js';

	let { src, alt, class: cls = '' } = $props();
	let dialog;
</script>

<button
	type="button"
	class="block w-full cursor-zoom-in"
	aria-label={t({ en: 'Enlarge image', sv: 'Förstora bilden' })}
	onclick={() => dialog.showModal()}
>
	<img {src} {alt} class={`m-0 w-full ${cls}`} loading="lazy" />
</button>

<!-- svelte-ignore a11y_click_events_have_key_events a11y_no_noninteractive_element_interactions -->
<dialog
	bind:this={dialog}
	onclick={() => dialog.close()}
	class="m-auto max-h-none max-w-none cursor-zoom-out bg-transparent p-0 backdrop:bg-black/75"
>
	<img {src} {alt} class="m-0 max-h-[92vh] max-w-[95vw] rounded-lg bg-white shadow-2xl" />
</dialog>
