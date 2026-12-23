"""The smoothing rules as a picture: every sound that changes, with an arrow to the sound it becomes.

The docs server (scripts/serve_docs.py) draws it at the top of the smoothing
page, from that page's own text: the Kept line, the rule headings
(`### ɛ̃ → ẽ`) and the Ground, In question, Changes and Examples lines under
each. Nothing is stored; when scripts/sound_norms.py rewrites the page, the
picture follows.

It has two parts.

On the charts linguists use (the user, 2026-12-22: "within the trapezoid of
IPA you'd show the choice which would elucidate in part the reason"): the
vowel trapezoid, the same for the nasal vowels, and the consonant chart. Each
sound sits where the mouth makes it; a kept sound is bold; a sound that is not
kept has an arrow to the kept sound it becomes, in a highlighted blob. A short
arrow is a step to a neighbour, a long one a rule that goes by something else.

Counted: one blob for each kept sound, the sounds that become it on its left,
the number of times each change happens in the lects' words beside its arrow,
and under every sound a word that spells it.

In both, an arrow is as thick as the change is common and dashed while its
rule is still in question. A click on a sound plays it, a click on an arrow
plays the sound before and then the sound after, and a click on a number goes
to the rule.

The colours are the reference palette of the charting guide, in its fixed
order, which its checker passes for neighbouring bands in light and in dark;
every band is also named, so no reader has to go by colour alone.
"""

from __future__ import annotations

import html
import math
import re
import unicodedata
from dataclasses import dataclass, field

from ipa_sounds import SOUNDS, Annotator, nfc

# A band: its name, what that means in plain words, and the kept sounds that belong to it.
FAMILIES = [
    ("Vowels", "the mouth open, the voice running", "a e i o u ɔ ɛ"),
    ("Nasal vowels", "vowels said through the nose", "ã ẽ ĩ õ ũ"),
    ("Hissing sounds", "air squeezed through a narrow gap", "s z ʃ f v d͡ʒ t͡ʃ"),
    ("Hard stops", "the air is stopped, then let go", "k ɡ d t p b"),
    ("r, n and w", "sounds that flow, with no stop and no hiss", "r n m l w j"),
]
BAND = {nfc(sound): n for n, (_, _, sounds) in enumerate(FAMILIES) for sound in sounds.split()}
BAND_OF_SOURCE = {"nasal vowel": 1, "h": 2}      # where the rule's new side is not one sound: go by the old side
DROPPED = "∅"
UNDER = {"vowel + n/m": "an · en · in · on · un", DROPPED: "dropped"}     # what stands under a side that is not a sound
MINIS = {"nasal vowel": "ã ẽ ĩ õ ũ"}                                      # the sounds such a side stands for

HEADING = re.compile(r"^(.+?)\s*→\s*(.+?)(?:\s*\((.+?) only\))?\s*$")
CHANGES = re.compile(r"^\*\*Changes\*\* (\d+) occurrences in (\d+) lects?: (.*?)\.?$", re.S)
LABELLED = re.compile(r"^\*\*([^*]+?):?\*\*:?\s*(.*)$", re.S)

ROW = 56                 # pixels: the height one sound takes on the left of a blob
FLOW = 124               # pixels: the width the arrows have
STRAIGHT = 50            # pixels an arrow runs level before it bends to the kept sound; the number stands over this part
WIDE = 6                 # a side that is words, not a sound, and longer than this many letters: the blob gets a row to itself
THIN, THICK = 1.5, 10.0  # pixels: the arrow of the rarest change, and of the commonest


@dataclass
class Change:
    old: str
    new: str
    only: str = ""                 # the lects a rule is kept to: "ro, ruo, rup, ruq"
    anchor: str = ""               # the id of the rule's heading on the page
    ground: str = ""
    question: str = ""             # non-empty: the rule is still in question
    count: int = 0
    lects: list[tuple[str, int]] = field(default_factory=list)
    example: str = ""

    @property
    def rule(self) -> str:
        return f"{self.old} → {self.new}" + (f" ({self.only} only)" if self.only else "")


def read(tokens) -> list[Change]:
    """The rules a page lists, read from markdown-it's tokens before the sounds in them are made buttons."""
    changes: list[Change] = []
    current = None
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            current = None
            match = HEADING.match(nfc(tokens[i + 1].content)) if token.tag == "h3" else None
            if match:
                old, new, only = match.groups()
                current = Change(old.strip(), new.strip(), (only or "").strip(), token.attrGet("id") or "")
                changes.append(current)
        elif token.type == "inline" and current is not None and tokens[i - 1].type == "paragraph_open":
            text = nfc(token.content.strip())
            counted = CHANGES.match(text)
            if counted:
                current.count = int(counted.group(1))
                for part in counted.group(3).split(","):
                    lect, _, number = part.strip().rpartition(" ")
                    if lect and number.isdigit():
                        current.lects.append((lect, int(number)))
                continue
            labelled = LABELLED.match(text)
            if not labelled:
                continue
            label, rest = labelled.group(1).strip().lower(), labelled.group(2).strip()
            if label == "ground":
                current.ground = rest.rstrip(".")
            elif label == "in question":
                current.question = rest.rstrip(".")
            elif label == "examples":
                current.example = rest.split(";")[0].replace("*", "").strip().rstrip(".")
    return [change for change in changes if change.count]


def kept(tokens, changes: list[Change]) -> set[str]:
    """The sounds the page says are kept (its `Kept:` line); failing that, the sounds its rules end in."""
    for token in tokens:
        if token.type == "inline" and token.content.startswith("Kept:"):
            return {nfc(sound.strip(".,")) for sound in token.content[5:].split()} & set(SOUNDS)
    return {change.new for change in changes if change.new in SOUNDS}


def band(change: Change) -> int:
    if change.new in BAND:
        return BAND[change.new]
    return BAND_OF_SOURCE.get(change.old, len(FAMILIES) - 1)


def thickness(count: int, most: int) -> float:
    """An arrow's width: the square root, so that a change 100 times rarer is still seen."""
    return round(THIN + (THICK - THIN) * math.sqrt(count / most), 1) if most else THIN


