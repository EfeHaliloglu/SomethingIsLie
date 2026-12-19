<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { ApiError, hasAccessToken, refresh } from '#lib/api/client.ts';
	import { getToday } from '#lib/api/game.ts';
	import {
		formatTableCode,
		getTableDetail,
		joinTable,
		kickMember,
		leaveTable
	} from '#lib/api/tables.ts';
	import type { TableDetail } from '#lib/api/types.ts';
	import TopBar from '#lib/components/TopBar.svelte';
	import {
		addDaysIsoDate,
		formatTrWeekRange,
		getMondayIsoDate,
		getTodayIsoDate,
		t
	} from '#lib/i18n/index.ts';
	import { untrack } from 'svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	type ViewState = 'loading' | 'unauthenticated' | 'join_prompt' | 'ready' | 'error';

	let viewState = $state<ViewState>('loading');
	let errorMessage = $state<string | null>(null);
	let detail = $state<TableDetail | null>(null);
	let weekLoading = $state(false);

	// Server today Monday (for clamping next week navigation)
	let maxWeekStart = $state<string | null>(getMondayIsoDate(getTodayIsoDate()));
	let todayFetched = false;

	// Join prompt state
	let joining = $state(false);
	let joinError = $state<string | null>(null);

	// Share feedback state
	let shareFeedback = $state<string | null>(null);
	let shareResetTimer: ReturnType<typeof setTimeout> | null = null;

	// Kick confirmation state
	let kickTarget = $state<string | null>(null);
	let kickBusy = $state(false);
	let actionError = $state<string | null>(null);

	// Leave confirmation state
	let leaveConfirmOpen = $state(false);
	let leaveBusy = $state(false);

	let requestSeq = 0;

	const codeParam = $derived(data.kod);
	const formattedCode = $derived(formatTableCode(detail?.code ?? codeParam));
	const weekParam = $derived(page.url.searchParams.get('week'));
	const weekLabel = $derived(
		detail ? formatTrWeekRange(detail.week_start, detail.week_end) : ''
	);
	const prevWeekStart = $derived(detail ? addDaysIsoDate(detail.week_start, -7) : null);
	const nextWeekStart = $derived(detail ? addDaysIsoDate(detail.week_start, 7) : null);
	const canGoNext = $derived(
		nextWeekStart !== null && maxWeekStart !== null && nextWeekStart <= maxWeekStart
	);
	const loginHref = $derived(`/giris?next=${encodeURIComponent(`/masa/${codeParam}`)}`);

	async function ensureTodayMonday(): Promise<void> {
		if (todayFetched) return;
		todayFetched = true;
		try {
			const today = await getToday();
			const serverMonday = getMondayIsoDate(today.date);
			if (serverMonday) {
				maxWeekStart = serverMonday;
			}
		} catch {
			// Fallback to local/Istanbul browser date already initialized
		}
	}

	async function loadTable(kod: string, week: string | null): Promise<void> {
		const seq = ++requestSeq;
		const isWeekSwitch = viewState === 'ready' && detail !== null;
		if (isWeekSwitch) {
			weekLoading = true;
		} else {
			viewState = 'loading';
		}
		errorMessage = null;
		joinError = null;
		actionError = null;

		try {
			if (!hasAccessToken()) {
				const session = await refresh();
				if (seq !== requestSeq) return;
				if (!session) {
					detail = null;
					viewState = 'unauthenticated';
					return;
				}
			}

			const [tableData] = await Promise.all([getTableDetail(kod, week), ensureTodayMonday()]);
			if (seq !== requestSeq) return;

			detail = tableData;
			if (!week && (!maxWeekStart || tableData.week_start > maxWeekStart)) {
				maxWeekStart = tableData.week_start;
			}
			viewState = 'ready';
		} catch (err) {
			if (seq !== requestSeq) return;
			if (err instanceof ApiError && err.status === 401) {
				detail = null;
				viewState = 'unauthenticated';
				return;
			}
			if (err instanceof ApiError && err.status === 404) {
				detail = null;
				viewState = 'join_prompt';
				return;
			}
			viewState = 'error';
			errorMessage = err instanceof ApiError ? err.detail : t('table.detailErrorLoad');
		} finally {
			if (seq === requestSeq) {
				weekLoading = false;
			}
		}
	}

	$effect(() => {
		const kod = codeParam;
		const week = weekParam;
		untrack(() => {
			void loadTable(kod, week);
		});
	});

	$effect(() => {
		return () => {
			if (shareResetTimer !== null) clearTimeout(shareResetTimer);
		};
	});

	async function handleJoinFromInvite(): Promise<void> {
		if (joining) return;
		joining = true;
		joinError = null;
		try {
			const joined = await joinTable(codeParam);
			const targetUrl = weekParam
				? `/masa/${encodeURIComponent(joined.code)}?week=${encodeURIComponent(weekParam)}`
				: `/masa/${encodeURIComponent(joined.code)}`;
			if (joined.code !== codeParam) {
				await goto(targetUrl, { replace: true });
			} else {
				await loadTable(joined.code, weekParam);
			}
		} catch (err) {
			if (err instanceof ApiError && err.status === 401) {
				viewState = 'unauthenticated';
				return;
			}
			if (err instanceof ApiError && err.status === 404) {
				joinError = err.detail || t('table.notFound');
				return;
			}
			joinError = err instanceof ApiError ? err.detail : t('table.joinError');
		} finally {
			joining = false;
		}
	}

	async function navigateToWeek(targetWeek: string | null): Promise<void> {
		if (!targetWeek || weekLoading) return;
		const code = detail?.code ?? codeParam;
		await goto(`/masa/${encodeURIComponent(code)}?week=${encodeURIComponent(targetWeek)}`, {
			reset: false
		});
	}

	function showShareFeedback(msg: string): void {
		shareFeedback = msg;
		if (shareResetTimer !== null) clearTimeout(shareResetTimer);
		shareResetTimer = setTimeout(() => {
			shareFeedback = null;
			shareResetTimer = null;
		}, 2600);
	}

	async function handleShareInvite(): Promise<void> {
		if (!detail) return;
		const origin = typeof window !== 'undefined' ? window.location.origin : '';
		const url = `${origin}/masa/${encodeURIComponent(detail.code)}`;
		const fullText = t('table.shareText', { url });

		if (typeof navigator !== 'undefined' && typeof navigator.share === 'function') {
			try {
				await navigator.share({
					title: `${detail.name} · ${t('app.name')}`,
					text: fullText,
					url
				});
				return;
			} catch (err) {
				if (err instanceof Error && err.name === 'AbortError') {
					return;
				}
			}
		}

		if (typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
			try {
				await navigator.clipboard.writeText(fullText);
				showShareFeedback(t('table.shareCopied'));
				return;
			} catch {
				// Fall through to textarea fallback
			}
		}

		try {
			const ta = document.createElement('textarea');
			ta.value = fullText;
			ta.setAttribute('readonly', '');
			ta.style.position = 'fixed';
			ta.style.left = '-9999px';
			document.body.appendChild(ta);
			ta.select();
			const ok = document.execCommand('copy');
			document.body.removeChild(ta);
			showShareFeedback(ok ? t('table.shareCopied') : t('table.shareFailed'));
		} catch {
			showShareFeedback(t('table.shareFailed'));
		}
	}

	async function confirmKick(username: string): Promise<void> {
		if (!detail || kickBusy) return;
		kickBusy = true;
		actionError = null;
		try {
			await kickMember(detail.code, username);
			kickTarget = null;
			await loadTable(detail.code, weekParam);
		} catch (err) {
			actionError = err instanceof ApiError ? err.detail : t('table.kickError');
		} finally {
			kickBusy = false;
		}
	}

	async function confirmLeave(): Promise<void> {
		if (!detail || leaveBusy) return;
		leaveBusy = true;
		actionError = null;
		try {
			await leaveTable(detail.code);
			await goto('/masa', { replace: true });
		} catch (err) {
			actionError = err instanceof ApiError ? err.detail : t('table.leaveError');
		} finally {
			leaveBusy = false;
		}
	}
