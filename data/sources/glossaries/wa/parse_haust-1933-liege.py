#!/usr/bin/env python3
"""Haust, Dictionnaire liégeois (1933) -> table.

Input: raw/haust-1933_djvu.txt, archive.org's Tesseract OCR of
https://archive.org/details/dictionnaire-liegeois (lines 2228 "1. a, prép." to
106240 "zwite", i.e. the dictionary without the additions and indexes).

Each article is a paragraph: `[n.] headword[, variant ...] [(F)] [[pron.]],
[pos.,] French gloss : Walloon examples ; — other senses ... | derivative, gloss.`
The parser takes the head of the article (up to the first `:`, `;`, ` — `, `[`
or full stop) and splits it at commas:
- if a part of speech (m., f., v. tr., adj. ...) is there, the parts before it
  are the headword and its variants and the text after it is the gloss;
- if not, the last part that is not an ending (`-åve`) is the gloss and the
  parts before it are the headword and variants (`accès, acsès, accès :`).
Sub-articles after `|` are read the same way when they give a whole word that
starts like the headword (`| buvète, buvette.`; this drops the French lists
and examples that also follow `|`) or an ending that overlaps the headword
(`accidintél, -él'mint` -> `accidintél'mint`); other endings are skipped.
Cross-references (`voy. akémer`) have no gloss and are skipped. Leading usage
labels (`t. de houill.,`, `fig.,`) are dropped from the gloss. `~` in a gloss
is the headword. Parentheticals and bracketed pronunciations are dropped.
OCR repairs: the OCR reads Haust's å as ä in places; Liège spelling has no ä,
so ä -> å in Walloon forms (ä -> â in French glosses). Bold c is often read as
e: Liège spelling has no `teh`, `ae`, or e before a, å, o, è, é, ê, so those
become `tch`, `ac`, c (`earacole` -> `caracole`, `tehåssète` -> `tchåssète`); nor
does it start a word with e and a consonant, so that e is c too (`ehakeun'` -> `chakeun'`,
`eriquèt` -> `criquèt`; suffixes such as `-emint` are left alone).
French read as Walloon: in an article without a part of speech, `paletot, paletot,
pardessus, surtout`, the parts after the headword are its variants only up to the first
one that is a French word (data/sources/frequency/fr_50k.txt) with no Walloon letter (å);
from there on they are the gloss (`paletot` -> `paletot, pardessus, surtout`). Forms that
start with a French function word (`en trébuchant`, `etc`) or with en-/em- (Liège writes
in-, è-: `envelopper` is French), or hold a lone consonant (`d côper`, the OCR's split
of `dicôper`), are dropped.

    python3 parse_haust-1933-liege.py
"""
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "raw" / "haust-1933_djvu.txt"
OUT = HERE / "haust-1933-liege.tsv"
FIRST, LAST = 2228, 106240  # 1-based line numbers of the dictionary body

POS = [
    (r"(?:s\. )?[mf]\.(?: ou [mf]\.)?(?: pl\.)?", "noun"),
    (r"s\. [mf]\.(?: pl\.)?", "noun"),
    (r"(?:qqf\. )?[mf]\. pl\.", "noun"),
    (r"v\. (?:tr|intr|réfl|impers|aux)\.(?: et (?:tr|intr|réfl)\.)?", "verb"),
    (r"v\.", "verb"),
    (r"adj\.(?: et s\.(?: [mf]\.)?)?", "adj"),
    (r"adv\.", "adv"),
    (r"loc\. adv\.", "adv"),
    (r"loc\. (?:prép|conj|adj|verb)\.", ""),
    (r"prép\.", "prep"),
    (r"conj\.", "conj"),
    (r"interj\.", "intj"),
    (r"onom\.", "intj"),
    (r"pron\.(?: (?:pers|dém|poss|rel|indéf|interr)\.)?", "pron"),
    (r"art\.", "det"),
    (r"num\.", "num"),
]
POS_RE = re.compile(r"^(?:" + "|".join(f"(?:{p})" for p, _ in POS) + r")$")
ABBR = {"t", "v", "voy", "cf", "etc", "qqn", "qqch", "qch", "qn", "qq", "qqf", "p", "ex", "fig", "fam", "pl",
        "s", "m", "f", "adj", "adv", "dim", "syn", "lat", "fr", "anc", "arch", "néol", "auj", "ordt", "esp",
        "seult", "spéc", "techn", "liég", "néerl", "all", "angl", "comp", "id", "pop", "ironiq", "péj"}
