import { ApiError, type TokenResponse, type User } from './types.ts';

const API_PREFIX = '/api/v1';
const REFRESH_LOCK_NAME = 'gy-refresh';

// Access token lives strictly in module memory (never localStorage/sessionStorage).
let accessToken: string | null = null;
let refreshTimer: ReturnType<typeof setTimeout> | null = null;
let refreshInFlight: Promise<TokenResponse | null> | null = null;
let authListener: ((user: User | null) => void) | null = null;

export interface ApiFetchInit extends RequestInit {
	skipAuthRetry?: boolean;
}

export function setAuthListener(listener: (user: User | null) => void): void {
	authListener = listener;
}

function clearRefreshTimer(): void {
	if (refreshTimer !== null) {
		clearTimeout(refreshTimer);
		refreshTimer = null;
	}
}

function scheduleSilentRefresh(expiresInSeconds: number): void {
	clearRefreshTimer();
	if (typeof window === 'undefined') return;
	const delayMs = Math.max(5_000, (expiresInSeconds - 60) * 1_000);
	refreshTimer = setTimeout(() => {
		void refresh();
	}, delayMs);
}

export function applySession(tokenResponse: TokenResponse): void {
	accessToken = tokenResponse.access_token;
	scheduleSilentRefresh(tokenResponse.expires_in);
	authListener?.(tokenResponse.user);
}

export function clearSession(): void {
	accessToken = null;
	clearRefreshTimer();
	authListener?.(null);
}

export function hasAccessToken(): boolean {
	return accessToken !== null;
}

function buildUrl(path: string): string {
	return `${API_PREFIX}${path.startsWith('/') ? path : `/${path}`}`;
}

async function parseErrorDetail(res: Response): Promise<string> {
	try {
		const data: unknown = await res.json();
		if (data && typeof data === 'object' && 'detail' in data) {
			const detail = (data as { detail: unknown }).detail;
			if (typeof detail === 'string') return detail;
			if (Array.isArray(detail) && detail.length > 0) {
				const first = detail[0];
				if (first && typeof first === 'object' && 'msg' in first && typeof first.msg === 'string') {
					return first.msg;
				}
			}
		}
	} catch {
		// Response was not JSON
	}
	return res.statusText || `HTTP ${res.status}`;
}

async function executeRefresh(): Promise<TokenResponse | null> {
	try {
		const res = await fetch(buildUrl('/auth/refresh'), {
			method: 'POST',
			credentials: 'same-origin'
		});
		if (!res.ok) {
			clearSession();
			return null;
		}
		const data = (await res.json()) as TokenResponse;
		applySession(data);
		return data;
	} catch {
		clearSession();
		return null;
	}
}

/**
 * Single-flight token refresh serialized across tabs via Web Locks when available.
 */
export function refresh(): Promise<TokenResponse | null> {
	if (refreshInFlight) return refreshInFlight;

	const run = async (): Promise<TokenResponse | null> => {
		if (typeof navigator !== 'undefined' && 'locks' in navigator && navigator.locks) {
			return navigator.locks.request(REFRESH_LOCK_NAME, () => executeRefresh());
		}
		return executeRefresh();
	};

	const promise = run().finally(() => {
		if (refreshInFlight === promise) {
			refreshInFlight = null;
		}
	});
	refreshInFlight = promise;
	return promise;
}

export async function apiFetch<T>(path: string, init: ApiFetchInit = {}): Promise<T> {
	const { skipAuthRetry = false, headers: rawHeaders, ...rest } = init;

	const headers = new Headers(rawHeaders);
	if (accessToken && !headers.has('Authorization')) {
		headers.set('Authorization', `Bearer ${accessToken}`);
	}
	if (typeof rest.body === 'string' && !headers.has('Content-Type')) {
		headers.set('Content-Type', 'application/json');
	}

	const res = await fetch(buildUrl(path), {
		...rest,
		headers,
		credentials: 'same-origin'
	});

	if (res.status === 401 && !skipAuthRetry && !path.startsWith('/auth/refresh')) {
		const refreshed = await refresh();
		if (refreshed) {
			const retryHeaders = new Headers(rawHeaders);
			retryHeaders.set('Authorization', `Bearer ${refreshed.access_token}`);
			if (typeof rest.body === 'string' && !retryHeaders.has('Content-Type')) {
				retryHeaders.set('Content-Type', 'application/json');
			}
			const retryRes = await fetch(buildUrl(path), {
				...rest,
				headers: retryHeaders,
				credentials: 'same-origin'
			});
			if (retryRes.ok) {
				if (retryRes.status === 204) return undefined as T;
				return (await retryRes.json()) as T;
			}
			throw new ApiError(retryRes.status, await parseErrorDetail(retryRes));
		}
	}

	if (!res.ok) {
		throw new ApiError(res.status, await parseErrorDetail(res));
	}

	if (res.status === 204) {
		return undefined as T;
	}

	return (await res.json()) as T;
}

export { ApiError };
