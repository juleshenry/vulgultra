#!/usr/bin/env python3
"""Perahya et al., Diksyonaryo / Sözlük Judeo-Espanyol - Türkçe (Gözlem, İstanbul 1997)
-> perahya-1997-sozluk.tsv.

Source: raw/collectivat-judeo-espanyol-resources/sozlukmetnitamami_process.txt, a JSON made
by Col·lectivaT from the dictionary's text (github.com/CollectivaT-dev/judeo-espanyol-resources,
resources/dictionaries/). Items: {"word": Ladino headword with stress accents,
"origen": etymology tag, "contenido": "(pos) Turkish gloss ..."}.

The extraction has two faults this parser undoes or avoids:
- the Turkish letters come through a broken font map: › ı, ﬂ ş, € ğ, ‹ İ, ﬁ Ş are put back;
  ‘ inside a headword is the same mark as ’ (d’ = fricative d) and is written ’;
- items run into the next entries ("(n.f.) putperestlik idolátro/tra (id’olátra) idólo").
  The gloss is cut at the first word outside brackets and quotes that carries an acute
  accent (Turkish has none, every Ladino headword has one), and at " - " or "bkz.".

Kept: items whose content opens with a part-of-speech tag and whose headword has no
Turkish letter, digit, bracket or quote. Headword "kulpózo/za", "pekad’ór/d’éra": the
masculine; "moéd’/muéd’" (a second full form): a row for each form. Gloss: each numbered
sense, with bracketed notes and quoted phrase examples removed; gloss_lang tr.

    python3 parse_perahya-1997-sozluk.py
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "raw" / "collectivat-judeo-espanyol-resources" / "sozlukmetnitamami_process.txt"
FONT = str.maketrans({"›": "ı", "ﬂ": "ş", "€": "ğ", "‹": "İ", "ﬁ": "Ş"})
POS_TAG = re.compile(r"^\s*\(((?:n|v|adj|adv|prep|pron|konj|interj|lok|art)\.[^)]*)\)\s*")
ACCENTED = re.compile(r"[áéíóú]")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.split()))


def pos_of(tag: str) -> str:
    tag = tag.replace(" ", "")
    for prefix, name in (("n.", "noun"), ("v.", "verb"), ("adj", "adj"), ("adv", "adv"), ("prep", "prep"),
                         ("pron", "pron"), ("konj", "conj"), ("interj", "intj")):
        if tag.startswith(prefix):
            return name
    return ""


SHORT_WORDS = {"as", "mi", "av", "un", "su", "tu", "ay", "ir"}


def plausible(head: str, pos: str) -> bool:
    """False for the bits of a split entry the extraction made into items ("ra", "ta*", "mbro")."""
    bare = unicodedata.normalize("NFD", head.lower())
    bare = "".join(ch for ch in bare if not unicodedata.combining(ch)).lstrip("-")
    if len(bare) <= 2 and pos in ("noun", "verb", "adj") and bare not in SHORT_WORDS:
        return False
    if len(bare) >= 2 and bare[0] not in "aeiou" and bare[1] not in "aeiouylrhw’'" and bare[0] != "s" \
            and bare[:2] not in ("dj", "ts", "tz", "ps", "pt", "gn", "kn"):
        return False
    return True


def headwords(word: str) -> list[str]:
    word = nfc(word.translate(FONT).replace("‘", "’"))
    starred = "*" in word
    word = word.replace("*", "").strip()
    if not word or re.search(r"[çğışİŞ0-9()“”\"<>=]", word) or starred and len(word) <= 3:
        return []
    first, *rest = [part.strip() for part in word.split("/")]
    found = [first]
    for other in rest:
        bare = unicodedata.normalize("NFD", other)
        bare = "".join(ch for ch in bare if not unicodedata.combining(ch))
        if len(other) <= 5 and bare.endswith(("a", "as")) or len(other) < 3:
            continue                                  # feminine or plural ending
        found.append(other)
    return [head for head in found if head and " " not in head.strip("-")]


def cut(text: str) -> str:
    """Text up to where the next entry begins, brackets and quoted phrases removed."""
    out, depth, quoted = [], 0, False
    for token in re.split(r"(\s+|[()“”])", text):
        if token == "(":
            depth += 1
        elif token == ")":
            depth = max(0, depth - 1)
        elif token == "“":
            quoted = True
        elif token == "”":
            quoted = False
        elif depth or quoted:
            continue
        elif token == "\x00":
            out.append(token)
        elif token.strip() in ("-", "–", "bkz.", "<", ">") or token.startswith("<") or ACCENTED.search(token):
            break
        else:
            out.append(token)
    return "".join(out)


def senses(text: str) -> list[str]:
    text = cut(re.sub(r"\b\d\)", " \x00 ", text))
    parts = text.split("\x00")
    found = []
    for part in parts:
        part = re.sub(r"\(\s*\)|=|\b\d\.(?!\d)", " ", part)
        part = re.sub(r"\s*;(\s*;)+", ";", part).replace("*", "")
        part = nfc(part).strip(" ,;:.")
        if part and re.search(r"[a-zçğıöşü]{2}", part):
            found.append(part)
    return found


def main() -> None:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    rows, seen = [], set()
    for item in data["word"]:
        content = item["contenido"].translate(FONT)
        tag = POS_TAG.match(content)
        if not tag:
            continue
        pos = pos_of(tag.group(1))
        for gloss in senses(content[tag.end():]):
            for head in headwords(item["word"]):
                if plausible(head, pos) and (head, gloss) not in seen:
                    seen.add((head, gloss))
                    rows.append((head, gloss, "tr", pos))
    with (HERE / "perahya-1997-sozluk.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
