"""A root's length as the words its lects build on it (word_length.py), and
the builder of a table's four cells (inflection.nominal: gender and number,
no case), which the sentence printer uses."""

import unittest

from vulgultra.inflection import (
    HALF, attach, feminine, glide_is_ending, nominal, plural, theme, verb_stem, verbal, word,
)
from vulgultra.paradigms import NOUN_TEMPLATES
from vulgultra.phonology import count_syllables, count_violations, from_orthography, to_orthography
from vulgultra.realize import add_ending
from vulgultra.word_length import TOLERANCE, measure, paradigm, word_syllables, words_built

PAIR = ("it", "fr")


def said(stem: list[str], ending: list[str]) -> str:
    return "".join(word(stem, ending))


class Attach(unittest.TestCase):
    def test_is_the_realizers_rule(self):
        for stem, ending, joined in [
                ("gat", "o", "gato"), ("sol", "o", "solo"), ("gat", "", "gat"), ("da", "am", "dam"),
                ("kome", "a", "koma"), ("día", "o", "dío"), ("ve", "o", "veo"), ("pe", "o", "peo"),
                ("o", "a", "oa"), ("frio", "a", "frioa"), ("gato", "o", "gato"), ("pero", "os", "peros"),
                ("pau", "o", "pauo"), ("pai", "is", "payis")]:
            with self.subTest(stem=stem, ending=ending):
                self.assertEqual(to_orthography(attach(from_orthography(stem), from_orthography(ending))), joined)
                self.assertEqual(add_ending(stem, ending), joined)

    def test_a_vowel_is_any_vowel_not_a_letter(self):
        # the realizer tests letters, so an open è would never give way
        self.assertEqual(attach(["k", "a", "f", "ɛ"], ["o"]), ["k", "a", "f", "o"])


def cells(root: str | list[str], lang: str, pos: str = "noun", lects: tuple[str, ...] = (),
          gender: str = "m") -> list[list[str]]:
    """A table's cells on a root under one lect's table: a noun's singular and
    plural by its gender, an adjective's four."""
    root = from_orthography(root) if isinstance(root, str) else root
    first = HALF if pos == "noun" and gender == "f" else 0
    return [nominal(root, NOUN_TEMPLATES[lang], first + k, pos, lects)
            for k in range(HALF if pos == "noun" else 2 * HALF)]


def built(root: str | list[str], lang: str, pos: str = "noun", lects: tuple[str, ...] = (),
          gender: str = "m") -> list[str]:
    return ["".join(w) for w in cells(root, lang, pos, lects, gender)]


def counted(root: str | list[str], lang: str, pos: str = "noun", lects: tuple[str, ...] = ()) -> list[str]:
    """The words the count builds: the forms a daughter has."""
    root = from_orthography(root) if isinstance(root, str) else root
    return [to_orthography(w) for w in paradigm(root, pos, "m", lang, lects)]


