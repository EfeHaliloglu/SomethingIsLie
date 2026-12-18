<script lang="ts">
	import { ApiError } from '#lib/api/client.ts';
	import { ensureIdentity, reportCard } from '#lib/api/game.ts';
	import type { RevealedCard } from '#lib/api/types.ts';
	import { formatCategory, t } from '#lib/i18n/index.ts';
	import Stamp from '#lib/instruments/Stamp.svelte';
	import TearReveal from '#lib/instruments/TearReveal.svelte';

	interface Props {
		card: RevealedCard;
		setDate: string;
		setNumber: number;
		mostSuspectedTruth?: boolean;
		tearProgress?: number;
		playerConfidence?: number | null;
	}

	let {
		card,
		setDate,
		setNumber,
		mostSuspectedTruth = false,
		tearProgress = 1,
		playerConfidence = null
	}: Props = $props();

	const TILTS = [-0.7, 0.55, -0.45, 0.8, -0.6];
	const SUPERSCRIPTS = ['¹', '²', '³', '⁴', '⁵'];

	const uid = $props.id();
	const textareaId = $derived(`report-reason-${uid}`);

	const tiltDeg = $derived(TILTS[(card.position - 1) % TILTS.length] ?? 0);
	const supGlyph = $derived(SUPERSCRIPTS[card.position - 1] ?? `${card.position}.`);
	const categoryLabel = $derived(formatCategory(card.category));
	const citationText = $derived(
		t('reveal.sourceCitation', {
			title: card.source.title,
			oldid: card.source.oldid
		})
	);
	const safeSourceUrl = $derived(
		/^https?:\/\//i.test(card.source.url) ? card.source.url : null
	);

	// Inline error report state
	let reportOpen = $state(false);
	let reportReason = $state('');
	let reportSubmitting = $state(false);
	let reportSent = $state(false);
	let reportError = $state<string | null>(null);

	async function handleReportSubmit(e: SubmitEvent): Promise<void> {
		e.preventDefault();
		if (reportSubmitting) return;
		const trimmed = reportReason.trim();
		if (!trimmed) {
			reportError = t('reveal.reportEmpty');
			return;
		}
		reportSubmitting = true;
		reportError = null;
		try {
			await ensureIdentity();
			await reportCard(setDate, card.position, trimmed);
			reportSent = true;
			reportOpen = false;
			reportReason = '';
		} catch (err) {
			if (err instanceof ApiError && err.status === 429) {
				reportError = t('reveal.reportRateLimit');
			} else if (err instanceof ApiError) {
				reportError = err.detail;
			} else {
				reportError = t('reveal.reportError');
			}
		} finally {
			reportSubmitting = false;
		}
	}
</script>

<article
	class="reveal-card"
	class:is-lie={card.is_lie}
	class:is-truth={!card.is_lie}
	style="--tilt: {tiltDeg}deg;"
	aria-label="{t('card.statementNo', { position: card.position })} — {card.is_lie
		? t('stamp.lie')
		: t('stamp.truth')}"
