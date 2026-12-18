# Görev: F5 — Sicil, Arşiv, Giriş, Arka oda, KVKK, paylaşım (Günün Yalanı)

Çalışma klasörü: **E:\SomethingIsWrong-f4** (git worktree, dal `faz/f5-sicil`). YALNIZCA `frontend/` altında çalış. git komutu çalıştırma. `backend/` ve `docs/`'a dokunma.
ÖNCE OKU: `docs/ROADMAP.md` → "Oyun mekaniği" (Paylaşım kartı, Sicil, Senin poligrafın), "Frontend konsepti: Yalan Makinesi" (**Sicil dosyası** paragrafı ve rota tablosu), "İçerik motoru" (Arka oda bunu anlatacak), "Riskler" (Vikipedi lisansı). `docs/KVKK.md` (KVKK sayfasının metni). Sonra mevcut F4 kodunu oku ve AYNI dili/bileşenleri/tokenları kullan (`src/lib/api/*`, `src/lib/instruments/*`, `src/lib/components/*`, `tokens.css`, `i18n/tr.json` + `t()`).

Geliştirme API'si: `http://127.0.0.1:8077` → testlerde `VITE_API_PROXY=http://127.0.0.1:8077`. Açılmış setler: 2026-12-15/16/17; bugün 2026-12-18 (açılmamış).

