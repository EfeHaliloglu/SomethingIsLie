# Görev: F7d — İngilizce sürüm (arayüz + baskı seçimi) (Günün Yalanı / Lie of the Day)

Çalışma klasörü: **E:\SomethingIsWrong** (dal `faz/f7-sonrasi`). YALNIZCA `frontend/` altında çalış. git komutu çalıştırma. `backend/`, `docs/` dosyalarına dokunma.
ÖNCE OKU: tüm `src/lib/i18n/*` (`index.ts`, `tr.json`), `t()` ve `tr*` yardımcılarının KULLANILDIĞI her yer (`grep -r "trPercent\|formatTr\|t('" src`), `src/lib/api/*`, `src/lib/components/*`, tüm `src/routes/*`, `tests/e2e/*`. `docs/KVKK.md` (yerel depo satırı güncellendi).

Geliştirme API'si: `http://127.0.0.1:8077` (çalışıyor, başlatma/durdurma) → `VITE_API_PROXY=http://127.0.0.1:8077`. Veritabanında iki baskı var: Türkçe (`tr`) ve İngilizce (`en`), ikisinde de açılmış setler 2026-12-15..18, bugün 2026-12-19.

## Backend sözleşmesi (yeni; değiştirme)
- Baskı = kartların dili. Herkese açık set uçlarının hepsi `?lang=tr|en` alır (verilmezse `tr`): `GET /sets/today`, `POST /sets/today/submission`, `GET /sets`, `GET /sets/{date}`, `POST /sets/{date}/cards/{position}/report`. Geçersiz değer 422.
- Set yanıtlarında yeni alan `lang`. `GET /me/stats` → `history[]` öğelerinde `lang`. Seri ve sicil istatistikleri iki baskıyı birlikte sayar (bir gün iki baskıda oynansa da seri tek gün).
- Her baskının dosya numarası ayrı (TR #5 ile EN #5 farklı setlerdir). Aynı oyuncu aynı gün iki baskıyı da oynayabilir.
- Paylaşım linki aynı (`/api/v1/share/{date}/{submission_id}`); İngilizce gönderimde sayfa ve görsel İngilizce, yönlendirme `/dosya/{date}?lang=en` ya da `/?lang=en`.
- Masa uçları değişmedi (sıralama gün başına en iyi puanı sayar).
- Admin: `GET /admin/sets?lang=tr|en` (opsiyonel filtre), yanıt öğelerinde `lang`; `POST /admin/generate` gövdesinde `lang` (`"tr"` varsayılan); `GET /admin/runs` öğelerinde `lang`; rapor öğelerinde `set_lang`.

## 1. Dil durumu
- `src/lib/i18n/index.ts`'i yeniden düzenle: `localeState = $state({ locale: 'tr' | 'en' })`, `en.json` (tr.json ile **birebir aynı anahtar ağacı**), reaktif `t()`. Tercih `localStorage['gy-lang']`.
- Başlangıç önceliği: URL'deki `?lang=tr|en` (varsa tercihe yazılır ve URL'den temizlenir: `replaceState`) > kayıtlı tercih > `navigator.language` `tr` ile başlıyorsa `tr`, değilse `en`.
- `document.documentElement.lang` güncellensin. `app.html`'deki varsayılan `lang="tr"` kalsın.
- Türkçe dil bilgisi yardımcıları (`trPercentAccusative`, `trPercentPossessive`, `formatTrDate`, `formatTrDateTime`, `formatTrWeekRange` …) yalnızca `tr`'de kullanılsın; bunun yerine yerel ayara duyarlı `formatPercentPhrase`/`formatDate`/`formatWeekRange` gibi sarmalayıcılar yaz (`en`: `Intl.DateTimeFormat('en-GB', …)`, "fooled 63% of players"). Bileşenlerde doğrudan `tr*` çağrısı kalmasın (yalnızca i18n modülünün içinde).
- Kategori ve mutasyon etiketleri İngilizce (`nature, space, science, geography, history, inventions, language, art`; `numbers, dates, places, people, superlatives, causes`).

