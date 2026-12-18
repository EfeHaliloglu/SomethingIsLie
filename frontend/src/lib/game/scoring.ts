/**
 * Client-side Brier scoring for unscored archive practice runs.
 * Formula matches backend `app/game/scoring.py`:
 *   score = 100 * (1 - sum((p_i - y_i)^2) / 2)
 */

export const CARD_COUNT = 5;
export const TOTAL_CONFIDENCE = 100;

export function validateConfidences(confidences: readonly number[]): void {
	if (confidences.length !== CARD_COUNT) {
		throw new Error('Tam 5 güven değeri gerekli');
	}
	let sum = 0;
	for (const c of confidences) {
		if (!Number.isFinite(c) || c < 0 || c > TOTAL_CONFIDENCE) {
			throw new Error('Güven değerleri 0-100 arasında olmalı');
		}
		sum += c;
	}
	if (Math.round(sum) !== TOTAL_CONFIDENCE) {
		throw new Error('Güvenlerin toplamı 100 olmalı');
	}
}

export function brierScore(confidences: readonly number[], liePosition: number): number {
	validateConfidences(confidences);
	if (!Number.isInteger(liePosition) || liePosition < 1 || liePosition > CARD_COUNT) {
		throw new Error('Yalan konumu 1-5 arasında olmalı');
	}
	let total = 0;
	for (let i = 0; i < CARD_COUNT; i++) {
		const p = confidences[i] / TOTAL_CONFIDENCE;
		const y = i + 1 === liePosition ? 1 : 0;
		const diff = p - y;
		total += diff * diff;
	}
	return Math.round(100 * (1 - total / 2) * 100) / 100;
}

/**
 * Returns true if the player gave strictly less confidence to the lie card
 * than to their highest-confidence card (ties count as not fooled).
 */
export function isFooled(confidences: readonly number[], liePosition: number): boolean {
	validateConfidences(confidences);
	if (!Number.isInteger(liePosition) || liePosition < 1 || liePosition > CARD_COUNT) {
		throw new Error('Yalan konumu 1-5 arasında olmalı');
	}
	const maxConf = Math.max(...confidences);
	return confidences[liePosition - 1] < maxConf;
}