WAFORM = re.compile(r"^[a-zàâäåçèéêëîïôöûüœ'’ -]+$")
FRENCH_LIST = HERE.parents[1] / "frequency" / "fr_50k.txt"          # frequent French forms
FRENCH_FORMS = HERE.parents[1] / "kaikki_full" / "fr_forms.tsv"       # every French form Wiktionary has
FRENCH = {line.split()[0] for line in FRENCH_LIST.open(encoding="utf-8") if line.strip()} if FRENCH_LIST.is_file() else set()
if FRENCH_FORMS.is_file():
    for _line in FRENCH_FORMS.open(encoding="utf-8"):
        FRENCH.update(w.lower() for w in _line.rstrip("\n").split("\t") if w and " " not in w)
FRENCH_START = re.compile(r"^(?:(?:en|em)(?=[bcdfghjklmnpqrstvwxz])|(?:etc|des|du|les|le|pour|dans|avec|sans|que|une|un|au|aux|en)\b)")
LONE_CONSONANT = re.compile(r"(?:^|\s)[bcdfghjklmnpqrstvwxz](?=\s)")


def is_french(part: str) -> bool:
    """A part made of French words only, not a sense number or label (`1. s. f.`, `n. de n.`)."""
    part = re.sub(r"^\d+\s*[.,]\s*", "", part)                      # a sense number: `1. charpenter`
    if re.search(r"\d|\b[a-zé]{1,6}\.", part) or "å" in part:
        return False
    words = re.findall(r"[a-zàâäçèéêëîïôöûüœ]+", part.lower())
    return bool(words) and any(len(w) >= 3 for w in words) and all(w in FRENCH for w in words)


def pos_tag(text: str) -> str | None:
    text = text.strip()
    if not POS_RE.match(text):
        return None
    for pattern, tag in POS:
        if re.fullmatch(pattern, text):
            return tag
    return ""


def paragraphs(lines):
    buf = []
    for line in lines:
        if line.strip():
            buf.append(line.strip())
        elif buf:
            yield buf
            buf = []
    if buf:
        yield buf


def join(lines) -> str:
    out = ""
    for line in lines:
        if out.endswith("-") and line[:1].islower() and not out.endswith(" -"):
            out = out[:-1] + line
        else:
            out = (out + " " + line) if out else line
    return re.sub(r"\s+", " ", out)


def head_area(text: str) -> str:
    cut = len(text)
    for pattern in (r":", r";", r" — ", r"\[", r"\|", r"\bvoy\.", r"\bsyn\.", r"\bcf\.", r"\bComp\."):
        m = re.search(pattern, text)
        if m and m.start() < cut:
            cut = m.start()
    # A full stop ends the head only before a capital, `|`, `[` or the end;
    # `t. de houill., signal`, `v. tr.` and the like are abbreviations.
    for m in re.finditer(r"\.(?=\s*$|\s+[A-ZÀ-Ý|\[])", text[:cut]):
        word = re.search(r"([\wÀ-ÿ]*)$", text[: m.start()]).group(1).lower()
        if word not in ABBR:
            cut = m.start()
            break
    return text[:cut]


LABEL = re.compile(r"^(?:(?:t\. (?:de |d['’])?)?[a-zéû]{2,9}\.,?\s+)+")


def drop_labels(gloss: str) -> str:
    """`t. de houill., signal ...` -> `signal ...`; `fig., personne` -> `personne`."""
    rest = LABEL.sub("", gloss)
    return rest if re.search(r"[a-zà-ÿ]{2}", rest) else gloss


def strip_notes(text: str) -> str:
    text = re.sub(r"\([^()]*\)", " ", text)
    text = re.sub(r"\[[^\]]*\]", " ", text)
    text = re.sub(r"\{[^{}]*[)}]", " ", text)
    return re.sub(r"\s+", " ", text).strip(" ,")


def wa_form(form: str) -> str:
    form = unicodedata.normalize("NFC", form.strip(" ,.'\"«»*"))
    form = re.sub(r"^\d+\s*[.,]\s*", "", form)
    form = form.replace("ä", "å")
    # bold c is often read as e: Liège spelling has no "teh", "ae", or e before a, å, o, è, é, ê
    form = form.replace("teh", "tch").replace("ae", "ac")
    form = re.sub(r"e(?=[aåâoôèéê])", "c", form)
    form = re.sub(r"(?:(?<=^)|(?<=[\s'’])|(?<=\w-))e(?=[bcdfghjklmnpqrstvwxziî])", "c", form)
    form = form.replace("ee", "ce")                                   # `cwitanee` -> `cwitance`
    return form


