<script lang="ts">
	import TopBar from '#lib/components/TopBar.svelte';
	import { t } from '#lib/i18n/index.ts';
</script>

<svelte:head>
	<title>{t('backroom.pageTitle', { app: t('app.name') })}</title>
</svelte:head>

<div class="page-shell">
	<TopBar />

	<main class="desk">
		<article class="prose-sheet">
			<header class="sheet-head">
				<span class="kicker">{t('backroom.kicker')}</span>
				<h1 class="title">{t('backroom.heading')}</h1>
				<p class="lead">{t('backroom.lead')}</p>
			</header>

			<section class="prose-section" aria-labelledby="sec-sources">
				<h2 id="sec-sources">{t('backroom.sec1Title')}</h2>
				<p>{t('backroom.sec1P1')}</p>
				<p>
					{t('backroom.sec1P2Pre')}<code>oldid</code>{t('backroom.sec1P2Post')}
				</p>
			</section>

			<section class="prose-section" aria-labelledby="sec-truth">
				<h2 id="sec-truth">{t('backroom.sec2Title')}</h2>
				<p>{t('backroom.sec2P1')}</p>
				<p>
					{t('backroom.sec2P2Pre')}<strong>{t('backroom.sec2P2Strong')}</strong>{t('backroom.sec2P2Post')}
				</p>
			</section>

			<section class="prose-section" aria-labelledby="sec-lie">
				<h2 id="sec-lie">{t('backroom.sec3Title')}</h2>
				<p>{t('backroom.sec3P1')}</p>

				<div class="table-scroll">
					<table class="dossier-table">
						<thead>
							<tr>
								<th scope="col">{t('backroom.mutColType')}</th>
								<th scope="col">{t('backroom.mutColTruth')}</th>
								<th scope="col">{t('backroom.mutColLie')}</th>
							</tr>
						</thead>
						<tbody>
							<tr>
								<td><strong>{t('mutations.number')}</strong></td>
								<td>{t('backroom.mutNumberTruth')}</td>
								<td>{t('backroom.mutNumberLie')}</td>
							</tr>
							<tr>
								<td><strong>{t('mutations.date')}</strong></td>
								<td>{t('backroom.mutDateTruth')}</td>
								<td>{t('backroom.mutDateLie')}</td>
							</tr>
							<tr>
								<td><strong>{t('mutations.place')}</strong></td>
								<td>{t('backroom.mutPlaceTruth')}</td>
								<td>{t('backroom.mutPlaceLie')}</td>
							</tr>
							<tr>
								<td><strong>{t('mutations.person')}</strong></td>
								<td>{t('backroom.mutPersonTruth')}</td>
								<td>{t('backroom.mutPersonLie')}</td>
							</tr>
							<tr>
								<td><strong>{t('mutations.superlative')}</strong></td>
								<td>{t('backroom.mutSuperlativeTruth')}</td>
								<td>{t('backroom.mutSuperlativeLie')}</td>
							</tr>
							<tr>
								<td><strong>{t('mutations.cause')}</strong></td>
								<td>{t('backroom.mutCauseTruth')}</td>
								<td>{t('backroom.mutCauseLie')}</td>
							</tr>
						</tbody>
					</table>
				</div>
			</section>

			<section class="prose-section" aria-labelledby="sec-checks">
				<h2 id="sec-checks">{t('backroom.sec4Title')}</h2>
				<ul class="dossier-list">
					<li>
						<strong>{t('backroom.sec4Item1Lead')}</strong>
						{t('backroom.sec4Item1Body')}
					</li>
					<li>
						<strong>{t('backroom.sec4Item2Lead')}</strong>
						{t('backroom.sec4Item2Body')}
					</li>
					<li>
						<strong>{t('backroom.sec4Item3Lead')}</strong>
						<strong>{t('backroom.sec4Item3Strong')}</strong>
						{t('backroom.sec4Item3Post')}
					</li>
				</ul>
			</section>

			<section class="prose-section" aria-labelledby="sec-reports">
				<h2 id="sec-reports">{t('backroom.sec5Title')}</h2>
				<p>
					{t('backroom.sec5P1Pre')}<strong>{t('backroom.sec5P1Strong')}</strong>{t('backroom.sec5P1Post')}
				</p>
			</section>

			<section class="prose-section" aria-labelledby="sec-forbidden">
				<h2 id="sec-forbidden">{t('backroom.sec6Title')}</h2>
				<p>{t('backroom.sec6Intro')}</p>
				<ul class="dossier-list">
					<li>{t('backroom.sec6Ban1')}</li>
					<li>{t('backroom.sec6Ban2')}</li>
					<li>{t('backroom.sec6Ban3')}</li>
					<li>{t('backroom.sec6Ban4')}</li>
					<li>{t('backroom.sec6Ban5')}</li>
					<li>{t('backroom.sec6Ban6')}</li>
				</ul>
				<p>
					<strong>{t('backroom.sec6WhyStrong')}</strong>
					{t('backroom.sec6WhyMid')}<em>"{t('watermark')}"</em>{t('backroom.sec6WhyPost')}
				</p>
				<p class="muted-line">{t('backroom.sec6Allowed')}</p>
			</section>

			<section class="prose-section" aria-labelledby="sec-scoring">
				<h2 id="sec-scoring">{t('backroom.sec7Title')}</h2>
				<p>
					{t('backroom.sec7P1Pre')}<code>{t('backroom.sec7Formula')}</code>{t('backroom.sec7P1Mid1')}<code>pᵢ</code>{t('backroom.sec7P1Mid2')}<code>yᵢ</code>{t('backroom.sec7P1Post')}
				</p>
				<p>
					{t('backroom.sec7P2Pre')}<em>{t('backroom.sec7P2Em')}</em>{t('backroom.sec7P2Post')}
				</p>

				<div class="table-scroll">
					<table class="dossier-table compact">
						<thead>
							<tr>
								<th scope="col">{t('backroom.scoreColDist')}</th>
								<th scope="col">{t('backroom.scoreColHit')}</th>
								<th scope="col">{t('backroom.scoreColMiss')}</th>
							</tr>
						</thead>
						<tbody>
							<tr>
								<td>{t('backroom.scoreRow1')}</td>
								<td>100</td>
								<td>0</td>
							</tr>
							<tr>
								<td>{t('backroom.scoreRow2')}</td>
								<td>90</td>
								<td>40</td>
							</tr>
							<tr>
								<td>{t('backroom.scoreRow3')}</td>
								<td>60</td>
								<td>60</td>
							</tr>
						</tbody>
					</table>
				</div>

				<p>
					<strong>{t('backroom.sec7CalStrong')}</strong>{t('backroom.sec7CalMid1')}<code>A+</code>{t('backroom.sec7CalMid2')}<code>D</code>{t('backroom.sec7CalPost')}
				</p>
			</section>

			<section id="lisans" class="prose-section" aria-labelledby="sec-license">
				<h2 id="sec-license">{t('backroom.sec8Title')}</h2>
				<p>
					{t('backroom.sec8P1Pre')}<strong>{t('backroom.sec8P1Strong')}</strong>{t('backroom.sec8P1Mid')}<code>oldid</code>{t('backroom.sec8P1Post')}
				</p>
				<p>
					{t('backroom.sec8P2Pre')}<strong>{t('backroom.sec8P2Strong')}</strong>{t('backroom.sec8P2Post')}
				</p>
			</section>
		</article>
	</main>
