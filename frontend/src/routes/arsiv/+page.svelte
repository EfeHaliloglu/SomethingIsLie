<script lang="ts">
	import { ApiError } from '#lib/api/client.ts';
	import { ensureIdentity, getSetsList } from '#lib/api/game.ts';
	import type { ArchiveSetItem } from '#lib/api/types.ts';
	import TopBar from '#lib/components/TopBar.svelte';
	import {
		formatDate,
		formatMonthYear,
		getWeekdayShortLabels,
		localeState,
		t,
		type Locale
	} from '#lib/i18n/index.ts';
	import { untrack } from 'svelte';

	type LoadState = 'loading' | 'ready' | 'error';

	let loadState = $state<LoadState>('loading');
	let errorMessage = $state<string | null>(null);
	let items = $state<ArchiveSetItem[]>([]);
	let requestSeq = 0;

	const now = new Date();
	let viewYear = $state(now.getFullYear());
	let viewMonth = $state(now.getMonth()); // 0-indexed (0..11)

	const itemByDate = $derived.by(() => {
		const map = new Map<string, ArchiveSetItem>();
		for (const item of items) {
			map.set(item.date, item);
		}
		return map;
	});

	interface CalendarCell {
		key: string;
		day: number | null;
		isoDate: string | null;
		item: ArchiveSetItem | null;
	}

	const calendarCells = $derived.by<CalendarCell[]>(() => {
		const firstOfMonth = new Date(Date.UTC(viewYear, viewMonth, 1));
		// Convert JS Sunday=0..Saturday=6 into Monday=0..Sunday=6
		const startOffset = (firstOfMonth.getUTCDay() + 6) % 7;
		const daysInMonth = new Date(Date.UTC(viewYear, viewMonth + 1, 0)).getUTCDate();

		const cells: CalendarCell[] = [];
		for (let i = 0; i < startOffset; i++) {
			cells.push({ key: `pad-start-${i}`, day: null, isoDate: null, item: null });
		}

		const yyyy = String(viewYear);
		const mm = String(viewMonth + 1).padStart(2, '0');
		for (let day = 1; day <= daysInMonth; day++) {
			const dd = String(day).padStart(2, '0');
			const isoDate = `${yyyy}-${mm}-${dd}`;
			cells.push({
				key: isoDate,
				day,
				isoDate,
				item: itemByDate.get(isoDate) ?? null
			});
		}

		const trailing = (7 - (cells.length % 7)) % 7;
		for (let i = 0; i < trailing; i++) {
			cells.push({ key: `pad-end-${i}`, day: null, isoDate: null, item: null });
		}

		return cells;
	});

	const monthLabel = $derived(formatMonthYear(viewYear, viewMonth));
	const weekdays = $derived(getWeekdayShortLabels());

	function shiftMonth(delta: number): void {
		const next = new Date(Date.UTC(viewYear, viewMonth + delta, 1));
		viewYear = next.getUTCFullYear();
		viewMonth = next.getUTCMonth();
	}

	function itemHref(item: ArchiveSetItem): string {
		return item.revealed ? `/dosya/${item.date}` : '/';
	}

	async function loadArchive(lang: Locale = localeState.locale): Promise<void> {
		const seq = ++requestSeq;
		loadState = 'loading';
		errorMessage = null;
		try {
			try {
				await ensureIdentity();
			} catch {
				// Archive is publicly readable even if guest bootstrap fails
			}
			if (seq !== requestSeq) return;

			const pageSize = 100;
			const first = await getSetsList(pageSize, 0, lang);
			if (seq !== requestSeq) return;
			const all: ArchiveSetItem[] = [...first.items];

			// Fetch remaining pages if archive grows past 100 items
			for (let offset = all.length; offset < first.total && offset < 400; offset += pageSize) {
				const more = await getSetsList(pageSize, offset, lang);
				if (seq !== requestSeq) return;
				if (more.items.length === 0) break;
				all.push(...more.items);
			}

			items = all;
			if (all.length > 0) {
				const match = /^(\d{4})-(\d{2})-\d{2}$/.exec(all[0].date);
				if (match) {
					viewYear = Number(match[1]);
					viewMonth = Number(match[2]) - 1;
				}
			}
			loadState = 'ready';
		} catch (err) {
			if (seq !== requestSeq) return;
			loadState = 'error';
			errorMessage = err instanceof ApiError ? err.detail : t('archive.errorLoad');
		}
	}

	$effect(() => {
		const lang = localeState.locale;
		untrack(() => {
			void loadArchive(lang);
		});
	});
