<script lang="ts">
	import { t } from '#lib/i18n/index.ts';

	interface Props {
		setNumber: number;
		setDate: string;
		submissionId: string;
		revealed?: boolean;
		score?: number | null;
		calibrationGrade?: string | null;
	}

	let {
		setNumber,
		setDate,
		submissionId,
		revealed = false,
		score = null,
		calibrationGrade = null
	}: Props = $props();

	let feedback = $state<string | null>(null);
	let resetTimer: ReturnType<typeof setTimeout> | null = null;

	function buildHeadline(): string {
		if (revealed && score !== null) {
			const rounded = Math.round(score);
			if (calibrationGrade) {
				return t('share.revealedWithGrade', {
					number: setNumber,
					score: rounded,
					grade: calibrationGrade
				});
			}
			return t('share.revealedText', { number: setNumber, score: rounded });
		}
		return t('share.sealedText', { number: setNumber });
	}

	function buildShareUrl(): string {
		const origin = typeof window !== 'undefined' ? window.location.origin : '';
		return `${origin}/api/v1/share/${encodeURIComponent(setDate)}/${encodeURIComponent(submissionId)}`;
	}

	function showFeedback(message: string): void {
		feedback = message;
		if (resetTimer !== null) clearTimeout(resetTimer);
		resetTimer = setTimeout(() => {
			feedback = null;
			resetTimer = null;
		}, 2600);
	}

	async function handleShare(): Promise<void> {
		const headline = buildHeadline();
		const url = buildShareUrl();
		const fullText = `${headline}\n${url}`;

		if (typeof navigator !== 'undefined' && typeof navigator.share === 'function') {
			try {
				await navigator.share({
					title: `${t('app.name')} #${setNumber}`,
					text: headline,
					url
				});
				return;
			} catch (err) {
				if (err instanceof Error && err.name === 'AbortError') {
					return;
				}
				// Fall through to clipboard copy if Web Share failed
			}
		}

		if (typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
			try {
				await navigator.clipboard.writeText(fullText);
				showFeedback(t('share.copied'));
				return;
			} catch {
				// Fall through to textarea fallback
			}
		}

		// Legacy clipboard fallback
		try {
			const ta = document.createElement('textarea');
			ta.value = fullText;
			ta.setAttribute('readonly', '');
			ta.style.position = 'fixed';
			ta.style.left = '-9999px';
			document.body.appendChild(ta);
			ta.select();
			const ok = document.execCommand('copy');
			document.body.removeChild(ta);
			showFeedback(ok ? t('share.copied') : t('share.failed'));
		} catch {
			showFeedback(t('share.failed'));
		}
	}

	$effect(() => {
		return () => {
			if (resetTimer !== null) clearTimeout(resetTimer);
		};
	});
</script>

<div class="share-wrap">
	<button type="button" class="share-btn" onclick={() => void handleShare()}>
		<svg viewBox="0 0 20 20" width="15" height="15" aria-hidden="true" focusable="false">
			<path
				d="M14 6.2a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4ZM6 12.2a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4ZM14 18.2a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4Z"
				fill="none"
				stroke="currentColor"
				stroke-width="1.5"
			/>
			<path
				d="m7.9 8.8 4.2-3.2M7.9 11.2l4.2 3.2"
				fill="none"
				stroke="currentColor"
				stroke-width="1.5"
				stroke-linecap="round"
			/>
		</svg>
		<span>{t('share.button')}</span>
	</button>

	<span class="share-status" role="status" aria-live="polite">
		{feedback ?? ''}
	</span>
</div>

<style>
	.share-wrap {
		display: inline-flex;
		align-items: center;
		gap: var(--space-2);
	}

	.share-btn {
		display: inline-flex;
		align-items: center;
		gap: 7px;
		padding: 7px 14px;
		border: 1.5px solid var(--blue);
		border-radius: var(--radius);
		background: color-mix(in srgb, var(--blue) 9%, var(--paper-elevated));
		color: var(--blue);
		font-family: var(--font-mono);
		font-size: 0.78rem;
		font-weight: 600;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		cursor: pointer;
		transition:
			background-color 140ms ease,
			color 140ms ease;
	}

	.share-btn:hover {
		background: var(--blue);
		color: var(--on-blue);
	}

	.share-status {
		font-family: var(--font-mono);
		font-size: 0.74rem;
		font-weight: 500;
		color: var(--blue);
		min-height: 1em;
	}
</style>
