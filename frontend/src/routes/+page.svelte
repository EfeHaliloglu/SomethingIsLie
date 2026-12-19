<script lang="ts">
	import { currentUser } from '#lib/api/auth.svelte.ts';
	import { ApiError } from '#lib/api/client.ts';
	import { ensureIdentity, getSetsList, getToday, seal } from '#lib/api/game.ts';
	import type { Submission, TodaySet } from '#lib/api/types.ts';
	import PolygraphSummary from '#lib/components/PolygraphSummary.svelte';
	import ShareButton from '#lib/components/ShareButton.svelte';
	import TopBar from '#lib/components/TopBar.svelte';
	import WitnessCard from '#lib/components/WitnessCard.svelte';
	import { formatDate, localeState, previousIsoDate, t, type Locale } from '#lib/i18n/index.ts';
	import InkWell from '#lib/instruments/InkWell.svelte';
	import Needle from '#lib/instruments/Needle.svelte';
	import Stamp from '#lib/instruments/Stamp.svelte';
	import { polygraphPref, setGuestPolygraphOptIn } from '#lib/polygraph.svelte.ts';
	import { onMount, untrack } from 'svelte';

	type LoadState = 'loading' | 'ready' | 'not_found' | 'error';

	let loadState = $state<LoadState>('loading');
	let errorMessage = $state<string | null>(null);
	let actionError = $state<string | null>(null);
	let todaySet = $state<TodaySet | null>(null);
	let submission = $state<Submission | null>(null);

	let confidences = $state<number[]>([0, 0, 0, 0, 0]);
	let sealing = $state(false);
	let freshlySealed = $state(false);
	let sealedTraces = $state<number[][]>([[], [], [], [], []]);

	// Dwell tracking (milliseconds per card, non-reactive accumulation for accuracy)
	let dwellMsAcc: number[] = [0, 0, 0, 0, 0];
	let dwellLastCard: number | null = null;
	let dwellLastTick = 0;

	// Active card priority: pouring > keyboard focus > pointer hover > viewport-center card
	let pouringCard = $state<number | null>(null);
	let focusedCard = $state<number | null>(null);
	let hoveredCard = $state<number | null>(null);
	let visibleCenterCard = $state<number | null>(null);

	// Countdown string & yesterday dossier link
	let countdownLabel = $state('');
	let yesterdayHref = $state<string | null>(null);

	// Element references
	let deskEl = $state<HTMLElement | undefined>(undefined);
	let sealedBannerEl = $state<HTMLDivElement | undefined>(undefined);
	let needleRef = $state<{ traces: () => number[][] } | undefined>(undefined);
	const cardWrappers: Array<HTMLDivElement | null> = [null, null, null, null, null];
	let requestSeq = 0;

	const sealed = $derived(submission !== null);
	const remaining = $derived(100 - confidences.reduce((sum, n) => sum + n, 0));
	const activeCard = $derived(pouringCard ?? focusedCard ?? hoveredCard ?? visibleCenterCard);
	const formattedDate = $derived(todaySet ? formatDate(todaySet.date) : '');
	const displayDwellMs = $derived(submission?.dwell_ms ?? null);
	const isGuest = $derived(currentUser.value === null);
	const polygraphEnabled = $derived(
		currentUser.value !== null ? currentUser.value.polygraph_opt_in : polygraphPref.guestOptIn
	);

	function flushDwell(now = performance.now()): void {
		if (
			dwellLastCard !== null &&
			dwellLastTick > 0 &&
			!sealed &&
			typeof document !== 'undefined' &&
			document.visibilityState === 'visible'
		) {
			const delta = Math.max(0, now - dwellLastTick);
			dwellMsAcc[dwellLastCard] += delta;
		}
		dwellLastTick = now;
	}

	$effect(() => {
		const next = sealed ? null : activeCard;
		const now = performance.now();
		flushDwell(now);
		dwellLastCard = next;
		dwellLastTick = now;
	});

	function formatCountdown(revealAtIso: string): string {
		const targetMs = Date.parse(revealAtIso);
		if (Number.isNaN(targetMs)) return '';
		const diffSec = Math.floor((targetMs - Date.now()) / 1000);
		if (diffSec <= 0) return t('today.countdownReady');
		const hours = Math.floor(diffSec / 3600);
		const minutes = Math.floor((diffSec % 3600) / 60);
		const seconds = diffSec % 60;
		const hh = String(hours).padStart(2, '0');
		const mm = String(minutes).padStart(2, '0');
		const ss = String(seconds).padStart(2, '0');
		return t('today.countdown', { time: `${hh}:${mm}:${ss}` });
	}

	async function loadToday(lang: Locale = localeState.locale): Promise<void> {
		const seq = ++requestSeq;
		loadState = 'loading';
		errorMessage = null;
		actionError = null;
		freshlySealed = false;
		sealedTraces = [[], [], [], [], []];
		pouringCard = null;
		focusedCard = null;
		hoveredCard = null;
		yesterdayHref = null;
		try {
			await ensureIdentity();
			if (seq !== requestSeq) return;
			const data = await getToday(lang);
			if (seq !== requestSeq) return;
			todaySet = data;
			submission = data.submission;
			if (data.submission) {
				confidences = data.submission.confidences.slice(0, 5);
				freshlySealed = false;
			} else {
				confidences = [0, 0, 0, 0, 0];
				dwellMsAcc = [0, 0, 0, 0, 0];
			}
			countdownLabel = formatCountdown(data.reveal_at);
			loadState = 'ready';

			// Check if yesterday's revealed dossier exists (date - 1 day)
			const prevDate = previousIsoDate(data.date);
			if (prevDate) {
				void getSetsList(5, 0, lang)
					.then((list) => {
						if (seq !== requestSeq) return;
						const hasYesterday = list.items.some(
							(item) => item.date === prevDate && item.revealed
						);
						yesterdayHref = hasYesterday ? `/dosya/${prevDate}` : null;
					})
					.catch(() => {
						if (seq === requestSeq) {
							yesterdayHref = null;
						}
					});
			} else {
				yesterdayHref = null;
			}
		} catch (err) {
			if (seq !== requestSeq) return;
			if (err instanceof ApiError && err.status === 404) {
				loadState = 'not_found';
				return;
			}
			loadState = 'error';
			errorMessage = err instanceof ApiError ? err.detail : t('today.errorGeneric');
		}
	}

	function adjustCard(index: number, delta: number): void {
		if (sealed || index < 0 || index >= 5) return;
		const current = confidences[index];
		let nextVal: number;
		if (delta > 0) {
			const add = Math.min(delta, remaining);
			nextVal = current + add;
		} else {
			const sub = Math.min(-delta, current);
			nextVal = current - sub;
		}
		if (nextVal === current) return;
		const updated = confidences.slice();
		updated[index] = nextVal;
		confidences = updated;
	}

	function clearCard(index: number): void {
		if (sealed || index < 0 || index >= 5) return;
		if (confidences[index] === 0) return;
		const updated = confidences.slice();
		updated[index] = 0;
		confidences = updated;
	}

	function fillRemainingToCard(index: number): void {
		if (sealed || index < 0 || index >= 5 || remaining <= 0) return;
		const updated = confidences.slice();
		updated[index] = updated[index] + remaining;
		confidences = updated;
	}

	async function handleSeal(): Promise<void> {
		if (sealed || sealing || remaining !== 0) return;
		sealing = true;
		actionError = null;

		flushDwell();
		const dwellSnapshot = polygraphEnabled
			? dwellMsAcc.map((ms) => Math.round(ms))
			: undefined;
		const traceSnapshot = needleRef ? needleRef.traces() : [[], [], [], [], []];

		const lang = localeState.locale;
		try {
			const result = await seal(confidences, dwellSnapshot, lang);
			if (localeState.locale !== lang) return;
			submission = result;
			confidences = result.confidences.slice(0, 5);
			sealedTraces = traceSnapshot;
			freshlySealed = true;

			// Bring the stamp and polygraph summary cleanly into view
			requestAnimationFrame(() => {
				if (!sealedBannerEl) return;
				const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
				sealedBannerEl.scrollIntoView({
					behavior: reduced ? 'auto' : 'smooth',
					block: 'start'
				});
			});
		} catch (err) {
			if (err instanceof ApiError && err.status === 409) {
				actionError = t('today.errorAlreadySealed');
				await loadToday();
			} else {
				actionError = err instanceof ApiError ? err.detail : t('today.errorSeal');
			}
		} finally {
			sealing = false;
		}
	}

	function registerCardWrapper(node: HTMLDivElement, index: number) {
		cardWrappers[index] = node;
		return {
			destroy() {
				if (cardWrappers[index] === node) {
					cardWrappers[index] = null;
				}
			}
		};
	}

	$effect(() => {
		const lang = localeState.locale;
		untrack(() => {
			void loadToday(lang);
		});
	});

	onMount(() => {
		const onVisibility = () => {
			if (document.visibilityState === 'hidden') {
				flushDwell();
			} else {
				dwellLastTick = performance.now();
			}
		};
		document.addEventListener('visibilitychange', onVisibility);

		const countdownTimer = setInterval(() => {
			if (todaySet) {
				countdownLabel = formatCountdown(todaySet.reveal_at);
			}
		}, 1000);

		return () => {
			document.removeEventListener('visibilitychange', onVisibility);
			clearInterval(countdownTimer);
		};
	});

	// Observe which card is closest to viewport vertical center (for touch / scroll reading)
	$effect(() => {
		if (loadState !== 'ready' || !todaySet) return;
		const ratios = [0, 0, 0, 0, 0];

		function pickCenterCard(): void {
			const viewportMid = window.innerHeight / 2;
			let bestIndex: number | null = null;
			let bestDist = Infinity;
			for (let i = 0; i < cardWrappers.length; i++) {
				const el = cardWrappers[i];
				if (!el || ratios[i] <= 0) continue;
				const rect = el.getBoundingClientRect();
				const center = rect.top + rect.height / 2;
				const dist = Math.abs(center - viewportMid);
				if (dist < bestDist) {
					bestDist = dist;
					bestIndex = i;
				}
			}
			visibleCenterCard = bestIndex;
		}

		const io = new IntersectionObserver(
			(entries) => {
				for (const entry of entries) {
					const idx = cardWrappers.indexOf(entry.target as HTMLDivElement);
					if (idx !== -1) {
						ratios[idx] = entry.isIntersecting ? entry.intersectionRatio : 0;
					}
				}
				pickCenterCard();
			},
			{ threshold: [0, 0.25, 0.5, 0.75, 1] }
		);

		for (const el of cardWrappers) {
			if (el) io.observe(el);
		}
		window.addEventListener('scroll', pickCenterCard, { passive: true });
		pickCenterCard();

		return () => {
			io.disconnect();
			window.removeEventListener('scroll', pickCenterCard);
		};
	});
