"""Pins noun, adjective and sentence realization as it stands.

These record current behaviour, quirks included, so that a later rewrite of
the junction, number or gender logic shows up as a deliberate diff. Two such
rewrites are recorded here. A root is an attested word, so its singular is
the root itself and its own final vowel is never rewritten (inflection.py).
And there is no case: a noun is the same word as subject and as object, and
no ending (accusative -n, genitive) is ever added for its role. Of the verbs
only the junction is asserted: the verb table is being rebuilt by hand.
"""

from __future__ import annotations

import unittest

from vulgultra.morphology_constants import NOUN_SLOT_NAMES
from vulgultra.realize import (
    add_ending, article, copula, gender_of, inflect_adj, inflect_noun, inflect_verb,
    realize_sentence,
)

# grammar.tex §3.1 table, in NOUN_SLOT_NAMES order.
ENDINGS = dict(zip(NOUN_SLOT_NAMES, ["o", "os", "a", "as"]))
# a table whose plural has a vowel of its own, as in Italian and Romanian
VOWEL_PLURAL = dict(zip(NOUN_SLOT_NAMES, ["o", "i", "a", "e"]))
CELLS = [(g, n) for g in "mf" for n in ("sg", "pl")]

ROOTS = {
    "cat": {"orthography": "gat", "source_lang": "ca"},
    "dog": {"orthography": "kan", "source_lang": "it"},
    "woman": {"orthography": "don", "source_lang": "it"},
    "water": {"orthography": "akw", "source_lang": "it"},
    "red": {"orthography": "roi", "source_lang": "an"},
    "cold": {"orthography": "fred", "source_lang": "ca"},
    "see": {"orthography": "ve", "source_lang": "ast"},
    "smile": {"orthography": "ri", "source_lang": "fr"},
    "i": {"orthography": "io", "source_lang": "an"},
}
VERB_ENDINGS = {"prs_1sg": "o", "prs_3sg": "a"}


def realize(tokens: list[str], roots: dict[str, dict] = ROOTS) -> list[tuple[str, str]]:
    words = realize_sentence(tokens, roots, VERB_ENDINGS, ENDINGS, noun_endings=ENDINGS)
    return [(word["form"], word["role"]) for word in words]


class JunctionFixtures(unittest.TestCase):
    def test_consonant_final_stem_takes_the_ending_whole(self) -> None:
        self.assertEqual(add_ending("gat", "o"), "gato")
        self.assertEqual(add_ending("sol", "o"), "solo")
        self.assertEqual(add_ending("gat", ""), "gat")

    def test_vowel_final_stem_loses_its_vowel_when_a_nucleus_remains(self) -> None:
        self.assertEqual(add_ending("da", "am"), "dam")
        self.assertEqual(add_ending("kome", "a"), "koma")
        self.assertEqual(add_ending("día", "o"), "dío")

    def test_vowel_final_stem_without_another_nucleus_keeps_its_vowel(self) -> None:
        self.assertEqual(add_ending("ve", "o"), "veo")
        self.assertEqual(add_ending("pe", "o"), "peo")
        self.assertEqual(add_ending("o", "a"), "oa")

    def test_a_glide_counts_as_a_consonant(self) -> None:
        # [frjo]: its i is the glide, so o is its only vowel and stays
        self.assertEqual(add_ending("frio", "a"), "frioa")
        self.assertEqual(add_ending("fryo", "a"), "frioa")    # the old spelling is still read
        self.assertEqual(add_ending("pau", "o"), "pauo")      # [paw]: u is no vowel to give way


