#!/usr/bin/env python3
"""DÉRom (Buchi & Schweickard eds., Dictionnaire Étymologique Roman, ATILF 2008-) → one table per lect.

Reads the articles `fetch_derom.py` saved in `raw/scrape-derom/articles/` (HTML, ISO-8859-1,
untouched). An article gives a reconstructed Proto-Romance etymon, then, section by
section, the daughters' reflexes:

    */{b}ˈann‑u{/b}/ > {b}sard.{/b} {i}ánnu{/i} s.m. « durée …, an » (sources), {b}dacoroum.{/b} {i}an{/i} (…), …

Each `{b}label.{/b}` names a language (a region after it, "gasc. mérid.", "cat. centr.",
is its language's, except Italian's "it. sept./mérid./dial.", which are dialects;
`{b}fod.{/b}/{b}gherd.{/b}` is both); the italic words after it are its forms; a
gloss `« … »` right after a language's forms is that form's own meaning ("id." in it
is the gloss before). A form with no gloss of its own has the section's meaning: the
one in the bold heading right before the section (the etymon's, `*/ˈlaur‑u/ s.m. « … »`,
or a sense's, `I. Sens « douleur physique »`), in the words of the first form that
restates it (« …, laurier »); where the heading gives none (`I.1. Verbe plein`), the
section's first gloss. So sard. lavru « stramoine » under */ˈlaur‑u/ keeps its own
sense and does not pass it on to the forms after it.
Everything in brackets (sources, dates, old spellings, inflected forms) is dropped,
except inside a gloss, where brackets are the gloss's own ("(qn)", "(Laurus nobilis L.)");
`˹ ˺` (a form standing for a dialect type) is dropped from the form; `a/b` gives
two forms. The commentary after "Commentaire" is not read. The written Latin
correlate the commentary names ("Le corrélat du latin écrit, annus") is the
`latin_etymon`.

Writes `../{lect}/derom-2026.tsv` and, for forms labelled as old (afr., aesp., …),
`../{lect}/derom-2026-old.tsv`; columns `headword gloss gloss_lang pos latin_etymon`,
gloss in French.

    python3 data/sources/glossaries/cross-lect/parse_derom.py
"""

from __future__ import annotations

import csv
import html
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-derom" / "articles"
OUT = HERE.parent
NAME = "derom-2026"

LABELS = {
    "it.": ["it"], "occit.": ["oc"], "occit. orient.": ["oc"], "cat.": ["ca"], "frioul.": ["fur"], "carn.": ["fur"],
    "ast.": ["ast"], "dacoroum.": ["ro"], "dacoroum. pop.": ["ro"], "transylv.": ["ro"], "gasc.": ["gsc"],
    "esp.": ["es"], "romanch.": ["rm"], "surs.": ["rm"], "bas-engad.": ["rm"], "haut-engad.": ["rm"],
    "sard.": ["sc"], "aroum.": ["rup"], "fr.": ["fr"], "frpr.": ["frp"], "frpr. orient.": ["frp"],
    "itfrpr.": ["frp"], "srfrpr.": ["frp"], "méglénoroum.": ["ruq"], "lad.": ["lld"], "fasc.": ["lld"],
    "gherd.": ["lld"], "bad.": ["lld"], "istriot.": ["ist"], "istroroum.": ["ruo"], "dalm.": ["dlm"],
    "végl.": ["dlm"], "gal./port.": ["gl", "pt"], "port.": ["pt"], "gal.": ["gl"], "arag.": ["an"],
    "lomb.": ["lmo"], "vén. mérid.": ["vec"], "vén.": ["vec"], "lig.": ["lij"], "piém.": ["pms"],
    "corse": ["co"], "cors.": ["co"], "sic.": ["scn"], "wall.": ["wa"], "pic.": ["pcd"], "norm.": ["nrf"],
    "judéo-esp.": ["lad"], "mirand.": ["mwl"], "romagn.": ["rgn"], "émil.": ["eml"], "bol.": ["eml"],
    "logoud.": ["sc"], "campid.": ["sc"], "nuor.": ["sc"], "prov.": ["oc"], "lang.": ["oc"], "auv.": ["oc"],
    "périg.": ["oc"], "lim.": ["oc"], "viv.-alp.": ["oc"], "béarn.": ["gsc"], "sav.": ["frp"], "lyonn.": ["frp"],
    "fod.": ["lld"], "mar.": ["lld"], "jau.": ["rm"], "engad.": ["rm"], "olt.": ["ro"], "mold.": ["ro"],
    "criş.": ["ro"], "ban.": ["ro"], "rouss.": ["ca"], "baléar.": ["ca"], "valenc.": ["ca"], "trent.": ["vec"], "lomb. alp.": ["lmo"], "gen.": ["lij"], "mil.": ["lmo"],
}
# A label with a region after it ("gasc. mérid.", "cat. centr.", "dacoroum. dial.") is its language's,
# except for Italian, where "it. sept./mérid./dial." names the dialects, not the standard language.
QUALIFIER = re.compile(r"\s+(?:(?:nord|sud|centr)\.?-)?(?:sept|mérid|centr|orient|occid|dial|litt)\.$")
OLD = {"afr.": ["fr"], "aesp.": ["es"], "acat.": ["ca"], "agal./aport": ["gl", "pt"], "agal./aport.": ["gl", "pt"],
       "agasc.": ["gsc"], "aport.": ["pt"], "aoccit.": ["oc"], "ait.": ["it"], "alomb.": ["lmo"], "aast.": ["ast"],
       "afrpr.": ["frp"], "agal.": ["gl"], "aarag.": ["an"], "afrioul.": ["fur"],
       "asard.": ["sc"], "alogoud.": ["sc"], "arouerg.": ["oc"], "avén.": ["vec"], "alig.": ["lij"],
       "ahaut-engad.": ["rm"], "abas-engad.": ["rm"], "aroum.": None, "adacoroum.": ["ro"]}
