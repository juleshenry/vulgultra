#!/usr/bin/env python3
"""Sigart, Glossaire étymologique montois, 1870 -> headword/gloss table (Picard of Mons, Hainaut).

Input: raw/sigart-1870_djvu.txt, archive.org's OCR of J. Sigart, *Glossaire étymologique
montois ou Dictionnaire du wallon de Mons et de la plus grande partie du Hainaut*, 2nd ed.,
Bruxelles/Leipzig 1870 (https://archive.org/details/glossairetymol00sigauoft). The Mons
patois is a Picard dialect (Borain, Montois), whatever the title says.

The glossary runs from the line `GLOSSAIRE.` to the end. An article is a paragraph that
starts `Headword[, variant].  pos.  [label.]  French gloss.  remarks ...`, e.g.
`Abacher.  v.  a.  abaisser.` or `Abatte,  v.  a.  t.  de  charb.  faire  tomber, ...`.
Rows: the headword (first capital lowered when the rest is lower case), gloss = the text
after the part of speech and any `t. de ...` / `(Borinage)` label, cut at the first full
stop that ends a sentence, `;`, `||` or a remark (`V.`, `On dit`, `Voy.`). Glosses of more
than 12 words or with no French-looking word are dropped. The OCR's double spaces are
collapsed and hyphenated line breaks joined. Feminine endings given as variants (`Flambé, ée.`)
are not rows; `er` read as `cr`/`cp`/`ep` is put back; headwords with plain OCR damage
(`dossce`, `biisquer`) are dropped.

archive.org's OCR alone gave about 33/50 on a 50-row read: it garbles many headwords
(`Iflargoulctte`, `Ilarnas` for `Harnas`). So the scan (raw/glossairetymol00sigauoft.pdf) is
read again with Tesseract 5 (fra, psm 3: raw/sigart-1870_tesseract-fra.txt, made with
`../nrf/ocr_tesseract.py raw/glossairetymol00sigauoft.pdf raw/sigart-1870_tesseract-fra.txt 3`)
and both readings are parsed. sigart-1870-mons.tsv holds the rows of the Tesseract reading
whose headword the archive.org reading also has (as a headword or a word of its text) and
whose gloss is all French word forms (fr_50k + Wiktionary's French forms);
sigart-1870-mons.doubtful.tsv holds every other row of either reading. Without the Tesseract
file every row goes to the .doubtful table.

    python3 parse_sigart-1870-mons.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "sigart-1870_djvu.txt"
TESS = HERE / "raw" / "sigart-1870_tesseract-fra.txt"     # Tesseract 5 fra psm 3 of raw/glossairetymol00sigauoft.pdf
OUT = HERE / "sigart-1870-mons.tsv"
OUT_DOUBT = HERE / "sigart-1870-mons.doubtful.tsv"
FRENCH = {line.split()[0] for line in (HERE.parents[1] / "frequency" / "fr_50k.txt").open(encoding="utf-8") if line.strip()}
for _line in (HERE.parents[1] / "kaikki_full" / "fr_forms.tsv").open(encoding="utf-8"):
    FRENCH.update(w.lower() for w in _line.rstrip("\n").split("\t") if w and " " not in w)

POS = r"(?:(?:s|adj)\.\s*et\s*(?:adj|s)\.|v\.\s*[an]\.?\s*et\s*[an]\.|s\.\s*[mf]\.?\s*(?:et\s*(?:adj|f|m)\.|p\.|pl\.)?|v\.\s*a\.?\s*et\s*n\.|s\.|v\.\s*(?:a|n|pr|réfl|imp)\.|v\.|adj\.|adv\.|int\.|interj\.|prép\.|conj\.|loc\.(?:\s*adv\.)?|pr\.|part\.|pron\.)"
ARTICLE = re.compile(r"^(?P<head>[A-Z][a-zàâäçéèêëîïôöûüœ'’-]+(?:,\s+[a-zàâäçéèêëîïôöûüœ'’-]+)*)\s*[.,]\s*(?P<pos>" + POS + r")\s*(?P<rest>.*)$")
POSMAP = {"s": "noun", "v": "verb", "adj": "adj", "adv": "adv", "int": "intj", "interj": "intj",
          "prép": "prep", "conj": "conj", "pron": "pron"}
LABEL = re.compile(r"^(?:(?:t\.|terme)\s+de\s+\w+\.?\s*|\([^)]{1,30}\)\s*|(?:fig|pop|fam|iron|anc|vx|néol)\.\s*)+")
# OCR damage in headwords: `e` read as `c` after a consonant (`dossce`, `buottc`), `u` as `ii`
BAD_HEAD = re.compile(r"[bcdfghjklmnpqrstvwxz]c$|ii|[!^\\]|[A-Z]")
STOP = re.compile(r"(?<![A-Z]\.)(?<!\b[a-z])\.\s|;|\|\||\[\||\s—\s|\s(?:V|Voy|On dit|Cf|En|Le|La|Les|Ce|Il|Du)\.?\s(?=[A-Z])")


def paragraphs(text: str):
    start = max(text.find("\nGLOSSAIRE."), 0)
    body = text[start:]
    para: list[str] = []
    for line in body.splitlines():
        line = " ".join(line.split())
        if not line or line.startswith("### page"):
            if para:
                yield " ".join(para)
                para = []
            continue
        if para and ARTICLE.match(line):                  # Tesseract often leaves no blank line between articles
            yield " ".join(para)
            para = []
        if para and para[-1].endswith("-") and line[:1].islower():
            para[-1] = para[-1][:-1] + line
        else:
            para.append(line)
    if para:
        yield " ".join(para)


def rows_of(text: str) -> list[tuple[str, str, str]]:
    rows, seen = [], set()
    for para in paragraphs(text):
        m = ARTICLE.match(para)
        if not m:
            continue
        pos_raw = m.group("pos")
        pos = POSMAP.get(pos_raw.split(".")[0].strip(), "")
        rest = re.sub(r"\s*\([^)]{0,60}\)", "", m.group("rest"))
        rest = LABEL.sub("", rest).strip()
        gloss = STOP.split(rest + " ", 1)[0].strip(" .,:")
        words = gloss.split()
        if not words or len(words) > 12 or not re.search(r"[a-zàâçéèêëîïôûü]{3}", gloss) or re.search(r"\d|[{}<>|\[\]=]", gloss):
            continue
        if re.match(r"(?i)(voy|v\b|même|id\b|pour\b|se dit|on dit|et\s+[a-z]+\.|[a-zé]+\s*:)", gloss) or re.search(r"\bv\. ce mot|bas-lat|\blat\b|\ball\b", gloss):
            continue
        heads = re.split(r",\s+", m.group("head"))
        for i, head in enumerate(heads):
            head = head.strip("-'")
            if i and len(head) <= 4 and len(heads[0]) > len(head) + 1:
                continue                                   # feminine ending: `Flambé, ée.`, `Raeousu, ne.`
            head = re.sub(r"(?<=[a-zé])[ce][rp]$", "er", head)    # OCR `er` read as `cr`, `cp`, `ep`
            if head[1:] == head[1:].lower():
                head = head[0].lower() + head[1:]
            if len(head) < 2 or (head, gloss) in seen or BAD_HEAD.search(head):
                continue
            seen.add((head, gloss))
            rows.append((head, gloss, pos))
    return rows


def read(path: Path) -> str:
    return unicodedata.normalize("NFC", path.read_text(encoding="utf-8")).replace("’", "'")


def main() -> None:
    djvu = read(RAW)
    if TESS.exists():
        tess = read(TESS)
        primary, other = rows_of(tess), rows_of(djvu)
        witness = {h.lower() for h, _, _ in other} | set(re.findall(r"[a-zàâäçéèêëîïôöûüœ'-]+", djvu.lower()))
    else:
        primary, other, witness = rows_of(djvu), [], set()
    good, doubt, seen = [], [], set()
    for head, gloss, pos in primary + other:
        if (head, gloss) in seen:
            continue
        seen.add((head, gloss))
        gloss_words = re.findall(r"[a-zàâäçèéêëîïôöûüœ]+", gloss.lower().replace("'", " "))
        ok = (head, gloss, pos) in primary and head.lower() in witness \
            and all(w in FRENCH or len(w) <= 2 for w in gloss_words)
        (good if ok else doubt).append((head, gloss, pos))
    for path, rows in ((OUT, good), (OUT_DOUBT, doubt)):
        with path.open("w", encoding="utf-8") as fh:
            fh.write("headword\tgloss\tgloss_lang\tpos\n")
            for head, gloss, pos in rows:
                fh.write(f"{head}\t{gloss}\tfr\t{pos}\n")
        print(f"{path.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
