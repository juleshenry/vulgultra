#!/usr/bin/env python3
"""Robin et al., Dictionnaire du patois normand ... de l'Eure (1882) -> headword/gloss table.

Mainland Norman of the Eure. Source: E. Robin, A. Le Prévost, A. Passy and
E. de Blosseville, *Dictionnaire du patois normand en usage dans le département
de l'Eure*, Évreux, 1882 (Robin d. 1885, Passy d. 1880, de Blosseville d. 1886).
Two archive.org scans of the book:
  raw/dictionnairedup00leugoog.pdf (item `dictionnairedup00leugoog`, a Google scan),
      read with Tesseract 5 (`fra`, --psm 3) by ocr_tesseract.py into
      raw/robin-1882_tesseract-fra.txt: the text this parser reads;
  raw/dictionnairedup00leugoog_djvu.txt, archive.org's own OCR of the same scan, and
  raw/normand_eure_djvu.txt, archive.org's OCR of the second scan (item `normandeure`):
      the two witnesses the headwords are checked against.

An article starts a line with the headword in capitals:
`BALLEUX OU BALEUX. — Planche à ...`, `CHANCRE OU SANCRE. — Se dit ...`,
`FOND (adjectif) pour PROFOND. — ...`, `HURE, HURQUE.— Nuage ...`; examples,
quotations and the author's notes follow. Rows: each variant (` OU `, `,`),
lower-cased, kept only when one of the two archive.org readings has a line that
starts with the same word (letters compared without accents or case), so that
headwords Tesseract misread fall out. Gloss = for `X pour Y`, the French Y
(`MENTE pour MENSONGE` -> mensonge); else the text after the first ` — ` up to the
next full stop or dash. Cross-references (`(V. éluite.)`), text after the dash that
is a remark rather than a translation (it opens a quotation or an example, or starts
`On ...`, `Se dit ...`, `Nom propre`, `Substantif ...`, `Expression usitée ...`),
articles on proper names, and glosses over 150 characters are dropped. Bracketed notes and
`(EN)`, `(D')`-type particles are removed from the headword.

    python3 parse_robin-1882-eure.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
TXT = HERE / "raw" / "robin-1882_tesseract-fra.txt"
WITNESSES = [HERE / "raw" / "dictionnairedup00leugoog_djvu.txt", HERE / "raw" / "normand_eure_djvu.txt"]
OUT = HERE / "robin-1882-eure.tsv"

CAPS = "A-ZÀÂÄÇÈÉÊËÎÏÔÖÙÛÜŒÆ"
HEAD = re.compile(rf"^([{CAPS}][{CAPS}'’\- ]*[{CAPS}](?:\s*\([^)]*\))?(?:(?:\s+OU\s+|,\s*)[{CAPS}][{CAPS}'’\- ]*[{CAPS}](?:\s*\([^)]*\))?)*)"
                  rf"(?:\s+pour\s+([^.—]{{1,60}}?))?\s*(?:\.\s*—|—|\.(?=\s|$)|\s*\()")
# what follows the dash is a remark, an example or a name, not a translation
NOT_GLOSS = re.compile(r"^(?:[«\"(\[]|ex[ea]?[mu]?p|on |ces |cette |ce mot|c'est|c’est|ainsi|deux |en vieux|expression|"
                       r"se dit|nom propre|nom d|les paysans|le mot|mot |même|voy|voir|v\b|il |ils |elle |quelques|"
                       r"cf\b|terme|usité|employé|prononc|comme |sorte de nom|substantif|adjectif|verbe |"
                       r"[aà] paris|pour exprimer)", re.I)
PAGE = re.compile(r"^### page \d+$|^\s*[A-Z]{2,4}\s*[—-]\s*\d+\s*[—-]\s*[A-Z]{2,4}\s*$|^\s*\d+\s*$")


def plain(word: str) -> str:
    word = unicodedata.normalize("NFD", word.lower())
    return "".join(ch for ch in word if "a" <= ch <= "z")


def witness_heads() -> set[str]:
    """First word of every line that looks like an article start, in either archive.org reading."""
    heads: set[str] = set()
    for path in WITNESSES:
        for line in path.read_text(encoding="utf-8", errors="replace").split("\n"):
            m = re.match(r"^\s*([^\s.,(—]{2,30})(?:\s+(?:OU|ou|Ou)\s+([^\s.,(—]{2,30}))?[^—]{0,40}—", line)
            if m:
                heads.update(plain(g) for g in m.groups() if g)
    return heads


def articles():
    text = unicodedata.normalize("NFC", TXT.read_text(encoding="utf-8")).replace("\f", "\n")
    lines = text.split("\n")
    start = next(i for i, line in enumerate(lines) if line.startswith("A, ALLE pour ELLE"))
    cur = None
    for line in lines[start:]:
        line = line.strip()
        if not line or PAGE.match(line):
            continue
        m = HEAD.match(line)
        if m and len(m.group(1)) >= 2:
            if cur:
                yield cur
            cur = [m.group(1), m.group(2) or "", line[m.end(1):]]
        elif cur:
            rest = cur[2]
            cur[2] = rest[:-1] + line if re.search(r"\w-$", rest) else rest + " " + line
    if cur:
        yield cur


def variants(head: str) -> list[str]:
    head = re.sub(r"\([^)]*\)", " ", head)
    out = []
    for part in re.split(r"\s+OU\s+|,", head):
        part = " ".join(part.split()).strip(" -'’")
        if len(part) >= 2 and not any(ch.isdigit() for ch in part):
            out.append(part.lower())
    return out


def gloss_of(rest: str, french: str) -> str:
    m = re.search(r"—\s*(.*)", rest)
    body = m.group(1) if m else ""
    body = re.sub(r"\((?:On |on |prononcez|Prononcez)[^)]*\)", " ", body)
    if re.match(r"\s*\(?\s*V\.", body):
        body = ""
    gloss = re.split(r"(?<=[a-zà-ÿ)»])\.(?=\s|$)|\s—|—\s|\s\(V\.", body)[0]
    gloss = re.sub(r"\([^()]*\)", " ", gloss)
    gloss = " ".join(gloss.split()).strip(" .,;:")
    if NOT_GLOSS.match(gloss) or len(gloss) > 150:
        gloss = ""
    if french:  # `MENTE pour MENSONGE. — EXEMPLE : ...`: the French word is the gloss
        gloss = " ".join(french.split()).strip(" .,;").lower()
    if gloss[:1].isupper() and gloss[1:2].islower():
        gloss = gloss[0].lower() + gloss[1:]
    if not re.search(r"[a-zà-ÿ]{2}", gloss) or re.search(r"[|{}\[\]<>=_\\@#%*+$°§]|\d", gloss):
        return ""
    return gloss


def main() -> None:
    known = witness_heads()
    rows, seen = [], set()
    total = dropped_head = dropped_gloss = 0
    for head, french, rest in articles():
        total += 1
        if re.search(r"\(\s*nom propre", head + rest[:40], re.I):
            continue
        gloss = gloss_of(rest, french)
        if not gloss:
            dropped_gloss += 1
            continue
        for form in variants(head):
            if plain(form.split()[0]) not in known:
                dropped_head += 1
                continue
            form = unicodedata.normalize("NFC", form)
            if (form, gloss) not in seen:
                seen.add((form, gloss))
                rows.append((form, gloss))
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for form, gloss in rows:
            fh.write(f"{form}\t{gloss}\tfr\t\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords "
          f"({total} articles; no gloss {dropped_gloss}; headword unconfirmed {dropped_head})")


if __name__ == "__main__":
    main()
