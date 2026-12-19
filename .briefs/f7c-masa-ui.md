# Görev: F7c — Masa arayüzü + KVKK eşitleme (Günün Yalanı)

Çalışma klasörü: **E:\SomethingIsWrong** (dal `faz/f7-sonrasi`). YALNIZCA `frontend/` altında çalış. git komutu çalıştırma. `backend/`, `docs/`, `deploy/` dosyalarına dokunma (başka biri backend'de çalışıyor).
ÖNCE OKU: `docs/ROADMAP.md` → "Masa" satırları ve "Frontend konsepti: Yalan Makinesi"; `docs/KVKK.md` (güncellendi); mevcut kodu oku ve AYNI dili/bileşenleri/tokenları kullan: `src/lib/api/*` (özellikle `client.ts`, `auth.svelte.ts`, `types.ts`), `src/lib/components/*`, `src/routes/sicil/+page.svelte` (oturum gerektiren sayfa deseni), `src/routes/dosya/[tarih]/` (dinamik rota + adapter-static deseni), `tokens.css`, `i18n/tr.json` + `t()`.

Geliştirme API'si: `http://127.0.0.1:8077` (çalışıyor; başlatma/durdurma) → `VITE_API_PROXY=http://127.0.0.1:8077`. Açılmış setler 2026-12-15..18, bugün 2026-12-19.

## API sözleşmesi (değiştirme; hepsi `Authorization: Bearer`, misafir kullanamaz → 401)
- `POST /api/v1/tables` `{name: 1-40 karakter}` → 201 `TableOut {code, name, member_count, is_owner}`; 409 "En fazla masa sayısına ulaştın"; 422.
- `GET /api/v1/tables` → `TableOut[]` (kullanıcının masaları).
- `POST /api/v1/tables/{code}/join` → 200 `TableOut` (zaten üyeyse de 200); 404 "Masa bulunamadı"; 409 "Masa dolu" / masa sınırı. Kod büyük/küçük harf ve `-` duyarsız. Hız sınırı var (429).
- `GET /api/v1/tables/{code}?week=YYYY-MM-DD` → `TableDetail {code, name, member_count, is_owner, week_start, week_end, revealed_sets, members: [{username, total_score, games, rank, is_me, is_owner}]}`. Üye değilsen 404 (masanın varlığı sızmaz). `week` verilmezse son açılan dosyanın haftası; herhangi bir gün verilebilir, Pazartesi'ye yuvarlanır. Sıralama yalnızca açılmış dosyalardan; eşit puan aynı sırayı paylaşır (1, 1, 3).
- `DELETE /api/v1/tables/{code}/members/me` → 204 (ayrıl; sahip ayrılırsa sahiplik en eski üyeye geçer, son üye ayrılırsa masa silinir).
- `DELETE /api/v1/tables/{code}/members/{username}` → 204 (yalnızca sahip; 403 değilse; 400 kendini çıkarmaya çalışırsa; 404 üye değil).

## 1. `/masa` — Masalarım (oturum gerekli; yoksa `/giris?next=/masa`)
- Dava dosyası dilinde bir "masa listesi": her masa adı, üye sayısı, sahipse küçük "sahip" damgası → `/masa/{kod}`.
- "Masa kur" formu (ad) ve "Koda göre katıl" formu (8 karakterlik kod; yazarken büyük harfe çevir, `XXXX-XXXX` biçiminde göster/kabul et). Hata metinleri API'den, `aria-live`.
- Boş hâl: masanın ne olduğu tek cümle ("Arkadaşlarınla haftalık sıralama. Kodu paylaş, aynı dosyaları oynayın.").

## 2. `/masa/[kod]` — Masa (dinamik rota, adapter-static'te `/dosya/[tarih]` nasıl çalışıyorsa öyle)
- Oturum yoksa: "Bu masaya katılmak için giriş yap" → `/giris?next=/masa/{kod}`.
- Oturum var, `GET` 404 → "Bu masaya katıl" düğmesi (davet linki akışı: paylaşılan link `/masa/{kod}` olur). Katılım 404 → "Masa bulunamadı".
- Üyeyse: masa adı, kod (`XXXX-XXXX`), **davet linkini paylaş** (mevcut `ShareButton` desenine benzer: `navigator.share` yoksa panoya kopyala; metin: `Günün Yalanı masama katıl: {origin}/masa/{kod}`), hafta başlığı ("14–20 Aralık 2026"), önceki/sonraki hafta okları (`week` parametresi; sonraki hafta bugünün haftasını geçmesin), `revealed_sets` ("Bu hafta 3 dosya açıldı").
- Sıralama tablosu: sıra, kullanıcı adı (kendi satırın vurgulu, sahip küçük işaretli), toplam puan (tam sayıya yuvarla), oynanan dosya. Gerçek `<table>` + `<caption>`; mobilde okunur. Hafta boşsa ("Bu hafta henüz açılmış dosya yok").
- Sahipse her üye satırında "çıkar" (onay ister). Herkes için "Masadan ayrıl" (onay ister) → `/masa`.
- Hiçbir yerde başkasının güven dağılımı ya da kart bilgisi gösterilmez (API zaten vermiyor).

## 3. Gezinme
- TopBar: oturum varsa "Bugün · Arşiv · Masa · {kullanıcı}" (mobilde sığmalı; gerekirse aralıkları daralt). `/masa` ve `/masa/*` aktif.
- `/sicil` sayfasına "Masalarım" bağlantısı.

## 4. KVKK eşitleme
- `docs/KVKK.md` güncellendi (Masa üyelikleri ve Telegram sohbet kimliği satırları, yerel depoda ses tercihi, Masa üyeliği saklama süresi). `src/routes/kvkk/+page.svelte`'yi **birebir** aynı metne getir (yer tutucular olduğu gibi). Mevcut `f5.spec.ts` KVKK testi yeşil kalmalı.

## 5. i18n
- Tüm yeni metinler `i18n/tr.json` altında `table.*` anahtarlarıyla. (İleride İngilizce gelecek; metinleri bileşenlere gömme.)

## Testler — `tests/e2e/masa.spec.ts`
- İki ayrı tarayıcı bağlamı (`browser.newContext()`), iki yeni kullanıcı (`e2e_<zaman>_a/b`; kayıt API'si ya da `/giris` üzerinden).
- A masa kurar → `/masa/{kod}` açılır, kod görünür, sıralamada yalnızca A. Davet linki panoya kopyalanır (pano izni verilmiş bağlam) ve `/masa/` içerir.
- B, linke gider → "katıl" → sıralamada iki kişi; B'nin satırı vurgulu.
- Hafta gezinmesi: önceki haftaya gidince başlık değişir; `?week=2026-12-15` ile açılınca başlık "14–20 Aralık 2026".
- Sahip A, B'yi çıkarır → B sayfayı yenileyince "katıl" ekranı.
- A masadan ayrılır → `/masa` listesinde masa yok.
- Oturumsuz `/masa` → `/giris?next=/masa`.
- Klavye: formlar Enter ile gönderilir; tablo `caption` içerir.
- Ekran görüntüleri `test-results/`: `masa-light.png`, `masa-dark.png`, `masa-mobile.png`, `masa-list.png`.
- Mevcut tüm e2e testleri (`today`, `reveal`, `admin`, `f5`, `sound`) yeşil kalmalı.

## Kalite kapısı — `frontend/` içinde
- `pnpm check` → 0 hata 0 uyarı · `pnpm build` başarılı, CSP meta etiketi duruyor · `VITE_API_PROXY=http://127.0.0.1:8077 pnpm test:e2e` → hepsi yeşil.
- Yeni bağımlılık EKLEME. Harici kaynak YOK.

## Bitince
Kısa rapor: dosyalar, komut çıktılarının son satırları, ekran görüntüsü yolları, bilinen eksikler.
