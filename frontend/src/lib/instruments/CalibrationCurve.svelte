<script lang="ts">
	import { formatPercent, formatPercentPhrase, t } from '#lib/i18n/index.ts';

	interface Props {
		calibration: Record<string, [number, number]>;
	}

	let { calibration }: Props = $props();

	const LEFT = 48;
	const RIGHT = 338;
	const TOP = 20;
	const BOTTOM = 232;
	const WIDTH = RIGHT - LEFT;
	const HEIGHT = BOTTOM - TOP;

	function toX(pct: number): number {
		return LEFT + (pct / 100) * WIDTH;
	}

	function toY(pct: number): number {
		return BOTTOM - (pct / 100) * HEIGHT;
	}

	/**
	 * Deterministic slight hand-drawn wobble along a straight segment.
	 */
	function wobblyLine(
		x1: number,
		y1: number,
		x2: number,
		y2: number,
		segments: number,
		seed: number,
		amp = 0.85
	): string {
		const dx = x2 - x1;
		const dy = y2 - y1;
		const len = Math.hypot(dx, dy) || 1;
		const nx = -dy / len;
		const ny = dx / len;
		const pts: string[] = [`M ${x1.toFixed(1)} ${y1.toFixed(1)}`];

		for (let i = 1; i <= segments; i++) {
			const frac = i / segments;
			const bx = x1 + dx * frac;
			const by = y1 + dy * frac;
			const edgeFade = i === segments ? 0 : Math.sin(Math.PI * frac);
			const wave =
				Math.sin(i * 2.17 + seed * 1.31) * 0.65 + Math.cos(i * 1.13 - seed * 0.79) * 0.35;
			const offset = wave * amp * edgeFade;
			pts.push(`L ${(bx + nx * offset).toFixed(1)} ${(by + ny * offset).toFixed(1)}`);
		}
		return pts.join(' ');
	}

	/**
	 * Deterministic hand-drawn ballpoint circle with subtle organic irregularity.
	 */
	function wobblyRing(cx: number, cy: number, radius: number, seed: number): string {
		const steps = 18;
		const coords: Array<[number, number]> = [];
		for (let i = 0; i <= steps; i++) {
			// Overshoot by ~12 degrees so the loop closes like real pen ink
			const angle = (i / steps) * (Math.PI * 2 + 0.22) + seed * 0.37;
			const jitter =
				1 +
				(Math.sin(angle * 3 + seed * 1.9) * 0.055 + Math.cos(angle * 2 - seed * 1.1) * 0.04);
			const r = radius * jitter;
			coords.push([cx + Math.cos(angle) * r, cy + Math.sin(angle) * r]);
		}
		return coords
			.map(([x, y], idx) => `${idx === 0 ? 'M' : 'L'} ${x.toFixed(1)} ${y.toFixed(1)}`)
			.join(' ');
	}

	interface BucketPoint {
		key: string;
		low: number;
		high: number;
		midpoint: number;
		count: number;
		lies: number;
		actualPct: number;
		cx: number;
		cy: number;
		radius: number;
		ringPath: string;
	}

	const points = $derived.by<BucketPoint[]>(() => {
		const result: BucketPoint[] = [];
		for (let low = 0; low <= 90; low += 10) {
			const key = String(low);
			const raw = calibration[key];
			if (!raw || raw.length < 2) continue;
			const count = Number(raw[0] ?? 0);
			const lies = Number(raw[1] ?? 0);
			if (count <= 0) continue;

			const midpoint = low >= 90 ? 95 : low + 5;
			const actualPct = Math.max(0, Math.min(100, (lies / count) * 100));
			const cx = toX(midpoint);
			const cy = toY(actualPct);
			const radius = Math.max(5.5, Math.min(15.5, 4.2 + Math.sqrt(count) * 2.35));

			result.push({
				key,
				low,
				high: low === 90 ? 100 : low + 10,
				midpoint,
				count,
				lies,
				actualPct,
				cx,
				cy,
				radius,
				ringPath: wobblyRing(cx, cy, radius, low + 3)
			});
		}
		return result;
	});

	const connectorPath = $derived.by(() => {
		if (points.length < 2) return '';
		const segs: string[] = [];
		for (let i = 0; i < points.length - 1; i++) {
			const a = points[i];
			const b = points[i + 1];
			segs.push(wobblyLine(a.cx, a.cy, b.cx, b.cy, 6, i * 11 + 5, 0.75));
		}
		return segs.join(' ');
	});

	const summaryText = $derived.by(() => {
		if (points.length === 0) {
			return t('sicil.curveSummaryEmpty');
		}
		// Pick the most informative non-empty bucket (highest count, preferring non-zero buckets)
		let featured = points[0];
		for (const pt of points) {
			if (pt.count > featured.count || (pt.count === featured.count && pt.low > featured.low)) {
				featured = pt;
			}
		}
		const bucketNum = featured.low === 0 ? 5 : featured.low;
		const actualRounded = Math.round(featured.actualPct);
		return t('sicil.curveSummary', {
			bucket: bucketNum,
			actualPoss: formatPercentPhrase(actualRounded, 'possessive')
		});
	});

	// Precomputed deterministic static paths for grid, axes, and perfect-calibration diagonal
	const gridTicks = [0, 20, 40, 60, 80, 100];
	const hGridPaths = gridTicks.slice(1).map((pct, i) => ({
		pct,
		d: wobblyLine(LEFT, toY(pct), RIGHT, toY(pct), 10, i * 7 + 1, 0.5)
	}));
	const vGridPaths = gridTicks.slice(1).map((pct, i) => ({
		pct,
		d: wobblyLine(toX(pct), BOTTOM, toX(pct), TOP, 10, i * 13 + 3, 0.5)
	}));
	const xAxisPath = wobblyLine(LEFT, BOTTOM, RIGHT + 4, BOTTOM, 12, 41, 0.75);
	const yAxisPath = wobblyLine(LEFT, BOTTOM, LEFT, TOP - 4, 12, 53, 0.75);
	const diagonalPath = wobblyLine(LEFT, BOTTOM, RIGHT, TOP, 16, 71, 0.9);
