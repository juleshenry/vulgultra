#!/usr/bin/env python3
"""dicod'Òc, the dictionaries of Lo Congrès permanent de la lenga occitana → headword–gloss tables.

`raw/scrape-dicodoc/{config}/{q}_{start}.html.gz` are the site's own search pages
(https://dicodoc.eu/oc/diccionaris?type=T&dic[0]=D&search_in=pseudo&q=Q&start=S), fetched
2026-12-20 by `crawl_dicodoc.py` (every two-character headword start, 25 rows a page). One result
row is one entry of one dictionary, the dictionary named in the row's last cell:

    <span class="ved"><span class="forme">abile</span>, <span class="forme">abila</span> (<span class="catgram">adj.</span>) / ...
    <li class="sense"><span class="translations"><span class="forme formentry formcit">habile</span> ...
    <ul class="ulre"><li class="re"><span class="ved">s’<span class="forme formre formved">adreitar</span> ...</span> :
        <span class="content"><span class="translations">se <span class="forme formre formcit">dresser</span>

Configs `oc-fr` (Occitan headword, French translations), `palay` and `tdf` (the historic
dictionaries of Palay and Mistral, digital versions): every form of the head (masculine and
feminine, and the `/`-separated variants) is a headword; each sense's translation text, split at
`;` into groups and each group at `,` (parentheses dropped), is a gloss; where the head has as
many forms as a group (`abile, abila` : `habile, habile`; `afiliado, afiliada` : `afiliat,
afiliada`) they pair by position (masculine with masculine), otherwise every form with every gloss. A sub-entry (`li.re`, an expression or the
pronominal verb) of at most three words is a headword with its own translations. `variantas : X`
adds X as a headword with the entry's glosses; an entry whose only sense is `cf. : X` takes X's
glosses from the same dictionary. Configs `es-oc`, `ca-oc-aranes`, `fr-oc-lemosin`,
`fr-oc-auvern` (head in Spanish, Catalan or French, one Occitan variety per crawl): reversed, so the
Occitan translation is the headword and the source-language head the gloss.

Tables by lect and variety:

    oc/dicodoc-2026-lengadocian.tsv   oc-fr rows of Laux and Lagarde
    oc/dicodoc-2026-provencau.tsv     oc-fr rows of CREO (Provençal)
    oc/dicodoc-2026-vivaroaupenc.tsv  oc-fr rows of Grange (Vivaro-Alpine)
    oc/dicodoc-2026-lemosin.tsv       fr-oc-lemosin (Lexic lemosin, Lo Basic), reversed
    oc/dicodoc-2026-auvernhat.tsv     fr-oc-auvern (Omelhièr, Lo Basic), reversed
    oc/dicodoc-2026-tdf.doubtful.tsv  Mistral, Lou Tresor dóu Felibrige (Provençal headwords, Mistral's spelling)
    gsc/dicodoc-2026-gascon.tsv       oc-fr rows of Per Noste and Rei Bèthvéder
    gsc/dicodoc-2026-aranes.tsv       es-oc (Vergés) and ca-oc-aranes, reversed
    gsc/dicodoc-2026-palay.tsv        Palay, Dictionnaire du béarnais et du gascon modernes

Capitalised headwords (names) are left out.

    python3 data/sources/glossaries/oc/parse_dicodoc-2026.py [oc|gsc]
"""

from __future__ import annotations

import csv
import gzip
import html
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-dicodoc"
TABLES = {
    "lengadocian": "oc", "provencau": "oc", "vivaroaupenc": "oc", "lemosin": "oc", "auvernhat": "oc", "tdf": "oc",
    "gascon": "gsc", "aranes": "gsc", "palay": "gsc",
}
# reversed configs: crawl folder -> (table, gloss language)
REVERSED = {"es-oc": ("aranes", "es"), "ca-oc-aranes": ("aranes", "ca"),
            "fr-oc-lemosin": ("lemosin", "fr"), "fr-oc-auvern": ("auvernhat", "fr")}
# dictionary name in a row (or the variety's value in the query) -> table
BY_SOURCE = {
    "Per Noste": "gascon", "Rei Bèthvéder": "gascon", "Laux": "lengadocian", "Lagarde": "lengadocian",
    "CREO": "provencau", "Grange": "vivaroaupenc",
}
ROW = re.compile(r'<div class="row row[AB]">(.*?)<div class="col-md-2 px-3 py-2">([^<]*)</div></div>', re.S)
# The historic dictionaries (Palay, Mistral) come as plain text in three cells: the head with its
# variants and their places, the part of speech, and a French definition with the examples in <i>.
DEF_ROW = re.compile(r'<div class="row row[AB]" ?>\s*<div class="col-md-3 px-3 py-2 glossterm">(.*?)</div>'
                     r'<div class="col-md-1 px-3 py-2 genregram">(.*?)</div>'
                     r'<div class="col-md-6 px-3 py-2 dicodoc_definition">(.*?)</div>'
                     r'<div class="col-md-2 px-3 py-2">(.*?)</div></div>', re.S)


