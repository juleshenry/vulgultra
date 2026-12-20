"""Morphology constants and provenance.

The tables implement the closed choices in grammar.tex chapter 3.  The
theme is a branch-level class. Nouns and adjectives have gender and number
and no case: no daughter restores one.
"""

from __future__ import annotations


# grammar.tex §3.1: one theme block per source lect; no sister fallback.
THEME_CLASS: dict[str, str] = {
    "es": "o", "pt": "o", "gl": "o", "an": "o", "lad": "o", "mwl": "o",
    "ast": "u", "ext": "u", "oc": "e", "ca": "e", "gsc": "e",
    "fr": "e", "wa": "e", "pcd": "e", "nrf": "e", "gallo": "e",
    "frp": "o", "lmo": "o", "pms": "o", "lij": "o", "eml": "o", "rgn": "o",
    "it": "o", "vec": "o", "ist": "o", "dlm": "o", "scn": "u", "co": "u",
    "rm": "e", "fur": "e", "lld": "e", "sc": "u",
    "ro": "u", "rup": "u", "ruo": "u", "ruq": "u",
}

CLOSED_NOUN_THEMES = ("o", "u", "e")

# grammar.tex §3.1 and §3.3: slots are stable JSON/Rust interchange names.
# Gender × number, the masculine half first. There is no case.
NOUN_SLOT_NAMES = ["m_sg", "m_pl", "f_sg", "f_pl"]
ADJ_SLOT_NAMES = NOUN_SLOT_NAMES

ARTICLES = {"m_sg": "o", "f_sg": "a", "m_pl": "os", "f_pl": "as"}
COPULA_PRS = {"1sg": "so", "1pl": "som", "2sg": "es", "2pl": "sos", "3sg": "e", "3pl": "son"}
PERSON_OF = {"i": "1sg", "we": "1pl", "you_sg": "2sg", "you_pl": "2pl", "he": "3sg", "they": "3pl"}
