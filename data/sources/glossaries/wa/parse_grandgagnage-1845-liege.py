#!/usr/bin/env python3
"""Grandgagnage, Dictionnaire étymologique de la langue wallonne, 1845-1880 -> table (Liège).

Input: raw/grandgagnage-1845_djvu.txt, archive.org's OCR of Ch. Grandgagnage, *Dictionnaire
étymologique de la langue wallonne*, Liège 1845-1880 (vol. 1 and vol. 2 with the
continuation by A. Scheler), https://archive.org/details/DictionnairetymologiqueLangueWallonne .
The headwords are Liège Walloon in the pre-Feller spelling; Namur (N.), Rouchi (R.), Mons
and other forms appear inside the articles and are not rows.

An article is a paragraph `Headword[, variant][, label] (French gloss) remarks ...`:
`Abatou (appentis), N. abatu. ...`, `Abarone (1. bannière, étendard ; de là: 2. girouette ...)`,
`Abeûre, subst. (boire : l'abeûre et l'amagni ...)`. Rows: each form before the bracket
(lower-cased first letter), gloss = the first sense inside the first bracket, up to `;`, `:`,
`2.` or `—`. A bracket that opens with a Walloon phrase and a colon (`(abèlt one sakt :
gagner ...)`) gives no row, nor one that holds a remark (`(— fr. brouter ...)`), a place
(`(à Namur)`) or a cross-reference.

Two tables: forms another Walloon table also has as a headword (wa/haust-1933-liege.tsv,
wa/dtw-2026.tsv, wa/pirsoul-1934-namur[.doubtful].tsv) go to grandgagnage-1845-liege.tsv; the
rest, where the OCR's misreadings (`Abanmé` for `Abaumé`, `Abton` for `Abion`) gather, go to
grandgagnage-1845-liege.doubtful.tsv, as do rows whose gloss has a word that is not a French
form (fr_50k + Wiktionary's French forms: `rroudre`, `bclette`).

    python3 parse_grandgagnage-1845-liege.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "grandgagnage-1845_djvu.txt"
OUT = HERE / "grandgagnage-1845-liege.tsv"
OUT_DOUBT = HERE / "grandgagnage-1845-liege.doubtful.tsv"
WITNESSES = [HERE / "haust-1933-liege.tsv", HERE / "dtw-2026.tsv", HERE / "pirsoul-1934-namur.tsv",
             HERE / "pirsoul-1934-namur.doubtful.tsv"]

LETTERS = "a-zàâäåçéèêëîïôöûüœ"
ARTICLE = re.compile(r"^(?P<heads>[A-Z][" + LETTERS + r"'’-]+(?:\s*,\s*[" + LETTERS + r"'’-]+)*)"
                     r"(?P<label>(?:\s*,\s*(?:subst|adj|adv|v|trans|intr|réfl|prép|conj|interj|fém|masc|plur|t|de|min|n|m|f)\.?)*)"
                     r"\s*,?\s*\((?P<gloss>[^)]{2,200})\)")
# French word forms: a gloss with a word that is none (`rroudre`, `bclette`) is OCR damage
FRENCH = {line.split()[0] for line in (HERE.parents[1] / "frequency" / "fr_50k.txt").open(encoding="utf-8") if line.strip()}
for _line in (HERE.parents[1] / "kaikki_full" / "fr_forms.tsv").open(encoding="utf-8"):
    FRENCH.update(w.lower() for w in _line.rstrip("\n").split("\t") if w and " " not in w)
POS = {"subst": "noun", "fém": "noun", "masc": "noun", "adj": "adj", "adv": "adv", "v": "verb", "prép": "prep",
       "conj": "conj", "interj": "intj"}


def key(word: str) -> str:
    return unicodedata.normalize("NFC", word.lower().replace("’", "'")).strip()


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
    witness: set[str] = set()
    for path in WITNESSES:
        if path.exists():
            for line in path.open(encoding="utf-8"):
                witness.add(key(line.split("\t", 1)[0]))
    text = unicodedata.normalize("NFC", RAW.read_text(encoding="utf-8")).replace("’", "'")
    start = text.find("\nAbaguer")
    good, doubt, seen = [], [], set()
    for para in paragraphs(text[start:]):
        m = ARTICLE.match(para)
        if not m:
            continue
        inner = m.group("gloss")
        if re.match(r"^[^:]{1,40}\s:\s", inner) and not re.match(r"^\s*\d", inner):
            first = inner.split(":")[0]
            if not re.search(r"\b(?:le|la|les|de|des|un|une|du|qui|que|en)\b", first):
                continue                                   # a Walloon phrase explained, not a gloss
        gloss = re.sub(r"^\s*1\s*\.\s*", "", inner)
        gloss = gloss.replace("«", "").replace("»", "").replace("”", "").replace("“", "").strip()
        if re.match(r"(?:—|-|à [A-Z]|fr\.|voy|v\.|cp\.|m\. sign|id\b|même|[IVX]+\.|[a-zé]{1,6}\.\s*:)", gloss):
            continue                                       # a remark, a place or a cross-reference
        gloss = re.split(r";|\s:\s|:\s|\s2\s*\.|\s—|\s-\s", gloss)[0].strip(" ,.")
        gloss = re.sub(r"\s+[A-Z][a-z]?$", "", gloss)          # a source siglum left inside: `poulie de bateau S`
        if not re.search(r"[a-zàâçéèêëîïôûü]{3}", gloss) or re.search(r"\d|[{}<>|=]", gloss) or len(gloss.split()) > 12:
            continue
        label = m.group("label")
        pos = next((POS[t] for t in re.findall(r"[a-zé]+", label) if t in POS), "")
        for head in re.split(r"\s*,\s*", m.group("heads")):
            head = head.strip("'-")
            head = head[0].lower() + head[1:] if head[1:] == head[1:].lower() else head
            if len(head) < 2 or (head, gloss) in seen:
                continue
            seen.add((head, gloss))
            words = re.findall(r"[a-zàâäçèéêëîïôöûüœ]+", gloss.lower().replace("'", " "))
            french = all(w in FRENCH or len(w) <= 2 for w in words)
            (good if key(head) in witness and french else doubt).append((head, gloss, pos))
    for path, rows in ((OUT, good), (OUT_DOUBT, doubt)):
        with path.open("w", encoding="utf-8") as fh:
            fh.write("headword\tgloss\tgloss_lang\tpos\n")
            for head, gloss, pos in rows:
                fh.write(f"{head}\t{gloss}\tfr\t{pos}\n")
        print(f"{path.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
