<script lang="ts">
	import { formatMutationType, t } from '#lib/i18n/index.ts';
	import { playTear } from '#lib/sound.svelte.ts';

	interface Props {
		lieText: string;
		trueText: string;
		whyPlausible: string | null;
		mutationType: string | null;
		position: number;
		seed: number;
		progress?: number;
	}

	let {
		lieText,
		trueText,
		whyPlausible = null,
		mutationType = null,
		position,
		seed = 1,
		progress = 1
	}: Props = $props();

	const SEGMENTS = 26;
	const EDGE_H = 16;

	interface TearGeometry {
		topClip: string;
		bottomClip: string;
		topPolyline: string;
		bottomPolyline: string;
		topFillPath: string;
		bottomFillPath: string;
	}

	// Deterministic jagged tear profile seeded from the set number
	const geometry = $derived.by<TearGeometry>(() => {
		let s = (Math.max(1, seed) * 1664525 + 1013904223) >>> 0;
		const next = () => {
			s = (s * 1664525 + 1013904223) >>> 0;
			return s / 4294967296;
		};

		const pts: Array<{ x: number; y: number }> = [];
		for (let i = 0; i <= SEGMENTS; i++) {
			const x = (i / SEGMENTS) * 100;
			let y: number;
			if (i === 0 || i === SEGMENTS) {
				y = 50 + (next() - 0.5) * 18;
			} else {
				// Alternate high/low teeth with seeded fiber jitter
				const tooth = i % 2 === 0 ? 1 : -1;
				const amp = 22 + next() * 22;
				y = Math.max(8, Math.min(92, 50 + tooth * amp * 0.65 + (next() - 0.5) * 16));
			}
			pts.push({ x: Number(x.toFixed(2)), y: Number(y.toFixed(2)) });
		}

		// Upper strip SVG viewBox is 0 0 100 EDGE_H
		const toSvgY = (pctY: number) => Number(((pctY / 100) * EDGE_H).toFixed(2));

		const topEdgePts = pts.map((p) => `${p.x} ${toSvgY(p.y)}`);
		const topFillPath = `M 0 0 L 100 0 L 100 ${toSvgY(pts[pts.length - 1].y)} ${pts
			.slice()
			.reverse()
			.map((p) => `L ${p.x} ${toSvgY(p.y)}`)
			.join(' ')} Z`;
		const topPolyline = topEdgePts.join(' ');

		const bottomFillPath = `M 0 ${EDGE_H} L 100 ${EDGE_H} L 100 ${toSvgY(pts[pts.length - 1].y)} ${pts
			.slice()
			.reverse()
			.map((p) => `L ${p.x} ${toSvgY(p.y)}`)
			.join(' ')} Z`;
		const bottomPolyline = topEdgePts.join(' ');

		// CSS clip-path polygons for the upper and lower paper deckle strips
		const topClip = `polygon(0% 0%, 100% 0%, ${pts
			.slice()
			.reverse()
			.map((p) => `${p.x}% ${p.y}%`)
			.join(', ')})`;
		const bottomClip = `polygon(${pts.map((p) => `${p.x}% ${p.y}%`).join(', ')}, 100% 100%, 0% 100%)`;

		return {
			topClip,
			bottomClip,
			topPolyline,
			bottomPolyline,
			topFillPath,
			bottomFillPath
		};
	});

	const clamped = $derived(Math.max(0, Math.min(1, progress)));
	const topTilt = $derived(-0.65 * clamped);
	const bottomTilt = $derived(0.85 * clamped);
	const truthOpacity = $derived(Math.max(0, Math.min(1, (clamped - 0.12) / 0.72)));
	const mutationLabel = $derived(formatMutationType(mutationType));

	// Fire tear sound once when tearing begins (or once on immediate reduced-motion reveal)
	let tearSoundPlayed = false;
	$effect(() => {
		if (clamped === 0) {
			tearSoundPlayed = false;
		} else if (!tearSoundPlayed) {
			tearSoundPlayed = true;
			playTear();
		}
	});
</script>