def text(s: str) -> str:
    s = re.sub(r'\(<span class="catgram">.*?</span>\)', " ", s, flags=re.S)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ").replace(" ’", "’").replace("’ ", "’")
    s = re.sub(r"(?i)\b(s|l|d|m|t|n|c|j|qu|lorsqu|puisqu|jusqu)' (?=\w)", r"\1'", s)  # `s' abausar` (tags split it)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"(\w) -(?=(?:se|s|me|te|mos|vos|ne|ac|en|lo|la|les|li|nos|vos)\b)", r"\1-", s)
    return unicodedata.normalize("NFC", s)


def groups(s: str) -> list[list[str]]:
    """Translation text -> groups split at `;`, each a list of the forms split at `,` (masculine,
    feminine): `ahilhat, ahilhada ; aderent, aderenta`."""
    s = re.sub(r"\([^()]*\)", " ", s)
    out = []
    for part in s.split(";"):
        forms = []
        for g in part.split(","):
            g = re.sub(r"\s+", " ", g).strip(" .:")
            if g and re.search(r"[^\W\d_]", g):
                forms.append(g)
        if forms:
            out.append(forms)
    return out


def pairs(heads: list[str], group: list[str]):
    """Heads pair with a group's forms by position (masculine with masculine) when the heads are
    the group's length or a multiple of it (`autorisaire, autorisarèla / autorizaire,
    autorizarèla` : `celui qui autorise, celle qui autorise`); else all with all."""
    if len(heads) > 1 and len(group) > 1 and len(heads) % len(group) == 0:
        return [(h, group[i % len(group)]) for i, h in enumerate(heads)]
    return [(h, g) for h in heads for g in group]


def split(s: str) -> list[str]:
    out = []
    s = re.sub(r"\([^()]*\)", " ", s)
    for g in re.split(r"[;,]", s):
        g = re.sub(r"\s+", " ", g)
        g = g.strip(" .:")
        if g and re.search(r"[^\W\d_]", g):
            out.append(g)
    return out


def span(block: str, cls: str) -> list[str]:
    """Contents of every <span class="cls"> in block, nested spans included."""
    out = []
    for m in re.finditer(r'<span class="%s">' % re.escape(cls), block):
        depth, i = 1, m.end()
        for t in re.finditer(r"<span\b[^>]*>|</span>", block[i:]):
            depth += 1 if t.group(0) != "</span>" else -1
            if depth == 0:
                out.append(block[i:i + t.start()])
                break
    return out


def unsentence(s: str) -> str:
    """An example phrase's sentence capital (`Fiebre aftosa : frèbe aftosa`) is dropped."""
    return s[0].lower() + s[1:] if s[:1].isupper() and s[1:] == s[1:].lower() and len(s.split()) > 1 else s


def parse_row(cell: str):
    """-> heads, pos, glosses, subentries [(head, glosses)], variants, cf"""
    left, _, right = cell.partition('<div class="col-md-8 px-3 py-2">')
    ved = (span(left, "ved") or [""])[0]
    heads = [text(h) for h in re.findall(r'<span class="forme">(.*?)</span>', ved)]
    if len(heads) == 1:  # `s’adonar a`, `los annals`: the whole head, not only its marked word
        whole = text(ved)
        if whole != heads[0] and "/" not in whole and "," not in whole:
            heads = [whole]
    pos = " ".join(text(p) for p in re.findall(r'<span class="catgram">(.*?)</span>', ved)[:1])
    right_main = re.sub(r'<ul class="ulre">.*?</ul>', " ", right, flags=re.S)
    glosses, variants, cf = [], [], []
    for sense in span(right_main, "translations"):
        if "formcit formxr" in sense or "formxr formcit" in sense:
            continue
        glosses += groups(text(sense))
    for xr in span(right_main, "xr"):
        lbl = text((span(xr, "lbl") or [""])[0])
        forms = [text(f) for f in re.findall(r'<span class="forme (?:formcit formxr|formxr formcit)">(.*?)</span>', xr)]
        if lbl.startswith("variant"):
            variants += forms
        elif lbl == "cf.":
            cf += forms
    subs = []
    for re_ in re.findall(r'<li class="re">(.*?)</li>', right, re.S):
        rv = (span(re_, "ved") or [""])[0]
        rhead = text(rv)
        rtr = []
        for t in span(re_, "translations"):
            rtr += groups(text(t))
        if rhead and rtr and len(rhead.split()) <= 3:
            subs.append((unsentence(rhead), [[unsentence(g) for g in grp] for grp in rtr]))
    return heads, pos, glosses, subs, variants, cf


