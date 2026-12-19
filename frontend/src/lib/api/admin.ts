import type { Locale } from '#lib/i18n/index.ts';
import { apiFetch } from './client.ts';
import type {
	AdminOverview,
	AdminReport,
	AdminReportPatch,
	AdminRun,
	AdminRunDetail,
	AdminSet,
	AdminSetList,
	AdminSetPatch,
	GenerateOut
} from './types.ts';

export async function getAdminOverview(): Promise<AdminOverview> {
	return apiFetch<AdminOverview>('/admin/overview', { method: 'GET' });
}

export async function listAdminSets(params: {
	status?: string;
	lang?: string;
	limit?: number;
	offset?: number;
} = {}): Promise<AdminSetList> {
	const search = new URLSearchParams();
	if (params.status) search.set('status', params.status);
	if (params.lang) search.set('lang', params.lang);
	if (params.limit !== undefined) search.set('limit', String(params.limit));
	if (params.offset !== undefined) search.set('offset', String(params.offset));
	const query = search.toString();
	return apiFetch<AdminSetList>(`/admin/sets${query ? `?${query}` : ''}`, { method: 'GET' });
}

export async function patchAdminSet(id: string, body: AdminSetPatch): Promise<AdminSet> {
	return apiFetch<AdminSet>(`/admin/sets/${encodeURIComponent(id)}`, {
		method: 'PATCH',
		body: JSON.stringify(body)
	});
}

export async function listAdminReports(
	status: 'open' | 'accepted' | 'dismissed' = 'open'
): Promise<AdminReport[]> {
	const search = new URLSearchParams({ status });
	return apiFetch<AdminReport[]>(`/admin/reports?${search.toString()}`, { method: 'GET' });
}

export async function patchAdminReport(
	id: string,
	body: AdminReportPatch
): Promise<AdminReport> {
	return apiFetch<AdminReport>(`/admin/reports/${encodeURIComponent(id)}`, {
		method: 'PATCH',
		body: JSON.stringify(body)
	});
}

export async function triggerGenerate(days: number, lang: Locale = 'tr'): Promise<GenerateOut> {
	return apiFetch<GenerateOut>('/admin/generate', {
		method: 'POST',
		body: JSON.stringify({ days, lang })
	});
}

export async function listAdminRuns(limit = 20): Promise<AdminRun[]> {
	const search = new URLSearchParams({ limit: String(limit) });
	return apiFetch<AdminRun[]>(`/admin/runs?${search.toString()}`, { method: 'GET' });
}

export async function getAdminRun(id: string): Promise<AdminRunDetail> {
	return apiFetch<AdminRunDetail>(`/admin/runs/${encodeURIComponent(id)}`, { method: 'GET' });
}
