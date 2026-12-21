#!/usr/bin/env python3
"""Sant'Albino 1859, *Gran dizionario piemontese-italiano*
raw/bub_gb_1QKH9Ow6SXkC_tesseract/{leaf:04d}.tsv  ->  santalbino-1859-piemontese.tsv

Vittorio di Sant'Albino, Gran dizionario piemontese-italiano, Torino, Società l'Unione
tipografico-editrice, 1859. archive.org `bub_gb_1QKH9Ow6SXkC` (Google Books scan of the Florence
national library copy, 1,262 leaves). The page images (2,500 px wide, from
https://archive.org/download/bub_gb_1QKH9Ow6SXkC/page/n{N}.jpg) were read with Tesseract 5
(tessdata_best ita+fra, --psm 3) by ../north-italy-tools/ocr_pdf_tesseract.py; raw/ keeps
Tesseract's word table for each leaf, which is what this parser reads. Variety: Piedmontese of
Turin, in the book's spelling (ô for [u], ë, ò, è ...). The printed entry:

    Colocament. Collocamento. Collocazione, accomodamento, assettamento, disposizione.
    » Collocamento, collocazione in matrimonio.                     (a further sense)
    — d'soldà. Colonna. Una quantità di soldati ...                   (a phrase: left out)
    Colonato. sost. Colonnato e colonnata. Quantità e ordine di colonne.
    Colonb (Ornit.). Colombo. Uccello domestico ...

the headword with a capital, a full stop (a subject label in brackets may come before it), at
times a part of speech, the Italian equivalents up to the next full stop, then a definition.

Method: each leaf's words are put back into lines (Tesseract's block, paragraph and line
numbers); a line opens an entry when, after stray marks, it starts with a headword of one to
three words, an optional bracketed label, a full stop and a capital, and the line before it ends
a sentence; a line starting with "»" and a capital is a further sense of the same headword and is
read like an entry, except that every word of its equivalents must be a known Italian word (such
a line may instead open with a Piedmontese phrase in italics, "» Fe baboja."); lines starting with "—" (phrases built on the headword, which the dash stands
for) and the lines after them are not read; other lines continue the entry, hyphenated breaks
mended. A variant printed with "o" ("Color o Scoler") gets the same rows. A part of speech after
the headword is read off (sost. s. m. s. f. -> noun, add. agg. -> adj, v. att. n. -> verb, avv.
-> adv ...), then a usage note (fig., scherz., T. ...). The equivalents are the pieces of the text up to the first full stop or colon, parted
by "," and ";" ("o" and "e" between single words part variants too), as long as each piece is one
to three words and every word is Italian (a word of data/sources/frequency/it_50k.txt or
data/words/it_words.json, or a word ending in a vowel without letter sequences Italian does not
have); the first piece that fails ends the list. An entry that is only a cross-reference ("V.
...") gives no rows. A bracket after the headword that is not a subject label ("Cologn (Aqua
d')") marks a phrase entry, left out. The headword's first letter is put in lower case, and so is
the first letter of an equivalent (the capital of the sentence).

    python3 parse_santalbino-1859-piemontese.py
"""
from __future__ import annotations

import csv
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "bub_gb_1QKH9Ow6SXkC_tesseract"
TARGET = HERE / "santalbino-1859-piemontese.tsv"
FREQUENCY = HERE.parents[1] / "frequency" / "it_50k.txt"
WORDS = HERE.parents[2] / "words" / "it_words.json"
L = "a-zà-öø-ÿ"
U = "A-ZÀ-ÖØ-Þ"
START = re.compile(r"^[“”\"*†‘’'·•,.\s]*(?P<head>[" + U + r"][" + L + r"'’]+(?:[ -][" + L + r"'’]+){0,2})"
                   r"(?: o (?P<variant>[" + U + r"][" + L + r"'’]+))?\s*"
                   r"(?:\((?P<note>[^()]{1,30})\)\s*)?\.\s+"
                   r"(?P<rest>(?:[" + U + r"(]|sost\.|s\.\s*[mf]\.|add\.|agg\.|v\.\s*[an]|avv\.|prep\.|cong\.|pron\.).*)$")
SENSE = re.compile(r"^»\s*(?P<rest>[" + U + r"].*)$")              # "» Collocato, maritato.": a further sense
LABEL = re.compile(r"^(?:(?P<noun>sost\.|s\.\s*[mf]\.(?:\s*pl\.)?|n\.\s*[mf]\.)|(?P<adj>add\.|agg\.)"
                   r"|(?P<verb>v\.\s*(?:att|n|neut|rifl|a)\.(?:\s*e\s*(?:n|rifl|neut|a)\.)*|verb\.)|(?P<adv>avv\.)"
                   r"|(?P<prep>prep\.)|(?P<conj>cong\.)|(?P<interj>interj\.|interiez\.)|(?P<pron>pron\.))\s*")
