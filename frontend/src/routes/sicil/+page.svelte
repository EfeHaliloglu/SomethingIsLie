<script lang="ts">
	import { goto } from '$app/navigation';
	import {
		currentUser,
		deleteMe,
		fetchMe,
		fetchMeStats,
		logout,
		logoutAll,
		updateMe
	} from '#lib/api/auth.svelte.ts';
	import { ApiError, hasAccessToken, refresh } from '#lib/api/client.ts';
	import type { MeStats, User } from '#lib/api/types.ts';
	import TopBar from '#lib/components/TopBar.svelte';
	import { formatDate, formatPercent, localeState, t } from '#lib/i18n/index.ts';
	import CalibrationCurve from '#lib/instruments/CalibrationCurve.svelte';
	import Stamp from '#lib/instruments/Stamp.svelte';
	import { untrack } from 'svelte';

	type LoadState = 'loading' | 'ready' | 'error';

	const MUTATION_ORDER = ['number', 'date', 'place', 'person', 'superlative', 'cause'] as const;

	let loadState = $state<LoadState>('loading');
	let errorMessage = $state<string | null>(null);
	let user = $state<User | null>(null);
	let stats = $state<MeStats | null>(null);
	let requestSeq = 0;

	// Settings state
	let polygraphBusy = $state(false);
	let polygraphNotice = $state<string | null>(null);
	let polygraphError = $state<string | null>(null);
	let authActionBusy = $state(false);

	// Two-step delete account state
	let deleteOpen = $state(false);
	let deletePassword = $state('');
	let deleteBusy = $state(false);
	let deleteError = $state<string | null>(null);

	interface MutationRow {
		key: (typeof MUTATION_ORDER)[number];
		label: string;
		played: number;
		fooled: number;
		rate: number | null;
	}

	const mutationRows = $derived.by<MutationRow[]>(() => {
		const raw = stats?.mutations ?? {};
		return MUTATION_ORDER.map((key) => {
			const pair = raw[key];
			const played = pair ? Number(pair[0] ?? 0) : 0;
			const fooled = pair ? Number(pair[1] ?? 0) : 0;
			const rate = played > 0 ? Math.round((fooled / played) * 100) : null;
			return {
				key,
				label: t(`sicil.mutationLabels.${key}`),
				played,
				fooled,
				rate
			};
		});
	});

	const weakestMutation = $derived.by(() => {
		let best: MutationRow | null = null;
		for (const row of mutationRows) {
			if (row.played < 2 || row.fooled <= 0 || row.rate === null) continue;
			if (
				!best ||
				row.rate > (best.rate ?? -1) ||
				(row.rate === best.rate && row.played > best.played)
			) {
				best = row;
			}
		}
		return best;
	});

	const recentHistory = $derived(stats ? stats.history.slice().reverse() : []);

	async function loadSicil(): Promise<void> {
		const seq = ++requestSeq;
		loadState = 'loading';
		errorMessage = null;

		try {
			if (!hasAccessToken()) {
				const session = await refresh();
				if (seq !== requestSeq) return;
				if (!session) {
					await goto('/giris?next=/sicil', { replace: true });
					return;
				}
			}

			const [meData, statsData] = await Promise.all([fetchMe(), fetchMeStats()]);
			if (seq !== requestSeq) return;
			user = meData;
			stats = statsData;
			loadState = 'ready';
		} catch (err) {
			if (seq !== requestSeq) return;
			if (err instanceof ApiError && err.status === 401) {
				await goto('/giris?next=/sicil', { replaceState: true });
				return;
			}
			loadState = 'error';
			errorMessage = err instanceof ApiError ? err.detail : t('sicil.errorLoad');
		}
	}

	async function handleTogglePolygraph(): Promise<void> {
		if (!user || polygraphBusy) return;
		const nextValue = !user.polygraph_opt_in;
		polygraphBusy = true;
		polygraphError = null;
		polygraphNotice = null;
		try {
			const updated = await updateMe({ polygraph_opt_in: nextValue });
			user = updated;
			polygraphNotice = t('sicil.polygraphSaved');
		} catch (err) {
			polygraphError = err instanceof ApiError ? err.detail : t('sicil.errorLoad');
		} finally {
			polygraphBusy = false;
		}
	}

	async function handleLogout(): Promise<void> {
		if (authActionBusy) return;
		authActionBusy = true;
		try {
			await logout();
			await goto('/');
		} finally {
			authActionBusy = false;
		}
	}

	async function handleLogoutAll(): Promise<void> {
		if (authActionBusy) return;
		authActionBusy = true;
		try {
			await logoutAll();
			await goto('/');
		} finally {
			authActionBusy = false;
		}
	}

	async function handleDeleteAccount(e: SubmitEvent): Promise<void> {
		e.preventDefault();
		if (deleteBusy || !deletePassword) return;
		deleteBusy = true;
		deleteError = null;
		try {
			await deleteMe(deletePassword);
			await goto('/', { replace: true });
		} catch (err) {
			deleteError = err instanceof ApiError ? err.detail : t('auth.errorGeneric');
		} finally {
			deleteBusy = false;
		}
	}

	function historyHref(date: string, lang: string | undefined): string {
		const edition = lang === 'en' ? 'en' : 'tr';
		if (edition !== localeState.locale) {
			return `/dosya/${date}?lang=${edition}`;
		}
		return `/dosya/${date}`;
	}

	$effect(() => {
		void localeState.locale;
		untrack(() => {
			if (currentUser.value) {
				user = currentUser.value;
			}
			void loadSicil();
		});
	});
