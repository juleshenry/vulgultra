#!/usr/bin/env python3
"""A. Glavina, "Vocabular istriano-român", in *Calindaru lu Rumeri din Istrie* (1905), pp. 68–78
(Istro-Romanian -> Romanian), from readings of the page images:

    raw/glavina_1905_vocabular/glavina_1905_vocabular.pdf    the scan (no text layer),
        https://www.istrianet.org/istria/illustri/glavina/works/1905_calindaru/068-vocabular.pdf;
        the list is on PDF pages 3–11 (printed pp. 70–78), two columns a page
    readings/glavina-1905-vocabular.tsv    every entry read by eye from the scan (each column cut in two
        and enlarged 2.4x, and again in three and enlarged 3x): printed page, column, head, the forms
        printed between the head and the part of speech, the part of speech as printed, the Romanian
        meaning as printed, unsure, checked. Every head was read twice, from the two cuttings, by two
        readers; where they differed a third look at the print settled it. Column `checked` is the
        settled head where it differs from the first reading; unsure is 1 where the print could not
        settle it.

->  glavina-1905-vocabular.tsv            headword  gloss  gloss_lang  pos
    glavina-1905-vocabular.doubtful.tsv   the same for the unsure heads

An entry is printed "head[ — other forms], pos., meaning[, meaning][; meaning]":
    adoresc — adoreaĭ — adoreait, v., ador.
    bolăn, f. bolnea, aj., bolnav
    bandea, s., parte, lature; laobandea, adv., laoparte    (the sub-entry is read as its own entry)
The head (a verb's first person present, a noun's article form) is the headword; the other forms are not
written out. A row per Romanian meaning: the meaning is split at "," and ";", and a parenthesis in it
("lupt (mă)", "a cidcîdăcĭ (găina)") is dropped. What the meaning says of the forms is not a meaning and
is dropped: "fem. jalostnea", "plur. mușalĭț", "saŭ mund", the forms printed after the head where the
part of speech is missing ("obresc — obrì — obrit, a rade"), all that follows "; fem." ("ie, pr. per.,
el; fem. ia, ea pl. ĭelĭ, ĭale" gives el), and a phrase of the head with its own meaning ("rano, adv.,
de timpuriu; rano damareața, disde dimineață" gives de timpuriu). A long description stops at its first
sentence ("munt, saŭ mund, mult. Azĭ e uzitat ..." gives mult). Left out: cross-references ("cmoce vezĭ
acmoce", "vea — vut... prescurtate din aveà avut"), proper names (n. p.) and phrases ("tot ceale").
Glavina's letters are kept: ạ (his stressed a), ĭ, lĭ and nĭ (palatal l and n, printed with an italic l
or n), and the grave of the infinitives (ciudì, cliemà).

    python3 parse_glavina-1905-vocabular.py
"""
import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
READINGS = HERE / "readings" / "glavina-1905-vocabular.tsv"
TARGET = HERE / "glavina-1905-vocabular.tsv"
DOUBTFUL = HERE / "glavina-1905-vocabular.doubtful.tsv"
HEADER = ("headword", "gloss", "gloss_lang", "pos")
POS = (("s", "noun"), ("sub", "noun"), ("v", "verb"), ("auxiliar", "verb"), ("aj", "adj"), ("adj", "adj"),
       ("aject", "adj"), ("ad", "adv"), ("adv", "adv"), ("conj", "conj"), ("pr", "pron"), ("pron", "pron"),
       ("posesiv", "pron"), ("prep", "prep"), ("num", "num"), ("partic", "other"), ("interj", "other"))
CEDILLA = str.maketrans({"ş": "ș", "Ş": "Ș", "ţ": "ț", "Ţ": "Ț"})
NOT_A_MEANING = re.compile(r"(?:vezĭ|vezi|v\.|format|formă|dim\.|pl\.|plur\.|f\.|fem\.|cf\.)(?:\s|$)|—|saŭ\s|prescurtat")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", (text or "").strip()).translate(CEDILLA)


def part_of_speech(printed: str) -> str:
    first = re.match(r"[a-zăâî]+", printed.strip().lower())
    return next((name for mark, name in POS if first and first.group(0) == mark), "") if first else ""


def meanings(head: str, text: str) -> list[str]:
    text = nfc(text)
    text = re.sub(r"\blatin \S+ \(([^()]*)\)", r"\1", text)          # "latin nonnus (naș)": the meaning is naș
    text = re.split(r"\.\s+(?=[A-ZĂÂÎȘȚ])", text)[0]                     # a description: its first sentence
    text = re.split(r";\s*(?:fem|pl|plur)\.", text)[0]                     # "el; fem. ia, ea pl. ĭelĭ": el
    text = re.sub(r"\([^()]*\)", "", text)
    found = []
    for sense in text.split(";"):
        pieces = [" ".join(piece.split()).strip(" .:?") for piece in sense.split(",")]
        if pieces and pieces[0].split(" ")[0] == head:                     # "rano damareața, disde dimineață"
            continue
        for piece in pieces:
            if piece and re.search(r"[^\W\d_]{2}", piece) and not NOT_A_MEANING.match(piece):
                found += [part.strip(" .") for part in re.split(r" — |\. ", piece)]   # "săŭ — sa"; "sulf. pucioasă"
    return found


def main() -> None:
    with READINGS.open(encoding="utf-8") as stream:
        entries = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    rows: dict[bool, list[tuple[str, ...]]] = {False: [], True: []}
    for entry in entries:
        head = nfc(entry["checked"] or entry["head"]).strip(" ,.;")
        printed = nfc(entry["pos"])
        if not head or " " in head or printed.startswith("n. p") or re.match(r"vez[ĭi]\b", nfc(entry["romanian"])):
            continue
        for gloss in meanings(head, entry["romanian"]):
            rows[entry["unsure"] == "1"].append((head, gloss, "ro", part_of_speech(printed)))
    for path, found in ((TARGET, rows[False]), (DOUBTFUL, rows[True])):
        unique = list(dict.fromkeys(found))
        with path.open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None, escapechar=None)
            writer.writerow(HEADER)
            writer.writerows(unique)
        print(f"{path.name}: {len(unique)} rows, {len({row[0] for row in unique})} headwords")


if __name__ == "__main__":
    main()