class OwnThemeVowel(unittest.TestCase):
    """A root that ends in its own vowel keeps it: the builder never turns
    grande into grando."""

    def test_the_citation_form_of_a_vowel_final_root_is_the_root(self):
        for root in ("gato", "grande", "día", "agua", "ombre", "madre", "kafe"):
            for lang in ("es", "fr", "ro", "rm"):
                for pos in ("noun", "adj"):
                    with self.subTest(root=root, lang=lang, pos=pos):
                        self.assertEqual(built(root, lang, pos)[0], to_ipa(root))

    def test_the_plural_keeps_the_vowel_or_puts_its_own_in_its_place(self):
        self.assertEqual(built("grande", "es"), ["ɡrande", "ɡrandes"])
        self.assertEqual(built("gato", "fr"), ["ɡato", "ɡatos"])
        # Romanian's plural is a vowel of its own
        self.assertEqual(built("gato", "ro"), ["ɡato", "ɡati"])

    def test_a_root_in_a_takes_the_feminine_cells_whatever_its_gender(self):
        self.assertEqual(built("día", "es", gender="m"), ["dia", "dias"])
        self.assertEqual(built("día", "es", gender="f"), built("día", "es", gender="m"))
        self.assertEqual(built("día", "ro"), ["dia", "die"])

    def test_an_adjective_changes_for_gender_only_where_the_sources_do(self):
        grande = built("grande", "es", "adj")
        self.assertEqual(grande[:HALF], grande[HALF:])
        self.assertEqual(built("frío", "es", "adj"), ["frio", "frios", "fria", "frias"])

    def test_the_singular_is_the_root_whatever_it_ends_in(self):
        for root in ("muher", "omem", "sol", "gat", "bom", "gato", "grande"):
            for lang in NOUN_TEMPLATES:
                for gender in "mf":
                    with self.subTest(root=root, lang=lang, gender=gender):
                        self.assertEqual(built(root, lang, gender=gender)[0], to_ipa(root))
                self.assertEqual(built(root, lang, "adj")[0], to_ipa(root))

    def test_a_root_with_no_theme_vowel_is_never_given_one(self):
        self.assertEqual(built("sol", "es"), ["sol", "sols"])          # what the plural adds, not solos
        self.assertEqual(built("muher", "es", gender="f"), ["muher", "muhers"])
        self.assertEqual(built(["ʃ", "a"], "es"), ["ʃa", "ʃas"])       # chat: its only vowel is no theme
        self.assertEqual(theme(["ʃ", "a"]), "")
        self.assertEqual(theme(from_orthography("grande")), "e")
        # the feminine of a consonant root: only where every lect that attests it adds a vowel
        self.assertEqual(built("bom", "es", "adj"), ["bom", "boms", "bom", "boms"])
        self.assertEqual(built("bom", "rm", "adj", ("rm",))[HALF], "boma")

    def test_there_is_no_case(self):
        # four cells in every lect's table, and no word takes an ending for its role
        for lang, table in NOUN_TEMPLATES.items():
            self.assertEqual(len(table), 2 * HALF, lang)
        for root in ("sol", "pes", "gato", "muher", "agua"):
            for lang in NOUN_TEMPLATES:
                for gender in "mf":
                    for form in built(root, lang, gender=gender):
                        with self.subTest(root=root, lang=lang, form=form):
                            self.assertFalse(form.endswith("n"))

    def test_no_table_rewrites_a_theme_vowel(self):
        for lang, table in NOUN_TEMPLATES.items():
            for root in ("gato", "grande", "agua"):
                with self.subTest(lang=lang, root=root):
                    sounds = from_orthography(root)
                    self.assertEqual(nominal(sounds, table, 0), sounds)


def to_ipa(root: str) -> str:
    return "".join(from_orthography(root))


class FinalGlide(unittest.TestCase):
    """Portuguese cão is cã + o: its glide is its ending. French feuille's is not."""

    CAO, PERRO = ["k", "ã", "w"], ["p", "e", "r", "o"]

    def test_the_roots_own_lect_says_whether_the_glide_is_its_ending(self):
        self.assertTrue(glide_is_ending(self.CAO, ("pt",)))
        self.assertTrue(glide_is_ending(["n", "o", "w"], ("ro",)))          # nou: no + u
        self.assertTrue(glide_is_ending(["n", "ɔ", "w"], ("ca", "sc")))     # attested in a u lect too
        for root, lect in ((["f", "œ", "j"], "fr"), (["p", "ɛ", "w"], "ca"), (["l", "ɛ̃", "w"], "wa"),
                           (["l", "a", "j"], "rm"), (["p", "a", "j"], "pt"), (self.CAO, "")):
            with self.subTest(root="".join(root), lect=lect):
                self.assertFalse(glide_is_ending(root, (lect,) if lect else ()))

    def test_a_glide_that_is_the_ending_stays_before_s_and_gives_way_to_a_vowel(self):
        self.assertEqual(built(self.CAO, "es", lects=("pt",)), ["kãw", "kãws"])
        self.assertEqual(built(self.CAO, "ro", lects=("pt",)), ["kãw", "kãj"])
        self.assertEqual(count_syllables(cells(self.CAO, "es", lects=("pt",))[0]), 1)

    def test_a_glide_that_is_a_root_consonant_takes_the_ending(self):
        self.assertEqual(built(["f", "œ", "j"], "ro", lects=("fr",)), ["fœj", "fœji"])
        self.assertEqual(built(["l", "ɛ̃", "w"], "ro", lects=("wa",)), ["lɛ̃w", "lɛ̃wi"])
        self.assertEqual(built(self.CAO, "ro"), ["kãw", "kãwi"])             # no lect given, no claim made

    def test_the_feminine_of_a_glide_adjective(self):
        mau = built(["m", "a", "w"], "es", "adj", ("pt",))
        self.assertEqual(mau, ["maw", "maws", "ma", "mas"])                  # Portuguese mau, má

    def test_every_word_is_legal(self):
        for root, lects in ((self.CAO, ("pt",)), (["p", "a", "j"], ("pt",)), (["f", "œ", "j"], ("fr",)),
                            (["n", "o", "w"], ("ro",)), (from_orthography("grande"), ())):
            for lang in ("es", "pt", "ro", "fr", "rm"):
                for w in cells(root, lang, "adj", lects) + paradigm(root, "adj", "m", lang, lects):
                    self.assertEqual(count_violations(w), 0, "".join(w))

    def test_cao_builds_shorter_words_than_perro(self):
        pair = ("es", "pt")
        self.assertEqual(word_syllables(self.CAO, "noun", "dog", pair, ("pt",)), 4)     # cão, cães: 1 each
        self.assertEqual(word_syllables(self.PERRO, "noun", "dog", pair, ("es",)), 8)   # perro, perros


