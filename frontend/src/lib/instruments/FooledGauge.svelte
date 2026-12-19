<script lang="ts">
	import { formatPercent, formatPercentPhrase, t } from '#lib/i18n/index.ts';

	interface Props {
		fooledRate: number | null;
		players: number;
		avgScore?: number | null;
		progress?: number;
	}

	let { fooledRate = null, players = 0, avgScore = null, progress = 1 }: Props = $props();

	const hasData = $derived(players > 0 && fooledRate !== null);
	const clampedRate = $derived(hasData ? Math.max(0, Math.min(1, fooledRate ?? 0)) : 0);
	const clampedProgress = $derived(Math.max(0, Math.min(1, progress)));
	const displayRate = $derived(clampedRate * clampedProgress);
	const targetPercent = $derived(Math.round(clampedRate * 100));
	const displayPercent = $derived(Math.round(displayRate * 100));

	// Semicircle gauge geometry (center 130, 128; radius 94)
	const CX = 130;
	const CY = 128;
	const R = 94;
	const ARC_LEN = Math.PI * R;

	// Needle rotates from -90deg (left, 0%) to +90deg (right, 100%)
	const needleDeg = $derived(-90 + displayRate * 180);
	const arcDashOffset = $derived(ARC_LEN * (1 - displayRate));

	const percentAcc = $derived(formatPercentPhrase(targetPercent, 'accusative'));
	const summaryText = $derived(
		hasData ? t('reveal.gaugeFooled', { percentAcc }) : t('reveal.gaugeNoPlayers')
	);
	const gaugeAriaLabel = $derived(
		hasData ? t('reveal.gaugeAriaFooled', { percentAcc }) : t('reveal.gaugeAriaEmpty')
	);

	interface Tick {
		x1: number;
		y1: number;
		x2: number;
		y2: number;
		major: boolean;
		label?: string;
		lx?: number;
		ly?: number;
	}

	const ticks: Tick[] = Array.from({ length: 21 }, (_, idx) => {
		const pct = idx * 5;
		const rad = Math.PI - (pct / 100) * Math.PI; // PI (left) -> 0 (right)
		const major = pct % 25 === 0;
		const rOuter = R + 4;
		const rInner = major ? R - 11 : R - 5;
		const cos = Math.cos(rad);
		const sin = Math.sin(rad);
		const tick: Tick = {
			x1: Number((CX + cos * rInner).toFixed(2)),
			y1: Number((CY - sin * rInner).toFixed(2)),
			x2: Number((CX + cos * rOuter).toFixed(2)),
			y2: Number((CY - sin * rOuter).toFixed(2)),
			major
		};
		if (major) {
			const rLabel = R - 24;
			tick.label = String(pct);
			tick.lx = Number((CX + cos * rLabel).toFixed(2));
			const baseLy = CY - sin * rLabel + 3.5;
			// Lift 0 and 100 labels slightly above the horizontal baseline so the resting needle never overlaps them
			tick.ly = Number((pct === 0 || pct === 100 ? baseLy - 10 : baseLy).toFixed(2));
		}
		return tick;
	});
</script>

