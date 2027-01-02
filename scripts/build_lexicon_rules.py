#!/usr/bin/env python3
"""Before the lexicon: one form for the three rules every new word passes through.

    python3 scripts/build_lexicon_rules.py            # docs/tables/lexicon_rules.html
    python3 scripts/build_lexicon_rules.py --picks    # print the picks the page holds
    python3 scripts/build_lexicon_rules.py --take FILE  # take in a copy saved elsewhere

The user (1 January 2027): "i need a decision form cuz i cant just in my head
tell every sound change". So every sound outside the inventory is a row with
the sound and what it would become as buttons that play, the ground, the
doubt where there is one, words it changes, and the choices to press. The
rows are read from docs/eval/smoothing.md (which scripts/sound_norms.py
writes from scripts/smoothing.py), so a change of the draft shows here.

Below them, in the same form: the letter for each sound that has none (form
question 8 and 9), and what is still open about derived words and loans
(questions 71 and 72, which the user answered in part).

The picks live in the page, as in every picker (scripts/verb_ending_candidates.py).
Nothing here changes scripts/smoothing.py: the picks are read, then applied by hand.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import build_word_tables as tables  # noqa: E402
import ipa_sounds  # noqa: E402
import sound_map  # noqa: E402
import verb_ending_candidates as vec  # noqa: E402
from vulgultra.romance_swadesh import LECT_NAMES  # noqa: E402

NAME = "lexicon_rules"
OUT = ROOT / "docs" / "tables" / f"{NAME}.html"
SMOOTHING = ROOT / "docs" / "eval" / "smoothing.md"
nfc = ipa_sounds.nfc

# Other places a sound could go, beside the draft's own: (what to press, why one would).
# "keep" makes the sound one of the language's own.
OTHERS = {
    "ɾ → r": [("keep ɾ", "two r sounds, a light one and a rolled one: Spanish pero and perro stay apart")],
    "nasal vowel → vowel + n/m": [("keep nasal", "the vowel stays nasal and takes a tilde, as Portuguese: bõ, not bon")],
    "ə → e": [("a", "restores Catalan casa"), ("as spelled", "e where the language writes e, a where it writes a")],
    "t͡s → s": [("t͡ʃ", "nearer in sound; it is what Italian has before e and i"), ("keep t͡s", "written ts, as Italian z")],
    "ʒ → d͡ʒ": [("j", "the y of yes, Latin's own sound: iocu"), ("ʃ", "it would merge with sh"),
               ("z", "the nearest kept hiss"), ("keep ʒ", "French and Portuguese j as it is")],
    "ɛ̃ → ẽ": [("ĩ", "follows Latin: vinu")],
    "ø → o": [("e", "the same tongue, lips unrounded: peu as pe"), ("u", "")],
    "h → ∅": [("f", "where it was Latin f"), ("keep h", "")],
    "x → ʃ": [("j", "the y of yes: ojo as oyo"), ("k", "the nearest kept stop"), ("keep x", "Spanish jota as it is")],
    "ɨ → i": [("a", "follows Latin: mână from manu"), ("e", "")],
    "d͡z → z": [("d͡ʒ", "nearer in sound")],
    "t͡ɕ → k": [("t͡ʃ", "nearer in sound")],
    "c → k": [("t͡ʃ", "nearer in sound")],
    "æ → a": [("e", "where the word had Latin e")],
    "ɒ → a": [("o", "where the word had Latin o")],
    "ɟ → ɡ": [("d͡ʒ", "nearer in sound")],
    "ʌ → ɔ": [("a", "if from Latin a"), ("o", "")],
    "œ̃ → ũ": [("ẽ", "what most French speakers say today")],
    "ə̃ → ẽ": [("ã", "")],
    "ə → a (ro, ruo, rup, ruq only)": [("e", "as the schwa of the other languages")],
    "y → u": [("i", "the same tongue, lips unrounded: lune as line"), ("keep y", "French u as it is")],
    "θ → s": [("t", ""), ("keep θ", "Castilian z as it is")],
    "ð → d": [("z", "")],
    "œ → ɔ": [("ɛ", "the same tongue, lips unrounded")],
    "ɥ → w": [("j", "the y of yes")],
    "ɨ → e (mwl, pt only)": [("i", "the nearest sound")],
    "h → f (gsc only)": [("∅", "dropped, as h is everywhere else")],
}

# (row id, what is asked, what you said or what bears on it, [(what to press, why)])
LETTERS = [
    ("letter-open-e", "ɛ", "The open e of Italian <i>bello</i>, French <i>père</i>",
     "You wrote <i>prè</i> tonight, and <i>quatrè, novè</i>. The draft proposes <i>è</i>. The grave is also your stress mark; "
     "that fits, because an open e is always the stressed vowel of its word.",
     [("è", "open e always takes the grave. A closed e that needs a stress mark takes é, as Italian perché beside caffè"),
      ("e", "no letter of its own: bela could be said either way. Simplest, but no longer spelled as it sounds"),
      ("ai", "as French mais. But ai is a + i in your mai and mais")]),
    ("letter-open-o", "ɔ", "The open o of Italian <i>però</i>, Catalan <i>això</i>",
     "It goes with the answer above: whatever the open e does, the open o should do.",
     [("ò", "open o always takes the grave; a closed o that needs a stress mark takes ó"),
      ("o", "no letter of its own"),
      ("au", "as French chaud. But au is a + u in your au (to the)")]),
    ("letter-j", "d͡ʒ", "The j of English <i>jazz</i>, Italian <i>giorno</i>",
     "You chose <i>sh</i> and <i>ch</i> \"for my eyes\", and made <i>g</i> always hard. The draft proposes <i>dj</i>.",
     [("j", "one letter, and free: the y of yes is written y"),
      ("dj", "a pair, like sh and ch; Walloon writes it so"),
      ("gi", "as Italian giorno. But g is always hard in your letter table")]),
    ("letter-rolled-r", "r", "A second, rolled r (Spanish <i>perro</i>)",
     "Form question 9, your answer: \"ř is trilled r. not sure how useful.\" It only matters if you keep two r sounds in the first row of this page.",
     [("one r", "no second letter: every r is r"),
      ("rr", "the rolled one doubled, as Spanish and Portuguese write it"),
      ("ř", "a letter of its own")]),
]

WORDS = [
    ("derived-words", "When a derived word's own root is not the one you picked",
     "Form question 71, <i>must a derived word share its parent's root?</i> You: \"yes, of course, and this is so difficult\". "
     "What is left: <i>sun</i> is <i>sol</i> and every daughter says <i>solar</i>, which fits. But for <i>umbrella</i> Asturian "
     "and Ligurian stop water (<i>paragües</i>), Occitan and Romansh stop rain (<i>parapluèja</i>).",
     [("attested first", "take the daughters' word where most of those that have it build it from the same parts (solar); build from your root only where they disagree"),
      ("always build", "always your picked root and an ending, even where no daughter says it that way"),
      ("by hand", "no rule: each such family comes to you")]),
    ("loans", "A word the daughters took from outside Romance (computer, whisky)",
     "Form question 72. You: \"yes, coinages are fine\", so <i>televisione</i> and <i>microprocessore</i> count. "
     "Left open: the loan itself. It is often the shortest form, so it would win.",
     [("only if alone", "a loan counts only where no daughter has a word of its own (internet)"),
      ("like any word", "a loan is a form like any other, and the shortest wins"),
      ("never", "where there is only a loan, a word is built")]),
]

STYLE = """
.rule h2, .ask h2 { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 10px; }
.rule h2 small, .ask h2 small { font-weight: 400; font-size: .8rem; color: var(--muted); }
.pair { display: inline-flex; align-items: center; gap: 8px; font-size: 1.2rem; }
.pair button.ipa, .opts button.ipa, .exs button.ipa { font: inherit; font-size: 1.05rem; border: 1px solid var(--line);
  background: var(--panel); color: var(--ink); border-radius: 6px; padding: 1px 8px; cursor: pointer; }