class DaughterForms(unittest.TestCase):
    """The count builds the forms a daughter has and no other: no accusative
    -n, no genitive. Nobody says solon for sol."""

    def test_a_noun_is_its_singular_and_its_plural(self):
        self.assertEqual(counted("gato", "es"), ["gato", "gatos"])
        self.assertEqual(counted("sol", "es"), ["sol", "soles"])
        self.assertEqual(counted("muher", "es"), ["mu⟨h⟩er", "mu⟨h⟩eres"])
        for root in ("sol", "gato", "omem", "pes"):
            for lang in NOUN_TEMPLATES:
                with self.subTest(root=root, lang=lang):
                    words = counted(root, lang)
                    self.assertEqual(words[0], root)
                    self.assertEqual(len(words), 2)
                    self.assertFalse(any(w.endswith("n") and not root.endswith("n") for w in words))

    def test_the_plural_is_the_lects_own(self):
        sol, gat, gato = (from_orthography(w) for w in ("sol", "gat", "gato"))
        self.assertEqual(count_syllables(plural(sol, "es")), 2)      # soles
        self.assertEqual(count_syllables(plural(sol, "pt")), 1)      # sóis
        self.assertEqual(count_syllables(plural(sol, "fr")), 1)      # said as the singular
        self.assertEqual(plural(gato, "it"), gato)                   # gatti: as long as gatto
        self.assertEqual(to_orthography(plural(gato, "rm")), "gatos")
        self.assertEqual(count_violations(plural(gat, "rm")), 0)

    def test_a_plural_s_is_not_added_straight_onto_a_hissing_sound(self):
        """Nobody says nass for noses, or pexs for fish."""
        nas, pex, gros = (from_orthography(w) for w in ("nas", "pex", "gros"))
        self.assertEqual(to_orthography(plural(nas, "oc")), "nases")     # Occitan nases
        self.assertEqual(count_syllables(plural(nas, "ca")), 2)          # Catalan nassos
        self.assertEqual(count_syllables(plural(pex, "an")), 2)
        self.assertEqual(to_orthography(plural(nas, "es")), "nases")     # unchanged: Spanish adds es
        for lang in ("rm", "fur", "lld"):                                # as long as the singular
            with self.subTest(lang=lang):
                self.assertEqual(plural(nas, lang), nas)
                self.assertEqual(to_orthography(plural(from_orthography("gat"), lang)), "gates")
        for stem in ("nas", "pex", "gros", "voz"):
            with self.subTest(stem=stem):
                built = to_orthography(word(from_orthography(stem), ["s"]))
                self.assertEqual(built, stem + "es")
        # the build's own plural of a root with no theme vowel
        table = [[*cell] for cell in ("o", "os", "a", "as")]
        self.assertEqual(to_orthography(nominal(gros, table, 1, "adj")), "groses")
        self.assertEqual(to_orthography(nominal(from_orthography("sol"), table, 1)), "sols")

    def test_an_adjective_is_its_two_genders_in_both_numbers(self):
        self.assertEqual(counted("frío", "es", "adj"), ["frío", "fría", "fríos", "frías"])
        self.assertEqual(counted("grande", "es", "adj"), ["grande", "grande", "grandes", "grandes"])
        self.assertEqual(counted("grond", "rm", "adj")[:2], ["grond", "gronda"])
        self.assertEqual(counted("bun", "ro", "adj")[:2], ["bun", "buna"])

    def test_a_clipped_masculine_is_no_shorter_in_the_feminine(self):
        bo = ["b", "o"]
        for lect in ("gl", "pt", "ca"):                                  # boa, boa, bona
            self.assertEqual(feminine(bo, lect, (lect,)), ["b", "o", "a"])
        self.assertEqual(feminine(bo, "fr", ("fr",)), bo)                # joli, jolie: said alike

    def test_a_consonant_adjective_takes_a_only_where_the_lect_adds_a_vowel(self):
        bom = from_orthography("bom")
        self.assertEqual(feminine(bom, "es"), bom)                   # azul, azul
        self.assertEqual(feminine(bom, "fr"), bom)                   # grand, grande: no syllable more
        self.assertEqual(to_orthography(feminine(bom, "ca")), "boma")
        self.assertEqual(feminine(["m", "a", "w"], "pt", ("pt",)), ["m", "a"])   # mau, má


