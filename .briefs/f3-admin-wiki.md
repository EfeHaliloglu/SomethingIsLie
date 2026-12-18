# Görev: F3 — Vikipedi istemcisi ve admin uçları (Günün Yalanı)

Proje: E:\SomethingIsWrong, backend `backend/` (dal `faz/f3-icerik`; başka bir ajan aynı dalda `app/content/pipeline.py`, `app/content/extract*`, `app/llm/*`, `app/scheduler.py` üzerinde çalışıyor — onlara DOKUNMA).
Bağlam: docs/ROADMAP.md "İçerik motoru", "API uç noktaları" (admin satırları), "Riskler" (Hata bildir → düzeltme notu).
git komutu çalıştırma. SADECE şu dosyalara yaz: `app/content/wiki.py`, `app/api/admin.py`, `app/schemas/admin.py`, `tests/test_wiki.py`, `tests/test_admin.py`.

## HAZIR (değiştirme)
Modeller (`app/models/*`: DailySet, Card, Source, CardReport, GenerationRun, SetStatus, PLAYABLE_STATUSES), `app/security/deps.py` (`AdminDep` → `AdminActor(user, api_key)`; admin rolündeki kullanıcı Bearer ile YA DA `admin` kapsamlı `X-API-Key` ile geçer), `app/game/clock.py` (`NowDep`), `app/game/calendar.py` (`game_date`), `app/content/pipeline.py` (`start_run(session, trigger=...)`, `execute_run(run_id, days)`), `tests/conftest.py` (`client`, `session`, `make_client`, `make_set`, `clock`, `register`, `bearer`).

## 1. `app/content/wiki.py` — MediaWiki istemcisi
```python
@dataclass(frozen=True)
class Article:
    lang: str; title: str; oldid: int; url: str; text: str

class WikiClient:
    def __init__(self, http: httpx.AsyncClient | None = None, *, min_interval: float = 1.0) -> None: ...
    async def fetch(self, title: str, lang: str = "en") -> Article | None: ...
    async def aclose(self) -> None: ...
```
- `https://{lang}.wikipedia.org/w/api.php` — `action=query&prop=extracts|revisions|pageprops&explaintext=1&rvprop=ids&redirects=1&format=json&formatversion=2&titles=...`.
- User-Agent: `"gunun-yalani/0.1 (educational trivia game)"` (kişisel bilgi YOK).
- İstekler arasında en az `min_interval` saniye (asyncio.Lock + monotonic). 429/503'te `Retry-After` (yoksa 5, 10, 20 sn) ile en fazla 3 yeniden deneme; sonra `WikiError`.
- Sayfa yoksa (`missing`) ya da anlam ayrımı sayfasıysa (`pageprops.disambiguation`) → `None`.
- Metinden şu bölümleri ve sonrasını at: "See also", "References", "Notes", "Explanatory notes", "Citations", "Further reading", "External links", "Bibliography", "Sources" (düz metinde `== Başlık ==` satırları).
- `url` = `https://{lang}.wikipedia.org/w/index.php?title=<urlencoded başlık>&oldid=<revid>` (başlıktaki boşluk `_` değil, urlencode ile `+` ya da `%20` kabul).
- Testler (`tests/test_wiki.py`) `httpx.MockTransport` ile: başarı, missing → None, disambiguation → None, 429 sonra başarı (min_interval=0 ve uyku monkeypatch'li — test hızlı olmalı), bölüm kırpma, url biçimi. Gerçek ağa ÇIKMA.

## 2. `app/schemas/admin.py` + `app/api/admin.py` (router prefix `/admin`, main.py'de kayıtlı; her uç `AdminDep` ister)
- `GET /admin/sets?status=<opsiyonel>&limit=50&offset=0` → `{"items": [AdminSetOut], "total": n}`, publish_date artan. `AdminSetOut`: id, number, publish_date, status, lie_position, difficulty, approved_at, generation_run_id, correction_note, cards: [AdminCardOut] (position, text, category, is_lie, true_text, mutation_type, why_plausible, source_quote, source {lang,title,url,oldid}).
- `GET /admin/sets/{id}` → AdminSetOut; yoksa 404.
- `PATCH /admin/sets/{id}` gövde `{action?: "approve"|"reject", cards?: [{position: 1-5, text?: str (60-220 karakter), true_text?: str, category?: str}]}`:
  - `revealed` durumundaki set → 409. Yayın günü gelmiş (publish_date <= game_date(now)) bir sette kart metni düzenlemek → 409 (oyuncular görmüş olabilir).
  - Kart düzenlemeleri uygulanır; `true_text` sadece yalan kartında düzenlenebilir (doğru kartta → 422).
  - approve → status="approved", approved_at=now, approved_by=actor.user.id (API anahtarıyla gelindiyse None). reject → status="rejected". Sadece draft/approved/rejected arası geçiş (published/revealed'dan geçiş 409).
  - Yanıt: güncel AdminSetOut.
- `GET /admin/reports?status=open` → `[ReportOut]`: id, status, reason, created_at, set_date, set_number, card_position, card_text, is_lie (açılmamış set bile olsa admin görür).
- `PATCH /admin/reports/{id}` gövde `{status: "accepted"|"dismissed", correction_note?: str (≤1000)}` → ReportOut. accepted + correction_note → ilgili DailySet.correction_note = not.
- `POST /admin/generate` gövde `{days: int 1..14 = 7}` → 202 `{"run_id": ...}`: `run = await start_run(session, trigger="manual")`, sonra FastAPI `BackgroundTasks` ile `execute_run(run.id, days)`.
- `GET /admin/runs?limit=20` → `[RunOut]` (id, started_at, finished_at, status, trigger, sets_created, tokens_in, tokens_out) yeni → eski. `GET /admin/runs/{id}` → RunOut + `log`.
- `GET /admin/overview` (NowDep) → `{approved_ahead: publish_date > game_date(now) ve status approved olan set sayısı, drafts: draft sayısı, open_reports: n, last_run: RunOut|null}`.
- Testler (`tests/test_admin.py`): oyuncu 403, anonim 401; admin kullanıcı (kayıt sonrası DB'de role='admin' yap) ve `admin` kapsamlı önyükleme anahtarı (bkz. tests/test_api_keys.py::test_bootstrap_admin_key_from_env_hash deseni) ile erişim; listeleme/filtre; approve/reject geçişleri; revealed → 409; yayınlanmış sette metin düzenleme → 409; doğru karta true_text → 422; rapor kabul + düzeltme notu sete yazılır; overview sayıları; generate 202 (`app.api.admin.execute_run`'ı monkeypatch ile sahte async fonksiyona çevir — gerçek hattı ÇALIŞTIRMA); runs listesi.

## Kalite kapısı (hepsi geçmeden bitirme) — `backend/` içinde
- `uv run pytest -q tests/test_wiki.py tests/test_admin.py` yeşil, sonra `uv run pytest -q` (tüm paket; başka ajanın yarım işi yüzünden ilgisiz bir test düşerse raporla, düzeltmeye çalışma)
- `uv run ruff check app/content/wiki.py app/api/admin.py app/schemas/admin.py tests/test_wiki.py tests/test_admin.py` ve `uv run ruff format` aynı dosyalar
- `uv run mypy app` — senin dosyalarında hata olmamalı

## Bitince
Kısa rapor: dosyalar, komut çıktılarının son satırları, öneriler.
