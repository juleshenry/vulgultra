#!/usr/bin/env python3
"""G. Biundi, *Vocabolario manuale completo siciliano-italiano* (Palermo 1851) → headword–gloss table.

`raw/biundi-1851_vocabolariomanua00biun_djvu.txt` is archive.org's OCR of the scan
https://archive.org/details/vocabolariomanua00biun (University of Illinois copy). The vocabulary
runs from `A, prima lettera dell' alfabeto` to `Fine del Vocabolario` (the appendix, the names and
the gazetteer after it are left out). Entries are short, Biundi marks the stress:

    Campaniàri,  v.  n,  scampanare, met.  indugiare
    Campèri,  s.  m.  campajo,  guardiano
    Vègghia,  sf.  veglia
    Zuzzanàli,  v.  zuzzinàli                     (v. + a Sicilian word: "see")

The head is followed by its part of speech (`s. f.`, `sf.`, `v. n.`, `vn.`, `agg.`, `avv.`); the
glosses are the first sense, up to the first `;`, `met.`, `fig.`, `vedi` or `T.`, split at
commas, each of at most three words, leaving out the kind Biundi names first (`pianta, salvia`:
`salvia`) and pieces that begin or end with a preposition or conjunction; `v. X` (see X) takes
X's glosses. A line that begins with a capitalised word and a comma or a part of speech starts an
entry.

Two checks against OCR errors, as for Traina: a headword is kept only if its accent-free form is
attested for Sicilian in another source in this folder (the heads of Traina 1868 in both its OCR
readings, `raw/traina-1868_bub_gb_g3hRYCA1qyYC_djvu.txt` and `ocr/traina-1868_tesseract-ita/`,
and the headwords of `dieli-2011-vocabulary.tsv` and `gatitos.tsv`), so `Carnparìa` (for
`Camparìa`) is dropped and `Cam pia` is read as `Campìa` only if `campia` is attested; a gloss
is kept only if every word of it is an Italian form in Wiktionary
(`data/sources/kaikki_full/it_forms.tsv`) or occurs in the Tesseract reading of Traina 1868.
The headword keeps Biundi's spelling, accents and all, without the capital every head is printed
with (`Campaniàri` → `campaniàri`).

    python3 data/sources/glossaries/scn/parse_biundi-1851-vocabolario.py
"""

from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "biundi-1851_vocabolariomanua00biun_djvu.txt"
TRAINA = HERE / "raw" / "traina-1868_bub_gb_g3hRYCA1qyYC_djvu.txt"
IT_FORMS = HERE.parents[1] / "kaikki_full" / "it_forms.tsv"
L = "a-zàèìòùáéíóúâêîôûäëïöü'’"
POS = (r"(?:s\.\s*[mf]\.(?:\s*pl\.)?|s[mf]\.(?:\s*pl\.)?|v\.\s*[narp][,.](?:\s*[narp][,.])*|v[narp]\.|agg\.|add\.|avv\.|"
       r"prep\.|cong\.|pron\.|inter[ij]?\.|acc\.|dim\.|pegg\.|part\.|p\.\s*pass\.|sup\.|art\.|num\.)")
ENTRY = re.compile(rf"^(?P<head>[A-Z][{L}]+(?: [{L}]+)?)\s*,?\s+(?P<pos>(?:{POS}\s*)+)?(?P<rest>.*)$")
FUNCTION = set("a ad al da di de del della dei in con per su tra fra e ed o od che chi non si se ne ci vi come".split())
# Biundi names the kind of thing before the word: `pianta, salvia`, `animale, rana`
KIND = set("pianta animale uccello pesce erba albero insetto sorta specie strumento arnese frutto fiore verme "
           "malattia vaso giuoco gioco moneta misura".split())


def fold(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("’", "'").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", s).strip())


def blocks(text: str) -> list[str]:
    """One entry per block: a line that begins with a capitalised word and a comma or a part of
    speech starts an entry (the OCR does not always leave a blank line between entries)."""
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("A,  prima"))
    end = next(i for i, l in enumerate(lines) if i > start and l.startswith("Fine  del"))
    new = re.compile(rf"^[A-Z][{L}]+(?: [{L}]+)?\s*(?:,|\s(?:{POS}|v\.\s|V\.\s|vale\b))")
    out, cur = [], ""
    for l in lines[start:end]:
        l = l.strip()
        if not l or re.fullmatch(r"[A-Z]{1,4}(?:\s+[A-Z]{1,4})?|\d+", l):
            continue  # blank lines, running heads (`CAM CAM`), page numbers
        if new.match(l) and not cur.endswith("-"):
            if cur:
                out.append(cur)
            cur = l
        elif cur.endswith("-"):
            cur = cur[:-1] + l
        else:
            cur = (cur + " " + l).strip()
    if cur:
        out.append(cur)
    return out


