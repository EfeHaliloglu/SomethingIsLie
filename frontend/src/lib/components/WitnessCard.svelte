<script lang="ts">
	import type { Card } from '#lib/api/types.ts';
	import { formatCategory, t } from '#lib/i18n/index.ts';
	import InkStain from '#lib/instruments/InkStain.svelte';
	import { playTick, startInk, stopInk } from '#lib/sound.svelte.ts';
	import CardTrace from './CardTrace.svelte';

	interface Props {
		card: Card;
		confidence: number;
		remaining: number;
		sealed: boolean;
		active: boolean;
		dwellMs: number | null;
		trace: number[];
		onDelta: (delta: number) => void;
		onClear: () => void;
		onFillRemaining: () => void;
		onHoverChange: (hovered: boolean) => void;
		onFocusChange: (focused: boolean) => void;
		onPouringChange: (pouring: boolean) => void;
	}

	let {
		card,
		confidence,
		remaining,
		sealed,
		active,
		dwellMs = null,
		trace = [],
		onDelta,
		onClear,
		onFillRemaining,
		onHoverChange,
		onFocusChange,
		onPouringChange
	}: Props = $props();

	// Deterministic slight desk tilt per card position (-1.2 deg .. +1.2 deg)
	const TILTS = [-0.95, 0.72, -0.52, 1.05, -0.78];
	const tiltDeg = $derived(TILTS[(card.position - 1) % TILTS.length] ?? 0);

	const categoryLabel = $derived(formatCategory(card.category));
	const valueText = $derived(
		t('card.sliderValueText', { position: card.position, value: confidence })
	);
	const sliderLabel = $derived(t('card.sliderLabel', { position: card.position }));

	// Pointer press-and-hold pouring state
	let isPouring = $state(false);
	let pourRaf: number | null = null;
	let activePointerId: number | null = null;
	let pressStartTime = 0;
	let pressStartX = 0;
	let pressStartY = 0;
	let lastFrameTime = 0;
	let unitAccumulator = 0;
	let pouredDuringPress = 0;
	let lastQuickTapAt = 0;
	let inkSoundActive = false;

	function stopPouring(): void {
		if (pourRaf !== null) {
			cancelAnimationFrame(pourRaf);
			pourRaf = null;
		}
		if (inkSoundActive) {
			inkSoundActive = false;
			stopInk();
		}
		if (isPouring) {
			isPouring = false;
			onPouringChange(false);
		}
		activePointerId = null;
		unitAccumulator = 0;
	}

	function tickPour(now: number): void {
		if (activePointerId === null || sealed) {
			stopPouring();
			return;
		}

		const elapsed = now - pressStartTime;
		const dt = Math.min(0.1, Math.max(0, (now - lastFrameTime) / 1000));
		lastFrameTime = now;

		// Short 90ms grace window so a crisp double-tap clears cleanly without spilling ink first
		if (elapsed >= 90) {
			if (!isPouring) {
				isPouring = true;
				onPouringChange(true);
				if (remaining > 0 && !inkSoundActive) {
					inkSoundActive = true;
					startInk();
				}
			}
			if (remaining > 0) {
				// First 400ms slow (6 -> 11 units/s), then accelerates up to ~30 units/s
				let rate: number;
				if (elapsed <= 400) {
					rate = 6 + 5 * ((elapsed - 90) / 310);
				} else {
					const ramp = Math.min(1, (elapsed - 400) / 600);
					rate = 11 + 19 * ramp;
				}
				unitAccumulator += rate * dt;
				const whole = Math.floor(unitAccumulator);
				if (whole >= 1) {
					const toAdd = Math.min(whole, remaining);
					unitAccumulator -= whole;
					if (toAdd > 0) {
						pouredDuringPress += toAdd;
						onDelta(toAdd);
					}
				}
			}
		}

		if (remaining <= 0 && elapsed >= 90) {
			// Hokka empty: pause pouring until released
			if (inkSoundActive) {
				inkSoundActive = false;
				stopInk();
			}
			pourRaf = null;
			return;
		}

		pourRaf = requestAnimationFrame(tickPour);
	}

	function handlePointerDown(e: PointerEvent): void {
		if (sealed || e.button !== 0) return;
		activePointerId = e.pointerId;
		pressStartTime = performance.now();
		lastFrameTime = pressStartTime;
		pressStartX = e.clientX;
		pressStartY = e.clientY;
		unitAccumulator = 0;
		pouredDuringPress = 0;

		pourRaf = requestAnimationFrame(tickPour);
	}

	function handlePointerMove(e: PointerEvent): void {
		if (activePointerId !== e.pointerId) return;
		const dist = Math.hypot(e.clientX - pressStartX, e.clientY - pressStartY);
		// Cancel pouring if touch finger moves significantly (user is scrolling)
		if (dist > 14) {
			stopPouring();
		}
	}

	function handlePointerUp(e: PointerEvent): void {
		if (activePointerId !== e.pointerId) return;
		const duration = performance.now() - pressStartTime;
		const dist = Math.hypot(e.clientX - pressStartX, e.clientY - pressStartY);
		stopPouring();

		// Touch/pointer double-tap empties all ink back into the inkwell
		if (!sealed && duration < 240 && dist < 12 && pouredDuringPress === 0) {
			const now = performance.now();
			if (now - lastQuickTapAt < 360) {
				lastQuickTapAt = 0;
				onClear();
			} else {
				lastQuickTapAt = now;
			}
		}
	}

	function handleDblClick(): void {
		if (sealed) return;
		stopPouring();
		onClear();
	}

	function handleKeyDown(e: KeyboardEvent): void {
		if (sealed) return;
		switch (e.key) {
			case 'ArrowUp':
			case 'ArrowRight':
				e.preventDefault();
				if (remaining > 0) playTick();
				onDelta(5);
				break;
			case 'ArrowDown':
			case 'ArrowLeft':
				e.preventDefault();
				if (confidence > 0) playTick();
				onDelta(-5);
				break;
			case 'Home':
				e.preventDefault();
				onClear();
				break;
			case 'End':
				e.preventDefault();
				onFillRemaining();
				break;
		}
	}

	$effect(() => {
		return () => stopPouring();
	});
