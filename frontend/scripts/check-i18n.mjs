import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const i18nDir = resolve(__dirname, '../src/lib/i18n');

const trPath = resolve(i18nDir, 'tr.json');
const enPath = resolve(i18nDir, 'en.json');

const tr = JSON.parse(readFileSync(trPath, 'utf8'));
const en = JSON.parse(readFileSync(enPath, 'utf8'));

const errors = [];
let leafCount = 0;

function isPlainObject(value) {
	return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function extractPlaceholders(str) {
	const found = new Set();
	for (const match of str.matchAll(/\{(\w+)\}/g)) {
		found.add(match[1]);
	}
	return Array.from(found).sort();
}

function compareNodes(trNode, enNode, path) {
	const trIsObj = isPlainObject(trNode);
	const enIsObj = isPlainObject(enNode);

	if (trIsObj !== enIsObj) {
		errors.push(`Type mismatch at "${path}": tr is ${typeof trNode}, en is ${typeof enNode}`);
		return;
	}

	if (trIsObj && enIsObj) {
		const trKeys = Object.keys(trNode);
		const enKeys = Object.keys(enNode);
		const enSet = new Set(enKeys);
		const trSet = new Set(trKeys);

		for (const key of trKeys) {
			const childPath = path ? `${path}.${key}` : key;
			if (!enSet.has(key)) {
				errors.push(`Missing key in en.json: "${childPath}"`);
			} else {
				compareNodes(trNode[key], enNode[key], childPath);
			}
		}

		for (const key of enKeys) {
			if (!trSet.has(key)) {
				const childPath = path ? `${path}.${key}` : key;
				errors.push(`Extra key in en.json (missing in tr.json): "${childPath}"`);
			}
		}
		return;
	}

	leafCount += 1;

	if (typeof trNode !== 'string' || trNode.trim().length === 0) {
		errors.push(`Empty or non-string value in tr.json at "${path}"`);
	}
	if (typeof enNode !== 'string' || enNode.trim().length === 0) {
		errors.push(`Empty or non-string value in en.json at "${path}"`);
	}

	if (typeof trNode === 'string' && typeof enNode === 'string') {
		const trPh = extractPlaceholders(trNode);
		const enPh = extractPlaceholders(enNode);
		if (trPh.join(',') !== enPh.join(',')) {
			errors.push(
				`Placeholder mismatch at "${path}": tr={${trPh.join(', ')}} vs en={${enPh.join(', ')}}`
			);
		}
	}
}

compareNodes(tr, en, '');

if (errors.length > 0) {
	console.error(`i18n check FAILED (${errors.length} issue${errors.length === 1 ? '' : 's'}):`);
	for (const err of errors) {
		console.error(`  - ${err}`);
	}
	process.exit(1);
}

console.log(`i18n check OK: ${leafCount} keys match exactly across tr.json and en.json.`);
