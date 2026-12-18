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
	confidences: number[];
	dwell_ms: number[] | null;
	submitted_at: string;
}

export interface TodaySet {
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
