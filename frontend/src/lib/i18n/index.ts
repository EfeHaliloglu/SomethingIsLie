import en from './en.json';
import { isLocale, localeState, setLocale, toggleLocale, type Locale } from './locale.svelte.ts';
import tr from './tr.json';

export { isLocale, localeState, setLocale, toggleLocale };
export type { Locale };

type Messages = Record<string, unknown>;
type Params = Record<string, string | number>;

const dictionaries: Record<Locale, Messages> = { tr, en };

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

const TR_WEEKDAYS = ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz'];
const EN_WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

const EN_DATE_FMT = new Intl.DateTimeFormat('en-GB', {
	day: 'numeric',
	month: 'short',
	year: 'numeric',
	timeZone: 'UTC'
});

const EN_DATETIME_FMT = new Intl.DateTimeFormat('en-GB', {
	day: '2-digit',
	month: 'short',
	year: 'numeric',
	hour: '2-digit',
	minute: '2-digit',
	hour12: false
});

const EN_MONTH_FMT = new Intl.DateTimeFormat('en-GB', {
	month: 'long',
	timeZone: 'UTC'
});

const EN_MONTH_YEAR_FMT = new Intl.DateTimeFormat('en-GB', {
	month: 'long',
	year: 'numeric',
	timeZone: 'UTC'
});

export function t(key: string, params?: Params): string {
	let current: unknown = dictionaries[localeState.locale];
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
	if (translated !== key) return translated;
	return category.toLocaleUpperCase(localeState.locale === 'tr' ? 'tr-TR' : 'en-US');
}

export function formatMutationType(mutation: string | null | undefined): string {
	if (!mutation) return '';
	const key = `mutations.${mutation.toLowerCase()}`;
	const translated = t(key);
	return translated === key ? mutation : translated;
}

function formatTrDate(isoDate: string): string {
	const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(isoDate);
	if (!match) return isoDate;
	return `${match[3]}.${match[2]}.${match[1]}`;
}

export function formatDate(isoDate: string): string {
	if (localeState.locale === 'tr') {
		return formatTrDate(isoDate);
	}
	const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(isoDate);
	if (!match) return isoDate;
	const dt = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])));
	if (Number.isNaN(dt.getTime())) return isoDate;
	return EN_DATE_FMT.format(dt);
}

function formatTrDateTime(isoDateTime: string | null | undefined): string {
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

export function formatDateTime(isoDateTime: string | null | undefined): string {
	if (!isoDateTime) return '—';
	if (localeState.locale === 'tr') {
		return formatTrDateTime(isoDateTime);
	}
	const d = new Date(isoDateTime);
	if (Number.isNaN(d.getTime())) return isoDateTime;
	return EN_DATETIME_FMT.format(d);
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
function trPercentAccusative(percent: number): string {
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
			case 9:
				return lastDigit === 6 ? `%${n}'sını` : `%${n}'unu`;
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

function trPercentPossessive(percent: number): string {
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

export function formatPercent(percent: number): string {
	const n = Math.round(Math.max(0, Math.min(100, percent)));
	return localeState.locale === 'tr' ? `%${n}` : `${n}%`;
}

export function formatPercentPhrase(percent: number, form: 'accusative' | 'possessive'): string {
	if (localeState.locale === 'tr') {
		return form === 'accusative' ? trPercentAccusative(percent) : trPercentPossessive(percent);
	}
	return formatPercent(percent);
}

function formatTrWeekRange(weekStart: string, weekEnd: string): string {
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

export function formatWeekRange(weekStart: string, weekEnd: string): string {
	if (localeState.locale === 'tr') {
		return formatTrWeekRange(weekStart, weekEnd);
	}
	const s = /^(\d{4})-(\d{2})-(\d{2})$/.exec(weekStart);
	const e = /^(\d{4})-(\d{2})-(\d{2})$/.exec(weekEnd);
	if (!s || !e) return `${weekStart} – ${weekEnd}`;

	const y1 = Number(s[1]);
	const m1 = Number(s[2]);
	const d1 = Number(s[3]);
	const y2 = Number(e[1]);
	const m2 = Number(e[2]);
	const d2 = Number(e[3]);

	const month1 = EN_MONTH_FMT.format(new Date(Date.UTC(y1, m1 - 1, 1)));
	const month2 = EN_MONTH_FMT.format(new Date(Date.UTC(y2, m2 - 1, 1)));

	if (y1 === y2 && m1 === m2) {
		return `${d1}–${d2} ${month1} ${y1}`;
	}
	if (y1 === y2) {
		return `${d1} ${month1} – ${d2} ${month2} ${y1}`;
	}
	return `${d1} ${month1} ${y1} – ${d2} ${month2} ${y2}`;
}

export function formatMonthYear(year: number, monthIndex: number): string {
	if (localeState.locale === 'tr') {
		return `${TR_MONTHS[monthIndex] ?? String(monthIndex + 1)} ${year}`;
	}
	return EN_MONTH_YEAR_FMT.format(new Date(Date.UTC(year, monthIndex, 1)));
}

export function getWeekdayShortLabels(): string[] {
	return localeState.locale === 'tr' ? TR_WEEKDAYS : EN_WEEKDAYS;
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
