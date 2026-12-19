import { apiFetch } from './client.ts';
import type { TableDetail, TableOut } from './types.ts';

/**
 * Strips whitespace/hyphens and uppercases a table code for API calls.
 */
export function cleanTableCode(raw: string): string {
	return raw.replace(/[\s-]+/g, '').toUpperCase();
}

/**
 * Formats an 8-character table code as XXXX-XXXX for display and input masking.
 */
export function formatTableCode(raw: string): string {
	const cleaned = raw
		.replace(/[^A-Za-z0-9]/g, '')
		.toUpperCase()
		.slice(0, 8);
	if (cleaned.length <= 4) return cleaned;
	return `${cleaned.slice(0, 4)}-${cleaned.slice(4, 8)}`;
}

export async function listTables(): Promise<TableOut[]> {
	return apiFetch<TableOut[]>('/tables', { method: 'GET' });
}

export async function createTable(name: string): Promise<TableOut> {
	return apiFetch<TableOut>('/tables', {
		method: 'POST',
		body: JSON.stringify({ name })
	});
}

export async function joinTable(code: string): Promise<TableOut> {
	const cleaned = cleanTableCode(code);
	return apiFetch<TableOut>(`/tables/${encodeURIComponent(cleaned)}/join`, {
		method: 'POST'
	});
}

export async function getTableDetail(code: string, week?: string | null): Promise<TableDetail> {
	const cleaned = cleanTableCode(code);
	const query = week ? `?week=${encodeURIComponent(week)}` : '';
	return apiFetch<TableDetail>(`/tables/${encodeURIComponent(cleaned)}${query}`, {
		method: 'GET'
	});
}

export async function leaveTable(code: string): Promise<void> {
	const cleaned = cleanTableCode(code);
	await apiFetch<void>(`/tables/${encodeURIComponent(cleaned)}/members/me`, {
		method: 'DELETE'
	});
}

export async function kickMember(code: string, username: string): Promise<void> {
	const cleaned = cleanTableCode(code);
	await apiFetch<void>(
		`/tables/${encodeURIComponent(cleaned)}/members/${encodeURIComponent(username)}`,
		{
			method: 'DELETE'
		}
	);
}
