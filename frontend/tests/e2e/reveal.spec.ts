import { expect, test } from '@playwright/test';

test.describe('Açılış ekranı — /dosya/[tarih]', () => {
	test('açılmış set yalan damgası, yırtılan gerçek, doğru mühürleri, kaynaklar ve ibreyi gösterir', async ({
		page
	}) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		await page.emulateMedia({ reducedMotion: 'reduce', colorScheme: 'light' });
		await page.goto('/dosya/2026-12-17');

		// Reduced-motion ile anında son hâl
		const lieCard = page.locator('article.reveal-card.is-lie');
		await expect(lieCard).toHaveCount(1, { timeout: 15_000 });
		await expect(lieCard.getByText('YALAN', { exact: true })).toBeVisible();
		await expect(lieCard.getByText('Gerçeği:', { exact: true })).toBeVisible();
		await expect(lieCard.getByText('Neden inandırıcıydı?')).toBeVisible();
		await expect(lieCard.locator('.tear-reveal')).toHaveAttribute('data-tear-progress', '1.00');
		await expect(page.getByRole('button', { name: 'Animasyonu atla' })).toHaveCount(0);

		// 4 doğru kartta DOĞRU mührü
		const truthCards = page.locator('article.reveal-card.is-truth');
		await expect(truthCards).toHaveCount(4);
		for (let i = 0; i < 4; i++) {
			await expect(truthCards.nth(i).getByText('DOĞRU', { exact: true })).toBeVisible();
		}

		// Her kartta Vikipedi kaynak linki (https://en.wikipedia.org/ ve oldid=)
		const sourceLinks = page.locator('a.source-link');
		await expect(sourceLinks).toHaveCount(5);
		for (let i = 0; i < 5; i++) {
			const href = await sourceLinks.nth(i).getAttribute('href');
			expect(href).toBeTruthy();
			expect(href?.startsWith('https://en.wikipedia.org/')).toBe(true);
			expect(href).toContain('oldid=');
			await expect(sourceLinks.nth(i)).toHaveAttribute('target', '_blank');
			await expect(sourceLinks.nth(i)).toHaveAttribute('rel', /noopener/);
		}

		// İbre bölgesi ve erişilebilir etiketi
		const gauge = page.getByRole('img', { name: /Kandırma oranı göstergesi/i });
		await expect(gauge).toBeVisible();

		// Bugünün dosyası bağlantısı
		await expect(page.getByRole('link', { name: /Bugünün dosyası/i }).first()).toHaveAttribute(
			'href',
			'/'
		);

		expect(pageErrors).toEqual([]);
	});

	test('Animasyonu atla düğmesi animasyonu anında son hâle getirir', async ({ page }) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		await page.emulateMedia({ reducedMotion: 'no-preference', colorScheme: 'light' });
		await page.goto('/dosya/2026-12-17');

		const skipBtn = page.getByRole('button', { name: 'Animasyonu atla' });
		await expect(skipBtn).toBeVisible({ timeout: 15_000 });
		await skipBtn.click();

		await expect(skipBtn).toHaveCount(0);
		await expect(page.locator('.tear-reveal')).toHaveAttribute('data-tear-progress', '1.00');
		await expect(page.getByText('Gerçeği:', { exact: true })).toBeVisible();
		expect(pageErrors).toEqual([]);
	});

	test('gelecek / olmayan tarih 404 dilinde Bu dosya yok gösterir', async ({ page }) => {
		await page.goto('/dosya/2099-01-01');
		await expect(page.getByRole('heading', { name: 'Bu dosya yok' })).toBeVisible({
			timeout: 15_000
		});
		await expect(page.getByRole('link', { name: 'Bugünün dosyası' }).first()).toBeVisible();
	});

	test('bugünün açılmamış setine gidilince ana sayfaya yönlendirir', async ({ page, request }) => {
		const todayRes = await request.get('/api/v1/sets/today');
		expect(todayRes.ok()).toBe(true);
		const todayJson = (await todayRes.json()) as { date: string };

		const [y, m, d] = todayJson.date.split('-').map(Number);
		const prevDate = new Date(Date.UTC(y, m - 1, d - 1)).toISOString().slice(0, 10);

		await page.goto(`/dosya/${todayJson.date}`);
		await expect(page).toHaveURL(/\/$/, { timeout: 15_000 });
		await expect(page.getByText('Biri yalan. Hangisi?')).toBeVisible({ timeout: 15_000 });
		await expect(page.getByRole('link', { name: /Dünkü dosya/i }).first()).toHaveAttribute(
			'href',
			`/dosya/${prevDate}`
		);
	});

	test('hata bildir formu gönderilir ve 201 yanıtında teşekkür mesajı gösterir', async ({ page }) => {
		await page.emulateMedia({ reducedMotion: 'reduce' });
		await page.goto('/dosya/2026-12-17');

		const firstCard = page.locator('article.reveal-card').first();
		await expect(firstCard).toBeVisible({ timeout: 15_000 });

		await firstCard.getByRole('button', { name: 'Hata bildir' }).click();
		const textarea = firstCard.locator('textarea');
		await expect(textarea).toBeVisible();
		await textarea.fill('E2E doğrulama testi: kaynak revizyon kontrolü.');

		const responsePromise = page.waitForResponse(
			(res) =>
				res.url().includes('/api/v1/sets/2026-12-17/cards/1/report') &&
				res.request().method() === 'POST'
		);
		await firstCard.getByRole('button', { name: 'Gönder' }).click();
		const res = await responsePromise;
		expect(res.status()).toBe(201);

		await expect(firstCard.getByText('Teşekkürler, inceleyeceğiz')).toBeVisible();
	});

	test('açık, karanlık oda ve 360px mobil tam sayfa ekran görüntülerini üretir', async ({ page }) => {
		await page.emulateMedia({ reducedMotion: 'no-preference', colorScheme: 'light' });
		await page.setViewportSize({ width: 1280, height: 900 });
		await page.goto('/dosya/2026-12-17');

		// Animasyonun tamamlanmasını bekle (Skip butonu kaybolur ve tear-progress 1.00 olur)
		await expect(page.locator('.tear-reveal')).toHaveAttribute('data-tear-progress', '1.00', {
			timeout: 10_000
		});
		await expect(page.getByRole('button', { name: 'Animasyonu atla' })).toHaveCount(0);
		await page.waitForTimeout(250);

		await page.screenshot({ path: 'test-results/reveal-light.png', fullPage: true });

		// Karanlık oda
		const darkToggle = page.getByRole('button', { name: /Karanlık oda/i });
		await darkToggle.click();
		await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
		await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
		await page.waitForTimeout(250);

		await page.screenshot({ path: 'test-results/reveal-dark.png', fullPage: true });

		// Açık tema + 360px mobil
		await darkToggle.click();
		await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
		await page.setViewportSize({ width: 360, height: 780 });
		await page.waitForTimeout(250);

		const hasOverflow = await page.evaluate(
			() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1
		);
		expect(hasOverflow).toBe(false);

		await page.screenshot({ path: 'test-results/reveal-mobile.png', fullPage: true });
	});
});
