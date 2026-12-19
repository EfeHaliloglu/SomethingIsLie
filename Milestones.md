# Milestones — Günün Yalanı

Ana belge: [`docs/ROADMAP.md`](docs/ROADMAP.md). Bu dosya onun uygulama planı: hangi sırayla, kim yapıyor, kapı ne.

## Çalışma düzeni

- **Claude (ana beyin):** Plan, mimari kararlar, güvenlik açısından kritik kod, testlerin sözleşmesi, içerik doğruluğu (seed setleri), her çıktının gözden geçirilmesi ve son onay.
- **Neon High (`agy`, `gemini-4-neon-high`):** İyi tanımlanmış, sınırları belli görevler: iskeletler, CRUD uçları, arayüz bileşenleri, tekrarlayan kod. Her görev yazılı bir brief ile verilir, çıktı Claude tarafından okunur ve testlerle doğrulanır.
- **Kural:** Neon'un yazdığı hiçbir şey testler geçmeden ve Claude okumadan commit'lenmez.
- **Dallar:** Her faz `faz/fN-...` dalında yapılır, kapı geçince `main`'e `--no-ff` ile birleştirilip GitHub'a push edilir.
- **Test önce:** Puanlama, token dönüşü, tekrar kullanım tespiti, "cevap sızmaz" testleri koddan önce yazılır.

## Kapılar ve durum

| Faz | İçerik | Kapı (kabul kriteri) | Durum |
| --- | --- | --- | --- |
| F0 | Temel iskelet | `uv run pytest` ve `pnpm check` yeşil, CI dosyası hazır, `docker compose up` ile api+db ayağa kalkıyor | ✅ |
| F1 | Kimlik ve güvenlik | Kayıt/giriş/refresh/rotation/reuse/logout/api-key testleri gerçek Postgres'te yeşil | ✅ |
| F2 | Oyun çekirdeği | Seed ile bugünün seti oynanabiliyor, açılış işi puanı hesaplıyor, sızıntı testi yeşil | ✅ |
| F3 | İçerik motoru | Kayıtlı LLM yanıtlarıyla hat uçtan uca bir set üretiyor, alıntı filtresi testli, admin onaylayabiliyor | ✅ |
| F4 | Yalan Makinesi arayüzü | Bugün + Açılış ekranları gerçek API'ye bağlı, klavyeyle oynanabiliyor, reduced-motion çalışıyor | ✅ |
| F5 | Sicil ve paylaşım | Sicil, arşiv, OG görseli, Arka oda tamam | ✅ |
| F6 | Yayın hazırlığı | Üretim compose + Caddy + deploy workflow + yedek scripti + `docs/DEPLOY.md` | ✅ kod tarafı · sunucu ve beta proje sahibinde |
| F7 | Sonrası | Masa, Telegram botu, ses, İngilizce | ✅ |

## F0 · Temel

- [x] Git, `.gitignore`, `.env.example`, `.pre-commit-config.yaml` (gitleaks) — Claude
- [x] `backend/` uv projesi: FastAPI app, `config.py` (pydantic-settings), `db.py`, `/api/v1/health`, ruff + mypy + pytest ayarı, testcontainers fikstürü, Dockerfile — Claude
- [x] `frontend/` SvelteKit + TS + adapter-static, `tokens.css` taslağı, `i18n/tr.json`, Vite `/api` proxy — Neon
- [x] Geliştirme `docker-compose.yml` (db, api) — Claude
- [x] `.github/workflows/ci.yml` — Claude

## F1 · Kimlik ve güvenlik

- [x] Testler önce: `test_auth.py`, `test_refresh_rotation.py`, `test_api_keys.py`, `test_guests.py` — Claude
- [x] Modeller + ilk Alembic migration (`users`, `guests`, `refresh_tokens`, `api_keys`) — Claude
- [x] `security/passwords.py`, `jwt.py` (kid), `tokens.py` (refresh rotation), `api_keys.py`, `deps.py` — Claude (güvenlik kritik)
- [x] `api/auth.py`, `api/guests.py`, `api/me.py` (api-keys, PATCH/DELETE me) uçları — Neon, Claude inceler
- [x] `cli.py`: `create-admin-key`, `rotate-jwt-key` — Neon
- [x] slowapi hız sınırları — Claude

## F2 · Oyun çekirdeği

