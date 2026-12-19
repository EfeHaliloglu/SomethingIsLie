<script lang="ts">
	import { goto } from '$app/navigation';
	import { ApiError, hasAccessToken, refresh } from '#lib/api/client.ts';
	import {
		cleanTableCode,
		createTable,
		formatTableCode,
		joinTable,
		listTables
	} from '#lib/api/tables.ts';
	import type { TableOut } from '#lib/api/types.ts';
	import TopBar from '#lib/components/TopBar.svelte';
	import { t } from '#lib/i18n/index.ts';
	import { onMount } from 'svelte';

	type LoadState = 'loading' | 'ready' | 'error';

	let loadState = $state<LoadState>('loading');
	let loadError = $state<string | null>(null);
	let tables = $state<TableOut[]>([]);

	// Create form state
	let tableName = $state('');
	let creating = $state(false);
	let createError = $state<string | null>(null);

	// Join form state
	let joinCode = $state('');
	let joining = $state(false);
	let joinError = $state<string | null>(null);

	async function loadTables(): Promise<void> {
		loadState = 'loading';
		loadError = null;
		try {
			if (!hasAccessToken()) {
				const session = await refresh();
				if (!session) {
					await goto('/giris?next=/masa', { replace: true });
					return;
				}
			}

			tables = await listTables();
			loadState = 'ready';
		} catch (err) {
			if (err instanceof ApiError && err.status === 401) {
				await goto('/giris?next=/masa', { replace: true });
				return;
			}
			loadState = 'error';
			loadError = err instanceof ApiError ? err.detail : t('table.errorLoad');
		}
	}

	async function handleCreate(e: SubmitEvent): Promise<void> {
		e.preventDefault();
		if (creating) return;
		const trimmed = tableName.trim();
		if (!trimmed) return;

		creating = true;
		createError = null;
		try {
			const created = await createTable(trimmed);
			await goto(`/masa/${encodeURIComponent(created.code)}`);
		} catch (err) {
			if (err instanceof ApiError && err.status === 401) {
				await goto('/giris?next=/masa', { replace: true });
				return;
			}
			createError = err instanceof ApiError ? err.detail : t('table.createError');
		} finally {
			creating = false;
		}
	}

	function handleCodeInput(e: Event): void {
		const input = e.currentTarget as HTMLInputElement;
		const formatted = formatTableCode(input.value);
		joinCode = formatted;
		if (input.value !== formatted) {
			input.value = formatted;
		}
		if (joinError) {
			joinError = null;
		}
	}

	async function handleJoin(e: SubmitEvent): Promise<void> {
		e.preventDefault();
		if (joining) return;

		const cleaned = cleanTableCode(joinCode);
		if (cleaned.length !== 8) {
			joinError = t('table.joinInvalidCode');
			return;
		}

		joining = true;
		joinError = null;
		try {
			const joined = await joinTable(cleaned);
			await goto(`/masa/${encodeURIComponent(joined.code)}`);
		} catch (err) {
			if (err instanceof ApiError && err.status === 401) {
				await goto('/giris?next=/masa', { replace: true });
				return;
			}
			joinError = err instanceof ApiError ? err.detail : t('table.joinError');
		} finally {
			joining = false;
		}
	}

	onMount(() => {
		void loadTables();
	});
</script>

<svelte:head>
	<title>{t('table.pageTitle', { app: t('app.name') })}</title>
</svelte:head>

