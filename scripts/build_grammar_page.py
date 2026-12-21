#!/usr/bin/env python3
"""The grammar as one page, every clause reachable from the top.

The model is the Interlingua grammar (interlingua.com/grammatica/grammatica):
the same chapters, numbered clauses, a rule and its examples. Its clauses sit
two and three pages below its index; here they are all on one page, listed at
the top, with a link of its own each.

What the page says comes from four places, and each clause says which:

  docs/grammar/clauses.md       the clauses themselves, in prose
  docs/decisions.md             what is decided (with the words it was decided
                                in) and what is still waiting
  the code's own tables         letters, placeholder articles and copula,
                                docs/eval/verb_ending_notes.txt (hand-picked verbs)
  data/vulgultra_lexicon.json   what the current build picks: roots, endings

    python scripts/build_grammar_page.py            # writes docs/grammar/index.html
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

CLAUSES = ROOT / "docs" / "grammar" / "clauses.md"
DECISIONS = ROOT / "docs" / "decisions.md"
OUTPUT = ROOT / "docs" / "grammar" / "index.html"
LEXICON = ROOT / "data" / "vulgultra_lexicon.json"
CANDIDATES = ROOT / "data" / "candidates.json"
SOUND_NORMS = ROOT / "data" / "sound_norms.json"
VERB_NOTES = ROOT / "docs" / "eval" / "verb_ending_notes.txt"
IA_OUTLINE = ROOT / "docs" / "grammar" / "interlingua_outline.tsv"
IA_CLAUSES = ROOT / "docs" / "grammar" / "interlingua_gist.tsv"

# What a clause rests on. The order is the order of the legend.
STATUS = {
    "decided": ("Decided", "You decided it. The clause quotes the decision."),
    "build": ("Current build", "What the build picks today from the 36 languages. It changes when the build does."),
    "draft": ("Draft", "A rule in the chapter or the code that you have not confirmed."),
    "open": ("Open", "Waiting on a decision of yours. The clause gives its number."),
    "none": ("Not addressed", "Nothing is written about it anywhere yet."),
}
META_KEYS = ("status", "open", "picked", "said", "see", "ask", "ia", "stage", "set", "after")
# A clause with one of these rests on nothing the user said, so it must say what it asks.
UNDECIDED = ("open", "draft", "none")
# The appendices are lists drawn from the other clauses: they ask nothing of their own.
LISTS_ONLY = "Appendices"

# The order of the decisions. A clause waits only on clauses of its own stage or an earlier one;
# "anytime" stands beside the others: it may wait on any of them, and nothing waits on it.
STAGES = {
    "rules": ("The rules of the game",
              "Every word that is picked depends on these: which forms may compete, how a form is put into "
              "syllables, and how a tie is broken. A word picked before they are settled can change."),
    "shapes": ("The shape of the tables",
               "How many forms a word has. A table cannot be filled before its rows and columns are known. "
               "And length is counted on whole words, so a noun's plural and an adjective's feminine are part "
               "of how long its root is."),
    "sets": ("The closed sets",
             "The words that are few and fixed in number. Each set is one scan across the 36 languages and is "
             "settled as a whole. The sets do not need one another's words. They only compete for the same "
             "short forms, so the order among them is who takes a form first: the commonest words."),
    "lexicon": ("The lexicon",
                "Every other word. It comes last because it gives way to everything above: the closed sets "
                "have taken their forms, and the endings are counted in each root's length."),
    "anytime": ("Any time",
                "Nothing in the stages above waits on these. Each can be answered as soon as the words it "
                "uses exist."),
}
# a clause of these stages waits on every clause of the rules without saying so
AFTER_THE_RULES = ("sets", "lexicon")


# --- text ------------------------------------------------------------------

def esc(text: str) -> str:
    return html.escape(str(text), quote=False)


_INLINE = re.compile(
    r"`(?P<code>[^`]+)`"
    r"|\[(?P<text>[^\]]+)\]\((?P<url>[^)\s]+)\)"
    r"|\*\*(?P<bold>[^*]+)\*\*"
    r"|\*(?P<em>[^*]+)\*"
)


def inline(text: str, base: str = "") -> str:
    """Emphasis, code and links of a line of Markdown. ``base`` is put before
    a link that is relative to another folder than the page's."""
    out, last = [], 0
    for m in _INLINE.finditer(text):
        out.append(esc(text[last:m.start()]))
        if m.group("code") is not None:
            out.append(f"<code>{esc(m.group('code'))}</code>")
        elif m.group("url") is not None:
            url = m.group("url")
            if base and not re.match(r"[a-z]+:|#|/", url):
                url = base + url
            label = inline(m.group("text"), base)
            out.append(f'<a href="{html.escape(url)}">{label}</a>')
        elif m.group("bold") is not None:
            out.append(f"<strong>{inline(m.group('bold'), base)}</strong>")
        else:
            out.append(f"<em>{esc(m.group('em'))}</em>")
        last = m.end()
    out.append(esc(text[last:]))
    return "".join(out)


