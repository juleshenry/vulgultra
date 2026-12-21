#!/usr/bin/env python3
"""Romdahl, Glossaire du patois du Val de Saire (Manche), 1881 -> headword/gloss table.

Input: raw/glossairedupato00romdgoog_djvu.txt, archive.org's OCR of the Google scan of
A. Romdahl, *Glossaire du patois du Val de Saire (Manche)*, Linköping 1881
(https://archive.org/details/glossairedupato00romdgoog; the scan is raw/glossairedupato00romdgoog.pdf).
The Val de Saire is the north-east of the Cotentin.

An article is a paragraph `Headword[ ou Variant], pos., French gloss.`: `Chendre, s. f., cendre.`,
`Chibo ou Chivo, s. m., ciboule.`, `Chëtyie, v. a., charger.` Rows: each form (first letter
lowered), gloss = the text after the part of speech up to the first full stop or `;`. The OCR
sometimes reads `s.` as `8.`, `«.` or `B.`; those are accepted. A gloss with a word that is not
a French form (fr_50k + Wiktionary's French forms) is OCR damage and gives no row, nor does a
headword holding OCR debris (`Ci^i^`, `Ch'Hz`). Several articles often share one OCR paragraph
(`Mio, s. m., petit morceau, miette. Miolâ, s. f., ...`); each is read.

Two tables: headwords that the Tesseract 5 re-reading of the scan (raw/romdahl-1881_tesseract-fra.txt,
`nrf/ocr_tesseract.py raw/glossairedupato00romdgoog.pdf raw/romdahl-1881_tesseract-fra.txt 4`)
also has go to romdahl-1881-val-de-saire.tsv; the rest (`Gtiërb` for `Guërb`, `Trenbiie`) to
romdahl-1881-val-de-saire.doubtful.tsv.

    python3 parse_romdahl-1881-val-de-saire.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "glossairedupato00romdgoog_djvu.txt"
OUT = HERE / "romdahl-1881-val-de-saire.tsv"
OUT_DOUBT = HERE / "romdahl-1881-val-de-saire.doubtful.tsv"
WITNESS = HERE / "raw" / "romdahl-1881_tesseract-fra.txt"     # Tesseract 5 fra re-reading of the scan

L = "a-zàâäçéèêëîïôöûüœ'’-"
ARTICLE = re.compile(r"(?:^|(?<=[.;]\s))(?P<heads>[A-Z][" + L + r"]*(?:\s+ou\s+[A-Za-z][" + L + r"]*)*)\s*,+\s*"
                     r"(?P<pos>(?:[s8«B]\s*\.\s*[mf]\.|v\.\s*(?:a|n|r|pr|réfl|imp)\.|v\.|adj\.|adv\.|pr\.|prép\.|"
                     r"conj\.|interj\.|int\.|pn\.|pron\.|loc\.(?:\s*adv\.)?)(?:\s*(?:et|ou)\s*(?:[s8]\.\s*)?[mfa]\.)?(?:\s*pl\.)?)"
                     r"\s*,?\s*")
POS = {"s": "noun", "8": "noun", "«": "noun", "B": "noun", "v": "verb", "adj": "adj", "adv": "adv", "prép": "prep",
       "conj": "conj", "interj": "intj", "int": "intj", "pn": "pron", "pron": "pron", "pr": "pron"}
FRENCH = {line.split()[0] for line in (HERE.parents[1] / "frequency" / "fr_50k.txt").open(encoding="utf-8") if line.strip()}
for _line in (HERE.parents[1] / "kaikki_full" / "fr_forms.tsv").open(encoding="utf-8"):
    FRENCH.update(w.lower() for w in _line.rstrip("\n").split("\t") if w and " " not in w)


def paragraphs(text: str):
    para: list[str] = []
    for line in text.splitlines():
        line = " ".join(line.split())
        if not line:
            if para:
                yield " ".join(para)
                para = []
            continue
        if para and para[-1].endswith("-") and line[:1].islower():
            para[-1] = para[-1][:-1] + line
        else:
            para.append(line)
    if para:
        yield " ".join(para)


def main() -> None:
    text = unicodedata.normalize("NFC", RAW.read_text(encoding="utf-8")).replace("’", "'")
    start = text.find("\nAbo, s. m.")
    witness = set()
    if WITNESS.exists():
        wtext = unicodedata.normalize("NFC", WITNESS.read_text(encoding="utf-8")).replace("’", "'").lower()
        witness = set(re.findall(r"[" + L + r"]+", wtext))
    good, doubt, seen = [], [], set()
    for para in paragraphs(text[start:]):
        starts = list(ARTICLE.finditer(para))          # several articles can share a paragraph
        for i, m in enumerate(starts):
            body = para[m.end(): starts[i + 1].start() if i + 1 < len(starts) else len(para)]
            body = re.sub(r"^(?:et\s+[an]\.\s*,?\s*)?[*'^»]?\s*\)?\s*", "", body)    # `et n.,` and sense mark `*)`
            gloss = re.split(r"(?<![A-Z])\.(?:\s|$)|;|\s:\s|\s[\^']\)", body, maxsplit=1)[0].strip(" ,.:")
            gloss = re.sub(r"\s*\([^)]*\)?", "", gloss).strip(" ,")
            words = re.findall(r"[a-zàâäçèéêëîïôöûüœ]+", gloss.lower().replace("'", " "))
            if not words or len(words) > 15 or not all(w in FRENCH or len(w) <= 2 for w in words) \
                    or re.match(r"(?i)(voy|v\b|même|id\b|se dit|on dit|ne s'emploie)", gloss) or re.search(r"\d", gloss):
                continue
            pos = POS.get(m.group("pos").split(".")[0].strip(), "")
            for head in re.split(r"\s+ou\s+", m.group("heads")):
                head = head.strip("'-")
                if len(head) < 2 or re.search(r"[A-Z]", head[1:]):
                    continue
                head = head[0].lower() + head[1:]
                if (head, gloss) in seen:
                    continue
                seen.add((head, gloss))
                (good if head.lower() in witness else doubt).append((head, gloss, pos))
    for path, rows in ((OUT, good), (OUT_DOUBT, doubt)):
        with path.open("w", encoding="utf-8") as fh:
            fh.write("headword\tgloss\tgloss_lang\tpos\n")
            for head, gloss, pos in rows:
                fh.write(f"{head}\t{gloss}\tfr\t{pos}\n")
        print(f"{path.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
