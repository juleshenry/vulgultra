#!/usr/bin/env python3
"""English Wiktionary's Norman entries (Kaikki extract) -> headword-gloss table.

Reads data/words/kaikki-nrf.jsonl (Kaikki/Wiktextract, CC BY-SA; pinned in git,
11,614 entries, mostly Jèrriais and Guernésiais) and writes one row per
headword and English sense gloss. Senses that are inflected forms ("plural of",
verb forms: tag form-of) are dropped; alternative forms ("alternative form of
jaûne") take the glosses of the entry they point to, same part of speech.
Given names and surnames (pos "name" with "given name", "surname" or
"diminutive" in the gloss) are dropped; place names are kept. The source's variety tags (Jersey, Guernsey, Sark) are not kept: the
table has no column for them.

    python3 parse_kaikki-2026-wiktionary.py
"""
from __future__ import annotations

import collections
import json
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[3] / "data" / "words" / "kaikki-nrf.jsonl"
OUT = HERE / "kaikki-2026-wiktionary.tsv"


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.split()))


def main() -> None:
    entries = [json.loads(line) for line in SRC.open(encoding="utf-8")]
    own = collections.defaultdict(list)  # (word, pos) -> glosses
    alts = []  # (word, pos, target)
    for e in entries:
        word, pos = nfc(e["word"]), e.get("pos", "")
        for s in e.get("senses", []):
            tags = set(s.get("tags", []))
            if "form-of" in tags or "form_of" in s:
                continue
            if "alt_of" in s:
                for t in s["alt_of"]:
                    alts.append((word, pos, nfc(t["word"])))
                continue
            for g in s.get("glosses", [])[-1:]:  # the most specific gloss of the sense
                g = nfc(g)
                if g:
                    own[(word, pos)].append(g)
    rows, seen = [], set()

    def add(word, gloss, pos):
        if "\t" in word or "\t" in gloss or (word, gloss, pos) in seen:
            return
        if pos == "name" and any(k in gloss for k in ("given name", "surname", "diminutive")):
            return
        seen.add((word, gloss, pos))
        rows.append((word, gloss, pos))

    for (word, pos), glosses in own.items():
        for g in glosses:
            add(word, g, pos)
    for word, pos, target in alts:
        for g in own.get((target, pos), []):
            add(word, g, pos)
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for word, gloss, pos in rows:
            fh.write(f"{word}\t{gloss}\ten\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
