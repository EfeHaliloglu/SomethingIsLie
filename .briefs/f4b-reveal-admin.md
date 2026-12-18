# Görev: F4b — Açılış ekranı, sade /admin sayfası, erişilebilirlik (Günün Yalanı)

Çalışma klasörü: **E:\SomethingIsWrong-f4** (git worktree, dal `faz/f4-arayuz`). YALNIZCA `frontend/` altında çalış. git komutu çalıştırma. `backend/`'e dokunma.
ÖNCE OKU: `docs/ROADMAP.md` → "Oyun mekaniği", "Frontend konsepti: Yalan Makinesi" (özellikle **Açılış** paragrafı ve hareket kuralları), "Riskler". Sonra F4a'da yazılmış mevcut kodu oku ve AYNI dili/bileşenleri kullan: `src/lib/api/*`, `src/lib/instruments/*` (Stamp, InkStain, Needle), `src/lib/components/*` (WitnessCard, TopBar…), `src/lib/styles/tokens.css`, `src/lib/i18n/tr.json` (tüm metinler buradan, `t()` ile).

Geliştirme API'si çalışıyor: `http://127.0.0.1:8077` (Vite proxy'yi `VITE_API_PROXY=http://127.0.0.1:8077` ile kullan). Örnek açılmış set: `GET /api/v1/sets/2026-12-17` (17, 16, 15 Aralık açılmış; 18 Aralık bugünün seti, açılmamış).

## API sözleşmesi (değiştirme)
- `GET /api/v1/sets/{YYYY-MM-DD}` → açılmamışsa `{revealed:false, number, date, reveal_at, cards:[{position,text,category}], submission}`; açılmışsa:
  `{revealed:true, number, date, lie_position, correction_note, cards:[{position,text,category,is_lie,true_text,mutation_type,why_plausible,source_quote,source:{lang,title,url,oldid}}], stats:{players,fooled_rate,avg_score,avg_confidences[5],most_suspected_truth_position,avg_dwell_ms}|null, submission:{confidences[5],dwell_ms,submitted_at,score}|null}`. Görünür olmayan/gelecek tarih → 404.
- `GET /api/v1/sets?limit&offset` → `{items:[{number,date,revealed,played,score}], total}`.
- `POST /api/v1/sets/{d}/cards/{position}/report` gövde `{reason: 1-500 karakter}` → 201; 429 hız sınırı (saatte 10).
- Admin (Bearer, role=admin): `GET /api/v1/admin/overview`, `GET /admin/sets?status=draft|approved|…&limit&offset` (`{items:[AdminSetOut],total}`; AdminSetOut: id, number, publish_date, status, lie_position, difficulty, approved_at, generation_run_id, correction_note, cards[{position,text,category,is_lie,true_text,mutation_type,why_plausible,source_quote,source{lang,title,url,oldid}}]), `PATCH /admin/sets/{id}` `{action?: "approve"|"reject", cards?: [{position, text?, true_text?, category?}]}` (409 / 422 hata metinlerini göster), `GET /admin/reports?status=open|accepted|dismissed`, `PATCH /admin/reports/{id}` `{status:"accepted"|"dismissed", correction_note?}`, `POST /admin/generate` `{days:1..14}` → 202 `{run_id}` (409 = süren üretim var), `GET /admin/runs`, `GET /admin/runs/{id}` (log içerir). Giriş: `POST /api/v1/auth/login` `{username,password}` (mevcut `auth.svelte.ts` `login()`).