</script>

<svelte:head>
	<title>
		{detail
			? t('table.detailPageTitle', { name: detail.name, app: t('app.name') })
			: t('table.detailFallbackTitle', { app: t('app.name') })}
	</title>
</svelte:head>

<div class="page-shell">
	<TopBar navLink={{ href: '/masa', label: `← ${t('table.backToList')}` }} />

	<main class="desk">
		{#if viewState === 'loading'}
			<div class="status-sheet" role="status" aria-live="polite">
				<p class="status-mono">{t('table.detailLoading')}</p>
			</div>
		{:else if viewState === 'unauthenticated'}
			<section class="invite-sheet" aria-labelledby="invite-login-heading">
				<span class="kicker">{t('table.detailKicker')}</span>
				<h1 id="invite-login-heading" class="title">{t('table.inviteLoginTitle')}</h1>
				<p class="code-pill">{formattedCode}</p>
				<p class="invite-body">{t('table.inviteLoginBody')}</p>
				<a class="primary-link" href={loginHref}>{t('table.inviteLoginButton')}</a>
			</section>
		{:else if viewState === 'join_prompt'}
			<section class="invite-sheet" aria-labelledby="invite-join-heading">
				<span class="kicker">{t('table.detailKicker')}</span>
				<h1 id="invite-join-heading" class="title">{t('table.inviteJoinTitle')}</h1>
				<p class="code-pill">{formattedCode}</p>
				<p class="invite-body">{t('table.inviteJoinBody', { code: formattedCode })}</p>

				<div class="live-region" role="status" aria-live="polite">
					{#if joinError}
						<p class="error-banner" role="alert">{joinError}</p>
					{/if}
				</div>

				<div class="invite-actions">
					<button
						type="button"
						class="primary-btn"
						disabled={joining}
						onclick={() => void handleJoinFromInvite()}
					>
						{joining ? t('table.inviteJoining') : t('table.inviteJoinButton')}
					</button>
					<a class="outline-link" href="/masa">{t('table.backToList')}</a>
				</div>
			</section>
		{:else if viewState === 'error'}
			<section class="status-sheet" role="alert">
				<h1 class="status-title">{t('table.detailErrorLoad')}</h1>
				{#if errorMessage}
					<p class="status-body">{errorMessage}</p>
				{/if}
				<button
					type="button"
					class="outline-btn"
					onclick={() => void loadTable(codeParam, weekParam)}
				>
					{t('today.retry')}
				</button>
			</section>
		{:else if detail}
			<article class="manila-folder" aria-labelledby="table-title">
				<div class="folder-tab" aria-hidden="true">
					<span>{t('table.detailKicker')}</span>
					<span class="tab-code">{formattedCode}</span>
				</div>

				<div class="folder-body">
					<div class="dossier-sheet">
						<!-- Header: table name, code, share invite -->
						<header class="dossier-head">
							<div class="head-identity">
								<span class="kicker">{t('table.detailKicker')}</span>
								<h1 id="table-title" class="table-title">{detail.name}</h1>
								<div class="code-meta-row">
									<span class="code-label">{t('table.codeLabel')}:</span>
									<span class="table-code" data-testid="table-code">{formattedCode}</span>
									<span class="meta-dot" aria-hidden="true">·</span>
									<span class="member-count">
										{t('table.memberCount', { count: detail.member_count })}
									</span>
								</div>
							</div>

							<div class="share-wrap">
								<button
									type="button"
									class="share-btn"
									onclick={() => void handleShareInvite()}
								>
									<svg
										viewBox="0 0 20 20"
										width="15"
										height="15"
										aria-hidden="true"
										focusable="false"
									>
										<path
											d="M14 6.2a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4ZM6 12.2a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4ZM14 18.2a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4Z"
											fill="none"
											stroke="currentColor"
											stroke-width="1.5"
										/>
										<path
											d="m7.9 8.8 4.2-3.2M7.9 11.2l4.2 3.2"
											fill="none"
											stroke="currentColor"
											stroke-width="1.5"
											stroke-linecap="round"
										/>
									</svg>
									<span>{t('table.shareButton')}</span>
								</button>
								<span class="share-status" role="status" aria-live="polite">
									{shareFeedback ?? ''}
								</span>
							</div>
						</header>

						<!-- Week navigation -->
						<section class="week-bar" aria-label={weekLabel}>
							<div class="week-controls">
								<button
									type="button"
									class="week-nav-btn"
									aria-label={t('table.prevWeek')}
									disabled={weekLoading || !prevWeekStart}
									onclick={() => void navigateToWeek(prevWeekStart)}
								>
									←
								</button>
								<h2 class="week-heading" data-testid="week-heading">{weekLabel}</h2>
								<button
									type="button"
									class="week-nav-btn"
									aria-label={t('table.nextWeek')}
									disabled={weekLoading || !canGoNext}
									onclick={() => void navigateToWeek(nextWeekStart)}
								>
									→
								</button>
							</div>
							<p class="revealed-count">
								{#if detail.revealed_sets > 0}
									{t('table.revealedSets', { count: detail.revealed_sets })}
								{:else}
									{t('table.noRevealedSets')}
								{/if}
							</p>
						</section>

						<!-- Action errors -->
						<div class="live-region" role="status" aria-live="polite">
							{#if actionError}
								<p class="error-banner" role="alert">{actionError}</p>
							{/if}
						</div>

						<!-- Kick confirmation bar (owner) -->
						{#if kickTarget}
							<div class="confirm-bar" role="region" aria-live="polite">
								<p class="confirm-text">
									{t('table.kickConfirmPrompt', { username: kickTarget })}
								</p>
								<div class="confirm-actions">
									<button
										type="button"
										class="danger-confirm-btn"
										disabled={kickBusy}
										onclick={() => kickTarget && void confirmKick(kickTarget)}
									>
										{kickBusy ? t('table.kickBusy') : t('table.kickConfirmYes')}
									</button>
									<button
										type="button"
										class="outline-btn"
										disabled={kickBusy}
										onclick={() => {
											kickTarget = null;
											actionError = null;
										}}
									>
										{t('table.kickConfirmCancel')}
									</button>
								</div>
							</div>
						{/if}

						<!-- Leaderboard table -->
						<section class="leaderboard-section">
							{#if detail.revealed_sets === 0}
								<p class="empty-week-note">{t('table.noRevealedSets')}</p>
							{/if}

							<div class="table-scroll">
								<table class="leaderboard-table">
									<caption class="leaderboard-caption">
										{t('table.leaderboardCaption', {
											name: detail.name,
											week: weekLabel
										})}
									</caption>
									<thead>
										<tr>
											<th scope="col" class="col-rank">{t('table.colRank')}</th>
											<th scope="col" class="col-player">{t('table.colPlayer')}</th>
											<th scope="col" class="col-score">{t('table.colScore')}</th>
											<th scope="col" class="col-games">{t('table.colGames')}</th>
											{#if detail.is_owner}
												<th scope="col" class="col-action">
													<span class="sr-only">{t('table.colAction')}</span>
												</th>
											{/if}
										</tr>
									</thead>
									<tbody>
										{#each detail.members as member (member.username)}
											<tr class:is-me={member.is_me} data-me={member.is_me ? 'true' : undefined}>
												<td class="cell-rank">{member.rank}</td>
												<td class="cell-player">
													<div class="player-cell-inner">
														<span class="player-name">{member.username}</span>
														{#if member.is_me}
															<span class="me-tag">{t('table.meBadge')}</span>
														{/if}
														{#if member.is_owner}
															<span class="owner-stamp">{t('table.ownerBadge')}</span>
														{/if}
													</div>
												</td>
												<td class="cell-score">{Math.round(member.total_score)}</td>
												<td class="cell-games">{member.games}</td>
												{#if detail.is_owner}
													<td class="cell-action">
														{#if !member.is_me}
															<button
																type="button"
																class="kick-btn"
																disabled={kickBusy}
																aria-label={`${t('table.kickButton')}: ${member.username}`}
																onclick={() => {
																	kickTarget = member.username;
																	actionError = null;
																}}
															>
																{t('table.kickButton')}
															</button>
														{/if}
													</td>
												{/if}
											</tr>
										{/each}
									</tbody>
								</table>
							</div>
						</section>

						<!-- Leave table -->
						<footer class="dossier-footer">
							{#if !leaveConfirmOpen}
								<button
									type="button"
									class="danger-trigger"
									onclick={() => {
										leaveConfirmOpen = true;
										actionError = null;
									}}
								>
									{t('table.leaveButton')}
								</button>
							{:else}
								<div class="confirm-bar" role="region" aria-live="polite">
									<p class="confirm-text">{t('table.leaveConfirmPrompt')}</p>
									{#if detail.is_owner}
										<p class="confirm-sub">{t('table.leaveConfirmOwnerNote')}</p>
									{/if}
									<div class="confirm-actions">
										<button
											type="button"
											class="danger-confirm-btn"
											disabled={leaveBusy}
											onclick={() => void confirmLeave()}
										>
											{leaveBusy ? t('table.leaveBusy') : t('table.leaveConfirmYes')}
										</button>
										<button
											type="button"
											class="outline-btn"
											disabled={leaveBusy}
											onclick={() => {
												leaveConfirmOpen = false;
												actionError = null;
											}}
										>
											{t('table.leaveConfirmCancel')}
										</button>
									</div>
								</div>
							{/if}
						</footer>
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
		opacity: 0.75;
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
		gap: var(--space-5);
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

	.table-title,
	.title {
		margin: 0;
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 36;
		font-size: clamp(1.45rem, 4vw, 1.95rem);
		font-weight: 700;
		color: var(--ink);
		line-height: 1.18;
		word-break: break-word;
	}

	.code-meta-row {
		margin-top: var(--space-2);
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: 6px;
		font-family: var(--font-mono);
		font-size: 0.78rem;
		color: var(--ink-muted);
	}

	.table-code {
		padding: 2px 8px;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		background: var(--paper);
		font-weight: 700;
		letter-spacing: 0.12em;
		color: var(--ink);
	}

	.meta-dot {
		opacity: 0.5;
	}

	.member-count {
		font-variant-numeric: tabular-nums;
	}

	.share-wrap {
		display: flex;
		flex-direction: column;
		align-items: flex-end;
		gap: 6px;
	}

	.share-btn {
		display: inline-flex;
		align-items: center;
		gap: 7px;
		padding: 8px 14px;
		border: 1.5px solid var(--blue);
		border-radius: var(--radius);
		background: color-mix(in srgb, var(--blue) 9%, var(--paper-elevated));
		color: var(--blue);
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		letter-spacing: 0.05em;
		text-transform: uppercase;
		cursor: pointer;
		transition:
			background-color 140ms ease,
			color 140ms ease;
	}

	.share-btn:hover {
		background: var(--blue);
		color: var(--on-blue);
	}

	.share-status {
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 500;
		color: var(--blue);
		min-height: 1em;
	}

	/* Week toolbar */
	.week-bar {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: var(--space-2);
		padding: var(--space-3) var(--space-4);
		background: var(--paper);
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
	}

	.week-controls {
		width: 100%;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-3);
	}

	.week-heading {
		margin: 0;
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 28;
		font-size: clamp(1.05rem, 3.2vw, 1.3rem);
		font-weight: 700;
		color: var(--ink);
		text-align: center;
	}

	.week-nav-btn {
		width: 34px;
		height: 34px;
		flex-shrink: 0;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		background: var(--paper-elevated);
		font-family: var(--font-mono);
		font-size: 0.95rem;
		color: var(--ink);
		cursor: pointer;
	}

	.week-nav-btn:hover:not(:disabled) {
		background: var(--paper-recessed);
		border-color: var(--ink);
	}

	.week-nav-btn:disabled {
		opacity: 0.35;
		cursor: not-allowed;
	}

	.revealed-count {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 0.74rem;
		color: var(--ink-muted);
	}

	/* Leaderboard */
	.leaderboard-section {
		display: flex;
		flex-direction: column;
		gap: var(--space-3);
	}

	.empty-week-note {
		margin: 0;
		padding: var(--space-3) var(--space-4);
		border-left: 3px solid var(--manila-edge);
		background: color-mix(in srgb, var(--manila) 35%, var(--paper));
		font-family: var(--font-body);
		font-size: 0.98rem;
		color: var(--ink);
	}

	.table-scroll {
		width: 100%;
		overflow-x: auto;
	}

	.leaderboard-table {
		width: 100%;
		border-collapse: collapse;
		font-family: var(--font-mono);
		font-size: 0.84rem;
	}

	.leaderboard-caption {
		caption-side: top;
		text-align: left;
		padding: 0 0 var(--space-2);
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 600;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--ink-muted);
	}

	.leaderboard-table th,
	.leaderboard-table td {
		padding: 10px 8px;
		border-bottom: 1px solid var(--border-hairline);
		vertical-align: middle;
	}

	.leaderboard-table thead th {
		font-size: 0.68rem;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--ink-muted);
		border-bottom: 1.5px solid var(--border-strong);
		text-align: left;
	}

	.leaderboard-table th.col-rank,
	.leaderboard-table td.cell-rank {
		width: 3rem;
		text-align: center;
		font-variant-numeric: tabular-nums;
	}

	.leaderboard-table th.col-score,
	.leaderboard-table td.cell-score,
	.leaderboard-table th.col-games,
	.leaderboard-table td.cell-games {
		text-align: right;
		font-variant-numeric: tabular-nums;
		white-space: nowrap;
	}

	.leaderboard-table th.col-action,
	.leaderboard-table td.cell-action {
		text-align: right;
		width: 1%;
		white-space: nowrap;
	}

	.leaderboard-table tbody tr.is-me {
		background: color-mix(in srgb, var(--blue) 12%, var(--paper));
	}

	.leaderboard-table tbody tr.is-me td:first-child {
		box-shadow: inset 3px 0 0 var(--blue);
	}

	.cell-rank {
		font-weight: 700;
		color: var(--ink-muted);
	}

	.leaderboard-table tbody tr.is-me .cell-rank {
		color: var(--blue);
	}

	.player-cell-inner {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: 6px;
		min-width: 0;
	}

	.player-name {
		font-weight: 600;
		color: var(--ink);
		word-break: break-word;
	}

	.leaderboard-table tbody tr.is-me .player-name {
		color: var(--blue);
		font-weight: 700;
	}

	.me-tag {
		padding: 1px 5px;
		border: 1px solid var(--blue);
		border-radius: var(--radius);
		background: color-mix(in srgb, var(--blue) 12%, var(--paper-elevated));
		font-size: 0.62rem;
		font-weight: 700;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--blue);
	}

	.owner-stamp {
		display: inline-block;
		padding: 1px 5px;
		border: 1.5px solid var(--red);
		border-radius: var(--radius);
		background: var(--red-wash);
		font-size: 0.62rem;
		font-weight: 700;
		letter-spacing: 0.07em;
		text-transform: uppercase;
		color: var(--red-text);
		transform: rotate(-1.5deg);
	}

	.cell-score {
		font-weight: 700;
		color: var(--ink);
	}

	.cell-games {
		color: var(--ink-muted);
	}

	.kick-btn {
		padding: 4px 8px;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		background: transparent;
		font-family: var(--font-mono);
		font-size: 0.7rem;
		font-weight: 600;
		color: var(--red-text);
		cursor: pointer;
	}

	.kick-btn:hover:not(:disabled) {
		border-color: var(--red);
		background: var(--red-wash);
	}

	.kick-btn:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	/* Confirmation & footer */
	.confirm-bar {
		padding: var(--space-3) var(--space-4);
		border: 1px solid var(--red);
		border-left: 3px solid var(--red);
		border-radius: var(--radius);
		background: var(--red-wash);
		display: flex;
		flex-direction: column;
		gap: var(--space-2);
	}

	.confirm-text {
		margin: 0;
		font-family: var(--font-body);
		font-size: 0.98rem;
		font-weight: 600;
		color: var(--ink);
	}

	.confirm-sub {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 0.74rem;
		color: var(--ink-muted);
	}

	.confirm-actions {
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-2);
		margin-top: 2px;
	}

	.dossier-footer {
		padding-top: var(--space-4);
		border-top: 1px dashed var(--border-hairline);
	}

	.danger-trigger {
		padding: 7px 12px;
		border: 1px solid var(--red);
		border-radius: var(--radius);
		background: transparent;
		color: var(--red-text);
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		letter-spacing: 0.04em;
		cursor: pointer;
	}

	.danger-trigger:hover {
		background: var(--red-wash);
	}

	.danger-confirm-btn {
		padding: 7px 14px;
		border: 1.5px solid var(--red);
		border-radius: var(--radius);
		background: var(--red);
		color: #fffaf5;
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		cursor: pointer;
	}

	.danger-confirm-btn:hover:not(:disabled) {
		background: #a92520;
		border-color: #a92520;
	}

	.danger-confirm-btn:disabled {
		opacity: 0.6;
		cursor: not-allowed;
	}

	/* Invite & status cards */
	.invite-sheet,
	.status-sheet {
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-top: 4px solid var(--manila-edge);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
		padding: var(--space-6) var(--space-5);
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		gap: var(--space-3);
	}

	.code-pill {
		margin: 0;
		padding: 4px 10px;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		background: var(--paper);
		font-family: var(--font-mono);
		font-size: 0.92rem;
		font-weight: 700;
		letter-spacing: 0.14em;
		color: var(--ink);
	}

	.invite-body,
	.status-body {
		margin: 0;
		font-family: var(--font-body);
		font-size: 1.02rem;
		color: var(--ink-muted);
	}

	.status-title {
		margin: 0;
		font-family: var(--font-display);
		font-size: 1.3rem;
	}

	.status-mono {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 0.84rem;
		color: var(--ink-muted);
	}

	.invite-actions {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: var(--space-3);
		margin-top: var(--space-1);
	}

	.primary-btn,
	.primary-link {
		display: inline-flex;
		align-items: center;
		padding: 10px 18px;
		border: 2px solid var(--red);
		border-radius: var(--radius);
		background: var(--red);
		color: #fffaf5;
		font-family: var(--font-mono);
		font-size: 0.82rem;
		font-weight: 600;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		text-decoration: none;
		cursor: pointer;
	}

	.primary-btn:hover:not(:disabled),
	.primary-link:hover {
		background: #a92520;
		border-color: #a92520;
	}

	.primary-btn:disabled {
		opacity: 0.6;
		cursor: not-allowed;
	}

	.outline-btn,
	.outline-link {
		display: inline-flex;
		align-items: center;
		padding: 7px 14px;
		border: 1.5px solid var(--border-strong);
		border-radius: var(--radius);
		background: transparent;
		color: var(--ink);
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		text-decoration: none;
		cursor: pointer;
	}

	.outline-btn:hover:not(:disabled),
	.outline-link:hover {
		background: var(--paper-recessed);
	}

	.live-region {
		width: 100%;
		min-height: 0;
	}

	.error-banner {
		margin: 0;
		padding: var(--space-2) var(--space-3);
		border: 1px solid var(--red);
		border-left: 3px solid var(--red);
		border-radius: var(--radius);
		background: var(--red-wash);
		font-family: var(--font-mono);
		font-size: 0.78rem;
		color: var(--ink);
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

		.share-wrap {
			align-items: flex-start;
		}

		.leaderboard-table {
			font-size: 0.78rem;
		}

		.leaderboard-table th,
		.leaderboard-table td {
			padding: 8px 4px;
		}

		.leaderboard-table th.col-score {
			white-space: normal;
			line-height: 1.25;
			max-width: 5.5rem;
		}

		.leaderboard-table th.col-rank,
		.leaderboard-table td.cell-rank {
			width: 2rem;
		}
	}
</style>
