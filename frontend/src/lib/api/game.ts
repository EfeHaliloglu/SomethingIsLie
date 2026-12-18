import { apiFetch, ApiError, hasAccessToken, refresh } from './client.ts';
import type {
	ArchiveSetList,
	CardReportOut,
	GuestResponse,
	SetDetail,
	Submission,
	SubmissionCreate,
	TodaySet
} from './types.ts';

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
	if (hasAccessToken()) return;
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

export async function getSetByDate(date: string): Promise<SetDetail> {
	return apiFetch<SetDetail>(`/sets/${encodeURIComponent(date)}`, {
		method: 'GET',
		skipAuthRetry: true
	});
}

export async function getSetsList(limit = 10, offset = 0): Promise<ArchiveSetList> {
	const params = new URLSearchParams({
		limit: String(limit),
		offset: String(offset)
	});
	return apiFetch<ArchiveSetList>(`/sets?${params.toString()}`, {
		method: 'GET',
		skipAuthRetry: true
	});
}

export async function reportCard(
	date: string,
	position: number,
	reason: string
): Promise<CardReportOut> {
	const submit = () =>
		apiFetch<CardReportOut>(`/sets/${encodeURIComponent(date)}/cards/${position}/report`, {
			method: 'POST',
			body: JSON.stringify({ reason })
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
