#!/usr/bin/env python3
"""REWOnline (Zacherl 2021-, LMU Munich; Meyer-Lübke, REW 3rd ed. 1935) → one table per lect.

Reads the entries `fetch_rewonline.py` saved, untouched, in `raw/scrape-rewonline/entries/`:
one JSON answer per REW entry, whose `content.main` is the entry as the site shows it.
The head (`h1.rew_head`) holds the etymon (`rew_head_form`), its language and its
meaning; the record list under it holds the reflexes, one `<li>` per record:

    <li>[rew_abbr "A" = Alt] <rew_lang_abbrev title="Französisch …?id_lang=394">frz.</…>
        <rew_form>aduire</…> <rew_meaning data-text="bringen" data-explicit="0">

A meaning stands after the forms it belongs to (`batture, battire „bringen“`);
`data-explicit="0"` marks a meaning the site has carried over from the etymon,
which is what REW means when it gives none. A form with no meaning span at all
takes the etymon's meaning. Forms cited in REW's running commentary
(`rew_text_part`) and records introduced by "s." / "vgl." are left out: they are
comparisons, not reflexes. Learned words (REW's `[…]`) are kept.

The language of a record is told by the German name in its title (`Logudoresisch`,
`Mundart von Bitti (Sardinien)`); names the site leaves as "???" are told by the
abbreviation. `lect_of` maps both to the 36 lects; dialects of no daughter lect
(Neapolitan, Tuscan, Lorrain, Andalusian …) are left out.

Also writes `rewonline-languages.tsv` (REW's language abbreviations, the name the site gives
each and its lect), which `parse_meyer-luebke-1935-rew.py` reads, and `rewonline-unmapped.tsv`.

Writes, per lect, `../{lect}/rewonline-2026.tsv` and, for the forms REW marks as old
(`A` = Alt: Old French, Old Provençal …), `../{lect}/rewonline-2026-old.tsv`.
Columns `headword gloss gloss_lang pos latin_etymon`: gloss in German (de), part of
speech from the etymon's (`v.`, `s.`, `adv.`) where the German gloss agrees (`pos_of`),
etymon when it is Latin. A language name with a region before it on the site
("Süd" + it. = südit., "West" + frz.) is a group of dialects, left out, except
Sardinian, Provençal and Romansh ones.

    python3 data/sources/glossaries/cross-lect/parse_rewonline.py
"""

from __future__ import annotations

import csv
import html
import json
import re
import unicodedata
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-rewonline" / "entries"
OUT = HERE.parent
NAME = "rewonline-2026"

LATIN = {"lateinisch", "vulgärlatein", "lat.", "vlat."}
POS = {"v.": "verb", "s.": "noun", "adv.": "adv"}   # REW's "a." is used for adjectives and adverbs alike

