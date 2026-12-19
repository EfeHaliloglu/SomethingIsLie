<script lang="ts">
	import { goto } from '$app/navigation';
	import { currentUser, fetchMeStats } from '#lib/api/auth.svelte.ts';
	import { ApiError } from '#lib/api/client.ts';
	import { ensureIdentity, getSetByDate, getToday } from '#lib/api/game.ts';
	import type { Card, RevealedSet, TodaySet } from '#lib/api/types.ts';
	import RevealCard from '#lib/components/RevealCard.svelte';
	import ShareButton from '#lib/components/ShareButton.svelte';
	import TopBar from '#lib/components/TopBar.svelte';
	import WitnessCard from '#lib/components/WitnessCard.svelte';
	import { brierScore, isFooled } from '#lib/game/scoring.ts';
	import {
		formatDate,
		formatPercent,
		formatPercentPhrase,
		localeState,
		t,
		type Locale
	} from '#lib/i18n/index.ts';
	import FooledGauge from '#lib/instruments/FooledGauge.svelte';
	import InkWell from '#lib/instruments/InkWell.svelte';
	import { playStamp } from '#lib/sound.svelte.ts';
	import gsap from 'gsap';
	import { onDestroy, onMount, tick, untrack } from 'svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	type LoadState = 'loading' | 'revealed' | 'unrevealed' | 'not_found' | 'error';

	let loadState = $state<LoadState>('loading');
	let errorMessage = $state<string | null>(null);
	let revealedSet = $state<RevealedSet | null>(null);
	let unrevealedSet = $state<TodaySet | null>(null);
	let countdownLabel = $state('');
	let userCalibrationGrade = $state<string | null>(null);

	// Client-only archive practice mode (zero server writes)
	interface PracticeResult {
		confidences: number[];
		score: number;
		fooled: boolean;
	}
	let practiceMode = $state(false);
	let practiceConfidences = $state<number[]>([0, 0, 0, 0, 0]);
	let practiceResult = $state<PracticeResult | null>(null);
	let practiceActiveCard = $state<number | null>(null);
	const practiceRemaining = $derived(
		100 - practiceConfidences.reduce((sum, n) => sum + n, 0)
	);
	const practiceCards = $derived<Card[]>(
		revealedSet
			? revealedSet.cards.map((c) => ({
					position: c.position,
					text: c.text,
					category: c.category
				}))
			: []
	);

	// Animation timeline state
	let tearProgress = $state(1);
	let gaugeProgress = $state(1);
	let animationDone = $state(true);
	let liveAnnouncement = $state('');

	let deskEl = $state<HTMLElement | undefined>(undefined);
	let envelopeEl = $state<HTMLDivElement | undefined>(undefined);
	let timeline: gsap.core.Timeline | null = null;
	let countdownTimer: ReturnType<typeof setInterval> | null = null;
	let lieStampSoundPlayed = false;
	let requestSeq = 0;

	const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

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

	const playerSummary = $derived.by(() => {
		const set = revealedSet;
		if (!set) return null;

		if (set.submission) {
			const sub = set.submission;
			const lieIdx = set.lie_position - 1;
			const lieConf = sub.confidences[lieIdx] ?? 0;
			const maxConf = Math.max(...sub.confidences);
			// Rule: fooled if confidence on lie < max confidence; tie = not fooled
			const fooled = lieConf < maxConf;
			const scoreRounded = sub.score !== null ? Math.round(sub.score) : null;

			let polygraphPeak: { position: number; hit: boolean } | null = null;
			if (sub.dwell_ms && sub.dwell_ms.length === 5) {
				const maxDwell = Math.max(...sub.dwell_ms);
				if (maxDwell > 0) {
					const peakPosition = sub.dwell_ms.indexOf(maxDwell) + 1;
					polygraphPeak = {
						position: peakPosition,
						hit: peakPosition === set.lie_position
					};
				}
			}

			return {
				scoreRounded,
				fooled,
				confidences: sub.confidences,
				polygraphPeak,
				isPractice: false
			};
		}

		if (practiceResult) {
			return {
				scoreRounded: Math.round(practiceResult.score),
				fooled: practiceResult.fooled,
				confidences: practiceResult.confidences,
				polygraphPeak: null,
				isPractice: true
			};
		}

		return null;
	});

	function startPractice(): void {
		if (!revealedSet || revealedSet.submission) return;
		killTimeline();
		practiceConfidences = [0, 0, 0, 0, 0];
		practiceActiveCard = null;
		practiceMode = true;
		if (typeof window !== 'undefined') {
			window.scrollTo({ top: 0, behavior: 'auto' });
		}
	}

	function cancelPractice(): void {
		practiceMode = false;
		practiceActiveCard = null;
	}

	function adjustPracticeCard(index: number, delta: number): void {
		if (!practiceMode || index < 0 || index >= 5) return;
		const current = practiceConfidences[index];
		let nextVal: number;
		if (delta > 0) {
			nextVal = current + Math.min(delta, practiceRemaining);
		} else {
			nextVal = current - Math.min(-delta, current);
		}
		if (nextVal === current) return;
		const updated = practiceConfidences.slice();
		updated[index] = nextVal;
		practiceConfidences = updated;
	}

	function clearPracticeCard(index: number): void {
		if (!practiceMode || index < 0 || index >= 5) return;
		if (practiceConfidences[index] === 0) return;
		const updated = practiceConfidences.slice();
		updated[index] = 0;
		practiceConfidences = updated;
	}

	function fillPracticeRemaining(index: number): void {
		if (!practiceMode || index < 0 || index >= 5 || practiceRemaining <= 0) return;
		const updated = practiceConfidences.slice();
		updated[index] = updated[index] + practiceRemaining;
		practiceConfidences = updated;
	}

	async function sealPractice(): Promise<void> {
		if (!practiceMode || !revealedSet || practiceRemaining !== 0) return;
		const snapshot = practiceConfidences.slice();
		const score = brierScore(snapshot, revealedSet.lie_position);
		const fooled = isFooled(snapshot, revealedSet.lie_position);
		practiceResult = { confidences: snapshot, score, fooled };
		practiceMode = false;
		practiceActiveCard = null;
		await tick();
		if (typeof window !== 'undefined') {
			window.scrollTo({ top: 0, behavior: 'auto' });
		}
		await startRevealSequence(revealedSet);
	}

	function buildLiveAnnouncement(set: RevealedSet): string {
		const stats = set.stats;
		const fooledSummary =
			stats && stats.players > 0 && stats.fooled_rate !== null
				? t('reveal.gaugeFooled', {
						percentAcc: formatPercentPhrase(Math.round(stats.fooled_rate * 100), 'accusative')
					})
				: t('reveal.gaugeNoPlayers');

		let playerPart = '';
		if (set.submission && set.submission.score !== null) {
			const lieConf = set.submission.confidences[set.lie_position - 1] ?? 0;
			const maxConf = Math.max(...set.submission.confidences);
			const verdict = lieConf < maxConf ? t('reveal.verdictFooled') : t('reveal.verdictNotFooled');
			playerPart = t('reveal.livePlayerScore', {
				score: Math.round(set.submission.score),
				verdict
			});
		}

		return t('reveal.liveSummary', {
			number: set.number,
			liePosition: set.lie_position,
			fooledSummary,
			playerSummary: playerPart
		});
	}

	function killTimeline(): void {
		if (timeline) {
			timeline.kill();
			timeline = null;
		}
	}

	function skipAnimation(): void {
		if (timeline) {
			const activeTl = timeline;
			timeline = null;
			activeTl.progress(1, true);
			activeTl.kill();
		}
		if (!lieStampSoundPlayed) {
			lieStampSoundPlayed = true;
			playStamp();
		}
		if (envelopeEl) {
			gsap.set(envelopeEl, { clearProps: 'all' });
			const stamps = envelopeEl.querySelectorAll('[data-stamp-role]');
			gsap.set(stamps, { clearProps: 'all' });
		}
		if (deskEl) {
			gsap.set(deskEl, { clearProps: 'transform' });
		}
		tearProgress = 1;
		gaugeProgress = 1;
		animationDone = true;
		if (revealedSet) {
			liveAnnouncement = buildLiveAnnouncement(revealedSet);
		}
	}

	async function startRevealSequence(set: RevealedSet): Promise<void> {
		killTimeline();
		lieStampSoundPlayed = false;
		const prefersReduced =
			typeof window !== 'undefined' &&
			window.matchMedia('(prefers-reduced-motion: reduce)').matches;

		if (prefersReduced) {
			tearProgress = 1;
			gaugeProgress = 1;
			animationDone = true;
			liveAnnouncement = buildLiveAnnouncement(set);
			lieStampSoundPlayed = true;
			playStamp();
			return;
		}

		// Initialize animated state before awaiting DOM mount
		tearProgress = 0;
		gaugeProgress = 0;
		animationDone = false;
		liveAnnouncement = '';

		await tick();
		if (!envelopeEl) {
			tearProgress = 1;
			gaugeProgress = 1;
			animationDone = true;
			liveAnnouncement = buildLiveAnnouncement(set);
			return;
		}

		const lieStamp = envelopeEl.querySelector<HTMLElement>('[data-stamp-role="lie"]');
		const truthStamps = Array.from(
			envelopeEl.querySelectorAll<HTMLElement>('[data-stamp-role="truth"]')
		);

		const tearProxy = { p: 0 };
		const gaugeProxy = { p: 0 };

		const tl = gsap.timeline({
			onComplete: () => {
				tearProgress = 1;
				gaugeProgress = 1;
				animationDone = true;
				liveAnnouncement = buildLiveAnnouncement(set);
				timeline = null;
			}
		});

		// 1. Dossier emerges from envelope
		tl.fromTo(
			envelopeEl,
			{ y: 24, opacity: 0 },
			{ y: 0, opacity: 1, duration: 0.42, ease: 'power2.out', clearProps: 'transform,opacity' }
		);

		// 2. Red YALAN stamp slams onto the lie card
		if (lieStamp) {
			tl.fromTo(
				lieStamp,
				{ scale: 2.15, y: -44, opacity: 0 },
				{
					scale: 1,
					y: 0,
					opacity: 1,
					duration: 0.28,
					ease: 'power4.in',
					clearProps: 'transform,opacity'
				},
				'+=0.08'
			);
			tl.call(
				() => {
					if (!lieStampSoundPlayed) {
						lieStampSoundPlayed = true;
						playStamp();
					}
				},
				[],
				'>'
			);
			if (deskEl) {
				tl.to(deskEl, { x: -3, y: 5, duration: 0.045, ease: 'none' }, '>')
					.to(deskEl, { x: 2, y: -2, duration: 0.055, ease: 'power1.out' })
					.to(deskEl, {
						x: 0,
						y: 0,
						duration: 0.075,
						ease: 'power2.out',
						clearProps: 'transform'
					});
			}
		}

		// 3. Jagged tear reveals "Gerçeği:" beneath the lie card
		tl.to(
			tearProxy,
			{
				p: 1,
				duration: 0.72,
				ease: 'power2.inOut',
				onUpdate: () => {
					tearProgress = tearProxy.p;
				}
			},
			'+=0.08'
		);

		// 4. Blue DOĞRU seals land on truth cards
		if (truthStamps.length > 0) {
			tl.fromTo(
				truthStamps,
				{ scale: 1.7, opacity: 0 },
				{
					scale: 1,
					opacity: 1,
					duration: 0.22,
					stagger: 0.1,
					ease: 'power3.in',
					clearProps: 'transform,opacity'
				},
				'-=0.15'
			);
		}

		// 5. Fooled rate needle fills up last
		tl.to(
			gaugeProxy,
			{
				p: 1,
				duration: 0.8,
				ease: 'power2.out',
				onUpdate: () => {
					gaugeProgress = gaugeProxy.p;
				}
			},
			'+=0.06'
		);

		timeline = tl;
	}

	async function loadDossier(tarih: string, lang: Locale = localeState.locale): Promise<void> {
		const seq = ++requestSeq;
		killTimeline();
		loadState = 'loading';
		errorMessage = null;
		revealedSet = null;
		unrevealedSet = null;
		practiceMode = false;
		practiceResult = null;
		practiceConfidences = [0, 0, 0, 0, 0];
		userCalibrationGrade = null;
		liveAnnouncement = '';

		if (!ISO_DATE_RE.test(tarih)) {
			loadState = 'not_found';
			return;
		}

		try {
			try {
				await ensureIdentity();
			} catch {
				// Proceed even if guest creation failed; public reveal still loads
			}
			if (seq !== requestSeq) return;

			const detail = await getSetByDate(tarih, lang);
			if (seq !== requestSeq) return;

			if (!detail.revealed) {
				// If this unrevealed set is today's set, redirect to '/'
				try {
					const today = await getToday(lang);
					if (seq !== requestSeq) return;
					if (today.date === detail.date) {
						await goto('/', { replace: true });
						return;
					}
				} catch {
					// If today lookup fails, show unrevealed state
				}
				if (seq !== requestSeq) return;
				unrevealedSet = detail;
				countdownLabel = formatCountdown(detail.reveal_at);
				loadState = 'unrevealed';
				return;
			}

			revealedSet = detail;
			loadState = 'revealed';
			if (detail.submission && currentUser.value) {
				void fetchMeStats()
					.then((s) => {
						if (seq === requestSeq) {
							userCalibrationGrade = s.calibration_grade;
						}
					})
					.catch(() => {
						if (seq === requestSeq) {
							userCalibrationGrade = null;
						}
					});
			}
			await startRevealSequence(detail);
		} catch (err) {
			if (seq !== requestSeq) return;
			if (err instanceof ApiError && err.status === 404) {
				loadState = 'not_found';
				return;
			}
			loadState = 'error';
			errorMessage = err instanceof ApiError ? err.detail : t('reveal.errorGeneric');
		}
	}

	onMount(() => {
		countdownTimer = setInterval(() => {
			if (unrevealedSet) {
				countdownLabel = formatCountdown(unrevealedSet.reveal_at);
			}
		}, 1000);
	});

	onDestroy(() => {
		killTimeline();
		if (countdownTimer !== null) {
			clearInterval(countdownTimer);
		}
	});

	$effect(() => {
		const targetDate = data.tarih;
		const lang = localeState.locale;
		untrack(() => {
			void loadDossier(targetDate, lang);
		});
	});
