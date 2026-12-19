import { expect, test, type Page } from '@playwright/test';

async function registerUser(page: Page, username: string, password: string): Promise<void> {
	await page.goto('/giris?sekme=kayit');
	await expect(page.getByRole('tab', { name: 'Kayıt' })).toHaveAttribute('aria-selected', 'true', {
		timeout: 15_000
	});
	await page.getByLabel('Kullanıcı adı').fill(username);
	await page.getByLabel('Parola').fill(password);
	await page.getByRole('button', { name: 'Hesap oluştur' }).click();
	await expect(page).toHaveURL(/\/sicil$/, { timeout: 15_000 });
	await expect(page.getByRole('heading', { name: username })).toBeVisible();
}

test.describe('F7c — Masa arayüzü ve KVKK eşitleme', () => {
	test('oturumsuz /masa ve /masa/{kod} akışları', async ({ page }) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		// Oturumsuz /masa -> /giris?next=/masa
		await page.goto('/masa');
		await expect(page).toHaveURL(/\/giris\?next=(\/|%2F)masa$/, { timeout: 15_000 });

		// Oturumsuz /masa/{kod} -> giriş çağrısı + /giris?next=/masa/{kod} bağlantısı
		await page.goto('/masa/ABCD-1234');
		await expect(
			page.getByRole('heading', { name: 'Bu masaya katılmak için giriş yap' })
		).toBeVisible({ timeout: 15_000 });
		const loginLink = page.getByRole('link', { name: 'Giriş yap' });
		await expect(loginLink).toHaveAttribute('href', /\/giris\?next=%2Fmasa%2FABCD-1234/);

		// KVKK güncel metni doğrula
		await page.goto('/kvkk');
		await expect(page.getByText(/Masa üyelikleri: masa adı, katılma zamanı/)).toBeVisible({
			timeout: 15_000
		});
		await expect(page.getByText(/Telegram sohbet kimliği/)).toBeVisible();
		await expect(
			page.getByText('tema (açık/karanlık), ses, dil ve okuma süresi tercihleri')
		).toBeVisible();
		await expect(page.getByText(/Üyesi kalmayan masa silinir\./)).toBeVisible();

		expect(pageErrors).toEqual([]);
	});

	test('iki kullanıcı: kurma, paylaşım, davetle katılma, hafta gezinmesi, çıkarma, ayrılma ve görseller', async ({
		browser
	}) => {
		const ts = Date.now().toString(36);
		const userA = `e2e_${ts}_a`;
		const userB = `e2e_${ts}_b`;
		const password = 'GununYalani_2026!';
		const tableName = `Sabah Masası ${ts.slice(-4)}`;

		const contextA = await browser.newContext({
			locale: 'tr-TR',
			permissions: ['clipboard-read', 'clipboard-write'],
			viewport: { width: 1280, height: 900 }
		});
		const contextB = await browser.newContext({
			locale: 'tr-TR',
			viewport: { width: 1280, height: 900 }
		});

		const pageA = await contextA.newPage();
		const pageB = await contextB.newPage();

		const errorsA: string[] = [];
		const errorsB: string[] = [];
		pageA.on('pageerror', (err) => errorsA.push(err.message));
		pageB.on('pageerror', (err) => errorsB.push(err.message));

		try {
			await pageA.emulateMedia({ colorScheme: 'light' });
			await pageB.emulateMedia({ colorScheme: 'light' });

			// İki yeni kullanıcı oluştur
			await registerUser(pageA, userA, password);
			await registerUser(pageB, userB, password);

			// /sicil -> Masalarım bağlantısı ve TopBar Masa öğesi
			await expect(pageA.locator('header nav').getByRole('link', { name: 'Masa' })).toBeVisible();
			const sicilMasaLink = pageA.getByRole('link', { name: /Masalarım/ });
			await expect(sicilMasaLink).toBeVisible();
			await sicilMasaLink.click();
			await expect(pageA).toHaveURL(/\/masa$/, { timeout: 15_000 });

			// Boş hâl metni
			await expect(
				pageA.getByText('Arkadaşlarınla haftalık sıralama. Kodu paylaş, aynı dosyaları oynayın.')
			).toBeVisible();

			// A klavye (Enter) ile masa kurar
			const nameInput = pageA.getByLabel('Masa adı');
			await nameInput.fill(tableName);
			await nameInput.press('Enter');

			await expect(pageA).toHaveURL(/\/masa\/[A-Za-z0-9-]+$/, { timeout: 15_000 });
			await expect(pageA.getByRole('heading', { name: tableName })).toBeVisible();

			// Kod XXXX-XXXX biçiminde görünür
			const codeEl = pageA.getByTestId('table-code');
			await expect(codeEl).toBeVisible();
			const displayedCode = (await codeEl.textContent())?.trim() ?? '';
			expect(displayedCode).toMatch(/^[A-Z0-9]{4}-[A-Z0-9]{4}$/);

			// Sıralama tablosu caption içerir ve yalnızca A vardır
			const tableA = pageA.locator('table.leaderboard-table');
			await expect(tableA.locator('caption')).toContainText(tableName);
			await expect(tableA.locator('tbody tr')).toHaveCount(1);
			await expect(tableA.locator('tbody tr[data-me="true"]')).toContainText(userA);
			await expect(tableA.locator('tbody tr[data-me="true"]')).toContainText('sahip');

			// Davet linkini panoya kopyala
			await pageA.getByRole('button', { name: 'Davet linkini paylaş' }).click();
			await expect(pageA.getByText('Davet linki kopyalandı')).toBeVisible();
			const clipboardText = await pageA.evaluate(() => navigator.clipboard.readText());
			expect(clipboardText).toContain('Günün Yalanı masama katıl:');
			expect(clipboardText).toContain('/masa/');

			const urlMatch = /https?:\/\/[^\s]+\/masa\/[^\s]+/.exec(clipboardText);
			expect(urlMatch).not.toBeNull();
			const inviteUrl = urlMatch![0];
			const tablePath = new URL(inviteUrl).pathname;

			// Liste ekran görüntüsü (masa-list.png)
			await pageA.goto('/masa');
			await expect(pageA.getByRole('link', { name: new RegExp(tableName) })).toBeVisible({
				timeout: 15_000
			});
			await expect(pageA.locator('.table-list')).toContainText('sahip');
			await pageA.waitForTimeout(200);
			await pageA.screenshot({ path: 'test-results/masa-list.png', fullPage: true });

			// B, koda göre katıl formunda büyük harf + tire biçimlendirme ve Enter ile 404 hata mesajı
			await pageB.goto('/masa');
			await expect(pageB.getByLabel('Masa kodu')).toBeVisible({ timeout: 15_000 });
			const codeInputB = pageB.getByLabel('Masa kodu');
			await codeInputB.fill('zzzz9999');
			await expect(codeInputB).toHaveValue('ZZZZ-9999');
			await codeInputB.press('Enter');
			await expect(pageB.getByRole('alert')).toContainText('Masa bulunamadı', { timeout: 10_000 });

			// B, davet linkine gider -> "Bu masaya katıl" -> sıralamada iki kişi, B vurgulu
			await pageB.goto(inviteUrl);
			const joinBtnB = pageB.getByRole('button', { name: 'Bu masaya katıl' });
			await expect(joinBtnB).toBeVisible({ timeout: 15_000 });
			await joinBtnB.click();

			const tableB = pageB.locator('table.leaderboard-table');
			await expect(tableB.locator('tbody tr')).toHaveCount(2, { timeout: 15_000 });
			const myRowB = tableB.locator('tbody tr[data-me="true"]');
			await expect(myRowB).toHaveCount(1);
			await expect(myRowB).toContainText(userB);
			await expect(myRowB).toHaveClass(/is-me/);

			// Hafta gezinmesi: ?week=2026-12-15 -> "14–20 Aralık 2026"
			await pageB.goto(`${tablePath}?week=2026-12-15`);
			const weekHeadingB = pageB.getByTestId('week-heading');
			await expect(weekHeadingB).toHaveText('14–20 Aralık 2026', { timeout: 15_000 });
			await expect(pageB.getByRole('button', { name: 'Sonraki hafta' })).toBeDisabled();

			// Ekran görüntüleri: masa-light.png, masa-dark.png, masa-mobile.png (2 üyeli tablo)
			await pageA.goto(`${tablePath}?week=2026-12-15`);
			await expect(pageA.locator('table.leaderboard-table tbody tr')).toHaveCount(2, {
				timeout: 15_000
			});
			await pageA.waitForTimeout(200);
			await pageA.screenshot({ path: 'test-results/masa-light.png', fullPage: true });

			const darkToggleA = pageA.getByRole('button', { name: /Karanlık oda/i });
			await darkToggleA.click();
			await expect(pageA.locator('html')).toHaveAttribute('data-theme', 'dark');
			await pageA.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
			await pageA.waitForTimeout(200);
			await pageA.screenshot({ path: 'test-results/masa-dark.png', fullPage: true });

			await darkToggleA.click();
			await expect(pageA.locator('html')).toHaveAttribute('data-theme', 'light');
			await pageA.setViewportSize({ width: 360, height: 780 });
			await pageA.waitForTimeout(200);
			const hasOverflow = await pageA.evaluate(
				() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1
			);
			expect(hasOverflow).toBe(false);
			await pageA.screenshot({ path: 'test-results/masa-mobile.png', fullPage: true });

			await pageA.setViewportSize({ width: 1280, height: 900 });

			// Önceki haftaya git -> başlık değişir, sonraki hafta aktif olur
			const initialWeekText = await weekHeadingB.textContent();
			await pageB.getByRole('button', { name: 'Önceki hafta' }).click();
			await expect(weekHeadingB).not.toHaveText(initialWeekText ?? '', { timeout: 15_000 });
			await expect(pageB.getByText('Bu hafta henüz açılmış dosya yok').first()).toBeVisible();
			await expect(pageB.getByRole('button', { name: 'Sonraki hafta' })).toBeEnabled();

			// Sahip A, B'yi çıkarır
			const rowBInA = pageA.locator('table.leaderboard-table tbody tr', { hasText: userB });
			await rowBInA.getByRole('button', { name: /Çıkar/i }).click();
			await pageA.getByRole('button', { name: 'Evet, çıkar' }).click();
			await expect(pageA.locator('table.leaderboard-table tbody tr')).toHaveCount(1, {
				timeout: 15_000
			});

			// B sayfayı yenileyince "Bu masaya katıl" ekranı görülür
			await pageB.reload();
			await expect(pageB.getByRole('button', { name: 'Bu masaya katıl' })).toBeVisible({
				timeout: 15_000
			});

			// A masadan ayrılır -> /masa listesinde masa yok
			await pageA.getByRole('button', { name: 'Masadan ayrıl' }).click();
			await pageA.getByRole('button', { name: 'Evet, ayrıl' }).click();
			await expect(pageA).toHaveURL(/\/masa$/, { timeout: 15_000 });
			await expect(pageA.getByText(tableName)).toHaveCount(0);
			await expect(
				pageA.getByText('Arkadaşlarınla haftalık sıralama. Kodu paylaş, aynı dosyaları oynayın.')
			).toBeVisible();

			expect(errorsA).toEqual([]);
			expect(errorsB).toEqual([]);
		} finally {
			await contextA.close();
			await contextB.close();
		}
	});
});
