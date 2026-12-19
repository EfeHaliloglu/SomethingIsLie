<script lang="ts">
	import { afterNavigate, goto, onNavigate } from '$app/navigation';
	import { page } from '$app/state';
	import '#lib/styles/fonts.css';
	import '#lib/styles/tokens.css';
	import { hasAccessToken, refresh } from '#lib/api/client.ts';
	import favicon from '#lib/assets/favicon.svg';
	import Footer from '#lib/components/Footer.svelte';
	import { isLocale, localeState, setLocale, t } from '#lib/i18n/index.ts';
	import { initPolygraphPref } from '#lib/polygraph.svelte.ts';
	import { initSound } from '#lib/sound.svelte.ts';
	import { initTheme } from '#lib/theme.svelte.ts';
	import { onMount } from 'svelte';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();

	onNavigate(({ to }) => {
		const urlLang = to?.url.searchParams.get('lang');
		if (isLocale(urlLang) && localeState.locale !== urlLang) {
			setLocale(urlLang);
		}
	});

	afterNavigate(({ to }) => {
		const url = to?.url;
		if (!url) return;
		const urlLang = url.searchParams.get('lang');
		if (isLocale(urlLang)) {
			if (localeState.locale !== urlLang) {
				setLocale(urlLang);
			}
			const cleaned = new URL(url);
			cleaned.searchParams.delete('lang');
			void goto(cleaned, { state: page.state, shallow: true, replace: true });
		}
	});

	onMount(() => {
		document.documentElement.lang = localeState.locale;
		initPolygraphPref();
		const stopSound = initSound();
		const stopTheme = initTheme();
		if (!hasAccessToken()) {
			void refresh();
		}
		return () => {
			stopSound();
			stopTheme();
		};
	});
</script>

<svelte:head>
	<title>{t('app.name')}</title>
	<link rel="icon" href={favicon} />
</svelte:head>

<div class="app-root">
	<div class="app-content">
		{@render children()}
	</div>
	<Footer />
</div>

<style>
	.app-root {
		min-height: 100dvh;
		display: flex;
		flex-direction: column;
	}

	.app-content {
		flex: 1;
		display: flex;
		flex-direction: column;
	}
</style>
