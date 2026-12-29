#!/usr/bin/env python3
"""I. Maiorescu, *Itinerar în Istria și vocabular istriano-român* (2nd ed., Iași 1900), the
"Vocabular istriano-român", from readings of the page images:

    raw/maiorescu_1900_itinerar-in-istria.pdf   archive.org ioan-maiorescu-itinerar-in-istria-1900 (pinned
        in sources.toml); the vocabulary is on PDF pages 105–142, printed pp. 91–128. This copy stops
        there, in the middle of "vineri" (the rest of v- and z- are not in the scan: PDF 143–146 are
        blank leaves and the cover). The PDF's page images are 400 dpi black and white (CCITT masks).
    readings/maiorescu-1900.tsv   every entry read by eye: page and column (pNNNN + L/R), head,
        cohead (further heads printed in the head place, joined by "și"/"sau" or a brace, " | "
        between them), forms (the italic forms after the head), romanian (the Daco-Romanian
        equivalent Maiorescu gives, as printed), german (what the closing italic brackets hold),
        pos, see (the head a pointer entry sends to), unsure, reading_a, reading_b, note.

How it was read. Each page was rendered with PyMuPDF at the masks' own resolution and cut into
columns. Two readers went through every column independently, one over halves at the native size,
the other over thirds enlarged 1.5 times. Both found the same 1,370 entries and agreed letter for
letter on 1,354 heads. The 15 heads they read differently and the 26 that either marked unsure had a
third look, on crops cut from archive.org's greyscale page images (the `_jp2.zip` of the same scan,
same geometry) and enlarged 3–12 times. At this resolution the italic e and c print alike (the e's eye
is a hairline); where the eye does not show, the entry's own forms and Romanian, its place in the
alphabet, or another collector's form (Byhan's) decides, and the note says which. Columns `head`
and `cohead` hold the settled reading; `reading_a` and `reading_b` keep the first and second readers'
heads ("head | cohead") where they differ from it. A head still unsure after the third look has
unsure 1 and goes to the .doubtful table. The meanings: where the readers differ in a letter the
page settled it; where one took more of the Romanian than the other, both are kept, less any piece
that holds a shorter one ("ori ce dop" beside "dop").

->  maiorescu-1900.tsv            headword  gloss  gloss_lang  pos
    maiorescu-1900.doubtful.tsv   the same, for heads not settled

One row per meaning: each Romanian equivalent (gloss_lang ro) and each German one (de) of the entry
("prind, inhaț" ... "(greife)" -> three rows). German grammar labels in the brackets ("weibl.",
"Adj.", "Ztw." = Zeitwort) are not meanings: they are dropped, and give the pos where the readers
left it empty; the letters of a split meaning ("a) Thal, b) schnell") are dropped. A cohead gets the
same rows as its head. A pointer ("uvă, v. uve") with no meaning of its own takes those of the entry
it points to, when one entry has that head; a head with no meaning at all is kept with an empty gloss. Heads go out as printed but
for a capital that only starts a letter's section ("Ud", "Vacă"), which is put down. Left out, as in
the Byhan and Popovici tables: heads of more than one word ("a meu", "de jos", "cărbure foșil"; they
stay in the readings) and the letter headings ("E, v. și ie.").

Maiorescu writes Istro-Romanian in a spelling made to look like Romanian (ă â î ê, ș ț, accents on
some final vowels: "acià", "a acățà"); later collectors (Byhan, Popovici, Pușcariu) spell otherwise.
The heads keep his letters.

    python3 parse_maiorescu-1900.py
"""
import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
READINGS = HERE / "readings" / "maiorescu-1900.tsv"
TARGET = HERE / "maiorescu-1900.tsv"
DOUBTFUL = HERE / "maiorescu-1900.doubtful.tsv"
HEADER = ("headword", "gloss", "gloss_lang", "pos")
POS = {"noun", "verb", "adj", "adv", "pron", "num", "prep", "conj", "other"}
# German grammar labels Maiorescu puts in the brackets beside a meaning, and the pos they give
LABELS = {"weibl": "", "männl": "", "mascul": "", "fem": "", "masc": "", "plur": "", "pl": "", "sing": "",
          "adj": "adj", "adject": "adj", "adv": "adv", "ztw": "verb", "zeitw": "verb", "hülfsztw": "verb",
          "hilfsztw": "verb", "subst": "noun", "pron": "pron", "präp": "prep", "präposit": "prep",
          "conj": "conj", "interj": "other", "artikel": "other"}


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", (text or "").strip())


def fold(text: str) -> str:
    text = unicodedata.normalize("NFD", nfc(text).lower())
    return "".join(c for c in text if not unicodedata.combining(c))


FOLDED = {fold(label): pos for label, pos in LABELS.items()}   # the labels as fold() leaves them ("prap")


def key(head: str) -> str:
    """A head for finding a pointer's target: folded, letters only ("de la" = "dela", "aida!" = "aida")."""
    return re.sub(r"\W", "", fold(head))


