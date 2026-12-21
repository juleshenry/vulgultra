#!/usr/bin/env python3
"""Galnet, the Galician wordnet of the Multilingual Central Repository 3.0 (MCR; Gómez Guinovart
et al.), as kept by the Open Multilingual Wordnet -> galnet-2026-omw.tsv.

Source, in raw/omw-data/ (https://github.com/omwn/omw-data, commit 406bf83, fetched 2026-12-20;
MCR data CC BY 3.0, Princeton WordNet under its own licence):
    mcr-wn-data-glg.tab   Galician lemmas (glg:lemma), definitions (glg:def) by synset
    eng-wn-data-eng.tab   English lemmas of the same Princeton WordNet 3.0 synsets
    mcr-wn-data-spa.tab   Spanish lemmas (spa:lemma) of the same synsets
A line is "offset-pos <tab> lang:type <tab> text" (glg:def has a sense number before the text).

For every Galician lemma of a synset: one row whose gloss is the synset's English lemmas
(gloss_lang en), one whose gloss is its Spanish lemmas (es), and one per Galician
definition (gl), when the synset has them. Lemmas joined ", " in file order; "_" read as a
space. Part of speech from the synset: n noun, v verb, a/s adj, r adv.

    python3 parse_galnet-2026-omw.py
"""
from __future__ import annotations

import unicodedata
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "omw-data"
POS = {"n": "noun", "v": "verb", "a": "adj", "s": "adj", "r": "adv"}


def read(name: str) -> dict[tuple[str, str], list[str]]:
    found: dict[tuple[str, str], list[str]] = defaultdict(list)
    for line in (RAW / name).read_text(encoding="utf-8").split("\n"):
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        kind = parts[1].split(":", 1)[-1]
        text = parts[3] if kind in ("def", "exe") and len(parts) > 3 else parts[2]
        text = unicodedata.normalize("NFC", text.replace("_", " ").strip())
        if text and text not in found[(parts[0], kind)]:
            found[(parts[0], kind)].append(text)
    return found


def main() -> None:
    glg, eng, spa = read("mcr-wn-data-glg.tab"), read("eng-wn-data-eng.tab"), read("mcr-wn-data-spa.tab")
    rows, seen = [], set()
    for (synset, kind), lemmas in glg.items():
        if kind != "lemma":
            continue
        pos = POS.get(synset.rsplit("-", 1)[-1], "")
        glosses = []
        if eng.get((synset, "lemma")):
            glosses.append((", ".join(eng[(synset, "lemma")]), "en"))
        if spa.get((synset, "lemma")):
            glosses.append((", ".join(spa[(synset, "lemma")]), "es"))
        glosses += [(definition, "gl") for definition in glg.get((synset, "def"), [])]
        for lemma in lemmas:
            for gloss, lang in glosses:
                if (lemma, gloss, lang) not in seen:
                    seen.add((lemma, gloss, lang))
                    rows.append((lemma, gloss, lang, pos))
    with (HERE / "galnet-2026-omw.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
