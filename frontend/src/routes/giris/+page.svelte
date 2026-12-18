<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { currentUser, login, register } from '#lib/api/auth.svelte.ts';
	import { ApiError, hasAccessToken, refresh } from '#lib/api/client.ts';
	import TopBar from '#lib/components/TopBar.svelte';
	import { t } from '#lib/i18n/index.ts';
	import { onMount } from 'svelte';

	type Tab = 'login' | 'register';

	let activeTab = $state<Tab>('login');
	let username = $state('');
	let password = $state('');
	let submitting = $state(false);
	let errorMessage = $state<string | null>(null);

	const passwordMeetsLength = $derived(password.length >= 10);

	function resolveNextPath(): string {
		const raw = page.url.searchParams.get('next');
		if (!raw) return '/sicil';
		// Only allow safe relative paths (prevent open redirects)
		if (raw.startsWith('/') && !raw.startsWith('//') && !raw.includes('\\')) {
			return raw;
		}
		return '/sicil';
	}

	function switchTab(next: Tab): void {
		if (activeTab === next) return;
		activeTab = next;
		errorMessage = null;
	}

	async function handleSubmit(e: SubmitEvent): Promise<void> {
		e.preventDefault();
		errorMessage = null;

		const cleanUser = username.trim();
		if (activeTab === 'register' && password.length < 10) {
			errorMessage = t('auth.passwordTooShort');
			return;
		}

		submitting = true;
		try {
			if (activeTab === 'login') {
				await login(cleanUser, password);
			} else {
				await register(cleanUser, password);
			}
			await goto(resolveNextPath(), { replace: true });
		} catch (err) {
			errorMessage = err instanceof ApiError ? err.detail : t('auth.errorGeneric');
		} finally {
			submitting = false;
		}
	}

	onMount(async () => {
		const tabParam = page.url.searchParams.get('sekme') ?? page.url.searchParams.get('tab');
		if (tabParam === 'kayit' || tabParam === 'register') {
			activeTab = 'register';
		}

		if (currentUser.value) {
			await goto(resolveNextPath(), { replace: true });
			return;
		}
		if (!hasAccessToken()) {
			const session = await refresh();
			if (session) {
				await goto(resolveNextPath(), { replace: true });
			}
		}
	});
</script>

<svelte:head>
	<title>{t('auth.pageTitle', { app: t('app.name') })}</title>
</svelte:head>

