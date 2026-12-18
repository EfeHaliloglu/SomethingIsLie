import { expect, test, type Page } from '@playwright/test';

async function waitForTodayReady(page: Page): Promise<void> {
	await expect(page.getByText('Biri yalan. Hangisi?')).toBeVisible({ timeout: 15_000 });
	await expect(page.getByRole('slider')).toHaveCount(5);
}

async function pressKeyTimes(page: Page, key: string, count: number): Promise<void> {
	for (let i = 0; i < count; i++) {
		await page.keyboard.press(key);
	}
}

test.describe('Bugün ekranı — Yalan Makinesi', () => {
	test('açılışta ifade kartları görünür ve hokka doluyken mühür kapalıdır', async ({ page }) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		await page.goto('/');
		await waitForTodayReady(page);

		const sliders = page.getByRole('slider');
		await expect(sliders).toHaveCount(5);
		for (let i = 0; i < 5; i++) {
			await expect(sliders.nth(i)).toHaveAttribute('aria-valuenow', '0');
		}

		await expect(page.getByText('KALAN 100', { exact: true })).toBeVisible();
		const sealButton = page.getByRole('button', { name: 'MÜHÜRLE' });
		await expect(sealButton).toBeDisabled();
		await expect(page.getByText(/kalan 100 birim mürekkebi dağıtın/i)).toBeVisible();
		expect(pageErrors).toEqual([]);
	});

	test('klavye ile End/Home ve ok tuşlarıyla 100 birim dağıtılabilir', async ({ page }) => {
		await page.goto('/');
		await waitForTodayReady(page);

		const sliders = page.getByRole('slider');
		const sealButton = page.getByRole('button', { name: 'MÜHÜRLE' });

		// 1. karta odaklan, End ile tüm mürekkebi dök
		await sliders.nth(0).focus();
		await page.keyboard.press('End');
		await expect(sliders.nth(0)).toHaveAttribute('aria-valuenow', '100');
		await expect(page.getByText('KALAN 0', { exact: true })).toBeVisible();
		await expect(sealButton).toBeEnabled();

		// Home ile geri boşalt
		await page.keyboard.press('Home');
		await expect(sliders.nth(0)).toHaveAttribute('aria-valuenow', '0');
		await expect(page.getByText('KALAN 100', { exact: true })).toBeVisible();
		await expect(sealButton).toBeDisabled();

		// 3. karta 60, diğerlerine 10'ar dağıt (ArrowUp = +5)
		await sliders.nth(2).focus();
		await pressKeyTimes(page, 'ArrowUp', 12);
		await expect(sliders.nth(2)).toHaveAttribute('aria-valuenow', '60');
		await expect(sliders.nth(2)).toHaveAttribute('aria-valuetext', 'İfade 3: yüzde 60 güven');

		for (const idx of [0, 1, 3, 4]) {
			await sliders.nth(idx).focus();
			await pressKeyTimes(page, 'ArrowUp', 2);
			await expect(sliders.nth(idx)).toHaveAttribute('aria-valuenow', '10');
		}

		await expect(page.getByText('KALAN 0', { exact: true })).toBeVisible();
		await expect(sealButton).toBeEnabled();
	});

	test('mühürleme sonrası damga ve poligraf görünür, yenilemede korunur', async ({ page }) => {
		await page.emulateMedia({ colorScheme: 'light' });
		await page.goto('/');
		await waitForTodayReady(page);

		const sliders = page.getByRole('slider');

		// 3. kart üzerinde biraz duraksayıp 60, diğerlerine 10 dağıt (diğer kartlarda da iz biriksin)
		await sliders.nth(0).focus();
		await page.waitForTimeout(250);
		await pressKeyTimes(page, 'ArrowUp', 2);

		await sliders.nth(2).focus();
		await page.waitForTimeout(900);
		await pressKeyTimes(page, 'ArrowUp', 12);

		for (const idx of [1, 3, 4]) {
			await sliders.nth(idx).focus();
			await page.waitForTimeout(220);
			await pressKeyTimes(page, 'ArrowUp', 2);
		}

		const sealButton = page.getByRole('button', { name: 'MÜHÜRLE' });
		await expect(sealButton).toBeEnabled();
		await sealButton.click();

		await expect(page.getByText(/MÜHÜRLENDİ/)).toBeVisible({ timeout: 10_000 });
		await expect(page.getByRole('heading', { name: 'Senin poligrafın' })).toBeVisible();
		await expect(page.getByText(/duraksadın/)).toBeVisible();
		await expect(page.getByRole('img', { name: 'İfade 3 poligraf izi' })).toBeVisible();

		// Damga animasyonunun oturması için kısa bekleme, ardından tam sayfa ekran görüntüsü
		await page.waitForTimeout(800);
		await page.evaluate(() => window.scrollTo(0, 0));
		await page.waitForTimeout(150);
		await page.screenshot({ path: 'test-results/today-sealed.png', fullPage: true });

		// Sayfa yenilenince mühürlü hal ve dağılım korunur
		await page.reload();
		await waitForTodayReady(page);

		await expect(page.getByText(/MÜHÜRLENDİ/)).toBeVisible({ timeout: 10_000 });
		await expect(page.getByRole('heading', { name: 'Senin poligrafın' })).toBeVisible();

		const expected = ['10', '10', '60', '10', '10'];
		for (let i = 0; i < 5; i++) {
			await expect(sliders.nth(i)).toHaveAttribute('aria-valuenow', expected[i]);
			await expect(sliders.nth(i)).toHaveAttribute('aria-disabled', 'true');
		}
	});

	test('prefers-reduced-motion ile tüm akış sorunsuz çalışır', async ({ page }) => {
		await page.emulateMedia({ reducedMotion: 'reduce' });
		await page.goto('/');
		await waitForTodayReady(page);

		const sliders = page.getByRole('slider');
		await sliders.nth(1).focus();
		await page.keyboard.press('End');
		await expect(sliders.nth(1)).toHaveAttribute('aria-valuenow', '100');

		await page.getByRole('button', { name: 'MÜHÜRLE' }).click();
		await expect(page.getByText(/MÜHÜRLENDİ/)).toBeVisible({ timeout: 10_000 });
		await expect(page.getByRole('heading', { name: 'Senin poligrafın' })).toBeVisible();

		await page.reload();
		await waitForTodayReady(page);
		await expect(page.getByText(/MÜHÜRLENDİ/)).toBeVisible();
		await expect(sliders.nth(1)).toHaveAttribute('aria-valuenow', '100');
	});

	test('açık, karanlık oda ve 360px mobil ekran görüntülerini üretir', async ({ page }) => {
		await page.emulateMedia({ colorScheme: 'light' });
		await page.setViewportSize({ width: 1280, height: 900 });
		await page.goto('/');
		await waitForTodayReady(page);

		// Görsel inceleme için kısmi mürekkep dağıtımı (3. kart 55, 1. kart 20 -> kalan 25)
		const sliders = page.getByRole('slider');
		await sliders.nth(2).focus();
		await pressKeyTimes(page, 'ArrowUp', 11);
		await sliders.nth(0).focus();
		await pressKeyTimes(page, 'ArrowUp', 4);
		await page.evaluate(() => {
			(document.activeElement as HTMLElement | null)?.blur();
			window.scrollTo(0, 0);
		});
		// İmleç hareketiyle iğneyi biraz canlandır
		await page.mouse.move(220, 260);
		await page.mouse.move(780, 320, { steps: 6 });
		await page.waitForTimeout(450);

		await page.screenshot({ path: 'test-results/today-light.png', fullPage: false });

		// Karanlık oda anahtarı
		const darkToggle = page.getByRole('button', { name: /Karanlık oda/i });
		await darkToggle.click();
		await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
		await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
		await page.waitForTimeout(350);

		await page.screenshot({ path: 'test-results/today-dark.png', fullPage: false });

		// Tekrar açık tema ve 360x780 mobil görünüm
		await darkToggle.click();
		await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
		await page.setViewportSize({ width: 360, height: 780 });
		await page.waitForTimeout(300);

		const hasOverflow = await page.evaluate(
			() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1
		);
		expect(hasOverflow).toBe(false);

		await page.screenshot({ path: 'test-results/today-mobile.png', fullPage: false });
	});
});