</script>

<div class="page-shell">
	<TopBar
		setNumber={todaySet?.number ?? null}
		setDate={todaySet?.date ?? null}
		navLink={yesterdayHref ? { href: yesterdayHref, label: t('nav.yesterdayFile') } : null}
	/>

	<Needle bind:this={needleRef} {activeCard} {sealed} />

	<main class="desk" bind:this={deskEl}>
		{#if loadState === 'loading'}
			<div class="status-sheet" role="status" aria-live="polite">
				<p class="status-mono">{t('today.loading')}</p>
			</div>
		{:else if loadState === 'not_found'}
			<section class="status-sheet">
				<h1 class="status-title">{t('today.notReadyTitle')}</h1>
				<p class="status-body">{t('today.notReadyBody')}</p>
			</section>
		{:else if loadState === 'error'}
			<section class="status-sheet" role="alert">
				<h1 class="status-title">{t('today.errorGeneric')}</h1>
				{#if errorMessage}
					<p class="status-body">{errorMessage}</p>
				{/if}
				<button type="button" class="retry-btn" onclick={() => void loadToday()}>
					{t('today.retry')}
				</button>
			</section>
		{:else if todaySet}
			<div class="prompt-row">
				<h1 class="prompt">{t('today.prompt')}</h1>
				<div class="prompt-meta">
					{#if countdownLabel}
						<span class="countdown" aria-live="off">{countdownLabel}</span>
					{/if}
					{#if yesterdayHref}
						<a class="yesterday-link" href={yesterdayHref}>{t('nav.yesterdayFile')} →</a>
					{/if}
				</div>
			</div>

			{#if actionError}
				<div class="error-banner" role="alert">{actionError}</div>
			{/if}

			{#if sealed && submission}
				<div class="sealed-section" bind:this={sealedBannerEl}>
					<Stamp
						dateLabel={formattedDate}
						animate={freshlySealed}
						shakeTarget={deskEl ?? null}
					/>
					<div class="sealed-actions">
						<ShareButton
							setNumber={todaySet.number}
							setDate={todaySet.date}
							submissionId={submission.id}
							revealed={false}
						/>
					</div>
					<PolygraphSummary dwellMs={displayDwellMs} />
				</div>
			{/if}

			{#if !sealed && isGuest}
				<div class="polygraph-pref-row">
					{#if !polygraphEnabled}
						<span class="polygraph-pref-note">{t('today.polygraphDisabledNote')}</span>
					{/if}
					<button
						type="button"
						class="polygraph-pref-link"
						onclick={() => setGuestPolygraphOptIn(!polygraphPref.guestOptIn)}
					>
						{polygraphEnabled ? t('today.polygraphOptOut') : t('today.polygraphOptIn')}
					</button>
				</div>
			{/if}

			<ol class="cards-stack">
				{#each todaySet.cards as card, idx (`${todaySet.lang}:${todaySet.date}:${card.position}`)}
					<li class="card-slot">
						<div use:registerCardWrapper={idx}>
							<WitnessCard
								{card}
								confidence={confidences[idx] ?? 0}
								{remaining}
								{sealed}
								active={activeCard === idx}
								dwellMs={displayDwellMs ? (displayDwellMs[idx] ?? null) : null}
								trace={sealedTraces[idx] ?? []}
								onDelta={(delta) => adjustCard(idx, delta)}
								onClear={() => clearCard(idx)}
								onFillRemaining={() => fillRemainingToCard(idx)}
								onHoverChange={(hovered) => {
									if (hovered) hoveredCard = idx;
									else if (hoveredCard === idx) hoveredCard = null;
								}}
								onFocusChange={(focused) => {
									if (focused) focusedCard = idx;
									else if (focusedCard === idx) focusedCard = null;
								}}
								onPouringChange={(pouring) => {
									if (pouring) pouringCard = idx;
									else if (pouringCard === idx) pouringCard = null;
								}}
							/>
						</div>
					</li>
				{/each}
			</ol>
		{/if}
	</main>

	{#if loadState === 'ready' && todaySet}
		<InkWell {remaining} {sealed} {sealing} onSeal={() => void handleSeal()} />
	{/if}
</div>

<style>
	.page-shell {
		min-height: 100dvh;
		display: flex;
		flex-direction: column;
		overflow-x: clip;
	}

	.desk {
		flex: 1;
		width: 100%;
		max-width: 42rem;
		margin: 0 auto;
		padding: var(--space-5) var(--space-4) var(--space-8);
	}

	.prompt-row {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-2) var(--space-4);
		margin-bottom: var(--space-5);
		padding-bottom: var(--space-2);
		border-bottom: 1px solid var(--border-hairline);
	}

	.prompt {
		margin: 0;
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 36;
		font-size: clamp(1.35rem, 4vw, 1.75rem);
		font-weight: 600;
		letter-spacing: -0.015em;
		color: var(--ink);
		line-height: 1.2;
	}

	.prompt-meta {
		display: flex;
		align-items: baseline;
		flex-wrap: wrap;
		gap: var(--space-2) var(--space-3);
	}

	.countdown {
		font-family: var(--font-mono);
		font-size: 0.78rem;
		font-weight: 500;
		font-variant-numeric: tabular-nums;
		letter-spacing: 0.08em;
		color: var(--red-text);
		white-space: nowrap;
	}

	.yesterday-link {
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		letter-spacing: 0.04em;
		color: var(--blue);
		text-decoration: underline;
		text-underline-offset: 3px;
		white-space: nowrap;
	}

	.yesterday-link:hover {
		color: var(--ink);
	}

	.error-banner {
		margin-bottom: var(--space-4);
		padding: var(--space-3) var(--space-4);
		border: 1px solid var(--red);
		border-left: 3px solid var(--red);
		border-radius: var(--radius);
		background: var(--red-wash);
		font-family: var(--font-mono);
		font-size: 0.82rem;
		color: var(--ink);
	}

	.sealed-section {
		display: flex;
		flex-direction: column;
		gap: var(--space-4);
		margin-bottom: var(--space-6);
		scroll-margin-top: 88px;
	}

	.sealed-actions {
		display: flex;
		justify-content: center;
	}

	.polygraph-pref-row {
		display: flex;
		align-items: center;
		justify-content: flex-end;
		flex-wrap: wrap;
		gap: var(--space-2);
		margin: calc(-1 * var(--space-3)) 0 var(--space-4);
	}

	.polygraph-pref-note {
		font-family: var(--font-mono);
		font-size: 0.7rem;
		color: var(--ink-subtle);
	}

	.polygraph-pref-link {
		background: none;
		border: none;
		padding: 2px 0;
		font-family: var(--font-mono);
		font-size: 0.7rem;
		color: var(--ink-muted);
		text-decoration: underline;
		text-underline-offset: 3px;
		cursor: pointer;
	}

	.polygraph-pref-link:hover {
		color: var(--ink);
	}

	.cards-stack {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: var(--space-6);
	}

	.card-slot {
		padding: 0 2px;
	}

	.status-sheet {
		margin-top: var(--space-7);
		padding: var(--space-6) var(--space-5);
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
	}

	.status-title {
		margin: 0 0 var(--space-2);
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 28;
		font-size: 1.4rem;
		font-weight: 600;
		color: var(--ink);
	}

	.status-body {
		margin: 0;
		font-family: var(--font-body);
		font-size: 1.05rem;
		color: var(--ink-muted);
	}

	.status-mono {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 0.86rem;
		letter-spacing: 0.06em;
		color: var(--ink-muted);
	}

	.retry-btn {
		margin-top: var(--space-4);
		padding: 8px 16px;
		border: 1.5px solid var(--ink);
		border-radius: var(--radius);
		background: transparent;
		font-family: var(--font-mono);
		font-size: 0.8rem;
		font-weight: 600;
		letter-spacing: 0.06em;
		cursor: pointer;
	}

	.retry-btn:hover {
		background: var(--paper-recessed);
	}

	@media (max-width: 480px) {
		.desk {
			padding: var(--space-4) var(--space-3) var(--space-7);
		}

		.cards-stack {
			gap: var(--space-5);
		}
	}
</style>
