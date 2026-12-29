#!/usr/bin/env python3
"""Bartoli 1906, Das Dalmatische II, cols. 169-236: "Anhang: Vegliotisches Wortverzeichnis"
(the Vegliote word list, without the proper names that follow it).

    readings/bartoli-1906-vegliote.tsv  ->  bartoli-1906-vegliote.tsv, bartoli-1906-vegliote.doubtful.tsv

The readings were made by eye from the page images (raw/bartoli-1906-wortverzeichnis-pages/, archive.org
leaves n536-n602, one page of two printed columns each), each column cut into three enlarged parts:
  1. a first reader per three or four pages wrote every entry: image, head (the first italic form),
     variants (the other italic forms before the meaning, "a | b"), gloss (the meaning, as printed),
     more (the later groups of the entry: "label forms = meaning ; ..."), see (a pointer), unsure;
  2. a second reader, on another split of the pages, wrote the head and its variants alone;
  3. where the two differed, a third reader was shown both (in random order, as A and B) with the part
     and a larger cut of the column, and wrote what is printed (1,722 of 2,206 heads agreed, 484 judged);
  4. a fourth reader per eight or nine pages looked at every head for a dotted s or z only (ṡ ż), which
     the readers often missed or typed š ž; a head took the dot where it had none (six heads).
`checked` holds the settled "head | variants" where it differs from the first reading; `unsure` is 0
where two readers agree or the third was sure of every mark. The old machine reading (Tesseract) gave
2,585 rows and 1,486 doubtful ones; it read Bartoli's dot below as such, but not his ṡ, ń or ties.

Shape of an entry (headword in bold italics at the margin, the rest indented):

    bi̯al 47, 83, bi̯el 46, bel 4, bil 44, 45 bello; — fem. biela 73, bi̯ala 322, plur. biale 323
    sapúr 4, 134, 250 zappare — zapúa 42 egli zappa, idem 46 zappano
    kú͡ọlt 44, 83, cuold 87, 123, cuol 123 caldo; fem. kú͡ọlda 44

Bartoli's signs are kept as printed: acute and grave accents, i̯ u̯ (arc below), ọ ẹ (dot below), the tie
of ú͡ọ, ṡ ż (a dot above), č š ž ǧ (a hacek), ń ǵ (an acute), ľ. Bartoli marks n only with the acute:
a reader's ñ, ň or ṅ is written ń, and a reader's ogonek for the arc (ų, į) is written u̯, i̯.

Rows: the head and each variant with each meaning of the entry; and each form of a later group that
has a meaning of its own, with that meaning ("idem" repeats the form before it). Meanings are split
at commas, without brackets and quotes; a meaning that is only an ending ("-iamo"), a note in German
or a meaning Bartoli doubts ("(?)") is not written. Forms without a meaning (bare plurals and
feminines) are not written. A form Bartoli doubts ("(?)") and a head the readers could not settle go
to the .doubtful.tsv file.
"""
import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
READINGS = HERE / "readings" / "bartoli-1906-vegliote.tsv"
TARGET = HERE / "bartoli-1906-vegliote.tsv"
DOUBTFUL = HERE / "bartoli-1906-vegliote.doubtful.tsv"
HEADER = "headword\tgloss\tgloss_lang\tpos\n"
GERMAN = re.compile(r"\b(?:mehrm|zweim|dreim|oder|und|vgl|sonst|nur|auch|siehe|Text|ff|ibid|idem|etc|Subst|Adv)\b")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", (text or "").strip())


LETTERS = {"ų": "u̯", "į": "i̯", "Ų": "U̯", "Į": "I̯", "ñ": "ń", "ň": "ń", "ṅ": "ń"}   # readers' slips for the arc and the acute


def letters(text: str) -> str:
    text = nfc(text)
    for slip, printed in LETTERS.items():
        text = text.replace(slip, printed)
    return nfc(text)


