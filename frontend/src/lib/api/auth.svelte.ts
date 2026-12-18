import { apiFetch, applySession, clearSession, setAuthListener } from './client.ts';
import type { MeStats, TokenResponse, User } from './types.ts';

export const currentUser = $state<{ value: User | null }>({
	value: null
});

setAuthListener((user) => {
	currentUser.value = user;
});

export async function login(username: string, password: string): Promise<TokenResponse> {
	const data = await apiFetch<TokenResponse>('/auth/login', {
		method: 'POST',
		body: JSON.stringify({ username, password }),
		skipAuthRetry: true
	});
	applySession(data);
	return data;
}

export async function register(username: string, password: string): Promise<TokenResponse> {
	const data = await apiFetch<TokenResponse>('/auth/register', {
		method: 'POST',
		body: JSON.stringify({ username, password }),
		skipAuthRetry: true
	});
	applySession(data);
	return data;
}

export async function logout(): Promise<void> {
	try {
		await apiFetch<void>('/auth/logout', {
			method: 'POST',
			skipAuthRetry: true
		});
	} finally {
		clearSession();
	}
}

export async function logoutAll(): Promise<void> {
	try {
		await apiFetch<void>('/auth/logout-all', {
			method: 'POST',
			skipAuthRetry: true
		});
	} finally {
		clearSession();
	}
}

export async function fetchMe(): Promise<User> {
	const user = await apiFetch<User>('/me');
	currentUser.value = user;
	return user;
}

export async function updateMe(patch: { polygraph_opt_in: boolean }): Promise<User> {
	const user = await apiFetch<User>('/me', {
		method: 'PATCH',
		body: JSON.stringify(patch)
	});
	currentUser.value = user;
	return user;
}

export async function deleteMe(password: string): Promise<void> {
	await apiFetch<void>('/me', {
		method: 'DELETE',
		body: JSON.stringify({ password })
	});
	clearSession();
}

export async function fetchMeStats(): Promise<MeStats> {
	return apiFetch<MeStats>('/me/stats');
}
