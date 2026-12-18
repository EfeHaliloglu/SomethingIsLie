# Görev: F0 frontend iskeleti (Günün Yalanı)

Proje kökü: E:\SomethingIsWrong. Bağlam için docs/ROADMAP.md'nin "Frontend konsepti" ve "Klasör yapısı" bölümlerini oku.
YALNIZCA `frontend/` klasörünü oluştur ve içinde çalış. Başka hiçbir dosyaya dokunma. git komutu çalıştırma.

## Yapılacaklar
1. `frontend/` içinde SvelteKit projesi (Svelte 5, TypeScript, pnpm). Etkileşimsiz kurulum kullan (ör. `pnpm dlx sv create frontend --template minimal --types ts --no-add-ons --install pnpm` ya da elle package.json yaz). Prettier/ESLint ekleme.
2. `@sveltejs/adapter-static` kullan: `fallback: 'index.html'` (SPA modu; /dosya/[tarih] gibi dinamik yollar için). `src/routes/+layout.ts` içinde `export const ssr = false; export const prerender = false;`.
3. `vite.config.ts`: dev sunucusunda `/api` isteklerini `http://localhost:8000`'e proxy'le.
4. `gsap` bağımlılığını ekle (henüz kullanma).
5. `src/lib/styles/tokens.css`: CSS değişkenleri —
   - açık: `--paper:#F2EDE3; --ink:#1B1A17; --red:#C8312B; --blue:#2D4B8E; --grid: rgba(200,49,43,0.12)`
   - `[data-theme="dark"]` ve `@media (prefers-color-scheme: dark)` (data-theme="light" değilse): `--paper:#16150F; --ink:#EDE6D6; --grid: rgba(214,160,60,0.14)`, kırmızı aynı.
   - yazı tipi değişkenleri: `--font-display: 'Fraunces', Georgia, serif; --font-body: 'Newsreader', Georgia, serif; --font-mono: 'IBM Plex Mono', ui-monospace, monospace;` (font dosyaları sonraki fazda eklenecek)
   - aralık ölçeği `--space-1..--space-8` (4px tabanlı), `--radius: 2px`.
   - `body`: paper zemin, ink metin, milimetrik ızgara arka planı (repeating-linear-gradient ile 1mm ince + 10mm kalın çizgiler, --grid rengiyle).
   - `@media (prefers-reduced-motion: reduce)` için `*{animation-duration:0.001ms!important;transition-duration:0.001ms!important}`.
6. `src/lib/i18n/tr.json` ve `src/lib/i18n/index.ts`: `t(key: string): string` (nokta yollu anahtarlar, ör. `t('today.prompt')`). Başlangıç anahtarları: `app.name`="Günün Yalanı", `today.prompt`="Biri yalan. Hangisi?", `today.seal`="Mühürle", `nav.today`="Bugün", `nav.archive`="Arşiv", `nav.record`="Sicil", `nav.backroom`="Arka oda", `watermark`="Bu kartlardan biri yalan · gununyalani".
7. `src/routes/+layout.svelte`: tokens.css'i import et, `<html lang="tr">` (app.html'de), başlık t('app.name').
8. `src/routes/+page.svelte`: geçici ekran — başlık ve `t('today.prompt')` metni. Mor gradyan, emoji, cam efekti YOK.
9. `package.json` scriptleri: `dev`, `build`, `preview`, `check` (`svelte-kit sync && svelte-check --tsconfig ./tsconfig.json`).
10. `pnpm install`, `pnpm check` ve `pnpm build` çalıştır; ikisi de hatasız bitmeli. Bitmezse düzelt.

## Bitince
Kısa rapor: oluşturulan dosyalar, `pnpm check` ve `pnpm build` çıktısının son satırları.