def attested() -> set[str]:
    out = set()
    texts = [TRAINA.read_text(encoding="utf-8")]
    texts += [p.read_text(encoding="utf-8") for p in sorted((HERE / "ocr" / "traina-1868_tesseract-ita").glob("p*.txt"))]
    for text in texts:
        for line in text.split("\n"):
            m = re.match(rf"^([A-Z][{L}]+)[.,] ", line.strip())
            if m:
                out.add(fold(m.group(1)))
    for name in ("dieli-2011-vocabulary.tsv", "gatitos.tsv"):
        p = HERE / name
        if p.exists():
            with p.open(encoding="utf-8") as fh:
                next(fh)
                out.update(fold(l.split("\t", 1)[0]) for l in fh)
    return out


def italian() -> set[str]:
    """Italian forms in Wiktionary, and the words of the Tesseract reading of Traina 1868 (an
    Italian word Wiktionary lacks, `scerpellone`, is there too; an OCR slip of Biundi's is not)."""
    out = set()
    with IT_FORMS.open(encoding="utf-8") as fh:
        for l in fh:
            out.update(w.lower() for w in l.rstrip("\n").split("\t")[:2])
    for p in sorted((HERE / "ocr" / "traina-1868_tesseract-ita").glob("p*.txt")):
        out.update(re.findall(rf"[{L}]+", re.sub(r"-\n", "", p.read_text(encoding="utf-8")).lower()))
    return out


def glosses_of(rest: str) -> list[str]:
    rest = re.sub(r"\([^)]*\)", " ", rest)
    first = re.split(r";|:|\bmet\.|\bfig\.|\bvedi\b|\bT\s*[,.]|\bper sim\.|\bdett[oa]\b", rest)[0]
    out = []
    for g in first.split(","):
        g = nfc(g).strip(" .'\"^").lower()
        g = re.sub(r"^(?:il|lo|la|i|gli|le|un|uno|una) ", "", g)
        if (g and len(g.split()) <= 3 and re.fullmatch(rf"[{L} ]+", g) and g.split()[-1] not in FUNCTION
                and g.split()[0] not in FUNCTION and g not in KIND):
            out.append(g)
    return out


def main() -> None:
    known, ita = attested(), italian()
    parsed, by_fold = [], {}
    for b in blocks(RAW.read_text(encoding="utf-8")):
        b = nfc(b)
        m = ENTRY.match(b)
        if not m:
            continue
        head, pos, rest = m.group("head"), nfc(m.group("pos") or ""), m.group("rest")
        if " " in head:  # `Cam pia`: a word the OCR split, if its joined form is attested
            joined = head.replace(" ", "")
            if fold(joined) in known:
                head = joined
            elif not pos:
                continue
        xref = None
        mx = re.match(rf"^v\.\s+([{L}]+)\s*$", rest) if not pos else None
        if not pos and re.match(rf"^v\.\s+[{L}]+", rest) and len(rest.split()) <= 3:
            xref = fold(re.match(rf"^v\.\s+([{L}]+)", rest).group(1))
        elif mx:
            xref = fold(mx.group(1))
        gl = [] if xref else glosses_of(rest)
        pos = (pos.replace(",", ".").replace("sf.", "s. f.").replace("sm.", "s. m.").replace("vn.", "v. n.")
               .replace("va.", "v. a.").replace("vr.", "v. r."))
        parsed.append((head, pos, gl, xref))
        if gl:
            by_fold.setdefault(fold(head), gl)
    rows, seen, n_head, n_gloss = [], set(), 0, 0
    for head, pos, gl, xref in parsed:
        if xref:
            gl = by_fold.get(xref, [])
        if not gl:
            continue
        if fold(head) not in known:
            n_head += 1
            continue
        for g in gl:
            if not all(w in ita for w in g.replace("'", "' ").split()):
                n_gloss += 1
                continue
            h = head[0].lower() + head[1:]  # every head is printed with a capital
            if (h, g) not in seen:
                seen.add((h, g))
                rows.append((h, g, "it", pos))
    with (HERE / "biundi-1851-vocabolario.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(rows)
    print(len(parsed), "entries;", n_head, "dropped (head not attested);", n_gloss, "glosses dropped (not Italian);",
          len(rows), "rows,", len({r[0] for r in rows}), "headwords")


if __name__ == "__main__":
    main()
