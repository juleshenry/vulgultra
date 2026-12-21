#!/usr/bin/env python3
"""X. Ll. García Arias, Diccionario general de la lengua asturiana (DGLA), Editorial
Prensa Asturiana / La Nueva España, 2002-2004; the online edition at
https://mas.lne.es/diccionario/ -> garcia-arias-2002-dgla.tsv.

Source: raw/scrape-mas.lne.es-dgla/page-*.html.gz, the pages of the site's string search
with a space as query (every entry, 20 to a page), fetched 2026-12-20 by
fetch_mas-lne-dgla.py. An entry is

    <li id="palabra_N"><h4><a ...>espúndiga, la*</a></h4>
      <p class="variantes">&lt;espúndigas [Ce].&gt;</p>
      <ol><li>Salamandra venenosa <span class="text-muted">[Ce]</span>.</li>...</ol>
      <div class="caja frases"> <dt>phrase</dt><dd>meaning</dd> ...</div>

with Spanish definitions, each followed by the places or sources it is recorded from in
square brackets.

Headword: the h4 text without its article (", la", ", el", ", l'", ", los"), its feminine
and neuter endings (", a, o", ", ada, ao", ", ora"), a homograph number and the asterisk;
the masculine as printed. Each variant in the "variantes" line (a local form, with its
places) is a headword too, glossed by the definitions recorded at one of its places
("escurnar [Sm. Bab. An. Cv]" takes "Descornar [Ll. Ri. Bab. ...]"), or by the first
definition when it shares no place with any. Variant marks are dropped ("+entiru", a
metaphonic form; "////dixes", a plural; "{Con cheísmo, chouxa"; "culubrizu / a"); forms
marked "//" (Eonavian, i.e. Galician-Asturian, "//llouxa [Vg. Eo]") are left out.
Underlined letters are the Asturian dotted ones: <u>ll</u> is written ḷḷ, <u>h</u> ḥ. A
definition that a place bracket interrupts ("Losa, pizarra [As. Cv] con que se cubren las
casas [PSil]") is read whole. Gloss: each definition: a numbered sense is split where a place bracket
closes a definition ("Descornar [Ll. Ri]. Romper el cuerno a una res [Tb]."), the
brackets and the examples (span "ejemplos") removed; gloss_lang es. "Pp. de escornar"
(past participle of) is kept as printed. Set phrases (Frases hechas y locuciones): the
phrase is a headword (pos phrase) glossed by its meaning; a phrase that is only an ending
("-se.") is left out. Proverbs are not read. Part of speech: a noun when the head carries
an article, an adjective when it has endings, a verb for -ar/-er/-ir heads; else empty.

    python3 parse_garcia-arias-2002-dgla.py
"""
from __future__ import annotations

import gzip
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-mas.lne.es-dgla"
ENTRY = re.compile(r'<li id="palabra_(\d+)">(.*?)(?=<li id="palabra_|<nav|<footer|\Z)', re.S)
ARTICLE = re.compile(r",\s*(?:el|la|lo|los|les|l’|l')(?:\s*/\s*(?:el|la|l’|l'))?\s*$", re.I)
ENDINGS = re.compile(r",\s*(?:-?[a-záéíóúñ]{1,4})(?:\s*,\s*-?[a-záéíóúñ]{1,4})?\s*$")
MUTED = re.compile(r'<(span|small)\s+class="text-muted">.*?</\1>', re.S)


def underdot(match: re.Match) -> str:
    """<u>ll</u> is the Asturian ḷḷ (che vaqueira), <u>h</u> the aspirated ḥ."""
    return "".join(letter + "\u0323" for letter in match[1])


def text(fragment: str) -> str:
    fragment = re.sub(r"<u>([^<]*)</u>", underdot, fragment)
    fragment = re.sub(r"</?(?:span|small|b|i|em|strong|a|sup|sub|u)\b[^>]*>", "", fragment)
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    fragment = html.unescape(fragment)
    fragment = re.sub(r"\s+([.,;:)])", r"\1", " ".join(fragment.split()))
    return unicodedata.normalize("NFC", fragment.replace("( ", "("))


def drop_examples(fragment: str) -> str:
    """Remove <span class="ejemplos ..."> ... </span>, which may hold nested spans."""
    while True:
        start = fragment.find('<span class="ejemplos')
        if start < 0:
            return fragment
        depth, index = 0, start
        for tag in re.finditer(r"<(/?)span\b[^>]*>", fragment[start:]):
            depth += -1 if tag[1] else 1
            if depth == 0:
                index = start + tag.end()
                break
        else:
            index = len(fragment)
        fragment = fragment[:start] + fragment[index:]


def head_and_pos(raw: str) -> tuple[str, str]:
    head = re.sub(r"\s*\{[^}]*(?:\}|$)\s*", " ", text(raw)).replace("*", "").strip(" ,")
    head = re.sub(r"\s+\d+$", "", head)
    pos = ""
    if ARTICLE.search(head):
        head, pos = ARTICLE.sub("", head), "noun"
    if ENDINGS.search(head) or re.search(r"\w\s*/\s*\w{1,4}$", head):
        head, pos = ENDINGS.sub("", re.sub(r"\s*/\s*\w{1,4}$", "", head)), pos or "adj"
    head = bare(head)
    if not pos and re.search(r"(?:ar|er|ir|ase|ese|ise)$", head) and " " not in head:
        pos = "verb"
    return head, pos


