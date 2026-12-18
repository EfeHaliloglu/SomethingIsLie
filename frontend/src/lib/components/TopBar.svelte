<script lang="ts">
	import { formatTrDate, t } from '#lib/i18n/index.ts';
	import { themeState, toggleTheme } from '#lib/theme.svelte.ts';

	interface NavLink {
		href: string;
		label: string;
	}

	interface Props {
		setNumber: number | null;
		setDate: string | null;
		navLink?: NavLink | null;
	}

	let { setNumber = null, setDate = null, navLink = null }: Props = $props();

	// Visual-only audio toggle (default off in F4a)
	let soundEnabled = $state(false);

	const isDark = $derived(themeState.mode === 'dark');
	const fileLabel = $derived(
		setNumber !== null && setDate
			? t('topbar.fileLabel', { number: setNumber, date: formatTrDate(setDate) })
			: null
	);
</script>

<header class="topbar">
	<div class="topbar-inner">
		<a class="wordmark" href="/">{t('app.name')}</a>

		{#if fileLabel || navLink}
			<div class="center-meta">
				{#if fileLabel}
					<div class="dossier-id" aria-label={fileLabel}>{fileLabel}</div>
				{/if}
				{#if navLink}
					<nav class="topbar-nav" aria-label={navLink.label}>
						<a class="dossier-link" href={navLink.href}>{navLink.label}</a>
					</nav>
				{/if}
			</div>
		{/if}

		<div class="controls">
			<button
				type="button"
				class="icon-toggle"
				aria-pressed={soundEnabled}
				aria-label={soundEnabled ? t('topbar.soundOn') : t('topbar.soundOff')}
				title={t('topbar.soundLabel')}
				onclick={() => (soundEnabled = !soundEnabled)}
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
</header>

<style>
	.topbar {
		background: var(--paper-elevated);
		border-bottom: 1px solid var(--border-hairline);
		padding: var(--space-3) var(--space-4);
	}

	.topbar-inner {
		max-width: 56rem;
		margin: 0 auto;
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

	.center-meta {
		justify-self: center;
		display: flex;
		align-items: center;
		justify-content: center;
		flex-wrap: wrap;
		gap: var(--space-2) var(--space-3);
	}

	.dossier-id {
		font-family: var(--font-mono);
		font-size: 0.78rem;
		font-weight: 500;
		letter-spacing: 0.08em;
		color: var(--ink-muted);
		text-transform: uppercase;
		white-space: nowrap;
	}

	.topbar-nav {
		display: inline-flex;
		align-items: center;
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

	.controls {
		justify-self: end;
		display: flex;
		align-items: center;
		gap: var(--space-2);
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

	@media (max-width: 600px) {
		.topbar {
			padding: var(--space-2) var(--space-3);
		}

		.topbar-inner {
			grid-template-columns: 1fr auto;
			grid-template-rows: auto auto;
			row-gap: var(--space-1);
		}

		.wordmark {
			font-size: 1.12rem;
		}

		.center-meta {
			grid-column: 1 / -1;
			grid-row: 2;
			justify-self: start;
			justify-content: flex-start;
		}

		.dossier-id {
			font-size: 0.72rem;
		}

		.dossier-link {
			font-size: 0.72rem;
		}

		.controls {
			grid-column: 2;
			grid-row: 1;
		}
	}
</style>