</script>

<svelte:head>
	<title>{t('sicil.pageTitle', { app: t('app.name') })}</title>
</svelte:head>

<div class="page-shell">
	<TopBar />

	<main class="desk">
		{#if loadState === 'loading'}
			<div class="status-sheet" role="status" aria-live="polite">
				<p class="status-mono">{t('sicil.loading')}</p>
			</div>
		{:else if loadState === 'error'}
			<section class="status-sheet" role="alert">
				<h1 class="status-title">{t('sicil.errorLoad')}</h1>
				{#if errorMessage}
					<p class="status-body">{errorMessage}</p>
				{/if}
				<button type="button" class="outline-btn" onclick={() => void loadSicil()}>
					{t('today.retry')}
				</button>
			</section>
		{:else if user && stats}
			<article class="manila-folder" aria-labelledby="sicil-username">
				<div class="folder-tab" aria-hidden="true">
					<span>{t('sicil.folderTab')}</span>
					<span class="tab-code">#{user.id.slice(0, 6).toUpperCase()}</span>
				</div>

				<div class="folder-body">
					<div class="dossier-sheet">
						<!-- Dossier header + big calibration grade stamp -->
						<header class="dossier-head">
							<div class="identity-block">
								<span class="kicker">{t('sicil.folderTab')}</span>
								<h1 id="sicil-username" class="username-title">{user.username}</h1>
								<p class="member-since">
									{t('sicil.memberSince', { date: formatDate(user.created_at) })}
								</p>
								<a class="tables-link" href="/masa">
									<span>{t('sicil.tablesLink')}</span>
									<span aria-hidden="true">→</span>
								</a>
							</div>

							<div class="grade-block" aria-label={t('sicil.gradeHeading')}>
								<span class="grade-label">{t('sicil.gradeHeading')}</span>
								{#if stats.calibration_grade}
									<div class="grade-stamp-wrap">
										<Stamp
											text={stats.calibration_grade}
											tone="red"
											inline={true}
											announce={false}
											tilt={-5}
										/>
									</div>
									{#if stats.calibration_error !== null}
										<span class="grade-meta">
											{t('sicil.gradeErrorNote', {
												error: Math.round(stats.calibration_error)
											})}
										</span>
									{/if}
								{:else}
									<div class="grade-placeholder">
										<span class="grade-pending-title">{t('sicil.gradeNeedMore')}</span>
										<span class="grade-pending-sub">
											{t('sicil.gradeProgress', { count: Math.min(stats.games_scored, 3) })}
										</span>
									</div>
								{/if}
							</div>
						</header>

						<!-- Case-file summary metrics -->
						<section class="dossier-section" aria-labelledby="stats-heading">
							<h2 id="stats-heading" class="section-heading">{t('sicil.statsHeading')}</h2>
							<dl class="stats-grid">
								<div class="stat-cell">
									<dt>{t('sicil.currentStreak')}</dt>
									<dd>{t('sicil.streakDays', { count: stats.current_streak })}</dd>
								</div>
								<div class="stat-cell">
									<dt>{t('sicil.bestStreak')}</dt>
									<dd>{t('sicil.streakDays', { count: stats.best_streak })}</dd>
								</div>
								<div class="stat-cell">
									<dt>{t('sicil.gamesScored')}</dt>
									<dd>{stats.games_scored}</dd>
								</div>
								<div class="stat-cell">
									<dt>{t('sicil.avgScore')}</dt>
									<dd>{stats.avg_score !== null ? Math.round(stats.avg_score) : '—'}</dd>
								</div>
								<div class="stat-cell">
									<dt>{t('sicil.bestScore')}</dt>
									<dd>{stats.best_score !== null ? Math.round(stats.best_score) : '—'}</dd>
								</div>
								<div class="stat-cell">
									<dt>{t('sicil.liesCaught')}</dt>
									<dd>{stats.lies_caught}</dd>
								</div>
							</dl>
						</section>

						<!-- Hand-drawn Calibration Curve -->
						<section class="dossier-section" aria-labelledby="curve-heading">
							<div class="section-head-row">
								<div>
									<h2 id="curve-heading" class="section-heading">{t('sicil.curveHeading')}</h2>
									<p class="section-sub">{t('sicil.curveSubtitle')}</p>
								</div>
							</div>
							<CalibrationCurve calibration={stats.calibration} />
						</section>

						<!-- Mutation Profile -->
						<section class="dossier-section" aria-labelledby="mutations-heading">
							<h2 id="mutations-heading" class="section-heading">{t('sicil.mutationsHeading')}</h2>

							{#if weakestMutation}
								<p class="weakness-callout">
									{t(`sicil.mutationWeakness.${weakestMutation.key}`)}
									<span class="weakness-ratio">
										({t('sicil.mutationsPlayed', {
											fooled: weakestMutation.fooled,
											played: weakestMutation.played
										})})
									</span>
								</p>
							{:else}
								<p class="muted-note">{t('sicil.mutationsEmpty')}</p>
							{/if}

							<ul class="mutation-list">
								{#each mutationRows as row (row.key)}
									<li class="mutation-row">
										<span class="mutation-name">{row.label}</span>
										<div class="mutation-bar-wrap" aria-hidden="true">
											<div
												class="mutation-bar-fill"
												style="width: {row.rate ?? 0}%"
											></div>
										</div>
										<span class="mutation-val">
											{#if row.played > 0}
												{formatPercent(row.rate ?? 0)} ({row.fooled}/{row.played})
											{:else}
												—
											{/if}
										</span>
									</li>
								{/each}
							</ul>
						</section>

						<!-- Recent History -->
						<section class="dossier-section" aria-labelledby="history-heading">
							<h2 id="history-heading" class="section-heading">{t('sicil.historyHeading')}</h2>
							{#if recentHistory.length === 0}
								<p class="muted-note">{t('sicil.historyEmpty')}</p>
							{:else}
								<ul class="history-list">
									{#each recentHistory as item (`${item.date}:${item.lang ?? 'tr'}`)}
										<li class="history-row">
											<a class="history-link" href={historyHref(item.date, item.lang)}>
												<span class="history-num">#{item.number}</span>
												<span class="history-lang">{(item.lang ?? 'tr').toUpperCase()}</span>
												<span class="history-date">{formatDate(item.date)}</span>
												<span class="history-score">
													{t('sicil.historyScore', { score: Math.round(item.score) })}
												</span>
											</a>
										</li>
									{/each}
								</ul>
							{/if}
						</section>

						<!-- Settings -->
						<section class="dossier-section settings-section" aria-labelledby="settings-heading">
							<h2 id="settings-heading" class="section-heading">{t('sicil.settingsHeading')}</h2>

							<div class="setting-row">
								<div class="setting-copy">
									<label for="polygraph-switch" class="setting-title">
										{t('sicil.polygraphToggle')}
									</label>
									<p class="setting-hint">{t('sicil.polygraphHint')}</p>
								</div>
								<button
									id="polygraph-switch"
									type="button"
									role="switch"
									aria-checked={user.polygraph_opt_in}
									aria-label={t('sicil.polygraphToggle')}
									class="switch-btn"
									class:on={user.polygraph_opt_in}
									disabled={polygraphBusy}
									onclick={() => void handleTogglePolygraph()}
								>
									<span class="switch-thumb" aria-hidden="true"></span>
								</button>
							</div>

							{#if polygraphNotice}
								<p class="setting-feedback" role="status" aria-live="polite">
									{polygraphNotice}
								</p>
							{/if}
							{#if polygraphError}
								<p class="setting-error" role="alert">{polygraphError}</p>
							{/if}

							<div class="session-actions">
								<button
									type="button"
									class="outline-btn"
									disabled={authActionBusy}
									onclick={() => void handleLogout()}
								>
									{t('sicil.logout')}
								</button>
								<button
									type="button"
									class="outline-btn"
									disabled={authActionBusy}
									onclick={() => void handleLogoutAll()}
								>
									{t('sicil.logoutAll')}
								</button>
							</div>

							<!-- Danger zone: Delete Account -->
							<div class="danger-box">
								{#if !deleteOpen}
									<button
										type="button"
										class="danger-trigger"
										onclick={() => {
											deleteOpen = true;
											deletePassword = '';
											deleteError = null;
										}}
									>
										{t('sicil.deleteOpen')}
									</button>
								{:else}
									<form class="delete-form" onsubmit={(e) => void handleDeleteAccount(e)}>
										<p class="delete-warning">{t('sicil.deleteWarning')}</p>
										{#if deleteError}
											<p class="setting-error" role="alert">{deleteError}</p>
										{/if}
										<label for="delete-password" class="field-label">
											{t('sicil.deletePasswordLabel')}
										</label>
										<input
											id="delete-password"
											type="password"
											required
											autocomplete="current-password"
											class="field-input"
											bind:value={deletePassword}
											disabled={deleteBusy}
										/>
										<div class="delete-actions">
											<button
												type="submit"
												class="danger-confirm-btn"
												disabled={deleteBusy || !deletePassword}
											>
												{deleteBusy ? t('sicil.deleteDeleting') : t('sicil.deleteConfirm')}
											</button>
											<button
												type="button"
												class="outline-btn"
												disabled={deleteBusy}
												onclick={() => {
													deleteOpen = false;
													deletePassword = '';
													deleteError = null;
												}}
											>
												{t('sicil.deleteCancel')}
											</button>
										</div>
									</form>
								{/if}
							</div>

							<p class="kvkk-inline">
								{t('sicil.kvkkNote')}
								<a href="/kvkk">{t('sicil.kvkkLink')}</a>
							</p>
						</section>
					</div>
				</div>
			</article>
		{/if}
	</main>
</div>

<style>
	.page-shell {
		flex: 1;
		display: flex;
		flex-direction: column;
		overflow-x: clip;
	}

	.desk {
		flex: 1;
		width: 100%;
		max-width: 46rem;
		margin: 0 auto;
		padding: var(--space-5) var(--space-4) var(--space-8);
	}

	.manila-folder {
		position: relative;
	}

	.folder-tab {
		display: inline-flex;
		align-items: center;
		gap: var(--space-2);
		padding: 7px 16px 6px;
		margin-left: var(--space-3);
		background: var(--manila-tab);
		border: 1px solid var(--manila-edge);
		border-bottom: none;
		border-radius: 5px 5px 0 0;
		font-family: var(--font-mono);
		font-size: 0.7rem;
		font-weight: 700;
		letter-spacing: 0.1em;
		color: var(--manila-ink);
	}

	.tab-code {
		opacity: 0.7;
		font-weight: 500;
	}

	.folder-body {
		background: var(--manila);
		border: 1px solid var(--manila-edge);
		border-radius: var(--radius) 4px 4px 4px;
		box-shadow: 0 6px 20px var(--manila-shadow);
		padding: var(--space-4);
	}

	.dossier-sheet {
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
		padding: var(--space-6) var(--space-5);
		display: flex;
		flex-direction: column;
		gap: var(--space-6);
	}

	.dossier-head {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-4);
		padding-bottom: var(--space-5);
		border-bottom: 2px solid var(--border-strong);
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

	.username-title {
		margin: 0;
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 36;
		font-size: clamp(1.45rem, 4vw, 1.95rem);
		font-weight: 700;
		color: var(--ink);
		line-height: 1.15;
		word-break: break-word;
	}

	.member-since {
		margin: 6px 0 0;
		font-family: var(--font-mono);
		font-size: 0.74rem;
		color: var(--ink-muted);
	}

	.tables-link {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		margin-top: var(--space-3);
		padding: 5px 11px;
		border: 1px solid var(--blue);
		border-radius: var(--radius);
		background: color-mix(in srgb, var(--blue) 8%, var(--paper));
		font-family: var(--font-mono);
		font-size: 0.74rem;
		font-weight: 600;
		letter-spacing: 0.04em;
		color: var(--blue);
		text-decoration: none;
		transition:
			background-color 140ms ease,
			color 140ms ease;
	}

	.tables-link:hover {
		background: var(--blue);
		color: var(--on-blue);
	}

	.grade-block {
		display: flex;
		flex-direction: column;
		align-items: flex-end;
		gap: 6px;
		text-align: right;
	}

	.grade-label {
		font-family: var(--font-mono);
		font-size: 0.66rem;
		font-weight: 600;
		letter-spacing: 0.1em;
		text-transform: uppercase;
		color: var(--ink-muted);
	}

	.grade-stamp-wrap {
		padding: 4px 2px;
	}

	.grade-meta {
		font-family: var(--font-mono);
		font-size: 0.72rem;
		color: var(--ink-muted);
		font-variant-numeric: tabular-nums;
	}

	.grade-placeholder {
		padding: 9px 14px;
		border: 1.5px dashed var(--border-strong);
		border-radius: var(--radius);
		background: var(--paper);
		display: flex;
		flex-direction: column;
		gap: 2px;
	}

	.grade-pending-title {
		font-family: var(--font-mono);
		font-size: 0.78rem;
		font-weight: 600;
		color: var(--ink);
	}

	.grade-pending-sub {
		font-family: var(--font-mono);
		font-size: 0.68rem;
		color: var(--ink-muted);
	}

	.dossier-section {
		padding-top: var(--space-1);
		border-top: 1px dashed var(--border-hairline);
	}

	.dossier-section:first-of-type {
		border-top: none;
		padding-top: 0;
	}

	.section-heading {
		margin: 0 0 var(--space-3);
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 700;
		letter-spacing: 0.1em;
		text-transform: uppercase;
		color: var(--ink-muted);
	}

	.section-sub {
		margin: calc(-1 * var(--space-2)) 0 var(--space-3);
		font-family: var(--font-body);
		font-size: 0.94rem;
		color: var(--ink-muted);
	}

	.stats-grid {
		margin: 0;
		display: grid;
		grid-template-columns: repeat(3, 1fr);
		gap: var(--space-3);
	}

	.stat-cell {
		padding: var(--space-3);
		background: var(--paper);
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
	}

	.stat-cell dt {
		font-family: var(--font-mono);
		font-size: 0.68rem;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--ink-muted);
		margin-bottom: 4px;
	}

	.stat-cell dd {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 1.3rem;
		font-weight: 700;
		font-variant-numeric: tabular-nums;
		color: var(--ink);
	}

	.weakness-callout {
		margin: 0 0 var(--space-3);
		padding: var(--space-2) var(--space-3);
		border-left: 3px solid var(--red);
		background: var(--red-wash);
		font-family: var(--font-body);
		font-size: 1.04rem;
		font-weight: 600;
		color: var(--ink);
	}

	.weakness-ratio {
		font-family: var(--font-mono);
		font-size: 0.78rem;
		font-weight: 500;
		color: var(--ink-muted);
		margin-left: 6px;
	}

	.muted-note {
		margin: 0 0 var(--space-3);
		font-family: var(--font-body);
		font-size: 0.96rem;
		color: var(--ink-muted);
	}

	.mutation-list {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: var(--space-2);
	}

	.mutation-row {
		display: grid;
		grid-template-columns: 5.8rem 1fr 6.5rem;
		align-items: center;
		gap: var(--space-3);
		font-family: var(--font-mono);
		font-size: 0.78rem;
	}

	.mutation-name {
		color: var(--ink);
		font-weight: 500;
	}

	.mutation-bar-wrap {
		height: 8px;
		background: var(--paper-recessed);
		border: 1px solid var(--border-hairline);
		border-radius: 1px;
		overflow: hidden;
	}

	.mutation-bar-fill {
		height: 100%;
		background: var(--red);
		opacity: 0.82;
	}

	.mutation-val {
		text-align: right;
		font-variant-numeric: tabular-nums;
		color: var(--ink-muted);
		font-size: 0.74rem;
	}

	.history-list {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: 6px;
	}

	.history-link {
		display: grid;
		grid-template-columns: 3.4rem auto 1fr auto;
		align-items: center;
		gap: var(--space-2);
		padding: 8px 12px;
		background: var(--paper);
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		text-decoration: none;
		color: var(--ink);
		font-family: var(--font-mono);
		font-size: 0.8rem;
	}

	.history-lang {
		display: inline-block;
		padding: 1px 5px;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		background: var(--paper-recessed);
		font-size: 0.65rem;
		font-weight: 700;
		letter-spacing: 0.06em;
		color: var(--ink-muted);
	}

	.history-link:hover {
		border-color: var(--blue);
		background: var(--paper-recessed);
	}

	.history-num {
		font-weight: 700;
		color: var(--blue);
	}

	.history-date {
		color: var(--ink-muted);
		font-variant-numeric: tabular-nums;
	}

	.history-score {
		font-weight: 600;
		font-variant-numeric: tabular-nums;
	}

	/* Settings */
	.setting-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-4);
		padding: var(--space-3);
		background: var(--paper);
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
	}

	.setting-title {
		display: block;
		font-family: var(--font-body);
		font-size: 1rem;
		font-weight: 600;
		color: var(--ink);
		cursor: pointer;
	}

	.setting-hint {
		margin: 2px 0 0;
		font-family: var(--font-mono);
		font-size: 0.72rem;
		color: var(--ink-muted);
	}

	.switch-btn {
		flex-shrink: 0;
		width: 48px;
		height: 26px;
		padding: 2px;
		border: 1.5px solid var(--border-strong);
		border-radius: 999px;
		background: var(--paper-recessed);
		display: inline-flex;
		align-items: center;
		cursor: pointer;
		transition:
			background-color 140ms ease,
			border-color 140ms ease;
	}

	.switch-btn.on {
		background: var(--blue);
		border-color: var(--blue);
	}

	.switch-thumb {
		width: 18px;
		height: 18px;
		border-radius: 50%;
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		transform: translateX(0);
		transition: transform 140ms ease;
	}

	.switch-btn.on .switch-thumb {
		transform: translateX(22px);
		border-color: transparent;
		background: var(--on-blue);
	}

	.setting-feedback {
		margin: var(--space-2) 0 0;
		font-family: var(--font-mono);
		font-size: 0.74rem;
		color: var(--blue);
	}

	.setting-error {
		margin: var(--space-2) 0 0;
		font-family: var(--font-mono);
		font-size: 0.76rem;
		color: var(--red-text);
	}

	.session-actions {
		margin-top: var(--space-4);
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-2);
	}

	.outline-btn {
		padding: 8px 14px;
		border: 1.5px solid var(--border-strong);
		border-radius: var(--radius);
		background: transparent;
		color: var(--ink);
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		letter-spacing: 0.04em;
		cursor: pointer;
	}

	.outline-btn:hover:not(:disabled) {
		background: var(--paper-recessed);
		border-color: var(--ink);
	}

	.danger-box {
		margin-top: var(--space-4);
		padding-top: var(--space-4);
		border-top: 1px dashed var(--border-hairline);
	}

	.danger-trigger {
		padding: 7px 13px;
		border: 1.5px solid var(--red);
		border-radius: var(--radius);
		background: transparent;
		color: var(--red-text);
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		cursor: pointer;
	}

	.danger-trigger:hover {
		background: var(--red-wash);
	}

	.delete-form {
		padding: var(--space-4);
		border: 1px solid var(--red);
		border-left: 3px solid var(--red);
		border-radius: var(--radius);
		background: var(--red-wash);
		display: flex;
		flex-direction: column;
		gap: var(--space-3);
	}

	.delete-warning {
		margin: 0;
		font-family: var(--font-body);
		font-size: 0.95rem;
		color: var(--ink);
	}

	.field-label {
		font-family: var(--font-mono);
		font-size: 0.74rem;
		font-weight: 600;
		color: var(--ink);
	}

	.field-input {
		width: 100%;
		max-width: 22rem;
		padding: 8px 10px;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		background: var(--paper-elevated);
		color: var(--ink);
		font-family: var(--font-mono);
		font-size: 0.88rem;
	}

	.delete-actions {
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-2);
	}

	.danger-confirm-btn {
		padding: 8px 14px;
		border: 1.5px solid var(--red);
		border-radius: var(--radius);
		background: var(--red);
		color: #fffaf5;
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		cursor: pointer;
	}

	.danger-confirm-btn:disabled {
		opacity: 0.6;
		cursor: not-allowed;
	}

	.kvkk-inline {
		margin: var(--space-4) 0 0;
		font-family: var(--font-mono);
		font-size: 0.72rem;
		color: var(--ink-muted);
	}

	.kvkk-inline a {
		color: var(--blue);
		text-underline-offset: 3px;
	}

	.status-sheet {
		margin-top: var(--space-6);
		padding: var(--space-6) var(--space-5);
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
	}

	.status-title {
		margin: 0 0 var(--space-2);
		font-family: var(--font-display);
		font-size: 1.35rem;
	}

	.status-body {
		margin: 0 0 var(--space-4);
		color: var(--ink-muted);
	}

	.status-mono {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 0.84rem;
		color: var(--ink-muted);
	}

	@media (max-width: 600px) {
		.desk {
			padding: var(--space-4) var(--space-3) var(--space-7);
		}

		.folder-body {
			padding: var(--space-2);
		}

		.dossier-sheet {
			padding: var(--space-4) var(--space-3);
		}

		.grade-block {
			align-items: flex-start;
			text-align: left;
		}

		.stats-grid {
			grid-template-columns: repeat(2, 1fr);
		}

		.mutation-row {
			grid-template-columns: 4.8rem 1fr 5.4rem;
			gap: var(--space-2);
		}
	}
</style>