def head_form(head: str, starts_letter: bool = True) -> str:
    """The head as printed, but for the capital of the first head under a letter ("Ud", "Vacă");
    a capital inside a letter's run is a name and stays ("Beneți")."""
    head = nfc(head).strip(" .,;:")
    if starts_letter and len(head) > 1 and head[0].isupper() and head[1:] == head[1:].lower():
        head = head[0].lower() + head[1:]
    return head


def letter_heading(head: str) -> bool:
    """A letter's heading ("E, v. și ie.", "Ḑ, vezi Z."): a lone capital."""
    head = nfc(head).strip(" .,;:")
    return len(head) == 1 and head.isupper()


def pieces(text: str) -> list[str]:
    """A meaning cut at its commas and semicolons, with the letters and numbers of a split meaning
    ("a) Thal, b) schnell", "1) Weibl. Artikel: die") and bracketed remarks taken off."""
    text = re.sub(r"\[[^\[\]]*\]|\([^()]*\)", " ", nfc(text))
    out = []
    for piece in re.split(r"[;,]|\s+(?=(?:[a-h]|\d)\)\s)", text):   # also before an unpunctuated "b)"
        piece = re.sub(r"^\s*(?:[a-h]|\d)\)\s*", "", piece.strip())
        piece = re.sub(r"\s+", " ", piece).strip(" .:!?=")
        if piece:
            out.append(piece)
    return out


def german(text: str) -> tuple[list[str], str]:
    """The German meanings, and the pos a grammar label among them gives."""
    meanings, pos = [], ""
    for piece in pieces(text):
        label = re.match(r"^[\wäöü-]+\.?(?: [\wäöü-]+\.?)?\s*:\s*(.+)$", piece)   # "Weibl. Artikel: die" -> "die"
        if label:
            piece = label.group(1)
        words = piece.split()
        if len(words) > 1 and fold(words[-1]).rstrip(".") in FOLDED:   # "weiss Adj.", "tränke Ztw."
            pos = pos or FOLDED[fold(words[-1]).rstrip(".")]
            piece = " ".join(words[:-1])
        bare = fold(piece).rstrip(".")
        if bare in FOLDED or re.fullmatch(r"(?:weibl|mannl|mascul|fem|pron)\.?(?: \w+\.?)*", bare):
            pos = pos or FOLDED.get(bare, "")
            continue
        if piece:
            meanings.append(piece)
    return meanings, pos


def romanian(text: str) -> list[str]:
    return [piece for piece in pieces(text) if len(piece.split()) <= 5]


def heads_of(entry: dict, starts_letter: bool = True) -> list[str]:
    return [head_form(head, starts_letter) for head in [entry["head"], *entry["cohead"].split("|")] if head.strip()]


def main() -> None:
    with READINGS.open(encoding="utf-8") as stream:
        entries = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    senses: dict[int, list[tuple[str, str]]] = {}
    poses: dict[int, str] = {}
    by_head: dict[str, set[int]] = {}
    for number, entry in enumerate(entries):
        de, label_pos = german(entry["german"])
        senses[number] = [(gloss, "ro") for gloss in romanian(entry["romanian"])] + [(gloss, "de") for gloss in de]
        poses[number] = entry["pos"] if entry["pos"] in POS else label_pos
        for head in heads_of(entry):
            if senses[number]:
                by_head.setdefault(key(head), set()).add(number)
    rows: dict[bool, list[tuple[str, ...]]] = {False: [], True: []}
    previous = ""
    for number, entry in enumerate(entries):
        head = nfc(entry["head"])
        starts_letter = not previous or letter_heading(previous) or fold(head)[:1] != fold(previous)[:1]
        previous = head
        if letter_heading(head):
            continue
        found, pos = senses[number], poses[number]
        if not found and entry["see"]:
            targets = by_head.get(key(re.split(r"[,;]", entry["see"])[0]), set())
            if len(targets) == 1:   # a pointer to one of two homographs ("aida!", "aida") is left alone
                target = next(iter(targets))
                found, pos = senses[target], pos or poses[target]
        for head in heads_of(entry, starts_letter):
            if " " in head:
                continue
            for gloss, language in found or [("", "")]:
                rows[entry["unsure"] == "1"].append((head, gloss, language, pos))
    for path, found in ((TARGET, rows[False]), (DOUBTFUL, rows[True])):
        glossed = {row[0] for row in found if row[1]}
        unique = [row for row in dict.fromkeys(found) if row[1] or row[0] not in glossed]   # "ov, v. ou": ov has ou's rows
        with path.open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None, escapechar=None,
                                lineterminator="\n")
            writer.writerow(HEADER)
            writer.writerows(unique)
        print(f"{path.name}: {len(unique)} rows, {len({row[0] for row in unique})} headwords")


if __name__ == "__main__":
    main()