def plain(markup: str) -> str:
    """The words of a piece of HTML, for the filter."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", markup))).strip().lower()


# --- the decisions log -----------------------------------------------------

@dataclass
class Picked:
    """One entry of "Picked so far": its bold opening words, then its
    paragraphs and sub-entries in the order they are written."""
    lead: str
    parts: list                      # str paragraphs and Picked sub-entries
    top: bool
    date: str = ""


@dataclass
class Decisions:
    open: dict[str, dict] = field(default_factory=dict)     # "2.4" -> {title, text, step}
    picked: list[Picked] = field(default_factory=list)      # every entry, at any depth, in file order

    def find(self, words: str) -> Picked:
        want = words.strip().lower()
        hits = [p for p in self.picked if p.lead and want in p.lead.lower()]
        if len(hits) != 1:
            found = "; ".join(repr(p.lead) for p in hits) or "none"
            raise KeyError(f"{words!r} must name exactly one decided entry of {DECISIONS.name} by its opening "
                           f"words; it names {found}")
        return hits[0]


_OPEN = re.compile(r"^- \*\*(\d+\.\d+) (.+?)\*\*(.*)$")
_BULLET = re.compile(r"^(\s*)- (.*)$")
_LEAD = re.compile(r"^\*\*(.+?)\*\*\s*(.*)$", re.S)
_DATE = re.compile(r"^(\d{1,2} [A-Z][a-z]+ \d{4})[,:]?\s*(.*)$", re.S)


def _open_decisions(waiting: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    step, current = "", None
    for line in waiting.splitlines():
        if line.startswith("## "):
            step, current = line[3:].strip(), None
            continue
        m = _OPEN.match(line)
        if m:
            current = {"title": m.group(2).rstrip(".:"), "lines": [m.group(3).lstrip(" .:")], "step": step,
                       "settled": False}
            out[m.group(1)] = current
        elif re.match(r"- \*\*\d", line):
            raise ValueError(f"an open decision's bold title must close on its first line: {line!r}")
        elif current is not None and (line.startswith("  ") or not line.strip()):
            current["lines"].append(line[2:])       # sub-entries keep their own indentation
        else:
            current = None
    for entry in out.values():
        # "*Settled on 20 December: ...*" closes the whole entry; "*Nouns: settled ...*" only a part
        entry["settled"] = bool(re.search(r"\*Settled on ", " ".join(entry["lines"])))
    return out


def _picked(done: str) -> list[Picked]:
    flat: list[Picked] = []
    stack: list[tuple[int, Picked]] = []
    blank = False
    for line in done.splitlines()[1:]:
        if not line.strip():
            blank = True
            continue
        indent = len(line) - len(line.lstrip())
        m = _BULLET.match(line)
        if m:
            while stack and stack[-1][0] >= indent:
                stack.pop()
            entry = Picked("", [m.group(2)], indent == 0)
            if stack:
                stack[-1][1].parts.append(entry)
            stack.append((indent, entry))
            flat.append(entry)
        elif stack:
            # a continuation line belongs to the deepest entry it is indented under
            while len(stack) > 1 and stack[-1][0] >= indent:
                stack.pop()
            parts = stack[-1][1].parts
            if blank or not isinstance(parts[-1], str):
                parts.append(line.strip())
            else:
                parts[-1] += " " + line.strip()
        blank = False

    def finish(entry: Picked, date: str) -> None:
        m = _LEAD.match(entry.parts[0]) if isinstance(entry.parts[0], str) else None
        if m:
            entry.lead = m.group(1)
            entry.parts[0:1] = [m.group(2)] if m.group(2) else []
            dated = _DATE.match(entry.lead) if entry.top else None
            if dated:
                date, entry.lead = dated.group(1), dated.group(2)
        entry.lead = entry.lead[:1].upper() + entry.lead[1:]
        entry.date = date
        for part in entry.parts:
            if isinstance(part, Picked):
                finish(part, date)

    for entry in flat:
        if entry.top:
            finish(entry, "")
    return flat


def parse_decisions(path: Path = DECISIONS) -> Decisions:
    text = path.read_text(encoding="utf-8")
    waiting, _, done = text.partition("\n## Picked so far")
    return Decisions(_open_decisions(waiting), _picked(done))


# --- the clauses -------------------------------------------------------------

@dataclass
class Clause:
    id: str
    title: str
    meta: dict[str, str]
    body: list[str]
    number: int = 0

    @property
    def status(self) -> str:
        return self.meta.get("status", "none")

    def listed(self, key: str) -> list[str]:
        return [part.strip() for part in self.meta.get(key, "").split(";") if part.strip()]

    def interlingua(self) -> list[int]:
        """The numbered clauses of the Interlingua grammar this clause answers ("25-28; 30")."""
        out: list[int] = []
        for item in self.listed("ia"):
            m = re.fullmatch(r"(\d+)(?:\s*-\s*(\d+))?", item)
            if not m:
                raise ValueError(f"#{self.id}: 'ia: {item}' is not a clause number or a range of them")
            first, last = int(m.group(1)), int(m.group(2) or m.group(1))
            if last < first:
                raise ValueError(f"#{self.id}: 'ia: {item}' runs backwards")
            out.extend(range(first, last + 1))
        return out

    @property
    def stage(self) -> str:
        return self.meta.get("stage", "")

    def after(self) -> list[tuple[str, str]]:
        """The clauses to settle before this one: (id, why)."""
        out = []
        for item in self.listed("after"):
            cid, _, why = item.partition("|")
            out.append((cid.strip(), why.strip()))
        return out

    def asks(self) -> list[tuple[str, str]]:
        """What the clause leaves to the user: (question, what stands today)."""
        out = []
        for item in self.listed("ask"):
            question, _, today = item.partition("|")
            out.append((question.strip(), today.strip()))
        return out


@dataclass
class Chapter:
    id: str
    title: str
    part: str
    intro: list[str]
    clauses: list[Clause]


_CLAUSE = re.compile(r"^## (.+?)\s*\{#([a-z0-9-]+)\}\s*$")
_META = re.compile(r"^([a-z]+):\s*(.*)$")


def parse_clauses(path: Path = CLAUSES) -> list[Chapter]:
    chapters: list[Chapter] = []
    clause: Clause | None = None
    in_meta = False
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if line.startswith("# "):
            title = line[2:].strip()
            chapters.append(Chapter("ch-" + re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"), title, "", [], []))
            clause, in_meta = None, True
            continue
        if not chapters:
            continue                        # the file's own heading note
        m = _CLAUSE.match(line)
        if m:
            clause = Clause(m.group(2), m.group(1), {}, [])
            chapters[-1].clauses.append(clause)
            in_meta = True
            continue
        if line.startswith("## "):
            raise ValueError(f"a clause heading needs an id, as in '## Title {{#id}}': {line!r}")
        if in_meta:
            m = _META.match(line)
            if m and clause is None and m.group(1) == "part":
                chapters[-1].part = m.group(2)
                continue
            if m and clause is not None and m.group(1) in META_KEYS:
                clause.meta[m.group(1)] = m.group(2)
                continue
            in_meta = False
        (clause.body if clause is not None else chapters[-1].intro).append(line)

    seen: set[str] = set()
    number = 0
    for chapter in chapters:
        for c in chapter.clauses:
            if c.id in seen or c.id.startswith("ch-") or c.id == "top":
                raise ValueError(f"#{c.id} is taken: by another clause, or by the page (top, ch-...)")
            seen.add(c.id)
            if c.status not in STATUS:
                raise ValueError(f"#{c.id}: status {c.status!r} is not one of {', '.join(STATUS)}")
            if c.status == "decided" and c.asks():
                raise ValueError(f"#{c.id} is decided, so it has nothing to ask")
            if c.status in UNDECIDED and chapter.part != LISTS_ONLY and not c.asks():
                raise ValueError(f"#{c.id} is {c.status}: say in an 'ask:' line what it leaves to the user")
            number += 1
            c.number = number
    return chapters


def check_references(chapters: list[Chapter], decisions: Decisions) -> None:
    """Every decision a clause cites is in the log, as it is written there."""
    for chapter in chapters:
        for c in chapter.clauses:
            for number in c.listed("open"):
                if number not in decisions.open:
                    raise KeyError(f"#{c.id}: decision {number} is not among the open ones in {DECISIONS.name}")
                if decisions.open[number]["settled"]:
                    raise KeyError(f"#{c.id}: decision {number} is marked settled in {DECISIONS.name}; "
                                   f"cite what was picked instead")
            for words in c.listed("picked"):
                decisions.find(words)


# --- the order of the decisions ---------------------------------------------------

@dataclass
class Order:
    """Which clause waits on which. ``said`` holds the links a clause names;
    ``waits`` adds the rules that every pick waits on."""
    staged: list[Clause]
    said: dict[str, list[tuple[Clause, str]]]
    waits: dict[str, set[str]]
    holds: dict[str, set[str]]              # every clause that waits on this one, at any remove

    def groups(self, stage: str) -> list[tuple[str, list[Clause]]]:
        out: dict[str, list[Clause]] = {}
        for c in self.staged:
            if c.stage == stage:
                out.setdefault(c.meta.get("set", ""), []).append(c)
        return list(out.items())

    def outside(self, name: str) -> list[Clause]:
        """What a set waits on beyond its own clauses and the rules."""
        mine = {c.id for c in self.staged if c.meta.get("set") == name}
        seen, out = set(), []
        for cid in sorted(mine):
            for other, _ in self.said.get(cid, []):
                if other.id not in mine and other.id not in seen:
                    seen.add(other.id)
                    out.append(other)
        return sorted(out, key=lambda c: c.number)


def order_of(chapters: list[Chapter]) -> Order:
    """Read the stages and the 'after:' lines, and refuse an order that cannot be followed."""
    clauses = {c.id: c for ch in chapters for c in ch.clauses}
    rank = {name: i for i, name in enumerate(STAGES)}
    staged = [c for c in clauses.values() if c.stage]
    for ch in chapters:
        for c in ch.clauses:
            if c.stage and c.stage not in STAGES:
                raise ValueError(f"#{c.id}: stage {c.stage!r} is not one of {', '.join(STAGES)}")
            if c.asks() and not c.stage:
                raise ValueError(f"#{c.id} asks something: give it a 'stage:' in the order of the decisions")
            if c.status == "decided" and (c.stage or c.after()):
                raise ValueError(f"#{c.id} is decided, so it has no place among the decisions still to make")
            if c.after() and not c.stage:
                raise ValueError(f"#{c.id} waits on something, so it needs a 'stage:'")
    said: dict[str, list[tuple[Clause, str]]] = {}
    for c in staged:
        for cid, why in c.after():
            other = clauses.get(cid)
            if other is None or not other.stage:
                raise KeyError(f"#{c.id} waits on #{cid}, which is not a clause still to be settled")
            if other.stage == "anytime" and c.stage != "anytime":
                raise ValueError(f"#{c.id} waits on #{cid}, which is marked as something nothing waits on")
            if c.stage != "anytime" and rank[other.stage] > rank[c.stage]:
                raise ValueError(f"#{c.id} ({c.stage}) waits on #{cid}, which comes in a later stage ({other.stage})")
            said.setdefault(c.id, []).append((other, why))
    rules = {c.id for c in staged if c.stage == "rules"}
    waits = {c.id: {o.id for o, _ in said.get(c.id, [])} | (rules if c.stage in AFTER_THE_RULES else set())
             for c in staged}
    # every clause upstream of each one; a loop shows as a clause upstream of itself
    upstream: dict[str, set[str]] = {}

    def climb(cid: str, path: tuple[str, ...]) -> set[str]:
        if cid in path:
            raise ValueError("the order of the decisions runs in a circle: " + " → ".join(path + (cid,)))
        if cid not in upstream:
            found: set[str] = set()
            for other in waits[cid]:
                found |= {other} | climb(other, path + (cid,))
            upstream[cid] = found
        return upstream[cid]

    for c in staged:
        climb(c.id, ())
    holds: dict[str, set[str]] = {c.id: set() for c in staged}
    for cid, above in upstream.items():
        for other in above:
            holds[other].add(cid)
    return Order(staged, said, waits, holds)


# --- the Interlingua grammar's outline ------------------------------------------

@dataclass
class Section:
    """A section of the Interlingua grammar: its title, link and numbered clauses."""
    first: int | None
    last: int | None
    depth: int
    title: str
    url: str
    note: str            # why no clause here answers it, where none does

    def holds(self, number: int) -> bool:
        return self.first is not None and self.first <= number <= self.last


@dataclass
class Interlingua:
    sections: list[Section]
    gist: dict[int, str]              # clause number -> what the clause covers, in a line

    @property
    def numbers(self) -> list[int]:
        return sorted(n for s in self.sections if s.first is not None for n in range(s.first, s.last + 1))

    def section(self, number: int) -> Section:
        return next(s for s in self.sections if s.holds(number))


def _tsv(path: Path) -> list[dict[str, str]]:
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
    head = lines[0].split("\t")
    return [dict(zip(head, (line.split("\t") + [""] * len(head))[:len(head)])) for line in lines[1:]]


def parse_interlingua(outline: Path = IA_OUTLINE, clauses: Path = IA_CLAUSES) -> Interlingua:
    sections = [Section(int(r["first"]) if r["first"] else None, int(r["last"]) if r["last"] else None,
                        int(r["depth"]), r["title"], r["url"], r["note"].strip()) for r in _tsv(outline)]
    gist = {int(r["number"]): r["covers"].strip() for r in _tsv(clauses)}
    return Interlingua(sections, gist)


def check_interlingua(chapters: list[Chapter], ia: Interlingua) -> None:
    """Every numbered clause of the Interlingua grammar is answered by a clause
    here, or stands in a section whose note says why none answers it."""
    numbers = set(ia.numbers)
    cited: set[int] = set()
    for chapter in chapters:
        for c in chapter.clauses:
            for number in c.interlingua():
                if number not in numbers:
                    raise KeyError(f"#{c.id}: the Interlingua grammar has no clause {number}")
                cited.add(number)
    loose = sorted(n for n in numbers - cited if not ia.section(n).note)
    if loose:
        raise KeyError("no clause answers the Interlingua grammar's " + ", ".join(f"§{n}" for n in loose)
                       + f": cite them in an 'ia:' line, or give their section a note in {IA_OUTLINE.name}")
    missing = sorted(numbers - set(ia.gist))
    if missing:
        raise KeyError(f"{IA_CLAUSES.name} has no line for " + ", ".join(f"§{n}" for n in missing))


# --- live tables ---------------------------------------------------------------

class Data:
    """What the tables are read from. Loaded once, and only if a clause asks."""

    def __init__(self) -> None:
        if not LEXICON.exists():
            raise SystemExit(f"{LEXICON.relative_to(ROOT)} is missing: run scripts/run_vulgultra.py first")
        self.lexicon = json.loads(LEXICON.read_text(encoding="utf-8"))
        self.roots: dict[str, dict] = self.lexicon["roots"]
        self.norms = json.loads(SOUND_NORMS.read_text(encoding="utf-8")) if SOUND_NORMS.exists() else {}
        from vulgultra.romance_swadesh import LECT_BRANCHES, LECT_NAMES, SENTENCES, concepts
        self.branches, self.names, self.sentences = LECT_BRANCHES, LECT_NAMES, SENTENCES
        self.concepts = {row["id"]: row for row in concepts()}
        self.noun_endings = {slot: text for cls in self.lexicon.get("noun_endings", {}).values()
                             for slot, text in cls.items()}
        self.adj_endings = dict(self.lexicon.get("adj_endings", {}))
        self.verb_endings = next(iter(self.lexicon.get("verb_endings", {}).values()), {})

    def lect(self, code: str) -> str:
        return self.names.get(code, code)

    def source(self, root: dict) -> str:
        return f"{esc(self.lect(root['source_lang']))} <em>{esc(root['source_word'])}</em>"

    def gloss(self, cid: str) -> str:
        return GLOSS.get(cid) or self.roots.get(cid, {}).get("gloss_en") or cid.replace("_", " ")


# Meanings whose label in the word list is a code, not a word.
GLOSS = {"i": "I", "you_sg": "you (one)", "you_pl": "you (several)", "def_art": "the",
         "cat_f": "cat (female)", "dog_f": "dog (female)"}


def vu(word: str) -> str:
    return f'<span class="vu">{esc(word)}</span>'


def table(head: list[str], rows: list[list[str]], cls: str = "") -> str:
    th = "".join(f"<th>{cell}</th>" for cell in head)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f'<div class="scroll"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def lettered(word: str) -> bool:
    return "⟨" not in word


def t_lects(d: Data, _: dict) -> str:
    label = {"ibero": "Ibero-Romance", "occitano": "Occitano-Romance", "oil": "Oïl", "arpitan": "Arpitan",
             "gallo_italian": "Gallo-Italian", "italo_dalmatian": "Italo-Dalmatian", "rhaeto": "Rhaeto-Romance",
             "sardinian": "Sardinian", "eastern": "Eastern"}
    rows = [[esc(label.get(branch, branch)), ", ".join(esc(d.lect(code)) for code in codes), str(len(codes))]
            for branch, codes in d.branches.items()]
    return table(["Branch", "Languages", "No."], rows)


def t_letters(d: Data, _: dict) -> str:
    from vulgultra.phonology_constants import GLIDE_ALONE, IPA_TO_ORTHO
    by_letter: dict[str, list[str]] = {}
    for sound, letter in IPA_TO_ORTHO.items():
        by_letter.setdefault(letter, []).append(sound)
    with_sound = d.norms.get("lects_with", {})

    def example(sound: str) -> str:
        best = None
        for cid, root in d.roots.items():
            if sound in root["ipa"] and lettered(root["orthography"]):
                key = (len(root["ipa"]), cid)
                if best is None or key < best[0]:
                    best = (key, cid, root)
        if best is None:
            return "—"
        _, cid, root = best
        return f"{vu(root['orthography'])} “{esc(d.gloss(cid))}” ({d.source(root)})"

    rows = []
    for letter in sorted(by_letter):
        for sound in sorted(by_letter[letter], key=lambda s: s in GLIDE_ALONE):
            what = f"/{esc(sound)}/"
            if sound in GLIDE_ALONE:
                what += " (the glide)"
            count = with_sound.get(sound)
            rows.append([f"<b>{esc(letter)}</b>", what, example(sound), f"{count} of 36" if count else "—"])
    rows.append(["<b>y</b>", "/j/ between two vowels, or with no vowel beside it", "—", "—"])
    return table(["Letter", "Sound", "As in", "Languages with the sound"], rows, "letters")


def t_norm_sounds(d: Data, _: dict) -> str:
    from vulgultra.phonology_constants import IPA_TO_ORTHO
    consensus = d.norms.get("consensus")
    if not consensus:
        return '<p class="missing">data/sound_norms.json is missing: run scripts/sound_norms.py.</p>'
    with_sound = d.norms.get("lects_with", {})
    size = d.norms.get("inventory_size", {})
    chips = "".join(
        f'<span class="chip{"" if s in IPA_TO_ORTHO else " bare"}" title="in {with_sound.get(s, "?")} of 36 languages">'
        f'{esc(s)}<small>{with_sound.get(s, "")}</small></span>' for s in consensus)
    bare = [s for s in consensus if s not in IPA_TO_ORTHO]
    note = (f"{len(consensus)} sounds, against {size.get('median', '?'):g} in the median language "
            f"(from {size.get('min', '?')} to {size.get('max', '?')}). "
            f"The small number is how many of the 36 languages have the sound. "
            f"Outlined: no letter yet ({', '.join(bare)}).") if size else ""
    return f'<p class="chips">{chips}</p><p class="note">{esc(note)}</p>'


def t_unlettered(d: Data, _: dict) -> str:
    from vulgultra.phonology_constants import IPA_TO_ORTHO
    count: Counter[str] = Counter()
    for root in d.roots.values():
        for sound in set(root["ipa"]):
            if sound not in IPA_TO_ORTHO:
                count[sound] += 1
    with_one = sum(1 for root in d.roots.values() if not lettered(root["orthography"]))
    chips = "".join(f'<span class="chip bare">{esc(s)}<small>{n}</small></span>' for s, n in count.most_common())
    return (f'<p class="chips">{chips}</p><p class="note">{len(count)} sounds without a letter are in the current '
            f'roots, and {with_one} of the {len(d.roots)} roots have at least one. The small number is how many '
            f'roots use the sound.</p>')


def t_outside(d: Data, _: dict) -> str:
    """The sounds in the current roots that the decided inventory does not have."""
    import unicodedata
    inside = {unicodedata.normalize("NFD", s) for s in d.norms.get("inventory", [])}
    if not inside:
        return '<p class="missing">data/sound_norms.json is missing: run scripts/sound_norms.py.</p>'
    count: Counter[str] = Counter()
    hit = 0
    for root in d.roots.values():
        out = {s for s in root["ipa"] if unicodedata.normalize("NFD", s) not in inside}
        count.update(out)
        hit += bool(out)
    chips = "".join(f'<span class="chip bare">{esc(s)}<small>{n}</small></span>' for s, n in count.most_common())
    return (f'<p class="chips">{chips}</p><p class="note">{len(count)} sounds outside the inventory are in the current '
            f'roots, and {hit} of the {len(d.roots)} roots have at least one. The small number is how many roots '
            f'use the sound.</p>')


def t_homophones(d: Data, _: dict) -> str:
    same: dict[tuple, list[str]] = {}
    for cid, root in d.roots.items():
        same.setdefault(tuple(root["ipa"]), []).append(cid)
    rows = [[vu(d.roots[ids[0]]["orthography"]), " · ".join(esc(d.gloss(c)) for c in ids),
             " · ".join(d.source(d.roots[c]) for c in ids)]
            for ids in same.values() if len(ids) > 1]
    if not rows:
        return '<p class="note">No two words of the current build sound the same.</p>'
    return (f'<p>In the current build {len(rows)} words stand for more than one meaning:</p>'
            + table(["Word", "Meanings", "From"], rows))


def _examples(d: Data, pos: str, classes: list[tuple[str, str]]) -> list[tuple[str, dict]]:
    """One root of each kind, the first in the word list's order."""
    found: dict[str, tuple[str, dict]] = {}
    rest: list[tuple[str, dict]] = []
    for cid, row in d.concepts.items():
        root = d.roots.get(cid)
        if not root or (root.get("pos") or row["pos"]) != pos or not lettered(root["orthography"]):
            continue
        last = root["orthography"][-1]
        for name, letters in classes:
            if (last in letters if letters else last not in "aeiouíú"):
                if name in found:
                    rest.append((cid, root))
                else:
                    found[name] = (cid, root)
                break
    picked = [found[name] for name, _ in classes if name in found]
    return picked + rest[:max(0, 4 - len(picked))]