# German language name (lower case, without "Mundart von/des/der" and the region in brackets) → lect.
# REW's "schweiz." is Romand patois (ferá, asaití: Francoprovençal; the Jura is "jur."), its
# "comel." Comelico Ladin; "ladin." (Rhaeto-Romance at large) and "südfrz." stay unmapped.
NAMES = {
    "ro": "rumänisch|siebenbürgisch|banat|bukowina|moldau|maramaraş|maramureş|oaş|pădureni|muntoneni",
    "rup": "mazedonisch|olympo-walachisch|aromunisch|mazedorumänisch",
    "ruq": "meglen|meglenitisch|meglenorumänisch",
    "ruo": "istro-rumänisch|istrorumänisch",
    "dlm": "vegliotisch|dalmatinisch|ragusäisch",
    "ist": "istrisch|rovigno|dignano",
    "it": "italienisch",
    "vec": "venezianisch|paduanisch|vicentinisch|veronesisch|veron.|trevisanisch|chioggiotisch|belluno|feltre"
           "|polesine|rovigo|triestinisch|fiumanisch|grado|trientinisch|trentino|val sugana|rovereto",
    "fur": "friaulisch|karnien|muggia",
    "lld": "grödnerisch|abtei|enneberg|fassatals|buchenstein|livinallongo|ampezzo",
    "rm": "engadinisch|unterengadinisch|oberengadinisch|obwaldisch|nidwaldisch|graubündnerisch|bündnerisch"
          "|bergün|filisur|domleschg|münstertales|tavetsch|remüs|stalla",
    "lmo": "lombardisch|mailändisch|bergamaskisch|brescianisch|comaskisch|cremonesisch|lodi|brianza|veltlinisch"
           "|bormio|tirano|sondrio|albosaggia|chiavenna|campodolcino|bergell|puschlav|misox|tessinisch|lugano"
           "|bellinzona|arbedo|blenio|val di blenio|val leventina|val maggia|verzasca|val colla|onsernone"
           "|val bedretto|langensee|brissagol|val sassina|val camonica|val gandino|treviglio|colico|pavia"
           "|val furva|lombardische aplen|val canobbia|val vigezzo|val antrona|val anzasca|domodossola|novara"
           "|mantuanisch",
    "pms": "piemontesisch|monferrinisch|asti|cuneo|mondovì|canavese|biella|vercelli|castellinaldo|piverone"
           "|viverone|val sesia|alessandrinisch|val brozzo",
    "lij": "genuesisch|ligurisch|bordighera|ventimiglianisch|taggia|spezia|ormea",
    "eml": "emilianisch|bolognesisch|modenesisch|parmigianisch|piacentinisch|ferrarisch|reggiano-emiliano"
           "|mirandola|novellara|frignano|pievepelago|borgotaro",
    "rgn": "romagnolisch|faentinisch|imola|ravenna",
    "scn": "sizilianisch|palermo|messina|modica|noto|syracus|girgenti|castrogiovanni|liparischen inseln",
    "co": "korsisch|bastia|gallurisch|tempio|sassari",
    "sc": "sardisch|logudoresisch|campidanisch|cagliari|nuoro|bitti|fonni|ghilarza|oristano|barbagia",
    "fr": "französisch|pariserisch|vulgärfranzösisch",
    "pcd": "pikardisch|rouchi|démuin|saint-pol|lille|boulognesisch|hennegau|pas de calais|mons",
    "wa": "wallonisch|lüttich|namur|malmedy|saint-hubert",
    "nrf": "normannisch|guernesey|le havre|bessin|val de saire|avranches|seine-inférieur|eure",
    "gallo": "ille-et-vilaine|dol|pléchatel|trévron",
    "frp": "schweizerisch|lyonesisch|savoyisch|freiburgisch|waadtländisch|wallisisch|neuenburgisch|genf|aosta|gignod"
           "|val tournanche|bagnes-tales|hérémence|blonay|vionnaz|val d’illiez|greyerz|montana|tarantaise"
           "|bresse|bresse-louhannaise|forez|grenoble|usseglio|valle dell’orca|val soana|ain|rhône",
    "oc": "provenzalisch|limousinisch|languedoc|auvergne|haute-auvergne|rouergue|aveyron|toulouse|albi"
          "|albigensisch|carcassonne|marseille|nizza|alpes-maritimes|basses-alpes|hautes-alpes"
          "|bouches-du-rhône|var|gard|hérault|ardèche|aude|tarn|tarn-et-garonne|lozère|cantal|haute-loire"
          "|corrèze|creuse|dordogne|haute-vienne|puy-de-dôme|gévaudan|velay|vivarais|quercy|périgord|queiras"
          "|gilhoc|vinzelles|pral|waldensisch|vinadio|narbonne|ariège",
    "gsc": "gaskognisch|béarnisch|val d’aran|bayonne|bordeaux|landes|gironde|basses-pyrénées|hautes-pyrénées"
           "|viella",
    "ca": "katalanisch|valencianisch|mallorkinisch|menorkinisch|balearisch|alghero|perpignan|roussillon"
          "|pyrénées orientales|tortosa|manresa|cerdanya|vila-real|villareal|sopeira|sopeir.",
    "es": "spanisch",
    "ast": "asturisch|bable|leonesisch|montañes|santander|sanabria|s. ciprian",
    "an": "aragonesisch|huesca|benasca",
    "gl": "galizisch|provinz orense|vigo",
    "pt": "portugiesisch|brasilianisch|minhotisch|transmontanisch|alemtejo|beira|barros|guarda|tras-os-rios"
          "|algarve",
    "lad": "judenspanisch",
    "mwl": "miranda",
}
BY_NAME = {name: lect for lect, names in NAMES.items() for name in names.split("|")}
# Abbreviations whose title the site leaves as "???".
BY_ABBREV = {"vegl.": "dlm", "megl.": "ruq", "istrorum.": "ruo", "arom.": "rup", "mazed.": "rup", "comel.": "lld",
             "trist.": None, "delph.": None}


def plain_name(title: str) -> str:
    name = html.unescape(title).split("<br")[0].strip().lower()
    name = re.sub(r"\s*\(.*\)$", "", name)
    name = re.sub(r"^(mundart|ma\.)\s+(von|vom|des|der|de|du)\s+(départements\s+)?(provinz\s+)?", "", name)
    return name.strip()


