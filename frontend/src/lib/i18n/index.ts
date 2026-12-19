import tr from './tr.json';

type Messages = Record<string, unknown>;
type Params = Record<string, string | number>;

const dictionary: Messages = tr;

export function t(key: string, params?: Params): string {
	let current: unknown = dictionary;
	for (const segment of key.split('.')) {
		if (current !== null && typeof current === 'object' && segment in (current as Messages)) {
			current = (current as Messages)[segment];
		} else {
			return key;
		}
	}
	if (typeof current !== 'string') return key;
	if (!params) return current;
	return current.replace(/\{(\w+)\}/g, (match, name: string) =>
		name in params ? String(params[name]) : match
	);
}

export function formatCategory(category: string): string {
	const key = `categories.${category.toLowerCase()}`;
	const translated = t(key);
	return translated === key ? category.toLocaleUpperCase('tr-TR') : translated;
}

export function formatTrDate(isoDate: string): string {
	const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(isoDate);
	if (!match) return isoDate;
	return `${match[3]}.${match[2]}.${match[1]}`;
}

export function formatTrDateTime(isoDateTime: string | null | undefined): string {
	if (!isoDateTime) return '—';
	const d = new Date(isoDateTime);
	if (Number.isNaN(d.getTime())) return isoDateTime;
	const day = String(d.getDate()).padStart(2, '0');
	const month = String(d.getMonth() + 1).padStart(2, '0');
	const year = d.getFullYear();
	const hh = String(d.getHours()).padStart(2, '0');
	const mm = String(d.getMinutes()).padStart(2, '0');
	return `${day}.${month}.${year} ${hh}:${mm}`;
}

/**
 * Computes YYYY-MM-DD minus 1 calendar day in UTC.
 */
export function previousIsoDate(isoDate: string): string | null {
	const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate);
	if (!match) return null;
	const dt = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])));
	dt.setUTCDate(dt.getUTCDate() - 1);
	const y = dt.getUTCFullYear();
	const m = String(dt.getUTCMonth() + 1).padStart(2, '0');
	const d = String(dt.getUTCDate()).padStart(2, '0');
	return `${y}-${m}-${d}`;
}

/**
 * Turkish accusative suffix for percentage numbers (e.g. %63'ünü, %50'sini, %40'ını).
 */
export function trPercentAccusative(percent: number): string {
	const n = Math.round(Math.max(0, Math.min(100, percent)));
	if (n === 100) return `%100'ünü`;
	const lastDigit = n % 10;
	if (lastDigit !== 0) {
		switch (lastDigit) {
			case 1:
			case 5:
			case 8:
				return `%${n}'ini`;
			case 2:
			case 7:
				return `%${n}'sini`;
			case 3:
			case 4:
				return `%${n}'ünü`;
			case 6:
				return `%${n}'sını`;
			case 9:
				return `%${n}'unu`;
		}
	}
	// Multiples of 10 (0, 10, 20, ..., 90)
	switch (n) {
		case 0:
		case 40:
		case 60:
		case 90:
			return `%${n}'ını`;
		case 10:
		case 30:
			return `%${n}'unu`;
		case 20:
		case 50:
			return `%${n}'sini`;
		case 70:
		case 80:
			return `%${n}'ini`;
		default:
			return `%${n}'ini`;
	}
}

export function trPercentPossessive(percent: number): string {
	const n = Math.round(Math.max(0, Math.min(100, percent)));
	if (n === 100) return `%100'ü`;
	const lastDigit = n % 10;
	if (lastDigit !== 0) {
		switch (lastDigit) {
			case 1:
			case 5:
			case 8:
				return `%${n}'i`;
			case 2:
			case 7:
				return `%${n}'si`;
			case 3:
			case 4:
				return `%${n}'ü`;
			case 6:
				return `%${n}'sı`;
			case 9:
				return `%${n}'u`;
		}
	}
	switch (n) {
		case 0:
		case 40:
		case 60:
		case 90:
			return `%${n}'ı`;
		case 10:
		case 30:
			return `%${n}'u`;
		case 20:
		case 50:
			return `%${n}'si`;
		case 70:
		case 80:
			return `%${n}'i`;
		default:
			return `%${n}'i`;
	}
}

export function formatMutationType(mutation: string | null | undefined): string {
	if (!mutation) return '';
	const key = `mutations.${mutation.toLowerCase()}`;
	const translated = t(key);
	return translated === key ? mutation : translated;
}

const TR_MONTHS = [
	'Ocak',
	'Şubat',
	'Mart',
	'Nisan',
	'Mayıs',
	'Haziran',
	'Temmuz',
	'Ağustos',
	'Eylül',
	'Ekim',
	'Kasım',
	'Aralık'
];

export function formatTrWeekRange(weekStart: string, weekEnd: string): string {
	const s = /^(\d{4})-(\d{2})-(\d{2})$/.exec(weekStart);
	const e = /^(\d{4})-(\d{2})-(\d{2})$/.exec(weekEnd);
	if (!s || !e) return `${weekStart} – ${weekEnd}`;

	const y1 = Number(s[1]);
	const m1 = Number(s[2]);
	const d1 = Number(s[3]);
	const y2 = Number(e[1]);
	const m2 = Number(e[2]);
	const d2 = Number(e[3]);

	const month1 = TR_MONTHS[m1 - 1] ?? s[2];
	const month2 = TR_MONTHS[m2 - 1] ?? e[2];

	if (y1 === y2 && m1 === m2) {
		return `${d1}–${d2} ${month1} ${y1}`;
	}
	if (y1 === y2) {
		return `${d1} ${month1} – ${d2} ${month2} ${y1}`;
	}
	return `${d1} ${month1} ${y1} – ${d2} ${month2} ${y2}`;
}

export function getTodayIsoDate(): string {
	try {
		const parts = new Intl.DateTimeFormat('en-CA', {
			timeZone: 'Europe/Istanbul',
			year: 'numeric',
			month: '2-digit',
			day: '2-digit'
		}).formatToParts(new Date());
		const y = parts.find((p) => p.type === 'year')?.value;
		const m = parts.find((p) => p.type === 'month')?.value;
		const d = parts.find((p) => p.type === 'day')?.value;
		if (y && m && d) return `${y}-${m}-${d}`;
	} catch {
		// Fall back to local date
	}
	const now = new Date();
	const y = now.getFullYear();
	const m = String(now.getMonth() + 1).padStart(2, '0');
	const d = String(now.getDate()).padStart(2, '0');
	return `${y}-${m}-${d}`;
}

export function getMondayIsoDate(isoDate: string): string | null {
	const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate);
	if (!match) return null;
	const dt = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])));
	const offset = (dt.getUTCDay() + 6) % 7;
	dt.setUTCDate(dt.getUTCDate() - offset);
	const y = dt.getUTCFullYear();
	const m = String(dt.getUTCMonth() + 1).padStart(2, '0');
	const d = String(dt.getUTCDate()).padStart(2, '0');
	return `${y}-${m}-${d}`;
}

export function addDaysIsoDate(isoDate: string, days: number): string | null {
	const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate);
	if (!match) return null;
	const dt = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])));
	dt.setUTCDate(dt.getUTCDate() + days);
	const y = dt.getUTCFullYear();
	const m = String(dt.getUTCMonth() + 1).padStart(2, '0');
	const d = String(dt.getUTCDate()).padStart(2, '0');
	return `${y}-${m}-${d}`;
}