</script>

<div
	class="witness-card"
	class:active
	class:pouring={isPouring}
	class:sealed
	class:has-ink={confidence > 0}
	style="--tilt: {tiltDeg}deg;"
	role="slider"
	tabindex="0"
	aria-label={sliderLabel}
	aria-valuemin={0}
	aria-valuemax={100}
	aria-valuenow={confidence}
	aria-valuetext={valueText}
	aria-disabled={sealed ? 'true' : undefined}
	onkeydown={handleKeyDown}
	onpointerdown={handlePointerDown}
	onpointermove={handlePointerMove}
	onpointerup={handlePointerUp}
	onpointercancel={stopPouring}
	onpointerleave={() => {
		stopPouring();
		onHoverChange(false);
	}}
	onpointerenter={() => onHoverChange(true)}
	ondblclick={handleDblClick}
	onfocus={() => onFocusChange(true)}
	onblur={() => {
		stopPouring();
		onFocusChange(false);
	}}
>
	<!-- Corner metallic paperclip -->
	<svg class="paperclip" viewBox="0 0 24 46" width="20" height="38" aria-hidden="true">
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

	<!-- Canvas metaball ink stain layered beneath card text -->
	<InkStain {confidence} seed={card.position} />

	<div class="card-grid">
		<div class="card-body">
			<header class="card-header">
				<span class="statement-no">{t('card.statementNo', { position: card.position })}</span>
				<span class="category-tag">{categoryLabel}</span>
			</header>

			<p class="statement-text">{card.text}</p>

			<footer class="card-footer">
				<span class="watermark">{t('watermark')}</span>
				{#if !sealed}
					<span class="micro-hint">{t('card.holdHint')}</span>
				{/if}
			</footer>

			{#if sealed}
				<CardTrace position={card.position} samples={trace} {dwellMs} />
			{/if}
		</div>

		<!-- Vertical slim 0-100 ink gauge -->
		<div class="ink-gauge" aria-hidden="true">
			<span class="gauge-value" class:nonzero={confidence > 0}>
				{t('card.percent', { value: confidence })}
			</span>
			<div class="gauge-track">
				<div class="gauge-fill" style="height: {confidence}%"></div>
				<span class="gauge-tick" style="bottom: 25%"></span>
				<span class="gauge-tick" style="bottom: 50%"></span>
				<span class="gauge-tick" style="bottom: 75%"></span>
			</div>
			<span class="gauge-zero">0</span>
		</div>
	</div>
</div>

<style>
	.witness-card {
		position: relative;
		background: var(--paper-elevated);
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
		padding: var(--space-5) var(--space-4) var(--space-4) var(--space-5);
		transform: rotate(var(--tilt));
		transition:
			transform 160ms ease,
			box-shadow 160ms ease,
			border-color 160ms ease;
		cursor: pointer;
		user-select: none;
		-webkit-user-select: none;
		touch-action: pan-y;
		overflow: visible;
	}

	.witness-card:hover:not(.sealed),
	.witness-card.active:not(.sealed) {
		border-color: var(--border-strong);
		box-shadow: var(--shadow-card-active);
	}

	.witness-card.pouring {
		border-color: var(--red);
		transform: rotate(calc(var(--tilt) * 0.4)) scale(0.996);
	}

	.witness-card.sealed {
		cursor: default;
	}

	.witness-card.has-ink {
		border-right: 2px solid var(--red);
	}

	.paperclip {
		position: absolute;
		top: -13px;
		left: 16px;
		z-index: 3;
		pointer-events: none;
		filter: drop-shadow(0 1px 1px rgba(0, 0, 0, 0.22));
	}

	.card-grid {
		position: relative;
		z-index: 1;
		display: grid;
		grid-template-columns: 1fr 38px;
		gap: var(--space-4);
		align-items: stretch;
	}

	.card-body {
		min-width: 0;
		display: flex;
		flex-direction: column;
	}

	.card-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-2);
		margin-bottom: var(--space-3);
		padding-left: var(--space-4);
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

	.statement-text {
		margin: 0;
		font-family: var(--font-body);
		font-size: 1.15rem;
		line-height: 1.62;
		color: var(--ink);
		font-weight: 400;
	}

	.card-footer {
		margin-top: var(--space-4);
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-1) var(--space-3);
	}

	.watermark {
		font-family: var(--font-mono);
		font-size: 0.65rem;
		letter-spacing: 0.03em;
		color: var(--ink-subtle);
	}

	.micro-hint {
		font-family: var(--font-mono);
		font-size: 0.65rem;
		color: var(--ink-subtle);
		opacity: 0.85;
	}

	/* Vertical ink gauge */
	.ink-gauge {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-1);
		padding-left: var(--space-2);
		border-left: 1px solid var(--border-hairline);
	}

	.gauge-value {
		font-family: var(--font-mono);
		font-size: 0.74rem;
		font-weight: 600;
		font-variant-numeric: tabular-nums;
		color: var(--ink-muted);
		line-height: 1;
	}

	.gauge-value.nonzero {
		color: var(--red-text);
	}

	.gauge-track {
		position: relative;
		width: 8px;
		flex: 1;
		min-height: 76px;
		background: var(--paper-recessed);
		border: 1px solid var(--border-hairline);
		border-radius: 1px;
		overflow: hidden;
		display: flex;
		align-items: flex-end;
	}

	.gauge-fill {
		width: 100%;
		background: var(--red);
		transition: height 80ms ease-out;
	}

	.gauge-tick {
		position: absolute;
		left: 0;
		right: 0;
		height: 1px;
		background: var(--border-strong);
		opacity: 0.45;
		pointer-events: none;
	}

	.gauge-zero {
		font-family: var(--font-mono);
		font-size: 0.62rem;
		color: var(--ink-subtle);
		line-height: 1;
	}

	@media (max-width: 480px) {
		.witness-card {
			padding: var(--space-4) var(--space-3) var(--space-3) var(--space-4);
		}

		.card-grid {
			grid-template-columns: 1fr 32px;
			gap: var(--space-3);
		}

		.statement-text {
			font-size: 1.08rem;
			line-height: 1.56;
		}

		.micro-hint {
			display: none;
		}
	}
</style>
