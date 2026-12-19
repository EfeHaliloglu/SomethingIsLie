export class ApiError extends Error {
	readonly status: number;
	readonly detail: string;

	constructor(status: number, detail: string) {
		super(detail);
		this.name = 'ApiError';
		this.status = status;
		this.detail = detail;
	}
}

export interface User {
	id: string;
	username: string;
	role: string;
	polygraph_opt_in: boolean;
	created_at: string;
}

export interface TokenResponse {
	access_token: string;
	token_type: string;
	expires_in: number;
	user: User;
}

export interface GuestResponse {
	guest_id: string;
}

export interface Card {
	position: number;
	text: string;
	category: string;
}

export interface Submission {
	id: string;
	confidences: number[];
	dwell_ms: number[] | null;
	submitted_at: string;
}

export interface TodaySet {
	lang: string;
	number: number;
	date: string;
	revealed: false;
	reveal_at: string;
	cards: Card[];
	submission: Submission | null;
}

export interface SubmissionCreate {
	confidences: number[];
	dwell_ms?: number[];
}

export interface Source {
	lang: string;
	title: string;
	url: string;
	oldid: number;
}

export interface RevealedCard {
	position: number;
	text: string;
	category: string;
	is_lie: boolean;
	true_text: string | null;
	mutation_type: string | null;
	why_plausible: string | null;
	source_quote: string;
	source: Source;
}

export interface RevealedSubmission {
	id: string;
	confidences: number[];
	dwell_ms: number[] | null;
	submitted_at: string;
	score: number | null;
}

export interface HistoryItem {
	date: string;
	number: number;
	score: number;
	lang: string;
}

export interface MeStats {
	games_scored: number;
	avg_score: number | null;
	best_score: number | null;
	lies_caught: number;
	calibration: Record<string, [number, number]>;
	mutations: Record<string, [number, number]>;
	current_streak: number;
	best_streak: number;
	calibration_error: number | null;
	calibration_grade: string | null;
	history: HistoryItem[];
}

export interface SetStats {
	players: number;
	fooled_rate: number | null;
	avg_score: number | null;
	avg_confidences: number[];
	most_suspected_truth_position: number | null;
	avg_dwell_ms: number[] | null;
}

export interface RevealedSet {
	lang: string;
	number: number;
	date: string;
	revealed: true;
	lie_position: number;
	cards: RevealedCard[];
	correction_note: string | null;
	stats: SetStats | null;
	submission: RevealedSubmission | null;
}

export type SetDetail = TodaySet | RevealedSet;

export interface ArchiveSetItem {
	number: number;
	date: string;
	revealed: boolean;
	played: boolean;
	score: number | null;
}

export interface ArchiveSetList {
	items: ArchiveSetItem[];
	total: number;
}

export interface CardReportOut {
	id: string;
	status: string;
}

export type AdminCard = RevealedCard;

export interface AdminSet {
	id: string;
	lang: string;
	number: number;
	publish_date: string;
	status: string;
	lie_position: number;
	difficulty: number | null;
	approved_at: string | null;
	generation_run_id: string | null;
	correction_note: string | null;
	cards: AdminCard[];
}

export interface AdminSetList {
	items: AdminSet[];
	total: number;
}

export interface AdminCardPatch {
	position: number;
	text?: string;
	true_text?: string;
	category?: string;
}

export interface AdminSetPatch {
	action?: 'approve' | 'reject';
	cards?: AdminCardPatch[];
}

export interface AdminReport {
	id: string;
	status: string;
	reason: string;
	created_at: string;
	set_date: string;
	set_number: number;
	set_lang: string;
	card_position: number;
	card_text: string;
	is_lie: boolean;
}

export interface AdminReportPatch {
	status: 'accepted' | 'dismissed';
	correction_note?: string;
}

export interface AdminRun {
	id: string;
	lang: string;
	started_at: string;
	finished_at: string | null;
	status: string;
	trigger: string;
	sets_created: number;
	tokens_in: number;
	tokens_out: number;
}

export interface AdminRunDetail extends AdminRun {
	log: Array<Record<string, unknown>>;
}

export interface AdminOverview {
	approved_ahead: number;
	drafts: number;
	open_reports: number;
	last_run: AdminRun | null;
}

export interface GenerateOut {
	run_id: string;
}

export interface TableOut {
	code: string;
	name: string;
	member_count: number;
	is_owner: boolean;
}

export interface TableMember {
	username: string;
	total_score: number;
	games: number;
	rank: number;
	is_me: boolean;
	is_owner: boolean;
}

export interface TableDetail {
	code: string;
	name: string;
	member_count: number;
	is_owner: boolean;
	week_start: string;
	week_end: string;
	revealed_sets: number;
	members: TableMember[];
}
