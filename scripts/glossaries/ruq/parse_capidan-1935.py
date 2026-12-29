#!/usr/bin/env python3
"""Th. Capidan, *Meglenoromânii* III, *Dicționar meglenoromân* (Academia Română, 1935), from readings
of the page images:

    raw/capidan_1935_scan/capidan_1935_jp2.zip   archive.org capidan-theodor-dictionar-meglenoroman-scan_202508,
        the "_jp2.zip" (338 page images, 300 dpi; image NNNN is PDF page NNNN+1)
    readings/capidan-1935.tsv   every entry read by eye from those images, one line each: image (scan
        number), col (L/R), top (top of the entry's first line, in image pixels), hom (homograph number),
        head (first reading), second (the second reading, where it differs), checked (the settled head,
        where it differs from the first reading), unsure, label as printed, romanian (the meaning as
        printed), latin (the word after "Din lat.").

How the readings were made. The entries were found with the Tesseract hOCR boxes
(raw/capidan_1935_tesseract-latin_hocr/): an entry starts where a line carries the first-line indent.
Every head was read twice, by two readers on differently made sheets: the entry's opening lines and its
"Din lat." line at 1.5x (first reading: head, label, meaning, Latin), and the head alone at 2x,
binarised (second reading). Where the two differed, or both were unsure, a third reader looked at the
head at 3x with both readings in front of them and settled it. The same third look went over every head
spelt with a plain l, because the first two readers had not been told about Capidan's ł. Meanings that
ran off the first reader's cut were read again from the entry's first six lines. `unsure` is 1 where
the third look could not settle a letter or mark.

->  capidan-1935.tsv            headword  gloss  gloss_lang  pos  latin_etymon
    capidan-1935.doubtful.tsv   the same, for heads the third look could not settle

The printed entry:

    ²Ạmbár a. Hambar. Ambar dă la buric (are inimă largă) 951. — Din tc. hambar, (arom. hămbare).

an optional homograph number, the head in bold with its stress marked, the gender or part of speech
(m. f. a. = ambigen, vb. I-IV, adj. ...), the Romanian meaning up to the first full stop, examples
with their text references, derivatives in square brackets, and after a dash the source ("Din lat.",
"Din bg.", "Din tc."). An entry that only says "v. x" sends the reader elsewhere and gives no row.

One row per entry with a meaning: the head in lower case with Capidan's letters kept (NFC): ạ (a with
a dot below; under a bold capital it prints as a small comma), ǫ and ę (hook below), i̯ and u̯ (arc
below), ł (l with a bar across the stem, Capidan's velar l: cał, stămbół), l' (l with a raised stroke
after it, the palatal l), š ž ğ, ń, ș (s with comma or cedilla below), the stress accents (acute, and
grave on some final vowels). The gloss is the meaning as printed, several equivalents separated by ", ".
A head printed with letters in brackets ("Virín(i)") gives both spellings. The Latin source is the word
after "Din lat." as printed, lower case, with Capidan's * and quantity marks; letters he restores in
square brackets are spelt out ("mut[ŭ]lus" -> mutŭlus).

    python3 parse_capidan-1935.py
"""
import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
READINGS = HERE / "readings" / "capidan-1935.tsv"
TARGET = HERE / "capidan-1935.tsv"
DOUBTFUL = HERE / "capidan-1935.doubtful.tsv"
HEADER = ("headword", "gloss", "gloss_lang", "pos", "latin_etymon")
POS = ((r"\bvb\b", "verb"), (r"\badj\b", "adj"), (r"\badv\b", "adv"), (r"\bprep\b", "prep"), (r"\bconj\b", "conj"),
       (r"\bnum\b", "num"), (r"\bpr(?:on)?\.", "pron"), (r"\b(?:interj|art|part|pref)\b", "other"),
       (r"^(?:[mfan]|s|subst|pl|plur)\.", "noun"))
LETTERS = str.maketrans({"ş": "ș", "Ş": "Ș", "ţ": "ț", "Ţ": "Ț", "’": "'", "ʼ": "'", "′": "'"})
WORD = r"(?:[^\W\d_]|[\u0300-\u036f])+"
LATIN = re.compile(rf"\*?{WORD}(?:-{WORD})*")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", (text or "").strip().translate(LETTERS))


def lower_first(form: str) -> str:
    return nfc(form[:1].lower() + form[1:])


def spellings(head: str) -> list[str]:
    head = nfc(head).strip(" .,;:")
    optional = re.fullmatch(r"([^()]*)\(([^()]+)\)([^()]*)", head)
    found = [optional.group(1) + optional.group(3), optional.group(1) + optional.group(2) + optional.group(3)] if optional else [head]
    return [lower_first(form) for form in found if form]


def pos(label: str) -> str:
    label = re.sub(r"^\(([^)]*)\)\s*", lambda m: "" if m.end() < len(nfc(label)) else m.group(1), nfc(label).lower())
    return next((name for pattern, name in POS if re.search(pattern, label)), "")


def gloss(text: str) -> str:
    text = nfc(text)
    if text.endswith("…"):                # the meaning ran on past what was read: keep only whole words
        text = text[:-1]
        if text[-1:].isalpha():
            text = text.rsplit(None, 1)[0] if " " in text else ""
    text = re.split(r",?\s+(?:cf|Cf|v)\.\s|\s+Com\.|\s+ALR\b", text)[0]
    text = re.sub(r"\s+", " ", text).strip(" .,;:")
    if re.match(r"(?i)acela(?:ș|și|şi) cu\b", text):    # "the same as x": a pointer, not a meaning
        return ""
    return "" if text in ("", "-", "?") else text


def latin(text: str) -> str:
    text = nfc(text).split(",")[0].strip(" .").replace("[", "").replace("]", "")
    return text.lower() if LATIN.fullmatch(text) else ""


def main() -> None:
    with READINGS.open(encoding="utf-8") as stream:
        entries = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    rows: dict[bool, list[tuple[str, ...]]] = {False: [], True: []}
    pointers = 0
    for entry in entries:
        meaning = gloss(entry["romanian"])
        if not meaning:
            pointers += 1                 # a pointer ("v. x"), a brace, or no meaning printed
            continue
        head = entry["checked"] or entry["head"]
        doubtful = entry["unsure"] == "1" or "?" in head or "…" in head
        forms = [lower_first(head)] if doubtful else spellings(head)
        for form in forms:
            rows[doubtful].append((form, meaning, "ro", pos(entry["label"]), latin(entry["latin"])))
    print(f"{len(entries)} entries read, {pointers} without a meaning of their own")
    for path, found in ((TARGET, rows[False]), (DOUBTFUL, rows[True])):
        unique = list(dict.fromkeys(found))
        with path.open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None, escapechar=None,
                                lineterminator="\n")
            writer.writerow(HEADER)
            writer.writerows(tuple(field.replace("\t", " ") for field in row) for row in unique)
        print(f"{path.name}: {len(unique)} rows, {len({row[0] for row in unique})} headwords, "
              f"{sum(1 for row in unique if row[4])} with a Latin source")


if __name__ == "__main__":
    main()
