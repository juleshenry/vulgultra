#!/usr/bin/env python3
"""G. Weigand, *Vlacho-Meglen. Eine ethnographisch-philologische Untersuchung* (Leipzig 1892),
Megleno-Romanian -> German, from readings of the page images:

    raw/weigand_1892_vlacho-meglen.pdf   the Google Books scan (archive.org vlachomeglenein00weiggoog),
        131 PDF pages, 1-bit page images of 3346 x 5142 pixels
    readings/weigand-1892-glossar.tsv   every Meglen form the book gives a German meaning for, read by
        eye from the page images: page (PDF), printed page, section (§), head as printed, second
        (the other reader's head, where it differed), German meaning, source (a Latin source or an
        origin label printed with the word), pos, unsure, queried (Weigand's own "?"), checked, note.

The book has no glossary. Its words are in part II (printed pp. 3-56, PDF 52-105): the sound laws
(§§ 36-97), inflection with the lists of adjectives, numerals, pronouns, adverbs, prepositions and
conjunctions (§§ 98-169), and chapter C, "Wortschatz des Meglen" (§§ 170-180, pp. 47-51), the one
real word list, of nouns and verbs ("Ich berücksichtige nur die Substantiva und Verba, da ich die
anderen Redeteile bereits an ihrer Stelle behandelt habe"); and in the footnotes of the texts
(PDF 108-127). Every Meglen form glossed in German there was read, in running prose and in tables;
d.-r., m.-r. and i.-r. forms, and forms with no German meaning, were not.

Each page was read twice, by two readers working apart, from differently cut images (three bands
1500 px wide; four bands 1560 px wide; the footnotes whole, and in two halves at full resolution),
zooming into the full-resolution page wherever a mark was unclear. Where the two heads differed,
or one reader had an item the other had not, a third look at the line, cut from the full-resolution
page and enlarged, settled it; `checked` is the settled head where it differs from the first
reading, and `unsure` is 1 only for heads that look could not settle.

Weigand's letters are kept as printed (§§ 36-43): ǫ (o with a hook, his "sehr offen" o, stressed)
and o̥ (o with a ring below, the unstressed ə), the "Reduktionszeichen" for non-syllabic vowels
(i̯ u̯ o̯ e̯), ę, ł (guttural l), r̄ (strongly rolled r), macrons for length, accents for stress,
š ž χ.

->  weigand-1892-glossar.tsv            headword  gloss  gloss_lang  pos  latin_etymon
    weigand-1892-glossar.doubtful.tsv   the same, for heads the third look could not settle (none)
                                        and for forms Weigand himself queried

A row is one printed form with its German meanings joined by ", ". Two forms printed with one
meaning ("tot, tǫatǫ — ganz") give a row each, and so does a variant printed in parentheses
("žos (anžos) — unten") or with a letter in parentheses ("sǫn(d)zi" -> sǫndzi, sǫnzi). A plural
printed with its singular ("šarpi Pl. šǫrp", "spik — spitso̥", and the singular, plural pairs of
the plural lists, §§ 103-108: "vali, vǫli̯uri̯ — Thal, Bach") is left out: the meaning is the
singular's. Words in parentheses are left out of the gloss ("Baumblüte (Blume)" -> Baumblüte,
"Weg (griech.)" -> Weg), as are references to the texts ("St. I.") and remarks of more than four
words after a first meaning; a meaning that is itself a description ("eine Art langer Pfeife mit
fünf Löchern") is kept whole. latin_etymon is the Latin source where one is printed with the word
("la (illum)"; Weigand's syllable hyphens joined: "in-i-ra-tus" -> iniratus); origin labels
(griech., trk., blg., alb., slav.) are not Latin and are not kept. Left out: heads of more than
one word ("mi bukur — freue mich"), heads with a hyphen (clitic groups like "fost-au̯", and
Weigand's syllable divisions "kri-ét"), and capitalised heads (names). The three infinitives
Weigand himself prints with a "?" ("ire? — esse", "vę? — habere", "(uzǫri?) = audire") go to
the doubtful table.

    python3 parse_weigand-1892-glossar.py
"""
import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE / "readings").is_dir() else HERE.parents[2] / "data" / "sources" / "glossaries" / "ruq"
READINGS = ROOT / "readings" / "weigand-1892-glossar.tsv"
TARGET = ROOT / "weigand-1892-glossar.tsv"
DOUBTFUL = ROOT / "weigand-1892-glossar.doubtful.tsv"
POS = {"noun", "verb", "adj", "adv", "pron", "num", "prep", "conj", "other"}
ORIGIN_LABELS = {"griech", "griechisch", "gr", "trk", "türk", "türkisch", "blg", "bulg", "bulgarische", "alb",
                 "slav", "sl", "serb", "vgltrk", "ngr"}
