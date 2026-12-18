<script lang="ts">
	import { t } from '#lib/i18n/index.ts';

	interface Props {
		position: number;
		samples: number[];
		dwellMs: number | null;
	}

	let { position, samples = [], dwellMs = null }: Props = $props();

	const W = 280;
	const H = 32;

	const hasTrace = $derived(samples.length >= 2);
	const dwellSeconds = $derived(
		dwellMs !== null ? Math.max(0, Math.round(dwellMs / 1000)) : null
	);

	const points = $derived.by(() => {
		if (samples.length < 2) return '';
		const mid = H / 2;
		const amp = H * 0.42;
		const peak = Math.max(0.28, ...samples.map((s) => Math.abs(s)));
		const gain = Math.min(2.6, 0.85 / peak);
		const step = W / (samples.length - 1);
		return samples
			.map((v, i) => {
				const x = (i * step).toFixed(1);
				const y = (mid - Math.max(-1, Math.min(1, v * gain)) * amp).toFixed(1);
				return `${x},${y}`;
			})
			.join(' ');
	});
</script>

{#if hasTrace || dwellSeconds !== null}
	<div class="card-trace">
		<div class="trace-meta">
			<span class="trace-label">{t('polygraph.cardTraceLabel')}</span>
			{#if dwellSeconds !== null}
				<span class="trace-dwell">{t('polygraph.cardDwell', { seconds: dwellSeconds })}</span>
			{/if}
		</div>
		{#if hasTrace}
			<svg
				class="trace-svg"
				viewBox="0 0 {W} {H}"
				preserveAspectRatio="none"
				role="img"
				aria-label={t('needle.traceAriaLabel', { position })}
			>
				<line x1="0" y1={H / 2} x2={W} y2={H / 2} class="baseline" />
				<polyline {points} fill="none" class="trace-line" />
			</svg>
		{/if}
	</div>
{/if}

<style>
	.card-trace {
		margin-top: var(--space-3);
		padding-top: var(--space-2);
		border-top: 1px dashed var(--border-hairline);
		display: flex;
		flex-direction: column;
		gap: var(--space-1);
	}

	.trace-meta {
		display: flex;
		align-items: center;
		justify-content: space-between;
		font-family: var(--font-mono);
		font-size: 0.7rem;
		letter-spacing: 0.05em;
		text-transform: uppercase;
		color: var(--ink-muted);
	}

	.trace-dwell {
		font-variant-numeric: tabular-nums;
		color: var(--ink);
		font-weight: 500;
	}

	.trace-svg {
		width: 100%;
		height: 30px;
		display: block;
		background: var(--paper-recessed);
		border: 1px solid var(--border-hairline);
		border-radius: 1px;
	}

	.baseline {
		stroke: var(--grid-major);
		stroke-width: 1;
	}

	.trace-line {
		stroke: var(--red);
		stroke-width: 1.4;
		stroke-linejoin: round;
		stroke-linecap: round;
	}
</style>