.pair button.ipa { font-size: 1.3rem; padding: 2px 12px; }
.pair button.ipa::before, .opts button.ipa::before { content: "▶"; font-size: .6em; margin-right: 5px; color: var(--accent); vertical-align: middle; }
.pair button.ipa:hover, .opts button.ipa:hover, .exs button.ipa:hover, button.ipa.playing { border-color: var(--accent); }
.opts button.form { border: 1px solid var(--line); border-radius: 6px; padding: 2px 12px; min-width: 3.4em; background: var(--panel); }
.part h3, main > h3 { text-transform: none; }
button.hear, button#firm { font: inherit; font-size: .85rem; border: 1px solid var(--line); background: var(--panel);
  color: var(--ink); border-radius: 6px; padding: 3px 9px; cursor: pointer; }
button.hear:hover, button#firm:hover { border-color: var(--accent); }
.rule .doubt { border-left: 3px solid var(--accent); padding: 2px 0 2px 10px; margin: 8px 0; }
.rule p, .ask p { margin: 6px 0; max-width: 78ch; }
.rule ul.exs { margin: 6px 0 0; padding-left: 18px; color: var(--muted); }
.rule ul.exs i { color: var(--ink); }
.opts { display: grid; gap: 4px; margin: 8px 0; }
.opts .cand { display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px; }
.opts .cand small { color: var(--muted); }
.opts .tag { font-size: .72rem; text-transform: uppercase; letter-spacing: .04em; color: var(--accent); }
.part { margin-top: 44px; padding-top: 8px; border-top: 2px solid var(--line); }
.part > h2 { font-size: 1.45rem; color: var(--ink); }
.settled { color: var(--muted); }
.chosen.one div a .ipaish { font-family: inherit; }
table.grid td { vertical-align: top; }
"""

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- Written by scripts/build_lexicon_rules.py. Your picks live in this file, in the block called "picks". -->
<title>Before the lexicon: sounds, letters, loans</title>
<style>@STYLE@</style>
</head>
<body>
<header>
  <h1>Before the lexicon: sounds, letters, loans</h1>
  <p class="lede">Three rules every new word passes through. <b>Press a sound to hear it</b>; <b>press a choice to pick it</b>,
  or type your own. Press it again to clear. <b>Save</b> (or ⌘S) writes this page with your picks: save it over this one.
  A consonant is played with a vowel after it (<i>fa</i>): listen to how it begins.</p>
</header>
<div class="bar"><div class="bar-inner">
  <div class="saving"><button type="button" id="save">Save</button><span id="tally"></span><span id="state" role="status"></span></div>
  <nav><a href="index.html">all pickers</a><a href="#sounds">1. Sounds</a><a href="#letters">2. Letters</a><a href="#words">3. Derived words and loans</a>
  <a href="../decision_order.html#c-smoothing">the form's questions</a></nav>
</div></div>
<main>
@CHOSEN@
<textarea class="pick" data-key="@NAME@/_note" rows="3" aria-label="Notes" placeholder="Notes"></textarea>
@BODY@
</main>
<script type="application/json" id="picks">
@PICKS@
</script>
<script data-clips="../assets/ipa">@IPA@</script>
<script>@MAP@</script>
<script>
(() => {
  // a sound, then what it becomes
  document.addEventListener("click", e => {
    const hear = e.target.closest("button.hear");
    if (hear) window.playSounds([...hear.closest(".pair").querySelectorAll("button.ipa")]);
  });
  // the rules nobody doubts, all at once: only the boxes still empty
  document.getElementById("firm").addEventListener("click", () => {
    document.querySelectorAll("section.rule[data-firm] input.pick").forEach(box => {
      if (box.value.trim()) return;
      box.value = box.dataset.proposed;
      box.dispatchEvent(new Event("input", { bubbles: true }));
    });
  });
})();
</script>
<script>
@SCRIPT@</script>
</body>
</html>
"""


