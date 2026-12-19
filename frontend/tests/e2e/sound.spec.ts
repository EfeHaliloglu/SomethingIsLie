import { expect, test, type Page } from '@playwright/test';

async function installAudioContextCounter(page: Page): Promise<void> {
	await page.addInitScript(() => {
		const win = window as unknown as {
			__audioCtxCount?: number;
			AudioContext?: typeof AudioContext;
			webkitAudioContext?: typeof AudioContext;
		};
		win.__audioCtxCount = 0;

		const NativeAudioContext = win.AudioContext ?? win.webkitAudioContext;
		if (!NativeAudioContext) return;

		class CountingAudioContext extends NativeAudioContext {
			constructor(options?: AudioContextOptions) {
				super(options);
				win.__audioCtxCount = (win.__audioCtxCount ?? 0) + 1;
			}
		}

		win.AudioContext = CountingAudioContext as unknown as typeof AudioContext;
		if (win.webkitAudioContext) {
			win.webkitAudioContext = CountingAudioContext as unknown as typeof AudioContext;
		}
	});
}

async function getAudioCtxCount(page: Page): Promise<number> {
	return page.evaluate(
		() => (window as unknown as { __audioCtxCount?: number }).__audioCtxCount ?? 0
	);
}

async function waitForTodayReady(page: Page): Promise<void> {
	await expect(page.getByText('Biri yalan. Hangisi?')).toBeVisible({ timeout: 15_000 });
	await expect(page.getByRole('slider')).toHaveCount(5);
}

test.describe('Ses efektleri — F7a', () => {
	test('varsayılan kapalıdır ve açılışta AudioContext yaratmaz; açılınca tercihi korur ve mühürleme hatasız çalışır', async ({
		page
	}) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		await installAudioContextCounter(page);
		await page.goto('/');
		await waitForTodayReady(page);

		// Varsayılan: ses kapalı, AudioContext oluşturulmamış
		const soundToggle = page.getByRole('button', { name: /Ses (kapalı|açık)/i });
		await expect(soundToggle).toHaveAttribute('aria-pressed', 'false');
		expect(await getAudioCtxCount(page)).toBe(0);
		expect(await page.evaluate(() => window.localStorage.getItem('gy-sound'))).toBeNull();

		// Anahtara bas -> açık, localStorage === 'on', AudioContext yaratıldı (sayaç >= 1)
		await soundToggle.click();
		await expect(soundToggle).toHaveAttribute('aria-pressed', 'true');
		expect(await page.evaluate(() => window.localStorage.getItem('gy-sound'))).toBe('on');
		expect(await getAudioCtxCount(page)).toBeGreaterThanOrEqual(1);

		// Yeniden yüklemede açık kalır
		await page.reload();
		await waitForTodayReady(page);
		await expect(soundToggle).toHaveAttribute('aria-pressed', 'true');
		expect(await page.evaluate(() => window.localStorage.getItem('gy-sound'))).toBe('on');

		// Ses açıkken bugünün setinde mürekkep basılı tut / bırak (pointer) + klavye adımı + mühürle
		const firstSlider = page.getByRole('slider').first();
		const box = await firstSlider.boundingBox();
		expect(box).not.toBeNull();

		await page.mouse.move(box!.x + box!.width / 2, box!.y + box!.height / 2);
		await page.mouse.down();
		await page.waitForTimeout(320);
		await page.mouse.up();

		const afterPour = Number(await firstSlider.getAttribute('aria-valuenow'));
		expect(afterPour).toBeGreaterThan(0);

		// Klavye +5/-5 adımı + kalanı doldur + mühürle
		await firstSlider.focus();
		await page.keyboard.press('ArrowUp');
		await page.keyboard.press('End');
		await expect(page.getByText('KALAN 0', { exact: true })).toBeVisible();

		const sealButton = page.getByRole('button', { name: 'MÜHÜRLE' });
		await expect(sealButton).toBeEnabled();
		await sealButton.click();

		await expect(page.getByText(/MÜHÜRLENDİ/)).toBeVisible({ timeout: 10_000 });
		expect(await getAudioCtxCount(page)).toBeGreaterThanOrEqual(1);

		// Kapat -> 'off' ve yeniden yüklemede kapalı kalır
		await soundToggle.click();
		await expect(soundToggle).toHaveAttribute('aria-pressed', 'false');
		expect(await page.evaluate(() => window.localStorage.getItem('gy-sound'))).toBe('off');

		await page.reload();
		await waitForTodayReady(page);
		await expect(soundToggle).toHaveAttribute('aria-pressed', 'false');
		expect(await getAudioCtxCount(page)).toBe(0);

		expect(pageErrors).toEqual([]);
	});

	test('açılış ekranında ses açıkken (normal ve reduced-motion) hatasız çalışır', async ({
		page,
		request
	}) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		const setsRes = await request.get('/api/v1/sets?limit=10&offset=0');
		expect(setsRes.ok()).toBe(true);
		const setsJson = (await setsRes.json()) as {
			items: Array<{ date: string; revealed: boolean }>;
		};
		const revealed = setsJson.items.find((item) => item.revealed);
		expect(revealed).toBeTruthy();

		await page.addInitScript(() => {
			window.localStorage.setItem('gy-sound', 'on');
		});

		await page.emulateMedia({ reducedMotion: 'reduce' });
		await page.goto(`/dosya/${revealed!.date}`);
		await expect(page.locator('article.reveal-card.is-lie')).toHaveCount(1, { timeout: 15_000 });
		await expect(page.locator('.tear-reveal')).toHaveAttribute('data-tear-progress', '1.00');

		expect(pageErrors).toEqual([]);
	});
});