</script>

<svelte:head>
	<title>{t('archive.pageTitle', { app: t('app.name') })}</title>
</svelte:head>

<div class="page-shell">
	<TopBar />

	<main class="desk">
		<header class="archive-head">
			<span class="kicker">{t('archive.kicker')}</span>
			<h1 class="title">{t('archive.heading')}</h1>
			<p class="subtitle">{t('archive.subtitle')}</p>
		</header>

		{#if loadState === 'loading'}
			<div class="status-sheet" role="status" aria-live="polite">
				<p class="status-mono">{t('archive.loading')}</p>
			</div>
		{:else if loadState === 'error'}
			<section class="status-sheet" role="alert">
				<h2 class="status-title">{t('archive.errorLoad')}</h2>
				{#if errorMessage}
					<p class="status-body">{errorMessage}</p>
				{/if}
				<button type="button" class="outline-btn" onclick={() => void loadArchive()}>
					{t('today.retry')}
				</button>
			</section>
		{:else if items.length === 0}
			<section class="status-sheet">
				<p class="status-body">{t('archive.empty')}</p>
			</section>
		{:else}
			<!-- Calendar month grid (Monday first) -->
			<section class="calendar-sheet" aria-label={monthLabel}>
				<div class="cal-toolbar">
					<button
						type="button"
						class="cal-nav-btn"
						aria-label={t('archive.prevMonth')}
						onclick={() => shiftMonth(-1)}
					>
						←
					</button>
					<h2 class="cal-month">{monthLabel}</h2>
					<button
						type="button"
						class="cal-nav-btn"
						aria-label={t('archive.nextMonth')}
						onclick={() => shiftMonth(1)}
					>
						→
					</button>
				</div>

				<div class="cal-weekdays" aria-hidden="true">
					{#each weekdays as dayName (dayName)}
						<span class="weekday-cell">{dayName}</span>
					{/each}
				</div>

				<div class="cal-grid">
					{#each calendarCells as cell (cell.key)}
						{#if cell.day === null}
							<div class="cal-cell empty" aria-hidden="true"></div>
						{:else if cell.item}
							{@const item = cell.item}
							<a
								class="cal-cell has-set"
								class:is-today={!item.revealed}
								class:is-played={item.revealed && item.played}
								class:is-unplayed={item.revealed && !item.played}
								href={itemHref(item)}
								aria-label={item.revealed
									? item.played && item.score !== null
										? t('archive.cardAriaRevealedScored', {
												number: item.number,
												date: formatDate(item.date),
												score: Math.round(item.score)
											})
										: t('archive.cardAriaRevealedUnplayed', {
												number: item.number,
												date: formatDate(item.date),
												status: item.played ? t('archive.playedLabel') : t('archive.unplayedLabel')
											})
									: t('archive.cardAriaToday', {
											number: item.number,
											date: formatDate(item.date),
											tag: t('archive.todayTag')
										})}
							>
								<span class="cal-day-num">{cell.day}</span>
								<span class="cal-status">
									{#if !item.revealed}
										<span class="badge-today">{t('archive.todayTag')}</span>
									{:else if item.played && item.score !== null}
										<span class="badge-score">{Math.round(item.score)}</span>
									{:else if item.played}
										<span class="badge-score">✓</span>
									{:else}
										<span class="badge-ring" aria-hidden="true"></span>
									{/if}
								</span>
							</a>
						{:else}
							<div class="cal-cell inactive">
								<span class="cal-day-num">{cell.day}</span>
							</div>
						{/if}
					{/each}
				</div>

				<div class="cal-legend" aria-hidden="true">
					<span class="legend-item">
						<span class="legend-dot score-dot"></span>
						{t('archive.legendScored')}
					</span>
					<span class="legend-item">
						<span class="legend-dot ring-dot"></span>
						{t('archive.legendUnplayed')}
					</span>
					<span class="legend-item">
						<span class="legend-dot today-dot"></span>
						{t('archive.legendToday')}
					</span>
				</div>
			</section>

			<!-- Chronological list (newest -> oldest) -->
			<section class="list-sheet" aria-labelledby="archive-list-heading">
				<h2 id="archive-list-heading" class="list-heading">{t('archive.listHeading')}</h2>

				<ul class="archive-list">
					{#each items as item (item.date)}
						<li>
							<a class="list-row" href={itemHref(item)}>
								<span class="row-num">#{item.number}</span>
								<span class="row-date">{formatDate(item.date)}</span>
								<span class="row-status">
									{#if !item.revealed}
										<span class="pill-today">{t('archive.todayTag')}</span>
									{:else if item.played && item.score !== null}
										<span class="pill-score">
											{t('archive.scoreShort', { score: Math.round(item.score) })}
										</span>
									{:else if item.played}
										<span class="pill-score">{t('archive.playedLabel')}</span>
									{:else}
										<span class="pill-unplayed">
											<span class="inline-ring" aria-hidden="true"></span>
											{t('archive.unplayedLabel')}
										</span>
									{/if}
								</span>
							</a>
						</li>
					{/each}
				</ul>
			</section>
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
		max-width: 44rem;
		margin: 0 auto;
		padding: var(--space-5) var(--space-4) var(--space-8);
		display: flex;
		flex-direction: column;
		gap: var(--space-5);
	}

	.archive-head {
		padding-bottom: var(--space-3);
		border-bottom: 1px solid var(--border-strong);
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
		font-size: clamp(1.4rem, 4vw, 1.85rem);
		font-weight: 700;
		color: var(--ink);
		line-height: 1.2;
	}

	.subtitle {
		margin: var(--space-2) 0 0;
		font-family: var(--font-body);
		font-size: 1rem;
		color: var(--ink-muted);
	}

	.calendar-sheet,
	.list-sheet {
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
		padding: var(--space-5);
	}

	.cal-toolbar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: var(--space-4);
	}

	.cal-month {
		margin: 0;
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 28;
		font-size: 1.25rem;
		font-weight: 700;
		color: var(--ink);
	}

	.cal-nav-btn {
		width: 34px;
		height: 34px;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		background: var(--paper);
		font-family: var(--font-mono);
		font-size: 0.95rem;
		color: var(--ink);
		cursor: pointer;
	}

	.cal-nav-btn:hover {
		background: var(--paper-recessed);
		border-color: var(--ink);
	}

	.cal-weekdays {
		display: grid;
		grid-template-columns: repeat(7, 1fr);
		gap: 4px;
		margin-bottom: 6px;
	}

	.weekday-cell {
		text-align: center;
		font-family: var(--font-mono);
		font-size: 0.68rem;
		font-weight: 600;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--ink-muted);
		padding: 4px 0;
	}

	.cal-grid {
		display: grid;
		grid-template-columns: repeat(7, 1fr);
		gap: 4px;
	}

	.cal-cell {
		min-height: 56px;
		padding: 6px 4px;
		border-radius: var(--radius);
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: space-between;
		text-decoration: none;
		color: var(--ink);
		min-width: 0;
	}

	.cal-cell.empty {
		background: transparent;
	}

	.cal-cell.inactive {
		background: color-mix(in srgb, var(--paper) 55%, transparent);
		border: 1px solid transparent;
		color: var(--ink-subtle);
		opacity: 0.55;
	}

	.cal-cell.has-set {
		background: var(--paper);
		border: 1px solid var(--border-strong);
		transition:
			border-color 120ms ease,
			background-color 120ms ease;
	}

	.cal-cell.has-set:hover {
		border-color: var(--blue);
		background: var(--paper-recessed);
	}

	.cal-cell.is-today {
		border-color: var(--red);
		background: var(--red-wash);
	}

	.cal-cell.is-played {
		border-color: var(--blue);
		background: color-mix(in srgb, var(--blue) 8%, var(--paper));
	}

	.cal-day-num {
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		font-variant-numeric: tabular-nums;
	}

	.cal-status {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		min-height: 18px;
	}

	.badge-today {
		font-family: var(--font-mono);
		font-size: 0.62rem;
		font-weight: 700;
		letter-spacing: 0.03em;
		color: var(--red-text);
		text-transform: lowercase;
	}

	.badge-score {
		font-family: var(--font-mono);
		font-size: 0.78rem;
		font-weight: 700;
		font-variant-numeric: tabular-nums;
		color: var(--blue);
	}

	.badge-ring {
		width: 11px;
		height: 11px;
		border-radius: 50%;
		border: 1.8px solid var(--ink-muted);
		display: inline-block;
	}

	.cal-legend {
		margin-top: var(--space-4);
		padding-top: var(--space-3);
		border-top: 1px dashed var(--border-hairline);
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-2) var(--space-4);
		font-family: var(--font-mono);
		font-size: 0.7rem;
		color: var(--ink-muted);
	}

	.legend-item {
		display: inline-flex;
		align-items: center;
		gap: 6px;
	}

	.legend-dot {
		width: 10px;
		height: 10px;
		border-radius: 50%;
		display: inline-block;
	}

	.score-dot {
		background: var(--blue);
	}

	.ring-dot {
		border: 1.8px solid var(--ink-muted);
	}

	.today-dot {
		background: var(--red);
	}

	/* List section */
	.list-heading {
		margin: 0 0 var(--space-3);
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 700;
		letter-spacing: 0.1em;
		text-transform: uppercase;
		color: var(--ink-muted);
	}

	.archive-list {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: 6px;
	}

	.list-row {
		display: grid;
		grid-template-columns: 3.4rem 1fr auto;
		align-items: center;
		gap: var(--space-2);
		padding: 10px 12px;
		background: var(--paper);
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		text-decoration: none;
		color: var(--ink);
		font-family: var(--font-mono);
		font-size: 0.82rem;
	}

	.list-row:hover {
		border-color: var(--blue);
		background: var(--paper-recessed);
	}

	.row-num {
		font-weight: 700;
		color: var(--ink);
	}

	.row-date {
		color: var(--ink-muted);
		font-variant-numeric: tabular-nums;
	}

	.pill-today {
		font-size: 0.72rem;
		font-weight: 700;
		color: var(--red-text);
		padding: 2px 8px;
		border: 1px solid var(--red);
		border-radius: var(--radius);
		background: var(--red-wash);
	}

	.pill-score {
		font-size: 0.76rem;
		font-weight: 700;
		color: var(--blue);
		font-variant-numeric: tabular-nums;
	}

	.pill-unplayed {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		font-size: 0.74rem;
		color: var(--ink-muted);
	}

	.inline-ring {
		width: 9px;
		height: 9px;
		border-radius: 50%;
		border: 1.6px solid var(--ink-muted);
		display: inline-block;
	}

	.status-sheet {
		padding: var(--space-6) var(--space-5);
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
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

	@media (max-width: 520px) {
		.desk {
			padding: var(--space-4) var(--space-3) var(--space-7);
		}

		.calendar-sheet,
		.list-sheet {
			padding: var(--space-4) var(--space-3);
		}

		.cal-cell {
			min-height: 48px;
			padding: 4px 2px;
		}

		.badge-today {
			font-size: 0.56rem;
		}
	}
</style>
