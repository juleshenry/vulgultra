#!/usr/bin/env python3
"""ChuMétiv, the Gallo–French dictionary of the Chubri institute -> two tables.

ChuMétiv (https://www.chubri-galo.bzh/, served from https://y9k39.hatchboxapp.com/fr/chumetiv)
holds about 11,900 record cards ("fiches"), each a word or phrase taken from a written or
recorded source, with its place of use. A search in the Gallo fields returns every matching
card on one page; raw/scrape-chubri/ keeps the pages for the queries a, e, i, o, u and y
(fetched 20 December 2026), whose union is 11,880 distinct cards.

Two kinds of card, two tables:

* chubri-2026.tsv: the ~2,100 cards Chubri has processed. Headword = "Forme dialectale" (the
  form the source attests, respelled in Chubri's spelling), else "Forme repère", else the
  author's spelling; variants given with " ; " are split, ending-only variants ("-dd") are
  dropped, a trailing bracket ("(s')", "(dé-z)") is dropped. Gloss = the card's "Français"
  field, one row per sense given with " ; ". pos from "Catégorie grammaticale".
* chubri-2026-articles.tsv: the ~9,700 cards "awaiting processing", which only copy the
  source: headword = "Transcription de l'auteur" (the source's own spelling, lower-cased,
  a feminine ending after a comma and a bracketed "(se)" dropped, a leading article dropped);
  gloss = the first sense of the copied dictionary article, with its part-of-speech label
  and anything after the first sentence (examples, etymology, cross-references) cut off.
  The sources are Alory 2000 (Plurien), Lecomte 1910 (Dol), Coulabin 1891 (Rennes),
  Burin 2018 (Châteaubriant), the "vieux paydret" chronicle, Beaujard 2007 (Bonnoeuvre),
  Boiteau 2005 (Le Pin), Maurugeon 2017.

    python3 parse_chubri-2026.py
"""
from __future__ import annotations

import glob
import gzip
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-chubri"

ROW = re.compile(r"<tr[^>]*><td>(.*?)</td><td>(.*?)</td></tr>", re.S)
TAG = re.compile(r"<[^>]+>")


def text(fragment: str) -> str:
    fragment = re.sub(r"<span[^>]*class=\"(?:badge|expand|collapse)[^\"]*\"[^>]*>.*?</span>", "", fragment, flags=re.S)
    return " ".join(html.unescape(TAG.sub("", fragment)).split())


def cards():
    seen = set()
    for path in sorted(glob.glob(str(RAW / "gallo_query_*.html.gz"))):
        page = gzip.open(path, "rt", encoding="utf-8").read()
        page = page[page.find('<div id="results">'):]
        for chunk in page.split('<table class="table first-part">')[1:]:
            card = []
            for key, value in ROW.findall(chunk):
                key = text(key)
                if key:
                    card.append((key, text(value)))
            key = tuple(card)
            if key not in seen:
                seen.add(key)
                yield dict(card)


POS = [
    (re.compile(r"^(n|s|subst|nom)\b"), "noun"),
    (re.compile(r"^(v|verbe)\b"), "verb"),
    (re.compile(r"^adj\b"), "adj"),
    (re.compile(r"^adv\b"), "adv"),
    (re.compile(r"^(loc|expr|exp)\b"), "phrase"),
    (re.compile(r"^interj\b"), "intj"),
    (re.compile(r"^pr[ée]p\b"), "prep"),
    (re.compile(r"^pron\b"), "pron"),
    (re.compile(r"^conj\b"), "conj"),
]


def pos_of(label: str) -> str:
    label = label.strip().lower()
    for pattern, name in POS:
        if pattern.match(label):
            return name
    return ""


ARTICLE = re.compile(r"^(?:l'|l’|le |la |les |un |une |des |eune |ene |ène |in |enne )(?=\w)", re.I)


def clean_head(head: str, lower: bool) -> str:
    head = unicodedata.normalize("NFC", head).strip().strip("*").strip()
    head = re.sub(r"\s*\([^)]*\)\s*$", "", head)          # (s'), (se), (dé-z)
    head = re.sub(r"\s*\[[^\]]*\]\s*$", "", head)
    head = re.sub(r"\s+\d°\)?$", "", head)                    # "Nunu 2°)": the article's sense number
    head = re.sub(r"^(?:de la|de l'|du|des)\s+(?=\S+$)", "", head, flags=re.I)   # partitive: "de la Rouzine"
    if ARTICLE.match(head) and len(ARTICLE.sub("", head).split()) == 1:
        head = ARTICLE.sub("", head)
    if lower and (head.isupper() or head[:1].isupper()):
        head = head.lower()
    if lower:                                                       # "brangé-ée", "boudet-ette"
        head = re.sub(r"-(?:ée|e|euse|ouse|se|ère|ière|te|le|ne|ette|otte|elle|ine|ive|oire|ienne|aise|ue)$", "", head)
    return head.strip(" .,;:")