</div>

<style>
	.page-shell {
		flex: 1;
		display: flex;
		flex-direction: column;
		overflow-x: clip;
	}

	.desk {
		flex: 1;
		width: 100%;
		max-width: 46rem;
		margin: 0 auto;
		padding: var(--space-5) var(--space-4) var(--space-8);
	}

	.prose-sheet {
		background: var(--paper-elevated);
		border: 1px solid var(--border-strong);
		border-radius: var(--radius);
		box-shadow: var(--shadow-card);
		padding: var(--space-7) var(--space-6);
	}

	.sheet-head {
		padding-bottom: var(--space-5);
		margin-bottom: var(--space-6);
		border-bottom: 2px solid var(--border-strong);
	}

	.kicker {
		display: block;
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 600;
		letter-spacing: 0.12em;
		color: var(--red-text);
		margin-bottom: 6px;
	}

	.title {
		margin: 0;
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 36;
		font-size: clamp(1.55rem, 4.2vw, 2.1rem);
		font-weight: 700;
		line-height: 1.18;
		color: var(--ink);
	}

	.lead {
		margin: var(--space-3) 0 0;
		font-family: var(--font-body);
		font-size: 1.12rem;
		line-height: 1.65;
		color: var(--ink-muted);
	}

	.prose-section {
		margin-top: var(--space-6);
		padding-top: var(--space-5);
		border-top: 1px dashed var(--border-hairline);
		scroll-margin-top: 24px;
	}

	.prose-section:first-of-type {
		margin-top: 0;
		padding-top: 0;
		border-top: none;
	}

	h2 {
		margin: 0 0 var(--space-3);
		font-family: var(--font-display);
		font-variation-settings: 'opsz' 28;
		font-size: 1.28rem;
		font-weight: 600;
		color: var(--ink);
		line-height: 1.3;
	}

	p {
		margin: 0 0 var(--space-3);
		font-family: var(--font-body);
		font-size: 1.05rem;
		line-height: 1.72;
		color: var(--ink);
	}

	p:last-child {
		margin-bottom: 0;
	}

	.muted-line {
		font-size: 0.96rem;
		color: var(--ink-muted);
	}

	code {
		font-family: var(--font-mono);
		font-size: 0.85em;
		padding: 1px 5px;
		background: var(--paper-recessed);
		border: 1px solid var(--border-hairline);
		border-radius: 2px;
	}

	.dossier-list {
		margin: 0 0 var(--space-3);
		padding-left: 1.25rem;
		display: flex;
		flex-direction: column;
		gap: var(--space-2);
		font-family: var(--font-body);
		font-size: 1.03rem;
		line-height: 1.66;
		color: var(--ink);
	}

	.table-scroll {
		margin: var(--space-4) 0;
		overflow-x: auto;
	}

	.dossier-table {
		width: 100%;
		border-collapse: collapse;
		font-family: var(--font-body);
		font-size: 0.96rem;
		background: var(--paper);
		border: 1px solid var(--border-strong);
	}

	.dossier-table th,
	.dossier-table td {
		padding: 9px 11px;
		border: 1px solid var(--border-hairline);
		text-align: left;
		vertical-align: top;
		line-height: 1.48;
	}

	.dossier-table th {
		font-family: var(--font-mono);
		font-size: 0.72rem;
		font-weight: 700;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--ink-muted);
		background: var(--paper-recessed);
	}

	.dossier-table.compact td:nth-child(2),
	.dossier-table.compact td:nth-child(3) {
		font-family: var(--font-mono);
		font-variant-numeric: tabular-nums;
		font-weight: 600;
	}

	@media (max-width: 600px) {
		.desk {
			padding: var(--space-4) var(--space-3) var(--space-7);
		}

		.prose-sheet {
			padding: var(--space-5) var(--space-4);
		}
	}
</style>
