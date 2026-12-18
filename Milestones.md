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
| F3 | İçerik motoru | Kayıtlı LLM yanıtlarıyla hat uçtan uca bir set üretiyor, alıntı filtresi testli, admin onaylayabiliyor | ⬜ |
| F4 | Yalan Makinesi arayüzü | Bugün + Açılış ekranları gerçek API'ye bağlı, klavyeyle oynanabiliyor, reduced-motion çalışıyor | ⬜ |
| F5 | Sicil ve paylaşım | Sicil, arşiv, OG görseli, Arka oda tamam | ⬜ |
| F6 | Yayın hazırlığı | Üretim compose + Caddy + deploy workflow + yedek scripti + `docs/DEPLOY.md` | ⬜ |
| F7 | Sonrası | Masa, Telegram botu, ses, İngilizce | ⬜ |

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

- [ ] `llm/provider.py` arayüzü + `anthropic_provider.py` (structured output) + `FakeProvider` (fikstür) — Claude
- [ ] `content/wiki.py` (MediaWiki API, kategori izin listesi, oldid) — Neon
- [ ] `content/extract.py` + birebir alıntı doğrulaması (normalize edilmiş eşleşme) — Claude
- [ ] `mutate.py`, `verify.py` (çelişki), kör çözücü, üslup/uzunluk kontrolü — Neon brief + Claude inceleme
- [ ] `pipeline.py` + `generation_runs` + `prompts/` v1 — Claude
- [ ] Admin uçları + sade `/admin` sayfası, rapor listesi — Neon
- [ ] `scheduler.py`: 09.00 yayın/açılış, Pazar 22.00 üretim, "yedekte < 3 set" uyarısı (log + opsiyonel Telegram webhook) — Claude

## F4 · Yalan Makinesi arayüzü

- [ ] Yazı tipleri (Fraunces, Newsreader, IBM Plex Mono — self-hosted), kağıt dokusu, karanlık oda — Neon
- [ ] `lib/api`: bellekte access token, sessiz yenileme, misafir akışı — Claude
- [ ] `Needle.svelte` (canvas iğne, davranışa bağlı titreme, kart başına şerit kaydı) — Neon, Claude inceler
- [ ] `InkWell.svelte` (basılı tut → mürekkep, çift dokunuş geri al, klavye ±5, aria) — Neon, Claude inceler
- [ ] `Stamp.svelte`, `TearReveal.svelte` — Neon
- [ ] Bugün (`/`) ve Açılış (`/dosya/[tarih]`) ekranları — Neon + Claude
- [ ] Erişilebilirlik ve `prefers-reduced-motion` taraması — Claude

## F5 · Sicil ve paylaşım

- [ ] `/sicil` kalibrasyon eğrisi (el çizimi SVG), seri, mutasyon profili — Neon
- [ ] `/arsiv` takvim + puansız oynama — Neon
- [ ] OG görseli (Pillow, cevapsız) — Claude
- [ ] `/arka-oda` sayfası (lisans/atıf dahil), `/giris` — Neon

## F6 · Yayın hazırlığı

- [ ] `deploy/docker-compose.yml`, `Caddyfile` (güvenlik başlıkları, CSP), `backup.sh` — Claude
- [ ] `deploy.yml` (ARM64 buildx → GHCR → SSH) — Claude
- [ ] `docs/DEPLOY.md`: Oracle kurulumu, iptables, SSH sertleştirme, DuckDNS, PAYG + bütçe uyarısı, UptimeRobot — Claude
- [ ] KVKK aydınlatma metni sayfası — Claude
- [ ] (Proje sahibi) Makineyi aç, alan adını bağla, `.env`'yi oluştur, kapalı betayı yürüt

## F7 · Sonrası

- [ ] Masa, Telegram botu, ses efektleri, İngilizce

## Karar günlüğü

- 2026-12-19: "Açıldı mı?" kararı zamana bağlı (`is_revealed`), zamanlayıcıya değil. Açılış işi gecikirse ilk istek `ensure_revealed` ile işler (FOR UPDATE + tekrar çalıştırılabilir).
- 2026-12-19: Arşivden oynama sunucuda saklanmaz; açılmış setin cevabı zaten herkese açık, puan istemcide hesaplanır.
- 2026-12-19: Seri (streak) okuma anında hesaplanır; kalibrasyon ve mutasyon istatistikleri açılışta `user_stats`'a yazılır. Kanma tanımı: yalana verilen güven en yüksek değerden düşükse (beraberlik kanmamış sayılır).
- 2026-12-19: Seed alıntıları çok parçalı olabilir (` […] ` ile ayrılır); her parça sabitlenmiş revizyon metninde birebir doğrulanır.

- 2026-12-19: JWT anahtar dönüşü scheduler'dan çıkarıldı, sunucu cron'una taşındı (`rotate-jwt-key` .env'yi yazar, ardından `docker compose restart api`); scheduler konteyneri API'yi yeniden başlatamaz. Refresh token'lar opak olduğu için dönüş kimseyi oturumdan atmaz.
- 2026-12-19: Önyükleme admin anahtarının hash'i tam anahtar üzerinden alınır; veritabanındaki anahtarlarda yalnızca sırrın hash'i durur.
- 2026-12-19: Neon her görevde `--effort high` ile çalıştırılıyor (kullanıcı isteği).

- 2026-12-18: Roadmap güncellendi — misafir token'ı (HttpOnly çerez + hash), `card_reports`, `PATCH/DELETE /me`, `daily_sets.number`, 09.00–09.00 oyun günü, model adları (Sonnet 5.5 / Haiku 5.5), F6'da sahibe bırakılan adımlar ayrıldı.
