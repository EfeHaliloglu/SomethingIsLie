"""Saf Telegram HTML biçimlendirme ve komut ayrıştırma fonksiyonları.

Bu modül veritabanına ya da ağa dokunmaz. Açılmamış set biçimlendiricisi yalnızca
beklenen herkese açık alanları (`number`, `date`, `reveal_at`, kartların `position`,
`category`, `text` alanları) okur; yanıtta fazladan `is_lie` veya `true_text` gibi
alanlar bulunsa bile asla okumaz ve çıktıya yansıtmaz.
"""

from __future__ import annotations

import html
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

ISTANBUL_TZ = ZoneInfo("Europe/Istanbul")

CATEGORY_LABELS: dict[str, str] = {
    "doga": "DOĞA",
    "uzay": "UZAY",
    "bilim": "BİLİM",
    "cografya": "COĞRAFYA",
    "tarih": "TARİH",
    "icat": "İCAT",
    "dil": "DİL",
    "sanat": "SANAT",
}


def _esc(value: object) -> str:
    return html.escape(str(value), quote=False)


def _esc_attr(value: object) -> str:
    return html.escape(str(value), quote=True)


def _normalize_origin(public_origin: str) -> str:
    return public_origin.rstrip("/")


def parse_command(text: str | None) -> str | None:
    """Telegram mesajından komut adını çıkarır.

    Örnekler:
    - `/bugun` -> `"bugun"`
    - `/bugun@GununYalaniBot` -> `"bugun"`
    - `/BUGUN   arg` -> `"bugun"`
    - `merhaba` -> `None`
    """
    if not text:
        return None
    stripped = text.strip()
    if not stripped.startswith("/"):
        return None
    first_token = stripped.split(maxsplit=1)[0][1:]
    if "@" in first_token:
        first_token = first_token.split("@", 1)[0]
    normalized = first_token.replace("İ", "i").replace("I", "i").lower()
    return normalized or None


def format_category(category: str) -> str:
    label = CATEGORY_LABELS.get(category.strip().lower())
    return label if label is not None else category.strip().upper()


def format_tr_date(iso_date: str) -> str:
    try:
        parsed = date.fromisoformat(iso_date[:10])
    except ValueError:
        return iso_date
    return f"{parsed.day:02d}.{parsed.month:02d}.{parsed.year:04d}"


def format_tr_percent_accusative(percent: int) -> str:
    """Türkçe yüzde belirtme eki: %55'ini, %63'ünü, %40'ını, %50'sini."""
    n = max(0, min(100, percent))
    if n == 100:
        return "%100'ünü"
    last_digit = n % 10
    if last_digit != 0:
        if last_digit in (1, 5, 8):
            return f"%{n}'ini"
        if last_digit in (2, 7):
            return f"%{n}'sini"
        if last_digit in (3, 4):
            return f"%{n}'ünü"
        if last_digit == 6:
            return f"%{n}'sını"
        return f"%{n}'unu"
    if n in (0, 40, 60, 90):
        return f"%{n}'ını"
    if n in (10, 30):
        return f"%{n}'unu"
    if n in (20, 50):
        return f"%{n}'sini"
    return f"%{n}'ini"


def _format_reveal_note(
    reveal_at_raw: object,
    set_date_iso: str,
    *,
    now: datetime | None = None,
) -> str | None:
    if not isinstance(reveal_at_raw, str) or not reveal_at_raw:
        return None
    try:
        iso = reveal_at_raw.replace("Z", "+00:00")
        reveal_dt = datetime.fromisoformat(iso).astimezone(ISTANBUL_TZ)
    except ValueError:
        return None

    hh_mm = f"{reveal_dt.hour:02d}.{reveal_dt.minute:02d}"
    if now is not None:
        ref_date = now.astimezone(ISTANBUL_TZ).date()
        if reveal_dt.date() == ref_date:
            return f"Bugün {hh_mm}'da açılır."
        if reveal_dt.date() == ref_date + timedelta(days=1):
            return f"Yarın {hh_mm}'da açılır."
        return f"{reveal_dt.day:02d}.{reveal_dt.month:02d}.{reveal_dt.year:04d} {hh_mm}'da açılır."

    try:
        set_day = date.fromisoformat(set_date_iso[:10])
    except ValueError:
        set_day = None
    if set_day is not None and reveal_dt.date() == set_day + timedelta(days=1):
        return f"Yarın {hh_mm}'da açılır."
    return f"{reveal_dt.day:02d}.{reveal_dt.month:02d}.{reveal_dt.year:04d} {hh_mm}'da açılır."