def _attr(text: str) -> str:
    return html.escape(text, quote=True)


def _word(symbol: str) -> str:
    """A word that spells the sound, the letters that carry it marked; nothing where there is no such word."""
    sound = SOUNDS.get(symbol)
    if sound is None or not sound.lang:
        return ""
    return (f'{html.escape(sound.word[:sound.start])}<mark>{html.escape(sound.word[sound.start:sound.end])}</mark>'
            f"{html.escape(sound.word[sound.end:])}")


def _side(symbol: str, sounds: Annotator) -> str:
    """One side of a rule: the sound as a button with its word under it, or the words the rule itself uses."""
    if symbol in SOUNDS:
        word = _word(symbol)
        return sounds.chip(symbol) + (f'<span class="sm-w">{word}</span>' if word else "")
    under = UNDER.get(symbol, "")
    if symbol in MINIS:
        under = " ".join(sounds.chip(nfc(mini)) for mini in MINIS[symbol].split())
        under = f'<span class="sm-minis">{under}</span>'
    elif under:
        under = f'<span class="sm-w">{html.escape(under)}</span>'
    return f'<span class="sm-pill">{html.escape(symbol)}</span>{under}'


def _lects(change: Change, most: int = 8) -> str:
    shown = " · ".join(f"{lect} {number:,}" for lect, number in change.lects[:most])
    more = len(change.lects) - most
    return shown + (f" · and {more} more" if more > 0 else "")


def _carries(change: Change) -> str:
    """What an arrow says when it is rested on or reached by keyboard, and which clips a click on it plays."""
    playable = [side for side in (change.old, change.new) if side in SOUNDS]
    hint = ("Click the arrow to hear " + ", then ".join(playable)) if playable and change.old in SOUNDS else ""
    state = f"In question: {change.question}" if change.question else "Firm rule"
    times = f"{change.count:,} time{'s' if change.count != 1 else ''} in {len(change.lects)} " \
            f"lect{'s' if len(change.lects) != 1 else ''}"
    label = f"{change.rule}: {times}. {state}." + (f" {hint}." if hint else "")
    clip = {side: SOUNDS[side].clip if side in SOUNDS else "" for side in (change.old, change.new)}
    return (f'tabindex="0" role="button" aria-label="{_attr(label)}" '
            f'data-from="{clip[change.old]}" data-to="{clip[change.new]}" '
            f'data-rule="{_attr(change.rule)}" data-count="{_attr(times)}" '
            f'data-lects="{_attr(_lects(change))}" data-state="{_attr(state)}" '
            f'data-ground="{_attr("Ground: " + change.ground if change.ground else "")}" '
            f'data-example="{_attr("For example " + change.example if change.example else "")}" '
            f'data-hint="{_attr(hint)}"')


def _flow(changes: list[Change], most: int) -> str:
    """The arrows of one blob: from each sound on the left to the one kept sound on the right."""
    height = ROW * len(changes)
    middle = height / 2
    widths = [thickness(change.count, most) for change in changes]
    tip = max(7.0, max(widths) / 2 + 3)                    # half the height of the arrowhead
    end = FLOW - 12
    parts = []
    for n, (change, width) in enumerate(zip(changes, widths)):
        y = ROW * (n + 0.5)
        path = f"M0,{y:g} H{STRAIGHT} C{STRAIGHT + 30},{y:g} {end - 30},{middle:g} {end},{middle:g}"
        dashed = " sm-q" if change.question else ""
        badge = (f'<circle class="sm-badge" cx="40" cy="{y:g}" r="7.5"/>'
                 f'<text class="sm-mark" x="40" y="{y + 4:g}" text-anchor="middle">?</text>') if change.question else ""
        lects = html.escape(change.only.replace(",", "")) + " only" if change.only else ""
        beside = f'<tspan class="sm-only" dx="5">{lects}</tspan>' if lects and y < middle else ""
        under = f'<text class="sm-only" x="0" y="{y + 21:g}">{lects}</text>' if lects and y >= middle else ""
        parts.append(
            f'<g class="sm-rule">'
            f'<path class="sm-go" d="{path}" {_carries(change)}/>'
            f'<path class="sm-line{dashed}" d="{path}" stroke-width="{width:g}"/>{badge}'
            f'<a href="#{_attr(change.anchor)}"><title>Read the rule {html.escape(change.rule)}</title>'
            f'<text class="sm-n" x="0" y="{y - 13:g}">{change.count:,}×{beside}</text></a>{under}</g>')
    head = f'<path class="sm-head" d="M{end - 1},{middle - tip:g} L{FLOW},{middle:g} L{end - 1},{middle + tip:g} Z"/>'
    return (f'<svg class="sm-flow" width="{FLOW}" height="{height}" viewBox="0 0 {FLOW} {height}" '
            f'aria-label="{len(changes)} change{"s" if len(changes) != 1 else ""}">{"".join(parts)}{head}</svg>')


def _blob(changes: list[Change], most: int, sounds: Annotator) -> str:
    left = "".join(f'<div class="sm-src" style="height:{ROW}px">{_side(change.old, sounds)}</div>'
                   for n, change in enumerate(changes))
    sides = [changes[0].new] + [change.old for change in changes]
    wide = " sm-wide" if any(side not in SOUNDS and len(side) > WIDE for side in sides) else ""
    return (f'<div class="sm-blob{wide}"><div class="sm-srcs">{left}</div>{_flow(changes, most)}'
            f'<div class="sm-target">{_side(changes[0].new, sounds)}</div></div>')


# ---- the charts linguists use, with the changes drawn on them

HALF = 15                # pixels: half the height of a sound on a chart
REACH = 3                # pixels between a sound and the end of an arrow