<div class="page-shell">
	<TopBar />

	<main class="auth-desk">
		<section class="auth-card" aria-labelledby="auth-heading">
			<header class="card-head">
				<span class="kicker">{t('sicil.folderTab')}</span>
				<h1 id="auth-heading" class="title">{t('auth.heading')}</h1>
			</header>

			<div class="tabs" role="tablist" aria-label={t('auth.heading')}>
				<button
					type="button"
					role="tab"
					id="tab-login"
					aria-selected={activeTab === 'login'}
					aria-controls="panel-auth"
					class="tab-btn"
					class:active={activeTab === 'login'}
					onclick={() => switchTab('login')}
				>
					{t('auth.tabLogin')}
				</button>
				<button
					type="button"
					role="tab"
					id="tab-register"
					aria-selected={activeTab === 'register'}
					aria-controls="panel-auth"
					class="tab-btn"
					class:active={activeTab === 'register'}
					onclick={() => switchTab('register')}
				>
					{t('auth.tabRegister')}
				</button>
			</div>

			<div
				id="panel-auth"
				role="tabpanel"
				aria-labelledby={activeTab === 'login' ? 'tab-login' : 'tab-register'}
				class="tab-panel"
			>
				{#if errorMessage}
					<div class="error-banner" role="alert">{errorMessage}</div>
				{/if}

				<form class="auth-form" onsubmit={(e) => void handleSubmit(e)}>
					<div class="field">
						<label for="auth-username" class="field-label">{t('auth.username')}</label>
						<input
							id="auth-username"
							name="username"
							type="text"
							required
							minlength={activeTab === 'register' ? 3 : 1}
							maxlength={24}
							autocomplete="username"
							class="field-input"
							bind:value={username}
							disabled={submitting}
						/>
						{#if activeTab === 'register'}
							<p class="field-hint">{t('auth.usernameHint')}</p>
						{/if}
					</div>

					<div class="field">
						<label for="auth-password" class="field-label">{t('auth.password')}</label>
						<input
							id="auth-password"
							name="password"
							type="password"
							required
							minlength={activeTab === 'register' ? 10 : 1}
							maxlength={128}
							autocomplete={activeTab === 'login' ? 'current-password' : 'new-password'}
							class="field-input"
							bind:value={password}
							disabled={submitting}
						/>
						{#if activeTab === 'register'}
							<p
								class="password-rule"
								class:met={passwordMeetsLength}
								aria-live="polite"
							>
								{passwordMeetsLength ? t('auth.passwordRuleOk') : t('auth.passwordRule')}
							</p>
						{/if}
					</div>

					{#if activeTab === 'register'}
						<p class="merge-note">{t('auth.guestMergeNote')}</p>
					{/if}

					<button type="submit" class="submit-btn" disabled={submitting}>
						{#if activeTab === 'login'}
							{submitting ? t('auth.loginSubmitting') : t('auth.loginSubmit')}
						{:else}
							{submitting ? t('auth.registerSubmitting') : t('auth.registerSubmit')}
						{/if}
					</button>
				</form>
			</div>
		</section>
	</main>
</div>

<style>
	.page-shell {
		flex: 1;
		display: flex;
		flex-direction: column;
		overflow-x: clip;
	}

	.auth-desk {
		flex: 1;
		width: 100%;
		max-width: 28rem;
		margin: 0 auto;
		padding: var(--space-7) var(--space-4) var(--space-8);
		display: flex;
		align-items: flex-start;
		justify-content: center;
	}

	.auth-card {
		width: 100%;
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-top: 4px solid var(--manila-edge);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
		padding: var(--space-6) var(--space-5);
	}

	.card-head {
		margin-bottom: var(--space-4);
	}

	.kicker {
		display: block;
		font-family: var(--font-mono);
		font-size: 0.68rem;
		font-weight: 600;
		letter-spacing: 0.12em;
		color: var(--red-text);
		margin-bottom: 4px;
	}

	.title {
		margin: 0;
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 32;
		font-size: 1.55rem;
		font-weight: 700;
		color: var(--ink);
		line-height: 1.2;
	}

	.tabs {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: var(--space-2);
		margin-bottom: var(--space-5);
		border-bottom: 1px solid var(--border-hairline);
		padding-bottom: var(--space-2);
	}

	.tab-btn {
		padding: 8px 12px;
		border: 1px solid transparent;
		border-radius: var(--radius);
		background: transparent;
		font-family: var(--font-mono);
		font-size: 0.82rem;
		font-weight: 600;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--ink-muted);
		cursor: pointer;
	}

	.tab-btn:hover {
		color: var(--ink);
		background: var(--paper-recessed);
	}

	.tab-btn.active {
		color: var(--ink);
		background: var(--paper-recessed);
		border-color: var(--border-strong);
		border-bottom: 2px solid var(--red);
	}

	.error-banner {
		margin-bottom: var(--space-4);
		padding: var(--space-3);
		border: 1px solid var(--red);
		border-left: 3px solid var(--red);
		border-radius: var(--radius);
		background: var(--red-wash);
		font-family: var(--font-mono);
		font-size: 0.8rem;
		color: var(--ink);
	}

	.auth-form {
		display: flex;
		flex-direction: column;
		gap: var(--space-4);
	}

	.field {
		display: flex;
		flex-direction: column;
		gap: 5px;
	}

	.field-label {
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		letter-spacing: 0.05em;
		color: var(--ink);
	}

	.field-input {
		width: 100%;
		padding: 10px 12px;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		background: var(--paper);
		color: var(--ink);
		font-family: var(--font-mono);
		font-size: 0.92rem;
	}

	.field-input:focus {
		border-color: var(--blue);
	}

	.field-hint {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 0.7rem;
		color: var(--ink-subtle);
	}

	.password-rule {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 0.72rem;
		color: var(--red-text);
	}

	.password-rule.met {
		color: var(--blue);
		font-weight: 600;
	}

	.merge-note {
		margin: 0;
		padding: var(--space-2) var(--space-3);
		background: color-mix(in srgb, var(--manila) 42%, var(--paper));
		border-left: 3px solid var(--manila-edge);
		font-family: var(--font-body);
		font-size: 0.92rem;
		color: var(--ink);
	}

	.submit-btn {
		margin-top: var(--space-1);
		padding: 11px 16px;
		border: 2px solid var(--red);
		border-radius: var(--radius);
		background: var(--red);
		color: #fffaf5;
		font-family: var(--font-mono);
		font-size: 0.84rem;
		font-weight: 600;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		cursor: pointer;
	}

	.submit-btn:hover:not(:disabled) {
		background: #a92520;
		border-color: #a92520;
	}

	.submit-btn:disabled {
		opacity: 0.65;
		cursor: not-allowed;
	}

	@media (max-width: 480px) {
		.auth-desk {
			padding: var(--space-5) var(--space-3) var(--space-7);
		}

		.auth-card {
			padding: var(--space-5) var(--space-4);
		}
	}
</style>
