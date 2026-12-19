import { expect, test } from '@playwright/test';

test.describe('F5 — Sicil, Arşiv, Giriş, Arka oda, KVKK, paylaşım', () => {
	test('kayıt, sicil, poligraf ayarı, ekran görüntüleri, çıkış, giriş ve hesap silme', async ({
		page
	}) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		const username = `e2e_${Date.now().toString(36)}`;
		const password = 'GununYalani_2026!';

		await page.emulateMedia({ colorScheme: 'light' });
		await page.setViewportSize({ width: 1280, height: 900 });

		// Oturumsuz /sicil -> /giris?next=/sicil yönlendirmesi
		await page.goto('/sicil');
		await expect(page).toHaveURL(/\/giris\?next=(\/|%2F)sicil/, { timeout: 15_000 });

		// Kayıt sekmesine geç
		await page.getByRole('tab', { name: 'Kayıt' }).click();
		await expect(page.getByText(/Misafir olarak oynadıkların hesabına taşınır/i)).toBeVisible();
		await expect(page.getByText(/En az 10 karakter/i)).toBeVisible();

		await page.getByLabel('Kullanıcı adı').fill(username);
		await page.getByLabel('Parola').fill(password);
		await expect(page.getByText(/En az 10 karakter — tamam/i)).toBeVisible();

		await page.getByRole('button', { name: 'Hesap oluştur' }).click();

		// /sicil açılır ve boş istatistik hâli görünür
		await expect(page).toHaveURL(/\/sicil$/, { timeout: 15_000 });
		await expect(page.getByRole('heading', { name: username })).toBeVisible();
		await expect(page.getByText('En az 3 dosya gerekli')).toBeVisible();

		// Poligraf anahtarı değiştirilir ve yeniden yüklemede korunur
		const polySwitch = page.getByRole('switch', { name: /Okuma süremi kaydet/i });
		await expect(polySwitch).toHaveAttribute('aria-checked', 'true');
		const patchPromise = page.waitForResponse(
			(res) => res.url().includes('/api/v1/me') && res.request().method() === 'PATCH'
		);
		await polySwitch.click();
		const patchRes = await patchPromise;
		expect(patchRes.status()).toBe(200);
		await expect(polySwitch).toHaveAttribute('aria-checked', 'false');

		await page.reload();
		await expect(page.getByRole('heading', { name: username })).toBeVisible({ timeout: 15_000 });
		await expect(page.getByRole('switch', { name: /Okuma süremi kaydet/i })).toHaveAttribute(
			'aria-checked',
			'false'
		);

		// Bugünün setini bu hesapla mühürle (sicil görselleri için veri)
		await page.goto('/');
		await expect(page.getByText('Biri yalan. Hangisi?')).toBeVisible({ timeout: 15_000 });
		const sliders = page.getByRole('slider');
		await sliders.nth(0).focus();
		await page.keyboard.press('End');
		await page.getByRole('button', { name: 'MÜHÜRLE' }).click();
		await expect(page.getByText(/MÜHÜRLENDİ/)).toBeVisible({ timeout: 10_000 });

		// Sicil ekranına dön ve açık / karanlık / mobil ekran görüntülerini al
		await page.goto('/sicil');
		await expect(page.getByRole('heading', { name: username })).toBeVisible({ timeout: 15_000 });
		await page.waitForTimeout(200);
		await page.screenshot({ path: 'test-results/sicil-light.png', fullPage: true });

		const darkToggle = page.getByRole('button', { name: /Karanlık oda/i });
		await darkToggle.click();
		await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
		await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
		await page.waitForTimeout(200);
		await page.screenshot({ path: 'test-results/sicil-dark.png', fullPage: true });

		await darkToggle.click();
		await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
		await page.setViewportSize({ width: 360, height: 780 });
		await page.waitForTimeout(200);
		const hasOverflow = await page.evaluate(
			() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1
		);
		expect(hasOverflow).toBe(false);
		await page.screenshot({ path: 'test-results/sicil-mobile.png', fullPage: true });

		await page.setViewportSize({ width: 1280, height: 900 });

		// Çıkış
		await page.getByRole('button', { name: 'Çıkış', exact: true }).click();
		await expect(page).toHaveURL(/\/$/, { timeout: 15_000 });

		// Yanlış parola hatası
		await page.goto('/giris');
		await page.getByLabel('Kullanıcı adı').fill(username);
		await page.getByLabel('Parola').fill('YanlisParola_999!');
		await page.getByRole('button', { name: 'Giriş yap' }).click();
		await expect(page.getByRole('alert')).toContainText('Kullanıcı adı veya parola hatalı', {
			timeout: 10_000
		});

		// Doğru bilgilerle giriş
		await page.getByLabel('Parola').fill(password);
		await page.getByRole('button', { name: 'Giriş yap' }).click();
		await expect(page).toHaveURL(/\/sicil$/, { timeout: 15_000 });
		await expect(page.getByRole('heading', { name: username })).toBeVisible();

		// İki adımlı hesap silme (parola ile)
		await page.getByRole('button', { name: 'Hesabımı sil' }).click();
		await page.getByLabel(/Onaylamak için parolanı yaz/i).fill(password);
		const deletePromise = page.waitForResponse(
			(res) => res.url().includes('/api/v1/me') && res.request().method() === 'DELETE'
		);
		await page.getByRole('button', { name: 'Hesabı kalıcı olarak sil' }).click();
		const delRes = await deletePromise;
		expect(delRes.status()).toBe(204);

		await expect(page).toHaveURL(/\/$/, { timeout: 15_000 });

		// Silinen hesapla giriş 401 döner
		await page.goto('/giris');
		await page.getByLabel('Kullanıcı adı').fill(username);
		await page.getByLabel('Parola').fill(password);
		const loginAfterDelete = page.waitForResponse(
			(res) => res.url().includes('/api/v1/auth/login') && res.request().method() === 'POST'
		);
		await page.getByRole('button', { name: 'Giriş yap' }).click();
		const loginRes = await loginAfterDelete;
		expect(loginRes.status()).toBe(401);
		await expect(page.getByRole('alert')).toContainText('Kullanıcı adı veya parola hatalı');

		expect(pageErrors).toEqual([]);
	});

	test('/arsiv 2026-12-15/16/17 setlerini gösterir ve tıklandığında dosyaya gider', async ({
		page
	}) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		await page.emulateMedia({ colorScheme: 'light' });
		await page.setViewportSize({ width: 1280, height: 900 });
		await page.goto('/arsiv');

		await expect(page.getByRole('heading', { name: 'Geçmiş dosyalar' })).toBeVisible({
			timeout: 15_000
		});
		await expect(page.getByText('15.12.2026')).toBeVisible();
		await expect(page.getByText('16.12.2026')).toBeVisible();
		await expect(page.getByText('17.12.2026')).toBeVisible();
		await expect(page.getByText('Aralık 2026')).toBeVisible();

		await page.waitForTimeout(200);
		await page.screenshot({ path: 'test-results/arsiv.png', fullPage: true });

		// Birine tıkla -> /dosya/2026-12-16
		await page.locator('a[href="/dosya/2026-12-16"]').first().click();
		await expect(page).toHaveURL(/\/dosya\/2026-12-16$/, { timeout: 15_000 });
		await expect(page.getByText(/DOSYA #2 · 16\.12\.2026/).first()).toBeVisible({
			timeout: 15_000
		});

		expect(pageErrors).toEqual([]);
	});

	test('arşiv denemesi: istemci puanı 100 ve 0 doğrulanır, sunucuya submission POST atılmaz', async ({
		page,
		request
	}) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		const submissionPosts: string[] = [];
		page.on('request', (req) => {
			if (req.method() === 'POST' && req.url().includes('submission')) {
				submissionPosts.push(req.url());
			}
		});

		// Yalan konumunu API'den oku
		const setRes = await request.get('/api/v1/sets/2026-12-16');
		expect(setRes.ok()).toBe(true);
		const setJson = (await setRes.json()) as { lie_position: number };
		const lieIdx = setJson.lie_position - 1;
		const truthIdx = (lieIdx + 1) % 5;

		await page.emulateMedia({ reducedMotion: 'reduce', colorScheme: 'light' });
		await page.setViewportSize({ width: 1280, height: 900 });
		await page.goto('/dosya/2026-12-16');

		const tryBtn = page.getByRole('button', { name: 'Önce kendin dene' }).first();
		await expect(tryBtn).toBeVisible({ timeout: 15_000 });
		await tryBtn.click();

		// 1. Durum: Yalan kartına 100 birim -> 100 puan
		const sliders = page.getByRole('slider');
		await expect(sliders).toHaveCount(5);
		await sliders.nth(lieIdx).focus();
		await page.keyboard.press('End');
		await expect(sliders.nth(lieIdx)).toHaveAttribute('aria-valuenow', '100');

		await page.screenshot({ path: 'test-results/archive-try.png', fullPage: true });

		await page.getByRole('button', { name: 'MÜHÜRLE' }).click();
		await expect(page.getByText('Arşiv denemesi — puana sayılmaz').first()).toBeVisible({
			timeout: 10_000
		});
		await expect(page.locator('.player-result .score-value')).toContainText('100');
		await expect(page.locator('.player-result')).toContainText('Kanmadın');

		// 2. Durum: Doğru karta 100 birim -> 0 puan
		await page.getByRole('button', { name: 'Tekrar dene' }).click();
		await expect(sliders).toHaveCount(5);
		await sliders.nth(truthIdx).focus();
		await page.keyboard.press('End');
		await expect(sliders.nth(truthIdx)).toHaveAttribute('aria-valuenow', '100');

		await page.getByRole('button', { name: 'MÜHÜRLE' }).click();
		await expect(page.getByText('Arşiv denemesi — puana sayılmaz').first()).toBeVisible({
			timeout: 10_000
		});
		await expect(page.locator('.player-result .score-value')).toContainText('0');
		await expect(page.locator('.player-result')).toContainText('Kandın');

		// Sunucuya hiçbir submission POST'u gitmemiş olmalı
		expect(submissionPosts).toEqual([]);
		expect(pageErrors).toEqual([]);
	});

	test('paylaşım: mühür sonrası panoya kart metinsiz share linki kopyalar ve link og:image döner', async ({
		browser,
		request
	}) => {
		const context = await browser.newContext({
			locale: 'tr-TR',
			permissions: ['clipboard-read', 'clipboard-write']
		});
		const page = await context.newPage();

		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		await page.emulateMedia({ reducedMotion: 'reduce' });
		await page.goto('/');
		await expect(page.getByText('Biri yalan. Hangisi?')).toBeVisible({ timeout: 15_000 });

		// Kart metinlerini topla (paylaşım metninde kesinlikle yer almamalı)
		const cardTexts = await page.locator('.statement-text').allTextContents();
		expect(cardTexts.length).toBe(5);

		const sliders = page.getByRole('slider');
		await sliders.nth(2).focus();
		await page.keyboard.press('End');
		await page.getByRole('button', { name: 'MÜHÜRLE' }).click();
		await expect(page.getByText(/MÜHÜRLENDİ/)).toBeVisible({ timeout: 10_000 });

		const shareBtn = page.getByRole('button', { name: 'Paylaş' });
		await expect(shareBtn).toBeVisible();
		await shareBtn.click();
		await expect(page.getByText('Kopyalandı')).toBeVisible();

		const todayRes = await request.get('/api/v1/sets/today');
		expect(todayRes.ok()).toBe(true);
		const todayJson = (await todayRes.json()) as { date: string };
		const todayDate = todayJson.date;

		const clipboardText = await page.evaluate(() => navigator.clipboard.readText());
		expect(clipboardText).toContain(`/api/v1/share/${todayDate}/`);
		expect(clipboardText).toContain('Günün Yalanı #');
		expect(clipboardText).toContain('mühürlendi');
		for (const text of cardTexts) {
			const snippet = text.trim().slice(0, 28);
			expect(clipboardText).not.toContain(snippet);
		}

		// Share linki GET 200 ve og:image içerir
		const urlMatch = new RegExp(`\\/api\\/v1\\/share\\/${todayDate}\\/[0-9a-f-]+`, 'i').exec(
			clipboardText
		);
		expect(urlMatch).not.toBeNull();
		const shareRes = await request.get(urlMatch![0]);
		expect(shareRes.status()).toBe(200);
		const html = await shareRes.text();
		expect(html).toContain('og:image');

		expect(pageErrors).toEqual([]);
		await context.close();
	});

	test('/arka-oda ve /kvkk açılır ve CC BY-SA atfını gösterir', async ({ page }) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		await page.emulateMedia({ colorScheme: 'light' });
		await page.setViewportSize({ width: 1280, height: 900 });

		await page.goto('/arka-oda');
		await expect(page.getByRole('heading', { name: 'Bilgiler nasıl üretiliyor?' })).toBeVisible({
			timeout: 15_000
		});
		await expect(page.getByText(/CC BY-SA 4\.0/).first()).toBeVisible();
		await expect(page.getByText(/SIL OFL/).first()).toBeVisible();
		await page.screenshot({ path: 'test-results/arka-oda.png', fullPage: true });

		await page.goto('/kvkk');
		await expect(page.getByRole('heading', { name: 'Kişisel Verilerin Korunması Aydınlatma Metni' })).toBeVisible({
			timeout: 15_000
		});
		await expect(page.locator('footer')).toContainText('CC BY-SA');

		expect(pageErrors).toEqual([]);
	});
});
