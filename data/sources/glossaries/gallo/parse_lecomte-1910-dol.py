#!/usr/bin/env python3
"""Lecomte, *Le parler dolois* (1910) -> headword-gloss table.

C. Lecomte, Le parler dolois: étude et glossaire des patois comparés de
l'arrondissement de Saint-Malo, Paris 1910 (archive.org item
leparlerdolois00lecouoft; NOT_IN_COPYRIGHT). Two OCR readings of the glossary
(PDF pages 47-220, "Abaisse" to "Zigzag") are read:
  * raw/leparlerdolois00lecouoft_djvu.txt, archive.org's text (ABBYY);
  * ocr/lecomte-1910_tesseract-fra.txt, Tesseract 5 (fra) on the 300 dpi
    scans, made by ocr_lecomte-1910-dol.py.

An entry starts a line: `*Headword, pos., gloss. = etymology || comparisons`
(the asterisk marks words the author found in no other glossary) or
`Headword p. french` ("Accreire p. accroire": the local form of a French
word). The gloss is the text after the part of speech up to the first full
stop, "=" or "||"; bracketed remarks are cut; glosses that only send elsewhere
("Voir ...", "V. ...") are dropped. Numbered senses "1° v. a., agonir ...
2° v. n., salir" give one row each. "(s')", "(d')", "(en)" marks are taken
off the headword, which is lower-cased; spelling is not repaired.

Both readings misread a printed initial G as C ("Cuimer" among the G words):
a headword whose initial differs from that of most of its ten neighbours in
the alphabetical sequence, and differs only as C/G, I/l, etc., gets the
neighbours' initial.

Merging: a headword is kept only when both readings have it (letter for
letter, after the fix above): two OCR engines agree on the spelling. Glosses
with OCR debris or that end in a function word (cut at a page end) are
dropped. Of the
two glosses the one with the larger share of known French words (the
Tesseract French word list ocr/french-wordlist_tessdata-fra.txt and
data/sources/frequency/fr_50k.txt) is taken, and it must be at least 75 %
known words.

    python3 parse_lecomte-1910-dol.py
"""
from __future__ import annotations

import collections
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ABBYY = HERE / "raw" / "leparlerdolois00lecouoft_djvu.txt"
TESS = HERE / "ocr" / "lecomte-1910_tesseract-fra.txt"
WORDLISTS = [HERE / "ocr" / "french-wordlist_tessdata-fra.txt", HERE.parents[1] / "frequency" / "fr_50k.txt"]
OUT = HERE / "lecomte-1910-dol.tsv"

UP = "A-ZÀ-ÖØ-ÞŒ"
LOW = "a-zà-öø-ÿœ"
WORD = rf"[{UP}][{LOW}'’\-]+(?:[ -][{LOW}'’\-]+){{0,3}}"
POS = (r"(?:(?:n|II|ii|u|11|1)\.\s*(?:[mfItl1'’!\[]|m1|in|M|111)\.{0,3}…?(?:\s*(?:et\s*[mf]\.\s*)?p[il1L]\.?)?|"
       r"n\.\s*p[il1]\.|n\.|adj\.|nilj\.|adv\.|v\.\s*\[?[anpà]r?\.?|v\.\s*pron\.|loc\.\s*\w+\.?|"
       r"interj\.|prép\.|conj\.|pron\.|excl\.)")
LEAD = r"^[*'\"^\\`’‘]*\s*"
ENTRY = re.compile(rf"{LEAD}(?P<hw>{WORD})(?:\s*\((?:s'|s’|d'|d’|en|se)\))?\s*,\s*(?P<pos>{POS})\s*,?\s*(?P<rest>.*)$")
POUR = re.compile(rf"{LEAD}(?P<hw>{WORD})\s+p\.\s+(?P<fr>[{LOW}'’\- ]+?)\s*(?:[.=(]|$)")
SENSES = re.compile(r"\s(?:\d|l|I)°\s")
CONFUSABLE = [set("CG"), set("Il"), set("IJ"), set("OQ"), set("EF"), set("PR")]


def blocks(path: Path, first: str, last: str):
    """Entry-sized blocks: a line that starts an entry opens a block, the following lines
    up to a blank line or the next entry are added to it."""
    text = path.read_text(encoding="utf-8")
    start = text.index(first)
    end = text.index("\n", text.index(last))
    cur: list[str] = []
    for line in text[start:end].replace("\f", "\n").split("\n"):
        line = unicodedata.normalize("NFC", line.strip())
        if not line or line.startswith("===") or re.match(r"^[—\-_ .]*\d+[ —\-_.]*$", line):
            if cur:
                yield " ".join(cur)
                cur = []
            continue
        if ENTRY.match(line) or POUR.match(line):
            if cur:
                yield " ".join(cur)
            cur = [line]
        elif cur:
            cur.append(line)
    if cur:
        yield " ".join(cur)


