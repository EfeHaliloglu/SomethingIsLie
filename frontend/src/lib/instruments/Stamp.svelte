<script lang="ts">
	import { t } from '#lib/i18n/index.ts';
	import gsap from 'gsap';
	import { onMount } from 'svelte';

	interface Props {
		dateLabel: string;
		animate?: boolean;
		shakeTarget?: HTMLElement | null;
	}

	let { dateLabel, animate = false, shakeTarget = null }: Props = $props();

	let stampEl: HTMLDivElement | undefined = $state();
	let bleedEl: HTMLDivElement | undefined = $state();
	let displaceEl: SVGFEDisplacementMapElement | undefined = $state();

	const label = $derived(t('stamp.sealed', { date: dateLabel }));

	onMount(() => {
		const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
		if (!animate || prefersReduced || !stampEl) return;

		const tl = gsap.timeline();

		// Rubber stamp slams down heavily from above with NO bounce (power4.in)
		tl.fromTo(
			stampEl,
			{
				scale: 2.25,
				y: -76,
				rotation: -9,
				opacity: 0
			},
			{
				scale: 1,
				y: 0,
				rotation: -3.2,
				opacity: 1,
				duration: 0.27,
				ease: 'power4.in',
				clearProps: 'y'
			}
		);

		// Single crisp desk jolt (~6px / 180ms) on impact
		if (shakeTarget) {
			tl.to(
				shakeTarget,
				{
					x: -4,
					y: 6,
					duration: 0.045,
					ease: 'none'
				},
				'>'
			)
				.to(shakeTarget, {
					x: 3,
					y: -3,
					duration: 0.055,
					ease: 'power1.out'
				})
				.to(shakeTarget, {
					x: 0,
					y: 0,
					duration: 0.08,
					ease: 'power2.out',
					clearProps: 'transform'
				});
		}

		// Ink bleeds slightly into the paper after rubber contact
		if (bleedEl) {
			tl.fromTo(
				bleedEl,
				{ opacity: 0, scale: 0.98 },
				{ opacity: 0.42, scale: 1.025, duration: 0.45, ease: 'power2.out' },
				'<0.02'
			);
		}

		if (displaceEl) {
			const proxy = { scale: 0.6 };
			tl.to(
				proxy,
				{
					scale: 2.3,
					duration: 0.48,
					ease: 'power2.out',
					onUpdate: () => {
						displaceEl?.setAttribute('scale', proxy.scale.toFixed(2));
					}
				},
				'<'
			);
		}

		return () => {
			tl.kill();
		};
	});
</script>

<div class="stamp-stage" role="status" aria-live="polite">
	<!-- Inline SVG filter for organic rubber-stamp ink soak -->
	<svg class="stamp-defs" width="0" height="0" aria-hidden="true" focusable="false">
		<defs>
			<filter id="gy-stamp-ink" x="-8%" y="-15%" width="116%" height="130%">
				<feTurbulence
					type="fractalNoise"
					baseFrequency="0.68"
					numOctaves="2"
					seed="7"
					result="noise"
				/>
				<feDisplacementMap
					bind:this={displaceEl}
					in="SourceGraphic"
					in2="noise"
					scale="2.1"
					xChannelSelector="R"
					yChannelSelector="G"
				/>
			</filter>
		</defs>
	</svg>

	<div class="stamp-body" bind:this={stampEl}>
		<div class="stamp-bleed" bind:this={bleedEl} aria-hidden="true"></div>
		<div class="stamp-outer">
			<div class="stamp-inner">
				<span class="stamp-text">{label}</span>
			</div>
		</div>
	</div>
</div>

<style>
	.stamp-stage {
		display: flex;
		justify-content: center;
		padding: var(--space-3) 0 var(--space-2);
		position: relative;
	}

	.stamp-defs {
		position: absolute;
		width: 0;
		height: 0;
		pointer-events: none;
	}

	.stamp-body {
		position: relative;
		display: inline-block;
		transform: rotate(-3.2deg);
		transform-origin: center center;
		will-change: transform, opacity;
	}

	.stamp-bleed {
		position: absolute;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		border: 3px solid var(--red);
		border-radius: 3px;
		color: transparent;
		filter: blur(2.2px);
		opacity: 0.34;
		pointer-events: none;
	}

	.stamp-outer {
		border: 3px solid var(--red);
		border-radius: 3px;
		padding: 3px;
		filter: url(#gy-stamp-ink);
		background: color-mix(in srgb, var(--red) 6%, transparent);
	}

	.stamp-inner {
		border: 1.5px solid var(--red);
		border-radius: 1px;
		padding: 8px 18px;
	}

	.stamp-text {
		display: block;
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 36;
		font-weight: 800;
		font-size: clamp(1.05rem, 3.6vw, 1.45rem);
		letter-spacing: 0.08em;
		line-height: 1.15;
		color: var(--red);
		text-transform: uppercase;
		white-space: nowrap;
	}
</style>