>
	<!-- Corner metallic paperclip -->
	<svg
		class="paperclip"
		viewBox="0 0 24 46"
		width="20"
		height="38"
		aria-hidden="true"
		focusable="false"
	>
		<path
			d="M9 6 v27 a5 5 0 0 0 10 0 V9 a7 7 0 0 0 -14 0 v24 a3 3 0 0 0 6 0 V12"
			fill="none"
			stroke="var(--clip-metal)"
			stroke-width="2"
			stroke-linecap="round"
		/>
		<path
			d="M9 6 v12"
			fill="none"
			stroke="var(--clip-highlight)"
			stroke-width="0.9"
			stroke-linecap="round"
		/>
	</svg>

	<header class="card-header">
		<div class="header-left">
			<span class="statement-no">{t('card.statementNo', { position: card.position })}</span>
			<span class="category-tag">{categoryLabel}</span>
			{#if playerConfidence !== null}
				<span class="player-conf-tag">
					{t('reveal.legendYou')}: {t('card.percent', { value: playerConfidence })}
				</span>
			{/if}
		</div>

		<div class="stamp-holder" data-stamp-role={card.is_lie ? 'lie' : 'truth'}>
			<Stamp
				text={card.is_lie ? t('stamp.lie') : t('stamp.truth')}
				tone={card.is_lie ? 'red' : 'blue'}
				size="sm"
				inline={true}
				announce={false}
				tilt={card.is_lie ? -5.5 : 3.2}
			/>
		</div>
	</header>

	{#if mostSuspectedTruth && !card.is_lie}
		<div class="suspected-banner">
			<span class="suspected-label">{t('reveal.mostSuspectedTruth')}</span>
		</div>
	{/if}

	<div class="card-content">
		{#if card.is_lie && card.true_text}
			<TearReveal
				lieText={card.text}
				trueText={card.true_text}
				whyPlausible={card.why_plausible}
				mutationType={card.mutation_type}
				position={card.position}
				seed={setNumber}
				progress={tearProgress}
			/>
		{:else}
			<p class="statement-text">
				{card.text}<sup class="footnote-ref">{card.position}</sup>
			</p>
		{/if}
	</div>

	<section class="source-block" aria-label={t('reveal.sourceQuoteLabel')}>
		{#if card.source_quote}
			<blockquote class="source-quote">“{card.source_quote}”</blockquote>
		{/if}
		<p class="source-footnote">
			{#if safeSourceUrl}
				<a class="source-link" href={safeSourceUrl} target="_blank" rel="noopener noreferrer">
					{supGlyph} {citationText}
				</a>
			{:else}
				<span class="source-plain">{supGlyph} {citationText}</span>
			{/if}
		</p>
	</section>

	<footer class="card-footer">
		<span class="watermark">{t('watermark')}</span>

		{#if reportSent}
			<span class="report-thanks" role="status">{t('reveal.reportSuccess')}</span>
		{:else}
			<button
				type="button"
				class="report-trigger"
				aria-expanded={reportOpen}
				onclick={() => {
					reportOpen = !reportOpen;
					reportError = null;
				}}
			>
				{reportOpen ? t('reveal.reportCancel') : t('reveal.reportOpen')}
			</button>
		{/if}
	</footer>

	{#if reportOpen && !reportSent}
		<form class="report-form" onsubmit={(e) => void handleReportSubmit(e)}>
			<label class="report-label" for={textareaId}>
				{t('reveal.reportLabel', { position: card.position })}
			</label>
			<textarea
				id={textareaId}
				class="report-textarea"
				rows="3"
				maxlength="500"
				placeholder={t('reveal.reportPlaceholder')}
				bind:value={reportReason}
				disabled={reportSubmitting}
			></textarea>
			<div class="report-form-bar">
				<span class="report-counter">
					{t('reveal.reportCounter', { count: reportReason.length })}
				</span>
				<div class="report-actions">
					<button
						type="button"
						class="report-cancel-btn"
						disabled={reportSubmitting}
						onclick={() => {
							reportOpen = false;
							reportError = null;
						}}
					>
						{t('reveal.reportCancel')}
					</button>
					<button
						type="submit"
						class="report-submit-btn"
						disabled={reportSubmitting || reportReason.trim().length === 0}
					>
						{reportSubmitting ? t('reveal.reportSending') : t('reveal.reportSubmit')}
					</button>
				</div>
			</div>
			{#if reportError}
				<p class="report-error" role="alert">{reportError}</p>
			{/if}
		</form>
	{/if}
</article>

<style>
	.reveal-card {
		position: relative;
		background: var(--paper-elevated);
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
		padding: var(--space-5) var(--space-5) var(--space-4);
		transform: rotate(var(--tilt));
		overflow: visible;
	}

	.reveal-card.is-lie {
		border-color: var(--red);
		box-shadow: var(--shadow-card-active);
	}

	.reveal-card.is-truth {
		border-left: 3px solid var(--blue);
	}

	.paperclip {
		position: absolute;
		top: -13px;
		left: 16px;
		z-index: 3;
		pointer-events: none;
		filter: drop-shadow(0 1px 1px rgba(0, 0, 0, 0.22));
	}

	.card-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-2);
		margin-bottom: var(--space-3);
		padding-left: var(--space-4);
	}

	.header-left {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: var(--space-2);
		min-width: 0;
	}

	.statement-no {
		font-family: var(--font-mono);
		font-size: 0.74rem;
		font-weight: 600;
		letter-spacing: 0.1em;
		color: var(--ink-muted);
	}

	.category-tag {
		font-family: var(--font-mono);
		font-size: 0.68rem;
		font-weight: 500;
		letter-spacing: 0.08em;
		padding: 2px 7px;
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		color: var(--ink-muted);
		background: color-mix(in srgb, var(--paper) 65%, transparent);
	}

	.player-conf-tag {
		font-family: var(--font-mono);
		font-size: 0.68rem;
		font-weight: 600;
		font-variant-numeric: tabular-nums;
		padding: 2px 7px;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		color: var(--ink);
		background: var(--paper-recessed);
	}

	.stamp-holder {
		flex-shrink: 0;
		will-change: transform, opacity;
	}

	.suspected-banner {
		margin-bottom: var(--space-3);
		padding: 6px 10px;
		border: 1px solid var(--border-strong);
		border-left: 3px solid var(--red);
		background: var(--red-wash);
		border-radius: var(--radius);
	}

	.suspected-label {
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 600;
		letter-spacing: 0.04em;
		color: var(--ink);
	}

	.card-content {
		min-width: 0;
	}

	.statement-text {
		margin: 0;
		font-family: var(--font-body);
		font-size: 1.14rem;
		line-height: 1.62;
		color: var(--ink);
	}

	.footnote-ref {
		font-family: var(--font-mono);
		font-size: 0.72em;
		font-weight: 600;
		color: var(--blue);
		margin-left: 2px;
	}

	.source-block {
		margin-top: var(--space-4);
		padding-top: var(--space-3);
		border-top: 1px dashed var(--border-hairline);
	}

	.source-quote {
		margin: 0 0 var(--space-2);
		padding: var(--space-2) var(--space-3);
		border-left: 2px solid var(--border-strong);
		background: var(--paper-recessed);
		font-family: var(--font-body);
		font-style: italic;
		font-size: 0.88rem;
		line-height: 1.5;
		color: var(--ink-muted);
		overflow-wrap: anywhere;
	}

	.source-footnote {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 0.72rem;
		line-height: 1.45;
		color: var(--ink-muted);
		overflow-wrap: anywhere;
	}

	.source-link {
		color: var(--blue);
		text-decoration: underline;
		text-underline-offset: 2px;
	}

	.source-link:hover {
		color: var(--ink);
	}

	.source-plain {
		color: var(--ink-muted);
	}

	.card-footer {
		margin-top: var(--space-3);
		padding-top: var(--space-2);
		border-top: 1px solid var(--border-hairline);
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-2);
	}

	.watermark {
		font-family: var(--font-mono);
		font-size: 0.65rem;
		letter-spacing: 0.03em;
		color: var(--ink-subtle);
	}

	.report-trigger {
		padding: 3px 8px;
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		background: transparent;
		font-family: var(--font-mono);
		font-size: 0.68rem;
		color: var(--ink-muted);
		cursor: pointer;
	}

	.report-trigger:hover {
		color: var(--ink);
		border-color: var(--border-strong);
		background: var(--paper-recessed);
	}

	.report-thanks {
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 600;
		color: var(--blue);
	}

	.report-form {
		margin-top: var(--space-3);
		padding: var(--space-3);
		background: var(--paper-recessed);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		display: flex;
		flex-direction: column;
		gap: var(--space-2);
	}

	.report-label {
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 600;
		color: var(--ink);
	}

	.report-textarea {
		width: 100%;
		padding: var(--space-2);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		background: var(--paper-elevated);
		color: var(--ink);
		font-family: var(--font-body);
		font-size: 0.94rem;
		line-height: 1.45;
		resize: vertical;
	}

	.report-form-bar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-2);
	}

	.report-counter {
		font-family: var(--font-mono);
		font-size: 0.7rem;
		font-variant-numeric: tabular-nums;
		color: var(--ink-muted);
	}

	.report-actions {
		display: flex;
		align-items: center;
		gap: var(--space-2);
	}

	.report-cancel-btn,
	.report-submit-btn {
		padding: 5px 12px;
		border-radius: var(--radius);
		font-family: var(--font-mono);
		font-size: 0.74rem;
		font-weight: 600;
		cursor: pointer;
	}

	.report-cancel-btn {
		border: 1px solid var(--border-strong);
		background: transparent;
		color: var(--ink-muted);
	}

	.report-cancel-btn:hover:not(:disabled) {
		background: var(--paper-elevated);
		color: var(--ink);
	}

	.report-submit-btn {
		border: 1px solid var(--red);
		background: var(--red);
		color: #fffaf5;
	}

	.report-submit-btn:hover:not(:disabled) {
		background: #a92520;
	}

	.report-submit-btn:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	.report-error {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 0.74rem;
		color: var(--red-text);
	}

	@media (max-width: 480px) {
		.reveal-card {
			padding: var(--space-4) var(--space-3) var(--space-3);
		}

		.statement-text {
			font-size: 1.06rem;
			line-height: 1.56;
		}
	}
</style>