def plain(text: str) -> str:
    """A ground as the page words it: without the shorthand of the rule table."""
    text = re.sub(r"^reverse VL: ", "Back towards Latin: ", text)
    text = text.replace(" < ", " from ").replace(" > ", " → ")
    return text[:1].upper() + text[1:]


def read_rules() -> tuple[list[dict], list, set]:
    """Every rule of the smoothing page, and the same rules as sound_map draws them.

    The page is read as text, not through the docs server's Markdown reader, so
    that this runs where the word tables do."""
    source = SMOOTHING.read_text(encoding="utf-8")
    seen: dict[str, int] = {}
    said = re.search(r"^Kept: (.*)$", source, re.M)
    kept = {nfc(sound.strip(".,")) for sound in said.group(1).split()} & set(ipa_sounds.SOUNDS) if said else set()
    rules = []
    for block in re.split(r"^### ", source, flags=re.M)[1:]:
        head, _, body = block.partition("\n")
        body = body.split("\n## ")[0]
        head = nfc(head.strip())
        match = sound_map.HEADING.match(head)
        counted = re.search(r"\*\*Changes\*\* (\d+) occurrences in (\d+) lects?: (.*?)\.?$", body, re.M)
        if not match or not counted:
            continue

        def line(label: str) -> str:
            found = re.search(rf"\*\*{label}:\*\* (.*)$", body, re.M)
            return nfc(found.group(1).strip().rstrip(".")) if found else ""

        old, new, only = (part.strip() if part else "" for part in match.groups())
        anchor = re.sub(r"[^\w]+", "-", head.lower()).strip("-") or "rule"
        seen[anchor] = seen.get(anchor, 0) + 1
        if seen[anchor] > 1:
            anchor += f"-{seen[anchor]}"
        counts = [(lect, int(n)) for lect, _, n in (part.strip().rpartition(" ") for part in counted.group(3).split(",")) if n.isdigit()]
        rules.append(dict(
            head=head, old=old, new=new, only=only, anchor=anchor,
            ground=line("Ground"), question=line("In question"), count=int(counted.group(1)),
            counts=counts, lects=[lect for lect, _ in counts],
            examples=[e.strip() for e in line("Examples").split(";") if e.strip()][:3]))
    changes = [sound_map.Change(r["old"], r["new"], r["only"], r["anchor"], r["ground"], r["question"], r["count"], r["counts"],
                                r["examples"][0].replace("*", "") if r["examples"] else "") for r in rules]
    return rules, changes, kept


