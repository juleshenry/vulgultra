#!/usr/bin/env python3
"""The Our Father (Matthew 6:9-13) in Vulgultra, built from what is decided,
and how long it is beside the Latin and the daughters' own.

Every word comes from one of three places, and the page says which:

- a **pick** of the user's, from the tables (docs/tables/*.html) or the verb
  forms (docs/eval/verb_forms.html);
- a **root** of the Bible's list (data/shared_words.json, scripts/shared_words.py),
  found by the Latin word it serves;
- a **root with an ending** from the user's tentative tables (the regular
  verbs of docs/eval/verb_forms.html, the participles of
  docs/tables/infinitives_participles.html, the plural in -s).

Nothing is invented: a word with no source is printed as ⟨?⟩ with what it
waits on. The order of the words is the daughters' (Spanish, Italian,
Portuguese): the vocative *Par nostre* as *Padre nuestro*, a possessive before
its noun elsewhere, the passive as *to be* and a participle (form answer 58).

Length is counted three ways: words, letters, syllables. A daughter's
syllables are read by the project's transcriber (vulgultra.g2p); Vulgultra's
from its own spelling, whose rules say where a syllable is (an i or u beside
another vowel is its glide unless it bears an acute).

    .venv/bin/python scripts/our_father.py      # prints the prayer; writes docs/eval/our_father.html
"""

from __future__ import annotations

import csv
import html
import json
import re
import statistics
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from pinned_words import VERB_FORMS, _word  # noqa: E402
from vulgultra.romance_swadesh import LECT_NAMES  # noqa: E402

ROOTS = ROOT / "data" / "shared_words.json"
TABLES = ROOT / "docs" / "tables"
OUT = ROOT / "docs" / "eval" / "our_father.html"
TEXTS = [ROOT / "data" / "bible" / "texts", ROOT / "data" / "bible" / "lects"]
VERSES = ("9", "10", "11", "12", "13")
# Every text is measured from "Our Father" to "from evil": the words before the first colon of verse 9 ("pray
# then like this:") and everything after "evil" (the doxology six daughters add, "amen", "so be it") are cut,
# in Vulgultra too. The words that end each text's "deliver us from evil":
EVIL = {
    "la": "a malo", "es": "del mal", "fr": "du malin", "it": "dal maligno", "pt": "do mal", "ro": "de cel rău",
    "fur": "dal mal", "lij": "da u mâ", "lmo-bergamasco": "del mal", "lmo-milanese": "del maa",
    "pcd-amienois": "dé ci? mô", "pms": "da minca mal", "rgn": "dá ögni mêl", "rup-farsherot": "di atsel arãu",
    "vec": "dal mal", "wa-liege1862": "dè mâ",
}

