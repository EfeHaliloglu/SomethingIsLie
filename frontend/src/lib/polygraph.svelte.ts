import { currentUser } from '#lib/api/auth.svelte.ts';

const STORAGE_KEY = 'gy-polygraph';

export const polygraphPref = $state<{ guestOptIn: boolean }>({
	guestOptIn: true
});

export function initPolygraphPref(): void {
	if (typeof window === 'undefined') return;
	try {
		const saved = window.localStorage.getItem(STORAGE_KEY);
		polygraphPref.guestOptIn = saved !== '0';
	} catch {
		polygraphPref.guestOptIn = true;
	}
}

export function setGuestPolygraphOptIn(enabled: boolean): void {
	polygraphPref.guestOptIn = enabled;
	if (typeof window === 'undefined') return;
	try {
		window.localStorage.setItem(STORAGE_KEY, enabled ? '1' : '0');
	} catch {
		// ignore storage errors
	}
}

export function isPolygraphEnabled(): boolean {
	if (currentUser.value !== null) {
		return currentUser.value.polygraph_opt_in;
	}
	return polygraphPref.guestOptIn;
}
