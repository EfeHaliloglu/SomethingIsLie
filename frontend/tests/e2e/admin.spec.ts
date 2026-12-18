import { expect, test } from '@playwright/test';

test.describe('Admin sayfası — /admin', () => {
	test('oturumsuz giriş formunu gösterir, noindex taşır ve yanlış parolada hata verir', async ({
		page
	}) => {
		const pageErrors: string[] = [];
		page.on('pageerror', (err) => pageErrors.push(err.message));

		await page.emulateMedia({ colorScheme: 'light' });
		await page.setViewportSize({ width: 1280, height: 900 });
		await page.goto('/admin');

		await expect(page.getByRole('heading', { name: 'Yönetici girişi' })).toBeVisible({
			timeout: 15_000
		});
		await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);

		const usernameInput = page.getByLabel('Kullanıcı adı');
		const passwordInput = page.getByLabel('Parola');
		await expect(usernameInput).toBeVisible();
		await expect(passwordInput).toBeVisible();

		await page.screenshot({ path: 'test-results/admin-login.png', fullPage: true });

		// Yanlış parola ile giriş denemesi
		await usernameInput.fill('olmayan_yonetici');
		await passwordInput.fill('yanlis-parola-123');
		await page.getByRole('button', { name: 'Giriş yap' }).click();

		const alert = page.getByRole('alert');
		await expect(alert).toBeVisible({ timeout: 10_000 });
		await expect(alert).not.toBeEmpty();

		expect(pageErrors).toEqual([]);
	});
});