</script>

<svelte:head>
	<title>
		{revealedSet
			? t('reveal.pageTitle', { number: revealedSet.number, app: t('app.name') })
			: t('app.name')}
	</title>
</svelte:head>

<div class="page-shell">
	<TopBar
		setNumber={revealedSet?.number ?? unrevealedSet?.number ?? null}
		setDate={revealedSet?.date ?? unrevealedSet?.date ?? null}
		navLink={{ href: '/', label: t('nav.todayFile') }}
	/>

	<main class="desk" bind:this={deskEl}>
		{#if loadState === 'loading'}
			<div class="status-sheet" role="status" aria-live="polite">
				<p class="status-mono">{t('today.loading')}</p>
			</div>
		{:else if loadState === 'not_found'}
			<section class="status-sheet" aria-labelledby="not-found-title">
				<p class="status-code">404</p>
				<h1 id="not-found-title" class="status-title">{t('reveal.notFoundTitle')}</h1>
				<p class="status-body">{t('reveal.notFoundBody')}</p>
				<a class="action-link" href="/">{t('nav.todayFile')}</a>
			</section>
		{:else if loadState === 'unrevealed' && unrevealedSet}
			<section class="status-sheet" aria-labelledby="unrevealed-title">
				<p class="status-code">
					{t('topbar.fileLabel', {
						number: unrevealedSet.number,
						date: formatDate(unrevealedSet.date)
					})}
				</p>
				<h1 id="unrevealed-title" class="status-title">{t('reveal.unrevealedTitle')}</h1>
				<p class="status-body">{t('reveal.unrevealedBody')}</p>
				{#if countdownLabel}
					<p class="unrevealed-countdown">{countdownLabel}</p>
				{/if}
				<a class="action-link" href="/">{t('nav.todayFile')}</a>
			</section>
		{:else if loadState === 'error'}
			<section class="status-sheet" role="alert">
				<h1 class="status-title">{t('reveal.errorGeneric')}</h1>
				{#if errorMessage}
					<p class="status-body">{errorMessage}</p>
				{/if}
				<div class="status-actions">
					<button
						type="button"
						class="retry-btn"
						onclick={() => void loadDossier(data.tarih)}
					>
						{t('today.retry')}
					</button>
					<a class="action-link" href="/">{t('nav.todayFile')}</a>
				</div>
			</section>
		{:else if loadState === 'revealed' && revealedSet && practiceMode}
			<div class="dossier-topbar">
				<div class="dossier-heading-group">
					<span class="dossier-kicker">{t('reveal.tryUnscoredTag')}</span>
					<h1 class="dossier-title">
						{t('topbar.fileLabel', {
							number: revealedSet.number,
							date: formatDate(revealedSet.date)
						})}
					</h1>
				</div>

				<div class="dossier-controls">
					<button type="button" class="skip-btn" onclick={cancelPractice}>
						{t('reveal.tryCancel')}
					</button>
				</div>
			</div>

			<p class="practice-banner">{t('reveal.tryBanner')}</p>

			<ol class="cards-stack">
				{#each practiceCards as card, idx (card.position)}
					<li class="card-slot">
						<WitnessCard
							{card}
							confidence={practiceConfidences[idx] ?? 0}
							remaining={practiceRemaining}
							sealed={false}
							active={practiceActiveCard === idx}
							dwellMs={null}
							trace={[]}
							onDelta={(delta) => adjustPracticeCard(idx, delta)}
							onClear={() => clearPracticeCard(idx)}
							onFillRemaining={() => fillPracticeRemaining(idx)}
							onHoverChange={(hovered) => {
								if (hovered) practiceActiveCard = idx;
								else if (practiceActiveCard === idx) practiceActiveCard = null;
							}}
							onFocusChange={(focused) => {
								if (focused) practiceActiveCard = idx;
								else if (practiceActiveCard === idx) practiceActiveCard = null;
							}}
							onPouringChange={(pouring) => {
								if (pouring) practiceActiveCard = idx;
								else if (practiceActiveCard === idx) practiceActiveCard = null;
							}}
						/>
					</li>
				{/each}
			</ol>
		{:else if loadState === 'revealed' && revealedSet}
			<div class="sr-only" role="status" aria-live="polite" aria-atomic="true">
				{liveAnnouncement}
			</div>

			{#if revealedSet.correction_note}
				<aside class="correction-strip" aria-label={t('reveal.correctionTitle')}>
					<span class="correction-badge">{t('reveal.correctionTitle')}</span>
					<p class="correction-text">{revealedSet.correction_note}</p>
				</aside>
			{/if}

			{#if practiceResult}
				<aside class="practice-result-strip" role="status">
					<span class="practice-unscored-tag">{t('reveal.tryUnscoredTag')}</span>
					<span class="practice-result-score">
						{Math.round(practiceResult.score)} / 100
					</span>
				</aside>
			{/if}

			<div class="dossier-topbar">
				<div class="dossier-heading-group">
					<span class="dossier-kicker">{t('reveal.dossierEnvelope')}</span>
					<h1 class="dossier-title">
						{t('topbar.fileLabel', {
							number: revealedSet.number,
							date: formatDate(revealedSet.date)
						})}
					</h1>
				</div>

				<div class="dossier-controls">
					{#if !revealedSet.submission}
						<button type="button" class="try-btn" onclick={startPractice}>
							{practiceResult ? t('reveal.tryAgain') : t('reveal.tryBeforeReveal')}
						</button>
					{/if}
					{#if !animationDone}
						<button type="button" class="skip-btn" onclick={skipAnimation}>
							{t('reveal.skipAnimation')}
						</button>
					{/if}
					<a class="today-link" href="/">{t('nav.todayFile')} →</a>
				</div>
			</div>

			<div class="envelope-stage" bind:this={envelopeEl}>
				<div class="envelope-lip" aria-hidden="true"></div>

				<ol class="cards-stack">
					{#each revealedSet.cards as card, idx (`${revealedSet.lang}:${revealedSet.date}:${card.position}`)}
						<li class="card-slot">
							<RevealCard
								{card}
								setDate={revealedSet.date}
								setNumber={revealedSet.number}
								mostSuspectedTruth={revealedSet.stats?.most_suspected_truth_position ===
									card.position}
								tearProgress={card.is_lie ? tearProgress : 1}
								playerConfidence={playerSummary
									? (playerSummary.confidences[idx] ?? null)
									: null}
							/>
						</li>
					{/each}
				</ol>
			</div>

			<section class="verdict-grid" aria-label={t('reveal.gaugeHeading')}>
				<FooledGauge
					fooledRate={revealedSet.stats?.fooled_rate ?? null}
					players={revealedSet.stats?.players ?? 0}
					avgScore={revealedSet.stats?.avg_score ?? null}
					progress={gaugeProgress}
				/>

				<section class="player-result" aria-labelledby="player-result-heading">
					<h2 id="player-result-heading" class="result-heading">
						{t('reveal.playerResultHeading')}
					</h2>

					{#if playerSummary}
						{#if playerSummary.isPractice}
							<p class="unscored-pill">{t('reveal.tryUnscoredTag')}</p>
						{/if}

						<div class="score-hero">
							<div class="score-number-group">
								<span class="score-label">{t('reveal.scoreLabel')}</span>
								<span class="score-value">
									{playerSummary.scoreRounded !== null ? playerSummary.scoreRounded : '—'}
									<span class="score-out-of">{t('reveal.scoreOutOf')}</span>
								</span>
							</div>

							<span
								class="verdict-badge"
								class:fooled={playerSummary.fooled}
								class:not-fooled={!playerSummary.fooled}
							>
								{playerSummary.fooled
									? t('reveal.verdictFooled')
									: t('reveal.verdictNotFooled')}
							</span>
						</div>

						<div class="compare-block">
							<div class="compare-header">
								<h3 class="compare-heading">{t('reveal.confidenceCompareHeading')}</h3>
								<div class="compare-legend" aria-hidden="true">
									<span class="legend-item">
										<span class="swatch swatch-you"></span>
										{t('reveal.legendYou')}
									</span>
									{#if revealedSet.stats && revealedSet.stats.players > 0}
										<span class="legend-item">
											<span class="swatch swatch-avg"></span>
											{t('reveal.legendAvg')}
										</span>
									{/if}
								</div>
							</div>

							<ul class="compare-list">
								{#each revealedSet.cards as card, idx (card.position)}
									{@const youVal = playerSummary.confidences[idx] ?? 0}
									{@const avgVal =
										revealedSet.stats && revealedSet.stats.players > 0
											? Math.round(revealedSet.stats.avg_confidences[idx] ?? 0)
											: null}
									<li class="compare-row" class:is-lie-row={card.is_lie}>
										<span class="compare-pos">
											{t('reveal.statementShort', { position: card.position })}
											{#if card.is_lie}
												<span class="mini-lie-tag">{t('reveal.lieTag')}</span>
											{/if}
										</span>
										<div class="compare-bars">
											<div class="bar-line">
												<div class="bar-track" aria-hidden="true">
													<div class="bar-fill bar-you" style="width: {youVal}%"></div>
												</div>
												<span class="bar-val">{formatPercent(youVal)}</span>
											</div>
											{#if avgVal !== null}
												<div class="bar-line">
													<div class="bar-track" aria-hidden="true">
														<div class="bar-fill bar-avg" style="width: {avgVal}%"></div>
													</div>
													<span class="bar-val muted">{formatPercent(avgVal)}</span>
												</div>
											{/if}
										</div>
									</li>
								{/each}
							</ul>
						</div>

						{#if playerSummary.polygraphPeak}
							<p class="polygraph-verdict" class:hit={playerSummary.polygraphPeak.hit}>
								{playerSummary.polygraphPeak.hit
									? t('reveal.polygraphHit', {
											position: playerSummary.polygraphPeak.position
										})
									: t('reveal.polygraphMiss', {
											position: playerSummary.polygraphPeak.position
										})}
							</p>
						{/if}

						{#if revealedSet.submission}
							<div class="reveal-share-row">
								<ShareButton
									setNumber={revealedSet.number}
									setDate={revealedSet.date}
									submissionId={revealedSet.submission.id}
									revealed={true}
									score={revealedSet.submission.score}
									calibrationGrade={userCalibrationGrade}
								/>
							</div>
						{/if}
					{:else}
						<p class="not-played-text">{t('reveal.notPlayed')}</p>
						<button type="button" class="try-btn not-played-try" onclick={startPractice}>
							{t('reveal.tryBeforeReveal')}
						</button>
					{/if}
				</section>
			</section>
		{/if}
	</main>

	{#if loadState === 'revealed' && revealedSet && practiceMode}
		<InkWell
			remaining={practiceRemaining}
			sealed={false}
			sealing={false}
			onSeal={() => void sealPractice()}
		/>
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
		max-width: 44rem;
		margin: 0 auto;
		padding: var(--space-5) var(--space-4) var(--space-8);
	}

	.correction-strip {
		margin-bottom: var(--space-5);
		padding: var(--space-3) var(--space-4);
		background: var(--red-wash);
		border: 1px solid var(--red);
		border-left: 4px solid var(--red);
		border-radius: var(--radius);
	}

	.correction-badge {
		display: inline-block;
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--red-text);
		margin-bottom: 4px;
	}

	.correction-text {
		margin: 0;
		font-family: var(--font-body);
		font-size: 0.98rem;
		color: var(--ink);
	}

	.dossier-topbar {
		display: flex;
		align-items: flex-end;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-3);
		margin-bottom: var(--space-5);
		padding-bottom: var(--space-3);
		border-bottom: 1px solid var(--border-strong);
	}

	.dossier-kicker {
		display: block;
		font-family: var(--font-mono);
		font-size: 0.7rem;
		font-weight: 600;
		letter-spacing: 0.1em;
		color: var(--red-text);
		margin-bottom: 4px;
	}

	.dossier-title {
		margin: 0;
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 36;
		font-size: clamp(1.3rem, 3.8vw, 1.7rem);
		font-weight: 700;
		color: var(--ink);
		line-height: 1.2;
	}

	.dossier-controls {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: var(--space-3);
	}

	.skip-btn {
		padding: 6px 12px;
		border: 1.5px solid var(--border-strong);
		border-radius: var(--radius);
		background: var(--paper-elevated);
		font-family: var(--font-mono);
		font-size: 0.74rem;
		font-weight: 600;
		color: var(--ink);
		cursor: pointer;
	}

	.skip-btn:hover {
		background: var(--paper-recessed);
		border-color: var(--ink);
	}

	.today-link {
		font-family: var(--font-mono);
		font-size: 0.78rem;
		font-weight: 600;
		color: var(--blue);
		text-decoration: underline;
		text-underline-offset: 3px;
		white-space: nowrap;
	}

	.today-link:hover {
		color: var(--ink);
	}

	.envelope-stage {
		position: relative;
		will-change: transform, opacity;
	}

	.envelope-lip {
		height: 8px;
		margin: 0 var(--space-3) var(--space-4);
		border-top: 2px solid var(--border-strong);
		border-left: 1px solid var(--border-hairline);
		border-right: 1px solid var(--border-hairline);
		background: var(--paper-recessed);
		border-radius: 2px 2px 0 0;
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

	.verdict-grid {
		margin-top: var(--space-7);
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: var(--space-5);
		align-items: start;
	}

	.player-result {
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		padding: var(--space-4) var(--space-5);
		box-shadow: var(--shadow-card);
	}

	.result-heading {
		margin: 0 0 var(--space-3);
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		letter-spacing: 0.1em;
		text-transform: uppercase;
		color: var(--ink-muted);
	}

	.score-hero {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-3);
		padding-bottom: var(--space-3);
		border-bottom: 1px dashed var(--border-hairline);
	}

	.score-number-group {
		display: flex;
		flex-direction: column;
	}

	.score-label {
		font-family: var(--font-mono);
		font-size: 0.66rem;
		letter-spacing: 0.08em;
		color: var(--ink-muted);
	}

	.score-value {
		font-family: var(--font-mono);
		font-size: 2.2rem;
		font-weight: 700;
		font-variant-numeric: tabular-nums;
		line-height: 1.05;
		color: var(--ink);
	}

	.score-out-of {
		font-size: 0.9rem;
		font-weight: 400;
		color: var(--ink-muted);
	}

	.verdict-badge {
		font-family: var(--font-mono);
		font-size: 0.8rem;
		font-weight: 700;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		padding: 5px 11px;
		border-radius: var(--radius);
	}

	.verdict-badge.fooled {
		border: 1.5px solid var(--red);
		background: var(--red-wash);
		color: var(--red-text);
	}

	.verdict-badge.not-fooled {
		border: 1.5px solid var(--blue);
		background: color-mix(in srgb, var(--blue) 12%, transparent);
		color: var(--blue);
	}

	.compare-block {
		margin-top: var(--space-3);
	}

	.compare-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-2);
		margin-bottom: var(--space-2);
	}

	.compare-heading {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 0.7rem;
		font-weight: 600;
		color: var(--ink-muted);
	}

	.compare-legend {
		display: flex;
		align-items: center;
		gap: var(--space-3);
		font-family: var(--font-mono);
		font-size: 0.66rem;
		color: var(--ink-muted);
	}

	.legend-item {
		display: inline-flex;
		align-items: center;
		gap: 4px;
	}

	.swatch {
		width: 10px;
		height: 6px;
		display: inline-block;
		border-radius: 1px;
	}

	.swatch-you {
		background: var(--blue);
	}

	.swatch-avg {
		background: var(--ink-subtle);
	}

	.compare-list {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: var(--space-2);
	}

	.compare-row {
		display: grid;
		grid-template-columns: 64px 1fr;
		align-items: center;
		gap: var(--space-2);
	}

	.compare-pos {
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 600;
		color: var(--ink-muted);
		display: flex;
		align-items: center;
		gap: 4px;
	}

	.mini-lie-tag {
		font-size: 0.58rem;
		padding: 1px 4px;
		border: 1px solid var(--red);
		color: var(--red-text);
		border-radius: 1px;
	}

	.compare-bars {
		display: flex;
		flex-direction: column;
		gap: 3px;
	}

	.bar-line {
		display: grid;
		grid-template-columns: 1fr 34px;
		align-items: center;
		gap: var(--space-2);
	}

	.bar-track {
		height: 7px;
		background: var(--paper-recessed);
		border: 1px solid var(--border-hairline);
		overflow: hidden;
	}

	.bar-fill {
		height: 100%;
	}

	.bar-you {
		background: var(--blue);
	}

	.compare-row.is-lie-row .bar-you {
		background: var(--red);
	}

	.bar-avg {
		background: var(--ink-subtle);
	}

	.bar-val {
		font-family: var(--font-mono);
		font-size: 0.68rem;
		font-variant-numeric: tabular-nums;
		text-align: right;
		color: var(--ink);
	}

	.bar-val.muted {
		color: var(--ink-muted);
	}

	.polygraph-verdict {
		margin: var(--space-3) 0 0;
		padding-top: var(--space-3);
		border-top: 1px dashed var(--border-hairline);
		font-family: var(--font-body);
		font-size: 0.94rem;
		color: var(--ink);
	}

	.polygraph-verdict.hit {
		color: var(--blue);
		font-weight: 500;
	}

	.not-played-text {
		margin: 0;
		font-family: var(--font-body);
		font-size: 1rem;
		color: var(--ink-muted);
	}

	.try-btn {
		padding: 6px 13px;
		border: 1.5px solid var(--blue);
		border-radius: var(--radius);
		background: color-mix(in srgb, var(--blue) 10%, var(--paper-elevated));
		font-family: var(--font-mono);
		font-size: 0.74rem;
		font-weight: 600;
		color: var(--blue);
		cursor: pointer;
	}

	.try-btn:hover {
		background: var(--blue);
		color: var(--on-blue);
	}

	.not-played-try {
		margin-top: var(--space-3);
	}

	.practice-banner {
		margin: 0 0 var(--space-5);
		padding: var(--space-3) var(--space-4);
		background: color-mix(in srgb, var(--manila) 45%, var(--paper-elevated));
		border: 1px solid var(--manila-edge);
		border-left: 4px solid var(--blue);
		border-radius: var(--radius);
		font-family: var(--font-mono);
		font-size: 0.78rem;
		color: var(--ink);
	}

	.practice-result-strip {
		margin-bottom: var(--space-4);
		padding: var(--space-2) var(--space-4);
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-2);
		background: color-mix(in srgb, var(--blue) 10%, var(--paper-elevated));
		border: 1px solid var(--blue);
		border-left: 4px solid var(--blue);
		border-radius: var(--radius);
		font-family: var(--font-mono);
	}

	.practice-unscored-tag {
		font-size: 0.76rem;
		font-weight: 700;
		color: var(--blue);
	}

	.practice-result-score {
		font-size: 0.84rem;
		font-weight: 700;
		font-variant-numeric: tabular-nums;
		color: var(--ink);
	}

	.unscored-pill {
		margin: 0 0 var(--space-3);
		padding: 5px 9px;
		display: inline-block;
		border: 1px dashed var(--blue);
		border-radius: var(--radius);
		background: color-mix(in srgb, var(--blue) 8%, transparent);
		font-family: var(--font-mono);
		font-size: 0.7rem;
		font-weight: 600;
		color: var(--blue);
	}

	.reveal-share-row {
		margin-top: var(--space-4);
		padding-top: var(--space-3);
		border-top: 1px dashed var(--border-hairline);
	}

	.status-sheet {
		margin-top: var(--space-7);
		padding: var(--space-6) var(--space-5);
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
	}

	.status-code {
		margin: 0 0 var(--space-2);
		font-family: var(--font-mono);
		font-size: 0.78rem;
		font-weight: 600;
		letter-spacing: 0.1em;
		color: var(--red-text);
	}

	.status-title {
		margin: 0 0 var(--space-2);
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 28;
		font-size: 1.45rem;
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

	.unrevealed-countdown {
		margin: var(--space-3) 0 0;
		font-family: var(--font-mono);
		font-size: 0.95rem;
		font-weight: 600;
		font-variant-numeric: tabular-nums;
		color: var(--red-text);
	}

	.status-actions {
		margin-top: var(--space-4);
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: var(--space-3);
	}

	.action-link {
		display: inline-block;
		margin-top: var(--space-4);
		padding: 8px 16px;
		border: 1.5px solid var(--ink);
		border-radius: var(--radius);
		font-family: var(--font-mono);
		font-size: 0.8rem;
		font-weight: 600;
		color: var(--ink);
		text-decoration: none;
	}

	.status-actions .action-link {
		margin-top: 0;
	}

	.action-link:hover {
		background: var(--paper-recessed);
	}

	.retry-btn {
		padding: 8px 16px;
		border: 1.5px solid var(--ink);
		border-radius: var(--radius);
		background: transparent;
		font-family: var(--font-mono);
		font-size: 0.8rem;
		font-weight: 600;
		cursor: pointer;
	}

	.retry-btn:hover {
		background: var(--paper-recessed);
	}

	@media (max-width: 720px) {
		.verdict-grid {
			grid-template-columns: 1fr;
		}
	}

	@media (max-width: 480px) {
		.desk {
			padding: var(--space-4) var(--space-3) var(--space-7);
		}

		.cards-stack {
			gap: var(--space-5);
		}

		.player-result {
			padding: var(--space-4) var(--space-3);
		}
	}
</style>
