import { apiFetch, applySession, clearSession, setAuthListener } from './client.ts';
import type { TokenResponse, User } from './types.ts';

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

export async function fetchMe(): Promise<User> {
	const user = await apiFetch<User>('/me');
	currentUser.value = user;
	return user;
}