def _build_source_url(source: Mapping[str, Any]) -> str | None:
    url_raw = source.get("url")
    oldid = source.get("oldid")
    if isinstance(url_raw, str) and url_raw.strip():
        url = url_raw.strip()
        if oldid is not None and "oldid=" not in url:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}oldid={oldid}"
        return url
    lang = source.get("lang")
    if isinstance(lang, str) and lang.strip() and oldid is not None:
        return f"https://{lang.strip()}.wikipedia.org/w/index.php?oldid={oldid}"
    return None


def format_help(public_origin: str) -> str:
    origin = _normalize_origin(public_origin)
    return (
        "<b>Günün Yalanı — Tanık Dosyası</b>\n\n"
        "Her sabah 09.00'da masaya 5 ifade bırakılır. Dördü gerçek, biri yalan.\n"
        "Güvenini dağıt, dosyayı mühürle; cevap ertesi sabah 09.00'da açılır.\n\n"
        "<b>Komutlar</b>\n"
        "/bugun — Bugünün 5 ifadesi\n"
        "/dun — Son açılan dosyanın cevabı\n"
        "/abone — Her sabah 09.02'de günlük duyuru al\n"
        "/abonelik_iptal — Günlük duyurudan çık\n"
        "/yardim — Bu mesajı göster\n\n"
        f"Oyna: {_esc(origin)}/"
    )


def format_unknown_command() -> str:
    return (
        "Bu komutu tanımadım. Bugünün dosyası için /bugun, son açılan dosya için /dun, "
        "tüm komutlar için /yardim yazabilirsin."
    )


def format_no_today_set(public_origin: str) -> str:
    origin = _normalize_origin(public_origin)
    return (
        "<b>Bugün için dosya henüz hazır değil.</b>\n"
        "Yeni tanık ifadeleri her sabah 09.00'da masaya bırakılır. "
        f"Biraz sonra tekrar bakabilirsin: {_esc(origin)}/"
    )


def format_no_revealed_set(public_origin: str) -> str:
    origin = _normalize_origin(public_origin)
    return (
        f"<b>Henüz açılmış bir dosya yok.</b>\nİlk dosya sabah 09.00'da açılacak: {_esc(origin)}/"
    )


def format_today_set(
    data: Mapping[str, Any],
    public_origin: str,
    *,
    now: datetime | None = None,
) -> str:
    """Açılmamış bugünkü seti biçimlendirir.

    Güvenlik gereği yalnızca `number`, `date`, `reveal_at` ve kartların `position`,
    `category`, `text` alanlarını okur.
    """
    number = data["number"]
    date_iso = str(data["date"])
    tr_date = format_tr_date(date_iso)
    origin = _normalize_origin(public_origin)

    raw_cards = data.get("cards", [])
    ordered_cards = sorted(
        (c for c in raw_cards if isinstance(c, Mapping)),
        key=lambda c: int(c["position"]),
    )

    lines: list[str] = [f"<b>Dosya No. {_esc(number)} · {_esc(tr_date)}</b>", ""]
    for card in ordered_cards:
        pos = int(card["position"])
        cat = format_category(str(card["category"]))
        card_text = str(card["text"])
        lines.append(f"<b>{pos}.</b> [{_esc(cat)}] {_esc(card_text)}")
        lines.append("")

    lines.append(f"Biri yalan. Oyna: {_esc(origin)}/")
    reveal_note = _format_reveal_note(data.get("reveal_at"), date_iso, now=now)
    if reveal_note:
        lines.append(_esc(reveal_note))

    return "\n".join(lines)


