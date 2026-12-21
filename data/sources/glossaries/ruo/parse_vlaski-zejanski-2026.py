#!/usr/bin/env python3
"""Vlaški/Žejanski/Istro-Romanian – Croatian Dictionary, https://vlaski-zejanski.com/en/rjecnik
(the electronic version of A. Kovačec, *Istrorumunjski-hrvatski rječnik (s gramatikom i tekstovima)*,
Pula 1998: 3,479 entries, Kovačec's transcription, Croatian glosses).

    raw/scrape-vlaski-zejanski/rjecnik-pNNN.html     the 348 listing pages, 10 entries each,
                                                    fetched 2026-12-20 (?p=1 ... ?p=348)

Each entry on the page is
    <h2>headword</h2> <span><p>forms in bold, labels, villages (Ž, J, S, N, B, K, G, Suc, Zank)</p></span>
    <p>meaning; meaning; <strong>example</strong> (village) - translation; v. <a>other</a>.</p>
Rows: the headword with each meaning, i.e. each ";"-separated piece of the text before the first
example (<strong>) or cross-reference ("v. <a>"). A piece that leads straight into a bold form with
no ";" ("zrak; u Ž najčešće <strong>zråc</strong>") is a note, not a meaning, and is dropped, and
so is a piece holding an example and its translation ("[ čúru-i̭ ] ... - [rešeto je] ...").
An entry with no meaning that points to one word only ("cås -u dvorod (S) - v. cåş") takes that
word's meanings.
Village sigla in brackets after a meaning are kept as the source prints them; hyphens left inside
Croatian words by the print's line breaks ("spava-nje", "zemalj-ska") are removed.
Part of speech from the labels: m, ž, s, dvorod, (mn.) -> noun; tr., itr., (i)tr., povr., bezl.
-> verb; pridj. -> adj; pril. -> adv; prijedl. -> prep; vezn. -> conj; zamj. -> pron;
broj -> num; uzv., čest. -> other.

    .venv/bin/python3 parse_vlaski-zejanski-2026.py
"""
import csv
import glob
import html
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw", "scrape-vlaski-zejanski")
OUT = os.path.join(HERE, "vlaski-zejanski-2026.tsv")

ITEM = re.compile(r'<h2>(.*?)</h2>\s*<span>(.*?)</span>\s*<div class="clearfix"></div>\s*(.*?)'
                  r'</div><!-- end of \.rjecnik-item', re.S)
POS = [(r"\b(?:tr|itr|\(i\)tr|povr|bezl)\.", "verb"), (r"\bpridj\.", "adj"), (r"\bpril\.", "adv"),
       (r"\bprijedl\.", "prep"), (r"\bvezn\.", "conj"), (r"\bzamj\.", "pron"), (r"\bbroj\b", "num"),
       (r"\b(?:uzv|čest)\.", "other"), (r"(?:^|[\s(,;])(?:m|ž|s|dvorod)(?=$|[\s),;.])", "noun")]


def text(fragment):
    t = re.sub(r"<[^>]+>", " ", fragment)
    t = html.unescape(t).replace("\xa0", " ")
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", t)).strip()


def pos_of(grammar_html):
    g = text(re.sub(r"<strong>.*?</strong>", " ", grammar_html, flags=re.S))
    for pat, val in POS:
        if re.search(pat, g):
            return val
    return ""


VILLAGE = r"(?:Ž|J|S|N|B|K|G|Suc|Zank)"


def split_top(t):
    """Split on ';' outside brackets."""
    out, depth, cur = [], 0, ""
    for c in t:
        depth += c in "([" and 1 or (c in ")]" and -1 or 0)
        if c == ";" and depth <= 0:
            out.append(cur)
            cur = ""
        else:
            cur += c
    out.append(cur)
    return out


