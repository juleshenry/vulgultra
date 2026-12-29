#!/usr/bin/env python3
"""Ive 1886, L'antico dialetto di Veglia (Archivio glottologico italiano IX), § VIII b "Indice lessicale"
(pp. 165-186): Vegliote words with their Italian meanings.

    readings/ive-1886-veglia.tsv  ->  ive-1886-veglia.tsv, ive-1886-veglia.doubtful.tsv

The readings were made by eye from the page images (raw/ive_1886_antico_dialetto_di_veglia_jp2.zip,
scans 0052-0072), each column cut into three enlarged parts:
  1. a first reader per five or six pages wrote every entry: image, head (the headword and every variant
     printed before the first number, "a | b"), forms (inflected forms with their label: "pl. gniál"),
     gloss (the Italian meaning as printed), cfr (what follows "cfr."), unsure;
  2. a second reader, on another split of the pages, wrote the heads alone; the two agreed on 1,085 of
     1,196 entries (91%);
  3. a third reader was shown the two readings of each of the other 111 (in random order, as A and B)
     with the part and a larger cut of the column, and wrote what is printed;
  4. a fourth reader looked at every head on every page for a marked c only (the readers had typed
     Ive's c̋ as c̈, č or c), and six heads took the mark as printed; one missed accent (biéć) was fixed by hand.
`checked` holds the settled head where it differs from the first reading; `unsure` is 0 where two
readers agree or the third was sure of every mark. The old machine reading (Tesseract, pp. 168-186 only:
it missed the index's first three pages, a to c-) gave 266 rows and 663 doubtful ones.

Shape of an entry (first line indented, the rest flush left; ends with a full stop):

    acáid 6, 57, 62, aceto.
    agniál, pl. gniál, 9, 24, agnello.
    ciáirt ciárt siárt 6, 57, certo.
    chenúr kenúr (prtc. kenút) 1, 57, cenare.

Ive's signs are kept as printed: acute and grave accents, č ć š ž ġ ğ, and c̋ (c with a double acute,
his sign for the affricate of c̋ála "quando"; some readers typed it c̈, which is folded into c̋).

Rows: each variant of the head with each meaning: the gloss up to its first ";" (after it come cited
forms, examples and notes), split at commas, without brackets, labels, pointers ("v. ..."), cited
forms of other languages ("srb. ...", "vnt. ...") and meanings Ive doubts ("(?)"). Inflected forms
("pl. gniál") have no meaning of their own and are not written; nor are entries without a meaning.
A head the readers could not settle goes to the .doubtful.tsv file.
"""
import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
READINGS = HERE / "readings" / "ive-1886-veglia.tsv"
TARGET = HERE / "ive-1886-veglia.tsv"
DOUBTFUL = HERE / "ive-1886-veglia.doubtful.tsv"
HEADER = "headword\tgloss\tgloss_lang\tpos\n"
POS = {"sost": "noun", "agg": "adj", "avv": "adv", "prep": "prep", "congiunz": "conj", "cong": "conj",
       "pron": "pron", "num": "num", "interiez": "other"}   # Ive's labels in a meaning; "f.", "sng." are not parts of speech


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", (text or "").strip())


def letters(text: str) -> str:
    text = unicodedata.normalize("NFD", text).replace("c\u0308", "c\u030b").replace("C\u0308", "C\u030b")
    return nfc(text)


def spellings(head: str) -> list[str]:
    found = []
    for variant in letters(head).split("|"):
        variant = re.sub(r"\[[^\[\]]*\]", "", variant).strip(" .,;:")   # [ne]: letters the editor supplies
        if not variant or re.search(r"[\d?]|-(?:\s|$)|^-", variant) or not re.search(r"\w", variant):
            continue
        optional = re.fullmatch(r"(.*)\(([^()]+)\)(.*)", variant)
        for form in ([optional.group(1) + optional.group(3), optional.group(1) + optional.group(2) + optional.group(3)]
                     if optional else [variant]):
            form = re.sub(r"\s+", " ", form).strip()
            if form and form not in found:
                found.append(form)
    return found


CITED = re.compile(r"^(?:srb|serb|croat|slav|slov|vnt|ven|venez|it|ital|lat|friul|frl|trentino|rov|rovign|istr|"
                   r"dalm|triest|rum|mlat|v|s|cfr|vedi|cioè|ib|ibid|nl)\b\.?(?:\s|$)", re.IGNORECASE)


def meanings(gloss: str) -> list[str]:
    gloss = nfc(gloss).split(";")[0]
    gloss = re.sub(r"\[([^\[\]]*)\]", r"\1", gloss)                     # fila[no]: letters the editor supplies
    gloss = re.sub(r"\([^()]*\?[^()]*\)", " (?)", gloss)                 # keep the doubt, drop the rest
    gloss = re.sub(r"\((?![?]\))[^()]*\)", "", gloss)                    # (v. da cáuc, di qua), (Baum)
    found = []
    for piece in gloss.split(","):
        if re.fullmatch(r"\s*(?:[a-zA-Z]{1,5}\.\s*)+", piece):           # nl. (nome locale), n. l., sost. f.
            continue
        piece = re.sub(r"\s+(?:ecc|etc)\.?\s*$", "", piece.strip()).strip(" .:'‘’\"“”„")   # "santo ecc."
        if (not piece or "?" in piece or "." in piece or re.search(r"\d|=", piece) or CITED.match(piece)
                or len(piece.split()) > 4 or piece.startswith("-") or piece.endswith("-")):
            continue
        found.append(piece)
    return found


def part_of_speech(entry: dict) -> str:
    for word in re.findall(r"([a-zàèéìòù]+)\.", entry["gloss"].lower()):
        if word in POS:
            return POS[word]
    return ""


def main() -> None:
    with READINGS.open(encoding="utf-8") as stream:
        entries = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    rows: dict[bool, list[tuple[str, ...]]] = {False: [], True: []}
    for entry in entries:
        senses = meanings(entry["gloss"])
        pos = part_of_speech(entry)
        for form in spellings(entry["checked"] or entry["head"]):
            for gloss in senses:
                rows[entry["unsure"] == "1"].append((form, gloss, "it", pos))
    for path, found in ((TARGET, rows[False]), (DOUBTFUL, rows[True])):
        unique = list(dict.fromkeys(found))
        with path.open("w", encoding="utf-8") as out:
            out.write(HEADER)
            for row in unique:
                out.write("\t".join(row) + "\n")
        print(f"{path.relative_to(HERE.parent)}: {len(unique)} rows, {len({row[0] for row in unique})} headwords")


if __name__ == "__main__":
    main()