VOWEL_END = re.compile(r"[aeiouàèéìòóù]['’]?$")
UNITALIAN = re.compile(r"[kwxy]|[^aeiouàèéìòóù'’]{4,}|(?<![cgs])h|^h(?![aoi]$)|j(?![aeiouàèéìòóù])|tl|dl|fb|bc|cb|ìi|iì|ii.")
WORD = re.compile(r"[" + U + L + r"]?[" + L + r"]+(?:['’][" + L + r"]+)?['’]?")
NOT_FIRST = {"il", "lo", "la", "le", "gli", "un", "una", "uno", "nel", "nella", "per", "dicesi", "detto", "voce", "si",
             "che", "chi", "quello", "quella", "colui", "colei", "specie", "sorta", "cosa", "parte", "ciascuna"}


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def italian_words() -> set[str]:
    words = {line.split()[0].lower() for line in FREQUENCY.read_text(encoding="utf-8").splitlines() if line.strip()}
    data = json.loads(WORDS.read_text(encoding="utf-8"))
    return words | {word.lower() for word in (data if isinstance(data, list) else data.keys())}


def leaf_lines(path: Path) -> list[str]:
    lines: dict[tuple[int, int, int], list[str]] = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.reader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
            if len(row) == 12 and row[0] == "5" and row[11].strip():
                lines.setdefault((int(row[2]), int(row[3]), int(row[4])), []).append(row[11])
    found = []
    for key in lines:                                   # Tesseract's reading order
        for part in " ".join(lines[key]).split(" | "):  # two columns read as one line
            found.append(re.sub(r"\s+", " ", nfc(part)).strip())
    return [line for line in found if line]


def entries():
    head, body, skipping, previous = None, "", False, "."
    for path in sorted(RAW.glob("[0-9][0-9][0-9][0-9].tsv")):
        for line in leaf_lines(path):
            match = START.match(line)
            sense = SENSE.match(line)
            if match and re.search(r"[.!?)]\s*$", previous) and len(line) > 8:
                if head:
                    yield head
                head, skipping = dict(match.groupdict()), False
                body = head["rest"]
            elif sense and head and re.search(r"[.!?)]\s*$", previous) and not head.get("sense"):
                yield head                              # the head entry, then the sense as an entry of the same head
                head = dict(head, rest=sense["rest"], sense=True)
                body, skipping = head["rest"], False
            elif re.match(r"^[—–-]|^[»«]", line) and re.search(r"[.!?)]\s*$", previous):
                skipping = True
            elif head and not skipping and len(line) > 8:   # a running head ("380 COL") is short
                body = body[:-1] + line if body.endswith("-") and re.match(r"[" + L + r"]", line) else body + " " + line
            previous = line
            if head:
                head["rest"] = body
    if head:
        yield head


def is_italian(word: str, known: set[str]) -> bool:
    lower = word.lower().replace("’", "'")
    if lower in known or lower.strip("'") in known:
        return True
    return bool(VOWEL_END.search(lower)) and not UNITALIAN.search(lower)


NOTE = re.compile(r"^(?:fig|met|scherz|dimin|accr|prov|proverbialm|iron|t\.\s*[^.]{1,20}|v\.\s*dell'uso)\.\s*", re.I)


def equivalents(rest: str, known: set[str], strict: bool = False) -> tuple[list[str], str]:
    """strict (for a further sense, "» ..."): every word must be a known Italian word, since such a
    line may open with a Piedmontese phrase in italics ("» Fe baboja. Far ...")."""
    pos = ""
    match = LABEL.match(rest)
    if match:
        pos = next(name for name, value in match.groupdict().items() if value)
        rest = rest[match.end():]
    for _ in range(2):
        rest = NOTE.sub("", rest)
    if re.match(r"V\.\s", rest):
        return [], pos                                  # a cross-reference
    rest = re.sub(r"\([^()]*\)", "", rest)               # "(v. dell'uso)", "(Columba livia L.)"
    sentence = re.split(r"\.(?:\s|$)|:", rest, maxsplit=1)[0]
    pieces = []
    for piece in re.split(r"\s*[,;]\s*", sentence):
        parts = re.split(r"\s+(?:od?|e)\s+", piece.strip())
        pieces += parts if all(len(part.split()) == 1 for part in parts) else [piece.strip()]
    found = []
    for piece in pieces[:8]:
        words = piece.split()
        if not words or len(words) > 3 or (not found and words[0].lower() in NOT_FIRST):
            break
        if not all(WORD.fullmatch(word) and is_italian(word, known) for word in words):
            break
        if strict and not all(word.lower().replace("’", "'") in known for word in words):
            break
        if not found and not re.match(r"[" + U + r"]", words[0]):
            break                                       # the first equivalent is printed with a capital
        first = words[0]
        if first[0].isupper() and first[1:].islower():  # the capital of the sentence
            piece = first.lower() + piece[len(first):]
        found.append(piece)
    return found, pos


def main() -> None:
    known = italian_words()
    rows, seen = [], set()
    for entry in entries():
        note = entry["note"]
        if note and not note.strip().endswith("."):
            continue                                    # "Cologn (Aqua d')": a phrase
        heads = [entry["head"]] + ([entry["variant"]] if entry.get("variant") else [])
        found, pos = equivalents(entry["rest"], known, strict=bool(entry.get("sense")))
        for head in heads:
            if len(head) < 2 or not re.search(r"[aeiouàèéìòóùâêîôûäëïöü]", head.lower()):
                continue
            headword = head[0].lower() + head[1:]
            for gloss in found:
                row = (headword, gloss, "it", pos)
                if row not in seen:
                    seen.add(row)
                    rows.append(row)
    with TARGET.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        writer.writerows(rows)
    leaves = sum(1 for path in RAW.glob("[0-9][0-9][0-9][0-9].tsv") if path.stat().st_size > 200)
    print(TARGET.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords from", leaves, "leaves")


if __name__ == "__main__":
    main()
