import json
import pathlib
import sys
import urllib.parse

sys.path.insert(0, ".")
from seed_src import SETS

W = pathlib.Path("wiki")


def article(title):
    return json.loads(
        (W / (title.replace("/", "_").replace(" ", "_") + ".json")).read_text(encoding="utf-8")
    )


SEP = " […] "
out, errors = [], []
for si, cards in enumerate(SETS, 1):
    lies = [i for i, c in enumerate(cards) if c[4]]
    if len(cards) != 5 or len(lies) != 1:
        errors.append(f"set {si}: 5 kart / 1 yalan değil")
    sset = {"lie_position": lies[0] + 1, "cards": []}
    for pos, (cat, text, title, quotes, lie) in enumerate(cards, 1):
        art = article(title)
        for q in quotes:
            if q not in art["text"]:
                errors.append(f"set {si} kart {pos} ({title}): alıntı yok: {q[:70]}")
        n = len(text)
        flag = "" if 120 <= n <= 190 else "  <-- UZUNLUK"
        print(f"S{si}K{pos} {'YALAN' if lie else 'dogru'} {n:3d} {title}{flag}")
        url = "https://en.wikipedia.org/w/index.php?" + urllib.parse.urlencode(
            {"title": art["title"], "oldid": art["oldid"]}
        )
        card = {
            "position": pos,
            "category": cat,
            "text": text,
            "is_lie": bool(lie),
            "source": {"lang": "en", "title": art["title"], "oldid": art["oldid"], "url": url},
            "source_quote": SEP.join(quotes),
        }
        if lie:
            card.update(lie)
        sset["cards"].append(card)
    out.append(sset)
if errors:
    print("\n".join(errors))
    sys.exit(1)
pathlib.Path(sys.argv[1]).write_text(
    json.dumps({"version": 1, "sets": out}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print("OK", len(out), "set")