def clean_gloss(text: str) -> str:
    text = re.sub(r"\([^)]*\)", " ", text)
    if re.match(r"\s*(?:Voir|V\.|Cf\.|Var\.)", text):
        return ""
    text = re.split(r"\s(?:=|\|\||Il|Cf\.|V\.)\s|\.(?:\s|$)|;\s*\|\|", text, maxsplit=1)[0]
    text = re.sub(r"(\w)- (\w)", r"\1\2", text)  # line-end hyphenation: "ser- vant"
    text = re.sub(r"^(?:[^\w(]+|\w{1,2}[.,…]+\s*)+", "", " ".join(text.split()))  # "|? ", "T., ", "ni., "
    text = re.sub(r"\s*[\[\]\\|{}«»(]+.*$", "", text)  # OCR debris and open brackets to the end
    text = text.strip(" ,;:.…!")
    words = re.findall(r"\w+", text)
    if not any(len(w) >= 3 for w in words) and not (len(words) == 1 and len(words[0]) == 2) or re.match(r"(?:ce|le) (?:verbe|mot|terme)\b", text, re.I):
        return ""  # "cl n" (OCR debris); "Ce verbe a trois sens différents" (an introduction, not a gloss)
    return text


def entries(path: Path, first: str, last: str):
    """[(headword, pos, [glosses])] in book order."""
    out = []
    for block in blocks(path, first, last):
        block = " ".join(block.split())
        m = ENTRY.match(block)
        if m:
            rest = m.group("rest")
            senses = SENSES.split(" " + rest) if SENSES.search(" " + rest) else [rest]
            glosses = []
            for sense in senses:
                sense = re.sub(rf"^\s*{POS}\s*,?\s*", "", sense.strip())
                gloss = clean_gloss(sense)
                if len(gloss) > 2:
                    glosses.append(gloss)
            out.append([m.group("hw"), " ".join(m.group("pos").split()), glosses])
            continue
        m = POUR.match(block)
        if m:
            out.append([m.group("hw"), "", [m.group("fr").strip()]])
    # repair initials against the alphabetical neighbourhood
    initials = [e[0][0] for e in out]
    for i, e in enumerate(out):
        window = initials[max(0, i - 5):i] + initials[i + 1:i + 6]
        if not window:
            continue
        letter, n = collections.Counter(window).most_common(1)[0]
        if letter != e[0][0] and n >= 7 and any({letter, e[0][0]} == pair for pair in CONFUSABLE):
            e[0] = letter + e[0][1:]
    return out


def known_words():
    words = set()
    for path in WORDLISTS:
        for line in path.read_text(encoding="utf-8").split("\n"):
            if line.strip():
                words.add(line.split()[0].lower())
    return words


def score(gloss: str, words: set) -> float:
    tokens = [t for t in re.findall(rf"[{LOW}{UP}]+", gloss.lower()) if len(t) > 1 or t in "aày"]
    if not tokens or re.search(r"[|\[\]\\{}<>«»0-9^;)(]", gloss):
        return 0.0
    if re.search(r"\b(?:de|d'un|d'une|d'|et|à|le|la|les|du|des|un|une|en|ou|pour|par|sur|l'|que|qui)$", gloss):
        return 0.0  # cut short at a line or page end
        return 0.0
    return sum(t in words for t in tokens) / len(tokens)


def canonical_pos(pos: str) -> str:
    """The OCR'd part of speech, normalised ("n. [. pl." -> "n. f. pl.")."""
    p = pos.replace(" ", "")
    if not p:
        return ""
    if p.startswith("v"):
        return {"a": "v. a.", "à": "v. a.", "n": "v. n.", "p": "v. pr."}.get(p[2:3], "v.")
    for prefix, name in (("adj", "adj."), ("nilj", "adj."), ("adv", "adv."), ("loc", "loc."), ("interj", "interj."),
                         ("prép", "prép."), ("conj", "conj."), ("pron", "pron."), ("excl", "excl.")):
        if p.startswith(prefix):
            return name
    tail = re.sub(r"^(?:n|II|ii|u|11|1)\.", "", p)
    plural = " pl." if re.search(r"p[il1L]\.?$", tail) else ""
    tail = re.sub(r"p[il1L]\.?$", "", tail).replace("et", "")
    if not tail.strip(".…"):
        return "n." + plural
    return ("n. m." if tail[0] in "mM" or tail.startswith(("in", "111")) else "n. f.") + plural


def key(head: str) -> str:
    return head.lower().replace("’", "'")


def main() -> None:
    words = known_words()
    abbyy = entries(ABBYY, "Accouvassée,", "*Zigzag,")
    tess = entries(TESS, "=== page 47 ===", "=== page 220 ===")
    tess_by = collections.defaultdict(list)
    for head, pos, glosses in tess:
        tess_by[key(head)].append((pos, glosses))
    rows, seen = [], set()
    agreed = 0
    for head, pos, glosses in abbyy:
        other = tess_by.get(key(head))
        if not other:
            continue
        agreed += 1
        t_pos, t_glosses = other[0]
        # pair senses in order; take the better-scored reading of each
        n = max(len(glosses), len(t_glosses))
        for i in range(n):
            cands = [g for g in (glosses[i] if i < len(glosses) else None,
                                 t_glosses[i] if i < len(t_glosses) else None) if g]
            best = max(cands, key=lambda g: (score(g, words), -len(g)))
            if score(best, words) < 0.75:
                continue
            word = key(head)
            word = word[0].lower() + word[1:]
            if (word, best) in seen:
                continue
            seen.add((word, best))
            rows.append((word, best, canonical_pos(pos) or canonical_pos(t_pos)))
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for word, gloss, pos in rows:
            fh.write(f"{word}\t{gloss}\tfr\t{pos}\n")
    print(f"ABBYY {len(abbyy)} entries, Tesseract {len(tess)}, headwords agreed {agreed}")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
