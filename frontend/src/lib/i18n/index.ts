import tr from './tr.json';

type Messages = Record<string, unknown>;

const dictionary: Messages = tr;

export function t(key: string): string {
	let current: unknown = dictionary;
	for (const segment of key.split('.')) {
		if (current !== null && typeof current === 'object' && segment in (current as Messages)) {
			current = (current as Messages)[segment];
		} else {
			return key;
		}
	}
	return typeof current === 'string' ? current : key;
}
