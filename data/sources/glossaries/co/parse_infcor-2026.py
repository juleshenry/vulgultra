#!/usr/bin/env python3
"""INFCOR, *Banca di dati di a lingua corsa* (ADECEC, Cervioni) → headword–gloss table.

`raw/scrape-infcor/swift-mot_corse.jsonl` holds, one JSON line per request, the answers of the
site's own search (https://adecec.net/infcor/try/swift.php?langue=mot_corse&mot=PREFIX&part=first),
fetched 2026-12-20 by walking headword prefixes. Each answer is a list of entries:

    {"def": "curpaccile corpaccile curpalina", "unique": 13111, "FRANCESE": "ventre, panse",
     "TALIANU": "ventre, pancia", "INGLESE": "...", "NATURA": "n.m.",
     "VARIANTESD": "corpaccile, curpalina", "PRUNUNCIA": "curpacci.le", ...}

`def` is the headword followed by its variants (`VARIANTESD`, comma-separated; "micca rinsignatu."
= not given). The headword and every variant get a row for each French, Italian and English gloss
(split at `,` and `;`). Entries are deduplicated on `unique`. Capitalised headwords (names) are
left out. pos is `NATURA` as given.

    python3 data/sources/glossaries/co/parse_infcor-2026.py
"""

from __future__ import annotations

import csv
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-infcor" / "swift-mot_corse.jsonl"
NONE = "micca rinsignatu."
FIELDS = (("FRANCESE", "fr"), ("TALIANU", "it"), ("INGLESE", "en"))


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", s.replace("\u2019", "’")).strip())


def forms(e: dict) -> list[str]:
    d = nfc(e["def"])
    var = nfc(e.get("VARIANTESD") or "")
    if not var or var == NONE:
        return [d]
    variants = [v.strip() for v in var.split(",") if v.strip()]
    joined = " ".join(variants)
    if d == joined:  # `abboscatu`, variant `abboscatu`
        return [d]
    if d.endswith(" " + joined):
        head = d[: -len(joined)].strip()
    elif d.startswith(joined + " "):  # never seen, but harmless
        head = d[len(joined):].strip()
    else:
        return []  # cannot tell the headword from its variants
    return [head] + variants


def glosses(text: str) -> list[str]:
    text = nfc(text or "")
    if not text or text == NONE:
        return []
    out = []
    for g in re.split(r"[;,]", text):
        g = g.strip().rstrip(".").strip()
        if g and g != "..." and re.search(r"[^\W\d_]", g):
            out.append(g)
    return out


def main() -> None:
    entries: dict[int, dict] = {}
    with RAW.open(encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            if rec.get("status") != 200:
                continue
            body = json.loads(rec["body"])
            for e in (body.values() if isinstance(body, dict) else body):
                entries.setdefault(e["unique"], e)
    out, seen, skipped = [], set(), 0
    for uid in sorted(entries):
        e = entries[uid]
        fs = forms(e)
        if not fs:
            skipped += 1
            continue
        pos = nfc(e.get("NATURA") or "")
        pos = "" if pos == NONE else pos
        for f in fs:
            if not f or f[0].isupper() or not re.search(r"[a-zà-ÿ]", f):
                continue
            for field, lang in FIELDS:
                for g in glosses(e.get(field, "")):
                    key = (f, g, lang)
                    if key in seen:
                        continue
                    seen.add(key)
                    out.append((f, g, lang, pos))
    with (HERE / "infcor-2026.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(out)
    print(len(entries), "entries,", skipped, "skipped (headword not separable);", len(out), "rows,",
          len({r[0] for r in out}), "headwords")


if __name__ == "__main__":
    main()
