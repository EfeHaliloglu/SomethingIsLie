# Görev: F2 — Set uçları ve /me/stats (Günün Yalanı)

Proje: E:\SomethingIsWrong, backend `backend/`. Bağlam: docs/ROADMAP.md "Oyun mekaniği", "API uç noktaları", "Güvenlik" (cevap sızmaz kuralı).

## HAZIR olanlar (değiştirme; gerekirse raporda öner)
- Modeller: `app/models/game.py` (Source, DailySet, Card, Submission, SetStats, UserStats, CardReport, PLAYABLE_STATUSES)
- `app/game/calendar.py` (game_date, reveal_at, is_revealed), `app/game/clock.py` (`NowDep` — "şimdi" HER ZAMAN buradan alınır, `datetime.now()` çağırma), `app/game/scoring.py`, `app/game/stats.py` (`compute_streak`), `app/game/reveal.py` (`ensure_revealed`), `app/game/queries.py` (`get_visible_set` — görünürlük kuralı tek yer), `app/security/deps.py` (`PlayerDep`, `OptionalPlayerDep`, `CurrentUserDep`), `app/ratelimit.py` (`limiter`, `SUBMISSION`, `REPORT`), `app/main.py` (sets router kayıtlı, prefix `/api/v1`).
- Testler SÖZLEŞMEDİR, DEĞİŞTİRİLMEZ: `tests/test_sets_api.py`, `tests/test_no_leak.py`. Fikstürler `tests/conftest.py`'de (`make_set`, `clock`).

## Yazacağın dosyalar
1. `app/schemas/sets.py` — Pydantic modelleri. Açılmamış set için kart şeması YALNIZCA `position`, `text`, `category` içerir. Açılmış set için ayrı şema: + `is_lie`, `true_text`, `mutation_type`, `source_quote`, `source` {lang, title, url, oldid}. Tek bir şemada Optional alanlarla çözme: iki ayrı model kullan ki sızıntı yapısal olarak imkânsız olsun.
2. `app/api/sets.py`:
   - `GET /sets/today` (OptionalPlayerDep, NowDep): `get_visible_set(session, game_date(now), now)`; yoksa 404 ("Bugün için dosya yok"). Yanıt: `number`, `date` (ISO), `revealed: false`, `reveal_at` (UTC, `Z` ile biten ISO; ör. "2026-12-19T06:00:00Z"), `cards` (açılmamış şema), `submission` (oyuncunun kendi gönderimi: `confidences`, `dwell_ms`, `submitted_at`; yoksa null — score YOK).
   - `POST /sets/today/submission` (PlayerDep, NowDep) 201, `@limiter.limit(ratelimit.SUBMISSION)` (slowapi için `request: Request` parametresi şart). Gövde: `confidences: list[int]` tam 5 eleman, her biri 0..100, toplam 100; `dwell_ms: list[int] | None` 5 eleman, her biri 0..3_600_000. Doğrulama hatası 422 (Pydantic validator). Kullanıcı `polygraph_opt_in=False` ise dwell_ms kaydedilmez (None). Aynı oyuncu aynı sete ikinci kez → 409 (önce sorgula; IntegrityError'u da yakala → 409). Yanıt: `confidences`, `dwell_ms`, `submitted_at` (score yok).
   - `GET /sets/{d}` (`d: date` path param → bozuk tarih 422) (OptionalPlayerDep, NowDep): `get_visible_set` yoksa 404. `is_revealed(d, now)` ise önce `await ensure_revealed(session, dset, now)`, sonra açılmış yanıt: `number`, `date`, `revealed: true`, `lie_position`, `cards` (açılmış şema), `correction_note`, `stats` (SetStats satırından: players, fooled_rate, avg_score, avg_confidences, most_suspected_truth_position, avg_dwell_ms; satır yoksa null), `submission` (+ `score`). Açılmamışsa `/sets/today` ile aynı biçim (`reveal_at` dahil) ve cevapsız.
   - `GET /sets?limit=30&offset=0` (limit 1..100): görünür setler (PLAYABLE_STATUSES ve `publish_date <= game_date(now)`), yeni → eski. Yanıt `{"items": [...], "total": n}`; her öğe `number`, `date`, `revealed` (is_revealed), `played` (oyuncu gönderim yaptı mı; oyuncu yoksa false), `score` (sadece açılmışsa ve oynadıysa, yoksa null).
   - `POST /sets/{d}/cards/{position}/report` (PlayerDep, NowDep) 201, `@limiter.limit(ratelimit.REPORT)`. `position` 1..5 değilse 404 ya da 422; set görünür değilse 404. Gövde `reason` 1..500 karakter. CardReport (user_id veya guest_id). Yanıt `{"id": ..., "status": "open"}`.
3. `app/api/me.py` içine EKLE (mevcut kodu bozmadan): `GET /me/stats` (CurrentUserDep, NowDep): UserStats satırı (yoksa sıfır değerler) + `current_streak`, `best_streak` (`compute_streak(oynanan publish_date'ler, game_date(now))`; sadece kullanıcının gönderim yaptığı setlerin tarihleri) + `history`: puanlanmış gönderimler `[{date, number, score}]` tarihe göre artan. Alanlar: games_scored, avg_score, best_score, lies_caught, calibration, mutations, current_streak, best_streak, history. Şema `app/schemas/sets.py` içinde.

## Kurallar
- Açılmamış bir set için hiçbir yanıtta `is_lie`, `true_text`, `lie_position`, `mutation_type`, `why_plausible`, `source_quote`, `source` anahtarı olmamalı (test_no_leak bunu denetler). `why_plausible` hiçbir oyuncu ucunda dönmez (açılmış olsa bile) — admin'e özel.
- N+1 yok: `DailySet.cards` ve `Card.source` zaten selectin ile yükleniyor.
- Tipler: mypy strict. Ruff kurallarına uy.
- git komutu çalıştırma. Sadece yukarıdaki 3 dosyaya yaz.

## Kalite kapısı (hepsi geçmeden bitirme)
`backend/` içinde (Docker açık):
- `uv run pytest -q` — TÜM paket yeşil (eski 55 test dahil).
- `uv run ruff check . && uv run ruff format --check .`
- `uv run mypy app`

## Bitince
Kısa rapor: dosyalar, komut çıktılarının son satırları, önerilerin.
