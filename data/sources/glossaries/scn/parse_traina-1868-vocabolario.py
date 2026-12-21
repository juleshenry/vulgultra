#!/usr/bin/env python3
"""A. Traina, *Nuovo vocabolario siciliano-italiano* (Palermo: Lauriel, 1868) → headword–gloss table.

Two OCR readings of the same scan (archive.org item `bub_gb_g3hRYCA1qyYC`):
  1. `raw/traina-1868_bub_gb_g3hRYCA1qyYC_djvu.txt`, archive.org's own OCR;
  2. `ocr/traina-1868_tesseract-ita/p*.txt`, Tesseract 5 (`ita`), made by `ocr_traina-1868.py`.

An entry reads `Abbabbiri. v. intr. Divenir babbeo, stupido : stupidire, intontire. Empirsi di
stupore: stupire. P. pass. ABBABBUTU : stupidito, intontito. || Stupito.` — the head with a
capital, its part of speech, then senses split by `||`; in each sense Traina gives a definition and,
after a colon, the Italian word(s); a sense that is only a word or two is itself the Italian word
(`Abbacatamenti. avv. Scematamente.`). `V. ABBABBIRI` sends to another entry, whose glosses it
takes. `Chiànciri e Chiangiri. v. intr.` gives both forms as heads. Where the OCR ran two entries
into one line (`Arraspamentu. s. m. Grattamento, Arraspari. v. a. ...`), the line is split before a
capitalised word followed by a part of speech. Only the first sense that gives an Italian word is
read (later senses are mostly figurative uses and phrases), and nothing after `P. pass.` (the
participle's own glosses); phrases and proverbs in capitals are left out, and so are an article
before the gloss and glosses that are, or end in, a bare preposition or conjunction
(`accorciato di`).

Entries are read from reading 1. A headword is kept only if reading 2 has the same head
(letter for letter, both lower-cased), or if its accent-free form is attested for Sicilian in
`dieli-2011-vocabulary.tsv`, `gatitos.tsv` or among the heads of Biundi 1851 in that book's own
OCR (`raw/biundi-1851_vocabolariomanua00biun_djvu.txt`): Tesseract often misreads Traina's bold
heads (`i AR` for `Sepulcrali.`), and another book's scan rarely repeats the same misreading. A gloss is kept only if every word of it is an
Italian word form in Wiktionary (`data/sources/kaikki_full/it_forms.tsv`, forms and lemmas) or a
word that reading 2 also has somewhere (so `determinatamente`, `scerpellone`, which Wiktionary
lacks, stay, and `velenoselto` for `velenosetto` goes), which throws out misread glosses.

    python3 data/sources/glossaries/scn/parse_traina-1868-vocabolario.py
"""

from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "traina-1868_bub_gb_g3hRYCA1qyYC_djvu.txt"
TESS = HERE / "ocr" / "traina-1868_tesseract-ita"
BIUNDI = HERE / "raw" / "biundi-1851_vocabolariomanua00biun_djvu.txt"
IT_FORMS = HERE.parents[1] / "kaikki_full" / "it_forms.tsv"
LETTERS = "a-zàèìòùáéíóúâêîôûäëïöü"
HEAD = re.compile(rf"^([A-Z][{LETTERS}'’]+(?: [{LETTERS}'’]+)?)(?: e ([A-Z][{LETTERS}'’]+))?[.,] (?=\S{{1,7}}[.,]?\s)")
# a second entry run into the first on one OCR line: `... : grattamento, Arraspari. v. a. Fregar ...`
INNER = re.compile(rf"(?<=[.:;,|—]) (?=[A-Z][{LETTERS}'’]+(?: e [A-Z][{LETTERS}'’]+)?[.,] (?:s|\$|5|add|adi|agg|v|r|avv|arv)[.,] )")
POS = re.compile(r"^((?:(?:s|\$|5|add|adi|adt|agg|v|a|intr|infr|n|m|f|/|avv|arv|apr|dim|din|accr|pegg|sup|prep|art|pron|"
                 r"cong|inter|interj|part|pl|rif|pron|neut|pass|T|fig|met|ass|recipr)[.,]\s*)+)")