def t_noun_table(d: Data, _: dict) -> str:
    from vulgultra.realize import inflect_noun, lects_of, noun_gender
    e = d.noun_endings
    theme = str(d.lexicon.get("metadata", {}).get("noun_theme", "")).removeprefix("lect:")
    cells = table(["", "Masculine", "Feminine"],
                  [["Singular", "the root", "the root"],
                   ["Plural", f"-{esc(e.get('m_pl', ''))}", f"-{esc(e.get('f_pl', ''))}"]], "small")
    rows = []
    for cid, root in _examples(d, "noun", [("consonant", ""), ("o", "ou"), ("a", "a"), ("e", "e")]):
        lects = lects_of(root["source_lang"])
        gender = noun_gender(cid, root["orthography"], lects)
        forms = [inflect_noun(root["orthography"], gender, n, e, lects=lects) for n in ("sg", "pl")]
        rows.append([esc(d.gloss(cid)), gender, vu(forms[0]), vu(forms[1]), d.source(root)])
    note = f'<p class="note">The plural endings are the block the build chose: {esc(d.lect(theme))}\'s.</p>' if theme else ""
    return cells + note + table(["Meaning", "Gender", "Singular", "Plural", "The root is"], rows)


def t_adj_table(d: Data, _: dict) -> str:
    from vulgultra.realize import inflect_adj, lects_of
    rows = []
    for cid, root in _examples(d, "adj", [("consonant", ""), ("o", "ou"), ("a", "a"), ("e", "e")]):
        lects = lects_of(root["source_lang"])
        forms = [inflect_adj(root["orthography"], g, n, d.adj_endings, lects=lects)
                 for g, n in (("m", "sg"), ("f", "sg"), ("m", "pl"), ("f", "pl"))]
        rows.append([esc(d.gloss(cid)), *map(vu, forms), d.source(root)])
    return table(["Meaning", "Masc. sing.", "Fem. sing.", "Masc. plural", "Fem. plural", "The root is"], rows)