class Words(unittest.TestCase):
    def test_the_endings_high_vowel_is_a_glide_the_roots_is_not(self):
        self.assertEqual(said(["ʃ", "a"], ["i"]), "ʃaj")        # chat + i: one syllable
        self.assertEqual(said(["ʃ", "a"], ["i", "s"]), "ʃajs")
        self.assertEqual(said(["v", "i"], ["a"]), "via")        # vie + a: two
        self.assertEqual(count_syllables(word(["v", "i"], ["a"])), 2)
        self.assertEqual(said(["ʃ", "a"], ["o"]), "ʃao")

    def test_a_root_with_a_hiatus_keeps_it(self):
        self.assertEqual(said(["f", "ɾ", "i", "a"], ["o"]), "fɾio")
        self.assertEqual(count_syllables(word(["f", "ɾ", "i", "a"], ["o"])), 2)

    def test_a_consonant_ending_on_a_consonant_stem_is_legal(self):
        for ending in (["n", "t"], ["t"], ["r"]):
            with self.subTest(ending=ending):
                self.assertEqual(count_violations(word(["v", "i", "v"], ending)), 0)


class OwnConjugationVowel(unittest.TestCase):
    """A verb keeps its own theme vowel where the table's ending only repeats
    the table's conjugation: Spanish and Portuguese come, not coma."""

    def forms(self, infinitive: str, vowel: str = "a") -> list[str]:
        return ["".join(verbal(from_orthography(infinitive), from_orthography(e), vowel))
                for e in ("o", "mos", "as", "a", "an", "r")]

    def test_the_present_of_each_conjugation(self):
        self.assertEqual(self.forms("kantar"), ["kanto", "kantamos", "kantas", "kanta", "kantan", "kantar"])
        self.assertEqual(self.forms("komer"), ["komo", "komemos", "komes", "kome", "komen", "komer"])
        self.assertEqual(self.forms("ver"), ["veo", "vemos", "ves", "ve", "ven", "ver"])

    def test_a_table_built_on_e_leaves_an_a_verb_its_a(self):
        self.assertEqual("".join(verbal(from_orthography("kantare"), ["e"], "e")), "kanta")

    def test_without_the_tables_vowel_the_ending_is_joined_as_it_stands(self):
        self.assertEqual("".join(verbal(from_orthography("komer"), ["a"])), "koma")


class VerbStem(unittest.TestCase):
    def test_keeps_the_theme_vowel(self):
        for infinitive, stem in [("kantar", "kanta"), ("komer", "kome"), ("dormir", "dormi"),
                                 ("kantare", "kanta"), ("bere", "be"), ("dare", "da"), ("ver", "ve"),
                                 ("ir", "i"), ("muri", "muri")]:
            with self.subTest(infinitive=infinitive):
                self.assertEqual(to_orthography(verb_stem(from_orthography(infinitive))), stem)

    def test_an_infinitive_with_no_r_is_its_own_stem(self):
        self.assertEqual(verb_stem(["m", "a", "n", "ʒ", "e"]), ["m", "a", "n", "ʒ", "e"])
        self.assertEqual(verb_stem(["m", "ɔ", "ʀ", "d", "ʀ", "e"]), ["m", "ɔ", "ʀ", "d", "ʀ", "e"])

    def test_every_form_of_a_verb_is_legal(self):
        for infinitive in (["k", "a", "n", "t", "a", "r", "e"], ["m", "a", "n", "ʒ", "e"],
                           ["v", "w", "a", "ʀ"], ["v", "i", "v", "ʀ", "e"]):
            for lang in PAIR:
                for form in paradigm(infinitive, "verb", "m", lang):
                    with self.subTest(form="".join(form)):
                        self.assertEqual(count_violations(form), 0)