REGION = {"süd", "nord", "ost", "west", "zentral", "südost", "südwest", "nordost", "nordwest", "mittel"}


def lect_of(title: str, abbrev: str) -> str | None:
    if "|" in title:    # südfrz., westfrz., nordit., südit. span several lects; nordlogud., südsard., südprov. do not
        lect = lect_of(title.split("|", 1)[1], abbrev)
        return lect if lect in ("sc", "oc", "rm") else None
    name = plain_name(title)
    full = html.unescape(title).split("<br")[0].strip()
    if name == "reggio":    # two dialects of that name: Reggio Emilia and Reggio Calabria
        return "eml" if "Emilia" in full else None
    if name == "estremadura":    # Spanish Extremadura or Portuguese Estremadura
        return "ext" if "Spanien" in full else None
    if name in BY_NAME:
        return BY_NAME[name]
    if name == "???":
        return BY_ABBREV.get(abbrev.lower())
    return None


class Entry(HTMLParser):
    """Walks one entry's HTML and collects (head, form) pairs from its record lists."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []          # class of each open element
        self.heads: list[dict] = []
        self.rows: list[tuple[dict, dict]] = []
        self.capture: str | None = None      # the element whose text is being read
        self.text = ""
        self.attrs: dict = {}
        self.records: list[dict] = []        # open <li> records, innermost last (a record may hold a sub-list)
        self.head: dict | None = None
        self.after_head_form = False         # the text right after the etymon holds its part of speech

    def inside(self, name: str) -> bool:
        return any(name in cls for cls in self.stack)

    def handle_starttag(self, tag, attrs):
        self.after_head_form = False
        attrs = dict(attrs)
        cls = attrs.get("class") or ""
        before = ""
        if self.records:
            before, self.records[-1]["tail"] = self.records[-1].get("tail", "").strip(), ""
        if tag in ("br", "img", "hr", "input"):
            return
        self.stack.append(cls)
        if tag == "h1" and "rew_head" in cls:
            self.head = {"forms": [], "lang": "", "meaning": [], "pos": "", "star": False}
            self.heads.append(self.head)
            return
        if self.inside("rew_text_part"):
            return
        if tag == "li" and self.head is not None and self.inside("rew_record_list"):
            self.records.append({"lang": None, "marks": [], "pre": [], "pending": [], "group": [], "done": []})
            return
        if "rew_recon_star" in cls and not self.records:
            self.head["star"] = True
        if "rew_head_form" in cls or "rew_list_form" in cls or "rew_lang_abbrev" in cls or cls == "rew_abbr":
            self.capture, self.text, self.attrs = cls, "", attrs
            if "rew_lang_abbrev" in cls and before.lower() in REGION:
                # "Süd<span title=Italienisch>it.</span>" is REW's südit.: a region, not the language
                self.attrs = dict(attrs, title=before.lower() + "|" + (attrs.get("title") or ""))
        elif "rew_meaning" in cls and "rew_head_meaning" not in cls:
            text = (attrs.get("data-text") or "").strip()
            if self.records:
                record = self.records[-1]
                if record["pending"]:
                    record["group"], record["pending"] = record["pending"], []
                for form in record["group"]:
                    form["meanings"].append(text)
            elif self.head is not None and self.inside("rew_head"):
                self.head["meaning"].append(text)

    def handle_endtag(self, tag):
        if tag in ("br", "img", "hr", "input") or not self.stack:
            return
        cls = self.stack.pop()
        record = self.records[-1] if self.records else None
        if self.capture is not None and cls == self.capture:
            text = " ".join(self.text.split())
            if "rew_head_form" in cls and self.head is not None:
                self.head["forms"].append(text.lstrip("*"))
                self.after_head_form = True
            elif "rew_lang_abbrev" in cls:
                title = self.attrs.get("title") or ""
                if record is not None:
                    record["lang"], record["marks"], record["pre"] = (text, title), record["pre"], []
                    record["group"] = []
                elif self.head is not None and self.inside("rew_head"):
                    self.head["lang"] = plain_name(title)
            elif cls == "rew_abbr" and record is not None:
                mark = (self.attrs.get("title") or "").strip()
                record["pre"].append(mark)
                if mark in ("Siehe", "Vergleiche"):     # what follows is a comparison, not a reflex
                    record["group"], record["pending"] = [], []
            elif "rew_list_form" in cls and record is not None and record["lang"]:
                form = {"form": text, "lang": record["lang"], "marks": record["marks"] + record["pre"],
                        "meanings": []}
                record["pending"].append(form)
                record["done"].append(form)
            self.capture = None
        if tag == "li" and record is not None and not self.inside("rew_text_part"):
            self.rows.extend((self.head, form) for form in record["done"])
            self.records.pop()

    def handle_data(self, data):
        if self.records and self.capture is None:
            self.records[-1]["tail"] = data
        if self.capture is not None:
            self.text += data
        elif self.after_head_form and self.head is not None and not self.head["pos"]:
            found = re.match(r"\s*(v\.|s\.|adv\.)", data)
            self.head["pos"] = POS[found.group(1)] if found else ""


def pos_of(etymon_pos: str, meaning: str) -> str:
    """The etymon's part of speech, kept only where the German gloss agrees with it (a noun's
    gloss is capitalised, a verb's ends in -n): REW files derivatives under their base word,
    so `aggrissu „Streit“` stands under aggrĕdĕre v. A capitalised gloss alone makes a noun."""
    word = meaning.split()[0] if meaning.split() else ""
    noun = word[:1].isupper()
    if etymon_pos == "noun" and noun or etymon_pos == "verb" and not noun and meaning.endswith("n"):
        return etymon_pos
    if etymon_pos == "adv" and not noun:
        return etymon_pos
    return "noun" if noun else ""


def clean(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.replace("\t", " ").split())).strip(" ,;")


def main() -> None:
    tables: dict[tuple[str, bool], set] = defaultdict(set)
    unmapped: Counter = Counter()
    languages: dict[str, Counter] = defaultdict(Counter)     # abbreviation → language names it stands for
    entries = 0
    for path in sorted(RAW.glob("*.json"), key=lambda p: int(p.stem)):
        main_html = json.loads(path.read_text(encoding="utf-8"))["content"]["main"]
        walker = Entry()
        walker.feed(main_html)
        entries += 1
        for title, abbrev in re.findall(r'<span class="rew_lang_abbrev" title="([^"]*)">([^<]*)</span>', main_html):
            languages[abbrev.strip().lower()][html.unescape(title).split("<br")[0].strip()] += 1
        for head, form in walker.rows:
            abbrev, title = form["lang"]
            lect = lect_of(title, abbrev)
            if lect is None:
                unmapped[(abbrev, html.unescape(title).split("<br")[0])] += 1
                continue
            if any(mark in ("Siehe", "Vergleiche") for mark in form["marks"]):
                continue
            headword = clean(form["form"])
            if not headword or not any(unicodedata.category(c).startswith("L") for c in headword):
                continue
            if form["meanings"] and not any(clean(m) for m in form["meanings"]):
                continue    # the site gives the meaning as unknown ("<???>", a cross-reference)
            meanings = [clean(m) for m in form["meanings"] if clean(m)] or [clean(m) for m in head["meaning"] if clean(m)]
            etymon = ""
            if head["lang"] in LATIN and head["forms"]:
                etymon = ("*" if head["star"] else "") + clean(head["forms"][0])
            old = "Alt" in form["marks"]
            for meaning in meanings or [""]:
                if meaning:
                    tables[(lect, old)].add((headword, meaning, "de", pos_of(head["pos"], meaning), etymon))
    for (lect, old), rows in sorted(tables.items()):
        name = f"{NAME}-old.tsv" if old else f"{NAME}.tsv"
        folder = OUT / lect
        folder.mkdir(exist_ok=True)
        out = sorted(rows, key=lambda row: (row[0].lower(), row[1]))
        with (folder / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            writer.writerow(["headword", "gloss", "gloss_lang", "pos", "latin_etymon"])
            writer.writerows(out)
        print(f"{lect}/{name}", len(out), "rows,", len({row[0] for row in out}), "headwords")
    print(entries, "entries read")
    # REW's language abbreviations, for parse_meyer-luebke-1935-rew.py (the OCR of the printed book).
    with (HERE / "rewonline-languages.tsv").open("w", encoding="utf-8") as stream:
        stream.write("abbrev\tlanguage\tlect\n")
        for abbrev, names in sorted(languages.items()):
            name = names.most_common(1)[0][0]
            stream.write(f"{abbrev}\t{name}\t{lect_of(name, abbrev) or ''}\n")
    with (HERE / "rewonline-unmapped.tsv").open("w", encoding="utf-8") as stream:
        stream.write("count\tabbrev\tlanguage\n")
        for (abbrev, name), count in unmapped.most_common():
            stream.write(f"{count}\t{abbrev}\t{name}\n")


if __name__ == "__main__":
    main()
