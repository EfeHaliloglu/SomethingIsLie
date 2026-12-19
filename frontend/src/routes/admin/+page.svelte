<script lang="ts">
	import {
		getAdminOverview,
		getAdminRun,
		listAdminReports,
		listAdminRuns,
		listAdminSets,
		patchAdminReport,
		patchAdminSet,
		triggerGenerate
	} from '#lib/api/admin.ts';
	import { currentUser, login, logout } from '#lib/api/auth.svelte.ts';
	import { ApiError, refresh } from '#lib/api/client.ts';
	import type {
		AdminCard,
		AdminOverview,
		AdminReport,
		AdminRun,
		AdminRunDetail,
		AdminSet
	} from '#lib/api/types.ts';
	import {
		formatCategory,
		formatDate,
		formatDateTime,
		formatMutationType,
		t,
		type Locale
	} from '#lib/i18n/index.ts';
	import { themeState, toggleTheme } from '#lib/theme.svelte.ts';
	import { onDestroy, onMount } from 'svelte';

	type AdminTab = 'overview' | 'drafts' | 'reports' | 'runs';
	type ReportFilter = 'open' | 'accepted' | 'dismissed';

	let authChecked = $state(false);
	let activeTab = $state<AdminTab>('overview');

	// Login form state
	let username = $state('');
	let password = $state('');
	let loginLoading = $state(false);
	let loginError = $state<string | null>(null);

	// Overview state
	let overview = $state<AdminOverview | null>(null);
	let overviewLoading = $state(false);
	let overviewError = $state<string | null>(null);

	// Sets (Taslaklar) state
	let setsFilter = $state<string>('draft');
	let setsLangFilter = $state<string>('');
	let sets = $state<AdminSet[]>([]);
	let setsTotal = $state(0);
	let setsLoading = $state(false);
	let setsError = $state<string | null>(null);
	let setErrors = $state<Record<string, string | null>>({});
	let setBusy = $state<Record<string, boolean>>({});
	let confirmRejectId = $state<string | null>(null);

	// Inline card editing state (keyed by `${setId}:${position}`)
	let editingKey = $state<string | null>(null);
	let editText = $state('');
	let editTrueText = $state('');
	let editSaving = $state(false);
	let editError = $state<string | null>(null);

	// Reports state
	let reportFilter = $state<ReportFilter>('open');
	let reports = $state<AdminReport[]>([]);
	let reportsLoading = $state(false);
	let reportsError = $state<string | null>(null);
	let correctionNotes = $state<Record<string, string>>({});
	let reportBusy = $state<Record<string, boolean>>({});

	// Generation runs state
	let generateDays = $state(7);
	let generateLang = $state<Locale>('tr');
	let generating = $state(false);
	let generateNotice = $state<string | null>(null);
	let generateError = $state<string | null>(null);
	let runs = $state<AdminRun[]>([]);
	let runsLoading = $state(false);
	let runsError = $state<string | null>(null);
	let expandedRun = $state<AdminRunDetail | null>(null);
	let runLogLoadingId = $state<string | null>(null);
	let pollTimer: ReturnType<typeof setInterval> | null = null;

	const isAdmin = $derived(currentUser.value?.role === 'admin');
	const isDark = $derived(themeState.mode === 'dark');
	const hasRunningJob = $derived(runs.some((r) => r.status === 'running'));

	function isSafeUrl(url: string): boolean {
		return /^https?:\/\//i.test(url);
	}

	function stopPolling(): void {
		if (pollTimer !== null) {
			clearInterval(pollTimer);
			pollTimer = null;
		}
	}

	function syncPolling(): void {
		if (activeTab === 'runs' && isAdmin && hasRunningJob) {
			if (pollTimer === null) {
				pollTimer = setInterval(() => {
					void loadRuns(true);
					if (expandedRun && expandedRun.status === 'running') {
						void loadRunDetail(expandedRun.id, true);
					}
				}, 5_000);
			}
		} else {
			stopPolling();
		}
	}

	$effect(() => {
		void activeTab;
		void isAdmin;
		void hasRunningJob;
		syncPolling();
	});

	async function loadOverview(): Promise<void> {
		overviewLoading = true;
		overviewError = null;
		try {
			overview = await getAdminOverview();
		} catch (err) {
			overviewError = err instanceof ApiError ? err.detail : String(err);
		} finally {
			overviewLoading = false;
		}
	}

	async function loadSets(): Promise<void> {
		setsLoading = true;
		setsError = null;
		try {
			const res = await listAdminSets({
				status: setsFilter || undefined,
				lang: setsLangFilter || undefined,
				limit: 50,
				offset: 0
			});
			sets = res.items;
			setsTotal = res.total;
		} catch (err) {
			setsError = err instanceof ApiError ? err.detail : String(err);
		} finally {
			setsLoading = false;
		}
	}

	async function loadReports(): Promise<void> {
		reportsLoading = true;
		reportsError = null;
		try {
			reports = await listAdminReports(reportFilter);
		} catch (err) {
			reportsError = err instanceof ApiError ? err.detail : String(err);
		} finally {
			reportsLoading = false;
		}
	}

	async function loadRuns(silent = false): Promise<void> {
		if (!silent) runsLoading = true;
		runsError = null;
		try {
			runs = await listAdminRuns(20);
		} catch (err) {
			runsError = err instanceof ApiError ? err.detail : String(err);
		} finally {
			if (!silent) runsLoading = false;
		}
	}

	async function loadRunDetail(id: string, keepOpen = false): Promise<void> {
		if (!keepOpen && expandedRun?.id === id) {
			expandedRun = null;
			return;
		}
		runLogLoadingId = id;
		try {
			expandedRun = await getAdminRun(id);
		} catch (err) {
			runsError = err instanceof ApiError ? err.detail : String(err);
		} finally {
			runLogLoadingId = null;
		}
	}

	const TAB_ORDER: AdminTab[] = ['overview', 'drafts', 'reports', 'runs'];

	function handleTabKeyDown(e: KeyboardEvent): void {
		const idx = TAB_ORDER.indexOf(activeTab);
		if (e.key === 'ArrowRight') {
			e.preventDefault();
			selectTab(TAB_ORDER[(idx + 1) % TAB_ORDER.length]);
		} else if (e.key === 'ArrowLeft') {
			e.preventDefault();
			selectTab(TAB_ORDER[(idx - 1 + TAB_ORDER.length) % TAB_ORDER.length]);
		}
	}

	function selectTab(tab: AdminTab): void {
		activeTab = tab;
		if (!isAdmin) return;
		if (tab === 'overview') void loadOverview();
		else if (tab === 'drafts') void loadSets();
		else if (tab === 'reports') void loadReports();
		else if (tab === 'runs') void loadRuns();
	}

	async function handleLogin(e: SubmitEvent): Promise<void> {
		e.preventDefault();
		if (loginLoading) return;
		loginError = null;
		loginLoading = true;
		try {
			const res = await login(username.trim(), password);
			password = '';
			if (res.user.role === 'admin') {
				activeTab = 'overview';
				await loadOverview();
			}
		} catch (err) {
			loginError = err instanceof ApiError ? err.detail : t('admin.loginError');
		} finally {
			loginLoading = false;
		}
	}

	async function handleLogout(): Promise<void> {
		stopPolling();
		await logout();
		overview = null;
		sets = [];
		reports = [];
		runs = [];
		expandedRun = null;
	}

	function startEditCard(setId: string, card: AdminCard): void {
		editingKey = `${setId}:${card.position}`;
		editText = card.text;
		editTrueText = card.true_text ?? '';
		editError = null;
	}

	function cancelEditCard(): void {
		editingKey = null;
		editError = null;
	}

	async function saveCardEdit(setItem: AdminSet, card: AdminCard): Promise<void> {
		if (editSaving) return;
		editSaving = true;
		editError = null;
		setErrors = { ...setErrors, [setItem.id]: null };
		try {
			const patchCard: { position: number; text?: string; true_text?: string } = {
				position: card.position,
				text: editText.trim()
			};
			if (card.is_lie) {
				patchCard.true_text = editTrueText.trim();
			}
			const updated = await patchAdminSet(setItem.id, { cards: [patchCard] });
			sets = sets.map((s) => (s.id === updated.id ? updated : s));
			editingKey = null;
		} catch (err) {
			const detail = err instanceof ApiError ? err.detail : String(err);
			editError = detail;
			setErrors = { ...setErrors, [setItem.id]: detail };
		} finally {
			editSaving = false;
		}
	}

	async function handleSetAction(setId: string, action: 'approve' | 'reject'): Promise<void> {
		setBusy = { ...setBusy, [setId]: true };
		setErrors = { ...setErrors, [setId]: null };
		try {
			const updated = await patchAdminSet(setId, { action });
			confirmRejectId = null;
			if (setsFilter && updated.status !== setsFilter) {
				sets = sets.filter((s) => s.id !== updated.id);
				setsTotal = Math.max(0, setsTotal - 1);
			} else {
				sets = sets.map((s) => (s.id === updated.id ? updated : s));
			}
		} catch (err) {
			setErrors = {
				...setErrors,
				[setId]: err instanceof ApiError ? err.detail : String(err)
			};
		} finally {
			setBusy = { ...setBusy, [setId]: false };
		}
	}

	async function handleReportAction(
		reportId: string,
		status: 'accepted' | 'dismissed'
	): Promise<void> {
		reportBusy = { ...reportBusy, [reportId]: true };
		reportsError = null;
		try {
			const note = (correctionNotes[reportId] ?? '').trim();
			const payload: { status: 'accepted' | 'dismissed'; correction_note?: string } = { status };
			if (status === 'accepted' && note.length > 0) {
				payload.correction_note = note;
			}
			await patchAdminReport(reportId, payload);
			reports = reports.filter((r) => r.id !== reportId);
		} catch (err) {
			reportsError = err instanceof ApiError ? err.detail : String(err);
		} finally {
			reportBusy = { ...reportBusy, [reportId]: false };
		}
	}

	async function handleGenerate(e: SubmitEvent): Promise<void> {
		e.preventDefault();
		if (generating) return;
		generating = true;
		generateNotice = null;
		generateError = null;
		try {
			const days = Math.max(1, Math.min(14, Math.round(generateDays)));
			const res = await triggerGenerate(days, generateLang);
			generateNotice = t('admin.runs.startedNotice', { id: res.run_id.slice(0, 8) });
			await loadRuns();
		} catch (err) {
			generateError = err instanceof ApiError ? err.detail : String(err);
		} finally {
			generating = false;
		}
	}

	function statusLabel(status: string): string {
		switch (status) {
			case 'draft':
				return t('admin.sets.statusDraft');
			case 'approved':
				return t('admin.sets.statusApproved');
			case 'rejected':
				return t('admin.sets.statusRejected');
			case 'published':
				return t('admin.sets.statusPublished');
			case 'revealed':
				return t('admin.sets.statusRevealed');
			default:
				return status;
		}
	}

	function canTransition(status: string): boolean {
		return status === 'draft' || status === 'approved' || status === 'rejected';
	}

	onMount(async () => {
		try {
			await refresh();
		} finally {
			authChecked = true;
		}
		if (currentUser.value?.role === 'admin') {
			await loadOverview();
		}
	});

	onDestroy(() => {
		stopPolling();
	});
