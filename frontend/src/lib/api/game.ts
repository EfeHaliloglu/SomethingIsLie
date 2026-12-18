import { apiFetch, ApiError, refresh } from './client.ts';
import type { GuestResponse, Submission, SubmissionCreate, TodaySet } from './types.ts';

const MAX_DWELL_MS = 3_600_000;

export async function createGuest(): Promise<GuestResponse> {
	return apiFetch<GuestResponse>('/guests', {
		method: 'POST',
		skipAuthRetry: true
	});
}

/**
 * Ensures the browser has either a valid user access token (via silent refresh)
 * or an HttpOnly guest identity cookie.
 */
export async function ensureIdentity(): Promise<void> {
	const session = await refresh();
	if (session) return;
	await createGuest();
}

export async function getToday(): Promise<TodaySet> {
	return apiFetch<TodaySet>('/sets/today', {
		method: 'GET',
		skipAuthRetry: true
	});
}

function sanitizeDwellMs(dwellMs?: number[]): number[] | undefined {
	if (!dwellMs || dwellMs.length !== 5) return undefined;
	return dwellMs.map((ms) => Math.max(0, Math.min(MAX_DWELL_MS, Math.round(ms))));
}

export async function seal(confidences: number[], dwellMs?: number[]): Promise<Submission> {
	const payload: SubmissionCreate = {
		confidences: confidences.map((c) => Math.round(c))
	};
	const cleanDwell = sanitizeDwellMs(dwellMs);
	if (cleanDwell) {
		payload.dwell_ms = cleanDwell;
	}

	const submit = () =>
		apiFetch<Submission>('/sets/today/submission', {
			method: 'POST',
			body: JSON.stringify(payload)
		});

	try {
		return await submit();
	} catch (err) {
		if (err instanceof ApiError && err.status === 401) {
			await createGuest();
			return submit();
		}
		throw err;
	}
}