def bare(form: str) -> str:
    """One form from what is left: "dél, della, dello" -> dél; "blendu/blanda" -> blendu;
    "¿Con yeísmo, embayar?" / "Sin artículo, bederre" (a remark first) -> embayar, bederre."""
    form = form.replace("¿", "").replace("?", "").replace("[", "").replace("]", "").strip(" ,/")
    parts = [part.strip(" /") for part in form.split(",") if part.strip(" /")]
    if len(parts) > 1:
        form = parts[-1] if parts[0][:1].isupper() and not parts[-1][:1].isupper() else parts[0]
    form = re.split(r"\s*/\s*", form)[0]
    return re.sub(r"\s+(?:ina|ida|ada|a|o)\s+(?:ino|ido|ao|o)$", "", form).strip(" ,")


def places(bracket: str) -> frozenset[str]:
    """The places and sources of a bracket: "[y Lln. Ay. Tb]" -> {Lln, Ay, Tb}."""
    bracket = re.sub(r"\([^)]*\)", "", text(bracket)).strip("[] ")
    return frozenset(place.strip("/ y") for place in re.split(r"[.,]\s*", bracket) if place.strip("/ y"))


def definitions(sense: str) -> list[tuple[str, frozenset[str]]]:
    """Each definition of a sense with the places of the bracket that closes it."""
    sense = drop_examples(sense)
    found = []
    pieces = re.split(r'<span\s+class="text-muted">(.*?)</span>', sense, flags=re.S)
    for index in range(0, len(pieces), 2):
        raw = text(pieces[index])
        gloss = raw.strip(" .:;,")
        where = places(pieces[index + 1]) if index + 1 < len(pieces) else frozenset()
        if found and re.match(r"\s*(?:,|[a-záéíóúñ])", raw) and not re.match(r"\s*[.:;]", raw):
            # a place bracket inside a definition: "Losa, pizarra [As. Cv] con que se cubren ..."
            found[-1] = (found[-1][0] + (", " if raw.lstrip().startswith(",") else " ") + gloss.lstrip(),
                         found[-1][1] | where)
        elif gloss and re.search(r"[A-Za-záéíóúñÁÉÍÓÚÑ]", gloss):
            found.append((gloss, where))
    return found


def variants(block: str) -> list[tuple[str, frozenset[str]]]:
    line = text(block).strip("<> ")
    forms = []
    for form, bracket in re.findall(r"([^\[\]]+?)\s*\[([^\]]*)\]", line):
        form = form.strip(" .<>{}")
        if re.match(r"//(?!/)", form):
            continue                                       # "//llouxa [Vg. Eo]": an Eonavian form
        form = form.split(",")[-1] if "," in form and re.match(r"\{?Con ", form) else form   # "{Con cheísmo, chouxa"
        form = re.sub(r"^\{(?:el|la|lo|los|les|l’)\}\s*", "", form.strip(" {}"))   # "{el} desigüe"
        form = form.lstrip("/+").replace("*", "").strip()   # "+entiru" (metaphony), "////dixes" (plural)
        form = re.split(r"\s+/\s+", form)[0]               # "culubrizu / a", "atiricíu / atiricía"
        form = ARTICLE.sub("", form)
        form = bare(ENDINGS.sub("", form))
        if form and len(form.split()) <= 3 and not re.search(r"[\d()]", form):
            forms.append((form, places(bracket)))
    return forms


def main() -> None:
    rows, seen = [], set()

    def add(head: str, gloss: str, pos: str) -> None:
        if head and gloss and (head, gloss) not in seen:
            seen.add((head, gloss))
            rows.append((head, gloss, "es", pos))

    for path in sorted(RAW.glob("page-*.html.gz")):
        page = gzip.decompress(path.read_bytes()).decode("utf-8", "replace")
        for _, body in ENTRY.findall(page):
            title = re.search(r"<h4><a [^>]*>(.*?)<span", body, re.S)
            if not title:
                continue
            head, pos = head_and_pos(title[1])
            glosses = []
            senses = re.search(r'<div class="p">\s*<ol>(.*?)</ol>', body, re.S)
            if senses:
                for sense in re.findall(r"<li>(.*?)</li>(?=\s*<li>|\s*$)", senses[1].strip(), re.S):
                    glosses += definitions(sense)
            for gloss, _ in glosses:
                add(head, gloss, pos)
            line = re.search(r'<p class="variantes">(.*?)</p>', body, re.S)
            for form, where in variants(line[1]) if line else []:
                shared = [gloss for gloss, at in glosses if at & where]
                for gloss in shared or [gloss for gloss, _ in glosses[:1]]:
                    add(form, gloss, pos)
            frases = re.search(r'<div class="caja frases".*?<dl>(.*?)</dl>', body, re.S)
            if frases:
                for dt, dd in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", frases[1], re.S):
                    phrase = text(MUTED.sub("", drop_examples(dt))).strip(" .:;,")
                    meaning = text(dd).strip(" .:;,")
                    if phrase and not phrase.startswith("-") and meaning:
                        add(phrase, meaning, "phrase")
    with (HERE / "garcia-arias-2002-dgla.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