def option(press: str, why: str, sounds, tag: str = "", heard: bool = True) -> str:
    """One choice: the button that picks it, the sound to hear (for a sound), and why."""
    symbol = nfc(press.removeprefix("keep ").strip())
    chip = sounds.chip(symbol, note=False) if heard and symbol in ipa_sounds.SOUNDS else ""
    return (f'<div class="cand" data-lects="" data-s="0" data-n="0"><button type="button" class="form">{html.escape(press)}</button>'
            f'{chip}{f"<span class=tag>{tag}</span>" if tag else ""}<small>{why}</small></div>')


def box(rid: str, label: str, proposed: str = "") -> str:
    key = f"{NAME}/{rid}/pick"
    return (f'<input class="pick" id="p-{rid}" data-key="{key}" data-proposed="{html.escape(proposed)}" value=""'
            f' aria-label="{html.escape(label)}" placeholder="your pick" autocomplete="off" autocapitalize="off" spellcheck="false">')


def rule_html(rule: dict, sounds) -> str:
    old, new = rule["old"], rule["new"]
    rid = "sound-" + rule["anchor"]
    names = [LECT_NAMES.get(l, l) for l in rule["lects"]]
    where = ", ".join(names[:5]) + (f" and {len(names) - 5} more" if len(names) > 5 else "")
    single = old in ipa_sounds.SOUNDS
    hear = '<button type="button" class="hear">▶ one, then the other</button>' if single and new in ipa_sounds.SOUNDS else ""
    only = f" <small>in {html.escape(rule['only'])} only</small>" if rule["only"] else ""
    others = list(OTHERS.get(rule["head"], []))
    if single and not any(press.startswith("keep") for press, _ in others):
        others.append((f"keep {old}", "the sound stays, as one of the language's own"))
    choices = option(new, plain(rule["ground"]), sounds, "the draft") + "".join(option(p, html.escape(w), sounds) for p, w in others)
    exs = []
    for example in rule["examples"]:
        found = re.match(r"^(\S+) \*(.+?)\* (.+)$", example)
        if found:
            lect, word, sounds_ = found.groups()
            exs.append(f"<li>{html.escape(LECT_NAMES.get(lect, lect))} <i>{html.escape(word)}</i>: {sounds.example(sounds_)}</li>")
    doubt = f'<p class="doubt"><b>The doubt:</b> {html.escape(rule["question"])}.</p>' if rule["question"] else ""
    return (
        f'<section class="tam rule" id="{rule["anchor"]}"{"" if rule["question"] else " data-firm"}>'
        f'<h2><span class="pair">{sounds.chip(old, note=False)} → {sounds.chip(new, note=False)}{hear}</span>{only}'
        f'<small>{rule["count"]:,} times, in {html.escape(where)}</small></h2>'
        f'<div class="wide"><table class="grid c1"><tbody><tr><td>'
        f'{box(rid, f"{old} becomes", new)}<div class="opts">{choices}</div>{doubt}'
        f'<ul class="exs">{"".join(exs)}</ul></td></tr></tbody></table></div></section>')


def ask_html(rid: str, title: str, said: str, choices, sounds, symbol: str = "") -> str:
    chip = f'<span class="pair">{sounds.chip(nfc(symbol), note=False)}</span>' if symbol else ""
    opts = "".join(option(press, html.escape(why), sounds, heard=False) for press, why in choices)
    return (f'<section class="tam ask" id="{rid}"><h2>{chip}<span>{title}</span></h2><p>{said}</p>'
            f'<div class="wide"><table class="grid c1"><tbody><tr><td>{box(rid, re.sub("<[^>]+>", "", title))}'
            f'<div class="opts">{opts}</div></td></tr></tbody></table></div></section>')


