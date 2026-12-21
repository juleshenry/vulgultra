#!/usr/bin/env python3
"""Jouancoux, Études pour servir à un glossaire étymologique du patois picard -> table.

Input: raw/jouancoux-1880_tesseract-fra.txt (vol. 1, A-F, Amiens 1880) and
raw/jouancoux-1890_tesseract-fra.txt (vol. 2, G-M, 1890; no third volume came out): Tesseract
5 (fra, psm 3) readings of the Google scans archive.org holds as
`EtudesPourServirUnGlossairetymologiqueDuPatoisPicard1` and `...Picard1_611`
(raw/jouancoux-1880_picard-ety1.pdf, raw/jouancoux-1890_picard-ety2.pdf). archive.org's own
OCR (raw/*_djvu.txt) loses the accents and is not used. J.-B. Jouancoux's Picard is that of
the Amiénois (Somme).

An article opens a paragraph with the headword in capitals, then a comma and the French
gloss: `ABRACHER, entourer des bras. Se dit surtout ...` or `ABLOC, ABLOQUÉ, ...`. Rows:
each capitalised form before the gloss (lower-cased), gloss = the text up to the first full
stop or `;` (the first sense; the etymology and examples follow). Paragraphs are joined
across line breaks and hyphenated breaks; page markers and running heads are skipped. A
gloss of more than 15 words, or one that starts like a remark (`On dit`, `Voy.`, `Même
sens`, `dans la locution`), or one with a word that is not a French form
(fr_50k + Wiktionary's French forms: OCR damage such as `prane`, `brebia`), is dropped.

    python3 parse_jouancoux-1880-amienois.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAWS = [HERE / "raw" / "jouancoux-1880_tesseract-fra.txt", HERE / "raw" / "jouancoux-1890_tesseract-fra.txt"]
OUT = HERE / "jouancoux-1880-amienois.tsv"

CAP = r"[A-ZÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŒ][A-ZÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŒ'’-]+"
ARTICLE = re.compile(r"^(?P<heads>" + CAP + r"(?:\s*(?:,|ou|OU)\s*" + CAP + r")*)\s*[,.]\s+(?P<rest>[a-zàâçéèêëîïôûü(].*)$")
REMARK = re.compile(r"(?i)^(on dit|voy|voir|même sens|v\.|cf|syn|dimin|augm|terme|mot |se dit|pour |dans la locution|"
                    r"participe|adj|adjectif|subst|nom |s\. ?[mf]|verbe|interj|adv)")
# French word forms, to drop glosses the OCR has damaged (`prane` for `prune`, `brebia`)
FRENCH_LIST = HERE.parents[1] / "frequency" / "fr_50k.txt"
FRENCH_FORMS = HERE.parents[1] / "kaikki_full" / "fr_forms.tsv"
FRENCH = {line.split()[0] for line in FRENCH_LIST.open(encoding="utf-8") if line.strip()}
for _line in FRENCH_FORMS.open(encoding="utf-8"):
    FRENCH.update(w.lower() for w in _line.rstrip("\n").split("\t") if w and " " not in w)


def paragraphs(text: str):
    para: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("### page") or re.fullmatch(r"[—-]?\s*\d+\s*[—-]?", line):
            if para:
                yield " ".join(para)
                para = []
            continue
        if para and para[-1].endswith(("-", "=")) and line[:1].islower():
            para[-1] = para[-1][:-1] + line
        else:
            para.append(line)
    if para:
        yield " ".join(para)


def main() -> None:
    rows, seen = [], set()
    for raw in RAWS:
        if not raw.exists():
            print(f"missing {raw.name}")
            continue
        text = unicodedata.normalize("NFC", raw.read_text(encoding="utf-8")).replace("’", "'")
        for para in paragraphs(text):
            m = ARTICLE.match(para)
            if not m:
                continue
            gloss = re.split(r"(?<![A-Z])\.(?:\s|$|(?=[A-Z]))|;|\s:\s|«|\s(?=(?:On|Ce|Il|Le|La|Les|De|Du|En|Voy)\b)",
                             m.group("rest"), maxsplit=1)[0].strip(" ,.:")
            gloss = re.sub(r"\s*\([^)]*\)?", "", gloss).strip(" ,")
            if not gloss or gloss.endswith("-") or len(gloss.split()) > 15 or REMARK.match(gloss) or re.search(r"[0-9{}|\\<>]", gloss):
                continue
            words = re.findall(r"[a-zàâäçèéêëîïôöûüœ]+", gloss.lower().replace("'", " "))
            if not all(w in FRENCH or len(w) <= 2 for w in words):
                continue
            for head in re.split(r"\s*(?:,|\bou\b|\bOU\b)\s*", m.group("heads")):
                head = head.strip("'-").lower()
                if len(head) < 2 or (head, gloss) in seen:
                    continue
                seen.add((head, gloss))
                rows.append((head, gloss))
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for head, gloss in rows:
            fh.write(f"{head}\t{gloss}\tfr\t\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
