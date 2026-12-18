# Görev: F1 — /me uçları, /keys/whoami ve CLI (Günün Yalanı)

Proje: E:\SomethingIsWrong (FastAPI backend: `backend/`). Bağlam: docs/ROADMAP.md "Güvenlik" ve "API uç noktaları" bölümleri.
Güvenlik çekirdeği HAZIR, değiştirme: `app/security/*` (passwords, jwt, tokens, api_keys, deps, cookies), `app/models/auth.py`, `app/schemas/auth.py`, `app/main.py`, `app/ratelimit.py`, `tests/conftest.py`. Değişiklik gerekiyorsa yapma, raporunda öner.
Testler sözleşmedir ve DEĞİŞTİRİLMEZ: `tests/test_me.py`, `tests/test_api_keys.py`, `tests/test_cli.py`.
git komutu çalıştırma. Sadece aşağıdaki dosyalara yaz.

## 1. `backend/app/api/me.py` (router zaten main.py'de `/api/v1` altında kayıtlı; prefix koyma, yolları tam yaz)
- `GET /me` → `UserOut` (CurrentUserDep).
- `PATCH /me` (`MeUpdate`) → `UserOut`; sadece None olmayan alanları güncelle, commit.
- `DELETE /me` (`DeleteMeRequest`) → 204. `verify_password(user.password_hash, body.password)` yanlışsa 403. Doğruysa kullanıcıyı sil (refresh_tokens / api_keys FK CASCADE ile gider), commit, refresh çerezini `clear_refresh_cookie` ile temizle.
- `GET /me/api-keys` → `list[ApiKeyOut]` (kullanıcının tüm anahtarları, created_at artan).
- `POST /me/api-keys` (`ApiKeyCreate`) → 201 `ApiKeyCreated`.
  - scopes: boşsa ["read:public"]. `ALL_SCOPES` dışında bir kapsam → 422. "admin" kapsamını sadece role=="admin" kullanıcı alabilir, değilse 403. Tekrarları at, sırayı koru.
  - `generate_key()` ile üret (argon2 thread'de çalışsın: `anyio.to_thread.run_sync(generate_key)`), satırı ekle, commit, `key` alanında tam anahtarı BİR KEZ dön.
- `DELETE /me/api-keys/{key_id}` → 204. Anahtar bu kullanıcıya ait değilse ya da yoksa 404. `revoked_at=now` yap (silme), commit, `app.security.api_keys.cache.drop_key_id(key_id)`.

## 2. `backend/app/api/keys.py`
- `GET /keys/whoami` → `ApiPrincipalOut` (`scopes` sıralı liste). `require_read_public` bağımlılığını kullan (admin kapsamı read:public'i kapsar; `ApiPrincipal.has`). Anahtar yoksa 401 (bağımlılık zaten yapıyor).

## 3. `backend/app/cli.py` — `python -m app.cli <komut>`; `def main(argv: list[str] | None = None) -> int` ve `if __name__ == "__main__": raise SystemExit(main())`. argparse.
- `create-admin-key [--env-file PATH]` (varsayılan `../.env` yoksa `.env`): `generate_key()` ile tam anahtar üret; `hash_password_sync(full_key)` (DİKKAT: tam anahtarın hash'i, sadece sırrın değil — `authenticate_api_key` önyükleme yolu bunu bekliyor). Anahtarı stdout'a bir kez bas (tek satırda, uyarı metniyle). Env dosyasında `ADMIN_API_KEY_HASH='<hash>'` satırını değiştir ya da yoksa ekle; diğer satırlara dokunma. Değerleri TEK TIRNAKLA yaz (docker compose `$` karakterini tek tırnak içinde yorumlamaz).
- `rotate-jwt-key [--env-file PATH] [--print]`: yeni kid = "k" + UTC `%Y%m%d%H%M%S` (aynı saniyede çakışırsa sonuna `-2`, `-3` ekle); anahtar `base64.b64encode(secrets.token_bytes(64))`. Env dosyasındaki `JWT_KEYS` (JSON) ve `JWT_CURRENT_KID` okunur; yeni anahtar eklenir, sadece {önceki current, yeni} kalır, `JWT_CURRENT_KID` yeni kid olur. `JWT_KEYS='<json>'` tek tırnakla yazılır. `--print`: dosyaya dokunmadan sadece yeni anahtarla `JWT_KEYS='...'` ve `JWT_CURRENT_KID=...` satırlarını basar. Dosya yazdıysa API'nin yeniden başlatılması gerektiğini söyleyen bir satır bas.
- .env okumak için `dotenv.dotenv_values` kullanabilirsin; yazarken dosyayı satır satır güncelle (yorumları ve sırayı koru). Dosya yoksa oluştur.
- Sırlar loga yazılmaz; sadece create-admin-key anahtarı bir kez stdout'a basılır.

## Kalite kapısı (hepsi geçmeden bitirme)
`backend/` içinde çalıştır:
- `uv run pytest tests/test_me.py tests/test_api_keys.py tests/test_cli.py -q` (Docker açık; testler kendi Postgres'ini açar)
- `uv run ruff check . && uv run ruff format --check .` (gerekirse `uv run ruff format app/api/me.py app/api/keys.py app/cli.py`)
- `uv run mypy app` (strict) — hatasız.
Not: `tests/test_auth.py` ve diğerleri başka biri tarafından yazılan `auth.py`'ye bağlı ve henüz başarısız olabilir; me testlerinin kullandığı `register()` yardımcı fonksiyonu `/auth/register`'a ihtiyaç duyar. auth.py başka bir ajan tarafından paralel yazılıyor. Eğer me/api-keys testleri sırf /auth/register olmadığı için düşüyorsa birkaç dakika bekleyip tekrar dene; auth.py'ye DOKUNMA.

## Bitince
Kısa rapor: değiştirilen dosyalar, üç komutun son satırları, varsa önerilerin.