<div class="tear-reveal" data-tear-progress={clamped.toFixed(2)}>
	<!-- Upper torn paper half containing the disproven lie statement -->
	<div class="torn-upper" style="transform: rotate({topTilt.toFixed(2)}deg);">
		<div class="lie-sheet">
			<p class="lie-text">
				{lieText}<sup class="footnote-ref">{position}</sup>
			</p>
		</div>
		<div class="deckle-strip deckle-bottom" style="clip-path: {geometry.topClip};" aria-hidden="true">
			<svg
				class="deckle-svg"
				viewBox="0 0 100 {EDGE_H}"
				preserveAspectRatio="none"
				aria-hidden="true"
				focusable="false"
			>
				<path d={geometry.topFillPath} class="deckle-fill-upper" />
				<polyline points={geometry.topPolyline} fill="none" class="deckle-fiber" />
			</svg>
		</div>
	</div>

	<!-- Revealed truth sheet tucked beneath the torn seam -->
	<div
		class="truth-pocket"
		style="grid-template-rows: {clamped > 0.01 ? `${clamped}fr` : '0fr'}; opacity: {truthOpacity};"
		aria-hidden={clamped < 0.05 ? 'true' : undefined}
	>
		<div class="truth-pocket-inner">
			<div class="truth-card">
				<div class="truth-header">
					<span class="truth-label">{t('reveal.truthHeading')}</span>
					{#if mutationLabel}
						<span class="mutation-pill">{mutationLabel}</span>
					{/if}
				</div>
				<p class="truth-text">{trueText}</p>
				{#if whyPlausible}
					<div class="plausible-box">
						<span class="plausible-heading">{t('reveal.whyPlausible')}</span>
						<p class="plausible-text">{whyPlausible}</p>
					</div>
				{/if}
			</div>
		</div>
	</div>

	<!-- Lower torn paper scrap separating downward -->
	<div
		class="torn-lower"
		style="transform: translateY({(clamped * 3).toFixed(1)}px) rotate({bottomTilt.toFixed(2)}deg);"
		aria-hidden="true"
	>
		<div class="deckle-strip deckle-top" style="clip-path: {geometry.bottomClip};">
			<svg
				class="deckle-svg"
				viewBox="0 0 100 {EDGE_H}"
				preserveAspectRatio="none"
				aria-hidden="true"
				focusable="false"
			>
				<path d={geometry.bottomFillPath} class="deckle-fill-lower" />
				<polyline points={geometry.bottomPolyline} fill="none" class="deckle-fiber" />
			</svg>
		</div>
		<div class="lower-scrap-body"></div>
	</div>
</div>

<style>
	.tear-reveal {
		display: flex;
		flex-direction: column;
		position: relative;
	}

	.torn-upper {
		position: relative;
		z-index: 2;
		transform-origin: left center;
		will-change: transform;
	}

	.lie-sheet {
		background: color-mix(in srgb, var(--red) 5%, var(--paper-elevated));
		padding: var(--space-2) var(--space-3) var(--space-3);
		border-left: 3px solid var(--red);
	}

	.lie-text {
		margin: 0;
		font-family: var(--font-body);
		font-size: 1.14rem;
		line-height: 1.62;
		color: var(--ink);
		text-decoration: line-through;
		text-decoration-color: color-mix(in srgb, var(--red) 60%, transparent);
		text-decoration-thickness: 1.5px;
	}

	.footnote-ref {
		font-family: var(--font-mono);
		font-size: 0.72em;
		font-weight: 600;
		color: var(--red-text);
		margin-left: 2px;
		text-decoration: none;
		display: inline-block;
	}

	.deckle-strip {
		width: 100%;
		height: 14px;
		overflow: hidden;
		line-height: 0;
	}

	.deckle-svg {
		display: block;
		width: 100%;
		height: 100%;
	}

	.deckle-fill-upper {
		fill: color-mix(in srgb, var(--red) 5%, var(--paper-elevated));
	}

	.deckle-fill-lower {
		fill: var(--paper-elevated);
	}

	.deckle-fiber {
		stroke: var(--border-strong);
		stroke-width: 1.25;
		vector-effect: non-scaling-stroke;
	}

	.truth-pocket {
		display: grid;
		transition: none;
		overflow: hidden;
		margin: -2px 0;
		z-index: 1;
	}

	.truth-pocket-inner {
		min-height: 0;
		overflow: hidden;
	}

	.truth-card {
		background: var(--paper-recessed);
		border: 1px solid var(--border-strong);
		border-left: 3px solid var(--blue);
		border-radius: var(--radius);
		padding: var(--space-4) var(--space-4);
		margin: var(--space-2) 0;
	}

	.truth-header {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-2);
		margin-bottom: var(--space-2);
	}

	.truth-label {
		font-family: var(--font-mono);
		font-size: 0.78rem;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--blue);
	}

	.mutation-pill {
		font-family: var(--font-mono);
		font-size: 0.68rem;
		font-weight: 500;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		padding: 2px 7px;
		border: 1px solid var(--border-hairline);
		border-radius: var(--radius);
		color: var(--ink-muted);
		background: var(--paper-elevated);
	}

	.truth-text {
		margin: 0;
		font-family: var(--font-body);
		font-size: 1.08rem;
		line-height: 1.6;
		color: var(--ink);
		font-weight: 500;
	}

	.plausible-box {
		margin-top: var(--space-3);
		padding-top: var(--space-2);
		border-top: 1px dashed var(--border-hairline);
	}

	.plausible-heading {
		display: block;
		font-family: var(--font-mono);
		font-size: 0.7rem;
		font-weight: 600;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--ink-muted);
		margin-bottom: 4px;
	}

	.plausible-text {
		margin: 0;
		font-family: var(--font-body);
		font-size: 0.94rem;
		line-height: 1.52;
		color: var(--ink-muted);
	}

	.torn-lower {
		position: relative;
		z-index: 2;
		transform-origin: right center;
		will-change: transform;
	}

	.lower-scrap-body {
		height: 10px;
		background: var(--paper-elevated);
		border-bottom: 1px solid var(--border-hairline);
		box-shadow: 0 2px 4px rgba(0, 0, 0, 0.06);
	}

	@media (max-width: 480px) {
		.lie-text {
			font-size: 1.06rem;
		}

		.truth-card {
			padding: var(--space-3);
		}
	}
</style>