<section class="fooled-gauge" class:empty={!hasData} aria-labelledby="fooled-gauge-heading">
	<h2 id="fooled-gauge-heading" class="gauge-heading">{t('reveal.gaugeHeading')}</h2>

	<div class="dial-wrap" role="img" aria-label={gaugeAriaLabel}>
		<svg class="dial-svg" viewBox="0 0 260 150" aria-hidden="true" focusable="false">
			<!-- Background semicircular scale track -->
			<path
				d="M {CX - R} {CY} A {R} {R} 0 0 1 {CX + R} {CY}"
				fill="none"
				class="dial-track"
			/>

			<!-- Active red fill arc up to needle -->
			{#if hasData && displayRate > 0.002}
				<path
					d="M {CX - R} {CY} A {R} {R} 0 0 1 {CX + R} {CY}"
					fill="none"
					class="dial-fill"
					stroke-dasharray={ARC_LEN.toFixed(2)}
					stroke-dashoffset={arcDashOffset.toFixed(2)}
				/>
			{/if}

			<!-- Graduated meter ticks & labels -->
			{#each ticks as tick, i (i)}
				<line
					x1={tick.x1}
					y1={tick.y1}
					x2={tick.x2}
					y2={tick.y2}
					class={tick.major ? 'tick-major' : 'tick-minor'}
				/>
				{#if tick.label !== undefined && tick.lx !== undefined && tick.ly !== undefined}
					<text x={tick.lx} y={tick.ly} text-anchor="middle" class="tick-label">
						{tick.label}
					</text>
				{/if}
			{/each}

			<!-- Baseline plate -->
			<line x1="20" y1={CY} x2="240" y2={CY} class="dial-baseline" />

			<!-- Mechanical needle pivoting at (CX, CY) -->
			<g transform="rotate({needleDeg.toFixed(2)} {CX} {CY})">
				<line x1={CX} y1={CY + 8} x2={CX} y2={CY - R + 12} class="needle-shaft" />
				<polygon
					points="{CX},{CY - R + 4} {CX - 3.5},{CY - R + 16} {CX + 3.5},{CY - R + 16}"
					class="needle-tip"
				/>
			</g>

			<!-- Pivot screw cap -->
			<circle cx={CX} cy={CY} r="7" class="pivot-outer" />
			<circle cx={CX} cy={CY} r="3" class="pivot-inner" />
		</svg>
	</div>

	<div class="gauge-readout">
		<span class="gauge-big-num" aria-hidden="true">
			{hasData ? formatPercent(displayPercent) : '—'}
		</span>
		<p class="gauge-caption">{summaryText}</p>
		{#if hasData && avgScore !== null}
			<p class="gauge-meta">
				{t('reveal.gaugePlayersCount', { players, avgScore: Math.round(avgScore) })}
			</p>
		{/if}
	</div>
</section>

<style>
	.fooled-gauge {
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		padding: var(--space-4) var(--space-5);
		box-shadow: var(--shadow-card);
		display: flex;
		flex-direction: column;
		align-items: center;
		text-align: center;
	}

	.gauge-heading {
		margin: 0 0 var(--space-2);
		font-family: var(--font-mono);
		font-size: 0.76rem;
		font-weight: 600;
		letter-spacing: 0.1em;
		text-transform: uppercase;
		color: var(--ink-muted);
	}

	.dial-wrap {
		width: 100%;
		max-width: 260px;
	}

	.dial-svg {
		display: block;
		width: 100%;
		height: auto;
	}

	.dial-track {
		stroke: var(--paper-recessed);
		stroke-width: 14;
		stroke-linecap: butt;
	}

	.dial-fill {
		stroke: var(--red);
		stroke-width: 14;
		opacity: 0.34;
	}

	.tick-major {
		stroke: var(--ink);
		stroke-width: 1.5;
	}

	.tick-minor {
		stroke: var(--ink-subtle);
		stroke-width: 1;
		opacity: 0.75;
	}

	.tick-label {
		font-family: var(--font-mono);
		font-size: 9px;
		fill: var(--ink-muted);
		font-variant-numeric: tabular-nums;
	}

	.dial-baseline {
		stroke: var(--border-strong);
		stroke-width: 1;
	}

	.needle-shaft {
		stroke: var(--red);
		stroke-width: 2.2;
		stroke-linecap: round;
	}

	.needle-tip {
		fill: var(--red);
	}

	.pivot-outer {
		fill: var(--ink);
	}

	.pivot-inner {
		fill: var(--paper-elevated);
	}

	.fooled-gauge.empty .dial-svg {
		opacity: 0.48;
	}

	.fooled-gauge.empty .needle-shaft {
		stroke: var(--ink-muted);
	}

	.fooled-gauge.empty .needle-tip {
		fill: var(--ink-muted);
	}

	.gauge-readout {
		margin-top: var(--space-1);
	}

	.gauge-big-num {
		display: block;
		font-family: var(--font-mono);
		font-size: 1.65rem;
		font-weight: 700;
		font-variant-numeric: tabular-nums;
		color: var(--red-text);
		line-height: 1.15;
	}

	.fooled-gauge.empty .gauge-big-num {
		color: var(--ink-muted);
	}

	.gauge-caption {
		margin: var(--space-1) 0 0;
		font-family: var(--font-body);
		font-size: 1.02rem;
		color: var(--ink);
	}

	.fooled-gauge.empty .gauge-caption {
		color: var(--ink-muted);
	}

	.gauge-meta {
		margin: var(--space-1) 0 0;
		font-family: var(--font-mono);
		font-size: 0.72rem;
		color: var(--ink-muted);
		font-variant-numeric: tabular-nums;
	}
</style>