</script>

<div class="curve-container">
	<div class="curve-frame" role="img" aria-label={summaryText}>
		<svg class="curve-svg" viewBox="0 0 360 280" aria-hidden="true" focusable="false">
			<!-- Hand-drawn light graph lines -->
			{#each hGridPaths as g (g.pct)}
				<path d={g.d} class="grid-line" />
			{/each}
			{#each vGridPaths as g (g.pct)}
				<path d={g.d} class="grid-line" />
			{/each}

			<!-- Perfect calibration dashed pencil diagonal -->
			<path d={diagonalPath} class="diagonal-line" />
			<text
				x={toX(64)}
				y={toY(70)}
				text-anchor="middle"
				transform="rotate(-36.4 {toX(64).toFixed(1)} {toY(70).toFixed(1)})"
				class="diagonal-label"
			>
				{t('sicil.curveDiagonalLabel')}
			</text>

			<!-- Hand-drawn ink axes -->
			<path d={xAxisPath} class="axis-line" />
			<path d={yAxisPath} class="axis-line" />

			<!-- Axis tick labels -->
			{#each gridTicks as pct (pct)}
				<text x={toX(pct)} y={BOTTOM + 16} text-anchor="middle" class="tick-label">{pct}</text>
				<text x={LEFT - 8} y={toY(pct) + 3.5} text-anchor="end" class="tick-label">{pct}</text>
			{/each}

			<!-- Axis titles -->
			<text x={(LEFT + RIGHT) / 2} y="270" text-anchor="middle" class="axis-title">
				{t('sicil.curveAxisX')}
			</text>
			<text
				x="14"
				y={(TOP + BOTTOM) / 2}
				text-anchor="middle"
				transform="rotate(-90 14 {(TOP + BOTTOM) / 2})"
				class="axis-title"
			>
				{t('sicil.curveAxisY')}
			</text>

			<!-- Connecting ballpoint pen ink line -->
			{#if connectorPath}
				<path d={connectorPath} class="pen-connector" />
			{/if}

			<!-- Blue ballpoint pen rings (non-empty buckets only) -->
			{#each points as pt (pt.key)}
				<g class="pen-point">
					<circle cx={pt.cx} cy={pt.cy} r={pt.radius} class="pen-fill" />
					<path d={pt.ringPath} class="pen-ring" />
					<circle cx={pt.cx} cy={pt.cy} r="1.8" class="pen-dot" />
				</g>
			{/each}

			{#if points.length === 0}
				<text x={(LEFT + RIGHT) / 2} y={toY(32)} text-anchor="middle" class="empty-note">
					{t('sicil.curveEmpty')}
				</text>
			{/if}
		</svg>
	</div>

	{#if points.length > 0}
		<p class="curve-summary">{summaryText}</p>
	{/if}

	<!-- Accessible data table for screen readers -->
	<table class="sr-only">
		<caption>{t('sicil.curveTableCaption')}</caption>
		<thead>
			<tr>
				<th scope="col">{t('sicil.curveColBucket')}</th>
				<th scope="col">{t('sicil.curveColCards')}</th>
				<th scope="col">{t('sicil.curveColLies')}</th>
				<th scope="col">{t('sicil.curveColRate')}</th>
			</tr>
		</thead>
		<tbody>
			{#if points.length === 0}
				<tr>
					<td colspan="4">{t('sicil.curveSummaryEmpty')}</td>
				</tr>
			{:else}
				{#each points as pt (pt.key)}
					<tr>
						<td>{formatPercent(pt.low)}–{formatPercent(pt.high)}</td>
						<td>{pt.count}</td>
						<td>{pt.lies}</td>
						<td>{formatPercent(Math.round(pt.actualPct))}</td>
					</tr>
				{/each}
			{/if}
		</tbody>
	</table>
</div>

<style>
	.curve-container {
		width: 100%;
	}

	.curve-frame {
		background: color-mix(in srgb, var(--paper) 62%, var(--paper-elevated));
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		padding: var(--space-3) var(--space-2) var(--space-2);
	}

	.curve-svg {
		display: block;
		width: 100%;
		max-width: 440px;
		height: auto;
		margin: 0 auto;
	}

	.grid-line {
		fill: none;
		stroke: var(--border-hairline);
		stroke-width: 0.85;
	}

	.axis-line {
		fill: none;
		stroke: var(--ink);
		stroke-width: 1.45;
		stroke-linecap: round;
	}

	.diagonal-line {
		fill: none;
		stroke: var(--ink-subtle);
		stroke-width: 1.25;
		stroke-dasharray: 5 4;
		stroke-linecap: round;
	}

	.diagonal-label {
		font-family: var(--font-mono);
		font-size: 8.5px;
		fill: var(--ink-subtle);
		letter-spacing: 0.04em;
	}

	.tick-label {
		font-family: var(--font-mono);
		font-size: 9px;
		fill: var(--ink-muted);
		font-variant-numeric: tabular-nums;
	}

	.axis-title {
		font-family: var(--font-mono);
		font-size: 9.5px;
		font-weight: 500;
		fill: var(--ink-muted);
		letter-spacing: 0.04em;
	}

	.pen-connector {
		fill: none;
		stroke: var(--blue);
		stroke-width: 1.25;
		stroke-linecap: round;
		opacity: 0.55;
	}

	.pen-fill {
		fill: color-mix(in srgb, var(--blue) 14%, transparent);
	}

	.pen-ring {
		fill: none;
		stroke: var(--blue);
		stroke-width: 1.9;
		stroke-linecap: round;
		stroke-linejoin: round;
	}

	.pen-dot {
		fill: var(--blue);
	}

	.empty-note {
		font-family: var(--font-body);
		font-size: 11px;
		font-style: italic;
		fill: var(--ink-muted);
		paint-order: stroke;
		stroke: var(--paper-elevated);
		stroke-width: 4px;
		stroke-linejoin: round;
	}

	.curve-summary {
		margin: var(--space-3) 0 0;
		font-family: var(--font-body);
		font-size: 0.98rem;
		color: var(--ink);
		line-height: 1.45;
	}
</style>
