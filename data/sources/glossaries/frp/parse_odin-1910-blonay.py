#!/usr/bin/env python3
"""Odin 1910, Glossaire du patois de Blonay -> headword-gloss table.

Source: Louise Odin, *Glossaire du patois de Blonay* (Vaud), with a preface by Ernest Muret,
Lausanne, 1910 (Mémoires et documents de la Société d'histoire de la Suisse romande, 2e
série, 6). archive.org item `glossairedupatoi00odinuoft`, OCR text
raw/glossairedupatoi00odinuoft_djvu.txt
(https://archive.org/download/glossairedupatoi00odinuoft/glossairedupatoi00odinuoft_djvu.txt).
Odin d. 1909.

Articles start a paragraph: `abadâ, v. a. Soulever de ses mains. | l-é ta k'ô pou r abadâ :
...`. Rows: each headword variant before the part of speech, gloss = the French definition up
to the first full stop or `|` (examples follow the `|`), first capital lowered. The book's
phonetic spelling is kept as the OCR gives it; it is the archive.org text, not corrected.
Glossary only (from `a, prép.` to the errata). On a 50-row read of the whole set about 40
were right; the OCR garbles many headwords (`ç` for `è`, `ii` for `ü`, `q` for `â`). So two
tables: odin-1910-blonay.tsv holds the rows whose every headword word also occurs in a second,
independent reading of the scan (Tesseract 5, fra, psm 3: raw/odin-1910_tesseract-fra.txt, made
with `ocr_tesseract.py raw/glossairedupatoi00odinuoft.pdf raw/odin-1910_tesseract-fra.txt 3`)
and whose gloss is all French word forms (fr_50k + Wiktionary's French forms);
odin-1910-blonay.doubtful.tsv holds the rest. pos is mapped to noun/verb/adj/... .

    python3 parse_odin-1910-blonay.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
TXT = HERE / "raw" / "glossairedupatoi00odinuoft_djvu.txt"
OUT = HERE / "odin-1910-blonay.tsv"
OUT_DOUBT = HERE / "odin-1910-blonay.doubtful.tsv"
# second witness: Tesseract 5 (fra, psm 3) reading of the scan raw/glossairedupatoi00odinuoft.pdf
WITNESS = HERE / "raw" / "odin-1910_tesseract-fra.txt"
FRENCH = {line.split()[0] for line in (HERE.parents[1] / "frequency" / "fr_50k.txt").open(encoding="utf-8") if line.strip()}
for _line in (HERE.parents[1] / "kaikki_full" / "fr_forms.tsv").open(encoding="utf-8"):
    FRENCH.update(w.lower() for w in _line.rstrip("\n").split("\t") if w and " " not in w)
POS_TAG = [(r"s\.|s[mf]|smpl|sfpl", "noun"), (r"v\.", "verb"), (r"adj\.\s*num", "num"), (r"adj", "adj"),
           (r"adv", "adv"), (r"prép", "prep"), (r"conj", "conj"), (r"pron", "pron"), (r"int|excl", "intj"),
           (r"art", "det")]
START = "\na,  prép."
STOP = "\nERRATA"

POS = (r"adj\.\s*et\s*s\.\s*[mn]i?\.\s*et\s*f\.|adj\.\s*et\s*pron\.(?:\s*\w+\.)?|s\.\s*[mn]i?\.\s*et\s*f\.|s\.\s*[mf]\.\s*p[il1]\.|v\.\s*a\b|adj\.\s*num\.|adj\.\s*poss\.|s\.\s*[mf]\.\s*\(\d\)\.|s\.\s*[mf]\.\s*pl\.|v\.\s*réfl\.|s\.\s*m\.(?:\s*pl\.)?|s\.\s*f\.(?:\s*pl\.)?|s\.\s*m\.\s*et\s*f\.|s[mf]\.(?:\s*pl\.)?|smpl\.|sfpl\.|"
       r"v\.\s*[anr]\.|v\.\s*pr\.|v\.|adj\.(?:\s*et\s*s\.)?|adv\.|prép\.|conj\.|pron\.(?:\s*\w+\.)?|int\.|interj\.|"
       r"excl\.|art\.|part\.\s*p\.|loc\.\s*\w+\.|loc\.|pl\.")
ENTRY = re.compile(rf"^(?P<head>[^\s,.;:—\-–][^.;:]{{0,60}}?),\s*(?P<pos>{POS})\s*(?P<rest>.*)$")
ENDING = re.compile(r"-\w{1,5}$|-(?:a|oua|ua|ia|ya|da|ta|sa|za|ra|na|la|ye|e|ë|aye|âye|ire|ïre|euse|ze|che|chi)$")
PAGE = re.compile(r"^\s*[—-]\s*\d+\s*[—-]\s*$|^\s*\d+\s*$")


def lines_of_vocabulary():
    text = TXT.read_text(encoding="utf-8")
    start = text.find(START)
    stop = text.find(STOP, start)
    return text[start:stop].split("\n")


def entries():
    head = None
    for raw in lines_of_vocabulary():
        line = raw.strip().strip("`'")
        if not line or PAGE.match(line):
            continue
        m = ENTRY.match(line)
        if m and m.group("head")[0].islower():
            if head:
                yield head
            head = [m.group("head"), m.group("pos"), m.group("rest")]
        elif head:
            rest = head[2]
            if rest.endswith("¬"):
                head[2] = rest[:-1] + line
            elif rest.endswith("-") and not rest.endswith(" -"):
                head[2] = rest[:-1] + line
            else:
                head[2] = rest + " " + line
    if head:
        yield head


def variants(head: str):
    head = re.sub(r"[({][^)]*\)", " ", head)                 # `(se)`, which the OCR reads `{se)`
    out = []
    for part in re.split(r",|\bou\b|\bet\b|=", head):
        part = " ".join(part.split()).strip(" -")
        if not part or not re.search(r"[a-zà-ÿ]", part):
            continue
        if out and len(part) <= 3 and not part.startswith(out[0][:1]):
            continue  # feminine ending such as "ta", "a"
        if any(c.isdigit() for c in part) or len(part.split()) > 4:
            continue
        part = re.sub(r"(?<=[a-zà-ÿ])A(?![A-Z])", "â", part)  # the scan's â reads as A
        part = ENDING.sub("", part)  # convenablo-a -> convenablo
        out.append(part)
    return out


def gloss_of(rest: str) -> str:
    rest = rest.replace("¬ ", "")
    rest = re.sub(r"\((?:lat|b\.-lat|all|celt|germ|anc|vx|prov|fr|ital|it|esp|gr)[^)]*\)", "", rest)
    rest = re.sub(r"\([^)]*\)", "", rest)
    rest = re.split(r"\||\\|\s[jI\]!]\s", rest)[0]  # `|` and its OCR misreadings
    rest = re.sub(r"\([^)]*\)", "", rest).strip(" .")
    sentences = [x for x in re.split(r"\.\s+", rest) if x.strip()]
    while len(sentences) > 1 and re.match(r"^(?:N'est usité|Dlm|Dim|Augm|Péj|Fém|Masc|Fig|Vx|Pl)\b", sentences[0]):
        sentences.pop(0)  # "Dim. de godzè. Petite gouge."
        if len(sentences) > 1 and sentences[0].startswith(("de ", "d'")):
            sentences.pop(0)
    rest = ". ".join(sentences)
    m = re.match(r"(.+?)(?:\.\s|\.$|$)", rest.strip())
    gloss = m.group(1) if m else rest
    gloss = " ".join(gloss.split()).strip(" ;,:—-")
    gloss = re.sub(r"\s+([;,])", r"\1", gloss)
    if len(gloss) > 1 and gloss[0].isupper() and not gloss[1].isupper():
        gloss = gloss[0].lower() + gloss[1:]
    return gloss


def pos_tag(pos: str) -> str:
    return next((tag for pattern, tag in POS_TAG if re.match(pattern, pos)), "")


def witness_words() -> set[str]:
    if not WITNESS.exists():
        return set()
    text = unicodedata.normalize("NFC", WITNESS.read_text(encoding="utf-8")).lower().replace("’", "'")
    return set(re.findall(r"[a-zà-ÿ'-]+", text))


def confirmed(form: str, gloss: str, words: set[str]) -> bool:
    gloss_words = re.findall(r"[a-zàâäçèéêëîïôöûüœ]+", gloss.lower().replace("'", " "))
    if re.search(r"[A-Z0-9]|(?:^|\s)\w(?:\s|$)", form) or re.search(r"-'|[■|\\/{}]", gloss):
        return False                                     # OCR debris: `tôt set O`, `l-'aux`
    return (all(w in words for w in re.findall(r"[a-zà-ÿ'-]+", form.lower()))
            and all(w in FRENCH or len(w) <= 2 for w in gloss_words))


def main():
    rows, seen = [], set()
    for head, pos, rest in entries():
        gloss = gloss_of(rest)
        if not gloss or len(gloss) > 150 or not re.search(r"[a-zà-ÿ]{2}", gloss):
            continue
        for form in variants(head):
            form = unicodedata.normalize("NFC", form.lower() if form.isupper() else form).strip()
            key = (form, gloss)
            if key not in seen:
                seen.add(key)
                rows.append((form, gloss, pos_tag(re.sub(r"\s+", "", pos))))
    words = witness_words()
    good = [r for r in rows if confirmed(r[0], r[1], words)]
    doubt = [r for r in rows if not confirmed(r[0], r[1], words)]
    for path, part in ((OUT, good), (OUT_DOUBT, doubt)):
        with path.open("w", encoding="utf-8") as out:
            out.write("headword\tgloss\tgloss_lang\tpos\n")
            for form, gloss, pos in part:
                out.write(f"{form}\t{unicodedata.normalize('NFC', gloss)}\tfr\t{pos}\n")
        print(f"{path.name}: {len(part)} rows, {len({r[0] for r in part})} headwords")


if __name__ == "__main__":
    main()
