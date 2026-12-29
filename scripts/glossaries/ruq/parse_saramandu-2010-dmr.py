#!/usr/bin/env python3
"""Saramandu (coord.), Tiugan, Floarea, Celac, *Dicționarul dialectului meglenoromân*, the two instalments
the born-digital fascicles lack (see parse_saramandu-2011-dmr.py):

    A, Ă   FD XXIX 2010, pp. 52-135    raw/saramandu_dmr_bcu/bcu-62395.pdf
    C      FD XXXI 2012, pp. 79-196    raw/saramandu_dmr_bcu/bcu-62496.pdf

both as scanned by the Iași university library (BCU, dspace handles 123456789/62395 and /62496): page
images of 96 dpi whose text layer loses the Megleno-Romanian letters. Read by eye from the page images
on 28 December 2026 (each column cut in two and enlarged, 2.6x), readings/saramandu-2010-dmr.tsv:
  1. one reader per thirteen pages wrote every entry: headword, homonym number, part of speech, the
     Romanian meanings, the "Var.:" forms, the word a pointer ("X vezi Y") points to;
  2. other readers, on pages split differently, wrote the headwords and "Var.:" forms again
     (2,184 of 2,908 heads agreed, ş/ș and ţ/ț, and an ogonek typed for the glide's breve, folded);
  3. a third reader settled the 724 disagreements on cuts of a quarter column (4x); a head counts as
     settled when that reader was sure of every mark or wrote what one of the first two had read;
  4. the right column of 31 pages, whose first cut had lost the ends of the lines, was read again
     from a full-width cut, and its meanings and variants replace the first reader's.
`checked` holds the settled head where it differs from the first reading. `variants_seconded` holds the
"Var.:" forms both readers wrote; the others are set aside.
Rows: one per headword and meaning (numbered meanings apart), the meaning as printed with its labels ("Fig.",
"P. ext.", "Intranz. și refl." ...) and its full stop dropped; each seconded variant gets the entry's meanings; a pointer gets the meanings of
the word it points to, looked up among these entries (with the homonym number when one is printed),
then in saramandu-2011-dmr.tsv. A head is written as the born-digital fascicles write: the glides i̯ u̯
e̯ o̯, ĺ, ǵ, čc (see letters()); "rár(i)" gives rár and rári. Unsettled heads, a head with a letter
those fascicles never print (y, γ), their rows and the variants only one reader read go to
saramandu-2010-dmr.doubtful.tsv.

    .venv/bin/python3 parse_saramandu-2010-dmr.py
"""
from __future__ import annotations

import csv
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
READINGS = HERE / "readings" / "saramandu-2010-dmr.tsv"
LATER = HERE / "saramandu-2011-dmr.tsv"
OUT = HERE / "saramandu-2010-dmr.tsv"
DOUBTFUL = HERE / "saramandu-2010-dmr.doubtful.tsv"
POS_MAP = [("vb", "verb"), ("s.f", "noun"), ("s.m", "noun"), ("s.n", "noun"), ("s.", "noun"),
           ("subst", "noun"), ("adj", "adj"), ("adv", "adv"), ("loc. adv", "adv"), ("prep", "prep"),
           ("conj", "conj"), ("pron", "pron"), ("num", "num"), ("interj", "other"), ("art", "other"),
           ("n. pr", "other"), ("n.pr", "other"), ("n. pers", "other")]


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text.strip())


def letters(text: str) -> str:
    """The dictionary's own letters, as its born-digital fascicles print them (saramandu-2011-dmr.tsv): the
    glides i̯ u̯ e̯ o̯ with an arc below (read as ĭ į ŭ ų, and as ę ǫ before a: an ogonek vowel stands before
    i̯ u̯ or a consonant, a glide e̯ o̯ only before a), ĺ for palatal l (read as ľ), ǵ (read as ğ), ș ț."""
    text = nfc(text)
    for read, printed in (("ş", "ș"), ("ţ", "ț"), ("Ş", "Ș"), ("Ţ", "Ț"), ("ĭ", "i̯"), ("į", "i̯"), ("Ĭ", "I̯"), ("Į", "I̯"),
                          ("ŭ", "u̯"), ("ų", "u̯"), ("Ŭ", "U̯"), ("Ų", "U̯"), ("ľ", "ĺ"), ("Ľ", "Ĺ"), ("ğ", "ǵ"), ("Ğ", "Ǵ")):
        text = text.replace(read, printed)
    text = text.replace("čč", "čc")   # -ičcă: the fascicles print č then c, never čč
    return nfc(re.sub(r"ǫ(?=[aá])", "o̯", re.sub(r"ę(?=[aá])", "e̯", text)))


def spellings(head: str) -> list[str]:
    """A head as printed: "crășădá, ăn~" is crășădá; "rár(i)" is rár and rári; "C...c" is no word."""
    head = re.split(r",|\s~|~", head)[0].strip()
    if not head or "..." in head or "…" in head:
        return []
    found = [head]
    while any("(" in form for form in found):
        found = [variant for form in found for variant in
                 ((re.sub(r"\(([^()]*)\)", "", form, count=1), re.sub(r"\(([^()]*)\)", r"\1", form, count=1))
                  if "(" in form else (form,))]
    return list(dict.fromkeys(nfc(form) for form in found if form.strip()))