def meanings(body_html):
    body = re.sub(r"^\s*<p>|</p>\s*$", "", body_html.strip())
    m = re.search(r"<strong>|<a\b|\bv\.\s*(?:<a|\()", body)
    head = body[:m.start()] if m else body
    stops_at_bold = bool(m) and body[m.start():].startswith("<strong>")
    head = text(head)
    pieces = [p.strip() for p in split_top(head)]
    if stops_at_bold and len(pieces) > 1 and pieces[-1]:
        pieces = pieces[:-1]                  # "u Ž najčešće" leading into a bold form
    # numbered senses run inline: "(upitna čestica) li. 2. (potvrdna čestica) da."
    pieces = [q for p in pieces for q in re.split(r"(?:^|(?<=[.)\s]))\s*\d+\.\s+", p)]
    out = []
    for p in pieces:
        p = p.strip()
        flat = p
        while re.search(r"\([^()]*\)", flat):
            flat = re.sub(r"\([^()]*\)", "", flat)
        if p.startswith("[") or re.search(r"\s-\s", flat):
            continue                          # an example with its translation, not a meaning
        p = re.sub(r"^(?:\(?(?:i\)?tr|itr|povr|bezl|pridj|pril|prijedl|vezn|zamj|uzv|čest)\.\s*)+", "", p)
        # a bracketed explanation with examples or a colon is a usage note, not part of the meaning
        p = re.sub(r"\s*\((?:[^()]|\([^()]*\))*(?: - |:)(?:[^()]|\([^()]*\))*\)", "", p)
        if p.count("(") > p.count(")"):
            p = p[:p.rindex("(")]
        p = re.sub(r"^\(?" + VILLAGE + r"(?:,\s*" + VILLAGE + r")*:\)?\s*", "", p)
        p = re.sub(r"\s*\bv\.\s*$", "", p)
        p = re.sub(r"^\d+\.\s*", "", p).strip(" .,:")
        p = re.sub(r"(?<=[a-zčćđšž])-(?=[a-zčćđšž])", "", p)     # the site's line-break hyphens: "spava-nje"
        if re.search(r"[^\W\d_]{2}", p):
            out.append(p)
    return out


LINK = re.compile(r'<a href="[^"]*link=[^"]*"[^>]*>(.*?)</a>', re.S)


def main():
    files = sorted(glob.glob(os.path.join(RAW, "rjecnik-p*.html")))
    entries = []
    for f in files:
        s = open(f, encoding="utf-8").read()
        for m in ITEM.finditer(s):
            links = [text(x) for x in LINK.findall(m.group(2) + m.group(3))]
            if re.search(r"\b(?:dat|akuz|gen|vok|lok|nenagl|nagl|part|imperat|imperf)\.|\boblik", text(m.group(2))):
                links = []        # an inflected form pointing to its lemma keeps no meaning of its own
            entries.append((text(m.group(1)), pos_of(m.group(2)), meanings(m.group(3)), links))
    first = {}
    for head, pos, ms, _ in entries:
        if ms and head not in first:
            first[head] = (pos, ms)
    rows, seen, via = [], set(), 0

    def add(head, g, pos):
        if (head, g) not in seen:
            seen.add((head, g))
            rows.append((head, g, "hr", pos))

    for head, pos, ms, links in entries:
        for g in ms:
            add(head, g, pos)
    # an entry with no meaning of its own that points to one other word ("cås -u dvorod (S) - v. cåş")
    # is a variant of it and takes its meanings; a list of pointers ("âlʼ ... v. i̭é, i̭å") is not
    for head, pos, ms, links in entries:
        if not ms and len(set(links)) == 1 and links[0] in first and links[0] != head:
            tpos, tms = first[links[0]]
            via += 1
            for g in tms:
                add(head, g, pos or tpos)
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(rows)
    print(f"{len(files)} pages, {len(entries)} entries ({len({e[0] for e in entries})} distinct headwords; "
          f"{via} take the meanings of the one word they point to); "
          f"{len(rows)} rows, {len({r[0] for r in rows})} headwords with a meaning -> {os.path.basename(OUT)}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
