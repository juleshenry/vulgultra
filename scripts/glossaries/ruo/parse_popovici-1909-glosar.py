#!/usr/bin/env python3
"""I. Popovici, *Dialectele romîne din Istria* II (texte și glosar), Halle 1909: the glossary,
printed pp. 87–168 (Istro-Romanian -> Romanian and German), from readings of the page images:

    raw/popovici_1909/partea_1_jp2.zip   archive.org josif-popovici-dialectele-romane-in-istria-partea-1-1909,
        "partea 1 - 1909" (it holds part II, texts and glossary); the glossary is on scans 0114–0195
    readings/popovici-1909-glosar.tsv    every entry read by eye from the scans (each column cut in two
        and enlarged): image, head, forms, Romanian meaning, German meaning, the source in brackets,
        Megleno-Romanian (megl.) and Aromanian (mr.) forms, pointer, unsure, checked. Every head was
        read twice, by two readers; where they differed a third looked at the print. Column
        `checked` is the settled head where it differs from the first reading; unsure is 0 where two
        of the readers agree or the third was sure.

->  popovici-1909-glosar.tsv             headword  gloss  gloss_lang  pos  latin_etymon
    popovici-1909-glosar.doubtful.tsv    the same for heads the readers could not be sure of
    ../ruq/popovici-1909-cognates.tsv    the Megleno-Romanian forms Popovici cites, with the entry's Latin source
    ../rup/popovici-1909-cognates.tsv    the Aromanian forms (mr.), the same way

An entry gives a row per Romanian meaning and per German one ("parte, regiune, țărm, mal", g. "Gegend,
Ufer" -> six rows); a meaning of more than four words is a definition or phrase and is left out. The
source in brackets is Latin when it carries no language label ("Adcaptiāre", "Ecce-modo", "Cŭm"); a
labelled one ("croat. kraj", "it. credito") is a loan's source and is not kept. Popovici capitalises
every head; it goes out in lower case. "(A)cață" goes out as both acață and cață. The article Popovici
prints on some heads ("Hleb-u", "Hlapę́ț-u") is left off. His a with a ring (Å, å: "Åb", "Hlåd") is read
by eye and by OCR alike as â; his spelling has no â (he writes "romîne"), so â in a head or form is
written å, as the other Istro-Romanian tables do. His glide, i with a hook below (į: "Hîrtęį"), is
written i̯ as in those tables. In the italic heads his š and ž sounds carry a circumflex (Ŝ, Ẑ: "Caŝtigu",
"Ẑbulę"), the hacek being kept for the Slavic words he cites ("croat. žetelica"); readers took the small
mark for a hacek, so š and ž in a head go out as ŝ and ẑ, as in Byhan's table.

The cognate tables take only forms whose entry names a Latin source, with no gloss: they are cited
for their form.

    python3 parse_popovici-1909-glosar.py
"""
import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
READINGS = HERE / "readings" / "popovici-1909-glosar.tsv"
TARGET = HERE / "popovici-1909-glosar.tsv"
DOUBTFUL = HERE / "popovici-1909-glosar.doubtful.tsv"
COGNATES = {"mgl": HERE.parent / "ruq" / "popovici-1909-cognates.tsv", "ar": HERE.parent / "rup" / "popovici-1909-cognates.tsv"}
HEADER = "headword\tgloss\tgloss_lang\tpos\tlatin_etymon\n"
LABEL = re.compile(r"^(?:[a-zăâîșțA-Z][\wăâîșț]{0,7}\.\s*,?\s*)+")   # "croat. ", "ven., it. ", "slav. "


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", (text or "").strip())


LETTERS = str.maketrans({"â": "å", "Â": "Å", "į": "i̯", "Į": "I̯", "ş": "ș", "Ş": "Ș", "ţ": "ț", "Ţ": "Ț",
                         "š": "ŝ", "Š": "Ŝ", "ž": "ẑ", "Ž": "Ẑ", "ż": "ẑ", "Ż": "Ẑ"})


def spellings(head: str) -> list[str]:
    head = nfc(nfc(head).translate(LETTERS)).split(",")[0].strip(" .:;")
    head = re.sub(r"-(?:u|ul|lu|le)$", "", head)
    if not head or " " in head or "?" in head or not re.search(r"\w", head):
        return []
    optional = re.fullmatch(r"(.*)\(([^()]+)\)(.*)", head)
    found = [optional.group(1) + optional.group(3), optional.group(1) + optional.group(2) + optional.group(3)] if optional else [head]
    return [form[:1].lower() + form[1:] for form in found if form]


def meanings(text: str, language: str) -> list[tuple[str, str]]:
    text = nfc(text)
    if text.startswith("it:"):
        text, language = text[3:].strip(), "it"
    text = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", "", text)
    found = []
    for piece in re.split(r"[;,]", text):
        piece = re.sub(r"^g\.\s*", "", piece.strip(" .:!?"))
        piece = re.split(r"\s+(?:cf|cfr|vgl)\.?\s", piece)[0].strip(" .:!?")
        if piece and len(piece.split()) <= 4 and meaning_like(piece, language):
            found.append((piece, language))
    return found


CITATION = re.compile(r"[\d~|=<>\u0400-\u04ff]|Călindaru|Texte\b|Romania\b|Bartoli|Glavina|Schei|Cod\.")
NOT_A_MEANING = re.compile(  # a cited form, a variant ("și inke"), a grammar note or a pointer, not a meaning
    r"(?:și|în|vezi|de la|deriv|dim|pl|plur|sg|adj|adv|cf|cfr|v|s|vr|vrom|rom|dr|mr|mgl|megl|ban|ven|vegl|it|ital|"
    r"span|slov|slav|croat|lat|germ|furl|ir|und|etim|M)\b\.?(?:\s|$)")


def meaning_like(piece: str, language: str) -> bool:
    """A meaning in this glossary never cites a page, a form or a label; a Romanian one has no period."""
    if CITATION.search(piece) or NOT_A_MEANING.match(piece) or piece.startswith("-") or piece.endswith("-"):   # "-e": an ending; "Melk-": half a word
        return False
    return language != "ro" or "." not in piece


def latin(source: str) -> str:
    source = nfc(source)
    if not source or LABEL.match(source) or re.match(r"[a-zăâîșț]", source):
        return ""
    first = re.split(r"[,;<>+]|\|\||\s—\s|\s(?:și|sau|după|pentru|cf\.|vezi|vezĭ)(?:\s|$)", source)[0].strip(" .")
    first = re.sub(r"[()\[\]]", "", first)   # optional letters spelt out: "oc(u)lus" -> oculus
    if not first or len(first.split()) > 3 or re.search(r"\d|[\u0370-\u03ff\u0400-\u04ff]", first):
        return ""   # a Slavic or Greek source is not a Latin one
    first = first.lower()
    return first if re.fullmatch(r"[*a-zāēīōūȳăĕĭŏŭ' -]+", first) and first != "pușcariu" else ""   # Latin letters only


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
    rows: dict[bool, list[tuple[str, ...]]] = {False: [], True: []}
    cognates: dict[str, list[tuple[str, ...]]] = {"mgl": [], "ar": []}
    for entry in entries:
        source = latin(entry["source"])
        senses = meanings(entry["romanian"], "ro") + meanings(entry["german"], "de")
        for form in spellings(entry["checked"] or entry["head"]):
            for gloss, language in senses or ([("", "")] if source else []):
                rows[entry["unsure"] == "1"].append((form, gloss, language, "", source))
        if source:
            for lect in cognates:
                for form in re.split(r",\s*|\s+și\s+", nfc(entry[lect])):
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