</script>

<svelte:head>
	<title>{t('admin.pageTitle', { app: t('app.name') })}</title>
	<meta name="robots" content="noindex, nofollow" />
</svelte:head>

<div class="admin-shell">
	<header class="admin-header">
		<div class="admin-header-inner">
			<div class="admin-brand">
				<a class="brand-home" href="/">{t('app.name')}</a>
				<span class="brand-sep" aria-hidden="true">/</span>
				<span class="brand-section">{t('admin.title')}</span>
			</div>

			<div class="admin-header-actions">
				<button
					type="button"
					class="btn-secondary"
					aria-pressed={isDark}
					onclick={toggleTheme}
				>
					{isDark ? t('topbar.darkroomOn') : t('topbar.darkroomOff')}
				</button>

				{#if currentUser.value}
					<span class="user-badge">{currentUser.value.username}</span>
					<button type="button" class="btn-secondary" onclick={() => void handleLogout()}>
						{t('admin.logout')}
					</button>
				{/if}
			</div>
		</div>
	</header>

	<main class="admin-main">
		{#if !authChecked}
			<p class="mono-status" role="status">{t('admin.loading')}</p>
		{:else if !currentUser.value}
			<section class="auth-panel" aria-labelledby="admin-login-heading">
				<h1 id="admin-login-heading" class="panel-title">{t('admin.loginHeading')}</h1>

				{#if loginError}
					<div class="alert-error" role="alert">{loginError}</div>
				{/if}

				<form class="login-form" onsubmit={(e) => void handleLogin(e)}>
					<div class="field">
						<label class="field-label" for="admin-username">{t('admin.username')}</label>
						<input
							id="admin-username"
							name="username"
							type="text"
							autocomplete="username"
							required
							class="text-input"
							bind:value={username}
							disabled={loginLoading}
						/>
					</div>

					<div class="field">
						<label class="field-label" for="admin-password">{t('admin.password')}</label>
						<input
							id="admin-password"
							name="password"
							type="password"
							autocomplete="current-password"
							required
							class="text-input"
							bind:value={password}
							disabled={loginLoading}
						/>
					</div>

					<div class="form-actions">
						<button type="submit" class="btn-primary" disabled={loginLoading}>
							{loginLoading ? t('admin.loginSubmitting') : t('admin.loginSubmit')}
						</button>
						<a class="plain-link" href="/">{t('admin.backToSite')}</a>
					</div>
				</form>
			</section>
		{:else if !isAdmin}
			<section class="auth-panel" aria-labelledby="admin-forbidden-heading">
				<h1 id="admin-forbidden-heading" class="panel-title">{t('admin.forbiddenTitle')}</h1>
				<p class="panel-body">{t('admin.forbiddenBody')}</p>
				<div class="form-actions">
					<a class="btn-secondary" href="/">{t('admin.backToSite')}</a>
					<button type="button" class="btn-secondary" onclick={() => void handleLogout()}>
						{t('admin.logout')}
					</button>
				</div>
			</section>
		{:else}
			<div class="tab-bar" role="tablist" aria-label={t('admin.title')} onkeydown={handleTabKeyDown} tabindex="-1">
				<button
					type="button"
					role="tab"
					class="tab-btn"
					aria-selected={activeTab === 'overview'}
					onclick={() => selectTab('overview')}
				>
					{t('admin.tabs.overview')}
				</button>
				<button
					type="button"
					role="tab"
					class="tab-btn"
					aria-selected={activeTab === 'drafts'}
					onclick={() => selectTab('drafts')}
				>
					{t('admin.tabs.drafts')}
				</button>
				<button
					type="button"
					role="tab"
					class="tab-btn"
					aria-selected={activeTab === 'reports'}
					onclick={() => selectTab('reports')}
				>
					{t('admin.tabs.reports')}
				</button>
				<button
					type="button"
					role="tab"
					class="tab-btn"
					aria-selected={activeTab === 'runs'}
					onclick={() => selectTab('runs')}
				>
					{t('admin.tabs.runs')}
				</button>
			</div>

			{#if activeTab === 'overview'}
				<div class="tab-panel" role="tabpanel" aria-label={t('admin.tabs.overview')}>
					<div class="section-bar">
						<h1 class="section-heading">{t('admin.tabs.overview')}</h1>
						<button
							type="button"
							class="btn-secondary"
							onclick={() => void loadOverview()}
							disabled={overviewLoading}
						>
							{t('admin.refresh')}
						</button>
					</div>

					{#if overviewError}
						<div class="alert-error" role="alert">{overviewError}</div>
					{:else if overviewLoading && !overview}
						<p class="mono-status">{t('admin.loading')}</p>
					{:else if overview}
						<div class="metrics-grid">
							<div class="metric-box" class:warning={overview.approved_ahead < 3}>
								<span class="metric-label">{t('admin.overview.approvedAhead')}</span>
								<span class="metric-value">{overview.approved_ahead}</span>
								{#if overview.approved_ahead < 3}
									<span class="metric-warn" role="alert">
										{t('admin.overview.approvedWarning')}
									</span>
								{/if}
							</div>

							<div class="metric-box">
								<span class="metric-label">{t('admin.overview.drafts')}</span>
								<span class="metric-value">{overview.drafts}</span>
							</div>

							<div class="metric-box">
								<span class="metric-label">{t('admin.overview.openReports')}</span>
								<span class="metric-value">{overview.open_reports}</span>
							</div>
						</div>

						<div class="subpanel">
							<h2 class="subpanel-heading">{t('admin.overview.lastRun')}</h2>
							{#if overview.last_run}
								<div class="table-wrap">
									<table class="data-table">
										<thead>
											<tr>
												<th>{t('admin.overview.runLang')}</th>
												<th>{t('admin.overview.runStatus')}</th>
												<th>{t('admin.overview.runTrigger')}</th>
												<th>{t('admin.overview.runStarted')}</th>
												<th>{t('admin.overview.runFinished')}</th>
												<th>{t('admin.overview.runSetsCreated')}</th>
												<th>{t('admin.overview.runTokens')}</th>
											</tr>
										</thead>
										<tbody>
											<tr>
												<td class="mono">
													<span class="mini-pill">{(overview.last_run.lang ?? 'tr').toUpperCase()}</span>
												</td>
												<td class="mono">{overview.last_run.status}</td>
												<td class="mono">{overview.last_run.trigger}</td>
												<td class="mono">{formatDateTime(overview.last_run.started_at)}</td>
												<td class="mono">{formatDateTime(overview.last_run.finished_at)}</td>
												<td class="mono">{overview.last_run.sets_created}</td>
												<td class="mono">
													{overview.last_run.tokens_in} / {overview.last_run.tokens_out}
												</td>
											</tr>
										</tbody>
									</table>
								</div>
							{:else}
								<p class="muted-note">{t('admin.overview.noRuns')}</p>
							{/if}
						</div>
					{/if}
				</div>
			{:else if activeTab === 'drafts'}
				<div class="tab-panel" role="tabpanel" aria-label={t('admin.tabs.drafts')}>
					<div class="section-bar">
						<h1 class="section-heading">
							{t('admin.tabs.drafts')} ({setsTotal})
						</h1>

						<div class="filter-row">
							<label class="field-label inline-label" for="sets-lang-filter">
								{t('admin.sets.filterLang')}
							</label>
							<select
								id="sets-lang-filter"
								class="select-input"
								bind:value={setsLangFilter}
								onchange={() => void loadSets()}
							>
								<option value="">{t('admin.sets.allLangs')}</option>
								<option value="tr">TR</option>
								<option value="en">EN</option>
							</select>

							<label class="field-label inline-label" for="sets-status-filter">
								{t('admin.sets.filterStatus')}
							</label>
							<select
								id="sets-status-filter"
								class="select-input"
								bind:value={setsFilter}
								onchange={() => void loadSets()}
							>
								<option value="draft">{t('admin.sets.statusDraft')}</option>
								<option value="approved">{t('admin.sets.statusApproved')}</option>
								<option value="rejected">{t('admin.sets.statusRejected')}</option>
								<option value="published">{t('admin.sets.statusPublished')}</option>
								<option value="revealed">{t('admin.sets.statusRevealed')}</option>
								<option value="">{t('admin.sets.allStatuses')}</option>
							</select>
							<button
								type="button"
								class="btn-secondary"
								onclick={() => void loadSets()}
								disabled={setsLoading}
							>
								{t('admin.refresh')}
							</button>
						</div>
					</div>

					{#if setsError}
						<div class="alert-error" role="alert">{setsError}</div>
					{:else if setsLoading}
						<p class="mono-status">{t('admin.loading')}</p>
					{:else if sets.length === 0}
						<p class="muted-note">{t('admin.sets.empty')}</p>
					{:else}
						<div class="sets-list">
							{#each sets as setItem (setItem.id)}
								<article class="set-panel">
									<header class="set-panel-header">
										<div class="set-meta">
											<span class="mini-pill">{(setItem.lang ?? 'tr').toUpperCase()}</span>
											<strong class="mono">
												#{setItem.number} · {formatDate(setItem.publish_date)}
											</strong>
											<span class="status-pill">{statusLabel(setItem.status)}</span>
											{#if setItem.difficulty !== null}
												<span class="meta-item">
													{t('admin.sets.difficulty')}: {setItem.difficulty.toFixed(2)}
												</span>
											{/if}
											{#if setItem.approved_at}
												<span class="meta-item">
													{t('admin.sets.approvedAt')}: {formatDateTime(setItem.approved_at)}
												</span>
											{/if}
										</div>

										{#if canTransition(setItem.status)}
											<div class="set-actions">
												{#if confirmRejectId === setItem.id}
													<span class="confirm-text">{t('admin.sets.rejectConfirmPrompt')}</span>
													<button
														type="button"
														class="btn-danger"
														disabled={setBusy[setItem.id]}
														onclick={() => void handleSetAction(setItem.id, 'reject')}
													>
														{t('admin.sets.rejectConfirmYes')}
													</button>
													<button
														type="button"
														class="btn-secondary"
														disabled={setBusy[setItem.id]}
														onclick={() => (confirmRejectId = null)}
													>
														{t('admin.sets.cancel')}
													</button>
												{:else}
													{#if setItem.status !== 'approved'}
														<button
															type="button"
															class="btn-primary"
															disabled={setBusy[setItem.id]}
															onclick={() => void handleSetAction(setItem.id, 'approve')}
														>
															{t('admin.sets.approve')}
														</button>
													{/if}
													{#if setItem.status !== 'rejected'}
														<button
															type="button"
															class="btn-danger"
															disabled={setBusy[setItem.id]}
															onclick={() => (confirmRejectId = setItem.id)}
														>
															{t('admin.sets.reject')}
														</button>
													{/if}
												{/if}
											</div>
										{/if}
									</header>

									{#if setErrors[setItem.id]}
										<div class="alert-error" role="alert">{setErrors[setItem.id]}</div>
									{/if}

									{#if setItem.correction_note}
										<div class="note-strip">
											<strong>{t('reveal.correctionTitle')}:</strong>
											{setItem.correction_note}
										</div>
									{/if}

									<ol class="admin-cards">
										{#each setItem.cards as card (card.position)}
											{@const key = `${setItem.id}:${card.position}`}
											{@const isEditing = editingKey === key}
											<li class="admin-card" class:lie-card={card.is_lie}>
												<div class="admin-card-top">
													<div class="admin-card-tags">
														<span class="mono bold">#{card.position}</span>
														<span class="mini-pill">{formatCategory(card.category)}</span>
														{#if card.is_lie}
															<span class="lie-pill">{t('stamp.lie')}</span>
															{#if card.mutation_type}
																<span class="mini-pill">
																	{t('admin.sets.mutation')}:
																	{formatMutationType(card.mutation_type)}
																</span>
															{/if}
														{:else}
															<span class="truth-pill">{t('stamp.truth')}</span>
														{/if}
													</div>

													{#if setItem.status !== 'revealed' && !isEditing}
														<button
															type="button"
															class="btn-secondary btn-xs"
															onclick={() => startEditCard(setItem.id, card)}
														>
															{t('admin.sets.edit')}
														</button>
													{/if}
												</div>

												{#if isEditing}
													<div class="edit-box">
														<label class="field-label" for="edit-text-{key}">
															{t('admin.sets.cardTextLabel')}
														</label>
														<textarea
															id="edit-text-{key}"
															class="text-area"
															rows="3"
															bind:value={editText}
															disabled={editSaving}
														></textarea>
														<span class="char-hint">
															{t('admin.sets.charCount', { count: editText.trim().length })}
														</span>

														{#if card.is_lie}
															<label class="field-label" for="edit-true-{key}">
																{t('admin.sets.trueTextLabel')}
															</label>
															<textarea
																id="edit-true-{key}"
																class="text-area"
																rows="2"
																bind:value={editTrueText}
																disabled={editSaving}
															></textarea>
														{/if}

														{#if editError}
															<div class="alert-error" role="alert">{editError}</div>
														{/if}

														<div class="edit-actions">
															<button
																type="button"
																class="btn-primary btn-xs"
																disabled={editSaving}
																onclick={() => void saveCardEdit(setItem, card)}
															>
																{editSaving ? t('admin.sets.saving') : t('admin.sets.save')}
															</button>
															<button
																type="button"
																class="btn-secondary btn-xs"
																disabled={editSaving}
																onclick={cancelEditCard}
															>
																{t('admin.sets.cancel')}
															</button>
														</div>
													</div>
												{:else}
													<p class="card-main-text">{card.text}</p>
												{/if}

												{#if card.is_lie && card.true_text}
													<p class="card-detail">
														<strong>{t('reveal.truthHeading')}</strong>
														{card.true_text}
													</p>
												{/if}
												{#if card.is_lie && card.why_plausible}
													<p class="card-detail muted">
														<strong>{t('admin.sets.whyPlausible')}</strong>
														{card.why_plausible}
													</p>
												{/if}

												<div class="card-source-row">
													<p class="card-quote">
														<strong>{t('admin.sets.quote')}:</strong>
														“{card.source_quote}”
													</p>
													<p class="card-source-link">
														<strong>{t('admin.sets.source')}:</strong>
														{#if isSafeUrl(card.source.url)}
															<a
																href={card.source.url}
																target="_blank"
																rel="noopener noreferrer"
																class="plain-link"
															>
																{card.source.title} (rev. {card.source.oldid})
															</a>
														{:else}
															{card.source.title} (rev. {card.source.oldid})
														{/if}
													</p>
												</div>
											</li>
										{/each}
									</ol>
								</article>
							{/each}
						</div>
					{/if}
				</div>
			{:else if activeTab === 'reports'}
				<div class="tab-panel" role="tabpanel" aria-label={t('admin.tabs.reports')}>
					<div class="section-bar">
						<h1 class="section-heading">{t('admin.tabs.reports')}</h1>
						<div class="filter-row">
							<select
								aria-label={t('admin.sets.filterStatus')}
								class="select-input"
								bind:value={reportFilter}
								onchange={() => void loadReports()}
							>
								<option value="open">{t('admin.reports.filterOpen')}</option>
								<option value="accepted">{t('admin.reports.filterAccepted')}</option>
								<option value="dismissed">{t('admin.reports.filterDismissed')}</option>
							</select>
							<button
								type="button"
								class="btn-secondary"
								onclick={() => void loadReports()}
								disabled={reportsLoading}
							>
								{t('admin.refresh')}
							</button>
						</div>
					</div>

					{#if reportsError}
						<div class="alert-error" role="alert">{reportsError}</div>
					{:else if reportsLoading}
						<p class="mono-status">{t('admin.loading')}</p>
					{:else if reports.length === 0}
						<p class="muted-note">{t('admin.reports.empty')}</p>
					{:else}
						<div class="table-wrap">
							<table class="data-table">
								<thead>
									<tr>
										<th>{t('admin.reports.setDate')}</th>
										<th>{t('admin.reports.card')}</th>
										<th>{t('admin.reports.reason')}</th>
										<th>{t('admin.reports.createdAt')}</th>
										{#if reportFilter === 'open'}
											<th>{t('admin.reports.actions')}</th>
										{/if}
									</tr>
								</thead>
								<tbody>
									{#each reports as rep (rep.id)}
										<tr>
											<td class="mono nowrap">
												<span class="mini-pill">{(rep.set_lang ?? 'tr').toUpperCase()}</span>
												#{rep.set_number} · {formatDate(rep.set_date)}
											</td>
											<td>
												<div class="rep-card-head">
													<span class="mono bold">#{rep.card_position}</span>
													<span class={rep.is_lie ? 'lie-pill' : 'truth-pill'}>
														{rep.is_lie ? t('stamp.lie') : t('stamp.truth')}
													</span>
												</div>
												<p class="rep-card-text">{rep.card_text}</p>
											</td>
											<td class="rep-reason">{rep.reason}</td>
											<td class="mono nowrap">{formatDateTime(rep.created_at)}</td>
											{#if reportFilter === 'open'}
												<td class="rep-actions-cell">
													<label class="sr-only" for="note-{rep.id}">
														{t('admin.reports.correctionNoteLabel')}
													</label>
													<input
														id="note-{rep.id}"
														type="text"
														class="text-input input-sm"
														placeholder={t('admin.reports.correctionNotePlaceholder')}
														value={correctionNotes[rep.id] ?? ''}
														oninput={(e) => {
															correctionNotes = {
																...correctionNotes,
																[rep.id]: e.currentTarget.value
															};
														}}
														disabled={reportBusy[rep.id]}
													/>
													<div class="rep-btn-row">
														<button
															type="button"
															class="btn-primary btn-xs"
															disabled={reportBusy[rep.id]}
															onclick={() => void handleReportAction(rep.id, 'accepted')}
														>
															{t('admin.reports.accept')}
														</button>
														<button
															type="button"
															class="btn-secondary btn-xs"
															disabled={reportBusy[rep.id]}
															onclick={() => void handleReportAction(rep.id, 'dismissed')}
														>
															{t('admin.reports.dismiss')}
														</button>
													</div>
												</td>
											{/if}
										</tr>
									{/each}
								</tbody>
							</table>
						</div>
					{/if}
				</div>
			{:else if activeTab === 'runs'}
				<div class="tab-panel" role="tabpanel" aria-label={t('admin.tabs.runs')}>
					<div class="section-bar">
						<h1 class="section-heading">{t('admin.tabs.runs')}</h1>
						<button
							type="button"
							class="btn-secondary"
							onclick={() => void loadRuns()}
							disabled={runsLoading}
						>
							{t('admin.refresh')}
						</button>
					</div>

					<form class="generate-form" onsubmit={(e) => void handleGenerate(e)}>
						<label class="field-label inline-label" for="gen-lang">
							{t('admin.runs.langLabel')}
						</label>
						<select
							id="gen-lang"
							class="select-input"
							bind:value={generateLang}
							disabled={generating}
						>
							<option value="tr">TR</option>
							<option value="en">EN</option>
						</select>

						<label class="field-label inline-label" for="gen-days">
							{t('admin.runs.daysLabel')}
						</label>
						<input
							id="gen-days"
							type="number"
							min="1"
							max="14"
							class="text-input days-input"
							bind:value={generateDays}
							disabled={generating}
						/>
						<button type="submit" class="btn-primary" disabled={generating}>
							{generating ? t('admin.runs.triggering') : t('admin.runs.triggerButton')}
						</button>
					</form>

					{#if generateNotice}
						<div class="alert-info" role="status">{generateNotice}</div>
					{/if}
					{#if generateError}
						<div class="alert-error" role="alert">{generateError}</div>
					{/if}
					{#if hasRunningJob}
						<p class="mono-status" role="status">{t('admin.runs.pollingNotice')}</p>
					{/if}

					{#if runsError}
						<div class="alert-error" role="alert">{runsError}</div>
					{:else if runsLoading}
						<p class="mono-status">{t('admin.loading')}</p>
					{:else if runs.length === 0}
						<p class="muted-note">{t('admin.runs.empty')}</p>
					{:else}
						<div class="table-wrap">
							<table class="data-table">
								<thead>
									<tr>
										<th>{t('admin.overview.runLang')}</th>
										<th>{t('admin.overview.runStarted')}</th>
										<th>{t('admin.overview.runFinished')}</th>
										<th>{t('admin.overview.runStatus')}</th>
										<th>{t('admin.overview.runTrigger')}</th>
										<th>{t('admin.overview.runSetsCreated')}</th>
										<th>{t('admin.overview.runTokens')}</th>
										<th>{t('admin.reports.actions')}</th>
									</tr>
								</thead>
								<tbody>
									{#each runs as run (run.id)}
										<tr>
											<td class="mono">
												<span class="mini-pill">{(run.lang ?? 'tr').toUpperCase()}</span>
											</td>
											<td class="mono nowrap">{formatDateTime(run.started_at)}</td>
											<td class="mono nowrap">{formatDateTime(run.finished_at)}</td>
											<td class="mono">{run.status}</td>
											<td class="mono">{run.trigger}</td>
											<td class="mono">{run.sets_created}</td>
											<td class="mono nowrap">{run.tokens_in} / {run.tokens_out}</td>
											<td>
												<button
													type="button"
													class="btn-secondary btn-xs"
													disabled={runLogLoadingId === run.id}
													onclick={() => void loadRunDetail(run.id)}
												>
													{expandedRun?.id === run.id
														? t('admin.runs.hideLog')
														: t('admin.runs.viewLog')}
												</button>
											</td>
										</tr>
									{/each}
								</tbody>
							</table>
						</div>

						{#if expandedRun}
							<div class="log-panel">
								<h2 class="subpanel-heading">
									{t('admin.runs.logHeading')} · {expandedRun.id}
								</h2>
								{#if expandedRun.log.length === 0}
									<p class="muted-note">{t('admin.runs.logEmpty')}</p>
								{:else}
									<pre class="log-output">{expandedRun.log
											.map((entry) => JSON.stringify(entry))
											.join('\n')}</pre>
								{/if}
							</div>
						{/if}
					{/if}
				</div>
			{/if}
		{/if}
	</main>
</div>

<style>
	.admin-shell {
		min-height: 100dvh;
		background: var(--paper);
		color: var(--ink);
		display: flex;
		flex-direction: column;
	}

	.admin-header {
		background: var(--paper-elevated);
		border-bottom: 1px solid var(--border-strong);
		padding: var(--space-3) var(--space-4);
	}

	.admin-header-inner {
		max-width: 72rem;
		margin: 0 auto;
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-3);
	}

	.admin-brand {
		display: flex;
		align-items: baseline;
		gap: var(--space-2);
	}

	.brand-home {
		font-family: var(--font-display);
		font-size: 1.15rem;
		font-weight: 700;
		color: var(--ink);
		text-decoration: none;
	}

	.brand-sep {
		color: var(--ink-subtle);
	}

	.brand-section {
		font-family: var(--font-mono);
		font-size: 0.84rem;
		font-weight: 600;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--ink-muted);
	}

	.admin-header-actions {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: var(--space-2);
	}

	.user-badge {
		font-family: var(--font-mono);
		font-size: 0.78rem;
		color: var(--ink-muted);
		padding: 4px 8px;
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
	}

	.admin-main {
		flex: 1;
		width: 100%;
		max-width: 72rem;
		margin: 0 auto;
		padding: var(--space-5) var(--space-4) var(--space-8);
	}

	.auth-panel {
		max-width: 26rem;
		margin: var(--space-6) auto 0;
		padding: var(--space-5);
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
	}

	.panel-title {
		margin: 0 0 var(--space-4);
		font-family: var(--font-display);
		font-size: 1.35rem;
		font-weight: 700;
		color: var(--ink);
	}

	.panel-body {
		margin: 0 0 var(--space-4);
		color: var(--ink-muted);
	}

	.login-form {
		display: flex;
		flex-direction: column;
		gap: var(--space-3);
	}

	.field {
		display: flex;
		flex-direction: column;
		gap: 4px;
	}

	.field-label {
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		color: var(--ink);
	}

	.inline-label {
		margin-right: var(--space-1);
	}

	.text-input,
	.select-input,
	.text-area {
		width: 100%;
		padding: 7px 10px;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		background: var(--paper);
		color: var(--ink);
		font-family: var(--font-body);
		font-size: 0.95rem;
	}

	.select-input {
		width: auto;
		font-family: var(--font-mono);
		font-size: 0.8rem;
	}

	.input-sm {
		padding: 5px 8px;
		font-size: 0.84rem;
	}

	.days-input {
		width: 72px;
		font-family: var(--font-mono);
	}

	.text-area {
		resize: vertical;
		line-height: 1.45;
	}

	.form-actions {
		margin-top: var(--space-2);
		display: flex;
		align-items: center;
		gap: var(--space-3);
	}

	.btn-primary,
	.btn-secondary,
	.btn-danger {
		padding: 7px 14px;
		border-radius: var(--radius);
		font-family: var(--font-mono);
		font-size: 0.78rem;
		font-weight: 600;
		cursor: pointer;
		text-decoration: none;
		display: inline-flex;
		align-items: center;
		justify-content: center;
	}

	.btn-xs {
		padding: 4px 10px;
		font-size: 0.72rem;
	}

	.btn-primary {
		border: 1px solid var(--blue);
		background: var(--blue);
		color: var(--on-blue);
	}

	.btn-primary:hover:not(:disabled) {
		opacity: 0.9;
	}

	.btn-secondary {
		border: 1px solid var(--border-strong);
		background: var(--paper-elevated);
		color: var(--ink);
	}

	.btn-secondary:hover:not(:disabled) {
		background: var(--paper-recessed);
	}

	.btn-danger {
		border: 1px solid var(--red);
		background: var(--red);
		color: #fffaf5;
	}

	.btn-danger:hover:not(:disabled) {
		background: #a92520;
	}

	button:disabled {
		opacity: 0.55;
		cursor: not-allowed;
	}

	.plain-link {
		font-family: var(--font-mono);
		font-size: 0.78rem;
		color: var(--blue);
		text-decoration: underline;
		text-underline-offset: 2px;
	}

	.alert-error {
		margin-bottom: var(--space-3);
		padding: var(--space-2) var(--space-3);
		border: 1px solid var(--red);
		border-left: 3px solid var(--red);
		background: var(--red-wash);
		border-radius: var(--radius);
		font-family: var(--font-mono);
		font-size: 0.8rem;
		color: var(--ink);
	}

	.alert-info {
		margin-bottom: var(--space-3);
		padding: var(--space-2) var(--space-3);
		border: 1px solid var(--blue);
		border-left: 3px solid var(--blue);
		background: color-mix(in srgb, var(--blue) 10%, transparent);
		border-radius: var(--radius);
		font-family: var(--font-mono);
		font-size: 0.8rem;
		color: var(--ink);
	}

	.tab-bar {
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-1);
		border-bottom: 1px solid var(--border-strong);
		margin-bottom: var(--space-5);
	}

	.tab-btn {
		padding: 9px 16px;
		border: 1px solid transparent;
		border-bottom: none;
		border-radius: var(--radius) var(--radius) 0 0;
		background: transparent;
		font-family: var(--font-mono);
		font-size: 0.82rem;
		font-weight: 600;
		color: var(--ink-muted);
		cursor: pointer;
	}

	.tab-btn[aria-selected='true'] {
		background: var(--paper-elevated);
		border-color: var(--border-strong);
		color: var(--ink);
		margin-bottom: -1px;
		padding-bottom: 10px;
	}

	.section-bar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-3);
		margin-bottom: var(--space-4);
	}

	.section-heading {
		margin: 0;
		font-family: var(--font-display);
		font-size: 1.35rem;
		font-weight: 700;
	}

	.filter-row {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: var(--space-2);
	}

	.metrics-grid {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
		gap: var(--space-3);
		margin-bottom: var(--space-5);
	}

	.metric-box {
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		padding: var(--space-4);
		display: flex;
		flex-direction: column;
		gap: 4px;
	}

	.metric-box.warning {
		border-color: var(--red);
		border-left: 4px solid var(--red);
		background: var(--red-wash);
	}

	.metric-label {
		font-family: var(--font-mono);
		font-size: 0.74rem;
		color: var(--ink-muted);
		text-transform: uppercase;
		letter-spacing: 0.05em;
	}

	.metric-value {
		font-family: var(--font-mono);
		font-size: 2rem;
		font-weight: 700;
		font-variant-numeric: tabular-nums;
		line-height: 1.1;
	}

	.metric-warn {
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		color: var(--red-text);
	}

	.subpanel {
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		padding: var(--space-4);
	}

	.subpanel-heading {
		margin: 0 0 var(--space-3);
		font-family: var(--font-mono);
		font-size: 0.84rem;
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		color: var(--ink-muted);
	}

	.table-wrap {
		overflow-x: auto;
	}

	.data-table {
		width: 100%;
		border-collapse: collapse;
		background: var(--paper-elevated);
		font-size: 0.9rem;
	}

	.data-table th,
	.data-table td {
		border: 1px solid var(--border-hairline);
		padding: 8px 10px;
		text-align: left;
		vertical-align: top;
	}

	.data-table th {
		background: var(--paper-recessed);
		font-family: var(--font-mono);
		font-size: 0.74rem;
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		color: var(--ink-muted);
	}

	.mono {
		font-family: var(--font-mono);
		font-size: 0.8rem;
		font-variant-numeric: tabular-nums;
	}

	.bold {
		font-weight: 700;
	}

	.nowrap {
		white-space: nowrap;
	}

	.mono-status {
		font-family: var(--font-mono);
		font-size: 0.82rem;
		color: var(--ink-muted);
	}

	.muted-note {
		margin: 0;
		color: var(--ink-muted);
	}

	/* Sets review cards */
	.sets-list {
		display: flex;
		flex-direction: column;
		gap: var(--space-5);
	}

	.set-panel {
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		padding: var(--space-4);
	}

	.set-panel-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-3);
		padding-bottom: var(--space-3);
		margin-bottom: var(--space-3);
		border-bottom: 1px solid var(--border-hairline);
	}

	.set-meta {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: var(--space-2);
	}

	.status-pill,
	.mini-pill,
	.lie-pill,
	.truth-pill {
		font-family: var(--font-mono);
		font-size: 0.7rem;
		font-weight: 600;
		padding: 2px 6px;
		border-radius: var(--radius);
		text-transform: uppercase;
	}

	.status-pill,
	.mini-pill {
		border: 1px solid var(--border-strong);
		background: var(--paper-recessed);
		color: var(--ink);
	}

	.lie-pill {
		border: 1px solid var(--red);
		background: var(--red-wash);
		color: var(--red-text);
	}

	.truth-pill {
		border: 1px solid var(--blue);
		background: color-mix(in srgb, var(--blue) 10%, transparent);
		color: var(--blue);
	}

	.meta-item {
		font-family: var(--font-mono);
		font-size: 0.74rem;
		color: var(--ink-muted);
	}

	.set-actions {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: var(--space-2);
	}

	.confirm-text {
		font-family: var(--font-mono);
		font-size: 0.76rem;
		color: var(--red-text);
		font-weight: 600;
	}

	.note-strip {
		margin-bottom: var(--space-3);
		padding: var(--space-2) var(--space-3);
		background: var(--paper-recessed);
		border-left: 3px solid var(--blue);
		font-size: 0.88rem;
	}

	.admin-cards {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: var(--space-3);
	}

	.admin-card {
		padding: var(--space-3);
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		background: var(--paper);
	}

	.admin-card.lie-card {
		border: 2px solid var(--red);
	}

	.admin-card-top {
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-2);
		margin-bottom: var(--space-2);
	}

	.admin-card-tags {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: var(--space-2);
	}

	.card-main-text {
		margin: 0 0 var(--space-2);
		font-size: 1rem;
		line-height: 1.5;
	}

	.card-detail {
		margin: 0 0 var(--space-1);
		font-size: 0.9rem;
	}

	.card-detail.muted {
		color: var(--ink-muted);
	}

	.card-source-row {
		margin-top: var(--space-2);
		padding-top: var(--space-2);
		border-top: 1px dashed var(--border-hairline);
		font-size: 0.84rem;
		color: var(--ink-muted);
	}

	.card-quote {
		margin: 0 0 4px;
		font-style: italic;
		overflow-wrap: anywhere;
	}

	.card-source-link {
		margin: 0;
		overflow-wrap: anywhere;
	}

	.edit-box {
		display: flex;
		flex-direction: column;
		gap: var(--space-2);
		margin-bottom: var(--space-2);
	}

	.char-hint {
		font-family: var(--font-mono);
		font-size: 0.72rem;
		color: var(--ink-muted);
	}

	.edit-actions {
		display: flex;
		gap: var(--space-2);
	}

	/* Reports */
	.rep-card-head {
		display: flex;
		align-items: center;
		gap: var(--space-2);
		margin-bottom: 4px;
	}

	.rep-card-text {
		margin: 0;
		font-size: 0.86rem;
		color: var(--ink-muted);
	}

	.rep-reason {
		max-width: 24rem;
		overflow-wrap: anywhere;
	}

	.rep-actions-cell {
		min-width: 14rem;
	}

	.rep-btn-row {
		margin-top: var(--space-2);
		display: flex;
		gap: var(--space-2);
	}

	/* Runs */
	.generate-form {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: var(--space-2);
		margin-bottom: var(--space-4);
		padding: var(--space-3);
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
	}

	.log-panel {
		margin-top: var(--space-4);
		padding: var(--space-4);
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
	}

	.log-output {
		margin: 0;
		padding: var(--space-3);
		background: var(--paper-recessed);
		border: 1px solid var(--border-hairline);
		font-family: var(--font-mono);
		font-size: 0.76rem;
		line-height: 1.5;
		max-height: 24rem;
		overflow: auto;
		white-space: pre-wrap;
		overflow-wrap: anywhere;
	}

	@media (max-width: 480px) {
		.admin-main {
			padding: var(--space-4) var(--space-3) var(--space-7);
		}
	}
</style>