def spellings(forms: str) -> list[tuple[str, bool]]:
    """Each form as printed, and whether Bartoli doubts it."""
    found = []
    for form in letters(forms).split("|"):
        if re.search(r"(?:^|\s)[^\W\d_]{1,2}\.|:", form) or GERMAN.search(form) or re.search(r"\bebenso\b", form):
            continue                                                     # "alla l.": a word cut short; a note
        form = form.strip(" ,;:.")
        doubted = "?" in form
        form = re.sub(r"\s*[\[(]\?[\])]", "", form).strip(" ,;:.")
        if form.startswith("(") and form.endswith(")") and form.count("(") == 1:
            form = form[1:-1].strip()                                    # a whole form in brackets
        form = re.sub(r"\s+\([^()]*\)$", "", form)                       # roster (air): an ending, not a form
        if (not form or re.search(r"\d|[?=]|^-|-$|\s-|-\s", form) or not re.search(r"\w", form)
                or form.lower() in {"idem", "id", "ibid", "etc"}):
            continue
        optional = re.fullmatch(r"([^()\[\]]*)[(\[]([^()\[\]]+)[)\]]([^()\[\]]*)", form)
        for spelling in ([optional.group(1) + optional.group(3), optional.group(1) + optional.group(2) + optional.group(3)]
                         if optional else [form]):
            spelling = re.sub(r"\s+", " ", spelling).strip()
            if spelling and re.fullmatch(r"[^\W\d_][^\W\d_ '’-]*(?: [^\W\d_][^\W\d_'’-]*)*", spelling):
                found.append((spelling, doubted))
    return found


def meanings(gloss: str) -> list[str]:
    gloss = nfc(gloss)
    if re.fullmatch(r"\([^()]*\)", gloss) and "?" not in gloss:
        gloss = gloss[1:-1]                                             # (crescente): a meaning in brackets
    gloss = re.sub(r"\[([^\[\]]*)\]", r"\1", gloss)                     # ricordar[si]
    gloss = re.sub(r"\([^()]*\?[^()]*\)", " (?)", gloss)
    gloss = re.sub(r"„[^“]*“|\([^()]*\)", "", gloss)                    # notes: („uovo di gallina“), (esso)
    found = []
    for piece in re.split(r"[,;]", gloss):
        piece = piece.strip(" .:'‘’\"“”„")
        if (not piece or "?" in piece or re.search(r"\d|=|\.", piece) or GERMAN.search(piece)
                or len(piece.split()) > 5 or piece.startswith("-") or piece.endswith("-")):
            continue
        found.append(piece)
    return found


LABEL = re.compile(r"^(?:(?:[A-Za-zäöü]{1,6}\.)\s*)+")   # fem., plur., pl. f., sing., ptc.


def later_groups(more: str) -> list[tuple[str, list[str]]]:
    """The later groups of an entry that have a meaning: (forms, meanings)."""
    groups, previous = [], ""
    for group in nfc(more).split(" ; "):
        forms, _, meaning = group.partition(" = ")
        forms = LABEL.sub("", forms.strip())
        if forms.strip().lower() in {"idem", "id"}:
            forms = previous
        previous = forms
        senses = meanings(meaning) if meaning else []
        if senses:
            groups.append((forms, senses))
    return groups


def main() -> None:
    with READINGS.open(encoding="utf-8") as stream:
        entries = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    rows: dict[bool, list[tuple[str, ...]]] = {False: [], True: []}
    for entry in entries:
        heads = entry["checked"] or " | ".join(part for part in (entry["head"], entry["variants"]) if part.strip())
        unsure = entry["unsure"] == "1"
        for forms, senses in [(heads, meanings(entry["gloss"]))] + later_groups(entry["more"]):
            for form, doubted in spellings(forms):
                for gloss in senses:
                    rows[unsure or doubted].append((form, gloss, "it", ""))
    for path, found in ((TARGET, rows[False]), (DOUBTFUL, rows[True])):
        unique = list(dict.fromkeys(found))
        with path.open("w", encoding="utf-8") as out:
            out.write(HEADER)
            for row in unique:
                out.write("\t".join(row) + "\n")
        print(f"{path.relative_to(HERE.parent)}: {len(unique)} rows, {len({row[0] for row in unique})} headwords")


if __name__ == "__main__":
    main()