class NominalFixtures(unittest.TestCase):
    def test_noun_has_four_cells_and_no_case(self) -> None:
        self.assertEqual(NOUN_SLOT_NAMES, ["m_sg", "m_pl", "f_sg", "f_pl"])
        # the singular is the root itself, in either gender; the plural adds
        # only the table's s, with the e of repair where gats is not legal
        forms = [inflect_noun("gat", g, n, ENDINGS) for g, n in CELLS]
        self.assertEqual(forms, ["gat", "gates", "gat", "gates"])
        forms = [inflect_noun("gat", g, n, VOWEL_PLURAL) for g, n in CELLS]
        self.assertEqual(forms, ["gat", "gati", "gat", "gate"])

    def test_noun_without_a_table_stays_the_root(self) -> None:
        self.assertEqual([inflect_noun("gat", g, n, {}) for g, n in CELLS], ["gat"] * 4)

    def test_adjective_copies_the_noun_table(self) -> None:
        # Catalan bo, bona: its lect gives a consonant adjective a feminine vowel
        forms = [inflect_adj("bon", g, n, ENDINGS, lects=("ca",)) for g, n in CELLS]
        self.assertEqual(forms, ["bon", "bons", "bona", "bonas"])
        # with no lect known to do so, nothing is added
        forms = [inflect_adj("bon", g, n, ENDINGS) for g, n in CELLS]
        self.assertEqual(forms, ["bon", "bons", "bon", "bons"])

    def test_adjective_without_a_table_ignores_number(self) -> None:
        self.assertEqual(inflect_adj("bon", "m", "pl", {}), "bon")
        self.assertEqual(inflect_adj("bon", "f", "pl", {}, lects=("ca",)), "bona")

    def test_gender_is_a_hand_list_with_masculine_default(self) -> None:
        self.assertEqual(gender_of("cat_f"), "f")
        self.assertEqual(gender_of("water"), "f")
        self.assertEqual(gender_of("sun"), "m")
        self.assertEqual(gender_of("hand"), "m")
        self.assertEqual(gender_of("flower"), "m")

    def test_closed_forms(self) -> None:
        self.assertEqual([article(g, n) for g in "mf" for n in ("sg", "pl")], ["o", "os", "a", "as"])
        self.assertEqual(
            [copula(p) for p in ("1sg", "2sg", "3sg", "1pl", "2pl", "3pl")],
            ["so", "es", "e", "som", "sos", "son"],
        )
        self.assertEqual(copula("unknown"), "e")


class OwnThemeVowel(unittest.TestCase):
    """A root that ends in its own vowel keeps it: grande is not grando."""

    def test_an_e_root_has_one_form_for_both_genders(self) -> None:
        for gender in "mf":
            forms = [inflect_adj("grande", gender, n, ENDINGS) for n in ("sg", "pl")]
            self.assertEqual(forms, ["grande", "grandes"])

    def test_an_o_root_takes_a_for_the_feminine(self) -> None:
        self.assertEqual([inflect_adj("roho", g, n, ENDINGS) for g, n in CELLS],
                         ["roho", "rohos", "roha", "rohas"])

    def test_a_noun_keeps_the_vowel_it_is_attested_with(self) -> None:
        for noun in ("gato", "ombre", "día", "agua"):
            self.assertEqual(inflect_noun(noun, "m", "sg", ENDINGS), noun)
        self.assertEqual(inflect_noun("ombre", "m", "pl", ENDINGS), "ombres")
        # a plural with a vowel of its own takes the theme vowel's place
        self.assertEqual(inflect_noun("ombre", "m", "pl", VOWEL_PLURAL), "ombri")
        # a root in a takes the feminine cells whatever its gender (día)
        self.assertEqual([inflect_noun("día", "m", n, ENDINGS) for n in ("sg", "pl")], ["día", "días"])
        self.assertEqual(inflect_noun("día", "m", "pl", VOWEL_PLURAL), "díe")

    def test_the_singular_is_the_root_whatever_it_ends_in(self) -> None:
        # Portuguese a mulher, o homem é bom: not muhera, omemo, bomo
        for noun, gender in (("muher", "f"), ("omem", "m"), ("sol", "m"), ("xa", "m"), ("flor", "f")):
            self.assertEqual(inflect_noun(noun, gender, "sg", ENDINGS), noun)
        self.assertEqual(inflect_adj("bom", "m", "sg", ENDINGS, lects=("pt",)), "bom")
        # Portuguese gives a consonant adjective no feminine vowel, so none is made up (not boma)
        self.assertEqual(inflect_adj("bom", "f", "sg", ENDINGS, lects=("pt",)), "bom")
        self.assertEqual(inflect_adj("azul", "f", "sg", ENDINGS, lects=("es", "pt")), "azul")
        # Romansh does: grond, gronda
        self.assertEqual(inflect_adj("grond", "f", "sg", ENDINGS, lects=("rm",)), "gronda")

    def test_a_root_with_no_theme_vowel_is_never_given_one(self) -> None:
        # the plural adds what the table's plural adds to its theme, and no more: not solos
        self.assertEqual([inflect_noun("sol", "m", n, ENDINGS) for n in ("sg", "pl")], ["sol", "sols"])
        self.assertEqual(inflect_noun("sol", "m", "pl", VOWEL_PLURAL), "soli")
        self.assertEqual(inflect_noun("muher", "f", "pl", ENDINGS), "muhers")

    def test_no_form_carries_a_case_ending(self) -> None:
        # solon, peson, gaton, muheran: an accusative -n was never the language's
        for noun, gender in (("sol", "m"), ("pes", "m"), ("gato", "m"), ("muher", "f"), ("agua", "f")):
            for table in (ENDINGS, VOWEL_PLURAL, {}):
                for number in ("sg", "pl"):
                    form = inflect_noun(noun, gender, number, table)
                    self.assertFalse(form.endswith("n"), form)
                    self.assertFalse(form.endswith(("is", "or", "ar")), form)

    def test_a_final_glide_is_the_ending_where_its_own_lect_says_so(self) -> None:
        cao = "k⟨ã⟩u"
        self.assertEqual([inflect_noun(cao, "m", n, ENDINGS, lects=("pt",)) for n in ("sg", "pl")],
                         ["k⟨ã⟩u", "k⟨ã⟩us"])
        # the glide gives way to a plural vowel
        self.assertEqual(inflect_noun(cao, "m", "pl", VOWEL_PLURAL, lects=("pt",)), "k⟨ã⟩i")
        # Walloon ends a noun in e, so linwe's w is a consonant of the root
        self.assertEqual(inflect_noun("linw", "m", "pl", VOWEL_PLURAL, lects=("wa",)), "linui")
        self.assertEqual(inflect_noun("f⟨œ⟩i", "m", "pl", ENDINGS, lects=("fr",)), "f⟨œ⟩is")
        self.assertEqual(inflect_adj("mau", "f", "sg", ENDINGS, lects=("pt",)), "ma")   # Portuguese má

    def test_the_sentence_the_sources_agree_on_comes_out_as_they_say_it(self) -> None:
        roots = {"dog": {"orthography": "k⟨ã⟩u", "source_lang": "pt"},
                 "big": {"orthography": "grande", "source_lang": "es = pt", "pos": "adj"},
                 "leaf": {"orthography": "oxa", "source_lang": "es", "pos": "noun"},
                 "red": {"orthography": "roho", "source_lang": "es"}}
        self.assertEqual(realize(["def_art", "dog", "copula", "big"], roots),
                         [("o", "art"), ("k⟨ã⟩u", "noun"), ("e", "cop"), ("grande", "adj")])
        # an unlisted noun in a is feminine, and the adjective follows it
        self.assertEqual(realize(["def_art", "leaf", "copula", "red"], roots),
                         [("a", "art"), ("oxa", "noun"), ("e", "cop"), ("roha", "adj")])