# The vowel trapezoid. A vowel: how open the mouth is, in sixths (0 closed, 6 open); how far back the tongue is
# (0 front, 0.5 centre, 1 back); and its side of that point (-1 lips spread, 1 lips rounded, 0 on the point).
VOWELS = {nfc(vowel): where for vowel, where in {
    "i": (0, 0, -1), "y": (0, 0, 1), "ɨ": (0, 0.5, -1), "u": (0, 1, 1),
    "e": (2, 0, -1), "ø": (2, 0, 1), "o": (2, 1, 1),
    "ə": (3, 0.5, 0),
    "ɛ": (4, 0, -1), "œ": (4, 0, 1), "ʌ": (4, 1, -1), "ɔ": (4, 1, 1),
    "æ": (5, 0, 0), "ɐ": (5, 0.5, 0),
    "a": (6, 0, -1), "ɑ": (6, 1, -1), "ɒ": (6, 1, 1),
}.items()}
V_LEFT, V_RIGHT, V_TOP, V_BOTTOM = 52, 382, 64, 400
VOWEL_SIZE = (424, 458)
TILDE = "\u0303"

# The consonant chart. Columns run from the lips back to the throat; rows from a full stop of the air to a free
# flow. A consonant: its column, its row, and its side of the cell (-1 without voice, 1 voiced, 0 alone).
PLACES = ["lips", "lip + teeth", "teeth", "gum ridge", "behind ridge", "hard palate", "soft palate", "uvula", "throat"]
MANNERS = {              # a row: what it is in plain words, and how far down its line is
    "stop": ("stop", 96), "stop2": ("", 142), "affricate": ("stop + hiss", 198), "affricate2": ("", 244),
    "hiss": ("hiss", 304), "nose": ("through the nose", 360), "trill": ("rolled", 416), "tap": ("tapped", 472),
    "glide": ("glide, l", 528),
}
RULED = (170, 274, 332, 388, 444, 500)       # the lines between the rows
C_LEFT, C_STEP = 92, 84
CONSONANT_SIZE = (900, 558)
CONSONANTS = {nfc(sound): where for sound, where in {
    "p": (0, "stop", -1), "b": (0, "stop", 1), "t": (2, "stop", -1), "d": (2, "stop", 1),     # Romance t, d: at the teeth
    "c": (5, "stop", -1), "ɟ": (5, "stop", 1), "k": (6, "stop", -1), "ɡ": (6, "stop", 1), "kʲ": (6, "stop2", -1),
    "t͡s": (3, "affricate", -1), "d͡z": (3, "affricate", 1), "t͡sʲ": (3, "affricate2", -1),
    "t͡ʃ": (4, "affricate", -1), "d͡ʒ": (4, "affricate", 1), "t͡ɕ": (5, "affricate", -1),
    "f": (1, "hiss", -1), "v": (1, "hiss", 1), "θ": (2, "hiss", -1), "ð": (2, "hiss", 1),
    "s": (3, "hiss", -1), "z": (3, "hiss", 1), "ʃ": (4, "hiss", -1), "ʒ": (4, "hiss", 1),
    "x": (6, "hiss", -1), "ʁ": (7, "hiss", 1), "h": (8, "hiss", 0), DROPPED: (8.86, "hiss", 0),
    "m": (0, "nose", 0), "n": (3, "nose", 0), "ŋ": (6, "nose", 0),
    "r": (3, "trill", 0), "ʀ": (7, "trill", 0), "ɾ": (3, "tap", 0),
    "l": (3, "glide", 0), "j": (5, "glide", -1), "ɥ": (5, "glide", 1), "w": (6, "glide", 0),
}.items()}


@dataclass(eq=False)
class Spot:
    """A sound at its place on a chart."""
    symbol: str
    x: float
    y: float
    w: float
    kept: bool
    band: int

    def holds(self, point: tuple[float, float], pad: float = 0.0) -> bool:
        return abs(point[0] - self.x) <= self.w / 2 + pad and abs(point[1] - self.y) <= HALF + pad


@dataclass(eq=False)
class Route:
    """An arrow on a chart: the way it takes from one sound to another, as points a few pixels apart."""
    change: Change
    src: Spot
    dst: Spot
    points: list[tuple[float, float]]


def _wide(symbol: str) -> float:
    """A sound's width on a chart: wider for t͡s, wider again for t͡sʲ."""
    glyphs = sum(1 for ch in unicodedata.normalize("NFD", symbol) if not unicodedata.combining(ch))
    return 30 + 6 * (glyphs - 1)


def _nasal(symbol: str) -> bool:
    return TILDE in unicodedata.normalize("NFD", symbol)


def _vowel_place(symbol: str) -> tuple[float, float] | None:
    base = nfc(unicodedata.normalize("NFD", symbol).replace(TILDE, ""))
    if base not in VOWELS:
        return None
    open_, back, side = VOWELS[base]
    left = V_LEFT + (V_RIGHT - V_LEFT) / 2 * open_ / 6
    return (left + back * (V_RIGHT - left) + side * (_wide(symbol) / 2 + 2),
            V_TOP + (V_BOTTOM - V_TOP) * open_ / 6)


def _consonant_place(symbol: str) -> tuple[float, float] | None:
    if symbol not in CONSONANTS:
        return None
    column, manner, side = CONSONANTS[symbol]
    return C_LEFT + C_STEP * (column + 0.5) + side * (_wide(symbol) / 2 + 2), MANNERS[manner][1]


def _edge(spot: Spot, toward: tuple[float, float]) -> tuple[float, float]:
    """Where a line from the middle of a sound toward a point leaves the sound."""
    dx, dy = toward[0] - spot.x, toward[1] - spot.y
    if not dx and not dy:
        return spot.x, spot.y
    scale = min((spot.w / 2 + REACH) / abs(dx) if dx else math.inf, (HALF + REACH) / abs(dy) if dy else math.inf)
    return spot.x + dx * scale, spot.y + dy * scale


