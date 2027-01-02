"""Which sounds are one property apart, and so which words are a near miss.

After Jakobson and Halle (*Fundamentals of Language*, 1956): a sound is a
bundle of yes/no properties, and two sounds are as far apart as the properties
they differ in. *p* and *b* differ in voice alone, *s* and *a* in nearly
everything. Two words of the same length that differ in one sound, by one
property, are a **near miss**: *lun* and *lum*, *sor* and *sol*.

``ONE_APART`` is a draft to comb by hand. It covers the 26 kept sounds and the
nasal vowels; a sound that is not in it is near nothing. Two words whose r's
differ are written alike, so they count as homophones (scripts/shared_words.py),
not near misses.
"""

from __future__ import annotations

import collections
from collections.abc import Iterator, Mapping

Seq = tuple[str, ...]

# property → the pairs that differ in it and in nothing else
ONE_APART: dict[str, str] = {
    "voice": "p/b t/d k/ɡ f/v s/z t͡ʃ/d͡ʒ",
    "lips or teeth": "p/t b/d m/n f/s v/z",
    "front or back of the mouth": "p/k t/k b/ɡ d/ɡ s/ʃ",
    "through the nose": "m/b n/d a/ã e/ẽ i/ĩ o/õ u/ũ",
    "stopped or flowing": "ʃ/t͡ʃ l/r",
    "how open a vowel is": "i/e e/ɛ ɛ/a a/ɔ ɔ/o o/u",
    "front or back vowel": "i/u e/o ɛ/ɔ",
}
PROPERTY: dict[frozenset[str], str] = {
    frozenset(pair.split("/")): name for name, pairs in ONE_APART.items() for pair in pairs.split()}


def one_apart(a: str, b: str) -> bool:
    """Whether two sounds differ in one property only."""
    return frozenset((a, b)) in PROPERTY


def frames(seq: Seq) -> Iterator[tuple[tuple[Seq, Seq], str]]:
    """Each sound of a word with the rest of the word around it. Two words
    differ in one sound where they share a frame."""
    for i, sound in enumerate(seq):
        yield (seq[:i], seq[i + 1:]), sound


def near_misses(words: Mapping[str, Seq]) -> set[tuple[str, str]]:
    """The pairs of words one property apart, each pair in alphabetical order."""
    shared: dict[tuple[Seq, Seq], list[tuple[str, str]]] = collections.defaultdict(list)
    found = set()
    for word in sorted(words):
        for frame, sound in frames(tuple(words[word])):
            found |= {(other, word) for other, its in shared[frame] if one_apart(sound, its)}
            shared[frame].append((word, sound))
    return found