<div class="page-shell">
	<TopBar />

	<main class="desk">
		<header class="page-head">
			<span class="kicker">{t('table.kicker')}</span>
			<h1 class="title">{t('table.heading')}</h1>
		</header>

		{#if loadState === 'loading'}
			<div class="status-sheet" role="status" aria-live="polite">
				<p class="status-mono">{t('table.loading')}</p>
			</div>
		{:else if loadState === 'error'}
			<section class="status-sheet" role="alert">
				<h2 class="status-title">{t('table.errorLoad')}</h2>
				{#if loadError}
					<p class="status-body">{loadError}</p>
				{/if}
				<button type="button" class="outline-btn" onclick={() => void loadTables()}>
					{t('today.retry')}
				</button>
			</section>
		{:else}
			<section class="dossier-sheet" aria-labelledby="tables-list-heading">
				<h2 id="tables-list-heading" class="section-heading">{t('table.listHeading')}</h2>

				{#if tables.length === 0}
					<p class="empty-note">{t('table.empty')}</p>
				{:else}
					<ul class="table-list">
						{#each tables as item (item.code)}
							<li>
								<a class="table-row" href="/masa/{encodeURIComponent(item.code)}">
									<div class="row-main">
										<span class="row-name">{item.name}</span>
										{#if item.is_owner}
											<span class="owner-stamp">{t('table.ownerBadge')}</span>
										{/if}
									</div>
									<div class="row-meta">
										<span class="row-code">{formatTableCode(item.code)}</span>
										<span class="row-sep" aria-hidden="true">·</span>
										<span class="row-count">
											{t('table.memberCount', { count: item.member_count })}
										</span>
										<span class="row-arrow" aria-hidden="true">→</span>
									</div>
								</a>
							</li>
						{/each}
					</ul>
				{/if}
			</section>

			<div class="forms-grid">
				<!-- Create table form -->
				<section class="form-sheet" aria-labelledby="create-table-heading">
					<h2 id="create-table-heading" class="section-heading">{t('table.createHeading')}</h2>

					<div class="live-region" role="status" aria-live="polite">
						{#if createError}
							<p class="error-banner" role="alert">{createError}</p>
						{/if}
					</div>

					<form class="dossier-form" onsubmit={(e) => void handleCreate(e)}>
						<div class="field">
							<label for="create-table-name" class="field-label">
								{t('table.createNameLabel')}
							</label>
							<input
								id="create-table-name"
								name="name"
								type="text"
								required
								minlength={1}
								maxlength={40}
								placeholder={t('table.createNamePlaceholder')}
								class="field-input"
								bind:value={tableName}
								disabled={creating}
							/>
							<p class="field-hint">{t('table.createNameHint')}</p>
						</div>

						<button
							type="submit"
							class="primary-btn"
							disabled={creating || tableName.trim().length === 0}
						>
							{creating ? t('table.createSubmitting') : t('table.createSubmit')}
						</button>
					</form>
				</section>

				<!-- Join by code form -->
				<section class="form-sheet" aria-labelledby="join-table-heading">
					<h2 id="join-table-heading" class="section-heading">{t('table.joinHeading')}</h2>

					<div class="live-region" role="status" aria-live="polite">
						{#if joinError}
							<p class="error-banner" role="alert">{joinError}</p>
						{/if}
					</div>

					<form class="dossier-form" onsubmit={(e) => void handleJoin(e)}>
						<div class="field">
							<label for="join-table-code" class="field-label">
								{t('table.joinCodeLabel')}
							</label>
							<input
								id="join-table-code"
								name="code"
								type="text"
								required
								maxlength={9}
								autocomplete="off"
								autocapitalize="characters"
								spellcheck={false}
								placeholder={t('table.joinCodePlaceholder')}
								class="field-input code-input"
								value={joinCode}
								oninput={handleCodeInput}
								disabled={joining}
							/>
							<p class="field-hint">{t('table.joinCodeHint')}</p>
						</div>

						<button
							type="submit"
							class="secondary-btn"
							disabled={joining || cleanTableCode(joinCode).length === 0}
						>
							{joining ? t('table.joinSubmitting') : t('table.joinSubmit')}
						</button>
					</form>
				</section>
			</div>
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
		display: flex;
		flex-direction: column;
		gap: var(--space-5);
	}

	.page-head {
		padding-bottom: var(--space-3);
		border-bottom: 2px solid var(--border-strong);
	}

	.kicker {
		display: block;
		font-family: var(--font-mono);
		font-size: 0.7rem;
		font-weight: 600;
		letter-spacing: 0.12em;
		color: var(--red-text);
		margin-bottom: 4px;
	}

	.title {
		margin: 0;
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 36;
		font-size: clamp(1.45rem, 4vw, 1.9rem);
		font-weight: 700;
		color: var(--ink);
		line-height: 1.2;
	}

	.dossier-sheet,
	.form-sheet,
	.status-sheet {
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
		padding: var(--space-5);
	}

	.dossier-sheet {
		border-top: 3px solid var(--manila-edge);
	}

	.section-heading {
		margin: 0 0 var(--space-3);
		font-family: var(--font-mono);
		font-size: 0.74rem;
		font-weight: 700;
		letter-spacing: 0.1em;
		text-transform: uppercase;
		color: var(--ink-muted);
	}

	.empty-note {
		margin: 0;
		padding: var(--space-3) var(--space-4);
		border-left: 3px solid var(--manila-edge);
		background: color-mix(in srgb, var(--manila) 35%, var(--paper));
		font-family: var(--font-body);
		font-size: 1.02rem;
		line-height: 1.6;
		color: var(--ink);
	}

	.table-list {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: var(--space-2);
	}

	.table-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-2) var(--space-4);
		padding: var(--space-3) var(--space-4);
		background: var(--paper);
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		text-decoration: none;
		color: var(--ink);
		transition:
			border-color 140ms ease,
			background-color 140ms ease;
	}

	.table-row:hover {
		border-color: var(--blue);
		background: var(--paper-recessed);
	}

	.row-main {
		display: inline-flex;
		align-items: center;
		flex-wrap: wrap;
		gap: var(--space-2);
		min-width: 0;
	}

	.row-name {
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 24;
		font-size: 1.12rem;
		font-weight: 700;
		color: var(--ink);
		word-break: break-word;
	}

	.owner-stamp {
		display: inline-block;
		padding: 1px 6px;
		border: 1.5px solid var(--red);
		border-radius: var(--radius);
		background: var(--red-wash);
		font-family: var(--font-mono);
		font-size: 0.64rem;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--red-text);
		transform: rotate(-1.5deg);
	}

	.row-meta {
		display: inline-flex;
		align-items: center;
		gap: var(--space-2);
		font-family: var(--font-mono);
		font-size: 0.78rem;
		color: var(--ink-muted);
		font-variant-numeric: tabular-nums;
	}

	.row-code {
		letter-spacing: 0.06em;
		color: var(--ink-subtle);
	}

	.row-sep {
		opacity: 0.5;
	}

	.row-count {
		font-weight: 600;
		color: var(--ink);
	}

	.row-arrow {
		color: var(--blue);
		font-weight: 700;
	}

	.forms-grid {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: var(--space-5);
	}

	.dossier-form {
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

	.code-input {
		letter-spacing: 0.14em;
		text-transform: uppercase;
		font-weight: 600;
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

	.live-region {
		min-height: 0;
	}

	.error-banner {
		margin: 0 0 var(--space-3);
		padding: var(--space-2) var(--space-3);
		border: 1px solid var(--red);
		border-left: 3px solid var(--red);
		border-radius: var(--radius);
		background: var(--red-wash);
		font-family: var(--font-mono);
		font-size: 0.78rem;
		color: var(--ink);
	}

	.primary-btn {
		padding: 10px 16px;
		border: 2px solid var(--red);
		border-radius: var(--radius);
		background: var(--red);
		color: #fffaf5;
		font-family: var(--font-mono);
		font-size: 0.8rem;
		font-weight: 600;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		cursor: pointer;
	}

	.primary-btn:hover:not(:disabled) {
		background: #a92520;
		border-color: #a92520;
	}

	.secondary-btn {
		padding: 10px 16px;
		border: 1.5px solid var(--blue);
		border-radius: var(--radius);
		background: color-mix(in srgb, var(--blue) 10%, var(--paper));
		color: var(--blue);
		font-family: var(--font-mono);
		font-size: 0.8rem;
		font-weight: 600;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		cursor: pointer;
	}

	.secondary-btn:hover:not(:disabled) {
		background: var(--blue);
		color: var(--on-blue);
	}

	.primary-btn:disabled,
	.secondary-btn:disabled {
		opacity: 0.55;
		cursor: not-allowed;
	}

	.status-title {
		margin: 0 0 var(--space-2);
		font-family: var(--font-display);
		font-size: 1.3rem;
	}

	.status-body {
		margin: 0 0 var(--space-3);
		color: var(--ink-muted);
	}

	.status-mono {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 0.84rem;
		color: var(--ink-muted);
	}

	.outline-btn {
		padding: 8px 14px;
		border: 1.5px solid var(--border-strong);
		border-radius: var(--radius);
		background: transparent;
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		cursor: pointer;
	}

	@media (max-width: 640px) {
		.desk {
			padding: var(--space-4) var(--space-3) var(--space-7);
		}

		.dossier-sheet,
		.form-sheet,
		.status-sheet {
			padding: var(--space-4);
		}

		.forms-grid {
			grid-template-columns: 1fr;
			gap: var(--space-4);
		}
	}
</style>
