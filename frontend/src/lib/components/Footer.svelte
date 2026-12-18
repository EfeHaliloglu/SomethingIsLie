<script lang="ts">
	import { t } from '#lib/i18n/index.ts';
</script>

<footer class="site-footer" aria-label={t('nav.footerAria')}>
	<div class="footer-inner">
		<a class="footer-link" href="/arka-oda">{t('footer.backroom')}</a>
		<span class="footer-sep" aria-hidden="true">·</span>
		<a class="footer-link" href="/kvkk">{t('footer.kvkk')}</a>
		<span class="footer-sep" aria-hidden="true">·</span>
		<a class="footer-link" href="/arka-oda#lisans">{t('footer.source')}</a>
	</div>
</footer>

<style>
	.site-footer {
		border-top: 1px solid var(--border-hairline);
		background: color-mix(in srgb, var(--paper-elevated) 84%, transparent);
		padding: var(--space-3) var(--space-4);
	}

	.footer-inner {
		max-width: 56rem;
		margin: 0 auto;
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: center;
		gap: var(--space-1) var(--space-2);
		font-family: var(--font-mono);
		font-size: 0.72rem;
		letter-spacing: 0.03em;
		color: var(--ink-subtle);
	}

	.footer-link {
		color: var(--ink-muted);
		text-decoration: none;
		padding: 2px 3px;
	}

	.footer-link:hover {
		color: var(--ink);
		text-decoration: underline;
		text-underline-offset: 3px;
	}

	.footer-sep {
		color: var(--ink-subtle);
		opacity: 0.7;
	}
</style>
