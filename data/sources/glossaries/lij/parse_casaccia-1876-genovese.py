#!/usr/bin/env python3
"""Casaccia 1876, *Dizionario genovese-italiano*
raw/dizionariogenove00casauoft_djvu.txt  ->  casaccia-1876-genovese.doubtful.tsv

Giovanni Casaccia, Dizionario genovese-italiano, 2nd edition, Genova, Schenone, 1876
(archive.org `dizionariogenove00casauoft`, University of Toronto scan, 890 leaves; the OCR text
archive.org made with ABBYY FineReader). Variety: Genoese. The printed entry:

    Ciarlon s. m. Ciarlone, Chiacchierone, Cicalone: ...
    Importo s. m. Importo, Importanza: La somma a che monta una data cosa.
    § Ommo d'importansa; Uomo d'importanza ...                  (a phrase: left out)

the headword in bold, the part of speech, the Italian equivalents each with a capital, a colon
and a definition, then phrases opened by "§". The region note (SOURCES-north-italy.md) found
the OCR of the bold headwords poor where they hold û, â, æ; in the middle of the book about
twelve of twenty headwords read right.

Method (the same in every OCR dictionary parser of this region, built from one template): the
archive.org OCR text is read line by line; page numbers and running heads (short lines) are
skipped; a line opens an entry when it matches START below and a part-of-speech label follows;
the lines after it are joined, hyphenated breaks mended. The label, technical labels ("T. bot.")
and notes in brackets are read off; an entry that is only a cross-reference ("V. ...") is left
out. The Italian equivalents are the comma-separated pieces before the first "." ";" ":" or
dash ("o" and "e" between single words part variants), as long as each piece is one to three
words, every word looks like Italian (a word of data/sources/frequency/it_50k.txt or
data/words/it_words.json, or a word ending in a vowel without letter sequences Italian does not
have) and the first piece starts with a capital; the first piece that fails ends the list.
Phrase entries are not taken. The headword's first letter is put in lower case.
Misreadings of the label ("s. ra.", "s, f.") are mended before it is read (see PREPARE), and a past
participle ("p. pass.") counts as an adjective. One shared misreading of headwords is mended: a bold initial C read as "o" ("oascio" = Cascio), when the first
Italian equivalent starts with C.

Sample (2026-12-20, 50 random rows read against the OCR text): about 34 of 50 right before that
repair, three of the wrong ones being of that kind. Wrong rows: broken headwords ("banclxiere",
"amatoiilitse"), misread Italian ("Infornala"). Hence .doubtful.

    python3 parse_casaccia-1876-genovese.py
"""
from __future__ import annotations

import csv
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "raw" / "dizionariogenove00casauoft_djvu.txt"
TARGET = HERE / "casaccia-1876-genovese.doubtful.tsv"

L = "a-zà-öø-ÿ"                       # lower-case letters, accented ones included
U = "A-ZÀ-ÖØ-Þ"
# an entry opens a line: the headword with a capital, the part of speech, the Italian with a capital
START = re.compile(r"^(?P<head>[" + U + r"][" + L + r"'’]+)\s*[.,]?\s+(?P<rest>.+)$")
REQUIRE_LABEL = True                    # an entry names its part of speech
PREVIOUS_END = False                    # the OCR often drops the stop that closes the entry before
GLOSS_MODE = "first"                    # the Italian equivalents open the entry, ":" opens the definition
MAX_GLOSSES = 6
ALTERNATIVE = re.compile(r"\s+(?:od?|e)\s+")                # "Starnuto e Sternuto"


def head_form(head: str) -> str:
    return head[0].lower() + head[1:]


def HEAD_REPAIR(head: str, found: list[str]) -> str:
    """The bold initial C read as O ("oascio", "oollostorto", "oapposquaddra"): when the head starts
    with o and a vowel and the first Italian equivalent starts with C, the o is read as c."""
    if found and re.match(r"o[aeiouàèéìòóùâêîôûæ]", head) and found[0][:1] in "Cc":
        return "c" + head[1:]
    return head


def PREPARE(text: str) -> str:
    """OCR repairs of the label: "s. ra.", "s. ni.", "s, m." for s. m., "s, f." for s. f.; "p. pass." (a past
    participle) is read as add."""
    text = re.sub(r"^s\s*[.,]\s*(?:ra|ni|rn|in|m)\s*[.,]", "s. m.", text)
    text = re.sub(r"^s\s*,\s*f\s*\.", "s. f.", text)
    text = re.sub(r"^p\.\s*pass\.", "add.", text)
    return text