def _length(points: list[tuple[float, float]]) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def _dense(points: list[tuple[float, float]], step: float = 4.0) -> list[tuple[float, float]]:
    """The same way, as points no further apart than `step`."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        pieces = max(1, math.ceil(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * n / pieces, a[1] + (b[1] - a[1]) * n / pieces) for n in range(1, pieces + 1)]
    return out


def _bent(a, c, b, pieces: int = 16) -> list[tuple[float, float]]:
    """A curve from a to b that leans toward c."""
    return [((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0],
             (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1]) for t in (n / pieces for n in range(pieces + 1))]


def _around(src: Spot, dst: Spot, way: int, off: float, upright: bool) -> list[tuple[float, float]] | None:
    """Out of one sound, along a level clear of both, and into the other: over (way -1) or under (way 1) them,
    or, upright, past their left or right."""
    def turned(spot):            # the sound as (along, across, half its size across)
        return (spot.y, spot.x, spot.w / 2) if upright else (spot.x, spot.y, HALF)
    (a, a_across, a_half), (b, b_across, b_half) = turned(src), turned(dst)
    if abs(b - a) < 18:
        return None
    level = (min(a_across - a_half, b_across - b_half) - off) if way < 0 else (max(a_across + a_half, b_across + b_half) + off)
    go, bend = (1 if b > a else -1), 7
    start, end = (a, a_across + way * (a_half + REACH)), (b, b_across + way * (b_half + REACH))
    way_ = [start, (a, level - way * bend)]
    way_ += _bent((a, level - way * bend), (a, level), (a + go * bend, level), 4)[1:]
    way_.append((b - go * bend, level))
    way_ += _bent((b - go * bend, level), (b, level), (b, level - way * bend), 4)[1:]
    way_.append(end)
    return [(across, along) for along, across in way_] if upright else way_


def _ways(src: Spot, dst: Spot):
    """The ways an arrow may take, each with what it costs to prefer a plainer one: straight, bent, or around."""
    a, b = (src.x, src.y), (dst.x, dst.y)
    far = math.dist(a, b) or 1.0
    across = (-(b[1] - a[1]) / far, (b[0] - a[0]) / far)
    for lean in (0, 12, -12, 22, -22, 34, -34, 48, -48, 66, -66):
        toward = ((a[0] + b[0]) / 2 + across[0] * lean * 2, (a[1] + b[1]) / 2 + across[1] * lean * 2)
        yield abs(lean) * 0.9, _bent(_edge(src, toward), toward, _edge(dst, toward))
    for upright in (False, True):
        for way in (-1, 1):
            for off in (12, 22, 32):
                points = _around(src, dst, way, off, upright)
                if points:
                    yield 16 + off * 0.5, points


def _route(change: Change, src: Spot, dst: Spot, spots: list[Spot], placed: list[Route],
           size: tuple[int, int]) -> Route:
    """The plainest way from one sound to the other that crosses no third sound and keeps off the arrows before it."""
    best, least = None, math.inf
    for extra, way in _ways(src, dst):
        points = _dense(way)
        cost, last = extra + _length(points), len(points) - 1
        if _length(points) < 14 or math.dist(points[0], (dst.x, dst.y)) < math.dist(points[-1], (dst.x, dst.y)):
            cost += 600                                        # no room for an arrow between the two
        for n, point in enumerate(points):
            if not (4 <= point[0] <= size[0] - 4 and 4 <= point[1] <= size[1] - 4):
                cost += 2000
            for spot in spots:
                if spot is src or spot is dst:
                    cost += 300 if 3 <= n <= last - 3 and spot.holds(point, 1) else 0
                elif spot.holds(point, 5):
                    cost += 1000
            for other in placed:
                shared = [end for end in (other.src, other.dst) if end is src or end is dst]
                if any(math.dist(point, (end.x, end.y)) < 32 for end in shared):
                    continue
                if any(abs(point[0] - q[0]) < 6 and abs(point[1] - q[1]) < 6 for q in other.points[::2]):
                    cost += 25
        if cost < least:
            best, least = points, cost
    return Route(change, src, dst, best)


def _path(points: list[tuple[float, float]]) -> str:
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points)


def _tag(route: Route, spots: list[Spot], routes: list[Route], width: float, size: tuple[int, int]) -> str:
    """The lects a rule is kept to, written beside its arrow where no sound and no other arrow is in the way."""
    lects = route.change.only.replace(",", "").split()
    text = (" ".join(lects) if len(lects) < 3 else f"{len(lects)} lects") + " only"
    long, best, least = 6.2 * len(text), None, math.inf
    points = route.points
    for share in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8):
        n = min(len(points) - 2, max(1, round(share * (len(points) - 1))))
        (x0, y0), (x1, y1) = points[n - 1], points[n + 1]
        far = math.dist((x0, y0), (x1, y1)) or 1.0
        for side in (1, -1):
            nx, ny = -(y1 - y0) / far * side, (x1 - x0) / far * side
            x, y = points[n][0] + nx * (width / 2 + 7), points[n][1] + ny * (width / 2 + 9)
            anchor = "start" if nx >= 0 else "end"
            left = x if anchor == "start" else x - long
            corners = [(left + step, y + lift) for step in range(0, int(long) + 8, 8) for lift in (-6, 6)]
            cost = 3 * sum(1 for spot in spots for corner in corners if spot.holds(corner, 3))
            cost += 5 * sum(1 for cx, cy in corners if not (2 <= cx <= size[0] - 2 and 8 <= cy <= size[1] - 8))
            cost += sum(1 for other in routes if other is not route for px, py in other.points
                        if left - 3 <= px <= left + long + 3 and y - 9 <= py <= y + 9)
            cost += abs(share - 0.5)
            if cost < least:
                best, least = (x, y + 4, anchor), cost
    x, y, anchor = best
    return f'<text class="sm-only" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}">{html.escape(text)}</text>'


def _arrow(route: Route, most: int, spots: list[Spot], routes: list[Route], size: tuple[int, int]) -> str:
    """One arrow on a chart: its line, its head, what it carries, and the lects it is kept to."""
    change, points = route.change, route.points
    width = thickness(change.count, most)
    half = max(5.0, width / 2 + 3.5)
    long = min(half * 1.6, _length(points) * 0.7)
    tip, n = points[-1], len(points) - 1
    while n > 0 and math.dist(points[n], tip) < long:
        n -= 1
    far = math.dist(points[n], tip) or 1.0
    ux, uy = (tip[0] - points[n][0]) / far, (tip[1] - points[n][1]) / far
    base = (tip[0] - ux * long, tip[1] - uy * long)
    head = _path([tip, (base[0] - uy * half, base[1] + ux * half), (base[0] + uy * half, base[1] - ux * half)]) + " Z"
    dashed = " sm-q" if change.question else ""
    tag = _tag(route, spots, routes, width, size) if change.only else ""
    return (f'<g class="sm-rule sm-f{band(change) + 1}"><path class="sm-go" d="{_path(points)}" {_carries(change)}/>'
            f'<path class="sm-line{dashed}" d="{_path(points[:n + 1] + [base])}" stroke-width="{width:g}"/>'
            f'<path class="sm-head" d="{head}"/>{tag}</g>')


def _chart(place, belongs, changes: list[Change], kept_: set[str], most: int, sounds: Annotator,
           size: tuple[int, int], guides: str, default: int) -> tuple[str, list[Change]]:
    """One chart, as HTML, and the rules drawn on it: the sounds at their places, each rule an arrow in a blob."""
    drawn = [change for change in changes if belongs(change.old) and place(change.old) and place(change.new)]
    spots: dict[str, Spot] = {}
    for change in drawn:
        for side in (change.old, change.new):
            spots.setdefault(side, Spot(side, *place(side), _wide(side), side in kept_, band(change)))
    for sound in sorted(kept_):
        if belongs(sound) and place(sound):
            spots.setdefault(sound, Spot(sound, *place(sound), _wide(sound), True, BAND.get(sound, default)))
    everything = list(spots.values())
    routes: list[Route] = []
    for change in sorted(drawn, key=lambda change: -change.count):
        routes.append(_route(change, spots[change.old], spots[change.new], everything, routes, size))
    blobs = {}
    for route in routes:                                           # the blob round a rule: its two sounds and its arrow
        pads = "".join(f'<rect x="{spot.x - spot.w / 2 - 6:.1f}" y="{spot.y - HALF - 5:.1f}" width="{spot.w + 12:g}" '
                       f'height="{2 * HALF + 10}" rx="17"/>' for spot in (route.src, route.dst))
        way = [(route.src.x, route.src.y)] + route.points + [(route.dst.x, route.dst.y)]
        blobs.setdefault(band(route.change), []).append(f'{pads}<path d="{_path(way)}"/>')
    under = "".join(f'<text class="sm-axis" x="{spot.x:g}" y="{spot.y + HALF + 14:g}" text-anchor="middle">'
                    f"{html.escape(UNDER[spot.symbol])}</text>" for spot in everything if spot.symbol in UNDER)
    svg = (f'<svg class="sm-flow sm-plan" width="{size[0]}" height="{size[1]}" viewBox="0 0 {size[0]} {size[1]}">'
           f"{guides}{under}"
           + "".join(f'<g class="sm-hl sm-f{n + 1}">{"".join(parts)}</g>' for n, parts in sorted(blobs.items()))
           + "".join(_arrow(route, most, everything, routes, size) for route in routes) + "</svg>")
    chips = []
    for spot in everything:
        inner = (sounds.chip(spot.symbol) if spot.symbol in SOUNDS
                 else f'<span class="sm-pill">{html.escape(spot.symbol)}</span>')
        chips.append(f'<span class="sm-spot sm-f{spot.band + 1}{" sm-kept" if spot.kept else ""}" '
                     f'style="left:{spot.x:.1f}px;top:{spot.y:g}px;width:{spot.w:g}px">{inner}</span>')
    return (f'<div class="sm-chart" style="width:{size[0]}px;height:{size[1]}px">{svg}{"".join(chips)}</div>', drawn)


def _trapezoid() -> str:
    """The frame of the vowel chart, and what its two directions mean."""
    def left(open_):
        return V_LEFT + (V_RIGHT - V_LEFT) / 2 * open_ / 6
    def down(open_):
        return V_TOP + (V_BOTTOM - V_TOP) * open_ / 6
    lines = f"M{V_LEFT},{V_TOP} H{V_RIGHT} V{V_BOTTOM} H{left(6):g} Z"
    lines += "".join(f" M{left(n):g},{down(n):g} H{V_RIGHT}" for n in (2, 4))
    lines += f" M{(V_LEFT + V_RIGHT) / 2:g},{V_TOP} L{(left(6) + V_RIGHT) / 2:g},{V_BOTTOM}"
    x, y, reach = 110, V_BOTTOM - 16, 26                  # what the two directions mean, in the corner the frame leaves free
    compass = (f"M{x - reach},{y} H{x + reach} M{x},{y - reach} V{y + reach}"
               f" M{x - reach + 5},{y - 4} l-5,4 l5,4 M{x + reach - 5},{y - 4} l5,4 l-5,4"
               f" M{x - 4},{y - reach + 5} l4,-5 l4,5 M{x - 4},{y + reach - 5} l4,5 l4,-5")
    return (f'<path class="sm-guide" d="{lines}"/><path class="sm-guide sm-compass" d="{compass}"/>'
            f'<text class="sm-axis" x="{x - reach - 5}" y="{y + 4}" text-anchor="end">tongue forward</text>'
            f'<text class="sm-axis" x="{x + reach + 5}" y="{y + 4}">back</text>'
            f'<text class="sm-axis" x="{x}" y="{y - reach - 6}" text-anchor="middle">mouth closed</text>'
            f'<text class="sm-axis" x="{x}" y="{y + reach + 14}" text-anchor="middle">open</text>')


def _grid() -> str:
    """The frame of the consonant chart: where in the mouth across the top, what the air does down the side."""
    right = C_LEFT + C_STEP * len(PLACES)
    lines = "".join(f" M0,{y} H{right}" for y in RULED)
    lines += "".join(f" M{C_LEFT + C_STEP * n},30 V{CONSONANT_SIZE[1] - 8}" for n in range(len(PLACES) + 1))
    heads = "".join(f'<text class="sm-axis sm-place" x="{C_LEFT + C_STEP * (n + 0.5):g}" y="18" text-anchor="middle">'
                    f"{html.escape(name)}</text>" for n, name in enumerate(PLACES))
    rows = "".join(f'<text class="sm-axis sm-place" x="4" y="{y + 4}">{html.escape(name)}</text>'
                   for name, y in MANNERS.values() if name)
    return f'<path class="sm-guide" d="{lines.strip()}"/>{heads}{rows}'


def _charts(changes: list[Change], kept_: set[str], most: int, sounds: Annotator) -> str:
    """The three charts, and a line for any rule that has no place on them."""
    def named(n, name, plain):
        return (f'<div class="sm-name sm-f{n}"><span class="sm-swatch"></span>{html.escape(name)} '
                f"<small>{plain}</small></div>")
    vowels, drawn = _chart(_vowel_place, lambda sound: sound in VOWELS, changes, kept_, most, sounds,
                           VOWEL_SIZE, _trapezoid(), 0)
    nasals, more = _chart(_vowel_place, _nasal, changes, kept_, most, sounds, VOWEL_SIZE, _trapezoid(), 1)
    consonants, rest = _chart(_consonant_place, lambda sound: sound in CONSONANTS, changes, kept_, most, sounds,
                              CONSONANT_SIZE, _grid(), 4)
    seen = {id(change) for change in drawn + more + rest}
    left = [change for change in changes if id(change) not in seen]
    swatches = "".join(f'<span class="sm-f{n + 1}"><span class="sm-swatch"></span>{html.escape(FAMILIES[n][0].lower())}</span>'
                       for n in (2, 3, 4))
    out = ('<div class="sm-charts">'
           f'<figure class="sm-figure">{named(1, "Vowels", "right of a pair: the lips rounded")}{vowels}</figure>'
           f'<figure class="sm-figure">{named(2, "Nasal vowels", "the same chart, said through the nose")}{nasals}'
           "</figure></div>"
           '<figure class="sm-figure"><div class="sm-name">Consonants <small>across: where the mouth closes, from the '
           "lips back to the throat · down: from a full stop of the air to a free flow · left of a pair: without "
           f'voice</small><span class="sm-bands">{swatches}</span></div>{consonants}</figure>')
    if left:
        links = ", ".join(f'<a href="#{_attr(change.anchor)}">{html.escape(change.rule)}</a> ({change.count:,}×)'
                          for change in left)
        out += f'<p class="sm-sub">Not one sound to another, so not on the charts: {links}.</p>'
    return out


def _key() -> str:
    """What the arrows mean. The bands name their own colours."""
    def sample(inner: str, width: int = 58) -> str:
        return f'<svg class="sm-flow sm-sample" width="{width}" height="18" viewBox="0 0 {width} 18">{inner}</svg>'
    thin = sample('<path class="sm-line" d="M0,9 H22" stroke-width="1.5"/>'
                  '<path class="sm-line" d="M32,9 H58" stroke-width="9"/>')
    firm = sample('<path class="sm-line" d="M0,9 H46" stroke-width="3"/><path class="sm-head" d="M45,3 L58,9 L45,15 Z"/>')
    open_ = sample('<path class="sm-line sm-q" d="M0,9 H46" stroke-width="3"/>'
                   '<path class="sm-head" d="M45,3 L58,9 L45,15 Z"/>'
                   '<circle class="sm-badge" cx="22" cy="9" r="7.5"/>'
                   '<text class="sm-mark" x="22" y="13" text-anchor="middle">?</text>')
    return ('<div class="sm-key">'
            '<span><span class="sm-spot sm-kept sm-eg"><span class="ipa">a</span></span> bold: a sound that is kept</span>'
            f"<span>{thin} thicker: the change is more common</span>"
            f"<span>{firm} a firm rule</span>"
            f"<span>{open_} dashed: a rule still in question</span>"
            "<span><b>1,685×</b> how often the change happens in the lects' words</span></div>")


def figure(changes: list[Change], sounds: Annotator, kept_: set[str] | None = None) -> str:
    """The whole picture, as HTML to stand at the top of the page the rules are on."""
    if not changes:
        return ""
    if kept_ is None:
        kept_ = {change.new for change in changes if change.new in SOUNDS}
    most = max(change.count for change in changes)
    blobs: dict[tuple[int, str], list[Change]] = {}
    for change in changes:
        blobs.setdefault((band(change), change.new), []).append(change)
    bands = []
    for n, (name, plain, _) in enumerate(FAMILIES):
        mine = [sorted(rows, key=lambda change: -change.count) for (at, _), rows in blobs.items() if at == n]
        if not mine:
            continue
        mine.sort(key=lambda rows: -sum(change.count for change in rows))
        rules = sum(len(rows) for rows in mine)
        bands.append(
            f'<div class="sm-family sm-f{n + 1}"><div class="sm-name"><span class="sm-swatch"></span>'
            f"{html.escape(name)} <small>{html.escape(plain)} · {rules} change{'s' if rules != 1 else ''}</small></div>"
            f'<div class="sm-blobs">{"".join(_blob(rows, most, sounds) for rows in mine)}</div></div>')
    old = {change.old for change in changes if change.old in SOUNDS}
    into = {change.new for change in changes if change.new in SOUNDS}
    total = sum(change.count for change in changes)
    open_ = sum(1 for change in changes if change.question)
    return (
        '<section class="sm" id="map" aria-label="Every sound change, drawn">'
        "<h2>Every change at a glance</h2>"
        f'<p class="sm-lede"><b>{len(old)} sounds become {len(into)}.</b> '
        f"{len(changes)} rules, {open_} of them still in question, change {total:,} sounds in the lects' words. "
        "Click a sound to hear it, or an arrow to hear before and then after.</p>"
        f"{_key()}"
        '<h3 class="sm-h">Where in the mouth</h3>'
        '<p class="sm-sub">These are the charts linguists use: each sound sits where the mouth makes it, so two '
        "sounds that are close on the chart are close to the ear. A sound in bold is kept. Every other sound has an "
        "arrow to the kept sound it becomes. A short arrow is a step to a neighbour. A long arrow is a rule that "
        "goes by something else, mostly the sound the word had in Latin: rest on it to read its ground.</p>"
        f"{_charts(changes, kept_, most, sounds)}"
        '<h3 class="sm-h">The same changes, counted</h3>'
        '<p class="sm-sub">One blob for each kept sound, on the right, with the sounds that become it on the left. '
        "Under a sound is a word that spells it. Click a number to read the rule.</p>"
        f'{"".join(bands)}<div class="sm-tip" hidden></div></section>')


STYLE = """
.sm { --sm-surface: #ffffff; --sm-ink: #191919; --sm-ink2: #666666; --sm-hair: #e7e7e7;
      --sm-1: #257de0; --sm-2: #f47230; --sm-3: #00b894; --sm-4: #f2a600; --sm-5: #ee7fac;
      background: var(--sm-surface); color: var(--sm-ink); border: 1px solid var(--sm-hair); border-radius: 14px;
      padding: 1rem 1.1rem 1.25rem; margin: 1.25rem 0 2rem; scroll-margin-top: 3.5rem; overflow-x: auto; }
