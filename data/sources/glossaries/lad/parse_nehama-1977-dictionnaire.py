#!/usr/bin/env python3
"""J. Nehama, Dictionnaire du judéo-espagnol (with J. Cantera), Madrid, CSIC, 1977
-> nehama-1977-dictionnaire.tsv.

Source: raw/archive-org/nehama-1977-dictionnaire_djvu.txt, archive.org's OCR of the scan in
the item dictionnaire-du-judeo-espagnol-pdfdrive-1. The Ladino of Salonica in Nehama's own
spelling (stress marked with an acute; ŝ for [ʃ], ĵ for [ʒ]), glossed in French. An entry is

    atorvâdo.—Adj;j. — ‘alarmé, ef-
    frayé’.
    atornâr.—V. — ‘retourner, reve-
    nir sur ses pas’; atornar en te$uva : ‘venir à résipiscence, expier’; ...

Headword: the word before ".—" (or before the bracketed origin, "buz (turc).—"), read through the OCR's habits: a stressed vowel misread
with another accent (â ä à, ô ö, ü û, î ï, ê ë è) is written with the acute, and the a, o or
u the OCR doubled beside it ("revanâär", "afirmasyôon") is dropped; "4" inside a word is á and
"6" is ó; "$" and an "S" inside a word are ŝ. A headword with a capital
(a proper name), a digit or a symbol left after that is not read. Gloss: each quoted
French gloss that follows the part of speech or a sense number ("1. ‘nouer’"), line-end
hyphens joined, an apostrophe inside a word ("d’une") kept; the glosses of the set phrases
after ";" or ":" are not read, nor a gloss over 160 characters or with a hyphen left inside a
line (two columns the OCR ran together); lines over 70 characters (pages where the OCR ran the
columns together) and what follows them in the entry are not read; gloss_lang fr. Part of speech: "S. m./S. f." noun, "Adj." adj, "V." verb, "Adv." adv, "Interj."
intj, "Prép." prep, "Conj." conj, "Pron." pron.

    python3 parse_nehama-1977-dictionnaire.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "raw" / "archive-org" / "nehama-1977-dictionnaire_djvu.txt"
HEAD = r"(?P<head>[a-zñçáéíóúâäàôöòüûùîïìêëè$4’'\-][A-Za-zñçáéíóúâäàôöòüûùîïìêëè$4’'\-]{0,30})"
START = re.compile(HEAD + r"\s*[.,]\s*-?[—–]-?\s*(?P<rest>.*)$", re.S)
# "buyôt (français).—$. f. —", "buz (turc).—I.—", "arvit (n°29%).—S. m. —"; the bracket may run on
ORIGIN = re.compile(HEAD + r"\.? \((?:turc|it|italien|port|portugais|fr|français|arabe|grec|hébreu|héb|n|persan|"
                    r"esp|espagnol|lat|latin|anglais|allemand|vénitien|bulgare|serbe|roumain)\b")
WITH_ORIGIN = re.compile(HEAD + r"\.? \([^)]*\)\s*[.,]?\s*-?[—–]-?\s*(?P<rest>.*)$", re.S)
ACCENTS = str.maketrans({"â": "á", "ä": "á", "à": "á", "ô": "ó", "ö": "ó", "ò": "ó", "û": "ú", "ü": "ú",
                         "ù": "ú", "î": "í", "ï": "í", "ì": "í", "ê": "é", "ë": "é", "è": "é"})
POS = (("s", "noun"), ("adj", "adj"), ("v", "verb"), ("adv", "adv"), ("interj", "intj"), ("prép", "prep"),
       ("prep", "prep"), ("conj", "conj"), ("pron", "pron"), ("loc", "phrase"), ("art", "det"), ("num", "num"))


def headword(raw: str) -> str:
    head = raw.translate(ACCENTS)
    head = re.sub(r"(?<=\w)4|4(?=\w)", "á", head)
    for plain, acute in (("a", "á"), ("o", "ó"), ("u", "ú")):
        head = re.sub(f"[{plain}{acute}]*{acute}[{plain}{acute}]*", acute, head)
    head = re.sub(r"(?<=\w)6|6(?=\w)", "ó", head)
    head = head.replace("$", "ŝ")
    head = re.sub(r"(?<=[a-zñçáéíóú])S", "ŝ", head)
    head = unicodedata.normalize("NFC", head.strip("’'-"))
    if not head or re.search(r"[A-Z\d$?]", head) or len(head) < 2:
        return ""
    return head


def part_of_speech(label: str) -> str:
    label = label.lower().replace("$", "s").replace("<", "").strip(" .;:-")
    for prefix, name in POS:
        if re.match(prefix + r"\b", label):
            return name
    return ""


def glosses(rest: str) -> list[str]:
    """Quoted glosses after the part of speech or a sense number, not after a phrase."""
    found = []
    for match in re.finditer(r"‘((?:[^’‘]|’(?=[^\W\d_]))+)’", rest):
        before = rest[:match.start()].rstrip()
        if not before or before[-1] in "—=-" or re.search(r"(?:^|\s)\d{1,2}[.)]$", before) or \
                re.search(r"[—=-]\s*(?:\d{1,2}[.)])?$", before):
            gloss = " ".join(match[1].split()).strip(" .,;’'")
            if gloss and len(gloss) <= 160 and not re.search(r"\w- \w", gloss):
                found.append(gloss)
    return found


def main() -> None:
    lines = SOURCE.read_text(encoding="utf-8").split("\n")
    entries: list[list[str]] = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if len(line) > 70:  # a few pages where the OCR ran the columns together
            if entries:
                entries[-1].append("|")
            continue
        if START.match(line) or ORIGIN.match(line):
            entries.append([line])
        elif entries and len(entries[-1]) < 40:
            entries[-1].append(line)
    rows, seen = [], set()
    for entry in entries:
        text = entry[0]
        for line in entry[1:]:
            if line == "|":
                break
            text = text[:-1] + line if re.search(r"\w-$", text) else text + " " + line
        match = START.match(text) or WITH_ORIGIN.match(text)
        if not match:
            continue
        head = headword(match["head"])
        if not head:
            continue
        rest = match["rest"].replace("“", "’").replace("”", "’")
        label = re.split(r"\s[—=]|-—|[‘']", rest, maxsplit=1)[0]
        pos = part_of_speech(label)
        for gloss in glosses(rest):
            if (head, gloss) not in seen:
                seen.add((head, gloss))
                rows.append((head, unicodedata.normalize("NFC", gloss), "fr", pos))
    with (HERE / "nehama-1977-dictionnaire.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(entries), "entries,", len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
