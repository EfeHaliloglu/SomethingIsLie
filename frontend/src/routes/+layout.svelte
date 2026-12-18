<script lang="ts">
	import '#lib/styles/tokens.css';
	import favicon from '#lib/assets/favicon.svg';
	import { t } from '#lib/i18n/index.ts';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();
</script>

<svelte:head>
	<title>{t('app.name')}</title>
	<link rel="icon" href={favicon} />
</svelte:head>

{@render children()}
