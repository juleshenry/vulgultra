#!/usr/bin/env python3
"""Haust, Dictionnaire français-liégeois (1948) -> headword/gloss table (Walloon headword, French gloss).

Source: J. Haust, *Dictionnaire français-liégeois*, Liège, 1948 (posthumous; Haust
d. 1946), archive.org item `dictionnaire-francais-liegeois`, OCR text
raw/haust-1948_djvu.txt
(https://archive.org/download/dictionnaire-francais-liegeois/Dictionnaire%20Fran%C3%A7ais-Li%C3%A9geois_djvu.txt).

The book goes French -> Liège Walloon. An article is a paragraph: the French
headword in lower case, then its Walloon equivalents, the most usual first:
`convenable conv'nåbe; arch. dûhåbe, -åve ; come i fåt; ...`,
`agenda ajén'da.`, `agenouilloir passèle (d'un prie-Dieu).` Rows: the Walloon
forms of the first segment (up to the first `;`, `:`, `.`, `[` or ` Voy.`), split
at commas, each glossed by the French headword. Endings (`-åve`), bracketed notes,
pieces with capitals (place names: `Verv.`, `Jalhay`) or digits, and pieces of more
than three words are dropped. The French headword must be a French word
(data/sources/frequency/fr_50k.txt or data/sources/kaikki_full/fr_forms.tsv),
which keeps the OCR's running text and page furniture out.
OCR repairs in Walloon forms: Liège spelling has no á, ä or ã, which the OCR prints
for å; Cyrillic look-alikes the OCR puts in (`ѕадшё`) are mapped to Latin letters;
the adverb ending `-mint` read `-mini` is put back. When the French headword lists
derivatives (`brailler, -ement, -ard`), only the first Walloon form is taken (the
others answer the derivatives). Pieces made only of French words (`de terre cuite`,
the rest of a French headword) are skipped unless equal to the headword.

The OCR misreads many Walloon letters (t as i or l: `éstravagani`, `pinie`), so a
row goes to haust-1948-francais-liegeois.tsv only when its Walloon form is also a
headword in another Walloon table here (Haust 1933, the DTW, Pirsoul 1934; compared
without accents); the other rows go to haust-1948-francais-liegeois.doubtful.tsv.

    python3 parse_haust-1948-francais-liegeois.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "raw" / "haust-1948_djvu.txt"
OUT = HERE / "haust-1948-francais-liegeois.tsv"
DOUBTFUL = HERE / "haust-1948-francais-liegeois.doubtful.tsv"
WITNESSES = ["haust-1933-liege.tsv", "dtw-2026.tsv", "pirsoul-1934-namur.doubtful.tsv", "pirsoul-1934-namur.tsv"]
FIRST, LAST = 1640, 89564          # 1-based lines: "abaisser ..." to the end of the book

FRENCH = set()
for path, tab in ((HERE.parents[1] / "frequency" / "fr_50k.txt", False),
                  (HERE.parents[1] / "kaikki_full" / "fr_forms.tsv", True)):
    if path.is_file():
        for line in path.open(encoding="utf-8"):
            if tab:
                FRENCH.update(w.lower() for w in line.rstrip("\n").split("\t") if w and " " not in w)
            elif line.strip():
                FRENCH.add(line.split()[0].lower())

CYRILLIC = str.maketrans("аеорсухіїјѕһԁӏАЕОРСХ", "aeorcyxiïjshdlAEOPCX")
WALLOON = re.compile(r"^[a-zåâêîôûèéëçœ'’ -]+$")
HEAD = re.compile(r"^([a-zàâçéèêëîïôûœ'’-]{2,30})((?:\s*\([^)]{1,12}\))?(?:,\s*-[a-zé]+)*)\s+(.+)$")


def paragraphs(lines):
    block = []
    for line in lines:
        if line.strip():
            block.append(line.strip())
        elif block:
            yield block
            block = []
    if block:
        yield block


def join(block) -> str:
    text = ""
    for line in block:
        if re.search(r"[a-zåâêîôûèé]-$", text) and not re.search(r"\s-[a-zåâêîôûèé]*-$", text):
            text = text[:-1] + line
        else:
            text = (text + " " + line).strip()
    return text


def wa(form: str) -> str:
    form = unicodedata.normalize("NFC", form.translate(CYRILLIC))
    form = re.sub(r"[áäã]", "å", form)
    return " ".join(form.split()).strip(" ,.;:'\"«»*")


def plain(form: str) -> str:
    form = unicodedata.normalize("NFD", form.lower().replace("’", "'"))
    return "".join(ch for ch in form if "a" <= ch <= "z" or ch in "' -")


def witnesses() -> set[str]:
    seen: set[str] = set()
    for name in WITNESSES:
        path = HERE / name
        if path.is_file():
            for line in list(path.open(encoding="utf-8"))[1:]:
                seen.add(plain(line.split("\t", 1)[0]))
    return seen


def is_french(piece: str) -> bool:
    words = re.findall(r"[a-zàâçéèêëîïôûœ]+", piece.lower())
    return bool(words) and "å" not in piece and all(w in FRENCH for w in words)


def main() -> None:
    known = witnesses()
    lines = SRC.read_text(encoding="utf-8").splitlines()[FIRST - 1:LAST]
    rows, seen = [], set()
    for block in paragraphs(lines):
        text = unicodedata.normalize("NFC", join(block))
        m = HEAD.match(text)
        if not m or m.group(1) not in FRENCH:
            continue
        french, rest = m.group(1), m.group(3)
        if m.group(2).strip().startswith("(") and re.search(r"\((?:s|se|5)[^)]*\)", m.group(2)):
            french = ("s'" if french[0] in "aeéèêiîoôuh" else "se ") + french
        first = re.split(r";|:|\.\s|\.$|\[|\s[Vv]oy\.|\s—\s|\s~\s", rest, maxsplit=1)[0]
        first = re.sub(r"\([^)]*\)?", " ", first)
        pieces = [p for chunk in first.split(",") for p in re.split(r"\s+ou\s+", chunk)]
        if "-" in m.group(2):
            pieces = pieces[:1]                       # `brailler, -ement, -ard brére, bréyèdje, ...`
        for piece in pieces:
            form = re.sub(r"mini$", "mint", wa(piece))
            if is_french(form) and form != french:
                continue
            if (not form or form.startswith("-") or len(form) < 2 or len(form.split()) > 3
                    or re.search(r"[A-Z0-9]", piece) or not WALLOON.match(form.lower())
                    or re.match(r"^(?:arch|qqf|ord|néol|fam|fig|voy|syn|etc)\b", form)):
                continue
            if (form, french) not in seen:
                seen.add((form, french))
                rows.append((form, french))
    good = [r for r in rows if plain(r[0]) in known]
    rest = [r for r in rows if plain(r[0]) not in known]
    for path, part in ((OUT, good), (DOUBTFUL, rest)):
        with path.open("w", encoding="utf-8") as fh:
            fh.write("headword\tgloss\tgloss_lang\tpos\n")
            for form, french in part:
                fh.write(f"{form}\t{french}\tfr\t\n")
        print(f"{path.name}: {len(part)} rows, {len({r[0] for r in part})} headwords")


if __name__ == "__main__":
    main()