# part-of-speech labels at the start of an entry (OCR variants: 8. for s., V. for v.)
LABEL = globals().get("LABEL") or re.compile(
    r"^(?:(?P<noun>[s8S5]\.\s*[mf]\.?(?:\s*pl\.?)?|n\.(?:\s*[mf]\.)?|sm\b\.?|sf\b\.?|sost\.)"
    r"|(?P<verb>[vV]\.\s*(?:a|n|r|att|neut|rifl|intr|tr)\.(?:\s*e\s*(?:a|n|r|p)\.)*(?:\s*p\.)?|verb\.|int\.|intr\.|tr\.|rifl\.)"
    r"|(?P<adj>add\.|agg\.|ad\.|adj\.)"
    r"|(?P<adv>avv\.|av\.)"
    r"|(?P<prep>prep\.)|(?P<conj>cong\.|cog\.)|(?P<interj>interj?\.|interiez\.)|(?P<pron>pron\.)"
    r"|(?P<other>m\.|f\.|pl\.|sing\.|e\b|ed\b))\s*")
CAPITAL_GLOSS = globals().get("CAPITAL_GLOSS", True)
MAX_GLOSSES = globals().get("MAX_GLOSSES", 12)
NOT_HEADS = {"fig", "vedi", "dimin", "accr", "met", "prov", "lat", "fr", "ital", "detto", "dicesi", "anche",
             "come", "per", "dal", "del", "della", "lo", "la", "il", "le", "gli", "un", "una", "si", "pl", "sing"}
NOT_GLOSSES = {"nel", "nella", "nello", "nei", "nelle", "voce", "voci", "detto", "dicesi", "si", "lo", "la", "il", "per",
               "dal", "del", "della", "di", "da", "in", "con", "come", "che", "e", "ed", "o", "od", "ma", "anche", "vedi",
               "dim", "pi", "più", "accr", "pegg", "fig", "lat", "fr", "part", "add", "agg", "avv", "sost"}
LEADING_NOTE = re.compile(r"^(?:T\.\s*(?:d\S{0,4}\s+)?\S+?\.\s*|Fig\.\s*|fig\.\s*|met\.\s*|Met\.\s*|scherz\.\s*|Scherz\.\s*|Dimin\.\s*|Accr\.\s*|\([^()]*\)\s*)")
VOWEL_END = re.compile(r"[aeiouàèéìòóù]['’]?$")
UNITALIAN = re.compile(r"[kwxy]|[^aeiouàèéìòóù'’]{4,}|(?<![cgs])h|^h(?![aoi]$)|j(?![aeiouàèéìòóù])|tl|dl|fb|bc|cb|ìi|iì|ii.")
LATIN = globals().get("LATIN") or re.compile(r"(?!x)x")    # books that print Latin beside the Italian set this
SENTENCE = globals().get("SENTENCE") or re.compile(r"\.(?:\s|$)|;|:|\s[-—–]\s")   # what closes the equivalents
ALTERNATIVE = globals().get("ALTERNATIVE") or re.compile(r"\s+od?\s+")              # "Bava o Bavella"
PIECE = globals().get("PIECE") or re.compile(r"\s*,\s*")                            # what parts two equivalents
PREPARE = globals().get("PREPARE") or (lambda text: text)                          # OCR repairs of the entry text
HEAD_REPAIR = globals().get("HEAD_REPAIR") or (lambda head, found: head)           # OCR repairs of the headword
PREVIOUS = globals().get("PREVIOUS") or re.compile(r"[.!?)\]]\s*$")               # how the line before an entry ends
FREQUENCY = HERE.parents[1] / "frequency" / "it_50k.txt"
WORDS = HERE.parents[2] / "words" / "it_words.json"
ITALIAN = {line.split()[0].lower() for line in FREQUENCY.read_text(encoding="utf-8").splitlines() if line.strip()}
ITALIAN |= {key.lower() for key in json.loads(WORDS.read_text(encoding="utf-8"))["entries"]}
GLOSS_WORD = re.compile(r"[" + U + L + r"]?[" + L + r"]+(?:['’][" + L + r"]+)?['’]?")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def lines():
    for raw in (raw for source in globals().get("SOURCES", [SOURCE])
                for raw in source.read_text(encoding="utf-8", errors="replace").splitlines()):
        line = nfc(raw).replace("\u00ad", "").strip()
        line = re.sub(r"\s+", " ", line)
        if not line or (len(line) <= 8 and not re.search(r"[.,;:)]$", line)):
            continue             # blank, running head, page number
        yield line