def ok_head(head: str) -> bool:
    return bool(head) and not head.startswith("-") and "\t" not in head and len(head) <= 60 and any(c.isalpha() for c in head)


def processed(card: dict) -> list[tuple[str, str, str]]:
    form = card.get("Forme dialectale") or card.get("Forme repère") or card.get("Transcription de l'auteur") or ""
    form = re.sub(r"\s*\(\+\)\(-\)\s*$", "", form)
    form = re.sub(r"\s*\{[^}]*\}", "", form)                       # "{(voy+) rouèl}": the form after a vowel
    form = re.sub(r"\s*\((?:in·n|ène|ëne|in|enn|la|le|l')\)", "", form)   # "(in·n)": the article
    heads = []
    for part in re.split(r"\s*;\s*", form):
        head = clean_head(part, lower=False)
        if ok_head(head):
            heads.append(head)
    pos = pos_of(card.get("Catégorie grammaticale", ""))
    glosses = [g.strip(" .") for g in re.split(r"\s*;\s*", card["Français"]) if g.strip(" .")]
    return [(h, g, pos) for h in heads for g in glosses]


POS_LABEL = (r"(?:v|n|m|f|s|a|adj|adv|subst|loc|interj|interr|prép|prep|conj|pron|pers|part|pp|p\.\s?p|verb|"
             r"pl|expr|exp|inv|num|art|dém|poss|réfl|intr|tr|act|neutre|fém|masc|subs|nom|verbe|impers|"
             r"pronom|interjection|prov|dim|péj|fig|indéf|adjectif|adverbe|r|ind|dét|imp|onomat|aug|pas|passé)")
# a run of grammatical labels: the first with its full stop, the next ones may lack it ("s. m , espace", "v. a, toucher")
LABELS = re.compile(r"^(?:" + POS_LABEL + r")\s?\.+\s?(?:(?:et\s+|ou\s+|,\s?)?(?:" + POS_LABEL
                    + r")(?:\s?\.+|(?=\s?[,:]))\s?)*\s*[,:;.]*\s*", re.I)
DESCRIPTION = re.compile(r"^(nous|on|il|ils|elle|les|ce|cette|cet|locution|mot|le mot|terme|expression|se dit|employé|"
                         r"s'emploie|signifie|désigne|dans|en français|c'est|cela|ceci|qui se dit|vient)\b", re.I)
BRACKETS = re.compile(r"^\s*\([^)]*\)\s*")


PRON = re.compile(r"^pron\.\s+[^\s,]+,\s*")      # Lecomte: "pron. foutiau, nom donné au hêtre"


