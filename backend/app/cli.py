"""Yönetim CLI'si: `python -m app.cli <komut>`."""

import argparse
import base64
import contextlib
import json
import os
import re
import secrets
from datetime import UTC, datetime
from pathlib import Path

from dotenv import dotenv_values

from app.security.api_keys import generate_key
from app.security.passwords import hash_password_sync

_ENV_KEY_RE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=")


def _default_env_file() -> Path:
    parent_env = Path("../.env")
    return parent_env if parent_env.exists() else Path(".env")


def _update_env_file(path: Path, updates: dict[str, str]) -> None:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    written: set[str] = set()
    new_lines: list[str] = []

    for line in lines:
        match = _ENV_KEY_RE.match(line)
        if match and match.group(1) in updates:
            key = match.group(1)
            if key not in written:
                new_lines.append(f"{key}={updates[key]}")
                written.add(key)
            continue
        new_lines.append(line)

    for key, value in updates.items():
        if key not in written:
            new_lines.append(f"{key}={value}")

    if not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(new_lines) + ("\n" if new_lines else "")
    path.write_text(content, encoding="utf-8")
    if os.name == "posix":
        with contextlib.suppress(OSError):
            path.chmod(0o600)  # sır içeren dosya: sadece sahibi okuyabilir


def _next_kid(existing: set[str]) -> str:
    base = "k" + datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    if base not in existing:
        return base
    suffix = 2
    while f"{base}-{suffix}" in existing:
        suffix += 1
    return f"{base}-{suffix}"


def _generate_jwt_secret() -> str:
    return base64.b64encode(secrets.token_bytes(64)).decode("ascii")


def _cmd_create_admin_key(env_file: Path) -> int:
    generated = generate_key()
    key_hash = hash_password_sync(generated.full_key)
    _update_env_file(env_file, {"ADMIN_API_KEY_HASH": f"'{key_hash}'"})
    print(
        "Admin API anahtarı (yalnızca bir kez gösterilir, güvenli yerde saklayın): "
        f"{generated.full_key}"
    )
    return 0


def _cmd_rotate_jwt_key(env_file: Path, print_only: bool) -> int:
    new_secret = _generate_jwt_secret()

    if print_only:
        new_kid = _next_kid(set())
        keys_json = json.dumps({new_kid: new_secret}, separators=(",", ":"))
        print(f"JWT_KEYS='{keys_json}'")
        print(f"JWT_CURRENT_KID={new_kid}")
        return 0

    existing_values = dotenv_values(env_file) if env_file.exists() else {}
    raw_keys = existing_values.get("JWT_KEYS")
    existing_keys: dict[str, str] = {}
    if raw_keys:
        parsed = json.loads(raw_keys)
        if isinstance(parsed, dict):
            existing_keys = {str(k): str(v) for k, v in parsed.items()}

    prev_kid = existing_values.get("JWT_CURRENT_KID")
    used_kids = set(existing_keys)
    if prev_kid:
        used_kids.add(prev_kid)

    new_kid = _next_kid(used_kids)
    next_keys: dict[str, str] = {}
    if prev_kid and prev_kid in existing_keys:
        next_keys[prev_kid] = existing_keys[prev_kid]
    next_keys[new_kid] = new_secret

    keys_json = json.dumps(next_keys, separators=(",", ":"))
    _update_env_file(
        env_file,
        {
            "JWT_KEYS": f"'{keys_json}'",
            "JWT_CURRENT_KID": new_kid,
        },
    )
    print(
        f"JWT anahtarı döndürüldü (kid={new_kid}). "
        "Değişikliklerin etkili olması için API'yi yeniden başlatın."
    )
    return 0


def _cmd_seed(start: str | None, file: Path | None) -> int:
    import asyncio
    from datetime import date, timedelta

    from app.content.seed import SEED_FILE, load_seed, load_seed_file
    from app.db import get_sessionmaker
    from app.game.calendar import game_date, utcnow

    sets = load_seed_file(file or SEED_FILE)
    first = date.fromisoformat(start) if start else game_date(utcnow()) - timedelta(days=3)

    async def run() -> list[date]:
        async with get_sessionmaker()() as session:
            return await load_seed(session, sets, first)

    added = asyncio.run(run())
    print(f"{len(added)} set eklendi: " + ", ".join(d.isoformat() for d in added))
    return 0


def _cmd_generate(days: int, lang: str) -> int:
    import asyncio

    from app.content.pipeline import execute_run, start_run
    from app.db import get_sessionmaker
    from app.models import GenerationRun

    async def run() -> GenerationRun | None:
        async with get_sessionmaker()() as session:
            gen = await start_run(session, trigger="cli", lang=lang)
        await execute_run(gen.id, days)
        async with get_sessionmaker()() as session:
            return await session.get(GenerationRun, gen.id)

    done = asyncio.run(run())
    if done is None:
        return 1
    print(f"Çalışma {done.id}: {done.status}, {done.sets_created} taslak set")
    print(f"Token: {done.tokens_in} girdi / {done.tokens_out} çıktı")
    for entry in done.log[-20:]:
        print(f"  [{entry.get('step')}] {entry.get('msg')}")
    return 0 if done.status in ("succeeded", "partial") else 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="Günün Yalanı CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_admin = subparsers.add_parser(
        "create-admin-key", help="Önyükleme admin API anahtarı üret ve hash'ini .env'ye yaz"
    )
    p_admin.add_argument("--env-file", type=Path, default=None, help=".env dosya yolu")

    p_rotate = subparsers.add_parser(
        "rotate-jwt-key", help="Yeni JWT imzalama anahtarı ekle ve eskisini koru"
    )
    p_rotate.add_argument("--env-file", type=Path, default=None, help=".env dosya yolu")
    p_rotate.add_argument(
        "--print",
        dest="print_only",
        action="store_true",
        help="Dosyaya yazmadan yalnızca yeni anahtar satırlarını bas",
    )
    p_seed = subparsers.add_parser("seed", help="Başlangıç setlerini veritabanına yükle")
    p_seed.add_argument("--start", default=None, help="İlk setin tarihi (YYYY-AA-GG)")
    p_seed.add_argument("--file", type=Path, default=None, help="sets.json yolu")
    p_gen = subparsers.add_parser(
        "generate", help="Önümüzdeki günler için taslak set üret (Claude API gerekir)"
    )
    p_gen.add_argument("--days", type=int, default=7, choices=range(1, 15), metavar="1-14")
    p_gen.add_argument("--lang", default="tr", choices=["tr", "en"], help="İçerik baskısı")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    env_file: Path = getattr(args, "env_file", None) or _default_env_file()
    if args.command == "create-admin-key":
        return _cmd_create_admin_key(env_file)
    if args.command == "rotate-jwt-key":
        return _cmd_rotate_jwt_key(env_file, bool(args.print_only))
    if args.command == "seed":
        return _cmd_seed(args.start, args.file)
    if args.command == "generate":
        return _cmd_generate(args.days, args.lang)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
