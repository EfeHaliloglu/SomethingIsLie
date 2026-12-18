<script lang="ts">
	import { t } from '#lib/i18n/index.ts';

	interface Props {
		dwellMs: number[] | null;
	}

	let { dwellMs = null }: Props = $props();

	const summary = $derived.by(() => {
		if (!dwellMs || dwellMs.length !== 5) return null;
		const maxMs = Math.max(...dwellMs);
		if (maxMs <= 0) {
			return {
				maxIndex: 0,
				maxSeconds: 0,
				hasMeasuredDwell: false,
				secondsList: dwellMs.map(() => 0)
			};
		}
		const maxIndex = dwellMs.indexOf(maxMs);
		const secondsList = dwellMs.map((ms) => Math.round(ms / 1000));
		const maxSeconds = Math.max(1, Math.round(maxMs / 1000));
		return {
			maxIndex,
			maxSeconds,
			hasMeasuredDwell: true,
			secondsList
		};
	});
</script>

<section class="polygraph-summary" aria-labelledby="polygraph-heading">
	<h2 id="polygraph-heading" class="polygraph-heading">{t('polygraph.heading')}</h2>

	{#if summary && summary.hasMeasuredDwell}
		<p class="polygraph-finding">
			{t('polygraph.mostHesitated', {
				position: summary.maxIndex + 1,
				seconds: summary.maxSeconds
			})}
		</p>

		<div class="dwell-bars" aria-hidden="true">
			{#each summary.secondsList as sec, i (i)}
				{@const rawMs = dwellMs ? dwellMs[i] : 0}
				{@const maxMs = dwellMs ? Math.max(1, ...dwellMs) : 1}
				{@const pct = Math.max(4, Math.round((rawMs / maxMs) * 100))}
				<div class="dwell-col" class:peak={i === summary.maxIndex}>
					<div class="dwell-track">
						<div class="dwell-fill" style="height: {pct}%"></div>
					</div>
					<span class="dwell-num">#{i + 1}</span>
					<span class="dwell-sec">{t('polygraph.cardDwell', { seconds: sec })}</span>
				</div>
			{/each}
		</div>
	{:else}
		<p class="polygraph-finding muted">{t('polygraph.noDwell')}</p>
	{/if}
</section>

<style>
	.polygraph-summary {
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-left: 3px solid var(--red);
		border-radius: var(--radius);
		padding: var(--space-4) var(--space-5);
		box-shadow: var(--shadow-card);
	}

	.polygraph-heading {
		margin: 0 0 var(--space-1);
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 24;
		font-size: 1.15rem;
		font-weight: 600;
		color: var(--ink);
	}

	.polygraph-finding {
		margin: 0;
		font-family: var(--font-body);
		font-size: 1.02rem;
		color: var(--ink);
	}

	.polygraph-finding.muted {
		color: var(--ink-muted);
		font-size: 0.94rem;
	}

	.dwell-bars {
		margin-top: var(--space-3);
		padding-top: var(--space-3);
		border-top: 1px dashed var(--border-hairline);
		display: grid;
		grid-template-columns: repeat(5, 1fr);
		gap: var(--space-2);
	}

	.dwell-col {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 3px;
		font-family: var(--font-mono);
		font-variant-numeric: tabular-nums;
	}

	.dwell-track {
		width: 100%;
		max-width: 34px;
		height: 36px;
		background: var(--paper-recessed);
		border: 1px solid var(--border-hairline);
		display: flex;
		align-items: flex-end;
		padding: 2px;
	}

	.dwell-fill {
		width: 100%;
		background: var(--ink-muted);
	}

	.dwell-col.peak .dwell-fill {
		background: var(--red);
	}

	.dwell-num {
		font-size: 0.68rem;
		color: var(--ink-muted);
	}

	.dwell-col.peak .dwell-num {
		color: var(--red-text);
		font-weight: 600;
	}

	.dwell-sec {
		font-size: 0.72rem;
		color: var(--ink);
	}
</style>