DEF_LABEL = re.compile(r"^(?:au |Au )?(?:fig|Fig|néol|Néol|t\. de \w+|péj|fam|Fam|vx|Vx)\.\s*")
DEF_NOISE = re.compile(r"^(?:au fig|fig|dans (?:le|la|l'|les)\b|soit\b|se dit\b|en parlant\b|t\. |syn\b|var\b|prend\b|l'|onomatop|terme enfantin|(?:adv|etc|litt|c|cf|pl|sm|sf|adj|v|s|dim|fréq|augm|péj)$)", re.I)
CUT_END = re.compile(r"\b(?:de|des|du|à|au|aux|la|le|les|l'|d'|un|une|par|en|et|ou|pour|avec|sur|dans|que|qui)$")


def parse_def_row(term: str, pos: str, definition: str):
    """Palay's `plouje, pléjo (G.); pluye (L.)` | `sf.` | `– Pluie. <i>Grane plouje</i>, ...` ->
    heads (every spelling, the places dropped; Palay's endings alone, `-e`, are left out), pos,
    glosses: the definition's first sentence up to the first example (in <i>), labels (`Au fig.`)
    dropped, split at `;` and `,`. A gloss cut short by an example (`serrer à l'aide des`), a
    pointer (`V. ...`) or a label left alone (`dans le G.`) is dropped."""
    heads = []
    for x in re.split(r"[;,]| ou ", re.sub(r"\([^()]*\)", " ", term)):
        h = re.sub(r"\s+(?:sm|sf|s|adj|v)$", "", text(x).strip(" .-!?")).strip(" .-!?")
        if h and not text(x).startswith("-"):
            heads.append(h)
    d = re.sub(r"<i>.*?</i>", " … ", definition, flags=re.S)
    d = DEF_LABEL.sub("", text(d).lstrip("–- ").strip())
    if re.match(r"(?:V\.|Voy\.|N\. de|Onom\.|Cf\.)", d):
        return heads, text(pos), []
    first = re.split(r"(?<!\b[A-Za-z])\.\s|…|:|\s[vV]\.\s", d + " ")[0].split("(")[0]
    out = []
    for grp in groups(first):
        keep = []
        for g in grp:
            g = g if len(g.split()) > 1 and not g[:1].isupper() else g[:1].lower() + g[1:]
            g = re.sub(r"\s+(?:sm|sf|s|adj|v|adv)$", "", unsentence(g)).rstrip("- ")
            if len(g.split()) <= 8 and not g.startswith("-") and not DEF_NOISE.match(g) and not CUT_END.search(g):
                keep.append(g)
        if keep:
            out.append(keep)
    return heads, text(pos), out


TDF_POS = re.compile(r"(?:^|[\s,])((?:s\.\s?[mf]\.|adj\.|adv\.|conj\.|prép\.|interj\.|pron\.|art\.|[vVyY]\.\s?(?:a\.|n\.|r\.|intr\.|tr\.))(?:\s?(?:et|des 2 g\.|s\.|n\.|r\.|a\.|pl\.|[mf]\.))*)\s")
TDF_CAPS = re.compile(r"(?<![\w'’])([A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ'’-]*[A-ZÀ-ÖØ-Þ])(?![\w'’])")


def parse_tdf_row(term: str, definition: str):
    """Mistral's Tresor dóu Felibrige as dicod'Òc gives it, the OCR of the printed page:
    `MAU, MA MAL, MALE MAR` | `(d.), (1.), (a. lim.), ALO, ARO (rom. mau, mal, ... lat. malus),
    adj. Mauvais, aise, méchant, ante, violent, ente, v. catiéu, marrit; fort, orte, ...`.
    Heads: every word in capitals before the part of speech (the head and its variants; the
    places and the etymology, in brackets, dropped). Glosses: the first three senses (split at
    `;`), each split at `,`; Mistral's feminine endings (`aise` after `Mauvais`), pointers to other
    entries (`v. catiéu`) and later words of a pointer are dropped. Names (`n. de l.`, `n. p.`)
    give none. The OCR garbles some heads, so the table is kept as doubtful."""
    d = html.unescape(re.sub(r"<[^>]+>", " ", definition.split("</p>")[0]))
    whole = text(html.unescape(re.sub(r"<[^>]+>", " ", term))) + " " + re.sub(r"\s+", " ", d)
    flat = whole
    for _ in range(4):
        flat = re.sub(r"\([^()]*\)", " ", flat)
    m = TDF_POS.search(flat)
    if not m:
        return [], "", []
    heads = [h.lower() for h in TDF_CAPS.findall(flat[:m.start()]) if len(h) >= 2]
    rest = flat[m.end():].strip()
    if re.match(r"(?:n\.\s?(?:de|p)\b|nom de)", rest):
        return heads, m.group(1), []
    out = []
    for sense in re.split(r";|\.\s(?=[A-Z])", rest)[:3]:
        keep, prev = [], ""
        for t in sense.split(","):
            t = re.sub(r"\s+", " ", t).strip(" .:-")
            if not t or re.match(r"(?:v|y|R|cf)\.(?:\s|$)", t) or prev.startswith("v."):
                prev = t if t.startswith(("v.", "y.")) else prev
                continue
            single = " " not in t
            if single and prev and len(t) <= 6 and (t[:2] in prev[-4:] or t[0] == prev[-1]):
                continue
            t = t[:1].lower() + t[1:] if t[:1].isupper() and t[1:2].islower() else t
            place = re.match(r"(?:en|à|dans|la|le|les|l’|l')\s?[A-ZÉ]|.*\bnoms? de fam|en parlant\b|[a-z]\.[a-z]|[a-z]\.$", t)
            if 0 < len(t.split()) <= 6 and not place and not re.search(r"[0-9()=]", t):
                keep.append(t)
            prev = t
        if keep:
            out.append(keep)
    return heads, m.group(1), out


