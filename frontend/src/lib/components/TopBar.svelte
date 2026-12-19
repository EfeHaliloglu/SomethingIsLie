<script lang="ts">
	import { page } from '$app/state';
	import { currentUser } from '#lib/api/auth.svelte.ts';
	import { formatDate, localeState, t, toggleLocale } from '#lib/i18n/index.ts';
	import { soundState, toggleSound } from '#lib/sound.svelte.ts';
	import { themeState, toggleTheme } from '#lib/theme.svelte.ts';

	interface NavLink {
		href: string;
		label: string;
	}

	interface Props {
		setNumber?: number | null;
		setDate?: string | null;
		navLink?: NavLink | null;
	}

	let { setNumber = null, setDate = null, navLink = null }: Props = $props();

	const locale = $derived(localeState.locale);
	const soundEnabled = $derived(soundState.enabled);
	const isDark = $derived(themeState.mode === 'dark');
	const user = $derived(currentUser.value);
	const pathname = $derived(page.url.pathname);
	const fileLabel = $derived(
		setNumber !== null && setDate
			? t('topbar.fileLabel', { number: setNumber, date: formatDate(setDate) })
			: null
	);
</script>

<header class="topbar">
	<div class="topbar-inner">
		<a class="wordmark" href="/">{t('app.name')}</a>

		<nav class="primary-nav" aria-label={t('nav.mainAria')}>
			<a class="nav-item" class:active={pathname === '/'} href="/">{t('nav.today')}</a>
			<span class="nav-dot" aria-hidden="true">·</span>
			<a
				class="nav-item"
				class:active={pathname === '/arsiv' || pathname.startsWith('/dosya/')}
				href="/arsiv"
			>
				{t('nav.archive')}
			</a>
			<span class="nav-dot" aria-hidden="true">·</span>
			{#if user}
				<a
					class="nav-item"
					class:active={pathname === '/masa' || pathname.startsWith('/masa/')}
					href="/masa"
				>
					{t('nav.tables')}
				</a>
				<span class="nav-dot" aria-hidden="true">·</span>
				<a
					class="nav-item nav-user"
					class:active={pathname === '/sicil'}
					href="/sicil"
					title={t('nav.record')}
				>
					<span class="sr-only">{t('nav.record')}: </span>
					<span class="nav-username">{user.username}</span>
				</a>
			{:else}
				<a class="nav-item" class:active={pathname === '/giris'} href="/giris">
					{t('nav.login')}
				</a>
			{/if}
		</nav>

		<div class="controls">
			<button
				type="button"
				class="lang-toggle"
				aria-label={t('topbar.langSwitchAria')}
				title={t('topbar.langSwitchAria')}
				onclick={toggleLocale}
			>
				<span class:lang-active={locale === 'tr'}>TR</span>
				<span class="lang-sep" aria-hidden="true">/</span>
				<span class:lang-active={locale === 'en'}>EN</span>
			</button>

			<button
				type="button"
				class="icon-toggle"
				aria-pressed={soundEnabled}
				aria-label={soundEnabled ? t('topbar.soundOn') : t('topbar.soundOff')}
				title={t('topbar.soundLabel')}
				onclick={toggleSound}
			>
				{#if soundEnabled}
					<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" focusable="false">
						<path
							d="M3 7.5h3.2L10.5 4v12l-4.3-3.5H3z"
							fill="none"
							stroke="currentColor"
							stroke-width="1.5"
							stroke-linejoin="round"
						/>
						<path
							d="M13.5 7.2a4 4 0 0 1 0 5.6M15.8 5a7 7 0 0 1 0 10"
							fill="none"
							stroke="currentColor"
							stroke-width="1.5"
							stroke-linecap="round"
						/>
					</svg>
				{:else}
					<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" focusable="false">
						<path
							d="M3 7.5h3.2L10.5 4v12l-4.3-3.5H3z"
							fill="none"
							stroke="currentColor"
							stroke-width="1.5"
							stroke-linejoin="round"
						/>
						<path
							d="M13.5 7.5l4 5m0-5l-4 5"
							fill="none"
							stroke="currentColor"
							stroke-width="1.5"
							stroke-linecap="round"
						/>
					</svg>
				{/if}
			</button>

			<button
				type="button"
				class="icon-toggle"
				aria-pressed={isDark}
				aria-label={isDark ? t('topbar.darkroomOn') : t('topbar.darkroomOff')}
				title={t('topbar.darkroomLabel')}
				onclick={toggleTheme}
			>
				{#if isDark}
					<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" focusable="false">
						<circle cx="10" cy="10" r="3.6" fill="none" stroke="currentColor" stroke-width="1.5" />
						<path
							d="M10 2.5v2M10 15.5v2M2.5 10h2M15.5 10h2M4.7 4.7l1.4 1.4M13.9 13.9l1.4 1.4M15.3 4.7l-1.4 1.4M6.1 13.9l-1.4 1.4"
							fill="none"
							stroke="currentColor"
							stroke-width="1.5"
							stroke-linecap="round"
						/>
					</svg>
				{:else}
					<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" focusable="false">
						<path
							d="M15.4 12.6A6.4 6.4 0 0 1 7.4 4.6a6.5 6.5 0 1 0 8 8z"
							fill="none"
							stroke="currentColor"
							stroke-width="1.5"
							stroke-linejoin="round"
						/>
					</svg>
				{/if}
			</button>
		</div>
	</div>

	{#if fileLabel || navLink}
		<div class="dossier-subbar">
			<div class="subbar-inner">
				{#if fileLabel}
					<div class="dossier-id" aria-label={fileLabel}>{fileLabel}</div>
				{/if}
				{#if navLink}
					<a class="dossier-link" href={navLink.href}>{navLink.label}</a>
				{/if}
			</div>
		</div>
	{/if}
</header>

<style>
	.topbar {
		background: var(--paper-elevated);
		border-bottom: 1px solid var(--border-hairline);
	}

	.topbar-inner {
		max-width: 56rem;
		margin: 0 auto;
		padding: var(--space-3) var(--space-4);
		display: grid;
		grid-template-columns: 1fr auto 1fr;
		align-items: center;
		gap: var(--space-2);
	}

	.wordmark {
		justify-self: start;
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 32;
		font-size: 1.25rem;
		font-weight: 700;
		letter-spacing: -0.02em;
		color: var(--ink);
		text-decoration: none;
		white-space: nowrap;
	}

	.primary-nav {
		justify-self: center;
		display: inline-flex;
		align-items: center;
		gap: var(--space-2);
		min-width: 0;
	}

	.nav-item {
		font-family: var(--font-mono);
		font-size: 0.78rem;
		font-weight: 500;
		letter-spacing: 0.04em;
		color: var(--ink-muted);
		text-decoration: none;
		padding: 3px 4px;
		border-bottom: 1.5px solid transparent;
		white-space: nowrap;
	}

	.nav-item:hover {
		color: var(--ink);
	}

	.nav-item.active {
		color: var(--ink);
		font-weight: 600;
		border-bottom-color: var(--red);
	}

	.nav-user {
		color: var(--blue);
		font-weight: 600;
		display: inline-flex;
		align-items: center;
		max-width: 14ch;
	}

	.nav-user.active {
		color: var(--blue);
		border-bottom-color: var(--blue);
	}

	.nav-username {
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.nav-dot {
		color: var(--ink-subtle);
		font-family: var(--font-mono);
		font-size: 0.75rem;
		opacity: 0.6;
	}

	.controls {
		justify-self: end;
		display: flex;
		align-items: center;
		gap: var(--space-2);
	}

	.lang-toggle {
		height: 34px;
		padding: 0 8px;
		display: inline-flex;
		align-items: center;
		gap: 3px;
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		background: transparent;
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 500;
		letter-spacing: 0.04em;
		color: var(--ink-subtle);
		cursor: pointer;
		white-space: nowrap;
		transition:
			background-color 140ms ease,
			color 140ms ease,
			border-color 140ms ease;
	}

	.lang-toggle:hover {
		color: var(--ink);
		border-color: var(--border-strong);
		background: var(--paper-recessed);
	}

	.lang-active {
		color: var(--ink);
		font-weight: 700;
	}

	.lang-sep {
		opacity: 0.55;
	}

	.icon-toggle {
		width: 34px;
		height: 34px;
		padding: 0;
		display: inline-flex;
		align-items: center;
		justify-content: center;
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		background: transparent;
		color: var(--ink-muted);
		cursor: pointer;
		transition:
			background-color 140ms ease,
			color 140ms ease,
			border-color 140ms ease;
	}

	.icon-toggle:hover {
		color: var(--ink);
		border-color: var(--border-strong);
		background: var(--paper-recessed);
	}

	.icon-toggle[aria-pressed='true'] {
		color: var(--red-text);
		border-color: var(--red);
		background: var(--red-wash);
	}

	.dossier-subbar {
		border-top: 1px solid var(--border-hairline);
		background: color-mix(in srgb, var(--paper-recessed) 55%, var(--paper-elevated));
	}

	.subbar-inner {
		max-width: 56rem;
		margin: 0 auto;
		padding: 6px var(--space-4);
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-1) var(--space-3);
	}

	.dossier-id {
		font-family: var(--font-mono);
		font-size: 0.74rem;
		font-weight: 500;
		letter-spacing: 0.08em;
		color: var(--ink-muted);
		text-transform: uppercase;
		white-space: nowrap;
	}

	.dossier-link {
		font-family: var(--font-mono);
		font-size: 0.74rem;
		font-weight: 600;
		letter-spacing: 0.05em;
		color: var(--blue);
		text-decoration: underline;
		text-underline-offset: 3px;
		white-space: nowrap;
	}

	.dossier-link:hover {
		color: var(--ink);
	}

	@media (max-width: 600px) {
		.topbar-inner {
			padding: var(--space-2) var(--space-3);
			grid-template-columns: 1fr auto;
			grid-template-rows: auto auto;
			row-gap: var(--space-2);
		}

		.wordmark {
			font-size: 1.12rem;
		}

		.primary-nav {
			grid-column: 1 / -1;
			grid-row: 2;
			justify-self: start;
			gap: 5px;
			max-width: 100%;
		}

		.nav-item {
			font-size: 0.72rem;
			padding: 3px 2px;
		}

		.nav-user {
			max-width: 11ch;
			flex-shrink: 1;
			min-width: 0;
		}

		.controls {
			grid-column: 2;
			grid-row: 1;
			gap: 6px;
		}

		.lang-toggle {
			height: 32px;
			padding: 0 6px;
			font-size: 0.68rem;
		}

		.icon-toggle {
			width: 32px;
			height: 32px;
		}

		.subbar-inner {
			padding: 5px var(--space-3);
		}

		.dossier-id,
		.dossier-link {
			font-size: 0.7rem;
		}
	}
</style>
