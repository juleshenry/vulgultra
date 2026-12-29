#!/usr/bin/env python3
"""*Diccionario Virtual de Extremadura* (diccionariovirtualextremadura.blogspot.com): word lists of Cáceres
and Badajoz gathered town by town (posts of 2018-2019, plus the 2026 ones), many of them copied from local
vocabularies and forum threads; also the Extremaduran names of birds, mammals, reptiles and plants, and
Santos Coco's 1940 vocabulary. Its 201 posts were read from the blog's JSON feed on 28 December 2026
(raw/diccionariovirtual/feed-NNN.json, 25 posts a file).

Each post's text is cut into lines and an entry read from a line in any of the shapes the lists use:
    Abrigá-Resguardo del viento            ABALATORIOS.- Cuentecillas de vidrio      - Albarda: Silla de montar
    aballar. int. Llevar, acarrear.        BALUTO, m. Tierra que se deja sin sembrar
    ALANPAL Esperar con anhelo             antié (anteayer)                          Aguzar. Afilar
    Abolal :  /  Abollar.  (a head alone on its line, ending in a colon, and its meaning on the next)
The head is one to three words of letters, lower-cased; a gloss is the first sentence of the meaning
(numbered senses "2. ..." apart), a quoted example and a trailing "(Enviado por ...)" dropped. Lines
that are sayings, place names or notes give no head of this shape and are passed over.
The vernacular names: "Abubilla (Upupa epops - Eurasian Hoopoe): Bobilla (Acehuche), bubilla, ..." gives
each local name with the standard Spanish one as its gloss.
Many of these towns speak Castilian Spanish with Extremaduran words; the northern ones (Sierra de Gata,
Las Hurdes, Ahigal, Acehúche, Cilleros...) speak Extremaduran proper. All go to ext, as in Viudas Camarasa,
except the posts on the Fala towns (Valverde del Fresno, San Martín de Trevejo, Eljas: Galician-Portuguese)
and on the American countries (the Spanish words heard there), which are left out. Two posts list the
Spanish word first (Granja de Torrehermosa; Saturnino's castellano-extremeño dictionary): their local
forms are the heads there, the Spanish word their gloss.
Writes ext/diccionariovirtual-2026.tsv: headword, gloss, gloss_lang (es), pos.

    .venv/bin/python3 -I parse_diccionariovirtual-2026.py
"""
from __future__ import annotations

import csv
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "diccionariovirtual"
OUT = HERE / "diccionariovirtual-2026.tsv"
L = r"A-Za-zÁÉÍÓÚÜÑáéíóúüñçÇ"
HEAD = rf"[{L}][{L}'’]*(?:[ -][{L}][{L}'’]*){{0,2}}"
POS = {"m": "noun", "f": "noun", "n": "noun", "adj": "adj", "adv": "adv", "tr": "verb", "intr": "verb",
       "int": "verb", "prnl": "verb", "pr": "verb", "v": "verb", "interj": "intj", "loc": "", "tn": "noun",
       "s": "noun", "m. y f": "noun", "adj. y s": "adj", "pl": "noun", "prep": "prep", "conj": "conj"}
POS_AT = r"(?:m\. y f|adj\. y s|adj|adv|intr|int|interj|prnl|pr|tr|prep|conj|loc\. \w+|tn|pl|m|f|n|s|v)"
# what may follow a part of speech before the meaning: adv. dem. / adv. t. (time) / l. (place) / c. / m. (manner)
LEADING = re.compile(rf"^(?:(?:[A-Z]\.[A-Z]|{POS_AT}|dem|t|l|c|fam|vulg|desp|fig|col|coloq|ant|us|vid|véase)\.\s*)+", re.I)
SHAPES = [
    # head. pos. gloss / HEAD, m. gloss / head, ending. pos. gloss
    re.compile(rf"^(?P<head>{HEAD})(?:,\s*[{L}]+)?[.,]\s+(?P<pos>{POS_AT})\.(?:\s*{POS_AT}\.)*\s+(?P<gloss>\S.*)$"),
    # Head-Gloss / HEAD.- Gloss / Head: Gloss / - Head: Gloss / Head = Gloss
    re.compile(rf"^(?:-\s*)?(?P<head>{HEAD})\s*(?:\.\s*-|\s-\s|-|–|—|:|=)\s*(?P<gloss>[^\s\d].*)$"),
    # head (gloss)
    re.compile(rf"^(?P<head>{HEAD})\s+\((?P<gloss>[^()]{{2,}})\)\.?$"),
    # Head. Gloss
    re.compile(rf"^(?P<head>{HEAD})\.\s+(?P<gloss>[A-ZÁÉÍÓÚÑ¿][^.]*\S.*)$"),
    # HEAD Gloss (an upper-case head)
    re.compile(r"^(?P<head>[A-ZÁÉÍÓÚÜÑ]{2,}(?: [A-ZÁÉÍÓÚÜÑ]{2,})?)\s+['’]?\s*(?P<gloss>[A-ZÁÉÍÓÚ¿][a-záéíóúñ].*)$"),
]
ALONE = re.compile(rf"^(?P<head>{HEAD})\s*:$")
VERNACULAR = re.compile(r"^(?P<standard>[^():]{3,60}?)\s*\([^()]*\)\s*:\s*(?P<names>.+)$")
# the American countries' posts list Spanish words heard there; Valverde del Fresno, San Martín de Trevejo
# and Eljas speak the Fala, a Galician-Portuguese language, not Extremaduran
SKIP = r"Valverde del Fresno|San Martín de Trevejo|Eljas|Extremeños en América"
# Spanish first, then the local forms: "abajo: abahu", "abobado: abobao, turulato"
REVERSED = r"Granja de Torrehermosa|Diccionario castellano-extremeño"
NOT_HEADS = {"enviado por", "ej", "ejemplo", "nota", "ver", "véase", "fuente", "fuentes", "topónimo", "origen",
             "bibliografía", "autor", "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "l", "m", "n", "ñ", "o", "p",
             "q", "r", "s", "t", "u", "v", "x", "y", "z", "pág", "siglo", "foto", "imagen", "dicho", "refrán"}


