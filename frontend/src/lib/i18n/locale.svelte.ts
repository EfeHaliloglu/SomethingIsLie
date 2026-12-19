const STORAGE_KEY = 'gy-lang';

export type Locale = 'tr' | 'en';

export function isLocale(value: string | null | undefined): value is Locale {
	return value === 'tr' || value === 'en';
}

function readInitialLocale(): Locale {
	if (typeof window === 'undefined') return 'tr';

	try {
		const urlLang = new URLSearchParams(window.location.search).get('lang');
		if (isLocale(urlLang)) {
			try {
				window.localStorage.setItem(STORAGE_KEY, urlLang);
			} catch {
				// ignore storage errors
			}
			return urlLang;
		}
	} catch {
		// ignore URL parsing errors
	}

	try {
		const saved = window.localStorage.getItem(STORAGE_KEY);
		if (isLocale(saved)) return saved;
	} catch {
		// ignore storage errors
	}

	const navLang = typeof navigator !== 'undefined' ? navigator.language : '';
	return navLang.toLowerCase().startsWith('tr') ? 'tr' : 'en';
}

const initialLocale = readInitialLocale();
if (typeof document !== 'undefined') {
	document.documentElement.lang = initialLocale;
}

export const localeState = $state<{ locale: Locale }>({
	locale: initialLocale
});

export function setLocale(next: Locale): void {
	localeState.locale = next;
	if (typeof document !== 'undefined') {
		document.documentElement.lang = next;
	}
	if (typeof window === 'undefined') return;
	try {
		window.localStorage.setItem(STORAGE_KEY, next);
	} catch {
		// ignore storage errors
	}
}

export function toggleLocale(): void {
	setLocale(localeState.locale === 'tr' ? 'en' : 'tr');
}