## API sözleşmesi (değiştirme)
- `POST /api/v1/auth/register` `{username: 3-32 karakter [a-zA-Z0-9_.-], password: 10-128}` → 201 TokenResponse (misafir geçmişi otomatik hesaba taşınır); 409 kullanıcı adı alınmış; 429. `POST /auth/login` → 200 / 401 "Kullanıcı adı veya parola hatalı" / 429. `POST /auth/logout`, `POST /auth/logout-all` (Bearer) → 204. Mevcut `auth.svelte.ts` fonksiyonlarını kullan/genişlet.
- `GET /api/v1/me` → `{id, username, role, polygraph_opt_in, created_at}`. `PATCH /me` `{polygraph_opt_in}`. `DELETE /me` `{password}` → 204; yanlış parola 403.
- `GET /api/v1/me/stats` → `{games_scored, avg_score, best_score, lies_caught, calibration: {"0":[kart_sayısı, yalan_çıkan], "10":[..], …, "90":[..]}, mutations: {"number":[oynanan, kanılan], "date":…, "place", "person", "superlative", "cause"}, current_streak, best_streak, calibration_error (yüzde puanı, null olabilir), calibration_grade ("A+".."D" ya da null; en az 3 oyun gerekir), history: [{date, number, score}]}`.
- `GET /api/v1/sets?limit&offset` → `{items:[{number,date,revealed,played,score}], total}` (yeni → eski). `GET /api/v1/sets/{date}` (F4'teki açılmış/açılmamış şekil).
- Gönderim yanıtlarında artık `id` var (`POST /sets/today/submission` ve `submission` alanları). Paylaşım linki: `/api/v1/share/{date}/{submission_id}` (önizleme HTML'i, sosyal ağlar için), görsel `/api/v1/share/{date}/{submission_id}.png`.

## 1. `/giris` — giriş ve kayıt
- Tek sayfa, iki sekme (Giriş · Kayıt). Kayıtta parola kuralı (≥10 karakter) anında gösterilir; "Misafir olarak oynadıkların hesabına taşınır" notu. Hata metinleri API'den. Başarıda `?next=` varsa oraya, yoksa `/sicil`. `autocomplete="username" / "current-password" / "new-password"`.
- TopBar: oturum yoksa "Giriş", varsa kullanıcı adı → `/sicil`.

## 2. `/sicil` — Sicil dosyası (oturum gerekli; yoksa `/giris?next=/sicil`)
- Manila klasör görünümü (tokens'a uygun yeni renkler ekleyebilirsin; karanlık odada da çalışmalı). Dava dosyası sayfası gibi dizilmiş: seri (güncel/en iyi), oynanan, ortalama ve en iyi puan, yakalanan yalan sayısı, **kalibrasyon notu** büyük bir damga gibi (`calibration_grade`; null ise "En az 3 dosya gerekli").
- **Kalibrasyon eğrisi** (`src/lib/instruments/CalibrationCurve.svelte`): SVG, "el çizimi" his (hafif titrek yollar, deterministik — rastgele değil), x = verilen güven (kova orta noktası 5,15,…,95), y = gerçekte yalan çıkma oranı (`yalan_çıkan / kart_sayısı`), köşegen = mükemmel kalibrasyon (kesikli kurşun kalem çizgisi), oyuncunun noktaları **mavi tükenmez** halkalar; nokta boyutu kart sayısıyla orantılı; boş kovalar çizilmez. `role="img"` + metin özeti (ör. "Yüzde 70 civarı emin olduğun kartların %55'i yalan çıktı") ve görsel olmayan kullanıcılar için gizli bir tablo.
- **Mutasyon profili:** hangi yalan türüne ne sıklıkla kandığı (number→"sayılar", date→"tarihler", place→"yerler", person→"kişiler", superlative→"en'ler", cause→"sebepler"); en çok kandığı tür için cümle: "Sayılara kolay kanıyorsun" (en az 2 oyun o türde).
- Geçmiş: son dosyalar listesi (tarih, #, puan) → `/dosya/{tarih}`.
- **Ayarlar** bölümü: "Okuma süremi kaydet (Senin poligrafın)" anahtarı → `PATCH /me`; "Tüm cihazlardan çık" → logout-all; "Çıkış"; **Hesabımı sil** (parola ister, iki adımlı onay, 204 → oturumu temizle, `/`'a git). Kısa KVKK bağlantısı.
- Misafir için okuma süresi tercihi: Bugün ekranında mühürlemeden önce poligraf kapalıysa `dwell_ms` gönderilmesin — misafirlerde tercih `localStorage` anahtarında (`gy-polygraph`) tutulur (token değil, sadece tercih); `/sicil` yoksa Bugün ekranının küçük bir "Okuma süremi kaydetme" bağlantısıyla değiştirilebilsin. Oturumlu kullanıcıda `polygraph_opt_in` esas alınır.

## 3. `/arsiv` — Arşiv
- Takvim (ay ızgarası, Pazartesi başlangıçlı, Türkçe ay adları) + liste. Her gün: oynandıysa puan, oynanmadıysa boş halka, açılmamışsa (bugün) "bugün". Tıklanınca: oynanmış ya da oynanmamış her açılmış dosya `/dosya/{tarih}`.
- **Puansız arşiv oyunu:** açılmış ama oynanmamış bir dosyada `/dosya/{tarih}` sayfasında "Önce kendin dene" düğmesi → kartlar F4 Bugün ekranındaki gibi (aynı `WitnessCard` + `InkWell`) ama cevaplar gizli; mühürleyince **sunucuya hiçbir şey gönderilmez**, Brier puanı istemcide hesaplanır (`100*(1-Σ(p-y)²/2)`, p=güven/100, y=1 yalan kartı için) ve açılış animasyonu oynar, sonuçta "Arşiv denemesi — puana sayılmaz" etiketi. Puan hesaplamasını `src/lib/game/scoring.ts` içine koy ve birim test yaz (Vitest yoksa ekleme — Playwright içinde `page.evaluate` ile değil, saf bir `tests/unit/scoring.test.ts` için `node --test` + `tsx` gibi yeni bağımlılık EKLEME; bunun yerine scoring'i e2e içinde doğrula).

## 4. Paylaşım
- Bugün ekranında mühürden sonra ve açılış ekranında (oynanmışsa) "Paylaş" düğmesi: metin `Günün Yalanı #N · mühürlendi` (açılmamış) ya da `Günün Yalanı #N · 87 puan · kalibrasyon B+` (açılmış; not yoksa kalibrasyon kısmı yok) + link `${location.origin}/api/v1/share/{date}/{submission_id}`. `navigator.share` varsa onu, yoksa panoya kopyala ("Kopyalandı" geri bildirimi, aria-live). **Metinde hiçbir kart bilgisi olmaz.**

## 5. `/arka-oda` — "Bilgiler nasıl üretiliyor?"
- Dürüst, sade, okunur bir sayfa (dava dosyası arka planı ama uzun metin için rahat tipografi): kaynak Vikipedi'nin sabit revizyonları; doğru kartlar asla modelin hafızasından gelmez, kaynakta kelimesi kelimesine geçen alıntıya bağlıdır ve bunu **kod** kontrol eder; yalan, gerçek bir bilginin tek bir kontrollü bozulmasıdır (6 mutasyon türü örnekleriyle); her kart kendi alıntısıyla tekrar denetlenir; kör çözücü fazla kolay setleri eler; **her set yayından önce bir insan tarafından onaylanır**; hata bildirimleri ve düzeltme notları; yasak konular listesi (sağlık/tıp/beslenme, güncel siyaset, yaşayan kişiler, din, savaş/terör/felaket, etnik gruplar) ve nedeni; lisans: kart metinleri ve alıntılar Vikipedi içeriğine dayanır, **CC BY-SA 4.0**, her kartta kaynak ve revizyon bağlantısı; yazı tipleri SIL OFL; puanlama (Brier) ve kalibrasyonun kısa açıklaması.
- Hiçbir şeyi abartma; ROADMAP'te olmayan bir iddia yazma.

## 6. `/kvkk`
- `docs/KVKK.md` metnini Svelte sayfasına aktar (markdown kütüphanesi EKLEME; elle HTML). `[...]` yer tutucularını olduğu gibi bırak. Footer'da (tüm sayfalarda küçük bir alt bilgi) `Arka oda · KVKK · Kaynak: Vikipedi (CC BY-SA)` bağlantıları.

## 7. Gezinme
- TopBar'a: Bugün · Arşiv · Sicil (oturum varsa) / Giriş. Mobilde sade.

## Testler — `tests/e2e/f5.spec.ts`
- Kayıt (rastgele kullanıcı adı `e2e_<zaman>`) → `/sicil` açılır, boş istatistik hâli ("En az 3 dosya gerekli"); poligraf anahtarı değiştirilir ve yeniden yüklemede korunur; çıkış; aynı kullanıcıyla giriş; yanlış parola hatası; hesabı silme (parola ile) → `/`'a döner ve aynı bilgilerle giriş 401.
- `/arsiv`: 2026-12-15/16/17 görünür, birine tıklanınca dosyaya gider.
- Arşiv denemesi: `/dosya/2026-12-16` (yeni misafir bağlamında) "Önce kendin dene" → klavyeyle 100 birimi bir karta dağıt → mühürle → "puana sayılmaz" etiketi ve istemci puanı görünür (yalan kartına 100 verildiyse 100, başka karta 100 verildiyse 0 — **iki durumu da doğrula**); ağ isteklerinde `submission` POST'u olmadığını `page.on('request')` ile doğrula.
- Paylaşım: bugünün setini mühürle → "Paylaş" → pano izni verilmiş bağlamda kopyalanan metin `/api/v1/share/2026-12-18/` içerir ve kart metni içermez; o link `GET` 200 ve `og:image` içerir.
- `/arka-oda` ve `/kvkk` açılır, "CC BY-SA" metni var.
- Ekran görüntüleri `test-results/`: `sicil-light.png`, `sicil-dark.png`, `sicil-mobile.png`, `arsiv.png`, `arka-oda.png`, `archive-try.png`. Sicil görüntüsü için veri: e2e içinde kayıt olup **bugünün** setini mühürlemek yeterli (istatistik boş olabilir; eğriyi göstermek için bileşeni sahte veriyle gösteren bir `?demo=1` modu EKLEME — bunun yerine CalibrationCurve'ün boş ve dolu hâlini `/sicil` dışında test etmek gerekmez).
- Mevcut `today.spec.ts`, `reveal.spec.ts`, `admin.spec.ts` yeşil kalmalı.

## Kalite kapısı (hepsi geçmeden bitirme) — `frontend/` içinde
- `pnpm check` → 0 hata 0 uyarı · `pnpm build` → başarılı, CSP meta etiketi duruyor · `VITE_API_PROXY=http://127.0.0.1:8077 pnpm test:e2e` → hepsi yeşil
- Yeni bağımlılık EKLEME. Harici kaynak (CDN, font, görsel) YOK.

## Bitince
Kısa rapor: dosyalar, komut çıktılarının son satırları, ekran görüntüsü yolları, bilinen eksikler.