def article_gloss(card: dict, head: str) -> str:
    art = card.get("Article de lexique", "")
    if re.match(r"^(?:V\.|Voy\.|Voir|Cf\.?)\s+[\w'’-]+\.?$", art.strip()):
        return ""                                                   # a bare cross-reference: "V. empeuler."
    art = art.replace("\u2012", "—").replace("\u2013", "—")
    art = re.split(r"\s*(?:‖|\|\|)", art)[0]
    # "Anet ou Anuit : adv., aujourd'hui"; "une j(e)nue, chenue : trou ou niche"
    m = re.match(r"^([^:—.=]{1,50}?)\s?: ", art)
    if m and head and head[:4].lower() in re.sub(r"[()]", "", m.group(1)).lower():
        art = art[m.end():]
    # "vieux paydret": "POUVE, POUVEUR - pauvre", "ROUINE (en) - en laissant", "RECHIGNER , verb. Manifester"
    m = re.match(r"^([A-ZÀ-Ý][A-ZÀ-Ý' ,’()a-z-]*?)\s(?:-|,)\s", art)
    if m and m.group(1).split()[0].isupper() and len(m.group(1).split()[0]) > 1:
        art = art[m.end():]
    # Burin: "Erquete se tremousser"
    if head and len(head) > 3 and art.lower().startswith(head + " ") and len(art.split()) > 2:
        art = art[len(head) + 1:]
    art = PRON.sub("", art)
    art = re.sub(r"^(?:n|s|v|adj|adv)\.?\s?(?:[mf]\.?)?\s*:+\s*", "", art)   # Alory's "n f::", "n. f:"
    for _ in range(3):
        art = BRACKETS.sub("", art).lstrip(" ,;:")
        art = LABELS.sub("", art)
    # first sense of a numbered list
    art = re.sub(r"^(?:pas|passé)\.?\s+de\s+[\w'’]+\s*:\s*", "", art)   # "part. pas. de retenir: retenu"
    art = re.sub(r"^ou\s+[\w'’-]+,\s*", "", art)                    # "v. a., ou brancheter, affranchir"
    art = re.sub(r"^1\s?[-)°.]\s*", "", art)
    art = re.split(r"\s\d\s?[-)]\s|\s?\d\)", art)[0]
    # first sentence
    art = re.split(r"(?<=[a-zà-ÿ)»\"'])[.?!]\s+(?=[A-ZÀ-Ý«\"“(—]|Att\b|Du\b|De\b|V\b|Voir\b)", art)[0]
    art = re.split(r"\s\.(?=\w)|\s[^\s,]+ en [0-9][0-9SIl]{2,3}\b", art)[0]                                   # "travail .Ouvraige en 1160"
    art = re.split(r"\s[—‒-]\s|\s—|—\s|\sV\.\s|\sVoir\s|\s[Cc]f\.?\s|\s?=|\s\(?[A-Z]{3,}\)?\.?$|\s[A-Z][a-z]?\.-", art)[0]
    art = re.sub(r"\([^)]*\)", "", art)
    art = re.sub(r"^p\.\s+", "", art)                  # Lecomte: "p. sillon" (= pour)
    art = re.split(r"(?<=[a-zé])\.(?=[A-Z])", art)[0]                # "tapissé de.Y a des fromins"
    art = re.sub(r"^att\.?\s+(?:en|dans|au|à)\b[^:]{0,60}?\.?:\s*", "", art, flags=re.I)   # "Att. en Anjou.: maladroit"
    art = re.sub(r"^[a-z]\.,\s+", "", art)                               # "s. t., oseille" (the scan's "s. f.") leaves "t., "
    for _ in range(2):                                                   # "- s'enfoncer", "N. m., lit", "pr., s'égarer"
        art = re.sub(r"^(?:[-–—]\s*|(?:[nsv]|pr|adj|adv)\.\s*(?:[mf]\.)?,?\s+)", "", art, flags=re.I)
    art = " ".join(art.split()).strip(" .,;:")
    if re.fullmatch(r"(?:s|n|adj|v|adv)\.?\s?[mfat]?\.?", art):            # a bare label: "s. m"
        return ""
    if len(art.split()) <= 4:
        art = re.sub(r"^pour\s+", "", art)            # Coulabin: "pour queue"
    if not art or re.match(r"^(cf|v\.|voir|voy|id\.?$|p\.?$|du subst|du lat|lat\.|\[)", art, re.I) or len(art) > 140:
        return ""
    if len(art.split()) > 3 and DESCRIPTION.match(art) or re.match(r"^comme\s", art):
        return ""
    art = re.sub(r",\s*[a-z]+(?:are|ere|ire|us|um)$", "", art) if "Lecomte" in card.get("Source documentaire", "") else art
    if art[:1].isupper() and art[1:2].islower():
        art = art[0].lower() + art[1:]
    return art


def unprocessed(card: dict) -> list[tuple[str, str, str]]:
    raw = card.get("Transcription de l'auteur") or ""
    raw = re.split(r",\s*(?=-?[a-zàâéèêëîïôûüç]{1,5}$)", raw)[0]   # "Guérissous, ouse"
    raw = re.sub(r"e?_e\b", "é", raw).replace("_", "")           # Burin: "Seguine_e" (seguiné), "Bia_ou" (biaou)
    raw = re.sub(r"\((\w{1,2})\)(?=\w)", r"\1", raw)                # "L(E)VAILLE", "j(e)nue"
    raw = re.sub(r"\s*\{[^}]*\}", "", raw)
    parts = re.split(r"\s+ou\s+|\s*,\s*", raw)
    if len(parts) > 1 and not all(len(part.split()) == 1 for part in parts):
        parts = [raw]
    heads = [h for h in (clean_head(part, lower=True) for part in parts) if ok_head(h)]
    gloss = article_gloss(card, heads[0] if heads else "")
    if not heads or not gloss:
        return []
    art = card.get("Article de lexique", "")
    label = LABELS.match(BRACKETS.sub("", PRON.sub("", art)))
    pos = pos_of(label.group(0)) if label else ""
    return [(head, gloss, pos) for head in heads]


def write(name: str, rows: list[tuple[str, str, str]]) -> None:
    seen, out = set(), []
    for head, gloss, pos in rows:
        head = unicodedata.normalize("NFC", head)
        gloss = unicodedata.normalize("NFC", gloss)
        if (head, gloss) in seen or "\t" in gloss:
            continue
        seen.add((head, gloss))
        out.append((head, gloss, pos))
    with (HERE / name).open("w", encoding="utf-8") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for head, gloss, pos in out:
            stream.write(f"{head}\t{gloss}\tfr\t{pos}\n")
    print(f"{name}: {len(out)} rows, {len({r[0] for r in out})} headwords")


def main() -> None:
    done, todo = [], []
    for card in cards():
        if card.get("Français"):
            done.extend(processed(card))
        else:
            todo.extend(unprocessed(card))
    write("chubri-2026.tsv", done)
    write("chubri-2026-articles.tsv", todo)


if __name__ == "__main__":
    main()