- [x] `game/scoring.py` testleri (roadmap tablosundaki 90/40/60/100/0 değerleri) ve uygulaması — Claude
- [x] `game/calendar.py` (09.00 sınırı) testli — Claude
- [x] Modeller + migration (`sources`, `daily_sets`, `cards`, `submissions`, `user_stats`, `set_stats`, `card_reports`) — Claude
- [x] Seed: 7 elle yazılmış set, gerçek Vikipedi kaynaklı, birebir alıntılı — Claude (doğruluk kritik, devredilmez)
- [x] `/sets/today`, mühürleme, `/sets/{date}`, `/sets`, rapor ucu — Neon, Claude inceler
- [x] Açılış işi: puanlar, `set_stats` (kandırma oranı, en yalan gibi duran gerçek), `user_stats` (kalibrasyon kovaları, seri, mutasyon başarısı) — Claude
- [x] Sızıntı testi: açılmamış set için hiçbir uç `is_lie`/`lie_position`/`true_text` döndürmez — Claude

## F3 · İçerik motoru

- [x] `llm/provider.py` arayüzü + `anthropic_provider.py` (structured output, Sonnet 5.5 + sunucu tarafı ret yedeği, Haiku 5.5 kör çözücü) + `FakeProvider` — Claude
- [x] `content/wiki.py` (MediaWiki API, oldid, bölüm kırpma, 429 geri çekilme ≤60 sn) — Neon, Claude inceledi
- [x] `content/verify.py` birebir alıntı doğrulaması (normalize edilmiş, çok parçalı " […] ") — Claude
- [x] `content/topics.py` konu havuzu (8 kategori, ~190 madde) + yasak konu anahtar kelime filtresi — Claude
- [x] `pipeline.py`: çıkar → alıntı doğrula → boz → Türkçe yaz (uzunluk/üslup) → kart-alıntı denetimi (doğru=destekli, yalan=çelişik) → kör çözücü (≥%60 güven = fazla kolay → yeniden boz) → taslak — Claude
- [x] `generation_runs` tablosu + migration, `prompts/v1/` (sürümlü istemler) — Claude
- [x] Admin uçları (`/admin/sets`, onay/ret/düzenleme, raporlar, `/admin/generate`, çalışmalar, özet) — Neon; Claude: çift tetikleme 409, çakışan onay 409
- [x] `scheduler.py` + `jobs.py`: 09.00 açılış/yayın (idempotent, başlangıçta telafi), Pazar 22.00 üretim, 12.00 yedek kontrolü; `alerts.py` (log + opsiyonel Telegram) — Claude
- [x] `cli.py generate --days N` (elle üretim) — Claude
- [x] Sade `/admin` sayfası (F4b) — Neon

## F4 · Yalan Makinesi arayüzü

- [x] Yazı tipleri (Fraunces, Newsreader, IBM Plex Mono — self-hosted), kağıt dokusu, karanlık oda — Neon
- [x] `lib/api`: bellekte access token, sessiz yenileme, misafir akışı — Claude
- [x] `Needle.svelte` (canvas iğne, davranışa bağlı titreme, kart başına şerit kaydı) — Neon, Claude inceler
- [x] `InkWell.svelte` (basılı tut → mürekkep, çift dokunuş geri al, klavye ±5, aria) — Neon, Claude inceler
- [x] `Stamp.svelte`, `TearReveal.svelte` — Neon
- [x] Bugün (`/`) ve Açılış (`/dosya/[tarih]`) ekranları — Neon + Claude
- [x] Erişilebilirlik ve `prefers-reduced-motion` taraması — Claude

## F5 · Sicil ve paylaşım

- [x] `/sicil` kalibrasyon eğrisi (el çizimi SVG), seri, mutasyon profili — Neon
- [x] `/arsiv` takvim + puansız oynama — Neon
- [x] OG görseli (Pillow, cevapsız) — Claude
- [x] `/arka-oda` sayfası (lisans/atıf dahil), `/giris` — Neon

## F6 · Yayın hazırlığı

- [x] `deploy/docker-compose.yml`, `Caddyfile` (güvenlik başlıkları, CSP), `backup.sh` — Claude
- [x] `deploy.yml` (ARM64 buildx → GHCR → SSH) — Claude
- [x] `docs/DEPLOY.md`: Oracle kurulumu, iptables, SSH sertleştirme, DuckDNS, PAYG + bütçe uyarısı, UptimeRobot — Claude
- [x] KVKK aydınlatma metni sayfası — Claude
- [ ] (Proje sahibi) Makineyi aç, alan adını bağla, `.env`'yi oluştur, kapalı betayı yürüt

