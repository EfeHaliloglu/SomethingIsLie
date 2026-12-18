# Günün Yalanı

Her sabah 09.00'da beş bilgi. Biri yalan. Hangisi?

Oyuncu yalanı tahmin etmekle kalmaz, beş bilgiye 100 güven puanı dağıtır; puan Brier skoruyla hesaplanır, yani dürüst olmak en kârlı stratejidir. Ertesi sabah yalan, gerçeği ve kaynaklarıyla birlikte açıklanır.

- Ürün ve teknik plan: [`docs/ROADMAP.md`](docs/ROADMAP.md)
- Uygulama planı ve durum: [`Milestones.md`](Milestones.md)

## Geliştirme

Gerekenler: Docker, [uv](https://docs.astral.sh/uv/), Node 22+ ve pnpm.

```bash
cp .env.example .env          # değerleri doldur (JWT_KEYS, POSTGRES_PASSWORD ...)
docker compose up             # db + api (http://localhost:8000/api/docs)

cd frontend && pnpm install && pnpm dev   # http://localhost:5173
```

Testler (gerçek PostgreSQL'i testcontainers ile kendisi açar, Docker çalışıyor olmalı):

```bash
cd backend
uv run ruff check . && uv run mypy app && uv run pytest
cd ../frontend && pnpm check
```

Uçtan uca arayüz testleri (Playwright) çalışan bir API ister. Testler kayıt/giriş yaptığı için
API'yi hız sınırı kapalı başlatın (`RATE_LIMIT_ENABLED=false uv run uvicorn app.main:app`);
API başka bir porttaysa `VITE_API_PROXY` ile gösterin:

```bash
cd frontend && pnpm exec playwright install chromium   # ilk sefer
VITE_API_PROXY=http://127.0.0.1:8000 pnpm test:e2e
```

## Yapı

```
backend/    FastAPI, SQLAlchemy 2 (async), Alembic, içerik motoru
frontend/   SvelteKit (adapter-static), "Yalan Makinesi" arayüzü
deploy/     Üretim compose, Caddy, yedek
docs/       Yol haritası ve kurulum belgeleri
```