def lines_of(content: str) -> list[str]:
    text = re.sub(r"<br\s*/?>|</p>|</div>|</li>|</h\d>|</tr>|</td>", "\n", content, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    return [re.sub(r"\s+", " ", line).strip() for line in text.splitlines() if line.strip()]


def gloss_of(text: str) -> str:
    text = re.sub(r"\(Enviado por[^)]*\)", "", text)
    text = LEADING.sub("", text.strip())
    text = re.sub(r"^(?:[A-ZÁÉÍÓÚÑ]{2,},\s*(?:m|f|adj|tn)\.\s*)+", "", text)   # CULEBRA, f. CULEBRO, m. Cordón...
    text = re.sub(r"^(?:[a-z]{1,3}\s+)?(?:m y f|adj|adv|prnl|intr|tr|m|f)\s+(?=[A-ZÁÉÍÓÚ¿])", "", text)   # –a adj Hambriento
    text = re.split(r"\s+\d+\.\s|[«“\"]", text)[0]
    text = re.split(r"(?<=[a-záéíóúñ)])\.\s", text)[0]
    return text.strip(" .;:,-–—'’")


def head_of(text: str) -> str:
    head = re.sub(r"\s+", " ", text.replace("’", "'")).strip(" .-'")
    return head.lower() if head.isupper() or head[:1].isupper() and head[1:].islower() else head


def good(head: str, gloss: str) -> bool:
    if any(word[:1].isupper() for word in head.split()[1:]) and not head.isupper():
        return False   # Juan Patiño, Casar de Cáceres: a name
    if LEADING.fullmatch(gloss + "."):
        return False   # an abbreviation alone (barroneh: pl.)
    return (head.lower() not in NOT_HEADS and len(gloss) >= 2 and not re.search(r"\d", gloss[:3])
            and len(gloss.split()) <= 40 and head.lower() != gloss.lower())


def main() -> None:
    rows: dict[tuple[str, str, str], None] = {}
    posts = 0
    for path in sorted(RAW.glob("feed-*.json")):
        for entry in json.loads(path.read_text(encoding="utf-8"))["feed"].get("entry", []):
            posts += 1
            title = entry["title"]["$t"].strip()
            if title.isupper() or title == "Presentación" or re.search(SKIP, title):
                continue
            lines = lines_of(entry["content"]["$t"])
            if title.lower().startswith("nombres vernáculos"):
                for line in lines:
                    match = VERNACULAR.match(line)
                    if not match:
                        continue
                    standard = match.group("standard").strip()
                    for name in re.split(r"[,;.]\s*", re.sub(r"\([^()]*\)", "", match.group("names"))):
                        name = head_of(name.strip())
                        if re.fullmatch(HEAD, name) and good(name, standard):
                            rows[name, standard.lower(), "noun"] = None
                continue
            reverse = bool(re.search(REVERSED, title))
            for number, line in enumerate(lines):
                alone = ALONE.match(line)
                if alone and number + 1 < len(lines):
                    head, gloss = head_of(alone.group("head")), gloss_of(lines[number + 1])
                    if good(head, gloss):
                        rows[head, gloss, ""] = None
                    continue
                for shape in SHAPES:
                    match = shape.match(line)
                    if match:
                        head, gloss = head_of(match.group("head")), gloss_of(match.group("gloss"))
                        pos = POS.get(match.groupdict().get("pos") or "", "")
                        if reverse:
                            for form in re.split(r"\s*[,;/]\s*|\s+o\s+", gloss):
                                form = head_of(form)
                                if re.fullmatch(HEAD, form) and good(form, head):
                                    rows[form, head, pos] = None
                        elif good(head, gloss):
                            rows[head, gloss, pos] = None
                        break
    with OUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        for head, gloss, pos in rows:
            writer.writerow([head, gloss, "es", pos])
    print(f"ext/{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords from {posts} posts")


if __name__ == "__main__":
    main()
