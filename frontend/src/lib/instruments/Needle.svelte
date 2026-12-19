<script lang="ts">
	import { t } from '#lib/i18n/index.ts';
	import { playTick } from '#lib/sound.svelte.ts';
	import { onMount } from 'svelte';

	interface Props {
		activeCard: number | null;
		cardCount?: number;
		sealed?: boolean;
	}

	let { activeCard = null, cardCount = 5, sealed = false }: Props = $props();

	let containerEl: HTMLDivElement | undefined = $state();
	let canvasEl: HTMLCanvasElement | undefined = $state();

	const MAX_TRACE_POINTS = 240;
	const TRACE_SAMPLE_INTERVAL_MS = 75; // ~13.3 Hz
	const STRIP_HEIGHT = 72;

	// Per-card recorded polygraph samples (normalized -1..1), non-reactive for 60fps perf
	let recordedTraces: number[][] = Array.from({ length: 5 }, () => []);
	let traceStepFactor: number[] = Array.from({ length: 5 }, () => 1);
	let traceSkipCounter: number[] = Array.from({ length: 5 }, () => 0);

	// Current prop mirrors readable inside rAF loop without Svelte reactivity overhead
	let currentActiveCard: number | null = null;
	let isSealed = false;

	$effect(() => {
		currentActiveCard = activeCard;
		isSealed = sealed;
	});

	$effect(() => {
		if (recordedTraces.length !== cardCount) {
			recordedTraces = Array.from({ length: cardCount }, () => []);
			traceStepFactor = Array.from({ length: cardCount }, () => 1);
			traceSkipCounter = Array.from({ length: cardCount }, () => 0);
		}
	});

	/** Returns a snapshot of recorded normalized traces (-1..1) per card. */
	export function traces(): number[][] {
		return recordedTraces.map((arr) => arr.slice());
	}

	function recordSample(cardIndex: number, sample: number): void {
		if (cardIndex < 0 || cardIndex >= recordedTraces.length) return;
		traceSkipCounter[cardIndex] += 1;
		if (traceSkipCounter[cardIndex] < traceStepFactor[cardIndex]) return;
		traceSkipCounter[cardIndex] = 0;

		const bucket = recordedTraces[cardIndex];
		bucket.push(Number(sample.toFixed(3)));

		// Decimate in half when full so the entire reading arc remains in <=240 points
		if (bucket.length >= MAX_TRACE_POINTS) {
			const decimated: number[] = [];
			for (let i = 0; i < bucket.length; i += 2) {
				decimated.push(bucket[i]);
			}
			recordedTraces[cardIndex] = decimated;
			traceStepFactor[cardIndex] *= 2;
		}
	}

	onMount(() => {
		const canvas = canvasEl;
		const container = containerEl;
		if (!canvas || !container) return;

		const ctx = canvas.getContext('2d');
		if (!ctx) return;

		let width = Math.max(300, container.clientWidth);
		let dpr = Math.min(window.devicePixelRatio || 1, 2);

		let reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
		let isVisible = !document.hidden;
		let isIntersecting = true;
		let rafId: number | null = null;

		// Theme palette read from CSS custom properties
		let palette = {
			paper: '#f2ede3',
			red: '#c8312b',
			gridMajor: 'rgba(200, 49, 43, 0.14)',
			gridMinor: 'rgba(200, 49, 43, 0.045)',
			stylus: '#4d4840'
		};

		function syncPalette(): void {
			const styles = getComputedStyle(document.documentElement);
			palette = {
				paper: styles.getPropertyValue('--paper-recessed').trim() || '#e9e2d3',
				red: styles.getPropertyValue('--red').trim() || '#c8312b',
				gridMajor: styles.getPropertyValue('--grid-major').trim() || 'rgba(200, 49, 43, 0.14)',
				gridMinor: styles.getPropertyValue('--grid-minor').trim() || 'rgba(200, 49, 43, 0.045)',
				stylus: styles.getPropertyValue('--ink-muted').trim() || '#524d44'
			};
		}

		// Ring buffer of normalized vertical positions (-1..1); index 0 is stylus tip, flows left -> right
		let sampleCount = Math.max(120, Math.floor(width / 2));
		let buffer = new Float32Array(sampleCount);
		let scrollGridOffset = 0;

		function seedInitialBuffer(buf: Float32Array): void {
			for (let i = 0; i < buf.length; i++) {
				const tVal = i * 0.085;
				buf[i] =
					Math.sin(tVal) * 0.14 +
					Math.sin(tVal * 2.4 + 0.6) * 0.07 +
					Math.sin(tVal * 5.2) * 0.03;
			}
		}
		if (!reducedMotion) {
			seedInitialBuffer(buffer);
		}

		// Mechanical needle spring physics
		let needlePos = 0;
		let needleVel = 0;
		let agitation = 0;
		let phase = 0;
		let lastTickPos = 0;

		// Pointer & scroll velocity tracking
		let lastPointerX: number | null = null;
		let lastPointerY: number | null = null;
		let lastPointerTime = 0;
		let lastScrollY = window.scrollY;
		let lastScrollTime = performance.now();

		// Performance degradation tracking
		let avgFrameMs = 16;
		let lowPowerMode = false;
		let lastFrameTime = performance.now();
		let lastRecordTime = performance.now();

		function resizeCanvas(): void {
			if (!canvas || !container) return;
			width = Math.max(240, Math.floor(container.clientWidth));
			dpr = Math.min(window.devicePixelRatio || 1, 2);
			canvas.width = Math.floor(width * dpr);
			canvas.height = Math.floor(STRIP_HEIGHT * dpr);
			canvas.style.width = `${width}px`;
			canvas.style.height = `${STRIP_HEIGHT}px`;

			const nextCount = Math.max(120, Math.floor(width / 2));
			if (nextCount !== sampleCount) {
				const nextBuf = new Float32Array(nextCount);
				if (!reducedMotion) seedInitialBuffer(nextBuf);
				nextBuf.set(buffer.subarray(0, Math.min(buffer.length, nextCount)));
				buffer = nextBuf;
				sampleCount = nextCount;
			}
			if (reducedMotion) {
				drawStatic();
			}
		}

		function drawGrid(context: CanvasRenderingContext2D, simple: boolean): void {
			context.fillStyle = palette.paper;
			context.fillRect(0, 0, width, STRIP_HEIGHT);

			const minorStep = 6;
			const majorStep = 30;
			const offsetX = scrollGridOffset % majorStep;

			if (!simple) {
				context.beginPath();
				context.strokeStyle = palette.gridMinor;
				context.lineWidth = 1;
				for (let x = offsetX % minorStep; x < width; x += minorStep) {
					const px = Math.round(x) + 0.5;
					context.moveTo(px, 0);
					context.lineTo(px, STRIP_HEIGHT);
				}
				for (let y = minorStep; y < STRIP_HEIGHT; y += minorStep) {
					const py = Math.round(y) + 0.5;
					context.moveTo(0, py);
					context.lineTo(width, py);
				}
				context.stroke();
			}

			context.beginPath();
			context.strokeStyle = palette.gridMajor;
			context.lineWidth = 1;
			for (let x = offsetX; x < width; x += majorStep) {
				const px = Math.round(x) + 0.5;
				context.moveTo(px, 0);
				context.lineTo(px, STRIP_HEIGHT);
			}
			// Center horizontal baseline + upper/lower guide rails
			const midY = Math.round(STRIP_HEIGHT / 2) + 0.5;
			context.moveTo(0, midY);
			context.lineTo(width, midY);
			context.moveTo(0, 12.5);
			context.lineTo(width, 12.5);
			context.moveTo(0, STRIP_HEIGHT - 12.5);
			context.lineTo(width, STRIP_HEIGHT - 12.5);
			context.stroke();
		}

		function drawStatic(): void {
			if (!ctx) return;
			ctx.save();
			ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
			drawGrid(ctx, false);

			const midY = STRIP_HEIGHT / 2;
			ctx.beginPath();
			ctx.strokeStyle = palette.red;
			ctx.lineWidth = 1.6;
			ctx.moveTo(0, midY);
			ctx.lineTo(width, midY);
			ctx.stroke();

			ctx.restore();
		}

		function stepAndDraw(now: number): void {
			if (!ctx) return;

			const elapsed = now - lastFrameTime;
			if (lowPowerMode && elapsed < 32) {
				rafId = requestAnimationFrame(stepAndDraw);
				return;
			}

			const frameStart = performance.now();
			const dt = Math.min(0.05, Math.max(0.004, elapsed / 1000));
			lastFrameTime = now;

			// Advance agitation & natural polygraph rhythm
			const restingOnCard = currentActiveCard !== null && !isSealed;
			const decayRate = restingOnCard ? 4.2 : 2.4;
			agitation = Math.max(0, agitation - agitation * decayRate * dt);

			phase += dt * (restingOnCard ? 7.2 : 9.4);
			const baseAmp = isSealed ? 0.07 : restingOnCard ? 0.18 : 0.26;
			const organicWave =
				Math.sin(phase) * baseAmp +
				Math.sin(phase * 2.37 + 0.8) * (baseAmp * 0.5) +
				Math.sin(phase * 5.3) * (baseAmp * 0.24);

			const spike =
				agitation > 0.02
					? (Math.sin(phase * 7.8) * 0.68 + (Math.random() - 0.5) * 0.95) * Math.min(0.95, agitation)
					: 0;

			const target = Math.max(-0.92, Math.min(0.92, organicWave + spike));

			// Damped harmonic stylus response
			const stiffness = 140;
			const damping = restingOnCard ? 16 : 12;
			const accel = (target - needlePos) * stiffness - needleVel * damping;
			needleVel += accel * dt;
			needlePos += needleVel * dt;
			needlePos = Math.max(-0.96, Math.min(0.96, needlePos));

			// Emit subtle polygraph click on meaningful agitated deflections
			if (!isSealed) {
				if (agitation > 0.12 && Math.abs(needlePos - lastTickPos) >= 0.22) {
					lastTickPos = needlePos;
					playTick();
				} else if (agitation <= 0.05) {
					lastTickPos = needlePos;
				}
			}

			// Shift buffer left -> right so fresh ink streams rightward from stylus nib
			const steps = lowPowerMode ? 2 : 1;
			for (let s = 0; s < steps; s++) {
				buffer.copyWithin(1, 0, sampleCount - 1);
				buffer[0] = needlePos;
			}
			scrollGridOffset = (scrollGridOffset + (lowPowerMode ? 1.8 : 0.95)) % 300;

			// Record per-card trace while a card is active and unsealed
			if (!isSealed && currentActiveCard !== null && now - lastRecordTime >= TRACE_SAMPLE_INTERVAL_MS) {
				lastRecordTime = now;
				recordSample(currentActiveCard, needlePos);
			}

			// Draw frame
			ctx.save();
			ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
			drawGrid(ctx, lowPowerMode);

			const stylusX = Math.max(22, Math.min(46, Math.floor(width * 0.06)));
			const midY = STRIP_HEIGHT / 2;
			const ampY = STRIP_HEIGHT * 0.38;
			const traceWidth = width - stylusX;
			const dx = traceWidth / Math.max(1, sampleCount - 1);

			// Stylus arm to the left of the nib
			const tipY = midY - buffer[0] * ampY;
			ctx.beginPath();
			ctx.strokeStyle = palette.stylus;
			ctx.lineWidth = 1.75;
			ctx.moveTo(0, midY);
			ctx.lineTo(stylusX - 2, tipY);
			ctx.stroke();

			// Red polygraph ink trace flowing left -> right
			ctx.beginPath();
			ctx.strokeStyle = palette.red;
			ctx.lineWidth = lowPowerMode ? 1.5 : 1.7;
			ctx.lineJoin = 'round';
			ctx.lineCap = 'round';
			ctx.moveTo(stylusX, tipY);
			for (let i = 1; i < sampleCount; i++) {
				const x = stylusX + i * dx;
				const y = midY - buffer[i] * ampY;
				ctx.lineTo(x, y);
			}
			ctx.stroke();

			// Fresh wet ink dot at stylus tip
			ctx.beginPath();
			ctx.fillStyle = palette.red;
			ctx.arc(stylusX, tipY, 2.3, 0, Math.PI * 2);
			ctx.fill();

			ctx.restore();

			// Track rolling frame cost to degrade gracefully when >25ms
			const drawDuration = performance.now() - frameStart;
			const totalFrameCost = Math.max(drawDuration, elapsed);
			avgFrameMs = avgFrameMs * 0.9 + totalFrameCost * 0.1;
			if (!lowPowerMode && avgFrameMs > 25) {
				lowPowerMode = true;
			}

			if (shouldRun()) {
				rafId = requestAnimationFrame(stepAndDraw);
			} else {
				rafId = null;
			}
		}

		function shouldRun(): boolean {
			return !reducedMotion && isVisible && isIntersecting;
		}

		function syncLoop(): void {
			if (shouldRun()) {
				if (rafId === null) {
					lastFrameTime = performance.now();
					rafId = requestAnimationFrame(stepAndDraw);
				}
			} else {
				if (rafId !== null) {
					cancelAnimationFrame(rafId);
					rafId = null;
				}
				if (reducedMotion) {
					drawStatic();
				}
			}
		}

		function onPointerMove(e: PointerEvent): void {
			if (reducedMotion || isSealed) return;
			const now = performance.now();
			if (lastPointerX !== null && lastPointerY !== null) {
				const dt = Math.max(8, now - lastPointerTime);
				const dist = Math.hypot(e.clientX - lastPointerX, e.clientY - lastPointerY);
				const velocity = dist / dt; // px/ms
				if (velocity > 0.25) {
					agitation = Math.min(1.0, agitation + Math.min(0.45, velocity * 0.28));
				}
			}
			lastPointerX = e.clientX;
			lastPointerY = e.clientY;
			lastPointerTime = now;
		}

		function onScroll(): void {
			if (reducedMotion || isSealed) return;
			const now = performance.now();
			const dt = Math.max(12, now - lastScrollTime);
			const dy = Math.abs(window.scrollY - lastScrollY);
			const velocity = dy / dt; // px/ms
			if (velocity > 0.12) {
				agitation = Math.min(1.0, agitation + Math.min(0.55, velocity * 0.35));
			}
			lastScrollY = window.scrollY;
			lastScrollTime = now;
		}

		function onVisibilityChange(): void {
			isVisible = !document.hidden;
			syncLoop();
		}

		const motionMq = window.matchMedia('(prefers-reduced-motion: reduce)');
		const onMotionChange = (ev: MediaQueryListEvent) => {
			reducedMotion = ev.matches;
			syncLoop();
		};
		motionMq.addEventListener('change', onMotionChange);

		const themeObserver = new MutationObserver(() => {
			syncPalette();
			if (reducedMotion) drawStatic();
		});
		themeObserver.observe(document.documentElement, {
			attributes: true,
			attributeFilter: ['data-theme']
		});

		const colorSchemeMq = window.matchMedia('(prefers-color-scheme: dark)');
		const onSchemeChange = () => {
			syncPalette();
			if (reducedMotion) drawStatic();
		};
		colorSchemeMq.addEventListener('change', onSchemeChange);

		const io = new IntersectionObserver(
			(entries) => {
				const entry = entries[0];
				isIntersecting = entry ? entry.isIntersecting : true;
				syncLoop();
			},
			{ threshold: 0.01 }
		);
		io.observe(container);

		const ro = new ResizeObserver(() => resizeCanvas());
		ro.observe(container);

		window.addEventListener('pointermove', onPointerMove, { passive: true });
		window.addEventListener('scroll', onScroll, { passive: true });
		document.addEventListener('visibilitychange', onVisibilityChange);

		syncPalette();
		resizeCanvas();
		syncLoop();

		return () => {
			if (rafId !== null) cancelAnimationFrame(rafId);
			window.removeEventListener('pointermove', onPointerMove);
			window.removeEventListener('scroll', onScroll);
			document.removeEventListener('visibilitychange', onVisibilityChange);
			motionMq.removeEventListener('change', onMotionChange);
			colorSchemeMq.removeEventListener('change', onSchemeChange);
			themeObserver.disconnect();
			io.disconnect();
			ro.disconnect();
		};
	});
</script>

<div
	class="needle-strip"
	bind:this={containerEl}
	role="img"
	aria-label={t('needle.ariaLabel')}
>
	<canvas bind:this={canvasEl} class="needle-canvas" aria-hidden="true"></canvas>
</div>

<style>
	.needle-strip {
		width: 100%;
		height: 72px;
		border-top: 1px solid var(--border-strong);
		border-bottom: 1px solid var(--border-strong);
		background: var(--paper-recessed);
		overflow: hidden;
		position: sticky;
		top: 0;
		z-index: 20;
	}

	.needle-canvas {
		display: block;
		width: 100%;
		height: 72px;
	}
</style>