## F7 · Sonrası

- [x] Masa backend: `tables`/`table_members`, davet kodu (8 karakter, karışmayan alfabe), katıl/ayrıl/çıkar, haftalık sıralama (yalnızca açılmış setler), boş masa temizliği — Claude
- [x] Masa arayüzü: `/masa`, `/masa/[kod]`, davet linki, hafta gezinmesi — Neon, Claude inceledi
- [x] Ses efektleri (WebAudio sentezi, varsayılan kapalı) — Neon, Claude inceledi
- [x] Herkese açık Telegram botu (`python -m app.bot`, `read:public`, DB'ye bağlanmaz; `/bugun`, `/dun`, `/abone`, 09.02 duyurusu) — Neon; Claude: token log sızıntısı, `/data` izni, duyuru penceresi
- [x] İngilizce baskı backend: `daily_sets.lang`, `?lang=` uçları, istem v2, baskı başına yedek/üretim, paylaşım yerelleştirme — Claude
- [x] İngilizce başlangıç setleri (TR ile aynı kaynak ve alıntılar) — Claude (doğruluk kritik)
- [x] Konu havuzu tükenmesi düzeltildi (30 gün sonra yeniden kullanım, kullanılmış alıntı asla) — Claude
- [x] İngilizce arayüz (i18n, dil anahtarı, baskı seçimi, `check:i18n`) — Neon; Claude: Arka oda kaynak iddiası düzeltildi (havuz elle seçilmiş İngilizce Vikipedi maddeleri)
- [ ] (Öneri) Konu havuzunu büyütmek: 200 madde günde 5 madde tüketimiyle sınırda; 500+ hedef

## Karar günlüğü

- 2026-12-19: "Açıldı mı?" kararı zamana bağlı (`is_revealed`), zamanlayıcıya değil. Açılış işi gecikirse ilk istek `ensure_revealed` ile işler (FOR UPDATE + tekrar çalıştırılabilir).
- 2026-12-19: Arşivden oynama sunucuda saklanmaz; açılmış setin cevabı zaten herkese açık, puan istemcide hesaplanır.
- 2026-12-19: Seri (streak) okuma anında hesaplanır; kalibrasyon ve mutasyon istatistikleri açılışta `user_stats`'a yazılır. Kanma tanımı: yalana verilen güven en yüksek değerden düşükse (beraberlik kanmamış sayılır).
- 2026-12-19: Seed alıntıları çok parçalı olabilir (` […] ` ile ayrılır); her parça sabitlenmiş revizyon metninde birebir doğrulanır.

- 2026-12-19: JWT anahtar dönüşü scheduler'dan çıkarıldı, sunucu cron'una taşındı (`rotate-jwt-key` .env'yi yazar, ardından `docker compose restart api`); scheduler konteyneri API'yi yeniden başlatamaz. Refresh token'lar opak olduğu için dönüş kimseyi oturumdan atmaz.
- 2026-12-19: Önyükleme admin anahtarının hash'i tam anahtar üzerinden alınır; veritabanındaki anahtarlarda yalnızca sırrın hash'i durur.
- 2026-12-19: Neon her görevde `--effort high` ile çalıştırılıyor (kullanıcı isteği).

- 2026-12-18: Roadmap güncellendi — misafir token'ı (HttpOnly çerez + hash), `card_reports`, `PATCH/DELETE /me`, `daily_sets.number`, 09.00–09.00 oyun günü, model adları (Sonnet 5.5 / Haiku 5.5), F6'da sahibe bırakılan adımlar ayrıldı.
- **2026-12-19 · F3:** Reddedilen set tarih/numarayı bloke etmesin diye `daily_sets.publish_date` ve `number` tekilliği kısmi indekse (`status <> 'rejected'`) çevrildi. Set numarası yayın tarihinden türetiliyor (oyuncu "Dosya No."yu tarih sırasıyla görür). Kör çözücü yalana ≥%60 güven verirse set "fazla kolay" sayılıp yalan yeniden üretiliyor (en fazla 3 deneme). Üretim modeli Sonnet 5.5 + sunucu tarafı ret yedeği (`fallbacks: "default"`), kör çözücü Haiku 5.5 (low effort).
- **2026-12-19 · F4:** Bugün ve Açılış ekranları Neon'dan, Claude incelemesiyle. API istemcisinde access token yalnızca bellekte; sekmeler arası yenileme Web Locks ile tek uçuşlu (refresh rotation'da sahte "yeniden kullanım" alarmını önler). Açılmış yalan kartında `why_plausible` API'ye eklendi. E2E testleri Playwright ile; API portu `VITE_API_PROXY` ile seçiliyor.
- **2026-12-19 · F5:** Paylaşım görseli sunucuda Pillow ile; kart metni ve yalanın yeri asla yer almaz, açılıştan önce yalnızca "mühürlendi". Kalibrasyon notu ECE'den (kova orta noktası vs gerçekleşen oran), en az 3 oyun. Arşiv denemesi istemcide puanlanır, sunucuya gönderilmez.
- **2026-12-19 · F7:** Masa sıralaması Pazartesi–Pazar oyun haftası; varsayılan hafta son açılan dosyanınki (Pazartesi sabahı geçen haftanın sonucu görünür). Üye olmayan için masa 404 (varlığı sızmaz). Sahip hesabını silerse sahiplik en eski üyeye geçer. Telegram botu yalnızca herkese açık API'yi okur, admin uyarı botundan ayrı token kullanır, compose `profiles: ["bot"]` ile isteğe bağlı. Zamanlayıcıda httpx INFO logu kapatıldı (Telegram URL'sindeki token loga düşüyordu — F3'ten kalma hata).
- **2026-12-19 · F7 İngilizce:** Dil = içerik baskısı (`tr`/`en`); her baskının kendi günlük seti ve dosya numarası var, kaynaklar ikisinde de İngilizce Vikipedi. İngilizce ürün adı "Lie of the Day" (proje sahibi onayladı). Sicil istatistikleri ve seri baskıları birlikte sayar; Masa gün başına en iyi puanı sayar (iki baskı çift puan vermez). İstemler v2'ye taşındı (v1 kayıt için duruyor). `EDITIONS` ayarı hangi baskılar için yedek uyarısı ve Pazar üretimi yapılacağını belirler (varsayılan yalnızca `tr`). KVKK metni Türkçe bağlayıcı; İngilizce arayüzde kısa özet notu (proje sahibi onayladı).
- **2026-12-19 · F6:** İki imaj (`api`, `web` = frontend + Caddy), ARM64, GHCR. Getirme direktifleri SvelteKit'in hash'li `<meta>` CSP'sinde, `frame-ancestors` vb. Caddy başlığında. Yedek ve JWT dönüşü sunucu cron'unda (`.env` değişince `force-recreate`). SSH dağıtımı `DEPLOY_ENABLED` değişkeniyle açılır; host anahtarı sabitlenmiş. KVKK metnindeki saklama süreleri 04.30 temizlik işiyle uygulanıyor.

## Kaldığımız yer (2026-12-19 akşamı)

- F0–F7 `main`'de. F7: Masa, Telegram botu (isteğe bağlı compose profili), ses, İngilizce baskı ("Lie of the Day").
- İsteğe bağlı `.env`: İngilizce üretim için `EDITIONS=["tr","en"]`, bot için `TELEGRAM_PUBLIC_BOT_TOKEN` + `read:public` anahtar.
- Sunucu **ayakta** (2026-12-19): kiralık x86_64 VDS (4 çekirdek, 4 GB RAM, Ubuntu 24.04), https://87-232-127-195.sslip.io. Oracle A1 kapasitesi 637 denemede çıkmadı, deneme servisi kaldırıldı. İmajlar amd64 + arm64; `bootstrap.sh` x86 ve yalnız-root VDS'te çalışıyor; `main` push'u CI → imaj → sunucu güncellemesi zincirini çalıştırıyor (`DEPLOY_ENABLED=true`). Alan adı `efehaliloglu.com.tr` DNS'te henüz yok.
- Proje sahibinde kalan: sunucu `.env`'ye `ANTHROPIC_API_KEY`, `ADMIN_KEY.txt`'yi alıp sunucudan silmek, alan adı A kaydı, KVKK'da barındırma sağlayıcısı/bölge ve iletişim e-postası, kapalı beta.
- Sırada: beta geri bildirimi; konu havuzunu 500+ maddeye büyütmek.
