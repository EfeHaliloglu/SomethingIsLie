<script lang="ts">
	import { onMount } from 'svelte';

	interface Props {
		confidence: number;
		seed: number;
	}

	let { confidence = 0, seed = 1 }: Props = $props();

	let canvasEl: HTMLCanvasElement | undefined = $state();
	let themeTick = $state(0);

	interface BlobDef {
		edgeY: number; // 0..1 vertical anchor along right edge
		reachBias: number; // 0.65..1.15 how far inward this lobe reaches
		radiusBase: number; // relative radius
		phase: number;
	}

	function createBlobs(cardSeed: number): BlobDef[] {
		// Deterministic LCG per card so each statement has a unique ink bleed silhouette
		let s = (cardSeed * 1664525 + 1013904223) >>> 0;
		const next = () => {
			s = (s * 1664525 + 1013904223) >>> 0;
			return s / 4294967296;
		};

		return [
			{ edgeY: 0.2 + next() * 0.14, reachBias: 0.72 + next() * 0.25, radiusBase: 0.22 + next() * 0.08, phase: next() * 6.28 },
			{ edgeY: 0.44 + next() * 0.14, reachBias: 0.88 + next() * 0.25, radiusBase: 0.27 + next() * 0.08, phase: next() * 6.28 },
			{ edgeY: 0.68 + next() * 0.16, reachBias: 0.7 + next() * 0.28, radiusBase: 0.23 + next() * 0.08, phase: next() * 6.28 },
			{ edgeY: 0.34 + next() * 0.32, reachBias: 0.95 + next() * 0.2, radiusBase: 0.2 + next() * 0.07, phase: next() * 6.28 },
			{ edgeY: 0.5 + (next() - 0.5) * 0.5, reachBias: 0.6 + next() * 0.35, radiusBase: 0.18 + next() * 0.06, phase: next() * 6.28 }
		];
	}

	function drawStain(canvas: HTMLCanvasElement, amount: number, cardSeed: number): void {
		const ctx = canvas.getContext('2d');
		if (!ctx) return;

		const gridW = 96;
		const gridH = 44;
		if (canvas.width !== gridW || canvas.height !== gridH) {
			canvas.width = gridW;
			canvas.height = gridH;
		}

		ctx.clearRect(0, 0, gridW, gridH);
		if (amount <= 0) return;

		const isDark =
			document.documentElement.dataset.theme === 'dark' ||
			(document.documentElement.dataset.theme !== 'light' &&
				window.matchMedia('(prefers-color-scheme: dark)').matches);

		// Red polygraph ink RGB (#C8312B)
		const r = 200;
		const g = 49;
		const b = 43;
		const baseAlpha = isDark ? 0.24 : 0.17;
		const rimAlpha = isDark ? 0.34 : 0.26;

		// Normalize confidence (0..100) with gentle perceptual curve so small amounts are visible
		const norm = Math.pow(Math.max(0, Math.min(100, amount)) / 100, 0.82);
		const blobs = createBlobs(cardSeed);

		// Position metaballs spreading inward from right edge (x = 1.0 -> 0.08)
		const activeBlobs = blobs.map((blob, idx) => {
			const spread = norm * 0.84 * blob.reachBias;
			const cx = 1.02 - spread * (0.42 + idx * 0.11);
			const cy = blob.edgeY;
			const rad = (0.09 + norm * blob.radiusBase * 1.45) * (0.85 + 0.15 * Math.sin(blob.phase + norm * 3));
			return { cx, cy, r2: rad * rad, phase: blob.phase };
		});

		const img = ctx.createImageData(gridW, gridH);
		const data = img.data;
		const aspect = gridW / gridH;

		for (let py = 0; py < gridH; py++) {
			const ny = py / (gridH - 1);
			for (let px = 0; px < gridW; px++) {
				const nx = px / (gridW - 1);

				let field = 0;
				for (let i = 0; i < activeBlobs.length; i++) {
					const bl = activeBlobs[i];
					const dx = (nx - bl.cx) * aspect * 0.55;
					const dy = ny - bl.cy;
					const dist2 = dx * dx + dy * dy + 0.0008;
					field += bl.r2 / dist2;
				}

				// Deterministic paper-fiber edge roughness
				const grain =
					Math.sin(nx * 29 + cardSeed * 1.7) * Math.cos(ny * 23 + cardSeed * 2.3) * 0.09 +
					Math.sin((nx + ny) * 47 + cardSeed) * 0.05;
				const val = field + grain;

				if (val > 0.88) {
					const idx = (py * gridW + px) * 4;
					let alpha: number;
					if (val < 1.06) {
						// Soft anti-aliased capillary outer rim
						const edgeT = (val - 0.88) / 0.18;
						alpha = edgeT * rimAlpha;
					} else if (val < 1.24) {
						// Capillary coffee-ring ink border (slightly denser right inside edge)
						const rimT = (val - 1.06) / 0.18;
						alpha = rimAlpha * (1 - rimT) + baseAlpha * rimT;
					} else {
						// Interior wash, subtly stronger near the right source edge
						const edgeBoost = Math.max(0, (nx - 0.55) * 0.12);
						alpha = Math.min(0.32, baseAlpha + edgeBoost);
					}
					data[idx] = r;
					data[idx + 1] = g;
					data[idx + 2] = b;
					data[idx + 3] = Math.round(alpha * 255);
				}
			}
		}

		ctx.putImageData(img, 0, 0);
	}

	onMount(() => {
		const observer = new MutationObserver(() => {
			themeTick += 1;
		});
		observer.observe(document.documentElement, {
			attributes: true,
			attributeFilter: ['data-theme']
		});
		return () => observer.disconnect();
	});

	$effect(() => {
		// Subscribe to confidence, seed, and theme changes
		const c = confidence;
		const s = seed;
		void themeTick;
		if (canvasEl) {
			drawStain(canvasEl, c, s);
		}
	});
</script>

<canvas bind:this={canvasEl} class="ink-stain" aria-hidden="true"></canvas>

<style>
	.ink-stain {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		pointer-events: none;
		z-index: 0;
		border-radius: inherit;
	}
</style>