OLD = {label: lects for label, lects in OLD.items() if lects}


def lects_of(label: str):
    """(lects, old) for a language label, or (None, False) when it names no daughter lect."""
    for name in (label, QUALIFIER.sub("", label)):
        if name in LABELS and not (name == "it." and name != label):
            return LABELS[name], False
        if name in OLD and not (name == "ait." and name != label):
            return OLD[name], True
    return None, False
POS = [(r"^s\.[mf]", "noun"), (r"^v\.", "verb"), (r"^adj\.", "adj"), (r"^adv\.", "adv"), (r"^prép\.", "prep"),
       (r"^conj\.", "conj"), (r"^pron\.", "pron"), (r"^num\.", "num")]
TOKEN = re.compile(r"\{b\}(?P<bold>.*?)\{/b\}|\{i\}(?P<italic>.*?)\{/i\}|«(?P<gloss>.*?)»"
                   r"|(?P<pos>\b(?:s\.[mf]\.(?:pl\.)?|v\.[a-zé.-]*|adj\.|adv\.|prép\.|conj\.|pron\.|num\.))")


def strip_brackets(text: str) -> str:
    """Drops every (…) and […] group, nested ones too."""
    out, depth = [], 0
    for char in text:
        if char in "([":
            depth += 1
        elif char in ")]" and depth:
            depth -= 1
        elif not depth:
            out.append(char)
    return "".join(out)


def marked(raw: str) -> str:
    """Article HTML → text with {b} {i} marks for bold and italic, other tags dropped."""
    text = re.sub(r"<(/?)([bi])>", lambda m: "{" + m.group(1) + m.group(2).lower() + "}", raw, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text).replace("\xa0", " ")
    text = re.sub(r"\{b\}\{b\}", "{b}", text)
    text = re.sub(r"\{/b\}\{/b\}", "{/b}", text)
    return re.sub(r"\s+", " ", text)


KEEP = str.maketrans("()[]", "\x01\x02\x03\x04")       # brackets inside a gloss « … » are the gloss's own
UNKEEP = str.maketrans("\x01\x02\x03\x04", "()[]")


def clean(text: str) -> str:
    text = re.sub(r"\{/?[bi]\}", "", text).replace("˹", "").replace("˺", "").translate(UNKEEP)
    text = re.sub(r"\s+([,;.)\]])", r"\1", " ".join(text.split()))
    return unicodedata.normalize("NFC", text).strip(" ,;:")


def heading_gloss(before: str) -> str:
    """The meaning in the bold headings right before a section: the etymon's (`*/ˈlaur‑u/ s.m. « … »`)
    or a sense's (`I. Sens « douleur physique »`); empty when they give none (`I.1. Verbe plein`)."""
    found = re.search(r"((?:\{b\}(?:(?!\{/b\}).)*\{/b\}[\s.,;]*)+)$", before.rstrip())
    for block in reversed(re.findall(r"\{b\}(.*?)\{/b\}", found.group(1) if found else "")):
        glosses = re.findall(r"«(.*?)»", block)
        if glosses:
            return clean(glosses[-1])
    return ""