## 1. Açılış ekranı — `src/routes/dosya/[tarih]/+page.svelte` (+ `+page.ts` gerekirse, ssr=false zaten)
- Tarih geçersiz/404 → mevcut 404 dilinde "Bu dosya yok" sayfası. Açılmamış set: bugünse `/`'a yönlendir; değilse "Bu dosya henüz açılmadı" + geri sayım.
- Sıra (hareket, ROADMAP "Açılış" paragrafı): dosya zarftan çıkar gibi açılır → yalan kartına kırmızı **YALAN** damgası iner (mevcut `Stamp` yeniden kullanılsın, renk/metin parametreli hale getirilebilir) → **`src/lib/instruments/TearReveal.svelte`**: kart tırtıklı bir kenarla ikiye yırtılır (SVG `clip-path` / `polygon`, tırtık deterministik — set numarasından tohumlu) ve altından **"Gerçeği:"** kartı (`true_text`) görünür; altında küçük "Neden inandırıcıydı?" (`why_plausible`) → doğru kartlar mavi **DOĞRU** mührü alır → en son **kandırma oranı** ibreli bir gösterge gibi dolar (`src/lib/instruments/FooledGauge.svelte`, SVG yarım daire, ibre 0→fooled_rate; metin "Bu yalan oyuncuların %63'ünü kandırdı"). `stats` null ya da `players==0` → "Henüz kimse oynamadı" (ibre 0'da, soluk).
- Hareket GSAP timeline ile; **`prefers-reduced-motion`** açıksa her şey anında son hâlinde (yırtık kart ayrık hâlde, ibre yerinde). "Animasyonu atla" düğmesi de olsun (klavyeyle erişilebilir).
- Her kart: dipnot gibi kaynak — üst simge numarası + altta "¹ Vikipedi: <title> (rev. <oldid>) — CC BY-SA 4.0" linki (`rel="noopener noreferrer" target="_blank"`), `source_quote` küçük bir alıntı bloğu (çok parçalı alıntılar " […] " ile ayrılmış, olduğu gibi göster).
- `most_suspected_truth_position` varsa o kartta "Günün en yalan gibi duran gerçeği" etiketi.
- Oyuncunun kendi sonucu (submission varsa): puan (0–100, büyük mono rakam), kendi güven dağılımı vs ortalama (`avg_confidences`) küçük yatay çubuklar, "kandın / kanmadın" (kanma kuralı: yalana verilen güven < en yüksek güven ise kandın; eşitlik = kanmadın), poligraf sonucu: dwell_ms varsa "En çok N. ifadede duraksadın — duraksaman yalanı gösterdi/göstermedi" (en uzun dwell konumu == lie_position). Oynamadıysa: "Bu dosyayı oynamadın" (arşivden oynama F5'te — şimdilik yok).
- `correction_note` varsa üstte belirgin bir "Düzeltme" şeridi.
- Her kartta küçük "Hata bildir" düğmesi → küçük form (textarea, 500 karakter sayacı) → POST; 201 → "Teşekkürler, inceleyeceğiz"; 429 → "Çok fazla bildirim, biraz sonra dene"; misafir kimliği yoksa önce `ensureIdentity()`.
- Bugün ekranına (`/`) ve TopBar'a "Dünkü dosya" bağlantısı (dünün tarihi = bugünün setinin `date`'i − 1 gün; yoksa gizle) ve açılış dosyasında "Bugünün dosyası" bağlantısı.
- Paylaşım/OG görseli YOK (F5).

## 2. Sade admin — `src/routes/admin/+page.svelte` (tek sayfa, sekmeler: Özet · Taslaklar · Raporlar · Üretim)
- Oturum yoksa ya da rol admin değilse: küçük giriş formu (kullanıcı adı/parola → `login()`); admin değilse "Bu sayfa yöneticiler içindir".
- Özet: `approved_ahead` (< 3 ise kırmızı uyarı), drafts, open_reports, son üretim.
- Taslaklar: `status=draft` (ve filtreyle approved/rejected) setler; her set kartları ile, yalan kartı kırmızı çerçeveli, `true_text`, `why_plausible`, `mutation_type`, `difficulty`, her kartın `source_quote` + kaynak linki görünür. Kart metni satır içi düzenlenebilir (textarea, kaydet → PATCH cards). Onayla / Reddet düğmeleri (reddetmeden önce onay sorusu). Hata mesajları (409/422) API'nin `detail`'iyle gösterilir.
- Raporlar: açık raporlar (set tarihi, kart, sebep, yalan mı); Kabul (+ opsiyonel düzeltme notu) / Reddet.
- Üretim: gün sayısı (1–14) + "Üret" → 202 → koşular listesi (5 sn'de bir yoklama, koşu `running` iken), koşu detayında log satırları.
- Tasarım: aynı tokenlar, ama süssüz (enstrüman yok, animasyon yok); yoğun bilgi, tablolar okunaklı. `noindex` meta.

## 3. Erişilebilirlik taraması (Bugün + Açılış + Admin)
- Odak sırası mantıklı, görünür odak halkası; damga/yırtık/ibre sonuçları `aria-live="polite"` bölgeden metin olarak duyurulur; dekoratif SVG/canvas `aria-hidden`; ibre için `role="img"` + `aria-label`; renk tek bilgi taşıyıcısı değil (YALAN/DOĞRU metinleri var); WCAG AA kontrast (açık + karanlık oda); 200% yakınlaştırmada taşma yok; 360px'te yatay kaydırma yok.

## Testler — `tests/e2e/reveal.spec.ts` (+ `admin.spec.ts`)
- `/dosya/2026-12-17`: yalan kartında YALAN ve "Gerçeği:" metni, doğru kartlarda DOĞRU, kaynak linkleri `https://en.wikipedia.org/` ile başlar ve `oldid=` içerir, ibre bölgesi var; reduced-motion ile anında son hâl; "Animasyonu atla" çalışır; `/dosya/2099-01-01` → 404 dili; `/dosya/<bugünün tarihi 2026-12-18>` → `/`'a yönlenir; hata bildir formu gönderilir (201 → teşekkür metni).
- Admin: oturumsuz `/admin` giriş formunu gösterir; yanlış parola → hata metni. (Admin kullanıcısı gerektiren akışları test ETME.)
- Ekran görüntüleri `test-results/` altına: `reveal-light.png`, `reveal-dark.png`, `reveal-mobile.png` (360px), `admin-login.png`. Tam sayfa, animasyon bitmiş hâl.
- Mevcut `today.spec.ts` yeşil kalmalı.

## Kalite kapısı (hepsi geçmeden bitirme) — `frontend/` içinde
- `pnpm check` → 0 hata, 0 uyarı
- `pnpm build` → başarılı, `build/index.html` içinde CSP meta etiketi
- `VITE_API_PROXY=http://127.0.0.1:8077 pnpm test:e2e` → hepsi yeşil
- Yeni bağımlılık ekleme (gsap zaten var). Harici CDN/font/görsel YOK (CSP).

## Bitince
Kısa rapor: dosyalar, komut çıktılarının son satırları, ekran görüntüsü yolları, bilinen eksikler.