def format_revealed_set(data: Mapping[str, Any], public_origin: str) -> str:
    """Son açılan dosyanın özetini biçimlendirir."""
    number = data["number"]
    date_iso = str(data["date"])
    tr_date = format_tr_date(date_iso)
    origin = _normalize_origin(public_origin)

    raw_cards = [c for c in data.get("cards", []) if isinstance(c, Mapping)]
    lie_pos_raw = data.get("lie_position")
    lie_card: Mapping[str, Any] | None = None
    if isinstance(lie_pos_raw, int):
        lie_card = next((c for c in raw_cards if c.get("position") == lie_pos_raw), None)
    if lie_card is None:
        lie_card = next((c for c in raw_cards if c.get("is_lie") is True), None)

    lie_position = (
        lie_pos_raw
        if isinstance(lie_pos_raw, int)
        else (lie_card.get("position") if lie_card is not None else "?")
    )

    lines: list[str] = [
        f"<b>Açılan Dosya · Dosya No. {_esc(number)} · {_esc(tr_date)}</b>",
        "",
    ]

    if lie_card is not None:
        cat = format_category(str(lie_card.get("category", "")))
        lie_text = str(lie_card.get("text", ""))
        lines.append(f"<b>Yalan: Kart {_esc(lie_position)}</b> [{_esc(cat)}]")
        lines.append(_esc(lie_text))

        true_text = lie_card.get("true_text")
        if isinstance(true_text, str) and true_text.strip():
            lines.append("")
            lines.append("<b>Doğrusu:</b>")
            lines.append(_esc(true_text.strip()))

        source = lie_card.get("source")
        if isinstance(source, Mapping):
            title = str(source.get("title") or "Vikipedi")
            source_url = _build_source_url(source)
            oldid = source.get("oldid")
            rev_suffix = f" (rev. {_esc(oldid)})" if oldid is not None else ""
            lines.append("")
            if source_url:
                href = _esc_attr(source_url)
                lines.append(f'<b>Kaynak:</b> <a href="{href}">{_esc(title)}</a>{rev_suffix}')
            else:
                lines.append(f"<b>Kaynak:</b> {_esc(title)}{rev_suffix}")
    else:
        lines.append(f"<b>Yalan: Kart {_esc(lie_position)}</b>")

    stats = data.get("stats")
    if isinstance(stats, Mapping):
        players = stats.get("players")
        fooled_rate = stats.get("fooled_rate")
        if isinstance(players, int) and players > 0:
            lines.append("")
            if isinstance(fooled_rate, (int, float)):
                pct = round(float(fooled_rate) * 100)
                pct_str = format_tr_percent_accusative(pct)
                lines.append(f"Oyuncuların {_esc(pct_str)} kandırdı · {players} oyuncu")
            else:
                lines.append(f"{players} oyuncu")

    lines.append("")
    lines.append(f"Dosya: {_esc(origin)}/dosya/{_esc(date_iso)}")
    return "\n".join(lines)


def format_subscribed(*, already: bool) -> str:
    if already:
        return "Bu sohbet zaten günlük duyuruya abone. Çıkmak için /abonelik_iptal yazabilirsin."
    return (
        "Günlük duyuruya abone oldun. Her sabah 09.02'de yeni dosya ve dünün sonucu "
        "bu sohbete gelir. Çıkmak için /abonelik_iptal yazabilirsin."
    )


def format_unsubscribed(*, removed: bool) -> str:
    if removed:
        return (
            "Günlük duyuru aboneliğin iptal edildi. "
            "İstediğin zaman /abone ile tekrar katılabilirsin."
        )
    return "Bu sohbet günlük duyuruya abone değil. Katılmak için /abone yazabilirsin."


def format_daily_broadcast(
    revealed_set: Mapping[str, Any] | None,
    today_set: Mapping[str, Any] | None,
    public_origin: str,
) -> str | None:
    """Sabah 09.02 günlük duyuru mesajı. Kart metinlerini içermez, yalnızca özet ve linkler."""
    if revealed_set is None and today_set is None:
        return None

    origin = _normalize_origin(public_origin)
    lines: list[str] = ["<b>Günün Yalanı — Sabah Bülteni</b>"]

    if revealed_set is not None:
        rev_num = revealed_set["number"]
        rev_date_iso = str(revealed_set["date"])
        rev_tr_date = format_tr_date(rev_date_iso)
        lie_pos = revealed_set.get("lie_position", "?")
        lines.append("")
        lines.append(
            f"Dünkü dosya açıldı: <b>Dosya No. {_esc(rev_num)}</b> ({_esc(rev_tr_date)}) "
            f"— Yalan: <b>Kart {_esc(lie_pos)}</b>."
        )
        lines.append(f"Sonuç ve kaynaklar: {_esc(origin)}/dosya/{_esc(rev_date_iso)}")

    if today_set is not None:
        today_num = today_set["number"]
        today_date_iso = str(today_set["date"])
        today_tr_date = format_tr_date(today_date_iso)
        lines.append("")
        lines.append(
            f"Bugünün dosyası yayında: <b>Dosya No. {_esc(today_num)}</b> ({_esc(today_tr_date)})."
        )
        lines.append(f"Biri yalan. Oyna: {_esc(origin)}/")

    return "\n".join(lines)


def format_api_error() -> str:
    return "Sunucuya şu an ulaşılamıyor. Lütfen biraz sonra tekrar dene."