@media (prefers-color-scheme: dark) {
  .sm { --sm-surface: #191919; --sm-ink: #efefef; --sm-ink2: #9c9c9c; --sm-hair: #303030;
        --sm-1: #338ced; --sm-2: #e76624; --sm-3: #00a888; --sm-4: #d28e05; --sm-5: #e24d8b; }
}
.sm h2 { margin: 0 0 .35rem; padding: 0; border: 0; font-size: 1.3rem; }
.sm-lede { margin: 0 0 .7rem; font-size: .92rem; color: var(--sm-ink2); max-width: 54rem; }
.sm-lede b { color: var(--sm-ink); }
.sm-key { display: flex; flex-wrap: wrap; gap: .3rem 1.4rem; align-items: center; font-size: .82rem;
          color: var(--sm-ink2); --c: var(--sm-ink2); }
.sm-key span { display: inline-flex; align-items: center; gap: .45rem; }
.sm-key b { color: var(--sm-ink); }
.sm-family { margin-top: 1.1rem; }
.sm-f1 { --c: var(--sm-1); --on: #ffffff; } .sm-f2 { --c: var(--sm-2); --on: #ffffff; }
.sm-f3 { --c: var(--sm-3); --on: #ffffff; } .sm-f4 { --c: var(--sm-4); --on: #0b0b0b; }
.sm-f5 { --c: var(--sm-5); --on: #ffffff; }
@media (prefers-color-scheme: dark) { .sm-f4 { --on: #ffffff; } }
.sm-name { display: flex; flex-wrap: wrap; align-items: center; gap: .2rem .5rem; font-weight: 650; }
.sm-name small { font-weight: 400; font-size: .85rem; color: var(--sm-ink2); }
.sm-swatch { width: .85rem; height: .85rem; border-radius: 4px; background: var(--c); }
.sm-blobs { columns: 17.6rem 3; column-gap: .6rem; margin-top: .5rem; }
.sm-blob { --blob: color-mix(in srgb, var(--c) 15%, var(--sm-surface));
           display: grid; grid-template-columns: auto auto auto; align-items: center; justify-content: center;
           column-gap: .35rem; padding: .3rem .8rem; margin-bottom: .6rem; border-radius: 26px;
           background: var(--blob); break-inside: avoid; }
.sm-wide { column-span: all; width: fit-content; }
.sm-src, .sm-target { display: flex; flex-direction: column; align-items: center; justify-content: center;
                      min-width: 3.9rem; }
.sm-w { margin-top: .12rem; font-size: .78rem; line-height: 1.2; color: var(--sm-ink2); white-space: nowrap; }
.sm-w mark { background: none; padding: 0; color: var(--sm-ink); font-weight: 700; text-decoration: underline;
             text-decoration-color: var(--c); text-decoration-thickness: 2px; text-underline-offset: 2px; }
.sm .ipa { margin: 0; padding: .02em .5em; font-size: 1.25rem; line-height: 1.3; border-radius: 10px;
           color: var(--sm-ink); background: var(--sm-surface);
           border: 1.5px solid color-mix(in srgb, var(--c) 65%, var(--sm-surface)); }
.sm button.ipa:hover { background: color-mix(in srgb, var(--c) 30%, var(--sm-surface)); }
.sm button.ipa:focus-visible { outline: 2px solid var(--c); outline-offset: 2px; }
.sm button.ipa.playing { background: var(--c); border-color: var(--c); color: var(--on); }
.sm-target .ipa { font-size: 1.75rem; font-weight: 600; }
.sm-pill { padding: .1em .65em; border-radius: 10px; font-weight: 600; white-space: nowrap;
           background: var(--sm-surface); border: 1.5px dashed color-mix(in srgb, var(--c) 65%, var(--sm-surface)); }
.sm-target .sm-pill { font-size: 1.15rem; }
.sm-minis { display: flex; gap: .2rem; margin-top: .25rem; }
.sm-minis .ipa { font-size: .95rem; padding: 0 .3em; border-radius: 7px; }
.sm-flow { display: block; overflow: visible; }
.sm-flow .sm-line { fill: none; stroke: var(--c); stroke-linecap: round; pointer-events: none; }
.sm-flow .sm-q { stroke-dasharray: 8 7; stroke-linecap: butt; }
.sm-flow .sm-head { fill: var(--c); pointer-events: none; }
.sm-flow .sm-badge { fill: var(--sm-surface); stroke: var(--c); stroke-width: 1.5; pointer-events: none; }
.sm-flow text { font: 12px system-ui, -apple-system, "Segoe UI", sans-serif; fill: var(--sm-ink2);
                paint-order: stroke; stroke: var(--blob, var(--sm-surface)); stroke-width: 4px; stroke-linejoin: round; }
.sm-flow .sm-only { font-weight: 400; fill: var(--sm-ink2); }
.sm-flow .sm-mark { font-weight: 700; fill: var(--sm-ink); stroke: none; pointer-events: none; }
.sm-flow .sm-n { font-weight: 650; fill: var(--sm-ink); }
.sm-flow a:hover .sm-n, .sm-flow a:focus-visible .sm-n { text-decoration: underline; }
.sm-flow a { outline: none; }
.sm-flow .sm-go { fill: none; stroke: transparent; stroke-width: 26; pointer-events: stroke; cursor: pointer;
                  outline: none; }
.sm-flow .sm-go:hover, .sm-flow .sm-go:focus-visible { stroke: color-mix(in srgb, var(--c) 28%, transparent); }
.sm-sample { display: inline-block; }
.sm-h { margin: 1.5rem 0 .2rem; font-size: 1.08rem; }
.sm-sub { margin: 0 0 .3rem; font-size: .88rem; color: var(--sm-ink2); max-width: 54rem; }
.sm-sub a { color: var(--sm-ink); text-decoration: underline; }
.sm-charts { display: flex; flex-wrap: wrap; gap: 0 2.4rem; align-items: flex-start; }
.sm-figure { margin: 1rem 0 0; }
.sm-bands { display: inline-flex; gap: .9rem; font-weight: 400; font-size: .85rem; color: var(--sm-ink2); }
.sm-bands > span { display: inline-flex; align-items: center; gap: .35rem; }
.sm-chart { position: relative; margin-top: .3rem; }
.sm-plan { position: absolute; left: 0; top: 0; }
.sm-plan .sm-q { stroke-dasharray: 6 5; }
.sm-plan .sm-go { stroke-width: 18; }
.sm-plan .sm-axis { font-size: 11.5px; }
.sm-plan .sm-place { font-weight: 600; fill: var(--sm-ink); }
.sm-guide { fill: none; stroke: var(--sm-ink2); stroke-opacity: .3; stroke-width: 1; }
.sm-hl { opacity: .22; }
.sm-hl path { fill: none; stroke: var(--c); stroke-width: 22px; stroke-linecap: round; stroke-linejoin: round; }
.sm-compass { stroke-opacity: .55; }
.sm-hl rect { fill: var(--c); }
.sm-spot { position: absolute; height: 30px; display: flex; transform: translate(-50%, -50%); }
.sm-spot .ipa, .sm-spot .sm-pill { display: flex; align-items: center; justify-content: center; box-sizing: border-box;
                                   width: 100%; height: 100%; padding: 0; font-size: 1.05rem; line-height: 1;
                                   border-radius: 9px; }
.sm-kept .ipa { font-weight: 700; border-width: 2px; border-color: var(--c);
                background: color-mix(in srgb, var(--c) 26%, var(--sm-surface)); }
.sm-eg { position: static; transform: none; width: 30px; height: 24px; --c: var(--sm-ink2); }
.sm-tip { position: fixed; z-index: 5; max-width: 23rem; padding: .55rem .7rem; border-radius: 10px;
          background: var(--sm-surface); color: var(--sm-ink); border: 1px solid var(--sm-hair);
          box-shadow: 0 6px 24px rgba(0, 0, 0, .28); font-size: .82rem; line-height: 1.4; pointer-events: none; }
.sm-tip-rule { font-size: 1.05rem; font-weight: 650; }
.sm-tip-rule::before { content: ""; display: inline-block; width: 16px; height: 3px; border-radius: 2px;
                       margin-right: .45rem; vertical-align: middle; background: var(--c); }
.sm-tip-n { font-weight: 650; }
.sm-tip-state { margin-top: .3rem; }
.sm-tip-more, .sm-tip-hint { color: var(--sm-ink2); }
.sm-tip-hint { margin-top: .3rem; font-style: italic; }
"""

# Needs window.playSounds, which the sound buttons' own script (ipa_sounds.SCRIPT) provides.
SCRIPT = """
(() => {
  const root = document.querySelector('.sm');
  if (!root) return;
  const tip = root.querySelector('.sm-tip');
  const rows = [['rule', 'sm-tip-rule'], ['count', 'sm-tip-n'], ['lects', 'sm-tip-more'], ['state', 'sm-tip-state'],
                ['ground', 'sm-tip-more'], ['example', 'sm-tip-more'], ['hint', 'sm-tip-hint']];
  const show = (go, x, y) => {
    tip.replaceChildren();
    for (const [key, name] of rows) {
      if (!go.dataset[key]) continue;
      const line = document.createElement('div');
      line.className = name;
      line.textContent = go.dataset[key];
      tip.append(line);
    }
    tip.style.setProperty('--c', getComputedStyle(go).getPropertyValue('--c'));
    tip.hidden = false;
    const box = tip.getBoundingClientRect();
    const left = Math.max(8, Math.min(x + 14, window.innerWidth - box.width - 8));
    const below = y + 18;
    tip.style.left = left + 'px';
    tip.style.top = (below + box.height > window.innerHeight - 8 ? Math.max(8, y - box.height - 14) : below) + 'px';
  };
  const hide = () => { tip.hidden = true; };
  const arrow = (target) => target.closest ? target.closest('.sm-go') : null;
  root.addEventListener('pointermove', (event) => {
    const go = arrow(event.target);
    if (go) show(go, event.clientX, event.clientY); else hide();
  });
  root.addEventListener('pointerleave', hide);
  root.addEventListener('focusin', (event) => {
    const go = arrow(event.target);
    if (!go) return;
    const box = go.getBoundingClientRect();
    show(go, box.left - 14, box.bottom - 8);
  });
  root.addEventListener('focusout', hide);
  window.addEventListener('scroll', hide, { passive: true });
  const hear = (go) => {
    const within = go.closest('.sm-blob, .sm-chart');
    const button = (clip) => clip ? within.querySelector('button.ipa[data-clip="' + clip + '"]') : null;
    const from = button(go.dataset.from);
    if (from && window.playSounds) window.playSounds([from, button(go.dataset.to)].filter(Boolean));
  };
  root.addEventListener('click', (event) => {
    const go = arrow(event.target);
    if (go) hear(go);
  });
  root.addEventListener('keydown', (event) => {
    const go = arrow(event.target);
    if (go && (event.key === 'Enter' || event.key === ' ')) {
      event.preventDefault();
      hear(go);
    }
  });
})();
"""