def fold(s: str) -> str:
    return unicodedata.normalize("NFC", s.replace("’", "'")).lower()


def body_lines(text: str) -> list[str]:
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("A. prep."))
    out = []
    for l in lines[start:]:
        l = l.strip()
        if not l or re.fullmatch(r"[A-Z]{2,4}|[—\-\s\d|]+|\d+", l):
            continue
        out.append(l)
    return out


def entries(lines: list[str]) -> list[str]:
    out, cur = [], ""
    for l in lines:
        if HEAD.match(l) and (not cur or re.search(r"[.)]\s*$", cur)):  # a new head after a full stop
            out.append(cur)
            cur = l
            continue
        if cur.endswith("-"):
            cur = cur[:-1] + l
        else:
            cur = (cur + " " + l).strip()
    out.append(cur)
    split = []
    for e in out:
        split += INNER.split(e)
    return [e for e in split if e]


TESS_WORDS: set[str] = set()  # every word of reading 2, filled by tess_heads()


def tess_heads() -> tuple[set[str], int]:
    heads, pages = set(), 0
    if not TESS.exists():
        return heads, 0
    for p in sorted(TESS.glob("p*.txt")):
        pages += 1
        text = p.read_text(encoding="utf-8")
        TESS_WORDS.update(re.findall(rf"[{LETTERS}]+", re.sub(r"-\n", "", text).lower()))
        for l in text.split("\n"):
            m = HEAD.match(l.strip())
            if m:
                heads.add(fold(m.group(1)))
                if m.group(2):
                    heads.add(fold(m.group(2)))
    return heads, pages


def bare(s: str) -> str:
    """Lower-cased, without accents: `Sepulcràli` and `sepulcrali` compare equal."""
    return "".join(c for c in unicodedata.normalize("NFD", fold(s)) if not unicodedata.combining(c))


def attested() -> set[str]:
    """Accent-free forms attested for Sicilian elsewhere: Dieli, GATITOS, and the heads of Biundi
    1851 in its own scan (another book, another OCR: `raw/biundi-1851_..._djvu.txt`)."""
    out = set()
    for name in ("dieli-2011-vocabulary.tsv", "gatitos.tsv"):
        p = HERE / name
        if p.exists():
            with p.open(encoding="utf-8") as fh:
                next(fh)
                out.update(bare(l.split("\t", 1)[0]) for l in fh)
    if BIUNDI.exists():
        for line in BIUNDI.read_text(encoding="utf-8").split("\n"):
            m = re.match(rf"^([A-Z][{LETTERS}'’]+)\s*,", line.strip())
            if m:
                out.add(bare(m.group(1)))
    return out


def italian() -> set[str]:
    out = set()
    with IT_FORMS.open(encoding="utf-8") as fh:
        for l in fh:
            for w in l.rstrip("\n").split("\t")[:2]:
                out.add(w.lower())
    return out


