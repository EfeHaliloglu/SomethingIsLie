<script lang="ts">
	import { t } from '#lib/i18n/index.ts';
	import { playStamp } from '#lib/sound.svelte.ts';
	import gsap from 'gsap';
	import { onMount } from 'svelte';

	interface Props {
		dateLabel?: string;
		text?: string;
		tone?: 'red' | 'blue';
		size?: 'md' | 'sm';
		inline?: boolean;
		animate?: boolean;
		announce?: boolean;
		tilt?: number;
		shakeTarget?: HTMLElement | null;
	}

	let {
		dateLabel = '',
		text,
		tone = 'red',
		size = 'md',
		inline = false,
		animate = false,
		announce = true,
		tilt = -3.2,
		shakeTarget = null
	}: Props = $props();

	const uid = $props.id();
	const filterId = $derived(`gy-stamp-ink-${uid}`);

	let stampEl: HTMLDivElement | undefined = $state();
	let bleedEl: HTMLDivElement | undefined = $state();
	let displaceEl: SVGFEDisplacementMapElement | undefined = $state();

	const label = $derived(text ?? t('stamp.sealed', { date: dateLabel }));

	onMount(() => {
		if (!animate) return;
		const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
		if (prefersReduced || !stampEl) {
			playStamp();
			return;
		}

		const tl = gsap.timeline();

		// Rubber stamp slams down heavily from above with NO bounce (power4.in)
		tl.fromTo(
			stampEl,
			{
				scale: 2.25,
				y: -76,
				rotation: tilt - 6,
				opacity: 0
			},
			{
				scale: 1,
				y: 0,
				rotation: tilt,
				opacity: 1,
				duration: 0.27,
				ease: 'power4.in',
				clearProps: 'y'
			}
		);

		// Play thud right on impact
		tl.call(() => playStamp(), [], '>');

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

<div
	class="stamp-stage"
	class:inline
	class:tone-blue={tone === 'blue'}
	class:size-sm={size === 'sm'}
	role={announce ? 'status' : undefined}
	aria-live={announce ? 'polite' : undefined}
>
	<!-- Inline SVG filter for organic rubber-stamp ink soak -->
	<svg class="stamp-defs" width="0" height="0" aria-hidden="true" focusable="false">
		<defs>
			<filter id={filterId} x="-8%" y="-15%" width="116%" height="130%">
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

	<div class="stamp-body" style="--stamp-tilt: {tilt}deg;" bind:this={stampEl}>
		<div class="stamp-bleed" bind:this={bleedEl} aria-hidden="true"></div>
		<div class="stamp-outer" style="filter: url(#{filterId});">
			<div class="stamp-inner">
				<span class="stamp-text">{label}</span>
			</div>
		</div>
	</div>
</div>

<style>
	.stamp-stage {
		--stamp-border: var(--red);
		--stamp-ink: var(--red-text);
		display: flex;
		justify-content: center;
		padding: var(--space-3) 0 var(--space-2);
		position: relative;
	}

	.stamp-stage.inline {
		display: inline-flex;
		padding: 0;
	}

	.stamp-stage.tone-blue {
		--stamp-border: var(--blue);
		--stamp-ink: var(--blue);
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
		transform: rotate(var(--stamp-tilt, -3.2deg));
		transform-origin: center center;
		will-change: transform, opacity;
	}

	.stamp-bleed {
		position: absolute;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		border: 3px solid var(--stamp-border);
		border-radius: 3px;
		color: transparent;
		filter: blur(2.2px);
		opacity: 0.34;
		pointer-events: none;
	}

	.stamp-outer {
		border: 3px solid var(--stamp-border);
		border-radius: 3px;
		padding: 3px;
		background: color-mix(in srgb, var(--stamp-border) 6%, transparent);
	}

	.stamp-inner {
		border: 1.5px solid var(--stamp-border);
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
		color: var(--stamp-ink);
		text-transform: uppercase;
		white-space: nowrap;
	}

	.stamp-stage.size-sm .stamp-bleed {
		border-width: 2px;
	}

	.stamp-stage.size-sm .stamp-outer {
		border-width: 2px;
		padding: 2px;
	}

	.stamp-stage.size-sm .stamp-inner {
		border-width: 1px;
		padding: 3px 10px;
	}

	.stamp-stage.size-sm .stamp-text {
		font-size: 0.88rem;
		letter-spacing: 0.1em;
	}
</style>