def t_articles(d: Data, _: dict) -> str:
    from vulgultra.morphology_constants import ARTICLES
    out = table(["", "Masculine", "Feminine"],
                [["Singular", vu(ARTICLES["m_sg"]), vu(ARTICLES["f_sg"])],
                 ["Plural", vu(ARTICLES["m_pl"]), vu(ARTICLES["f_pl"])]], "small")
    root = d.roots.get("def_art")
    if root:
        out += (f'<p class="note">The word list also has the meaning “the”, picked like any other word: '
                f'{vu(root["orthography"])} ({d.source(root)}).</p>')
    return out


PERSON_LABEL = {"1sg": "I", "2sg": "you (one)", "3sg": "he, she, it", "1pl": "we", "2pl": "you (several)", "3pl": "they"}


def t_copula(d: Data, _: dict) -> str:
    from vulgultra.morphology_constants import COPULA_PRS
    rows = [[PERSON_LABEL[p], vu(COPULA_PRS[p])] for p in ("1sg", "2sg", "3sg", "1pl", "2pl", "3pl")]
    return table(["Person", "Present"], rows, "small")


def t_roots(d: Data, args: dict) -> str:
    if "ids" in args:
        ids = [cid for cid in args["ids"].split(",") if cid in d.roots]
    else:
        ids = [cid for cid, row in d.concepts.items()
               if cid in d.roots and (d.roots[cid].get("pos") or row["pos"]) == args.get("pos")]
    rows = [[esc(d.gloss(cid)), vu(d.roots[cid]["orthography"]), str(d.roots[cid]["syllables"]), d.source(d.roots[cid])]
            for cid in ids]
    return table(["Meaning", "Word", "Syllables", "From"], rows)


TAM_LABEL = {
    "indicative.present": "Present", "indicative.imperfect": "Imperfect", "indicative.preterite": "Preterite",
    "indicative.future": "Future", "indicative.pluperfect": "Pluperfect",
    "subjunctive.present": "Subjunctive present", "subjunctive.imperfect": "Subjunctive imperfect",
    "subjunctive.future": "Subjunctive future", "conditional": "Conditional", "imperative": "Imperative",
}
PERSON_HEAD = ["1st sing.", "2nd sing.", "3rd sing.", "1st plural", "2nd plural", "3rd plural"]


def t_tenses(d: Data, _: dict) -> str:
    import verb_ending_candidates as vec
    return "<ol class=\"cols\">" + "".join(f"<li>{esc(TAM_LABEL.get(t, t))}</li>" for t in vec.TAMS) + "</ol>"


def t_verb_picks(d: Data, _: dict) -> str:
    """The hand-written paradigms, laid out as docs/eval/verb_picks.html lays
    them out: a short row is lined up with the persons by the harvest."""
    import build_verb_picks as picks
    named, _lemmas = picks.vec.load_named()
    regular, _notes = picks.vec.load_regular()
    out = []
    for verb in picks.parse(VERB_NOTES):
        if not verb["rows"]:
            continue
        kind, harvest = picks.harvest_for(verb["title"], named, regular)
        rows, filled, wanted = [], 0, 0
        for tam, items in verb["rows"]:
            cells = []
            for item in picks.place(items, kind, harvest.get(tam) or {}):
                if item is None:                    # written n/a: the slot has no form
                    cells.append('<span class="gap">none</span>')
                    continue
                wanted += 1
                if item is picks.MISSING:
                    cells.append('<span class="gap">to pick</span>')
                else:
                    filled += 1
                    note = f' <small>{esc(item[1].strip("()[] "))}</small>' if item[1] else ""
                    cells.append(vu(item[0]) + note)
            rows.append([esc(TAM_LABEL.get(tam, tam)), *cells])
        out.append(f'<h4>{vu(verb["title"])} <small>{filled} of {wanted} forms picked in the rows begun, '
                   f'{len(rows)} of {len(TAM_LABEL)} rows</small></h4>' + table(["", *PERSON_HEAD], rows, "paradigm"))
    return "".join(out) or '<p class="missing">No verb is picked yet.</p>'


def t_verb_build(d: Data, _: dict) -> str:
    e = d.verb_endings
    tenses = [("prs", "Present"), ("pst", "Past"), ("fut", "Future"), ("prs_subj", "Subjunctive present"),
              ("pst_subj", "Subjunctive past"), ("fut_subj", "Subjunctive future")]
    rows = [[label, *(f"-{esc(e.get(f'{key}_{p}', ''))}" for p in ("1sg", "2sg", "3sg", "1pl", "2pl", "3pl"))]
            for key, label in tenses]
    lects = esc(str(d.lexicon.get("metadata", {}).get("verb_lect", "")))
    return (f'<details><summary>The endings the build attaches today (nobody picked them)</summary>'
            f'{table(["", *PERSON_HEAD], rows, "paradigm")}<p class="note">Each cell was taken on its own, from whichever language '
            f'had the shortest (<code>{lects}</code>), so the rows do not make one paradigm.</p></details>')


def t_verb_nonfinite(d: Data, _: dict) -> str:
    e = d.verb_endings
    names = (("inf", "Infinitive"), ("ptcp_act", "Active participle"), ("ptcp_pas", "Passive participle"),
             ("imp_2sg", "Imperative, to one"), ("imp_2pl", "Imperative, to several"))
    rows = [[label, f"-{esc(e[key])}"] for key, label in names if key in e]
    return table(["Form", "Ending the build attaches today"], rows, "small")


def t_sentences(d: Data, _: dict) -> str:
    from vulgultra.realize import form_syllables, realize_sentence
    import es_pt_beta
    candidates = es_pt_beta.load_candidates(CANDIDATES) if CANDIDATES.exists() else None
    out = []
    for sent in d.sentences:
        tokens = list(sent["tokens"])
        if any(t != "def_art" and t not in d.roots for t in tokens):
            continue
        words = realize_sentence(tokens, d.roots, d.verb_endings, d.adj_endings,
                                 candidates=candidates, noun_endings=d.noun_endings)
        line = " ".join(w["form"] for w in words)
        gloss = "".join(
            f'<span class="g"><b>{esc(w["form"])}</b><i>'
            f'{"placeholder" if w["concept"] in ("def_art", "copula") else esc(d.lect(w["src"]))}</i></span>'
            for w in words)
        syllables = sum(form_syllables(w["form"]) for w in words)
        out.append(f'<div class="sentence"><p class="line">{vu(line[:1].upper() + line[1:] + ".")}</p>'
                   f'<p class="ref">Spanish <em>{esc(sent["es"])}</em> · Portuguese <em>{esc(sent["pt"])}</em> · '
                   f'{syllables} syllables</p><div class="gloss">{gloss}</div></div>')
    return "".join(out)


