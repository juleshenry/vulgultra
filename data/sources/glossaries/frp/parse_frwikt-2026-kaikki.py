#!/usr/bin/env python3
"""French Wiktionary's Francoprovençal entries (Kaikki extract) -> headword-gloss table.

Reads data/sources/frwikt_kaikki/frp.jsonl (Kaikki/Wiktextract of the French
Wiktionary, CC BY-SA; 6,841 entries, many with a note naming the commune or
valley of the form) and writes one row per headword and French sense gloss.
Senses that are inflected forms (tag form-of: "Deuxième personne du singulier
de l'indicatif présent de oure") are dropped. A gloss is written as the source
has it, less its final full stop and with a lower-case first letter; a
bracketed note at the start ("(Savoie) ...") is kept. Proper names are kept
only if they are place names.

    python3 parse_frwikt-2026-kaikki.py
"""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "frwikt_kaikki" / "frp.jsonl"
OUT = HERE / "frwikt-2026-kaikki.tsv"


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.split()))


def main() -> None:
    rows, seen = [], set()
    for line in SRC.open(encoding="utf-8"):
        e = json.loads(line)
        word, pos = nfc(e["word"]), e.get("pos", "")
        for s in e.get("senses", []):
            tags = set(s.get("tags", []))
            if "form-of" in tags or "form_of" in s:
                continue
            if pos == "name" and "toponymic" not in tags:
                continue
            for g in s.get("glosses", []):
                g = nfc(g).rstrip(".").strip()
                if not g:
                    continue
                if g[:1].isupper() and not g[1:2].isupper():
                    g = g[0].lower() + g[1:]
                if "\t" in g or (word, g) in seen:
                    continue
                seen.add((word, g))
                rows.append((word, g, pos))
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for word, gloss, pos in rows:
            fh.write(f"{word}\t{gloss}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