ABBREVIATIONS = {"männl", "weibl"}
PLURAL_SECTIONS = {str(n) for n in range(103, 109)}   # the plural lists: "vali, vǫli̯uri̯" is singular, plural


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", (text or "").strip())


def forms(head: str, section: str = "") -> list[str]:
    """The single-word forms a printed head stands for. A plural printed with its singular
    ("šarpi Pl. šǫrp", the neuters "spik — spitso̥", the pairs of the plural lists) is left out:
    the meaning is the singular's. A variant in parentheses ("žos (anžos)") is a form of its own;
    a letter in parentheses ("sǫn(d)zi") gives the form with it and the form without it."""
    found = []
    head = re.split(r"\s+Pl\.\s+|\s+—\s+", nfc(head))[0]
    head = re.sub(r"^([^\s,()]+)\s+\(([^\s,()]+)\)$", r"\1, \2", head)
    parts = head.split(",")
    if section in PLURAL_SECTIONS:
        parts = parts[:1]
    for part in parts:
        part = part.strip(" .;:!?„“\"'")
        optional = re.fullmatch(r"([^\s()]*)\(([^\s()]+)\)([^\s()]*)", part)
        for form in ([optional[1] + optional[2] + optional[3], optional[1] + optional[3]] if optional else [part]):
            if not form or " " in form or "-" in form or "?" in form or form[0].isupper():
                continue
            letters = "".join(c for c in unicodedata.normalize("NFD", form) if not unicodedata.combining(c))
            if re.fullmatch(r"[^\W\d_]+", letters):
                found.append(unicodedata.normalize("NFC", form))
    return found


def gloss(german: str) -> str:
    """The German meanings, joined by ", "."""
    german = re.sub(r"\([^()]*\)", "", nfc(german))
    german = re.sub(r"\bSt\.\s*[IVX]+\.?", "", german)
    german = german.replace("„", "").replace("“", "").replace('"', "")
    pieces, first = [], ""
    for piece in re.split(r"[;,]|\s+oder\s+", german):
        piece = re.sub(r"\s+", " ", piece).strip(" .:!?")
        if piece.split(" ")[-1] in ABBREVIATIONS:                     # "Ferkel weibl."
            piece += "."
        piece = re.sub(r"\s*etc$", "", piece)
        piece = re.sub(r"^auch\s+", "", piece)                       # "Handgriff, Stiel, auch Feuerstahl"
        first = first or piece
        if piece and len(piece.split()) <= 4 and piece not in pieces:   # longer pieces are remarks
            pieces.append(piece)
    if not pieces and first:                                         # the meaning is a description:
        pieces.append(first)                                         # "eine Art langer Pfeife mit fünf Löchern"
    return ", ".join(pieces)


def latin(source: str) -> str:
    """The Latin source, if the source column holds one ("illum", "lat. ventum", "lat. corbla,
    corbula" -> corbla; syllable hyphens joined, "in-i-ra-tus" -> iniratus). Origin labels
    ("griech.", "türkisch", "blg. kaval", "sl.?") are not."""
    source = nfc(source).strip(" ()[];:")
    explicit = bool(re.match(r"lat\.?\s", source))
    word = re.sub(r"^lat\.?\s*", "", source).split(",")[0].strip(" ()")
    if not re.fullmatch(r"\*?[a-zāēīōūăĕĭŏŭ]+(-[a-zāēīōū]+)*", word):
        return ""
    if not explicit and (word.lower() in ORIGIN_LABELS or len(source.split()) > 1):
        return ""
    return word.replace("-", "")


def main() -> None:
    with READINGS.open(encoding="utf-8") as stream:
        entries = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    rows: dict[bool, list[tuple[str, ...]]] = {False: [], True: []}
    for entry in entries:
        head = entry["checked"] or entry["head"]
        meaning, source = gloss(entry["german"]), latin(entry["source"])
        if not meaning and not source:
            continue
        pos = entry["pos"] if entry["pos"] in POS else ""
        for form in forms(head, entry["section"]):
            rows[entry["unsure"] == "1" or entry["queried"] == "1"].append((form, meaning, "de" if meaning else "", pos, source))
    with_latin = any(row[4] for found in rows.values() for row in found)
    for path, found in ((TARGET, rows[False]), (DOUBTFUL, rows[True])):
        unique = list(dict.fromkeys(row if with_latin else row[:4] for row in found))
        with path.open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\", lineterminator="\n")
            writer.writerow(["headword", "gloss", "gloss_lang", "pos"] + (["latin_etymon"] if with_latin else []))
            writer.writerows(unique)
        print(f"{path.name}: {len(unique)} rows, {len({row[0] for row in unique})} headwords")


if __name__ == "__main__":
    main()