def entries():
    """(headword as printed, text after it) for each line that opens an entry."""
    head, body, previous = None, "", "."
    for line in lines():
        match = START.match(line)
        if match and (not PREVIOUS_END or PREVIOUS.search(previous)) and good_head(match.group("head")) \
                and (not REQUIRE_LABEL or LABEL.match(PREPARE(match.group("rest")))) and match.group("head").lower() not in NOT_HEADS:
            if head:
                yield head, body
            head, body = match.group("head"), match.group("rest")
        elif head:
            if body.endswith("-") and re.match(r"[" + L + r"]", line):
                body = body[:-1] + line
            else:
                body = body + " " + line
        previous = line
    if head:
        yield head, body


def good_head(head: str) -> bool:
    word = head.lower()
    return bool(re.fullmatch(r"[" + L + r"]+(?:['’][" + L + r"]+)*['’]?", word)) and len(word) >= 2 \
        and not re.search(r"(.)\1\1", word) and re.search(r"[aeiouàèéìòóùâêîôû]", word)


def italian(word: str) -> bool:
    """A known Italian word, or one shaped like one (OCR blots seldom are)."""
    word = word.lower().replace("’", "'")
    if word in ITALIAN or word.replace("j", "i") in ITALIAN:
        return True
    return bool(VOWEL_END.search(word)) and not UNITALIAN.search(word) and not LATIN.search(word)


def glosses(text: str) -> tuple[list[str], str]:
    pos = ""
    text = PREPARE(text)
    text = re.sub(r"\b(sm|sf|agg|avv|int|tr|rfl|prt|add)\s+\.", r"\1.", text)       # "sf ." for "sf."
    text = re.split(r"\s(?:PI|Pl|P1|PL)\.\s", text)[0]                               # the plural line ("Pl. Curt")
    text = re.sub(r"\s*[|\]]\s*", ", ", text)                                       # "|" parts senses
    for _ in range(4):
        match = LABEL.match(text)
        if not match:
            break
        pos = pos or next((name for name, value in match.groupdict().items() if value and name != "other"), "")
        text = text[match.end():]
    for _ in range(3):
        text = LEADING_NOTE.sub("", text, count=1)
    text = re.sub(r"^[=.,;\s]+", "", text)     # "gèst, s. m. = gesto"; the stop after a note
    if re.match(r"[Vv]\.\s+[" + U + r"][" + L + r"]+(?:are|ere|ire|arsi|ersi|irsi)\b", text):
        pos, text = pos or "verb", text[2:].lstrip()      # "V." printed for verbo
    if re.match(r"[Vv]\.\s+[" + U + r"]", text) or re.match(r"[Vv]edi\b", text):
        return [], pos                       # a cross-reference
    if GLOSS_MODE == "last":               # the Italian closes the entry: "Gàta - la femmina del gatto - Gatta."
        text = re.split(r"\s—|^—", text, maxsplit=1)[0]
        text = re.split(r"\s+[-–]\s+|\s+[-–](?=[" + U + r"])", text.strip().rstrip("."))[-1]
    sentence = SENTENCE.split(text, maxsplit=1)[0]
    sentence = re.sub(r"\s*\([^()]*\)", "", sentence)
    found = []
    pieces = []
    for piece in PIECE.split(sentence):
        alternatives = ALTERNATIVE.split(piece.strip())
        pieces += alternatives if all(len(part.split()) == 1 for part in alternatives) else [piece]
    for piece in pieces[:MAX_GLOSSES]:
        piece = re.sub(r"\s+(?:sm|sf|smf|va|vn|vr|ag|avv|s|v)\.?$", "", piece.strip(" ."))   # a label printed after it
        words = piece.split()
        if words and (words[0].lower() in NOT_GLOSSES or len(piece) < 2):
            break                            # "Nel modo ...", "Nella frase ...": prose
        if not words or len(words) > 3 or not all(GLOSS_WORD.fullmatch(word) and italian(word) for word in words):
            break                            # prose or an OCR blot: stop here
        if CAPITAL_GLOSS and not re.match(r"[" + U + r"]", words[0]) and not found:
            break                            # equivalents are printed with a capital
        found.append(piece)
    return found, pos


def main() -> None:
    rows, seen = [], set()
    for head, text in entries():
        words, pos = glosses(text)
        headword = HEAD_REPAIR(head_form(head), words)
        for word in words:
            row = (headword, word, "it", pos)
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