def t_wordlist(d: Data, _: dict) -> str:
    pos_name = {"noun": "noun", "verb": "verb", "adj": "adjective", "pron": "pronoun", "det": "determiner",
                "adv": "adverb", "num": "numeral", "adp": "preposition", "conj": "conjunction"}
    rows = []
    for cid in sorted(d.roots, key=lambda c: d.gloss(c).lower()):
        root = d.roots[cid]
        pos = root.get("pos") or d.concepts.get(cid, {}).get("pos", "")
        rows.append([esc(d.gloss(cid)), esc(pos_name.get(pos, pos)), vu(root["orthography"]),
                     str(root["syllables"]), d.source(root)])
    return ('<p><input class="tablefilter" type="search" placeholder="Filter the word list" '
            'aria-label="Filter the word list"></p>'
            + table(["English", "Kind", "Vulgultra", "Syllables", "From"], rows, "wordlist"))


TABLES = {
    "lects": t_lects, "letters": t_letters, "norm_sounds": t_norm_sounds, "unlettered": t_unlettered, "outside": t_outside, "homophones": t_homophones,
    "noun_table": t_noun_table, "adj_table": t_adj_table, "articles": t_articles, "copula": t_copula,
    "roots": t_roots, "tenses": t_tenses, "verb_picks": t_verb_picks, "verb_build": t_verb_build, "verb_nonfinite": t_verb_nonfinite,
    "sentences": t_sentences, "wordlist": t_wordlist,
    # these two are filled in by render(), which knows which clause cites which decision
    "waiting": None, "open_decisions": None, "picked_list": None, "interlingua": None, "order": None,
}
_DIRECTIVE = re.compile(r"^\{\{([a-z_]+)((?:\s+[a-z]+=\S+)*)\s*\}\}$")


def directives(chapters: list[Chapter]) -> set[str]:
    return {m.group(1) for ch in chapters for c in ch.clauses for line in c.body
            if (m := _DIRECTIVE.match(line.strip()))}


# --- the page ----------------------------------------------------------------

_RULE = re.compile(r"^:?-{2,}:?$")


def blocks(lines: list[str], fill=None, base: str = "") -> str:
    """Paragraphs, lists and tables of a piece of Markdown. ``fill`` turns a
    ``{{table}}`` line into its HTML."""
    out, para, items, rows = [], [], [], []

    def flush() -> None:
        if para:
            out.append(f"<p>{inline(' '.join(para), base)}</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(item, base)}</li>" for item in items) + "</ul>")
            items.clear()
        if rows:
            cells = [[inline(cell, base) for cell in row] for row in rows if not all(_RULE.match(c) for c in row)]
            out.append(table(cells[0], cells[1:]))
            rows.clear()

    for line in lines:
        text = line.strip()
        m = _DIRECTIVE.match(text) if fill else None
        if m:
            flush()
            args = dict(part.split("=", 1) for part in m.group(2).split())
            out.append(fill(m.group(1), args))
        elif not text:
            flush()
        elif text.startswith("|"):
            if para or items:
                flush()
            rows.append([cell.strip() for cell in text.strip("|").split("|")])
        elif text.startswith("- "):
            if para or rows:
                flush()
            items.append(text[2:])
        elif items and line.startswith("  "):
            items[-1] += " " + text
        else:
            if items or rows:
                flush()
            para.append(text)
    flush()
    return "".join(out)


def picked_html(entry: Picked, base: str = "../") -> str:
    """A decided entry as it is written in the log: its words, then its
    paragraphs and sub-entries."""
    out, items = [], []
    lead = f"<strong>{inline(entry.lead, base)}</strong> " if entry.lead else ""

    def flush() -> None:
        if items:
            out.append("<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>")
            items.clear()

    for part in entry.parts:
        if isinstance(part, Picked):
            items.append(picked_html(part, base))
        else:
            flush()
            out.append(f"<p>{lead}{inline(part, base)}</p>")
            lead = ""
    flush()
    if lead:
        out.insert(0, f"<p>{lead}</p>")
    return "".join(out)


def spans(numbers: list[int]) -> str:
    """1, 2, 3, 7 as "1–3, 7"."""
    out, run = [], []
    for n in sorted(set(numbers)) + [None]:
        if run and n is not None and n == run[-1] + 1:
            run.append(n)
            continue
        if run:
            out.append(str(run[0]) if len(run) == 1 else f"{run[0]}–{run[-1]}")
        run = [n]
    return ", ".join(out)


def provenance(c: Clause, decisions: Decisions, ia: "Interlingua | None" = None, order: "Order | None" = None) -> str:
    out = []
    if order is not None and c.stage:
        said = order.said.get(c.id, [])
        first = " · ".join(f'<a class="ref" href="#{o.id}">§{o.number}</a> {inline(o.title)}'
                           + (f" <span class=\"now\">({inline(why)})</span>" if why else "") for o, why in said)
        if c.stage in AFTER_THE_RULES:
            first += (" · " if first else "") + '<a href="#order">every rule of the game</a>'
        held = len(order.holds[c.id])
        parts = [f"Waits on: {first}" if first else "Waits on nothing"]
        parts.append(f"holds up {held} other clause{'s' if held != 1 else ''}" if held else "nothing waits on it")
        out.append(f'<p class="see order"><a class="stagetag" href="#order">{esc(STAGES[c.stage][0])}</a> '
                   f'{". ".join(parts[:1])}; {parts[1]}.</p>')
    for words in c.listed("picked"):
        p = decisions.find(words)
        out.append(f'<div class="prov decided"><span class="tag">Decided {esc(p.date)}</span>{picked_html(p)}</div>')
    for said in c.listed("said"):
        date, _, quote = said.partition("|")
        out.append(f'<div class="prov decided"><span class="tag">In your words, {esc(date.strip())}</span>'
                   f'<p>{inline(quote.strip())}</p></div>')
    for number in c.listed("open"):
        entry = decisions.open[number]
        title, lines = f'**{entry["title"]}.**', entry["lines"]
        if lines and lines[0][:1] == ",":           # the title runs on: "**Personal pronouns**, by person and role"
            title, lines = "", [f'**{entry["title"]}**{lines[0]}'] + lines[1:]
        head = f"<p>{inline(title, base='../')}</p>" if title else ""
        out.append(f'<div class="prov open"><span class="tag">Waiting on you: decision {esc(number)}</span>'
                   f'{head}{blocks(lines, base="../")}</div>')
    see = c.listed("see")
    if see:
        links = []
        for item in see:
            label, _, url = item.partition("|")
            links.append(f'<a href="{html.escape(url.strip())}">{esc(label.strip())}</a>')
        out.append(f'<p class="see">Evidence: {" · ".join(links)}</p>')
    cited = c.interlingua()
    if ia is not None and cited:
        parts = []
        for section in ia.sections:
            mine = [n for n in cited if section.holds(n)]
            if mine:
                parts.append(f'<a href="{html.escape(section.url)}">{esc(section.title)}</a> §{spans(mine)}')
        out.append(f'<p class="see ia">In the Interlingua grammar: {" · ".join(parts)} '
                   f'<a class="ref" href="#interlingua">all of it ↓</a></p>')
    return "".join(out)


def badge(status: str) -> str:
    return f'<span class="badge s-{status}">{STATUS[status][0]}</span>'


def waiting(chapters: list[Chapter]) -> list[tuple[int, Chapter, Clause, str, str]]:
    """Every question the clauses leave to the user, numbered in the page's order."""
    out, n = [], 0
    for ch in chapters:
        for c in ch.clauses:
            for question, today in c.asks():
                n += 1
                out.append((n, ch, c, question, today))
    return out


def waiting_text(chapters: list[Chapter]) -> str:
    """The same list as plain Markdown, for a terminal or a message."""
    lines, chapter = [], None
    for n, ch, c, question, today in waiting(chapters):
        if ch is not chapter:
            chapter = ch
            lines.append(f"\n**{ch.title}**")
        marks = ", ".join(c.listed("open"))
        where = f"§{c.number}, {STATUS[c.status][0].lower()}" + (f", decision {marks}" if marks else "")
        lines.append(f"{n}. {question} {today} ({where})")
    return "\n".join(lines).strip()