# The prayer, clause by clause. A token is punctuation, or (kind, what, how):
#   ("pick", "page:slot")             a table pick
#   ("verb", "verb/tense/person")     an irregular verb form
#   ("root", "latin")                 a root as it stands
#   ("noun", "latin", "pl")           a root with the plural -s
#   ("adj", "latin", "f"|"pl"|"fpl")  a root agreeing
#   ("fin", "latin", "tense/person")  a regular verb root with its ending
#   ("pp", "latin", "f"|...)          a regular verb root's past participle
PRAYER: list[list] = [
    [("root", "pater"), ("pick", "possessives:our/m sg"), ",", ("pick", "question_words:the-relative-the-man-who-that/word"),
     ("verb", "esse/indicative.present/2sg"), ("pick", "contractions:in-the/m pl"), ("noun", "caelum", "pl"), ","],
    [("verb", "esse/subjunctive.present/3sg"), ("pp", "sanctifico", ""), ("pick", "possessives:your-one/m sg"),
     ("root", "nomen"), "."],
    [("verb", "venire/subjunctive.present/3sg"), ("pick", "possessives:your-one/m sg"), ("root", "regnum"), ";"],
    [("verb", "esse/subjunctive.present/3sg"), ("pp", "facio", "f"), ("pick", "possessives:your-one/f sg"),
     ("root", "voluntas"), ","],
    [("pick", "conjunctions:as/word"), ("pick", "contractions:in-the/m sg"), ("root", "caelum"), ("pick", "conjunctions:and/word"),
     ("pick", "contractions:in-the/f sg"), ("root", "terra"), "."],
    [("verb", "dare/imperative/2sg"), ("pick", "pronouns:we/object"), ("pick", "small_adverbs:today/word"),
     ("pick", "possessives:our/m sg"), ("root", "panis"), ("adj", "cotidianus", ""), ","],
    [("pick", "conjunctions:and/word"), ("fin", "ignosco", "imperative/2sg"), ("pick", "pronouns:we/object"),
     ("pick", "possessives:our/m pl"), ("noun", "debitum", "pl"), ","],
    [("pick", "conjunctions:as/word"), ("pick", "pronouns:we/subject"), ("fin", "ignosco", "indicative.present/1pl"),
     ("pick", "prepositions:to/word"), ("pick", "possessives:our/m pl"), ("noun", "debitor", "pl"), "."],
    [("pick", "conjunctions:and/word"), ("pick", "yes_no:not/word"), ("pick", "pronouns:we/object"),
     ("fin", "induco", "subjunctive.present/2sg"), ("pick", "prepositions:in/word"), ("root", "tentatio"), ","],
    [("pick", "conjunctions:but/word"), ("fin", "libero", "imperative/2sg"), ("pick", "pronouns:we/object"),
     ("pick", "contractions:from-the/m sg"), ("root", "malus"), "."],
]

PERSONS = ("1sg", "2sg", "3sg", "1pl", "2pl", "3pl")
CLASS_OF = {"ar": "a", "er": "e", "ir": "i", "re": "re"}
PARTICIPLE = {"a": "are-verbs/pp", "e": "ēre-verbs/pp", "re": "ere-verbs/pp", "i": "ire-verbs/pp"}


def table_picks() -> dict[str, str]:
    from verb_ending_candidates import read_picks
    out = {}
    for page in TABLES.glob("*.html"):
        for key, pick in read_picks(page)["picks"].items():
            out[f"{page.stem}:{key.partition('/')[2]}"] = _word(pick.get("text") or "")
    return out


def verb_cells() -> dict[str, str]:
    text = VERB_FORMS.read_text(encoding="utf-8")
    return {key: _word(re.sub(r"<[^>]+>", "", cell))
            for key, cell in re.findall(r'<td data-key="([^"]+)"[^>]*>(.*?)</td>', text)}


def roots() -> dict[str, dict]:
    """Latin word → the root that serves it (a family serves several Latin words)."""
    words = json.loads(ROOTS.read_text(encoding="utf-8"))["words"]
    out = {}
    for head, o in words.items():
        for latin in o["meanings"]:
            out.setdefault(latin, {**o, "head": head})
        out[head] = {**o, "head": head}
    return out


class Builder:
    def __init__(self) -> None:
        self.picks, self.verbs, self.roots = table_picks(), verb_cells(), roots()

    def root(self, latin: str) -> tuple[str | None, str]:
        r = self.roots.get(latin)
        if not r:
            return None, f"no root yet for Latin {latin}"
        return r["spelling"], f"root of {r['head']} ({r['gloss'][:40]}), recognised by {r['recognised_by']}"

    def verb_class(self, form: str) -> tuple[str, str]:
        for inf, cls in CLASS_OF.items():
            if form.endswith(inf) and len(form) > len(inf):
                return form[:-len(inf)], cls
        return (form[:-1], "a") if form.endswith("a") else (form, "e")

    def token(self, tok) -> tuple[str, str, str]:
        """(text, kind, where it comes from)."""
        kind, what, *how = tok
        if kind == "pick":
            word = self.picks.get(what, "")
            return (word or "⟨?⟩"), "pick", f"your pick, {what.replace(':', ' › ')}"
        if kind == "verb":
            word = self.verbs.get(what, "")
            return (word or "⟨?⟩"), "pick", f"your verb table, {what}"
        form, where = self.root(what)
        if form is None:
            return "⟨?⟩", "missing", where
        if kind == "root":
            return form, "root", where
        if kind == "noun":
            return form + "s", "built", where + "; plural -s"
        if kind == "adj":
            ending = {"": "", "f": "a", "pl": "s", "fpl": "as"}[how[0]]
            return form + ending, "built", where + (f"; agreeing -{ending}" if ending else "")
        stem, cls = self.verb_class(form)
        if kind == "pp":
            pp = self.picks.get(f"infinitives_participles:{PARTICIPLE[cls]}", "").lstrip("-")
            ending = pp + {"": "", "f": "a", "pl": "es", "fpl": "as"}[how[0]]
            return stem + ending, "built", where + f"; participle -{ending} (your table)"
        tense, person = how[0].rsplit("/", 1)
        ending = self.verbs.get(f"{cls}/{tense}/{person}", "").lstrip("-")
        return stem + ending, "built", where + f"; -{ending}, {tense} {person} (your tentative endings)"

    def build(self) -> list[list[tuple[str, str, str]]]:
        return [[(t, "punct", "") if isinstance(t, str) else self.token(t) for t in clause] for clause in PRAYER]