class WordSyllables(unittest.TestCase):
    def test_gat_saves_its_syllable_where_the_plural_adds_none(self):
        gato, gat = from_orthography("gato"), from_orthography("gat")
        saved = word_syllables(gato, "noun", "cat", PAIR) - word_syllables(gat, "noun", "cat", PAIR)
        self.assertEqual(saved, 4)                         # singular and plural, in Italian and in French
        iberian = ("es", "pt")                             # gat, gates: the plural needs its vowel
        self.assertEqual(word_syllables(gato, "noun", "cat", iberian) - word_syllables(gat, "noun", "cat", iberian), 2)

    def test_two_infinitives_of_one_stem_build_the_same_words(self):
        italian = ["m", "a", "n", "d͡ʒ", "a", "r", "e"]
        romansh = ["m", "a", "n", "d͡ʒ", "a", "r"]
        self.assertEqual(word_syllables(italian, "verb", "eat", PAIR), word_syllables(romansh, "verb", "eat", PAIR))

    def test_a_shorter_stem_is_shorter_in_every_cell(self):
        perro, kane = from_orthography("pero"), from_orthography("kane")
        self.assertEqual(word_syllables(perro, "noun", "dog", PAIR), word_syllables(kane, "noun", "dog", PAIR))
        longer = from_orthography("kavalo")  # a syllable more in each of the four words
        self.assertEqual(word_syllables(longer, "noun", "dog", PAIR) - word_syllables(kane, "noun", "dog", PAIR),
                         words_built("noun", "dog", PAIR))

    def test_a_word_with_no_ending_is_counted_as_it_stands(self):
        for pos in ("adv", "num", "pron", "conj", "adp", "det", ""):
            with self.subTest(pos=pos):
                self.assertEqual(word_syllables(from_orthography("kuatro"), pos, "four", PAIR), 2)
                self.assertEqual(words_built(pos, "four", PAIR), 1)

    def test_cells_counted(self):
        self.assertEqual(words_built("noun", "dog", PAIR), 4)    # singular and plural, two lects
        self.assertEqual(words_built("adj", "big", PAIR), 8)     # two genders, two numbers
        self.assertEqual(words_built("verb", "eat", PAIR), 82)

    def test_the_root_measure_is_the_bare_count(self):
        bare = measure("root", PAIR)
        self.assertEqual(bare(from_orthography("gato"), "noun", "cat"), 2)
        self.assertEqual(bare.slack("noun", "cat"), 0)
        with self.assertRaises(ValueError):
            measure("sentence", PAIR)


class Tolerance(unittest.TestCase):
    """A form stays while its words average no more than a quarter syllable longer."""

    def test_the_slack_is_a_quarter_syllable_a_word_in_whole_syllables(self):
        words = measure("word", PAIR)
        self.assertEqual(TOLERANCE, 0.25)
        self.assertEqual(words.slack("noun", "dog"), 1)      # 4 words
        self.assertEqual(words.slack("adj", "big"), 2)       # 8
        self.assertEqual(words.slack("verb", "eat"), 20)     # 82
        self.assertEqual(words.slack("adv", "here"), 0)      # one word: exact

    def test_it_is_below_what_a_vowel_final_root_saves(self):
        words = measure("word", PAIR)
        chat, gatto = ["ʃ", "a"], from_orthography("gato")
        saved = words(gatto, "noun", "cat") - words(chat, "noun", "cat")
        self.assertGreater(saved, words.slack("noun", "cat"))

    def test_it_can_be_set_or_switched_off(self):
        self.assertEqual(measure("word", PAIR, 0).slack("verb", "eat"), 0)
        self.assertEqual(measure("word", PAIR, 0.5).slack("noun", "dog"), 2)
        with self.assertRaises(ValueError):
            measure("word", PAIR, -1)


if __name__ == "__main__":
    unittest.main()
