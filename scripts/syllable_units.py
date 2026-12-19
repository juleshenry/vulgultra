"""Split a phoneme sequence into consonants, vowels, diphthongs and triphthongs.

The sound norms (scripts/sound_norms.py) and the sound-share tier count these
units, so that a daughter's diphthongs (Spanish bueno, Portuguese eu, Italian
piede) count as diphthongs and not as a glide and a vowel.

A glide (j, w) joins a vowel next to it in the same syllable:

  C j V, # j V   rising diphthong      bueno  b [we] n o
  V j C, V j #   falling diphthong     eu     [ew]
  C w V j        triphthong            buey   b [wej]
  V j V          the glide is a consonant (an onset): maya  m a j a

Vowels are whatever PanPhon calls syllabic (nasal vowels included), as
vulgultra.phonology.is_vowel has it.
"""

from __future__ import annotations

import functools
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from vulgultra.phonology import is_vowel as _is_vowel  # noqa: E402

GLIDES = frozenset({"j", "w", "ɥ"})


@functools.lru_cache(maxsize=None)
def is_vowel(p: str) -> bool:
    return _is_vowel(p)


def is_glide(p: str) -> bool:
    return p in GLIDES or unicodedata.normalize("NFD", p).endswith("\u032f")


def units(seq: list[str] | tuple[str, ...]) -> list[str]:
    n = len(seq)
    vow = [is_vowel(p) for p in seq]
    role = [""] * n
    for i, p in enumerate(seq):
        if not is_glide(p):
            continue
        left = i > 0 and vow[i - 1]
        right = i + 1 < n and vow[i + 1]
        if right and not left:
            role[i] = "rise"
        elif left and not right:
            role[i] = "fall"
    out: list[str] = []
    i = 0
    while i < n:
        if role[i] == "rise" or vow[i]:
            j = i + 1 if role[i] == "rise" else i  # j: the vowel
            end = j + 1
            if end < n and role[end] == "fall":
                end += 1
            out.append("".join(seq[i:end]))
            i = end
        else:
            out.append(seq[i])
            i += 1
    return out


def kind(unit: str) -> str:
    """consonant, vowel, diphthong or triphthong."""
    from_segments = _segments_of(unit)
    vowels = sum(1 for p in from_segments if is_vowel(p))
    if not vowels:
        return "consonant"
    glides = len(from_segments) - vowels
    return {0: "vowel", 1: "diphthong"}.get(glides, "triphthong")


def _segments_of(unit: str) -> list[str]:
    # Units are concatenations of segments; split at base characters, keeping
    # combining marks and tie bars with the character before them.
    segs: list[str] = []
    for ch in unicodedata.normalize("NFD", unit):
        if segs and (unicodedata.combining(ch) or ch in "\u0361ʲʷ" or segs[-1].endswith("\u0361")):
            segs[-1] += ch
        else:
            segs.append(ch)
    return segs
