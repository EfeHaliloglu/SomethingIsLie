<script lang="ts">
	import { t } from '#lib/i18n/index.ts';
</script>

<main class="desk">
	<h1>{t('app.name')}</h1>
	<p class="prompt">{t('today.prompt')}</p>
</main>

<style>
	.desk {
		max-width: 40rem;
		margin: 0 auto;
		padding: var(--space-8) var(--space-4);
	}

	h1 {
		margin: 0 0 var(--space-3);
		font-family: var(--font-display);
		font-size: clamp(2rem, 5vw, 3rem);
		font-weight: 600;
		letter-spacing: -0.02em;
		color: var(--ink);
	}

	.prompt {
		margin: 0;
		font-family: var(--font-mono);
		font-size: 0.95rem;
		color: var(--red);
		letter-spacing: 0.02em;
	}
</style>
