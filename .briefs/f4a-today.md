# Görev: F4a — "Yalan Makinesi" arayüzü: Bugün ekranı (Günün Yalanı)

Çalışma klasörü: **E:\SomethingIsWrong-f4** (ayrı git worktree, dal `faz/f4-arayuz`). YALNIZCA `frontend/` altında çalış. git komutu çalıştırma. `backend/`'e dokunma.
ÖNCE OKU: `docs/ROADMAP.md` → "Oyun mekaniği", "Frontend konsepti: Yalan Makinesi" (tamamı), "Ajana kurallar". Bu belge tasarımın kaynağıdır; aşağıdaki maddeler onu somutlaştırır.

## Ortam
- Gerçek API çalışıyor: `http://127.0.0.1:8077` (Vite `/api` proxy'si zaten oraya gidiyor). Kontrol: `curl http://127.0.0.1:8077/api/v1/sets/today`.
- SvelteKit 3 + Svelte 5 (runes) + TS strict + adapter-static (SPA, `ssr=false`). pnpm. Mevcut: `src/lib/styles/tokens.css`, `src/lib/i18n/{tr.json,index.ts}`.
- Yasak: hazır UI kütüphanesi (Tailwind, shadcn, Material, vb.), mor gradyan, cam efekti, emoji, "AI" rozeti. Hareket için GSAP + canvas + CSS. Tüm arayüz metinleri `tr.json`'da.

## API sözleşmesi (prefix `/api/v1`, aynı origin, çerezler otomatik)
- `POST /guests` → 201/200 `{guest_id}`; HttpOnly `gy_guest` çerezi yazar. Uygulama açılışında oturum yoksa bir kez çağır.
- `GET /sets/today` → `{number, date:"YYYY-MM-DD", revealed:false, reveal_at:"...Z", cards:[{position,text,category}], submission: {confidences:number[5], dwell_ms:number[5]|null, submitted_at} | null}`; 404 = bugün dosya yok.
- `POST /sets/today/submission` gövde `{confidences:[5 tam sayı, toplam 100], dwell_ms?:[5 tam sayı ms]}` → 201 `{confidences, dwell_ms, submitted_at}`; 409 = zaten mühürlendi; 401 = kimlik yok (misafir oluştur, bir kez tekrar dene); 422 = geçersiz.
- `POST /auth/login`, `POST /auth/register` gövde `{username,password}` → `{access_token, token_type, expires_in, user:{id,username,role,polygraph_opt_in,created_at}}` (refresh token HttpOnly çerezde, Path=/api/v1/auth). `POST /auth/refresh` (gövdesiz) → aynı biçim ya da 401. `POST /auth/logout` (Bearer). Bu fazda giriş EKRANI yok; sadece istemci katmanı.
- `GET /me` (Bearer) → user.

## 1. Yazı tipleri ve doku
- `@fontsource-variable/fraunces` (opsz ekseni dahil: `@fontsource-variable/fraunces/opsz.css` ya da full), `@fontsource-variable/newsreader`, `@fontsource/ibm-plex-mono` (400, 500, 600). Sadece `latin` + `latin-ext` alt kümeleri (Türkçe ş, ğ, ı, İ için latin-ext şart). Dosyalar paketle birlikte kendi origin'imizden servis edilir.
- `tokens.css`'i incelt: milimetrik ızgarada 1 mm çizgiler 10 mm çizgilerden belirgin biçimde daha soluk olsun. Kağıt dokusu: inline SVG `feTurbulence` filtresiyle çok hafif gren (body arka planına `background-image: url("data:image/svg+xml,...")` olarak). Kontrast WCAG AA.
- "Karanlık oda" anahtarı (sağ üst): `document.documentElement.dataset.theme` ('light'|'dark'), tercih `localStorage['gy-theme']`. Varsayılan sistem tercihi.

## 2. `src/lib/api/` — istemci katmanı
- `client.ts`: `apiFetch<T>(path, init)`; access token SADECE modül içi bellekte (localStorage/sessionStorage YASAK). 401 gelirse bir kez `refresh()` dene, olursa isteği tekrarla. `refresh()` tek uçuş (single-flight) ve sekmeler arası `navigator.locks.request('gy-refresh', ...)` ile seri (yoksa düz çağrı) — refresh token her kullanımda döndüğü için iki sekme aynı anda yenilerse sunucu bunu çalıntı sayar, kilit bunu önler. Token alınınca `expires_in - 60` sn sonra sessiz yenileme zamanla. Hata tipi `ApiError {status, detail}`.
- `types.ts`: yukarıdaki yanıtların TS tipleri.
- `game.ts`: `ensureIdentity()` (açılışta önce sessiz `refresh()` dene; olmazsa `POST /guests`), `getToday()`, `seal(confidences, dwellMs)`.
- `auth.ts`: `login`, `register`, `logout`, `currentUser` ($state ile reaktif, `.svelte.ts` dosyası).

## 3. Enstrümanlar `src/lib/instruments/`
- **`Needle.svelte`** — ekranın üstünde tam genişlik, ~72px yüksek canvas poligraf şeridi; çizgi soldan sağa sürekli akar (requestAnimationFrame). Titreme genliği oyuncunun davranışına bağlı: imleç hızı ve kaydırma hızı arttıkça sert sapmalar, bir kart üzerinde durunca sakin dalga. Kırmızı mürekkep çizgisi `--red`, ince ızgara. Prop: `activeCard: number | null`. Her kart için o kart aktifken çizilen örnekleri ayrı kaydet (seyreltilmiş, kart başına en fazla ~240 nokta) ve dışarı ver (`export function traces(): number[][]` ya da bind'lanabilir state). Performans: sekme gizliyken ya da canvas görünmezken dur (visibilitychange + IntersectionObserver); ortalama kare süresi 25 ms'yi geçerse 30 fps ve basit çizime geç; devicePixelRatio'ya göre net çizim. `prefers-reduced-motion`: akmayan sabit, düz bir çizgi.
- **`InkWell.svelte`** — ekranın altında yapışkan (sticky) 100 birimlik mürekkep hokkası: kalan miktarı gösteren hokka çizimi + IBM Plex Mono sayaç ("KALAN 35"). Dağıtım kuralları: bir kartı basılı tuttukça (pointerdown→up, dokunma dahil) hokkadan karta mürekkep akar (ilk 400 ms yavaş, sonra hızlanan; yaklaşık 30 birim/sn'ye kadar; tam sayı birimler). Hokka boşsa akış durur. Çift dokunuş/çift tık kartın tüm mürekkebini hokkaya geri döker. Klavye: kart odaktayken ↑/→ +5, ↓/← −5, Home 0, End = kalan + mevcut. Her kart `role="slider"`, `aria-valuemin=0`, `aria-valuemax=100`, `aria-valuenow`, `aria-valuetext="İfade 3: yüzde 30 güven"`, `aria-label`. Toplam her zaman 100 = hokka + kartlar. Hokka 0 olmadan mühür düğmesi `disabled` (ve neden disabled olduğunu söyleyen görünür + aria metin).
- **Kartta mürekkep** — her kartın kenarından içeri yayılan kırmızı mürekkep lekesi, miktarla orantılı alan. Canvas metaball (birkaç dairesel blob + eşik) tercih; yapamazsan SVG `feTurbulence`+`feDisplacementMap` ile kenarı tırtıklı büyüyen bir leke. Metin her zaman okunur kalmalı (leke metnin altında, düşük opaklık, ya da kenar bandı). Yanında dikey ince "mürekkep göstergesi" (0-100 ölçekli, mono rakam).
- **`Stamp.svelte`** — büyük kauçuk damga yukarıdan iner (GSAP; düşer, SEKMEZ: `power4.in` ile iner, temas anında 1 kez hafif ekran sarsıntısı ~6px/180ms), metin "MÜHÜRLENDİ · DD.MM.YYYY" (Fraunces, kırmızı, çift çerçeve, hafif dönük), temastan sonra mürekkep biraz yayılır (SVG filter). `prefers-reduced-motion`: damga doğrudan son halinde görünür, sarsıntı yok.

## 4. Bugün ekranı `src/routes/+page.svelte` (+ gerekli bileşenler `src/lib/components/`)
- Karşılama ekranı / tur YOK. Sırayla: üst şerit (sol: "Günün Yalanı" wordmark Fraunces; orta: "DOSYA #4 · 18.12.2026" mono; sağ: ses anahtarı (şimdilik sadece görsel, kapalı, `aria-pressed`) ve karanlık oda anahtarı), altında `Needle`, sonra ilk kartın üstünde tek satır "Biri yalan. Hangisi?", sonra beş kart.
- **Kartlar = tanık ifadeleri:** "İFADE NO. 1" ... mono başlık; Newsreader gövde metni (~1.15rem, satır yüksekliği rahat); her kart çok hafif farklı açıyla eğik (−1.2°…+1.2°, kart konumundan deterministik), köşesinde CSS/SVG ataş, krem kağıt + ince gölge; kart altında küçük filigran: `t('watermark')` = "Bu kartlardan biri yalan · gununyalani". Kategori küçük mono etiket (ör. "DOĞA") — kategori anahtarları: doga, uzay, bilim, cografya, tarih, icat, dil, sanat → tr.json'da Türkçe adları.
- **Duraksama ölçümü (poligraf):** kart başına "odakta" kalınan süre (ms). Aktif kart: imlecin üzerinde olduğu ya da klavye odağının içinde olduğu kart; dokunmatikte/hiçbiri yoksa görünür alanın ortasına en yakın kart (IntersectionObserver). Sadece sekme görünürken say. Mühürle birlikte `dwell_ms` olarak gönder.
- **Mühürleme:** hokka boşalınca "MÜHÜRLE" düğmesi aktif → `seal()` → başarıda `Stamp` animasyonu → ardından "Senin poligrafın" bölümü: "En çok 3. ifadede duraksadın (14 sn)." + her kartın altında o kartı okurken çizilen kısa iğne şeridi (Needle'ın kart izlerinden küçük canvas/SVG). Mühürden sonra dağılım kilitli.
- Zaten mühürlenmiş gelirse (`submission` dolu): kartlar oyuncunun dağılımıyla kilitli, damga statik görünür, poligraf özeti dwell_ms'ten (izler yoksa sadece süreler).
- Açılışa geri sayım: "AÇILIŞA 13:42:10" (reveal_at'e göre, saniyede bir güncellenir, mono).
- 404: sade bir "Bugün için dosya henüz hazır değil" sayfası.
- Hata durumları kullanıcıya kısa Türkçe metinle gösterilir; 409 gelirse sayfayı yeniden yükleyip mühürlü hali göster.
- Mobil öncelikli: 360px genişlikte düzgün; masaüstünde içerik ~42rem ortada.

## 5. CSP hazırlığı
`vite.config.ts`'teki sveltekit ayarına `csp: { mode: 'hash', directives: { 'default-src': ['self'], 'script-src': ['self'], 'style-src': ['self', 'unsafe-inline'], 'img-src': ['self', 'data:'], 'font-src': ['self'], 'connect-src': ['self'] } }` ekle; build sonrası `build/index.html` içinde CSP meta etiketi olduğunu doğrula. Inline `<script>` yazma.

## 6. Uçtan uca test (kalite kapısı)
- `@playwright/test` kur, `pnpm exec playwright install chromium`. `playwright.config.ts`: `webServer` = `pnpm dev --port 5199 --strictPort`, baseURL `http://localhost:5199`. Test `tests/e2e/today.spec.ts` (her test yeni context = yeni misafir):
  1. `/` açılır, "Biri yalan. Hangisi?" görünür, 5 `role=slider` var, mühür düğmesi disabled.
  2. Klavye ile: 1. karta odaklan, End (tüm mürekkep) → hokka 0, mühür aktif. Bunu yerine 3. karta 60, diğerlerine 10'ar dağıtan bir senaryo da yaz (↑ tuşlarıyla).
  3. Mühürle → "MÜHÜRLENDİ" görünür, "Senin poligrafın" görünür, sayfa yenilenince mühürlü hal korunur (dağılım aynı).
  4. `emulateMedia({reducedMotion:'reduce'})` ile aynı akış çalışır.
- `package.json`'a `"test:e2e": "playwright test"` ekle. `.gitignore`'da test-results/playwright-report zaten var.

## Kalite kapısı (hepsi geçmeden bitirme) — `frontend/` içinde
- `pnpm check` → 0 hata 0 uyarı
- `pnpm build` → başarılı, `build/index.html`'de CSP meta var
- `pnpm test:e2e` → hepsi yeşil (API 8077'de çalışıyor olmalı; çalışmıyorsa bana raporla, API'yi kendin başlatma)
- Ayrıca `pnpm exec playwright screenshot` ya da test içinde `page.screenshot` ile `frontend/test-results/today-light.png`, `today-dark.png`, `today-sealed.png`, `today-mobile.png` (360x780) üret; ben bakacağım.

## Bitince
Kısa rapor: eklenen paketler, dosya listesi, komut çıktılarının son satırları, ekran görüntüsü yolları, bilinen eksikler.
