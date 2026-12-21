#!/usr/bin/env python3
"""DTW, "Li Diccionaire di Tot l' Walon" (Motî walon-francès, dtw.walon.org) -> headword/gloss table.

Input: raw/scrape-dtw.walon.org/*.html.gz, the result pages fetch_dtw-2026.py saved
(https://dtw.walon.org/index.php?query=...&type=mot, December 2026). The DTW gathers
about 36,000 entries from many Walloon dictionaries (Liège, Namur, Charleroi, Verviers,
Ardenne ...) under one normalised spelling (rifondou walon); each entry names its sources
(`Trové dins: boudrikèt [E1]`) and has an ID. Pages overlap: an entry is read once.

An entry: `<h3>headword[, feminine]</h3>headword (pos) [(labels)] gloss. <i>examples</i> ...`,
or with senses `<b>• 1.</b> gloss. <b>• 2.</b> gloss.`, or with Roman-numbered parts
(`I. (v.c.) conserver. II. (si ~) (v.pr.) se garder ...`). Rows: headword = the first
form of the <h3> (the masculine), gloss = the first sentence of each sense (up to the
first `.`, `;` before an example, `(sin.`, `(rl a`, `Waitîz a`), with labels such as
`(t. médical)` and `(arch.)` removed; senses whose gloss is empty or is a cross-reference
(`vey ...`, `loukîz ...`) are skipped. pos from the DTW code: (o.n.)/(f.n.) noun,
(v.c.)/(v.s.)/(v.pr.) verb, (addj.) adj, (adv.) adv, (inter.) intj, (prep.) prep.

    python3 parse_dtw-2026.py
"""
from __future__ import annotations

import glob
import gzip
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-dtw.walon.org"
OUT = HERE / "dtw-2026.tsv"

ENTRY = re.compile(r"<h3>(.*?)</h3>(.*?)\(ID: (\d+)\)", re.S)
POS = {"o.n.": "noun", "f.n.": "noun", "o.f.n.": "noun", "n.": "noun", "v.c.": "verb", "v.s.": "verb",
       "v.pr.": "verb", "v.": "verb", "addj.": "adj", "adv.": "adv", "inter.": "intj", "prep.": "prep",
       "pron.": "pron", "conj.": "conj", "limer.": "num", "nombe": "num"}


def text(fragment: str) -> str:
    fragment = re.sub(r"<i>.*?</i>", " \u0001 ", fragment, flags=re.S)       # examples -> a stop mark
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    return " ".join(html.unescape(fragment).replace("\xa0", " ").split())


def senses(body: str):
    """(pos, gloss text) for each numbered sense of each Roman-numbered part."""
    body = re.split(r"<p>\s*Trové dins|<br>\s*Waitîz a|Famile\s*:", body)[0]
    parts = re.split(r"<b style='font-size:1.5em'>[IVX]+</b><b>\.</b>", body)
    for part in parts:
        t = text(part)
        m = re.search(r"\(((?:[a-z]+\.)+)\)", t)
        pos = POS.get(m.group(1), "") if m else ""
        chunks = re.split(r"•\s*\d+\s*\.", t)
        if len(chunks) > 1:
            chunks = chunks[1:]
        for chunk in chunks:
            yield pos, chunk


def gloss_of(chunk: str) -> str:
    chunk = chunk.split("\u0001")[0]                                       # stop at the first example
    chunk = re.sub(r"\((?:sin|syn|rl a|ripontrece|v\.|vey|loukîz|fr\.|wall\.)[^)]*\)?", " ", chunk)
    chunk = re.sub(r"\((?:[^()]*\.)\)", " ", chunk)                          # (o.n.) (addj.) (t. médical) (arch.)
    chunk = re.sub(r"\(si ~\)|\(s' ~\)|\(~\)", " ", chunk)
    gloss = re.split(r"(?<=[\w)])\.(?:\s|$)|;\s|\s»\s|Waitîz a", chunk)[0]
    gloss = " ".join(gloss.split()).strip(" .,;:»")
    gloss = re.sub(r"^(?:u\s+\S+(?:\s+|$)|(?:vi|vt|vpr|nm|nf|adj|adv)\s+(?=\S))", "", gloss)   # "u -resse caqueteur", "vi Balancer"
    gloss = re.sub(r"^\S*\(\w+\)\S*\s+", "", gloss)                     # a variant spelling first: `r(i)gonfelmint regonflement`
    gloss = re.sub(r"\s*\([^)]*$", "", gloss).strip(" ,")                   # an unclosed bracket at the cut
    if re.fullmatch(r"(?:pp|pr|inf|part|ppr)\.?", gloss) or "__" in gloss or gloss.startswith("*"):
        return ""
    if not re.search(r"[a-zà-ÿ]{2}", gloss) or re.match(r"(?i)(vey|loukîz|waitîz|sin\b|rl a)", gloss) \
            or len(gloss) > 160 or "---" in gloss:
        return ""
    if gloss[:1].isupper() and gloss[1:2].islower():
        gloss = gloss[0].lower() + gloss[1:]
    return gloss


def main() -> None:
    seen_ids, rows, seen = set(), [], set()
    for path in sorted(glob.glob(str(RAW / "*.html.gz"))):
        page = gzip.open(path, "rt", encoding="utf-8", errors="replace").read()
        for head, body, ident in ENTRY.findall(page):
            if ident in seen_ids:
                continue
            seen_ids.add(ident)
            head = unicodedata.normalize("NFC", html.unescape(re.sub(r"<[^>]+>", "", head))).strip()
            word = re.split(r",\s*|\s+u\s+|\s*/\s*", head)[0].strip(" *")   # "anichaedje u anichtaedje"
            word = re.sub(r"\s*\([^)]*\)?\s*$", "", word)
            if not word or len(word) > 40 or re.search(r"[0-9<>=()]", word) or word.endswith("-") or word.startswith("-"):
                continue
            # the body starts with the headword again: drop it before reading the gloss
            body = re.sub(r"^\s*" + re.escape(html.escape(word, quote=False)) + r"(?:,\s*-?[^\s(<]+)?", "", body.strip())
            body = re.sub(r"^\s*" + re.escape(word) + r"(?:(?:,|\s+u|\s*/)\s*-?[^\s(<]+)*", "", body)
            for pos, chunk in senses(body):
                gloss = gloss_of(chunk)
                if gloss and (word, gloss) not in seen:
                    seen.add((word, gloss))
                    rows.append((word, unicodedata.normalize("NFC", gloss), pos))
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for word, gloss, pos in rows:
            fh.write(f"{word}\t{gloss}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords, {len(seen_ids)} entries read")


if __name__ == "__main__":
    main()