class SentenceFixtures(unittest.TestCase):
    def test_article_and_adjective_agree_with_the_noun(self) -> None:
        self.assertEqual(
            realize(["def_art", "cat", "red", "smile"])[:3],
            [("o", "art"), ("gat", "noun"), ("roi", "adj")],
        )
        self.assertEqual(
            realize(["def_art", "water", "copula", "cold"]),
            [("a", "art"), ("akw", "noun"), ("e", "cop"), ("freda", "adj")],
        )

    def test_a_noun_is_the_same_word_as_subject_and_as_object(self) -> None:
        # no case: the dog is kan after the verb as before it, never kanon
        words = realize(["def_art", "woman", "see", "def_art", "dog"])
        self.assertEqual(words[:2], [("a", "art"), ("don", "noun")])
        self.assertEqual(words[2][1], "verb")
        self.assertEqual(words[3:], [("o", "art"), ("kan", "noun")])
        self.assertEqual(realize(["def_art", "dog", "see", "def_art", "woman"])[:2],
                         [("o", "art"), ("kan", "noun")])

    def test_a_verb_keeps_its_own_theme_vowel(self) -> None:
        # Spanish and Portuguese both say come; the table's -a is cantar's
        table = {"prs_1sg": "o", "prs_1pl": "mos", "prs_2sg": "as", "prs_3sg": "a", "prs_3pl": "an"}
        present = lambda verb: [inflect_verb(verb, p, "prs", table) for p in ("1sg", "2sg", "3sg", "1pl", "3pl")]
        self.assertEqual(present("komer"), ["komo", "komes", "kome", "komemos", "komen"])
        self.assertEqual(present("kantar"), ["kanto", "kantas", "kanta", "kantamos", "kantan"])
        self.assertEqual(present("ver"), ["veo", "ves", "ve", "vemos", "ven"])

    def test_copula_follows_the_subject_pronoun(self) -> None:
        self.assertEqual(realize(["i", "copula", "cold"])[:2], [("io", "pron"), ("so", "cop")])

    def test_missing_root_is_inflected_from_its_concept_id(self) -> None:
        self.assertEqual(realize(["def_art", "cat_f"]), [("a", "art"), ("cat_f", "noun")])

    def test_root_part_of_speech_overrides_the_grid(self) -> None:
        roots = {**ROOTS, "cat": {**ROOTS["cat"], "pos": "verb"}}
        self.assertEqual(realize(["def_art", "cat"], roots)[0][1], "verb")


if __name__ == "__main__":
    unittest.main()