def text_of(clauses) -> str:
    out = ""
    for clause in clauses:
        for word, kind, _ in clause:
            out += word if kind == "punct" else (" " if out and not out.endswith(" ") else "") + word
        out += " "
    text = re.sub(r" ([,.;:])", r"\1", out).strip()
    return re.sub(r"(^|[.] )(\w)", lambda m: m.group(1) + m.group(2).upper(), text)


# ---- length

VOWELS = set("aeiouàèìòùáéíóúãẽĩõũâêô")
HIGH = set("iu")


def vulgultra_syllables(word: str) -> int:
    """Syllables by Vulgultra's spelling: each run of vowels has one for each of a, e, o (marked or not) and
    each acute í, ú; a bare i or u beside another vowel is its glide; a run of bare i/u is one (nui)."""
    word = unicodedata.normalize("NFC", word.lower())
    word = re.sub(r"(?<=q)u|(?<=g)u(?=[eiéí])", "", word)       # the u of qu, gu is no vowel
    count = 0
    for run in re.findall(r"[aeiouàèìòùáéíóúãẽĩõũâêô]+", word):
        full = sum(1 for ch in run if ch not in HIGH)
        count += full or 1
    return count


def daughter_syllables(text: str, lect: str) -> int:
    from vulgultra.g2p import transcribe_and_repair
    from vulgultra.phonology import count_syllables
    n = 0
    for word in re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?", text):
        try:
            _, seq = transcribe_and_repair(word, lect, None)
            n += count_syllables(seq)
        except Exception:
            n += max(1, len(re.findall(r"[aeiouyàèìòùáéíóúâêîôûäëïöüăãõ]+", word.lower())))
    return n


def prayer_texts() -> dict[str, str]:
    out = {}
    for folder in TEXTS:
        for path in sorted(folder.glob("*.tsv")):
            with path.open(encoding="utf-8") as stream:
                rows = [r for r in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
                        if r.get("book") == "MAT" and r.get("chapter") == "6" and r.get("verse") in VERSES]
            if len(rows) == len(VERSES) and path.stem in EVIL:
                text = " ".join(r["text"] for r in sorted(rows, key=lambda r: int(r["verse"])))
                text = text.split(":", 1)[1]                # "pray then like this:"
                end = text.index(EVIL[path.stem]) + len(EVIL[path.stem])
                out[path.stem] = text[:end].strip(" „“\"‘'") + "."
    return out


def measure(text: str, lect: str | None) -> dict:
    words = re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?", text)
    letters = sum(ch.isalpha() for ch in text)
    syllables = sum(vulgultra_syllables(w) for w in words) if lect is None else daughter_syllables(text, lect)
    return {"words": len(words), "letters": letters, "syllables": syllables}


def name(stem: str) -> str:
    code, _, variety = stem.partition("-")
    label = "Latin (Vulgate)" if code == "la" else LECT_NAMES.get(code, code)
    return f"{label} ({variety})" if variety else label


