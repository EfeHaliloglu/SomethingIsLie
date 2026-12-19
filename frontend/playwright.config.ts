import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
	testDir: './tests/e2e',
	fullyParallel: false,
	forbidOnly: !!process.env.CI,
	retries: process.env.CI ? 1 : 0,
	workers: 1,
	reporter: 'list',
	use: {
		baseURL: 'http://localhost:5199',
		locale: 'tr-TR',
		trace: 'on-first-retry',
		viewport: { width: 1280, height: 900 }
	},
	webServer: {
		command: 'pnpm dev --port 5199 --strictPort',
		url: 'http://localhost:5199',
		reuseExistingServer: !process.env.CI,
		timeout: 60_000
	},
	projects: [
		{
			name: 'chromium',
			use: { ...devices['Desktop Chrome'] }
		}
	]
});