def render(chapters: list[Chapter], decisions: Decisions, data: Data | None, ia: Interlingua | None = None) -> str:
    ia = ia or parse_interlingua()
    order = order_of(chapters)
    cited_open: dict[str, list[Clause]] = {}
    cited_picked: dict[int, list[Clause]] = {}
    cited_ia: dict[int, list[Clause]] = {}
    for ch in chapters:
        for c in ch.clauses:
            for number in c.interlingua():
                cited_ia.setdefault(number, []).append(c)
            for number in c.listed("open"):
                cited_open.setdefault(number, []).append(c)
            for words in c.listed("picked"):
                cited_picked.setdefault(id(decisions.find(words)), []).append(c)

    def back(clauses: list[Clause]) -> str:
        return " ".join(f'<a class="ref" href="#{c.id}">§{c.number}</a>' for c in clauses)

    asked = waiting(chapters)
    ask_number = {(c.id, question): n for n, _, c, question, _ in asked}

    def fill(name: str, args: dict) -> str:
        if name == "waiting":
            items, chapter = [], None
            for n, ch, c, question, today in asked:
                if ch is not chapter:
                    chapter = ch
                    items.append(f'<li class="step">{esc(ch.title)}</li>')
                items.append(f'<li data-status="{c.status}"><b>{n}</b> {inline(question)} '
                             f'<span class="now">{inline(today)}</span> <span class="where">'
                             f'<span class="dot s-{c.status}" title="{STATUS[c.status][0]}"></span>{back([c])}</span></li>')
            return f'<ul class="decisions waiting">{"".join(items)}</ul>'
        if name == "order":
            boxes = []
            for n, (stage, (title, why)) in enumerate(STAGES.items(), 1):
                groups = []
                for group, members in order.groups(stage):
                    items = []
                    for c in members:
                        said = order.said.get(c.id, [])
                        after = ", ".join(f'<a class="ref" href="#{o.id}" title="{html.escape(plain(inline(why)))}">§{o.number}</a>'
                                          for o, why in said)
                        held = len(order.holds[c.id])
                        items.append(
                            f'<li><span class="dot s-{c.status}" title="{STATUS[c.status][0]}"></span>'
                            f'<a href="#{c.id}"><span class="n">§{c.number}</span> {inline(c.title)}</a>'
                            + (f' <span class="after">after {after}</span>' if after else "")
                            + (f' <span class="holds" title="Clauses that wait on this one, at any remove">holds up {held}</span>'
                               if held else "") + "</li>")
                    beyond = order.outside(group) if stage == "sets" else []
                    closed = ""
                    if stage == "sets":
                        closed = ('<span class="shut">closed on itself</span>' if not beyond else
                                  '<span class="shut open">outside itself it waits on ' + back(beyond) + "</span>")
                    groups.append(f'<div class="set"><h5>{esc(group[:1].upper() + group[1:])} {closed}</h5>'
                                  f'<ul>{"".join(items)}</ul></div>')
                side = " side" if stage == "anytime" else ""
                label = "·" if stage == "anytime" else str(n)
                boxes.append(f'<section class="stage{side}"><h4><span class="k">{label}</span> {esc(title)}</h4>'
                             f'<p>{esc(why)}</p><div class="sets">{"".join(groups)}</div></section>')
            return f'<div class="flow">{"".join(boxes)}</div>'
        if name == "interlingua":
            rows = []
            for section in ia.sections:
                span = "" if section.first is None else (
                    f"§{section.first}" if section.first == section.last else f"§{section.first}–{section.last}")
                note = f'<span class="now">{inline(section.note)}</span>' if section.note else ""
                rows.append(f'<tr class="sec d{min(section.depth, 3)}"><th colspan="2"><a href="{html.escape(section.url)}">'
                            f'{esc(section.title)}</a> <small>{span}</small></th><td>{note}</td></tr>')
                if section.first is None:
                    continue
                for number in range(section.first, section.last + 1):
                    here = back(cited_ia.get(number, [])) or (
                        '<span class="gap">see the section</span>' if section.note else '<span class="missing">no clause</span>')
                    rows.append(f'<tr id="ia{number}"><td class="n">§{number}</td><td>{inline(ia.gist.get(number, ""))}</td>'
                                f'<td class="here">{here}</td></tr>')
            return ('<div class="scroll"><table class="concord"><thead><tr><th colspan="2">Interlingua grammar</th>'
                    f'<th>Here</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
        if name == "open_decisions":
            items, step = [], None
            for number, entry in decisions.open.items():
                if entry["step"] != step:
                    step = entry["step"]
                    items.append(f'<li class="step">{esc(step)}</li>')
                if entry["settled"]:
                    where = '<span class="done">settled</span>'
                else:
                    where = back(cited_open.get(number, [])) or '<span class="gap">no clause yet</span>'
                items.append(f'<li><b>{esc(number)}</b> {inline(entry["title"], base="../")} <span class="where">{where}</span></li>')
            return f'<ul class="decisions">{"".join(items)}</ul>'
        if name == "picked_list":
            items = []
            for p in decisions.picked:
                if not p.lead:
                    continue
                where = back(cited_picked.get(id(p), []))
                when = f"<b>{esc(p.date)}</b> " if p.top else ""
                items.append(f'<li class="{"" if p.top else "sub"}">{when}{inline(p.lead, base="../")} '
                             f'<span class="where">{where}</span></li>')
            return f'<ul class="decisions">{"".join(items)}</ul>'
        if name not in TABLES:
            raise KeyError(f"{{{{{name}}}}} is not a table this script knows")
        return TABLES[name](data, args)

    counts = Counter(c.status for ch in chapters for c in ch.clauses)
    total = sum(counts.values())

    index, side, body = [], [], []
    part = None
    for ch in chapters:
        if ch.part != part:
            part = ch.part
            if part:
                index.append(f'<h3 class="part">{esc(part)}</h3>')
                side.append(f'<p class="part">{esc(part)}</p>')
        entries = "".join(
            f'<li data-status="{c.status}" data-id="{c.id}"><a href="#{c.id}"><span class="n">§{c.number}</span>'
            f'<span class="t">{inline(c.title)}</span><span class="dot s-{c.status}" title="{STATUS[c.status][0]}"></span></a></li>'
            for c in ch.clauses)
        span = f"§{ch.clauses[0].number}–{ch.clauses[-1].number}" if ch.clauses else ""
        index.append(f'<section class="card" data-chapter="{ch.id}"><h4><a href="#{ch.id}">{esc(ch.title)}</a>'
                     f'<small>{span}</small></h4><ol>{entries}</ol></section>')
        side.append(f'<details data-chapter="{ch.id}"><summary><a href="#{ch.id}">{esc(ch.title)}</a></summary>'
                    f'<ol>{entries}</ol></details>')
        clauses = []
        for c in ch.clauses:
            asks = "".join(
                f'<p class="ask"><a class="tag" href="#waiting" title="The list of everything waiting on you">'
                f'Yours to decide · {ask_number[(c.id, question)]}</a> {inline(question)} '
                f'<span class="now">{inline(today)}</span></p>'
                for question, today in c.asks())
            content = asks + blocks(c.body, fill) + provenance(c, decisions, ia, order)
            clauses.append(
                f'<article class="clause" id="{c.id}" data-status="{c.status}" data-text="{html.escape(plain(c.title + " " + content))}">'
                f'<h3><a class="num" href="#{c.id}" title="Link to this clause">§{c.number}</a> '
                f'<span class="title">{inline(c.title)}</span> {badge(c.status)}'
                f'<a class="up" href="#top" title="Back to the list of all clauses">all clauses ↑</a></h3>{content}</article>')
        intro = blocks(ch.intro, fill)
        body.append(f'<section class="chapter" id="{ch.id}"><h2>{esc(ch.title)}</h2>{intro}{"".join(clauses)}</section>')

    legend = "".join(
        f'<button type="button" class="status" data-status="{key}" aria-pressed="false" title="{html.escape(why)}">'
        f'<span class="dot s-{key}"></span>{label} <b>{counts.get(key, 0)}</b></button>'
        for key, (label, why) in STATUS.items())
    explain = "".join(f"<li>{badge(key)} {esc(why)}</li>" for key, (_, why) in STATUS.items())

    return PAGE.format(
        style=STYLE, script=SCRIPT, legend=legend, explain=explain, total=total, chapters=len(chapters),
        asked=len(asked),
        index="".join(index), side="".join(side), body="".join(body),
    )


STYLE = """
:root {
  --bg: #fbfaf7; --panel: #ffffff; --ink: #1d1b16; --soft: #5f5a4f; --line: #e3dfd5; --accent: #7a3b1e;
  --vu: #5b2a86; --code: #f1eee6;
  --decided: #1f7a4d; --build: #1f5fa8; --draft: #a86a00; --open: #b3261e; --none: #7a766c;
  --decided-bg: #e8f4ec; --open-bg: #fbeceb;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #15140f; --panel: #1d1b16; --ink: #ece8dc; --soft: #a8a290; --line: #34312a; --accent: #e0a07c;
    --vu: #cfa8f5; --code: #26231c;
    --decided: #6fcf97; --build: #7fb2f0; --draft: #e3b04b; --open: #f28b82; --none: #9a958a;
    --decided-bg: #17271d; --open-bg: #2c1a18;
  }
}
* { box-sizing: border-box; }
html { scroll-padding-top: 4.2rem; }   /* a link jumps: sliding across a long page is slow */
body { margin: 0; background: var(--bg); color: var(--ink);
  font: 17px/1.55 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
a { color: var(--accent); }
code { font: 0.86em ui-monospace, SFMono-Regular, Menlo, monospace; background: var(--code); padding: 0.05em 0.3em; border-radius: 4px; }
.ui, header.bar, aside, .badge, .tag, .card, .status, table, .note, .see, .ref, h3 .up, .gap, .chip, small {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }

header.bar { position: sticky; top: 0; z-index: 5; display: flex; gap: 0.8rem; align-items: center; flex-wrap: wrap;
  padding: 0.55rem 1.2rem; background: color-mix(in srgb, var(--bg) 92%, transparent); backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--line); font-size: 0.86rem; }
header.bar .brand { font-weight: 700; color: var(--ink); text-decoration: none; letter-spacing: 0.01em; }
header.bar input { flex: 1 1 14rem; max-width: 24rem; font: inherit; padding: 0.4rem 0.7rem; border: 1px solid var(--line);
  border-radius: 8px; background: var(--panel); color: var(--ink); }
header.bar .count { color: var(--soft); }
.status { font-size: 0.8rem; display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.25rem 0.6rem;
  border: 1px solid var(--line); border-radius: 999px; background: var(--panel); color: var(--ink); cursor: pointer; }
.status b { color: var(--soft); font-weight: 600; }
.status[aria-pressed="true"] { border-color: var(--ink); box-shadow: inset 0 0 0 1px var(--ink); }
.dot { width: 0.6rem; height: 0.6rem; border-radius: 50%; display: inline-block; flex: none; }
.s-decided { --c: var(--decided); } .s-build { --c: var(--build); } .s-draft { --c: var(--draft); }
.s-open { --c: var(--open); } .s-none { --c: var(--none); }
.dot { background: var(--c); }
.dot.s-none { background: transparent; box-shadow: inset 0 0 0 2px var(--c); }
.badge { font-size: 0.68rem; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; color: var(--c);
  border: 1px solid var(--c); border-radius: 4px; padding: 0.1em 0.45em; vertical-align: 0.15em; white-space: nowrap; }

.layout { display: grid; grid-template-columns: 17rem minmax(0, 1fr); max-width: 86rem; margin: 0 auto; }
aside { position: sticky; top: 3.1rem; align-self: start; height: calc(100vh - 3.1rem); overflow: auto;
  padding: 1rem 0.6rem 3rem 1.2rem; font-size: 0.82rem; border-right: 1px solid var(--line); }
aside .part { margin: 1rem 0 0.2rem; font-size: 0.68rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--soft); }
aside details { margin: 0.1rem 0; }
aside summary { cursor: pointer; padding: 0.15rem 0; font-weight: 600; }
aside summary a { color: var(--ink); text-decoration: none; }
aside ol, .card ol { list-style: none; margin: 0; padding: 0; }
aside li a, .card li a { display: flex; gap: 0.45rem; align-items: baseline; padding: 0.12rem 0.3rem; border-radius: 5px;
  color: var(--ink); text-decoration: none; }
aside li a:hover, .card li a:hover { background: var(--code); }
aside li a.here { background: var(--code); font-weight: 600; }
.n { color: var(--soft); font-variant-numeric: tabular-nums; min-width: 2.1rem; flex: none; font-size: 0.92em; }
.t { flex: 1; }
li .dot { align-self: center; }

main { padding: 0 2rem 6rem; min-width: 0; }
.root h1 { font-size: 2.3rem; line-height: 1.1; margin: 2rem 0 0.4rem; }
.root .lede { font-size: 1.08rem; color: var(--soft); max-width: 46rem; margin: 0 0 1rem; }
.root .explain { list-style: none; padding: 0; margin: 0 0 1.4rem; font-size: 0.9rem; max-width: 50rem; }
.root .explain li { margin: 0.25rem 0; display: flex; gap: 0.6rem; align-items: baseline; }
.root .explain .badge { flex: none; min-width: 7.6rem; text-align: center; }
.index { columns: 3 17rem; column-gap: 1rem; }
.index h3.part { column-span: all; margin: 1.3rem 0 0.5rem; font-size: 0.72rem; letter-spacing: 0.08em;
  text-transform: uppercase; color: var(--soft); border-bottom: 1px solid var(--line); padding-bottom: 0.25rem;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
.card { break-inside: avoid; background: var(--panel); border: 1px solid var(--line); border-radius: 10px;
  padding: 0.7rem 0.7rem 0.6rem; margin: 0 0 1rem; font-size: 0.85rem; }
.card h4 { margin: 0 0 0.35rem 0.3rem; font-size: 0.98rem; display: flex; justify-content: space-between; align-items: baseline; }
.card h4 a { color: var(--ink); text-decoration: none; }
.card h4 small { color: var(--soft); font-weight: 400; }
.empty { display: none; color: var(--soft); font-style: italic; }

.chapter { max-width: 50rem; }
.chapter > h2 { font-size: 1.7rem; margin: 3.5rem 0 0.6rem; padding-top: 1rem; border-top: 2px solid var(--ink); }
.clause { padding: 0.4rem 0 1.2rem; border-top: 1px solid var(--line); }
.clause:target > h3 .title { background: linear-gradient(transparent 60%, color-mix(in srgb, var(--draft) 35%, transparent) 60%); }
.clause h3 { font-size: 1.12rem; margin: 0.9rem 0 0.4rem; display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: baseline; }
.clause h3 .num { color: var(--soft); text-decoration: none; font-variant-numeric: tabular-nums; }
.clause h3 .num:hover { color: var(--accent); }
.clause h3 .up { margin-left: auto; font-size: 0.72rem; font-weight: 400; color: var(--soft); text-decoration: none; }
.clause h3 .up:hover { color: var(--accent); }
.clause h4 { margin: 1rem 0 0.3rem; font-size: 1rem; }
.clause h4 small { font-weight: 400; color: var(--soft); margin-left: 0.4rem; }
.clause p, .clause ul, .clause ol { margin: 0.5rem 0; }
.vu { color: var(--vu); font-weight: 600; }
em { color: inherit; }
.note, .see { font-size: 0.82rem; color: var(--soft); }
.missing { color: var(--open); }
.gap { color: var(--soft); font-size: 0.8em; font-style: italic; }
.prov { margin: 0.8rem 0; padding: 0.55rem 0.8rem 0.6rem; border-left: 3px solid var(--c); border-radius: 0 6px 6px 0;
  font-size: 0.92rem; }
.prov.decided { --c: var(--decided); background: var(--decided-bg); }
.prov.open { --c: var(--open); background: var(--open-bg); }
.prov .tag { display: block; font-size: 0.68rem; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase; color: var(--c); }
.prov p { margin: 0.25rem 0 0; }
.prov ul { margin: 0.25rem 0; padding-left: 1.2rem; }
.prov li p { margin: 0.1rem 0; }

.scroll { overflow-x: auto; margin: 0.7rem 0; }
table { border-collapse: collapse; font-size: 0.86rem; min-width: 60%; }
table.small { min-width: 0; }
th, td { text-align: left; padding: 0.32rem 0.8rem 0.32rem 0; border-bottom: 1px solid var(--line); vertical-align: top; }
th { font-size: 0.72rem; letter-spacing: 0.04em; text-transform: uppercase; color: var(--soft); font-weight: 600; white-space: nowrap; }
td small { color: var(--soft); }
.chips { display: flex; flex-wrap: wrap; gap: 0.35rem; }
.chip { display: inline-flex; align-items: baseline; gap: 0.3rem; padding: 0.1rem 0.5rem; border-radius: 6px;
  background: var(--code); font-size: 0.95rem; }
.chip.bare { background: transparent; box-shadow: inset 0 0 0 1px var(--none); }
.chip small { font-size: 0.66rem; color: var(--soft); }
ol.cols { columns: 2 14rem; padding-left: 1.4rem; }
details > summary { cursor: pointer; }
.sentence { margin: 0.9rem 0 1.2rem; }
.sentence .line { font-size: 1.2rem; margin: 0; }
.sentence .ref { margin: 0.1rem 0 0.4rem; font-size: 0.84rem; color: var(--soft); }
.gloss { display: flex; flex-wrap: wrap; gap: 0.3rem 0.9rem; font-size: 0.8rem;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
.gloss .g { display: flex; flex-direction: column; }
.gloss .g i { color: var(--soft); font-style: normal; font-size: 0.72rem; }
ul.decisions { list-style: none; padding: 0; font-size: 0.92rem; }
ul.decisions li { padding: 0.25rem 0; border-bottom: 1px solid var(--line); }
ul.decisions li.sub { padding-left: 1.4rem; font-size: 0.88rem; }
ul.decisions li.step { border: 0; margin-top: 0.9rem; font-size: 0.7rem; font-weight: 700; letter-spacing: 0.07em;
  text-transform: uppercase; color: var(--soft); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
.where { float: right; font-size: 0.8rem; }
.where .dot { margin-right: 0.2rem; vertical-align: 0.02em; }
.done { color: var(--decided); font-weight: 600; }
.now { color: var(--soft); }
.ask { margin: 0.5rem 0 0.8rem; padding: 0.5rem 0.8rem 0.55rem; border-left: 3px solid var(--draft);
  border-radius: 0 6px 6px 0; background: var(--code); font-size: 0.95rem; }
.ask + .ask { margin-top: -0.4rem; }
.ask .tag { display: block; font-size: 0.68rem; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase;
  color: var(--draft); text-decoration: none; }
.ask .tag:hover { text-decoration: underline; }
ul.waiting li > b { display: inline-block; min-width: 1.7rem; color: var(--soft); font-variant-numeric: tabular-nums; }
ul.waiting li { overflow: hidden; }
.lede a.todo { font-weight: 600; }
.stagetag { font-weight: 600; text-decoration: none; margin-right: 0.3rem; }
.flow { display: flex; flex-direction: column; gap: 1.6rem; margin: 1rem 0; }
.flow .stage { position: relative; border: 1px solid var(--line); border-radius: 10px; padding: 0.8rem 1rem 0.9rem;
  background: var(--panel); }
.flow .stage + .stage:not(.side)::before { content: "↓"; position: absolute; top: -1.45rem; left: 1.2rem;
  color: var(--soft); font-size: 1.1rem; }
.flow .stage.side { border-style: dashed; }
.flow h4 { margin: 0; font-size: 1.05rem; }
.flow h4 .k { display: inline-block; min-width: 1.4rem; color: var(--soft); }
.flow .stage > p { margin: 0.3rem 0 0.6rem; font-size: 0.9rem; color: var(--soft); max-width: 46rem; }
.flow .sets { display: grid; grid-template-columns: repeat(auto-fill, minmax(17rem, 1fr)); gap: 0.4rem 1.6rem; }
.flow h5 { margin: 0.5rem 0 0.2rem; font-size: 0.72rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--soft);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
.flow .shut { text-transform: none; letter-spacing: 0; font-weight: 400; color: var(--decided); margin-left: 0.3rem; }
.flow .shut.open { color: var(--draft); }
.flow ul { list-style: none; margin: 0; padding: 0; font-size: 0.88rem;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
.flow li { padding: 0.12rem 0; }
.flow li > a { text-decoration: none; color: var(--ink); }
.flow li > a:hover { text-decoration: underline; }
.flow li .dot { margin-right: 0.4rem; }
.flow li .n { color: var(--soft); }
.flow .after, .flow .holds { font-size: 0.76rem; color: var(--soft); margin-left: 0.3rem; white-space: nowrap; }
.flow .holds { color: var(--accent); }
table.concord { min-width: 100%; }
table.concord td.n { white-space: nowrap; color: var(--soft); font-variant-numeric: tabular-nums; }
table.concord td.here { white-space: nowrap; text-align: right; }
table.concord tr.sec th { padding-top: 0.9rem; font-size: 0.8rem; text-transform: none; letter-spacing: 0; color: var(--ink);
  white-space: normal; }
table.concord tr.sec.d0 th, table.concord tr.sec.d1 th { font-size: 0.95rem; }
table.concord tr.sec td { font-size: 0.82rem; vertical-align: bottom; }
table.concord tr.sec small { color: var(--soft); font-weight: 400; margin-left: 0.3rem; }
.ref { margin-left: 0.3rem; }
input.tablefilter { font: inherit; font-size: 0.86rem; padding: 0.35rem 0.6rem; border: 1px solid var(--line); border-radius: 8px;
  background: var(--panel); color: var(--ink); width: min(22rem, 100%); }
.hidden { display: none !important; }

@media (max-width: 62rem) {
  .layout { grid-template-columns: minmax(0, 1fr); }
  aside { display: none; }
  main { padding: 0 1rem 5rem; }
  .root h1 { font-size: 1.8rem; }
}
@media print {
  header.bar, aside, h3 .up { display: none; }
  .layout { display: block; }
}
"""

SCRIPT = """
(function () {
  var q = document.getElementById('q');
  var count = document.getElementById('count');
  var clauses = Array.prototype.slice.call(document.querySelectorAll('article.clause'));
  var entries = Array.prototype.slice.call(document.querySelectorAll('li[data-id]'));
  var buttons = Array.prototype.slice.call(document.querySelectorAll('button.status'));
  var total = clauses.length;

  function apply() {
    var words = q.value.trim().toLowerCase().split(/\\s+/).filter(Boolean);
    var wanted = buttons.filter(function (b) { return b.getAttribute('aria-pressed') === 'true'; })
                        .map(function (b) { return b.dataset.status; });
    var shown = {};
    var n = 0;
    clauses.forEach(function (c) {
      var ok = (!wanted.length || wanted.indexOf(c.dataset.status) >= 0) &&
               words.every(function (w) { return c.dataset.text.indexOf(w) >= 0; });
      c.classList.toggle('hidden', !ok);
      shown[c.id] = ok;
      if (ok) n += 1;
    });
    entries.forEach(function (li) { li.classList.toggle('hidden', !shown[li.dataset.id]); });
    document.querySelectorAll('.card, aside details, section.chapter').forEach(function (box) {
      var any = box.querySelector('li[data-id]:not(.hidden), article.clause:not(.hidden)');
      box.classList.toggle('hidden', !any);
    });
    var filtering = words.length || wanted.length;
    count.textContent = filtering ? n + ' of ' + total + ' clauses' : total + ' clauses';
    document.getElementById('none').style.display = n ? 'none' : 'block';
    document.querySelectorAll('aside details').forEach(function (d) { if (filtering) d.open = true; });
  }

  q.addEventListener('input', apply);
  buttons.forEach(function (b) {
    b.addEventListener('click', function () {
      b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
      apply();
    });
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && document.activeElement.tagName !== 'INPUT') { e.preventDefault(); q.focus(); q.select(); }
    if (e.key === 'Escape' && document.activeElement === q) { q.value = ''; apply(); q.blur(); }
  });

  // a clause opened by its link must be visible, whatever the filter says
  function reveal() {
    var target = document.getElementById(location.hash.slice(1));
    if (target && target.classList.contains('hidden')) {
      q.value = '';
      buttons.forEach(function (b) { b.setAttribute('aria-pressed', 'false'); });
      apply();
      target.scrollIntoView();
    }
  }
  window.addEventListener('hashchange', reveal);

  // the side list follows the clause being read
  var links = {};
  document.querySelectorAll('aside li[data-id] a').forEach(function (a) { links[a.parentNode.dataset.id] = a; });
  var current = null;
  if ('IntersectionObserver' in window) {
    var seen = new IntersectionObserver(function (items) {
      items.forEach(function (item) {
        if (!item.isIntersecting) return;
        var a = links[item.target.id];
        if (!a || a === current) return;
        if (current) current.classList.remove('here');
        current = a;
        a.classList.add('here');
        var box = a.closest('details');
        document.querySelectorAll('aside details').forEach(function (d) { if (!q.value) d.open = d === box; });
        a.scrollIntoView({ block: 'nearest' });
      });
    }, { rootMargin: '-15% 0px -70% 0px' });
    clauses.forEach(function (c) { seen.observe(c); });
  }

  // the word list has a filter of its own
  document.querySelectorAll('input.tablefilter').forEach(function (box) {
    var rows = box.closest('article').querySelectorAll('table.wordlist tbody tr');
    box.addEventListener('input', function () {
      var w = box.value.trim().toLowerCase();
      rows.forEach(function (tr) { tr.classList.toggle('hidden', w && tr.textContent.toLowerCase().indexOf(w) < 0); });
    });
  });

  apply();
  reveal();
})();
"""

PAGE = """<!doctype html>
<!-- GENERATED by scripts/build_grammar_page.py from docs/grammar/clauses.md, docs/decisions.md,
     the code's tables and data/vulgultra_lexicon.json. Edit those, not this file. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vulgultra grammar</title>
<style>{style}</style>
</head>
<body>
<header class="bar">
  <a class="brand" href="#top">Vulgultra grammar</a>
  <input id="q" type="search" placeholder="Filter clauses (press /)" aria-label="Filter clauses">
  {legend}
  <span class="count" id="count">{total} clauses</span>
</header>
<div class="layout">
<aside aria-label="All clauses">{side}</aside>
<main>
<section class="root" id="top">
  <h1>Vulgultra grammar</h1>
  <p class="lede">{total} clauses in {chapters} chapters, all on this page and all listed here. Every clause has a
  link of its own: its number. <a class="todo" href="#waiting">{asked} questions are waiting on you</a>, listed
  in one place, and <a class="todo" href="#order">in the order they depend on one another</a>.</p>
  <ul class="explain">{explain}</ul>
  <div class="index">{index}</div>
  <p class="empty" id="none">No clause matches.</p>
</section>
{body}
</main>
</div>
<script>{script}</script>
</body>
</html>
"""


# lists the page draws from its own clauses and the log, with no build data
PAGE_LISTS = {"waiting", "open_decisions", "picked_list", "interlingua", "order"}


def build(output: Path = OUTPUT) -> Path:
    chapters = parse_clauses()
    decisions = parse_decisions()
    check_references(chapters, decisions)
    ia = parse_interlingua()
    check_interlingua(chapters, ia)
    order_of(chapters)
    needs = directives(chapters) - PAGE_LISTS
    data = Data() if needs else None
    output.write_text(render(chapters, decisions, data, ia), encoding="utf-8")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--waiting", action="store_true",
                        help="print every question waiting on the user, as text, and write nothing")
    args = parser.parse_args()
    if args.waiting:
        chapters = parse_clauses()
        check_references(chapters, parse_decisions())
        print(waiting_text(chapters))
        return
    out = build(args.output)
    chapters = parse_clauses()
    counts = Counter(c.status for ch in chapters for c in ch.clauses)
    print(f"Wrote {out}: {sum(counts.values())} clauses in {len(chapters)} chapters "
          f"({', '.join(f'{STATUS[k][0].lower()} {counts[k]}' for k in STATUS if counts[k])})")


if __name__ == "__main__":
    main()