def main() -> None:
    b = Builder()
    clauses = b.build()
    ours = text_of(clauses)
    print(ours)
    missing = [(w, where) for c in clauses for w, kind, where in c if kind == "missing" or "⟨?⟩" in w]
    for _, where in missing:
        print("  waits:", where)

    rows = [("Vulgultra", ours, measure(ours, None))]
    for stem, text in prayer_texts().items():
        rows.append((name(stem), text, measure(text, stem.partition("-")[0])))
    latin = next(m for n, _, m in rows if n.startswith("Latin"))
    daughters = [m for n, _, m in rows[1:] if not n.startswith("Latin")]
    median = {k: statistics.median(m[k] for m in daughters) for k in ("words", "letters", "syllables")}
    rows.sort(key=lambda r: r[2]["syllables"])
    for n, _, m in rows:
        print(f"  {n:34} {m['syllables']:4} syllables {m['letters']:5} letters {m['words']:4} words")
    v = next(m for n, _, m in rows if n == "Vulgultra")
    print(f"Vulgultra / Latin: {v['syllables'] / latin['syllables']:.2f} of its syllables; "
          f"/ median daughter: {v['syllables'] / median['syllables']:.2f}")
    import vulgultrassima
    shortest = vulgultrassima.build()
    print(f"Vulgultrassima: {shortest['syllables']} syllables")
    OUT.write_text(page(clauses, ours, rows, latin, median, missing, shortest), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")


def page(clauses, ours, rows, latin, median, missing, shortest) -> str:
    esc = html.escape
    words = []
    for clause in clauses:
        for word, kind, where in clause:
            words.append(esc(word) if kind == "punct" else
                         f' <span class="{kind}" title="{esc(where)}">{esc(word)}</span>')
    prayer = re.sub(r"\s+", " ", "".join(words)).strip()
    v = next(m for n, _, m in rows if n == "Vulgultra")
    table = "".join(
        f"<tr{' class=us' if n == 'Vulgultra' else ''}><td>{esc(n)}</td><td>{m['syllables']}</td>"
        f"<td>{m['syllables'] / latin['syllables']:.2f}</td><td>{m['letters']}</td><td>{m['words']}</td>"
        f"<td class=t>{esc(t)}</td></tr>" for n, t, m in rows)
    waits = "".join(f"<li>{esc(w)}</li>" for _, w in missing) or "<li>nothing: every word has a source</li>"
    # Vulgultrassima: a row of the table in its place by length, and word beside word with Vulgultra
    sx = shortest["syllables"]
    extra = (f"<tr class=ux><td>Vulgultrassima (the shortest word any daughter has)</td><td>{sx}</td>"
             f"<td>{sx / latin['syllables']:.2f}</td><td>{shortest['letters']}</td><td>{shortest['words']}</td>"
             f"<td class=t>{esc(shortest['text'])}</td></tr>")
    cut = next((i for i, (_, _, m) in enumerate(rows) if m["syllables"] > sx), len(rows))
    table = "".join(
        f"<tr{' class=us' if n == 'Vulgultra' else ''}><td>{esc(n)}</td><td>{m['syllables']}</td>"
        f"<td>{m['syllables'] / latin['syllables']:.2f}</td><td>{m['letters']}</td><td>{m['words']}</td>"
        f"<td class=t>{esc(t)}</td></tr>" for n, t, m in rows[:cut]) + extra + "".join(
        f"<tr{' class=us' if n == 'Vulgultra' else ''}><td>{esc(n)}</td><td>{m['syllables']}</td>"
        f"<td>{m['syllables'] / latin['syllables']:.2f}</td><td>{m['letters']}</td><td>{m['words']}</td>"
        f"<td class=t>{esc(t)}</td></tr>" for n, t, m in rows[cut:])
    ours_words = [(w, kind) for c in clauses for w, kind, _ in c if kind != "punct"]
    pairs, gap = [], 0
    for (word, kind), (slot, short, n, lects) in zip(ours_words, shortest["rows"]):
        mine = vulgultra_syllables(word)
        gap += mine - n
        pairs.append(f"<tr{' class=gap' if mine > n else ''}><td class=t>{esc(slot.replace(':', ' › '))}</td>"
                     f"<td>{esc(word)}</td><td>{mine}</td><td>{esc(short)}</td><td>{n}</td><td class=t>{esc(lects)}</td></tr>")
    side = "".join(pairs)
    rank = [n for n, _, _ in rows].index("Vulgultra") + 1
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>The Our Father in Vulgultra</title>
<style>
:root {{ color-scheme: light dark }}
body {{ font: 16px/1.55 system-ui, sans-serif; max-width: 64rem; margin: 0 auto; padding: 1rem }}
.prayer {{ font-size: 1.35rem; line-height: 1.9; margin: 1rem 0 1.5rem }}
.prayer span {{ border-bottom: 2px solid transparent; cursor: help }}
.pick {{ border-color: #3a8a3a !important }} .root {{ border-color: #2f6fb5 !important }}
.built {{ border-color: #b5832f !important }} .missing {{ color: #c33 }}
table {{ border-collapse: collapse; width: 100% }} td, th {{ padding: .3rem .5rem; border-bottom: 1px solid #8884;
  text-align: left; vertical-align: top }} .t {{ font-size: .85rem; opacity: .8 }} tr.us {{ font-weight: 700 }}
.key span {{ padding: 0 .4rem; border-bottom: 2px solid }}
tr.ux {{ font-style: italic }} tr.gap td:nth-child(3) {{ color: #b5832f; font-weight: 700 }}
</style></head><body>
<h1>The Our Father in Vulgultra</h1>
<p>Made by <code>scripts/our_father.py</code>; do not edit by hand. Matthew 6:9–13, built only from what is decided or
tentatively picked. Point at a word to see where it comes from.</p>
<p class="key"><span class="pick">your pick</span> <span class="root">a root of the Bible's list</span>
<span class="built">a root with an ending from your tentative tables</span></p>
<p class="prayer">{prayer}</p>
<h2>How long it is</h2>
<p>Vulgultra says it in <b>{v['syllables']} syllables</b>: {v['syllables'] / latin['syllables']:.0%} of the Latin's
{latin['syllables']}, and {v['syllables'] / median['syllables']:.0%} of the median daughter's {median['syllables']:g}.
It is number {rank} of {len(rows)} from the shortest. Letters: {v['letters']} against a median of {median['letters']:g}.</p>
<table><thead><tr><th>text<th>syllables<th>× Latin<th>letters<th>words<th>the text</tr></thead><tbody>{table}</tbody></table>
<h2>Vulgultrassima: the shortest word any daughter has</h2>
<p>How short could the words alone make it? Each word here is the shortest any of the 36 daughters has for the
meaning, written and said as that daughter does: no smoothing, no floor of daughters that must recognise it, no
ceiling on homophones. A verb is the shortest stem any daughter's infinitive gives and a stand-in ending of one
syllable, <b>[σ]</b> (<i>s[σ]</i> from <i>ser</i>, <i>v[σ]</i> from Portuguese <i>vir</i>): the conjugation is
fudged, not built. Only rows that state descent or come from the daughters' Bibles count, since a dictionary's
gloss carries the Latin word's other senses, and the few forms left with another sense are struck by hand
(<code>scripts/vulgultrassima.py</code>, <code>WRONG</code>).</p>
<p class="prayer ux">{esc(shortest['text'])}</p>
<p><b>{sx} syllables</b>, {sx / latin['syllables']:.0%} of the Latin's. Vulgultra's {v['syllables']} leave
{v['syllables'] - sx} on the table, word by word below: the verbs' real endings against the one-syllable stand-in,
and the long learned words the rule keeps because many daughters recognise them (<i>santificat</i>,
<i>ordinariu</i>, <i>tentasion</i>), where the shortest word is often one daughter's alone (Aromanian <i>ljert</i>,
"forgive"; Piedmontese <i>preuva</i>, "trial").</p>
<table><thead><tr><th>slot<th>Vulgultra<th>σ<th>Vulgultrassima<th>σ<th>from</tr></thead><tbody>{side}</tbody></table>
<h2>Waiting</h2><ul>{waits}</ul>
</body></html>
"""


if __name__ == "__main__":
    main()