def shares(gloss: str, heading: str) -> bool:
    """True when a form's gloss is the heading's meaning restated (« durée …, an », « …, vessie »)."""
    gloss, heading = gloss.lower(), heading.lower()
    return bool(heading) and (gloss.startswith(heading) or gloss.endswith(", " + heading) or gloss == heading)


def pos_of(text: str) -> str:
    for pattern, pos in POS:
        if re.match(pattern, text):
            return pos
    return ""


def article(raw: str):
    """Yields (lects, old, form, gloss, pos, latin) for one article."""
    text = marked(raw)
    end = text.find("{b}Commentaire")
    latin = ""
    found = re.search(r"corrélat du latin écrit,?\s*\{i\}([^{]+)\{/i\}", text)
    if found:
        latin = clean(found.group(1))
    body = text[:end if end > 0 else len(text)]
    body = strip_brackets(re.sub(r"«[^«»]{0,600}»", lambda m: m.group(0).translate(KEEP), body))
    marks = list(re.finditer(r"\*/\{b\}[^{]*\{/b\}/\s*>", body))
    for number, mark in enumerate(marks):
        section = body[mark.end():marks[number + 1].start() if number + 1 < len(marks) else len(body)]
        # A form with no gloss of its own has the section's meaning: the heading's, in the words
        # of the first form that restates it; a form glossed otherwise (sard. lavru « stramoine »
        # under */ˈlaur‑u/ « laurier ») keeps its own.
        heading = heading_gloss(body[:mark.start()])
        glosses = [clean(g) for g in re.findall(r"«(.*?)»", re.sub(r"\{b\}.*?\{/b\}", " ", section))]
        section_gloss = next((g for g in glosses if shares(g, heading)), heading) if heading else ""
        pending = []                        # forms of the language being read, awaiting a gloss
        last_gloss = section_gloss
        rows = []
        lects, old, pos = None, False, ""
        last_end, last_bold = 0, False
        for match in TOKEN.finditer(section):
            gap, last_end = section[last_end:match.start()], match.end()
            was_bold, last_bold = last_bold, match.group("bold") is not None
            if match.group("bold") is not None:
                joined = was_bold and gap.strip() == "/"
                found, found_old = lects_of(clean(match.group("bold")).lower())
                if joined and found and lects:  # "{b}fod.{/b}/{b}gherd.{/b}": the forms are both's
                    lects = sorted(set(lects) | set(found))
                elif not (joined and lects):
                    lects, old = found, found_old
                pending = []
            elif match.group("italic") is not None and lects:
                for form in re.split(r"\s*/\s*", clean(match.group("italic"))):
                    if form and any(unicodedata.category(c).startswith("L") for c in form):
                        row = {"lects": lects, "old": old, "form": form, "gloss": "", "pos": pos}
                        rows.append(row)
                        pending.append(row)
            elif match.group("gloss") is not None:
                gloss = clean(match.group("gloss"))
                if gloss.lower().startswith("id.") and last_gloss:     # « id. ; vin doux »: the gloss before
                    gloss = last_gloss + gloss[3:]
                if not section_gloss:
                    section_gloss = gloss
                if not gloss:
                    continue
                last_gloss = gloss
                for row in pending:
                    row["gloss"] = gloss
                pending = []
            elif match.group("pos") is not None:
                pos = pos_of(match.group("pos"))
                for row in pending:
                    row["pos"] = pos
        for row in rows:
            gloss = row["gloss"] or section_gloss
            if gloss:
                yield row["lects"], row["old"], row["form"], gloss, row["pos"], latin


def main() -> None:
    tables: dict[tuple[str, bool], set] = defaultdict(set)
    count = Counter()
    for path in sorted(RAW.glob("*.html")):
        count["articles"] += 1
        for lects, old, form, gloss, pos, latin in article(path.read_bytes().decode("latin-1")):
            for lect in lects:
                tables[(lect, old)].add((form, gloss, "fr", pos, latin))
    for (lect, old), rows in sorted(tables.items()):
        name = f"{NAME}-old.tsv" if old else f"{NAME}.tsv"
        folder = OUT / lect
        folder.mkdir(exist_ok=True)
        with (folder / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            writer.writerow(["headword", "gloss", "gloss_lang", "pos", "latin_etymon"])
            writer.writerows(sorted(rows, key=lambda row: (row[0].lower(), row[1])))
        print(f"{lect}/{name}", len(rows), "rows,", len({row[0] for row in rows}), "headwords")
    print(count["articles"], "articles read")


if __name__ == "__main__":
    main()