def printed(head: str, alphabet: set[str]) -> bool:
    """Every letter of the head is one the born-digital fascicles print (marks and all)."""
    decomposed = unicodedata.normalize("NFD", head.lower())
    units, start = [], 0
    for index in range(1, len(decomposed) + 1):
        if index == len(decomposed) or unicodedata.category(decomposed[index]) != "Mn":
            units.append(unicodedata.normalize("NFC", decomposed[start:index]))
            start = index
    return all(unit in alphabet or unit in " -'" for unit in units)


def alphabet_of(heads) -> set[str]:
    found = set()
    for head in heads:
        decomposed = unicodedata.normalize("NFD", head.lower())
        start = 0
        for index in range(1, len(decomposed) + 1):
            if index == len(decomposed) or unicodedata.category(decomposed[index]) != "Mn":
                found.add(unicodedata.normalize("NFC", decomposed[start:index]))
                start = index
    return found


def forms(text: str) -> list[str]:
    found = []
    for part in text.split("|"):
        part = letters(re.sub(r"\s*[¹²³⁴\d]+$", "", part.strip()))
        if part and part.lower() not in ("vezi", "-") and not re.search(r"[\d?\[\]…]|\.\.\.", part) and len(part.split()) <= 3:
            found.append(part)
    return found


LABELS = re.compile(r"^\s*(?:(?:F\s*i\s*g|P\.\s*ext|Prin ext|Intranz|Tranz|Refl|Peior|Depr|Ir|Spec|Arh|Înv|Pop|Fam|Rar|"
                    r"Reg|Bot|Zool|Med|Bis|Rel|Mil|Gram|Impers|Abs|Absol|Ext|Pl|Sg|Subst|Adjectival|Adverbial)(?:\.|$)"
                    r"(?:\s*(?:și|şi|,)\s*)?\s*)+", re.I)


def meanings(text: str) -> list[str]:
    found = []
    for part in text.split("|"):
        part = LABELS.sub("", part).strip().rstrip(".").strip()
        if part and "[...]" not in part and "…" not in part and not part.endswith(("[", "(")):
            found.append(part)
    return found


def pos_of(text: str) -> str:
    text = text.strip().lower()
    for prefix, pos in POS_MAP:
        if text.startswith(prefix):
            return pos
    return ""


def target(text: str) -> tuple[str, str]:
    """The word a pointer names, and its homonym number(s) if printed: "ai4" -> ("ai", "4")."""
    text = text.split("|")[0].strip()
    match = re.match(r"^(.*?)[\s]*([¹²³⁴\d][\d,¹²³⁴ ]*)?$", text)
    word, number = (match.group(1), match.group(2) or "") if match else (text, "")
    number = number.translate(str.maketrans("¹²³⁴", "1234")).replace(" ", "")
    return letters(word), number


def main() -> None:
    with READINGS.open(encoding="utf-8") as stream:
        entries = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    own: dict[str, list[tuple[str, list[str], str]]] = defaultdict(list)   # head -> (hom, meanings, pos)
    for entry in entries:
        head = letters(entry["checked"] or entry["head"])
        if entry["unsure"] == "0" and meanings(entry["meanings"]):
            own[head].append((entry["hom"].strip(), meanings(entry["meanings"]), pos_of(entry["pos"])))
    later: dict[str, list[tuple[str, str]]] = defaultdict(list)
    if LATER.is_file():
        with LATER.open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
                later[letters(row["headword"])].append((row["gloss"], row["pos"]))
    alphabet = alphabet_of(later) | {"k"}   # A and C print a plain k in loanwords (ăputikár); B-G do not
    good: dict[tuple[str, str, str], None] = {}
    doubtful: dict[tuple[str, str, str], None] = {}
    pointed = unresolved = 0
    for entry in entries:
        head = letters(entry["checked"] or entry["head"])
        sure = entry["unsure"] == "0"
        senses = [(m, pos_of(entry["pos"])) for m in meanings(entry["meanings"])]
        if not senses and entry["see"].strip():
            word, number = target(entry["see"])
            numbers = set(re.findall(r"\d", number))
            candidates = [c for c in own.get(word, []) if not numbers or c[0] in numbers]
            senses = [(m, pos) for _, found, pos in candidates for m in found] or later.get(word, [])
            pointed += bool(senses)
            unresolved += not senses
        if not senses:
            continue
        for spelling in spellings(head):
            for meaning, pos in senses:
                (good if sure and printed(spelling, alphabet) else doubtful)[spelling, meaning, pos] = None
        seconded = set(forms(entry["variants_seconded"]))
        for variant in forms(entry["variants"]):
            for spelling in spellings(variant):
                for meaning, pos in senses:
                    (good if sure and variant in seconded and printed(spelling, alphabet) else doubtful)[spelling, meaning, pos] = None
    for path, rows in ((OUT, good), (DOUBTFUL, doubtful)):
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
            for head, meaning, pos in rows:
                writer.writerow([head, meaning, "ro", pos])
        print(f"ruq/{path.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")
    print(f"pointers: {pointed} given their target's meanings, {unresolved} left without")


if __name__ == "__main__":
    main()