## 2. Baskı = arayüz dili
- Oyun API çağrıları (`src/lib/api/game.ts` vb.) her zaman geçerli `locale`'i `lang` olarak gönderir. Dil değişince Bugün/Arşiv/Dosya/Sicil sayfaları veriyi yeniden yükler (kullanıcının o baskıdaki durumu ayrıdır: TR'de mühürlemiş olmak EN'de mühürlemiş sayılmaz).
- TopBar'a ses ve tema düğmelerinin yanına küçük bir dil anahtarı: "TR / EN" (mono yazı, `aria-label` "Dil: Türkçe — İngilizceye geç" / "Language: English — switch to Turkish"). Mobilde sığmalı.
- İngilizce ürün adı: **"Lie of the Day"** (wordmark, `<title>`, paylaşım metni). Türkçede "Günün Yalanı" aynen.
- Paylaşım metni (`ShareButton`): `Lie of the Day #N · sealed` / `Lie of the Day #N · 87 points · calibration B+` + link (link değişmez). Kart bilgisi asla yok.
- Sicil geçmiş listesinde her öğenin baskısı küçük bir `TR`/`EN` etiketiyle; bağlantı `/dosya/{date}` + gerekirse dili o baskıya çeviren `?lang=`.
- Arşiv, Masa, Giriş, Arka oda, Admin: tüm metinler `t()` üzerinden. Arka oda sayfasının İngilizce metni Türkçesiyle **aynı iddiaları** taşısın (yeni iddia ekleme; "İngilizce baskının kartları da aynı süreçten geçer, kaynaklar İngilizce Vikipedi" cümlesini iki dile de ekle).
- **KVKK sayfası:** hukuki metin Türkçe kalır. `en` dilinde sayfanın başına İngilizce kısa bir not: "This privacy notice is required under Turkish law (KVKK) and is legally binding in Turkish. A summary: …" — özet yalnızca metindeki şeyleri söyler (toplanan veriler tablosundan 4-5 madde, haklar, iletişim yer tutucusu). Türkçe metni `docs/KVKK.md` ile yeniden eşitle (yerel depo satırı: "tema (açık/karanlık), ses, dil ve okuma süresi tercihleri").
- Admin sayfası (`/admin`): set listesinde baskı etiketi ve `lang` filtresi; "Üret" formunda baskı seçici. Admin arayüz metinleri Türkçe kalabilir.

## Testler — `tests/e2e/en.spec.ts` (+ mevcutlar yeşil)
- `navigator.language='en-US'` bağlamında `/` → "Lie of the Day" wordmark, İngilizce metin, kartlar İngilizce (EN seed'den: bugünün kartlarından biri için ASCII metin kontrolü yeter), `html[lang=en]`. `tr-TR` bağlamında Türkçe (mevcut testlerin çoğu bu yolla çalışmalı — Playwright varsayılan yerel ayarını `tr-TR` yap ki mevcut testler değişmeden geçsin).
- Dil anahtarı: TR → EN geçişte bugünün kartları değişir ve tercih yenilemede korunur; `?lang=tr` URL'si tercihi geri çevirir.
- Aynı misafir bağlamında TR'de mühürle → EN'ye geç → EN bugün hâlâ mühürlenmemiş (oynanabilir) → EN'de de mühürle (201).
- `/dosya/2026-12-17` EN'de İngilizce açılış ekranı ("fooled …% of players" gibi İngilizce oran cümlesi, `true_text` İngilizce).
- Paylaşım (pano izni): EN metni `Lie of the Day #` ile başlar, `/api/v1/share/` içerir, kart metni içermez.
- `/kvkk` EN: İngilizce not + Türkçe metin; `/arka-oda` EN İngilizce.
- Erişilebilirlik: dil anahtarının `aria-label`'ı var, klavyeyle çalışır.
- Ekran görüntüleri: `en-today.png`, `en-reveal.png`, `en-mobile.png`.

## Kalite kapısı — `frontend/` içinde
- `pnpm check` → 0 hata 0 uyarı · `pnpm build` başarılı, CSP meta duruyor · `VITE_API_PROXY=http://127.0.0.1:8077 pnpm test:e2e` → hepsi yeşil (mevcut 21 test + yeniler).
- Ek bir denetim betiği yaz ve çalıştır (yeni bağımlılık yok, `node` ile): `tr.json` ve `en.json` anahtar ağaçları birebir aynı, boş değer yok, `{param}` yer tutucuları iki dilde aynı. Bunu `package.json`'a `check:i18n` olarak ekle ve `pnpm check` sonrası çalıştır.
- Yeni bağımlılık EKLEME (i18n kütüphanesi yok). Harici kaynak YOK.

## Bitince
Kısa rapor: dosyalar, komut çıktılarının son satırları, ekran görüntüsü yolları, bilinen eksikler.