def glosses_of(body: str) -> list[str]:
    out = []
    body = re.sub(r"-\s*\|\s*", "", body)  # `ani- | malesto`: a word broken across the column rule
    body = re.sub(r"\b(?:di|da)\s+[A-Z][A-Z'’]+\b", " ", body)  # `pegg. di CIUMI: fiumaccio`
    parts = re.split(r"\bP\.\s*pass\.", body)
    body = parts[0] if parts[0].strip() else " ".join(parts[1:2])  # later text belongs to the participle
    for sense in body.split("||"):
        sense = re.sub(r"\([^)]*\)", " ", sense)
        sense = re.sub(r"\bP\.\s*pass\..*$", "", sense)  # participle sub-entry
        sense = sense.strip(" .;|")
        if not sense or re.match(r"^[A-Z]{2,}", sense) or re.match(r"^(?:Prov|Fig|Detto|Dicesi|T\.)\b", sense):
            continue
        sense = re.split(r"\s[A-Z]{3,}\b", sense)[0]  # a phrase in capitals starts: stop
        if ":" in sense:
            tail = re.split(r"[;.]", sense.rsplit(":", 1)[1].lstrip(" .;,"))[0]  # `: alterare; è s'usa ...`
        elif len(sense.split()) <= 3:
            tail = sense
        else:
            continue
        for g in re.split(r"[,;]", tail):
            g = re.sub(r"\s+", " ", g).strip(" .:;'\"").lower()
            g = re.sub(r"^(?:il|lo|la|i|gli|le|un|uno|una) ", "", g)
            g = re.sub(r"^l'\s*", "", g)
            if g and len(g.split()) <= 3 and re.fullmatch(rf"[{LETTERS}' ]+", g) and g.split()[-1] not in FUNCTION:
                out.append(g)
        if out:
            break  # the first sense with an Italian word only: later senses are figurative or phrases
    return out


FUNCTION = set("a ad al da di de del della dei in con per su tra fra e ed o od che chi non si se ne ci vi "
               "come anche p ecc v cioè".split())


def main() -> None:
    raw = RAW.read_text(encoding="utf-8")
    ents = entries(body_lines(raw))
    theads, tpages = tess_heads()
    known = attested()
    ita = italian()
    parsed, by_head = [], {}
    for e in ents:
        m = HEAD.match(e)
        if not m:
            continue
        heads = [fold(m.group(1))] + ([fold(m.group(2))] if m.group(2) else [])
        rest = e[m.end():].lstrip(" |")
        mp = POS.match(rest)
        if " " in m.group(1) and not mp:
            continue  # `Olive conce, senza nocciolo.`: a two-word "head" with no part of speech is a phrase
        pos = mp.group(1).strip() if mp else ""
        body = rest[mp.end():] if mp else rest
        xref = None
        mx = (re.match(r"^\s*V[.,]\s*['’]?([A-Z][A-Za-z'’]+)", body) or
              re.match(r"^\s*V[.,]\s*['’]?([A-Z][A-Za-z'’]+)", rest))
        if mx and sum(c.isupper() for c in mx.group(1)) * 2 < len(mx.group(1)):
            mx = None  # `V. Abbabbiri` in running text, not a reference in capitals
        if mx:
            xref = fold(mx.group(1))
            gl = []
        else:
            gl = glosses_of(body)
        pos = re.sub(r"\s+", " ", pos.replace(",", ".").replace("$", "s").replace("5.", "s.").replace("adi.", "add.")
                     .replace("arv.", "avv.").replace("/.", "f.").replace("infr.", "intr.").replace("din.", "dim.")).strip()
        for head in heads:
            parsed.append((head, pos, gl, xref))
            if gl:
                by_head.setdefault(head, gl)
    rows, seen = [], set()
    kept = dropped_head = dropped_gloss = 0
    for head, pos, gl, xref in parsed:
        if xref:
            gl = by_head.get(xref, [])
        if not gl:
            continue
        if head not in theads and bare(head) not in known:
            dropped_head += 1
            continue
        good = [g for g in gl if all(w in ita or w.strip("'") in TESS_WORDS for w in g.replace("'", "' ").split())]
        dropped_gloss += len(gl) - len(good)
        if good:
            kept += 1
        for g in good:
            if (head, g) not in seen:
                seen.add((head, g))
                rows.append((head, g, "it", pos))
    with (HERE / "traina-1868-vocabolario.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(rows)
    print(len(parsed), "entries;", tpages, "Tesseract pages;", dropped_head, "dropped (head not confirmed);",
          dropped_gloss, "glosses dropped (not Italian);", len(rows), "rows,", len({r[0] for r in rows}), "headwords")


if __name__ == "__main__":
    main()
