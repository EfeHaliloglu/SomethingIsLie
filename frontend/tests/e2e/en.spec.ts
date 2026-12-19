import { expect, test } from '@playwright/test';

test.describe('F7d — English UI & Edition Switching', () => {
	test('en-US browser locale loads Lie of the Day in English with EN cards; tr-TR loads Turkish', async ({
		browser
	}) => {
		const enCtx = await browser.newContext({
			locale: 'en-US',
			viewport: { width: 1280, height: 900 }
		});
		const enPage = await enCtx.newPage();
		const enErrors: string[] = [];
		enPage.on('pageerror', (err) => enErrors.push(err.message));

		try {
			await enPage.emulateMedia({ colorScheme: 'light' });
			await enPage.goto('/');

			await expect(enPage.locator('html')).toHaveAttribute('lang', 'en');
			await expect(enPage.locator('.wordmark')).toHaveText('Lie of the Day');
			await expect(enPage).toHaveTitle('Lie of the Day');
			await expect(enPage.getByText('One is a lie. Which one?')).toBeVisible({ timeout: 15_000 });
			await expect(enPage.getByRole('button', { name: 'SEAL' })).toBeVisible();

			const cardTexts = await enPage.locator('.statement-text').allTextContents();
			expect(cardTexts.length).toBe(5);
			// Verify cards are from the English edition (ASCII-only English prose, no Turkish diacritics)
			expect(cardTexts.some((txt) => /^[ -~’‘“”–—]+$/.test(txt.trim()) && /\bthe\b/i.test(txt))).toBe(
				true
			);

			// Desktop EN today screenshot
			await enPage.waitForTimeout(300);
			await enPage.screenshot({ path: 'test-results/en-today.png', fullPage: false });

			// Mobile 360x780 EN today screenshot + no horizontal overflow
			await enPage.setViewportSize({ width: 360, height: 780 });
			await enPage.waitForTimeout(250);
			const hasOverflow = await enPage.evaluate(
				() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1
			);
			expect(hasOverflow).toBe(false);
			await enPage.screenshot({ path: 'test-results/en-mobile.png', fullPage: false });

			expect(enErrors).toEqual([]);
		} finally {
			await enCtx.close();
		}

		const trCtx = await browser.newContext({
			locale: 'tr-TR',
			viewport: { width: 1280, height: 900 }
		});
		const trPage = await trCtx.newPage();
		try {
			await trPage.goto('/');
			await expect(trPage.locator('html')).toHaveAttribute('lang', 'tr');
			await expect(trPage.locator('.wordmark')).toHaveText('Günün Yalanı');
			await expect(trPage.getByText('Biri yalan. Hangisi?')).toBeVisible({ timeout: 15_000 });
		} finally {
			await trCtx.close();
		}
	});

	test('language switcher toggles TR -> EN, reloads cards, persists across reload, and ?lang=tr overrides it', async ({
		page
	}) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		await page.goto('/');
		await expect(page.getByText('Biri yalan. Hangisi?')).toBeVisible({ timeout: 15_000 });
		const trCards = await page.locator('.statement-text').allTextContents();
		expect(trCards.length).toBe(5);

		// Accessibility: exact aria-label & keyboard activation
		const langToggle = page.getByRole('button', {
			name: 'Dil: Türkçe — İngilizceye geç'
		});
		await expect(langToggle).toBeVisible();
		await langToggle.focus();
		await page.keyboard.press('Enter');

		await expect(page.locator('html')).toHaveAttribute('lang', 'en');
		await expect(page.locator('.wordmark')).toHaveText('Lie of the Day');
		await expect(page.getByText('One is a lie. Which one?')).toBeVisible({ timeout: 15_000 });
		await expect(
			page.getByRole('button', { name: 'Language: English — switch to Turkish' })
		).toBeVisible();

		// Wait until English cards load and differ from Turkish cards
		await expect
			.poll(async () => page.locator('.statement-text').allTextContents(), { timeout: 10_000 })
			.not.toEqual(trCards);
		const enCards = await page.locator('.statement-text').allTextContents();
		expect(enCards.length).toBe(5);
		expect(await page.evaluate(() => window.localStorage.getItem('gy-lang'))).toBe('en');

		// Reload preserves EN preference
		await page.reload();
		await expect(page.locator('html')).toHaveAttribute('lang', 'en');
		await expect(page.getByText('One is a lie. Which one?')).toBeVisible({ timeout: 15_000 });
		await expect(page.locator('.wordmark')).toHaveText('Lie of the Day');

		// ?lang=tr overrides saved EN preference and cleans query param
		await page.goto('/?lang=tr');
		await expect(page.locator('html')).toHaveAttribute('lang', 'tr');
		await expect(page.getByText('Biri yalan. Hangisi?')).toBeVisible({ timeout: 15_000 });
		await expect(page).toHaveURL(/\/$/);
		expect(await page.evaluate(() => window.localStorage.getItem('gy-lang'))).toBe('tr');

		expect(pageErrors).toEqual([]);
	});

	test('same guest can seal TR and still play and seal EN today (201)', async ({ page }) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		await page.emulateMedia({ reducedMotion: 'reduce' });
		await page.goto('/');
		await expect(page.getByText('Biri yalan. Hangisi?')).toBeVisible({ timeout: 15_000 });

		// Seal TR edition
		const sliders = page.getByRole('slider');
		await sliders.nth(0).focus();
		await page.keyboard.press('End');
		const trSealPromise = page.waitForResponse(
			(res) =>
				res.url().includes('/api/v1/sets/today/submission') &&
				res.url().includes('lang=tr') &&
				res.request().method() === 'POST'
		);
		await page.getByRole('button', { name: 'MÜHÜRLE' }).click();
		expect((await trSealPromise).status()).toBe(201);
		await expect(page.getByText(/MÜHÜRLENDİ/)).toBeVisible({ timeout: 10_000 });

		// Switch to EN edition — still unsealed and playable
		await page.getByRole('button', { name: 'Dil: Türkçe — İngilizceye geç' }).click();
		await expect(page.getByText('One is a lie. Which one?')).toBeVisible({ timeout: 15_000 });
		await expect(page.getByText(/SEALED/)).toHaveCount(0);
		await expect(page.getByText('LEFT 100', { exact: true })).toBeVisible();

		const enSliders = page.getByRole('slider');
		await expect(enSliders).toHaveCount(5);
		await enSliders.nth(1).focus();
		await page.keyboard.press('End');
		await expect(enSliders.nth(1)).toHaveAttribute('aria-valuenow', '100');

		const enSealPromise = page.waitForResponse(
			(res) =>
				res.url().includes('/api/v1/sets/today/submission') &&
				res.url().includes('lang=en') &&
				res.request().method() === 'POST'
		);
		await page.getByRole('button', { name: 'SEAL' }).click();
		expect((await enSealPromise).status()).toBe(201);
		await expect(page.getByText(/SEALED ·/)).toBeVisible({ timeout: 10_000 });

		expect(pageErrors).toEqual([]);
	});

	test('/dosya/2026-12-17 in EN renders English reveal, true_text, and fooled rate phrase', async ({
		browser
	}) => {
		const context = await browser.newContext({
			locale: 'en-US',
			viewport: { width: 1280, height: 900 }
		});
		const page = await context.newPage();
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		try {
			await page.emulateMedia({ reducedMotion: 'reduce', colorScheme: 'light' });
			await page.goto('/dosya/2026-12-17');

			const lieCard = page.locator('article.reveal-card.is-lie');
			await expect(lieCard).toHaveCount(1, { timeout: 15_000 });
			await expect(lieCard.getByText('LIE', { exact: true })).toBeVisible();
			await expect(lieCard.getByText('The truth:', { exact: true })).toBeVisible();
			await expect(lieCard.getByText('Why was it plausible?')).toBeVisible();

			const truthText = (await lieCard.locator('.truth-text').textContent())?.trim() ?? '';
			expect(truthText.length).toBeGreaterThan(20);
			expect(/\bthe\b/i.test(truthText)).toBe(true);

			// Real live reveal screenshot
			await page.waitForTimeout(200);
			await page.screenshot({ path: 'test-results/en-reveal.png', fullPage: true });

			// Verify English fooled percentage phrase ("fooled 63% of players") with populated stats
			await page.route('**/api/v1/sets/2026-12-17?lang=en', async (route) => {
				const realRes = await route.fetch();
				const body = (await realRes.json()) as Record<string, unknown>;
				body.stats = {
					players: 24,
					fooled_rate: 0.63,
					avg_score: 54.2,
					avg_confidences: [18, 12, 15, 37, 18],
					most_suspected_truth_position: 1,
					avg_dwell_ms: null
				};
				await route.fulfill({ response: realRes, json: body });
			});

			await page.reload();
			await expect(
				page.getByText('This lie fooled 63% of players', { exact: true })
			).toBeVisible({
				timeout: 15_000
			});

			expect(pageErrors).toEqual([]);
		} finally {
			await context.close();
		}
	});

	test('EN share copies "Lie of the Day #" + share link without card text', async ({ browser }) => {
		const context = await browser.newContext({
			locale: 'en-US',
			permissions: ['clipboard-read', 'clipboard-write'],
			viewport: { width: 1280, height: 900 }
		});
		const page = await context.newPage();
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		try {
			await page.emulateMedia({ reducedMotion: 'reduce' });
			await page.goto('/');
			await expect(page.getByText('One is a lie. Which one?')).toBeVisible({ timeout: 15_000 });

			const cardTexts = await page.locator('.statement-text').allTextContents();
			expect(cardTexts.length).toBe(5);

			const sliders = page.getByRole('slider');
			await sliders.nth(0).focus();
			await page.keyboard.press('End');
			await page.getByRole('button', { name: 'SEAL' }).click();
			await expect(page.getByText(/SEALED ·/)).toBeVisible({ timeout: 10_000 });

			await page.getByRole('button', { name: 'Share' }).click();
			await expect(page.getByText('Copied')).toBeVisible();

			const clipboardText = await page.evaluate(() => navigator.clipboard.readText());
			expect(clipboardText.startsWith('Lie of the Day #')).toBe(true);
			expect(clipboardText).toContain('sealed');
			expect(clipboardText).toContain('/api/v1/share/');
			for (const text of cardTexts) {
				const snippet = text.trim().slice(0, 28);
				expect(clipboardText).not.toContain(snippet);
			}

			expect(pageErrors).toEqual([]);
		} finally {
			await context.close();
		}
	});

	test('/kvkk in EN shows English summary note + Turkish legal text; /arka-oda in EN is English', async ({
		browser
	}) => {
		const context = await browser.newContext({
			locale: 'en-US',
			viewport: { width: 1280, height: 900 }
		});
		const page = await context.newPage();
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		try {
			await page.goto('/kvkk');
			await expect(
				page.getByText(
					'This privacy notice is required under Turkish law (KVKK) and is legally binding in Turkish.'
				)
			).toBeVisible({ timeout: 15_000 });
			await expect(
				page.getByRole('heading', { name: 'Kişisel Verilerin Korunması Aydınlatma Metni' })
			).toBeVisible();
			await expect(
				page.getByText('tema (açık/karanlık), ses, dil ve okuma süresi tercihleri')
			).toBeVisible();

			await page.goto('/arka-oda');
			await expect(
				page.getByRole('heading', { name: 'How are the statements produced?' })
			).toBeVisible({ timeout: 15_000 });
			await expect(
				page.getByText(
					/The Turkish and English editions go through the same process: the source is English Wikipedia/
				)
			).toBeVisible();

			expect(pageErrors).toEqual([]);
		} finally {
			await context.close();
		}
	});
});
