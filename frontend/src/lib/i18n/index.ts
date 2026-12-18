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
