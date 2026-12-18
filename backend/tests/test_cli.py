"""`python -m app.cli` komutları: create-admin-key, rotate-jwt-key."""

import base64
import json
from pathlib import Path

import pytest
from dotenv import dotenv_values

from app.cli import main
from app.security.api_keys import parse_key
from app.security.passwords import verify_password_sync


def _key_b64() -> str:
    return base64.b64encode(b"k" * 64).decode()


def test_create_admin_key_prints_once_and_writes_hash(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    env = tmp_path / ".env"
    env.write_text("APP_ENV=production\nADMIN_API_KEY_HASH='old'\nOTHER=1\n", encoding="utf-8")

    assert main(["create-admin-key", "--env-file", str(env)]) == 0
    out = capsys.readouterr().out
    keys = [w for w in out.split() if w.startswith("gy_live_")]
    assert len(keys) == 1
    full = keys[0]
    assert parse_key(full) is not None

    values = dotenv_values(env)
    assert values["APP_ENV"] == "production"
    assert values["OTHER"] == "1"
    stored = values["ADMIN_API_KEY_HASH"]
    assert stored and stored.startswith("$argon2id$")
    assert verify_password_sync(stored, full)
    assert full not in env.read_text(encoding="utf-8")
    assert env.read_text(encoding="utf-8").count("ADMIN_API_KEY_HASH") == 1


def test_rotate_jwt_key_keeps_only_current_and_previous(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text(
        f"JWT_KEYS='{json.dumps({'k1': _key_b64()})}'\nJWT_CURRENT_KID=k1\nKEEP=yes\n",
        encoding="utf-8",
    )

    assert main(["rotate-jwt-key", "--env-file", str(env)]) == 0
    v1 = dotenv_values(env)
    keys1 = json.loads(v1["JWT_KEYS"] or "{}")
    cur1 = v1["JWT_CURRENT_KID"]
    assert cur1 != "k1" and cur1 in keys1
    assert set(keys1) == {"k1", cur1}
    assert len(base64.b64decode(keys1[cur1])) == 64
    assert v1["KEEP"] == "yes"

    assert main(["rotate-jwt-key", "--env-file", str(env)]) == 0
    v2 = dotenv_values(env)
    keys2 = json.loads(v2["JWT_KEYS"] or "{}")
    cur2 = v2["JWT_CURRENT_KID"]
    assert cur2 not in (cur1, "k1")
    assert set(keys2) == {cur1, cur2}


def test_rotate_jwt_key_print_mode_for_first_setup(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["rotate-jwt-key", "--print"]) == 0
    out = capsys.readouterr().out
    lines = dict(line.split("=", 1) for line in out.strip().splitlines() if "=" in line)
    keys = json.loads(lines["JWT_KEYS"].strip("'"))
    assert lines["JWT_CURRENT_KID"] in keys


def test_seed_command_parses(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.cli as cli

    seen: dict[str, object] = {}
    monkeypatch.setattr(cli, "_cmd_seed", lambda start, file: seen.update(start=start) or 0)
    assert main(["seed", "--start", "2026-12-15"]) == 0
    assert seen["start"] == "2026-12-15"
