#!/usr/bin/env python3
"""DRG-online lemma lists  ->  drg-2026.tsv

Source: Dicziunari Rumantsch Grischun (DRG), Institut dal Dicziunari Rumantsch Grischun, Chur,
online edition https://online.drg.ch, letters A to M (the volumes published so far; the site
returns nothing for N to Z). raw/scrape-drg/lettersearch_{letter}.json, fetched by
fetch_drg.py, holds per lemma:

    fLemma "BÜTTAR", fSublemma "BETTER", fGrammAngabe "engad.,",
    fDefinition "werfen, abwerfen, wegwerfen, ...; verwerfen, ablehnen; ..."

The lemma is the DRG's head form, printed in capitals in the form of the idiom it is
recorded in (an area label such as "engad." or "surselv." stands in the grammar field
when the word is regional). Rows: the lemma, and the alternative lemma when there is one,
in lower case, each with every German equivalent of the short definition.

Lemma clean-up, all mechanical: a lemma field holding two or three forms ("ABECH ABEICH",
"ARADER II ARADUR", "AMÖBLAMAINT, MÖBLAMAINT") gives each form its own rows (forms of one or two
letters, such as a reflexive "as", are dropped); a homograph number (I, II, III) is dropped; a reflexive
"(S')" is dropped; a variant ending printed after the lemma ("ABASSAR -ER",
"ALGORDABEL -BLA") is dropped, so only the full form is kept; optional letters in brackets
are dropped ("ADACOUR(A)" -> "adacour"). Lemmas still holding a bracket or two forms after
that are left out, and so are combining forms ("CARBON-").

Definitions: split at ";" into senses; a sense is split again at "," when every piece is at
most three words (a list of equivalents), else kept whole; a lone adjective before a
noun phrase stays with it ("behördliche, offizielle Botschaft"). The source's definitions
sometimes lack commas ("Aussatz Lepra"); those stay one gloss as printed, except a run of
three or more capitalised single words, which is a list of nouns ("Medaille Plakette Medaillon")
and is split. Glosses of more than six words and editorial notes ("Nur in Redewendung ...") are
left out. A trailing "?"
(the editors' doubt) is kept.

    python3 parse_drg.py
"""
from __future__ import annotations

import csv
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-drg"
TARGET = HERE / "drg-2026.tsv"

POS = [
    (r"^(s?[mf]\.|pl\.|fem\.|mask\.|sm\.|sf\.)", "noun"),
    (r"^(v\.|tr\.|intr\.|refl\.)", "verb"),
    (r"^adj\.", "adj"),
    (r"^adv\.", "adv"),
    (r"^interj\.", "intj"),
    (r"^(präp\.|prep\.)", "prep"),
    (r"^pron\.", "pron"),
    (r"^konj\.", "conj"),
    (r"^ON\.", "other"),
]


def pos_of(label: str) -> str:
    label = label.strip()
    for pattern, name in POS:
        if re.match(pattern, label):
            return name
    return ""


def clean_lemma(lemma: str) -> str | None:
    lemma = unicodedata.normalize("NFC", lemma).strip()
    lemma = re.sub(r"\s+(I|II|III|IV|V|VI)$", "", lemma)
    lemma = re.sub(r"\s*\(S'-?\)|\s*\(D'\)", "", lemma)
    lemma = re.sub(r"\s+\(?-[A-ZÀ-Ý]+\)?$", "", lemma)           # variant ending
    lemma = re.sub(r"\s+[A-ZÀ-Ý-]+-$", "", lemma)                  # variant beginning ("CUMPARTIR SC-")
    lemma = re.sub(r"\(([A-ZÀ-Ý]{1,3})\)", "", lemma)               # optional letters
    lemma = lemma.strip(" ,")
    if not lemma or re.search(r"[()\[\]/?]", lemma) or re.search(r"\s-", lemma) or lemma.endswith("-"):
        return None
    if " " in lemma and len(lemma.split()) > 3:
        return None
    return lemma.lower()


def glosses(definition: str) -> list[str]:
    definition = unicodedata.normalize("NFC", definition).replace("\u00a0", " ")
    found = []
    for sense in definition.split(";"):
        sense = re.sub(r"\s+", " ", sense).strip(" ,.")
        if not sense:
            continue
        pieces = [piece.strip() for piece in re.split(r",\s*(?![^()]*\))", sense) if piece.strip()]
        merged = []
        for piece in pieces:   # "behördliche, offizielle Botschaft": an adjective before its noun
            if merged and re.fullmatch(r"[a-zäöü]+(e|er|es|en|em)", merged[-1]) and \
                    len(piece.split()) >= 2 and piece.split()[-1][:1].isupper():
                merged[-1] = f"{merged[-1]}, {piece}"
            else:
                merged.append(piece)
        pieces = merged
        if len(pieces) > 1 and all(len(piece.split()) <= 3 for piece in pieces):
            found += pieces
        elif len(sense.split()) >= 3 and all(re.fullmatch(r"[A-ZÄÖÜ][a-zäöüß]+", word) for word in sense.split()):
            found += sense.split()       # "Medaille Plakette Medaillon": nouns listed without commas
        else:
            found.append(sense)
    return found


def main() -> None:
    rows, seen = [], set()
    for path in sorted(RAW.glob("lettersearch_*.json")):
        for entry in json.loads(path.read_text(encoding="utf-8"))["results"]:
            pos = pos_of(entry.get("fGrammAngabe") or "")
            heads = [clean_lemma(entry["fLemma"])]
            if entry.get("fSublemma"):
                heads.append(clean_lemma(entry["fSublemma"]))
            forms = []
            for head in filter(None, heads):      # "abech abeich", "arader ii aradur": several forms of one article
                tokens = [t.strip(",") for t in head.split() if t.strip(",") not in ("i", "ii", "iii", "iv")]
                forms += [t for t in tokens if len(t) > 2] if len(tokens) > 1 else tokens
            for head in dict.fromkeys(forms):
                for gloss in glosses(entry.get("fDefinition") or ""):
                    if "\t" in gloss or (head, gloss) in seen or len(gloss.split()) > 6 \
                            or re.match(r"(?:nur|meist|bes|vgl|s\.|siehe)\b", gloss, re.I):   # editorial notes
                        continue
                    seen.add((head, gloss))
                    rows.append((head, gloss, "de", pos))
    with TARGET.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        writer.writerows(rows)
    print(TARGET.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
