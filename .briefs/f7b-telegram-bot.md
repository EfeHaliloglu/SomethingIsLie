# Görev: F7b — Herkese açık Telegram botu (Günün Yalanı)

Çalışma klasörü: **E:\SomethingIsWrong** (dal `faz/f7-sonrasi`). YALNIZCA şu yollarda çalış: `backend/app/bot/` (yeni), `backend/app/config.py` (yalnızca yeni ayarlar), `backend/tests/test_bot.py` (yeni), `deploy/docker-compose.yml`, `.env.example`, `docs/DEPLOY.md` (yeni bölüm). `frontend/`'e DOKUNMA (başka biri orada çalışıyor). git komutu çalıştırma.
ÖNCE OKU: `docs/ROADMAP.md` (`read:public` kapsamı, F7), `backend/app/alerts.py` (mevcut Telegram kullanımı), `backend/app/api/sets.py` + `backend/app/schemas/sets.py` (botun okuyacağı yanıt şekilleri), `backend/app/api/keys.py`, `backend/app/scheduler.py` (zamanlama deseni), `deploy/docker-compose.yml`, `docs/DEPLOY.md`.

## Mimari (değiştirme)
- Bot **veritabanına bağlanmaz ve uygulama modellerini import etmez**. Yalnızca kendi API'mizin herkese açık uçlarını HTTP ile okur: `GET /api/v1/sets/today`, `GET /api/v1/sets/{date}`, `GET /api/v1/sets?limit=2`. Başlangıçta `GET /api/v1/keys/whoami` ile `read:public` anahtarını doğrular (anahtar `X-API-Key` başlığıyla her istekte gönderilir). Böylece açılmamış setin cevabını sızdırması yapısal olarak imkânsızdır — bu ilkeyi modül docstring'ine yaz.
- Telegram: `httpx` ile long polling (`getUpdates`, `timeout=30`, `offset` takibi), `sendMessage` (`parse_mode="HTML"`, metinler `html.escape` ile kaçışlı, `disable_web_page_preview=True`). Yeni bağımlılık EKLEME (python-telegram-bot vb. yok).
- Çalıştırma: `python -m app.bot` (`backend/app/bot/__main__.py`). Yapı: `client.py` (API okuyucu), `telegram.py` (ince Telegram istemcisi), `messages.py` (saf biçimlendirme fonksiyonları — test edilebilir), `store.py` (abonelikler), `main.py` (döngü + günlük duyuru zamanlayıcısı).
- Ayarlar (`config.py`'ye, hepsi opsiyonel): `telegram_public_bot_token: str | None` (admin uyarı botundan **ayrı** bot), `bot_api_base: str = "http://api:8000"`, `bot_api_key: str | None` (`read:public` kapsamlı), `bot_state_path: str = "/data/bot-state.json"`. Herkese açık oyun linkleri için mevcut `public_origin` ayarını kullan. Token ya da anahtar yoksa `python -m app.bot` açık bir hata mesajıyla çıkış kodu 2 ile kapanır.
- Hata dayanıklılığı: API ya da Telegram hatasında üstel geri çekilme (≤60 sn), döngü ölmez; 429'da Telegram'ın `retry_after` değerine uy. Token loglara yazılmaz (URL'leri loglama).

## Komutlar (Türkçe, kısa, oyunun dava dosyası dili)
- `/start`, `/yardim` — ne olduğunu ve komutları anlatır.
- `/bugun` — bugünün dosyası: "Dosya No. N · tarih", beş kart numaralı (1–5, kategori etiketiyle), "Biri yalan. Oyna: {public_origin}/" ve açılış saati (İstanbul saatiyle, ör. "Yarın 09.00'da açılır"). Bugün set yoksa nazik mesaj.
- `/dun` — son açılan dosya: yalanın hangi kart olduğu, yalan metni ve doğrusu (`true_text`), kaynak madde başlığı + `oldid`'li link, oyuncu istatistiği varsa "Oyuncuların %X'ini kandırdı" ve "N oyuncu". Link: `{public_origin}/dosya/{tarih}`.
- `/abone` — sohbeti günlük duyuruya kaydeder; `/abonelik_iptal` — çıkarır. Abonelikler `bot_state_path` JSON dosyasında (`{"offset": int, "chats": [chat_id, ...]}`), atomik yazma (geçici dosya + `os.replace`).
- Bilinmeyen komut ya da düz metin: kısa yardım ipucu. Grup sohbetlerinde `/bugun@BotAdi` biçimini de tanı.
- **Günlük duyuru:** her gün 09.02'de (Europe/Istanbul) abonelere tek mesaj: dünkü dosyanın açıldığını ve yalanın kaçıncı kart olduğunu + bugünün dosyasının yayında olduğunu söyler (kart metinleri duyuruda yok, yalnızca linkler). Aynı gün iki kez gönderilmez (son gönderim tarihi state dosyasında `last_broadcast`). Telegram 403 (bot engellenmiş) dönen sohbet abonelikten düşürülür.

## Testler — `backend/tests/test_bot.py` (ağ yok; `httpx.MockTransport`)
- `messages.py`: açılmamış set mesajı yalnızca kart metni/kategori/numara içerir; API yanıtına sahte `is_lie`/`true_text` alanları eklense bile çıktıda görünmez (biçimlendirici yalnızca beklenen alanları okur). Açılmış set mesajı doğru kart numarasını, `true_text`'i ve kaynak linkini içerir; HTML kaçışı (`<`, `&`) doğru.
- Komut ayrıştırma: `/bugun`, `/bugun@GununYalaniBot`, `/BUGUN`, boşluklu argümanlar.
- `store.py`: abone ol/çık, yeniden yükleme, bozuk JSON dosyasında boş durumla başlama.
- Duyuru: 09.01'de gönderilmez, 09.02'de bir kez gönderilir, aynı gün tekrar gönderilmez; 403 dönen sohbet listeden çıkar.
- Başlangıç doğrulaması: `whoami` 401/403 → anlamlı hata.
- Saat için zaman enjeksiyonu kullan (gerçek `sleep`/saat yok).

## Dağıtım
- `deploy/docker-compose.yml`: `bot` servisi (`<<: *app`, `command: ["python", "-m", "app.bot"]`, `BOT_API_BASE: http://api:8000`, `api` sağlıklı olunca başlar, `bot_data:/data` volume'ü). Token tanımlı değilse servisin kapalı kalması için compose `profiles: ["bot"]` kullan ve DEPLOY.md'de `docker compose --profile bot up -d` anlat.
- `.env.example`: `TELEGRAM_PUBLIC_BOT_TOKEN=`, `BOT_API_KEY=` (yorum: `uv run python -m app.cli create-api-key`… — mevcut CLI'da `read:public` anahtar üretmenin yolu ne ise onu yaz; yoksa `POST /api/v1/me/api-keys` ile admin hesabından nasıl alınacağını yaz. Var olmayan bir komut UYDURMA, `backend/app/cli.py` ve `backend/app/api/me.py`'yi oku).
- `docs/DEPLOY.md`: "Telegram botu (isteğe bağlı)" bölümü: BotFather'dan token, read:public anahtar, profil ile başlatma, komut listesini BotFather'a `setcommands` ile girme metni.

## Kalite kapısı — `backend/` içinde
- `uv run pytest -q` → hepsi yeşil (mevcut 137 test dahil) · `uv run ruff check .` ve `uv run ruff format --check .` temiz · `uv run mypy app` → hata yok.

## Bitince
Kısa rapor: dosyalar, komut çıktılarının son satırları, bilinen eksikler.
