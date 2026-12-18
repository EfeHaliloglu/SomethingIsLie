const STORAGE_KEY = 'gy-theme';

export type ThemeMode = 'light' | 'dark';

function readInitialTheme(): ThemeMode {
	if (typeof window === 'undefined') return 'light';
	try {
		const saved = window.localStorage.getItem(STORAGE_KEY);
		if (saved === 'light' || saved === 'dark') return saved;
	} catch {
		// localStorage unavailable
	}
	return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

export const themeState = $state<{ mode: ThemeMode; explicit: boolean }>({
	mode: 'light',
	explicit: false
});

export function initTheme(): () => void {
	if (typeof window === 'undefined') return () => {};

	let saved: string | null = null;
	try {
		saved = window.localStorage.getItem(STORAGE_KEY);
	} catch {
		saved = null;
	}

	if (saved === 'light' || saved === 'dark') {
		themeState.mode = saved;
		themeState.explicit = true;
		document.documentElement.dataset.theme = saved;
	} else {
		themeState.mode = readInitialTheme();
		themeState.explicit = false;
		document.documentElement.dataset.theme = themeState.mode;
	}

	const mq = window.matchMedia('(prefers-color-scheme: dark)');
	const onChange = (event: MediaQueryListEvent) => {
		if (!themeState.explicit) {
			themeState.mode = event.matches ? 'dark' : 'light';
			document.documentElement.dataset.theme = themeState.mode;
		}
	};
	mq.addEventListener('change', onChange);
	return () => mq.removeEventListener('change', onChange);
}

export function setTheme(mode: ThemeMode): void {
	themeState.mode = mode;
	themeState.explicit = true;
	if (typeof document !== 'undefined') {
		document.documentElement.dataset.theme = mode;
	}
	try {
		window.localStorage.setItem(STORAGE_KEY, mode);
	} catch {
		// ignore storage errors
	}
}

export function toggleTheme(): void {
	setTheme(themeState.mode === 'dark' ? 'light' : 'dark');
}