def build(found: dict) -> str:
    rules, changes, kept = read_rules()
    sounds = ipa_sounds.Annotator(ipa_sounds.CLIP_DIR, "../assets/ipa")
    doubted = [r for r in rules if r["question"]]
    firm = [r for r in rules if not r["question"]]
    figure = sound_map.figure(changes, sounds, kept)

    def listed(rows) -> str:
        return '<div class="chosen one">' + "".join(
            f'<div><a href="#{anchor}">{html.escape(label)}</a><span data-show="{NAME}/{rid}/pick"></span></div>'
            for label, anchor, rid in rows) + "</div>"

    chosen = (
        "<h3>1. Sounds</h3>" + listed((r["head"], r["anchor"], "sound-" + r["anchor"]) for r in rules)
        + "<h3>2. Letters</h3>" + listed((f"/{symbol}/", rid, rid) for rid, symbol, *_ in LETTERS)
        + "<h3>3. Derived words and loans</h3>" + listed((title, rid, rid) for rid, title, *_ in WORDS))
    body = (
        '<section class="part" id="sounds"><h2>1. What each outside sound becomes</h2>'
        f'<p>Vulgultra keeps the sounds more than half of the 36 languages use. A word that comes with any other sound has it '
        f'moved onto a kept one. There are {len(rules)} such sounds. {len(firm)} have an obvious home; {len(doubted)} could go '
        'more than one way, and come first. In the pictures a kept sound is bold and an arrow shows where a sound would go; '
        'a dashed arrow is one of the doubted ones.</p>'
        f'{figure}'
        f'<h3>The {len(doubted)} that could go more than one way</h3>'
        + "".join(rule_html(r, sounds) for r in doubted)
        + f'<h3>The {len(firm)} with an obvious home</h3>'
        '<p><button type="button" id="firm">Take the draft for all of these</button> fills the boxes below that are still empty. '
        'You can still change any of them.</p>'
        + "".join(rule_html(r, sounds) for r in firm)
        + '</section><section class="part" id="letters"><h2>2. The letter for each sound that has none</h2>'
        '<p class="settled">Settled already: <i>sh</i> and <i>ch</i>, <i>k</i> and <i>g</i> always hard, <i>y</i> for the y of yes, '
        'a double consonant written twice. Three sounds of the language have no letter, and today are printed in brackets.</p>'
        + "".join(ask_html(rid, title, said, choices, sounds, symbol) for rid, symbol, title, said, choices in LETTERS)
        + '</section><section class="part" id="words"><h2>3. Derived words and loans</h2>'
        '<p class="settled">Settled already, by your answers on the form: a derived word shares its parent\'s root, and learned '
        'coinages count as words.</p>'
        + "".join(ask_html(rid, title, said, choices, sounds) for rid, title, said, choices in WORDS)
        + "</section>" + sounds.key())
    script = (vec.FORM_SCRIPT.replace("verb_ending_candidates.html", f"{NAME}.html")
              .replace("vulgultra.verb_picker.picks", f"vulgultra.tables.{NAME}"))
    loose = 'const bare = t => t.toLowerCase().normalize("NFD").replace(/\\p{M}/gu, "").replace(/^-/, "");'
    assert loose in script, "the form script changed"
    script = script.replace(loose, 'const bare = t => t.toLowerCase().normalize("NFC");')   # è is not e here
    return (PAGE.replace("@STYLE@", tables.vec_style() + tables.STYLE + ipa_sounds.STYLE + sound_map.STYLE + STYLE)
            .replace("@CHOSEN@", chosen).replace("@NAME@", NAME).replace("@BODY@", body)
            .replace("@PICKS@", json.dumps(found, ensure_ascii=False, indent=1).replace("<", "\\u003c"))
            .replace("@IPA@", ipa_sounds.SCRIPT).replace("@MAP@", sound_map.SCRIPT).replace("@SCRIPT@", script))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--picks", action="store_true", help="print the picks the page holds, and build nothing")
    parser.add_argument("--take", metavar="FILE", help="take in a copy of the page saved elsewhere")
    args = parser.parse_args()
    found = vec.read_picks(OUT)
    if args.picks:
        print(f"{NAME}: {len(found['picks'])} slots changed (saved {found['saved'] or 'never'})")
        for key, pick in found["picks"].items():
            print(f"  {key.partition('/')[2]}: {pick['text'] or '(cleared)'}")
        return
    if args.take:
        if not Path(args.take).exists():
            raise SystemExit(f"no such file: {args.take}")
        found = vec.newer_picks(found, vec.read_picks(Path(args.take)))
    part = OUT.with_suffix(".html.part")
    part.write_text(build(found), encoding="utf-8")
    part.replace(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
