// Language: English by default, Swedish if the browser prefers it, and whatever the
// visitor last picked with the switch (remembered in this browser).
export const LANGS = ['en', 'sv'];

export const i18n = $state({ lang: 'en' });

/** Pick the current language's version: t({ en: 'Hello', sv: 'Hej' }) */
export const t = (text) => text[i18n.lang] ?? text.en;

export function setLang(lang) {
	if (!LANGS.includes(lang)) return;
	i18n.lang = lang;
	document.documentElement.lang = lang;
	try {
		localStorage.setItem('lang', lang);
	} catch {
		// private browsing or storage switched off: the choice lasts for this visit
	}
}

export function initLang() {
	// a link that ends with ?lang=sv or ?lang=en opens in that language
	const asked = new URLSearchParams(location.search).get('lang');
	if (LANGS.includes(asked)) return setLang(asked);
	let saved = null;
	try {
		saved = localStorage.getItem('lang');
	} catch {
		// no storage available
	}
	if (LANGS.includes(saved)) {
		i18n.lang = saved;
	} else {
		const prefs = navigator.languages?.length ? navigator.languages : [navigator.language];
		i18n.lang = prefs.some((l) => l?.toLowerCase().startsWith('sv')) ? 'sv' : 'en';
	}
	document.documentElement.lang = i18n.lang;
}