def ok_head(h: str) -> bool:
    return bool(h) and not h[0].isupper() and len(h.split()) <= 3 and re.search(r"[^\W\d_]", h) is not None \
        and not re.search(r"[0-9()\[\]=/]", h)


def main() -> None:
    want = sys.argv[1] if len(sys.argv) > 1 else "oc"
    tables: dict[str, list] = {t: [] for t, lect in TABLES.items() if lect == want}
    seen = set()

    def add(table, head, gloss, lang, pos):
        head = re.sub(r"\s*\{.*$", "", head).strip()
        if table not in tables or not ok_head(head) or not gloss:
            return
        key = (table, head, gloss, lang)
        if key not in seen:
            seen.add(key)
            tables[table].append((head, gloss, lang, pos))

    for conf in ("oc-fr", "palay", "tdf", *REVERSED):
        d = RAW / conf
        if not d.exists():
            continue
        lang = REVERSED[conf][1] if conf in REVERSED else "fr"
        rows, seen_rows = [], set()
        for path in sorted(d.glob("*.html.gz")):
            page = gzip.open(path).read().decode("utf-8", "replace")
            for cell, source in ROW.findall(page):
                source = html.unescape(source).strip()
                if (cell, source) in seen_rows:
                    continue
                seen_rows.add((cell, source))
                rows.append((parse_row(cell), source))
            for term, pos, definition, source in DEF_ROW.findall(page):
                if (term, definition) in seen_rows:
                    continue
                seen_rows.add((term, definition))
                heads, pos, glosses = parse_tdf_row(term, definition) if conf == "tdf" \
                    else parse_def_row(term, pos, definition)
                rows.append(((heads, pos, glosses, [], [], []), text(source)))
        if conf not in REVERSED:
            gl_by_head = {}
            for (heads, pos, glosses, subs, variants, cf), source in rows:
                for h in heads:
                    if glosses:
                        gl_by_head.setdefault((source, h), (pos, glosses))
            for (heads, pos, glosses, subs, variants, cf), source in rows:
                table = conf if conf in ("palay", "tdf") else BY_SOURCE.get(source)
                if not table:
                    continue
                if not glosses:
                    for x in cf:
                        pos2, glosses = gl_by_head.get((source, x), (pos, []))
                        if glosses:
                            break
                for grp in glosses:
                    for h, g in pairs(heads, grp):
                        add(table, h, g, lang, pos)
                    for v in variants:
                        for g in grp:
                            add(table, v, g, lang, pos)
                for rh, rg in subs:
                    for grp in rg:
                        for g in grp:
                            add(table, rh, g, lang, "")
        else:
            # source-language head; the Occitan translations are the forms (one variety per crawl)
            table = REVERSED[conf][0]
            for (heads, pos, glosses, subs, variants, cf), source in rows:
                for grp in glosses:
                    for h, oc in pairs(heads, grp):
                        add(table, oc, h, lang, "")
                for rh, rg in subs:
                    for grp in rg:
                        for oc in grp:
                            add(table, oc, rh, lang, "")
    out_dir = HERE if want == "oc" else HERE.parent / want
    for table, rows in tables.items():
        if not rows:
            continue
        path = out_dir / (f"dicodoc-2026-{table}.doubtful.tsv" if table == "tdf" else f"dicodoc-2026-{table}.tsv")
        with path.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            w.writerow(["headword", "gloss", "gloss_lang", "pos"])
            w.writerows(rows)
        print(path.relative_to(HERE.parent), len(rows), "rows,", len({r[0] for r in rows}), "headwords")


if __name__ == "__main__":
    main()