def read_head(text: str):
    """(forms, gloss, pos) from the start of an article or sub-article."""
    area = strip_notes(head_area(text))
    parts = [p.strip() for p in area.split(",") if p.strip()]
    if len(parts) < 2:
        return None
    pos, pos_at = "", None
    for i, part in enumerate(parts[1:], 1):
        tag = pos_tag(part if part.endswith(".") else part + ".")
        if tag is not None:
            pos, pos_at = tag, i
            break
    if pos_at is not None:
        forms = parts[:pos_at]
        rest = [p for p in parts[pos_at + 1:] if pos_tag(p if p.endswith(".") else p + ".") is None]
        gloss = ", ".join(rest)
    else:
        idx = [i for i, p in enumerate(parts) if i > 0 and not p.startswith("-") and not re.match(r"^[mf]\. -", p)]
        if not idx:
            return None
        g = idx[-1]
        fr_at = next((i for i in range(1, g) if is_french(parts[i])), None)
        if fr_at is not None:  # `paletot, paletot, pardessus, surtout`: French from parts[1] on
            forms = parts[:fr_at]
            gloss = ", ".join(dict.fromkeys(re.sub(r"^\d+\s*[.,]\s*", "", p) for p in parts[fr_at:]
                                            if not LABEL.fullmatch(p + " ")))
        else:
            forms, gloss = parts[:g], parts[g]
    forms = [f for form in forms for f in re.split(r" ou | et ", form)]
    gloss = drop_labels(gloss.strip(" ,.")).replace("ä", "â")
    if re.match(r"^(?:seult|seulement|etc|dans les|voy)\b", gloss, re.I):
        return None
    return forms, gloss, pos


def expand(form: str, head: str) -> str | None:
    if not form.startswith("-"):
        return form
    suffix = form[1:]
    if len(suffix) < 2:
        return None
    at = head.rfind(suffix[:2])
    if at <= 0:
        return None
    return head[:at] + suffix


def good_form(form: str) -> bool:
    return len(form) >= 2 and len(form) <= 30 and len(form.split()) <= 3 and bool(WAFORM.match(form.lower())) \
        and bool(re.search(r"[a-zåâêîôûèéç]", form))


def good_gloss(gloss: str) -> bool:
    words = re.findall(r"[\wà-ÿ'’-]+", gloss.lower())
    if len(words) == 1 and FRENCH and words[0] not in FRENCH:
        return False                                                 # a Walloon variant read as the gloss: `adawant`
    return len(gloss) >= 2 and not re.search(r"[|`©<>{}=_\\@#%&*+$°§]|\d", gloss) and len(gloss) <= 200 \
        and bool(re.search(r"[a-zà-ÿ]{2}", gloss))


def main() -> None:
    lines = SRC.read_text(encoding="utf-8").splitlines()[FIRST - 1:LAST]
    rows, seen = [], set()

    def add(form, gloss, pos):
        raw = unicodedata.normalize("NFC", form.strip(" ,.'\"«»*")).lower()
        if FRENCH_START.match(raw) or LONE_CONSONANT.search(raw):
            return
        form = wa_form(form)
        if not good_form(form) or not good_gloss(gloss):
            return
        gloss = unicodedata.normalize("NFC", gloss)
        if (form, gloss) not in seen:
            seen.add((form, gloss))
            rows.append((form, gloss, "fr", pos))

    for para in paragraphs(lines):
        text = join(para)
        if not re.match(r"^(?:\d\s*[.,]\s*)?[a-zåâäêîôûèéçs'’-]", text):
            continue
        pieces = text.split("|")
        main_head = read_head(pieces[0])
        if not main_head:
            continue
        forms, gloss, pos = main_head
        head = wa_form(forms[0])
        if len(head.split()) > 3:
            continue
        for form in forms:
            full = expand(wa_form(form), head) if form.strip().startswith("-") else form
            if full:
                add(full, gloss.replace("~", head), pos)
        for piece in pieces[1:]:
            sub = read_head(piece.strip())
            if not sub:
                continue
            sforms, sgloss, spos = sub
            for form in sforms:
                full = expand(wa_form(form), head)
                # a sub-article is a derivative: it shares its first letters with the headword
                if full and full[:3].lower() == head[:3].lower():
                    add(full, sgloss.replace("~", head), spos)
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
