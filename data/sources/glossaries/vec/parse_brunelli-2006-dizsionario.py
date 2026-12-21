#!/usr/bin/env python3
"""Brunelli 2006, *Dizsionario xenerałe de ła łéngua vèneta e łe só varianti*
raw/brunelli-2006-dizsionario.txt  ->  brunelli-2006-dizsionario.tsv

Michele Brunelli, Dizsionario xenerałe de ła łéngua vèneta e łe só varianti, 2006, a
born-digital PDF (125 pages) distributed at
https://www.vatrarberesh.it/biblioteca/ebooks/linguaveneta.pdf; kept as
raw/brunelli-2006-dizsionario.pdf, and its text as raw/brunelli-2006-dizsionario.txt
(`pdftotext -layout`, poppler 26.12). Variety: Venetian in the author's common spelling
(ł for the "evanescent" l), with variants of the main areas. An entry:

    fradeło (= fradeo; fradelo) [var. FRADEL] m.reg. [pl.reg. - łi] fratello; go catà tó fradeli ...
    fracar (= fracar[e] ) vb.reg. [fraco] calcare, schiacciare, premere con forza; fraca ben ...
    fraca f.reg. 1. ressa, folla 2. ammasso, mucchio di oggetti

the headword (or several forms: "mio, mia, mii, mie pron.poss."; a homograph number is
dropped), its spelling variants after "=", other variants in capitals after "var.", the
part of speech (m.reg., f.reg., a.reg., vb.reg., avb., prep. ...), the inflection in square
brackets, then the Italian equivalents up to the first ";" (examples follow). Rows: the
headword, and every full variant after "=" (not bare endings like "-za", not the bracketed
optional "e" of an infinitive, which is dropped: "fracar[e]" -> "fracar"), each with every
Italian equivalent: the comma-separated pieces of the senses ("1. ressa, folla 2. ammasso, mucchio
di oggetti"), a bracketed note dropped. Entries sent elsewhere ("→ PRESA") and the
"ital.sostit." entries (Italianisms the author replaces) are left out. pos: noun, adj, verb,
adv, prep, conj, pron, num, det, interj from the label.

    python3 parse_brunelli-2006-dizsionario.py
"""
from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "raw" / "brunelli-2006-dizsionario.txt"
TARGET = HERE / "brunelli-2006-dizsionario.tsv"
LABEL = r"(?:[mf]|a|vb|avb|avv|prep|cong|pron|num|art|inter|int|esclam|loc)\.[a-z.]*"
START = re.compile(r"^(?P<head>[^\s(\[→,]+(?:,? [^\s(\[→.,]+){0,3})\s+(?P<eq>\(=[^)]*\)\s*)?(?P<var>\[var\.[^\]]*\]\s*)?"
                   r"(?P<label>" + LABEL + r")(?=\s|$)\s*(?P<rest>.*)$")
POS = [("vb", "verb"), ("avb", "adv"), ("avv", "adv"), ("a.", "adj"), ("a", "adj"), ("m", "noun"), ("f", "noun"),
       ("prep", "prep"), ("cong", "conj"), ("pron", "pron"), ("num", "num"), ("art", "det"), ("inter", "interj"),
       ("esclam", "interj"), ("int", "pron"), ("loc", "")]
WORD = re.compile(r"[^\W\d_][\w'’ʼ]*(?:[-'’][\w'’]+)*", re.U)


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def entries():
    head = None
    for raw in SOURCE.read_text(encoding="utf-8").splitlines():
        line = nfc(raw).strip()
        if not line or "Dizsionario Xenerałe" in raw or re.fullmatch(r"\d+", line):
            continue
        match = START.match(line)
        if match and raw[:1] not in " \t":
            if head:
                yield head
            head = dict(match.groupdict())
        elif head:
            head["rest"] += " " + line
    if head:
        yield head


def heads(entry: dict) -> list[str]:
    words = [word.strip() for word in entry["head"].split(",")]   # "mio, mia, mii, mie pron.poss."
    for variant in re.split(r";", (entry["eq"] or "").strip("()= \n")):
        variant = re.sub(r"\[[^\]]*\]", "", variant).strip()
        if variant and not variant.startswith("-") and not variant.endswith("-"):
            words.append(variant)
    out = []
    for word in words:
        word = re.sub(r"\[[^\]]*\]", "", word).strip(" ,.")
        word = re.sub(r"(?<=[^\W\d_])\d+$", "", word)              # homograph number: "łe1"
        if word and re.fullmatch(r"[^\W\d_][\w'’ʼ]*(?: [\w'’ʼ]+)?", word) and word not in out:
            out.append(word)
    return out


def glosses(rest: str) -> list[str]:
    rest = re.sub(r"^\[[^\]]*\]\s*", "", rest.strip())         # the inflection
    rest = re.sub(r"^\([^)]*\)\s*", "", rest)                   # a usage note
    if rest.startswith("→") or "ital.sostit" in rest[:20]:
        return []
    first = re.split(r";|\(SIN\.|\(CONTR\.|→|\bderiv\.", rest, maxsplit=1)[0]
    found = []
    for sense in re.split(r"\s*\b\d+\.\s*", first):
        sense = re.sub(r"\([^)]*\)", "", sense)
        for piece in sense.split(","):
            piece = re.sub(r"\s+", " ", piece).strip(" .:!?")
            if piece and len(piece.split()) <= 4 and all(WORD.fullmatch(w) for w in piece.split()) \
                    and not any(len(w) > 1 and w.isupper() for w in piece.split()):   # variants in capitals
                found.append(piece)
    return found


def pos_of(label: str) -> str:
    return next((name for mark, name in POS if label == mark or label.startswith(mark + ".")
                 or (mark.endswith(".") and label.startswith(mark))), "")


def main() -> None:
    rows, seen = [], set()
    for entry in entries():
        if "ital.sostit" in entry["label"]:
            continue
        pos = pos_of(entry["label"])
        for gloss in glosses(entry["rest"]):
            for head in heads(entry):
                row = (head, gloss, "it", pos)
                if row not in seen:
                    seen.add(row)
                    rows.append(row)
    with TARGET.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        writer.writerows(rows)
    print(TARGET.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
