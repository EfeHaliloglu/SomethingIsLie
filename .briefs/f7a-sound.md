# Görev: F7a — Ses efektleri (Günün Yalanı)

Çalışma klasörü: **E:\SomethingIsWrong** (dal `faz/f7-sonrasi`). YALNIZCA `frontend/` altında çalış. git komutu çalıştırma. `backend/`, `docs/`, `Milestones.md` dosyalarına dokunma (aynı anda başka biri backend'de çalışıyor).
ÖNCE OKU: `docs/ROADMAP.md` → "Ses" satırı ve "Frontend konsepti: Yalan Makinesi" bölümü. Sonra `src/lib/components/TopBar.svelte` (ses anahtarı şu an yalnızca görsel), `src/lib/theme.svelte.ts` (tercih saklama deseni), `src/lib/instruments/Needle.svelte`, `InkWell.svelte`, `Stamp.svelte`, `TearReveal.svelte`, `src/routes/+page.svelte` ve `src/routes/dosya/[tarih]/+page.svelte`.

## İstenen
1. `src/lib/sound.svelte.ts`: tek modül.
   - `soundState = $state({ enabled: false })`; tercih `localStorage` anahtarı `gy-sound` (`"on"`/`"off"`), **varsayılan kapalı**. `initSound()` (layout'ta, `initTheme` gibi çağrılır), `setSound(on)`, `toggleSound()`.
   - Sesler **WebAudio ile sentezlenir** (osilatör + gürültü tamponu + zarf). Ses dosyası, harici kaynak, yeni bağımlılık YOK.
   - `AudioContext` yalnızca ses açıkken ve ilk kullanıcı hareketinde (anahtara basma ya da oyun etkileşimi) tembel olarak oluşturulur; `suspended` ise `resume()`. SSR'da (window yok) hiçbir şey yapmaz. Ses kapalıyken tüm `play*` fonksiyonları anında döner, AudioContext yaratmaz.
   - Fonksiyonlar (hepsi kısa, kısık, "kağıt/mekanik" karakterde; ana kazanç ≤ 0.25):
     - `playTick()` — poligraf iğnesi tıkırtısı (≈15–25 ms, yüksek geçiren gürültü klik). Saniyede en fazla ~12 kez çalsın (iç kısıtlayıcı).
     - `startInk()` / `stopInk()` — mürekkep akışı: basılı tutarken düşük seviyeli, filtrelenmiş, yavaşça değişen gürültü "hışırtısı"; durunca 80 ms içinde söner. Aynı anda tek bir akış sesi.
     - `playStamp()` — damga: düşük frekanslı "tok" vuruş + kısa kağıt çarpması (≈150–250 ms).
     - `playTear()` — kağıt yırtılması (≈300–500 ms, bant geçiren gürültü, düzensiz genlik).
     - `playToggle()` — anahtarın kendisi için çok kısa onay klik (yalnızca ses AÇILIRKEN çalar, böylece kullanıcı sesin geldiğini duyar).
2. `TopBar.svelte`: yerel `soundEnabled` durumunu kaldır, `soundState` + `toggleSound` kullan (aria/simge/etiketler aynı kalsın).
3. Bağlantılar (yalnızca var olan etkileşim noktalarına çağrı ekle, davranışı değiştirme):
   - `InkWell`: basılı tutup mürekkep akarken `startInk`, bırakınca/iptalde `stopInk`; klavye ±5 adımlarında `playTick`.
   - `Needle`: iğne belirgin bir sapma yaptığında `playTick` (her karede değil; anlamlı hareket eşiği koy).
   - `Stamp`: damga basıldığı anda `playStamp`.
   - `TearReveal`: yırtılma başladığında `playTear`.
   - `prefers-reduced-motion` sesi kapatmaz (ses ayrı tercih) ama animasyon atlanıyorsa ses de bir kez çalınsın, tekrar etmesin.
4. Bileşen unmount olduğunda akış sesi durmalı (sızıntı yok). Sekme gizlenince (`visibilitychange`) `stopInk`.

## Testler — `tests/e2e/sound.spec.ts`
- Varsayılan: anahtar `aria-pressed="false"`; sayfa yüklemesinde `AudioContext` oluşturulmadığını doğrula (`page.addInitScript` ile `window.AudioContext`'i sayaçlı bir sarmalayıcıyla değiştir).
- Anahtara bas → `aria-pressed="true"`, `localStorage['gy-sound'] === 'on'`, yeniden yüklemede açık kalır; sayaç ≥1.
- Ses açıkken bugünün setinde mürekkep basılı tut/bırak ve mühürle: sayfa hatasız (`page.on('pageerror')` boş).
- Kapat → `'off'`.
- Mevcut tüm e2e testleri (`today`, `reveal`, `admin`, `f5`) yeşil kalmalı.

Geliştirme API'si: `http://127.0.0.1:8077` (çalışıyor; sen başlatma/durdurma) → `VITE_API_PROXY=http://127.0.0.1:8077`. Veritabanında açılmış setler 2026-12-15..18, bugün 2026-12-19 (açılmamış; gerçek saat kullanılıyor). Mevcut e2e testleri sabit tarihlere (ör. `2026-12-18`) bağlıysa ve yalnızca bu yüzden kırılıyorsa, onları tarihten bağımsız hale getir (bugünün tarihini `/api/v1/sets/today` ya da `/api/v1/sets` yanıtından oku); test mantığını gevşetme.

## Kalite kapısı — `frontend/` içinde
- `pnpm check` → 0 hata 0 uyarı · `pnpm build` başarılı · `VITE_API_PROXY=http://127.0.0.1:8077 pnpm test:e2e` → hepsi yeşil.
- Yeni bağımlılık EKLEME. Harici kaynak YOK. Yorumlar Türkçe ya da İngilizce olabilir, kullanıcıya görünen metinler `i18n/tr.json` üzerinden.

## Bitince
Kısa rapor: değişen dosyalar, komut çıktılarının son satırları, bilinen eksikler.
