#!/usr/bin/env python3
"""A. Byhan, "Istrorumänisches Glossar", *6. Jahresbericht des Instituts für rumänische Sprache zu
Leipzig* (1899), pp. 182–398 (Istro-Romanian -> German), from readings of the page images:

    raw/byhan_1899_glossar/byhan_1899_istrorumaenisches_glossar.pdf   the Google Books scan,
        https://www.istro-romanian.com/literature/documents/1897_byhan_glossar.pdf (PDF pages 11–227)
    readings/byhan-1899-glossar.tsv   every entry read by eye from the page images (300 dpi, each page
        cut in three and enlarged): page, head, forms, German meaning, Latin source, pointer,
        Megleno-Romanian and Aromanian forms the entry cites, unsure. Every head was read twice, by
        two readers; where they differed a third looked at the print, and the heads first read as
        unsure, those with ž or ẑ and those with é or ó (is there a hook?) were looked at again.
        Column `checked` is the settled head where it differs from the first reading; unsure is 0
        where two readers agree, or a third settled the head.

->  byhan-1899-glossar.tsv            headword  gloss  gloss_lang  pos  latin_etymon
    byhan-1899-glossar.doubtful.tsv   the same, for heads still unsure after the second reading
    ../ruq/byhan-1899-cognates.tsv    the Megleno-Romanian forms Byhan cites ("mgl. 36 durmiri", after
                                      Weigand's Vlacho-Meglen), with the entry's Latin source
    ../rup/byhan-1899-cognates.tsv    the Aromanian forms he cites ("ar. dormu"), the same way

The OCR could not be used for the heads: it has none of Byhan's letters (ę ǫ with a hook below, ŝ ẑ
with a circumflex, i̯ with an arc below, the accents). The heads keep his spelling as printed; ŝ and
ẑ are his signs for a sound he could not tell from s/š and z/ž ("Ebenso habe ich s, š und ŝ nicht
getrennt", p. 179).

An entry gives one row per German meaning ("nach, hinter" -> two rows), with the Latin source when
the entry names one ("Vom lat. dormīre" -> dormīre). An entry with a Latin source and no German
meaning gives one row with an empty gloss: the source alone says what the word is. A pointer
("dúpǫl s. dublu") takes the meanings and source of the entry it points to. A meaning Byhan prints in
Italian goes out as Italian (gloss_lang it). A head in "-u" ("zet-u", the form with the article) goes
out without it; "šu(l)máïstǫr" goes out as both spellings. Left out: capitalised heads (names of
places and people), and heads of more than one word.

The cognate tables take only forms whose entry names a Latin source, and give them no gloss: Byhan
cites them for their form; their meaning may differ from the Istro-Romanian word's.

    python3 parse_byhan-1899-glossar.py
"""
import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
READINGS = HERE / "readings" / "byhan-1899-glossar.tsv"
TARGET = HERE / "byhan-1899-glossar.tsv"
DOUBTFUL = HERE / "byhan-1899-glossar.doubtful.tsv"
COGNATES = {"mgl": HERE.parent / "ruq" / "byhan-1899-cognates.tsv", "ar": HERE.parent / "rup" / "byhan-1899-cognates.tsv"}
HEADER = "headword\tgloss\tgloss_lang\tpos\tlatin_etymon\n"


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text.strip())


def bare(head: str) -> str:
    """A head without its stress accents, to find the entry a pointer names."""
    return unicodedata.normalize("NFC", unicodedata.normalize("NFD", head).replace("\u0301", "")).lower()


def spellings(head: str) -> list[str]:
    """The forms a printed head stands for."""
    head = nfc(head).split(",")[0].strip(" .:")
    head = re.sub(r"-u?$", "", head)                     # "zet-u", "áer-"
    if not head or " " in head or "?" in head or head[0].isupper() or not re.search(r"\w", head):
        return []
    optional = re.fullmatch(r"(.*)\(([^()]+)\)(.*)", head)
    if optional:
        return [optional.group(1) + optional.group(3), optional.group(1) + optional.group(2) + optional.group(3)]
    return [head]


def meanings(german: str) -> list[tuple[str, str]]:
    """(meaning, language) pieces of the german column."""
    german = nfc(german)
    language = "de"
    if german.startswith("it:"):
        german, language = german[3:].strip(), "it"
    german = re.sub(r"\([^()]*\)", "", german)
    found = []
    for piece in re.split(r"[;,]|\s—\s", german):
        piece = piece.strip(" .:!?")
        if piece and len(piece.split()) <= 4 and not piece.startswith("-") and not piece.endswith("-"):   # "-e"; "Melk-"
            found.append((piece, "ro" if re.search(r"[ăâîșşțţ]", piece) and language == "de" else language))
    return found


def latin(source: str) -> str:
    """The Latin source, one word or a short phrase ("*adaquare", "de post")."""
    source = re.sub(r"[()\[\]]", "", nfc(source).split(",")[0]).strip(" .;:")   # "do(r)sum" -> dorsum
    return source if source and len(source.split()) <= 3 and not re.search(r"\d", source) else ""


ABBREVIATIONS = {"id", "ib", "mr", "dr", "cf", "vgl", "ebd"}


def cognate_like(form: str) -> bool:
    """A cited form: one word, letters only, with a vowel ("ts", "s", "z" are clitics too short to
    stand for a word), not an abbreviation ("id." = idem, "mr." = Aromanian)."""
    return (bool(form) and " " not in form and not form.startswith("-") and form.lower() not in ABBREVIATIONS
            and bool(re.fullmatch(r"[^\W\d_][^\W\d_'ʼ̯-]*", form))
            and bool(re.search(r"[aeiouăâîåęǫəyáéíóúàèìòùĭŭ]", form, re.IGNORECASE)))


def main() -> None:
    with READINGS.open(encoding="utf-8") as stream:
        entries = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    by_head: dict[str, list[dict]] = {}
    for entry in entries:
        by_head.setdefault(bare(entry["checked"] or entry["head"]), []).append(entry)
    rows: dict[bool, list[tuple[str, ...]]] = {False: [], True: []}
    cognates: dict[str, list[tuple[str, ...]]] = {"mgl": [], "ar": []}
    for entry in entries:
        head = entry["checked"] or entry["head"]
        doubtful = entry["unsure"] == "1"
        senses, source = meanings(entry["german"]), latin(entry["latin"])
        if entry["see"] and not senses and not source:
            for target in by_head.get(bare(entry["see"]), []):
                senses += meanings(target["german"])
                source = source or latin(target["latin"])
        for form in spellings(head):
            for gloss, language in senses or ([("", "")] if source else []):
                rows[doubtful].append((form, gloss, language, "", source))
        if source:
            for lect in cognates:
                for form in re.split(r",\s*", nfc(entry[lect])):
                    form = form.strip(" .;:")
                    if cognate_like(form):
                        cognates[lect].append((form, "", "", "", source))
    for path, found in ((TARGET, rows[False]), (DOUBTFUL, rows[True]), *((COGNATES[lect], cognates[lect]) for lect in cognates)):
        unique = list(dict.fromkeys(found))
        with path.open("w", encoding="utf-8") as out:
            out.write(HEADER)
            for row in unique:
                out.write("\t".join(row) + "\n")
        print(f"{path.relative_to(HERE.parent)}: {len(unique)} rows, {len({row[0] for row in unique})} headwords")


if __name__ == "__main__":
    main()
