<script lang="ts">
	import { t } from '#lib/i18n/index.ts';
	import { stopInk } from '#lib/sound.svelte.ts';
	import { onDestroy } from 'svelte';

	interface Props {
		remaining: number;
		sealed: boolean;
		sealing: boolean;
		onSeal: () => void;
	}

	let { remaining, sealed, sealing, onSeal }: Props = $props();

	onDestroy(() => {
		stopInk();
	});

	const canSeal = $derived(remaining === 0 && !sealed && !sealing);
	const fillPercent = $derived(Math.max(0, Math.min(100, remaining)));
	// Ink level inside the SVG bottle (y from 50 at bottom to 14 at full = height 36)
	const inkHeight = $derived((fillPercent / 100) * 34);
	const inkY = $derived(48 - inkHeight);
	const hintId = 'inkwell-seal-hint';
	const hintText = $derived(
		remaining > 0 ? t('today.sealDisabledHint', { remaining }) : t('today.sealReadyHint')
	);
</script>

{#if !sealed}
	<aside class="inkwell-dock" aria-label={t('inkwell.label')}>
		<div class="inkwell-inner">
			<div class="bottle-cluster">
				<svg
					class="bottle-svg"
					viewBox="0 0 46 56"
					width="42"
					height="50"
					aria-hidden="true"
					focusable="false"
				>
					<defs>
						<clipPath id="inkwell-chamber">
							<path d="M9 18 L15 12 H31 L37 18 V47 Q37 50 34 50 H12 Q9 50 9 47 Z" />
						</clipPath>
					</defs>

					<!-- Bakelite screw cap -->
					<rect x="16" y="2" width="14" height="6" rx="1" class="cap" />
					<line x1="19" y1="2" x2="19" y2="8" class="cap-rib" />
					<line x1="23" y1="2" x2="23" y2="8" class="cap-rib" />
					<line x1="27" y1="2" x2="27" y2="8" class="cap-rib" />
					<!-- Bottle neck -->
					<rect x="17" y="8" width="12" height="4" class="glass-fill" />

					<!-- Glass body -->
					<path
						d="M9 18 L15 12 H31 L37 18 V47 Q37 50 34 50 H12 Q9 50 9 47 Z"
						class="glass-fill"
					/>

					<!-- Dynamic red ink inside chamber -->
					<g clip-path="url(#inkwell-chamber)">
						{#if fillPercent > 0}
							<rect x="8" y={inkY} width="30" height={inkHeight + 4} class="ink-liquid" />
							<line x1="9" y1={inkY} x2="37" y2={inkY} class="ink-meniscus" />
						{/if}
					</g>

					<!-- Bottle outline & graduated laboratory ticks -->
					<path
						d="M9 18 L15 12 H31 L37 18 V47 Q37 50 34 50 H12 Q9 50 9 47 Z"
						class="glass-stroke"
					/>
					<line x1="11" y1="22" x2="15" y2="22" class="tick" />
					<line x1="11" y1="31" x2="16" y2="31" class="tick" />
					<line x1="11" y1="40" x2="15" y2="40" class="tick" />
				</svg>

				<div class="counter-block">
					<div class="counter-line">
						<span class="counter-value">{t('inkwell.remaining', { remaining })}</span>
						<span class="counter-total">{t('inkwell.total')}</span>
					</div>
					<p id={hintId} class="seal-hint" class:ready={remaining === 0}>
						{hintText}
					</p>
				</div>
			</div>

			<button
				type="button"
				class="seal-button"
				disabled={!canSeal}
				aria-describedby={hintId}
				onclick={onSeal}
			>
				{sealing ? t('today.sealing') : t('today.seal')}
			</button>
		</div>
	</aside>
{/if}

<style>
	.inkwell-dock {
		position: sticky;
		bottom: 0;
		z-index: 25;
		background: var(--paper-elevated);
		border-top: 2px solid var(--border-strong);
		box-shadow: 0 -4px 16px rgba(0, 0, 0, 0.08);
		padding: var(--space-3) var(--space-4);
	}

	.inkwell-inner {
		max-width: 42rem;
		margin: 0 auto;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-4);
	}

	.bottle-cluster {
		display: flex;
		align-items: center;
		gap: var(--space-3);
		min-width: 0;
		flex: 1;
	}

	.bottle-svg {
		flex-shrink: 0;
		display: block;
	}

	.cap {
		fill: var(--ink);
	}

	.cap-rib {
		stroke: var(--paper-elevated);
		stroke-width: 0.7;
		opacity: 0.45;
	}

	.glass-fill {
		fill: var(--paper-recessed);
	}

	.glass-stroke {
		fill: none;
		stroke: var(--ink);
		stroke-width: 1.5;
	}

	.ink-liquid {
		fill: var(--red);
		transition:
			y 120ms ease-out,
			height 120ms ease-out;
	}

	.ink-meniscus {
		stroke: rgba(255, 255, 255, 0.45);
		stroke-width: 1;
	}

	.tick {
		stroke: var(--ink);
		stroke-width: 1;
		opacity: 0.45;
	}

	.counter-block {
		min-width: 0;
	}

	.counter-line {
		display: flex;
		align-items: baseline;
		gap: var(--space-2);
		font-family: var(--font-mono);
		font-variant-numeric: tabular-nums;
	}

	.counter-value {
		font-size: 1rem;
		font-weight: 600;
		letter-spacing: 0.04em;
		color: var(--ink);
	}

	.counter-total {
		font-size: 0.78rem;
		color: var(--ink-muted);
	}

	.seal-hint {
		margin: 2px 0 0;
		font-family: var(--font-mono);
		font-size: 0.74rem;
		line-height: 1.35;
		color: var(--ink-muted);
	}

	.seal-hint.ready {
		color: var(--red-text);
		font-weight: 500;
	}

	.seal-button {
		flex-shrink: 0;
		padding: 11px 22px;
		border: 2px solid var(--red);
		border-radius: var(--radius);
		background: var(--red);
		color: #fffaf5;
		font-family: var(--font-mono);
		font-size: 0.88rem;
		font-weight: 600;
		letter-spacing: 0.1em;
		cursor: pointer;
		transition:
			background-color 140ms ease,
			transform 90ms ease,
			opacity 140ms ease;
	}

	.seal-button:hover:not(:disabled) {
		background: #a92520;
		border-color: #a92520;
	}

	.seal-button:active:not(:disabled) {
		transform: translateY(1px);
	}

	.seal-button:disabled {
		background: transparent;
		border-color: var(--border-strong);
		color: var(--ink-muted);
		cursor: not-allowed;
		opacity: 0.72;
	}

	@media (max-width: 480px) {
		.inkwell-dock {
			padding: var(--space-2) var(--space-3);
		}

		.inkwell-inner {
			gap: var(--space-2);
		}

		.bottle-svg {
			width: 34px;
			height: 42px;
		}

		.counter-value {
			font-size: 0.9rem;
		}

		.seal-hint {
			font-size: 0.7rem;
		}

		.seal-button {
			padding: 10px 14px;
			font-size: 0.8rem;
			letter-spacing: 0.06em;
		}
	}
</style>
