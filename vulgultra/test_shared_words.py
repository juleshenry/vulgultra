"""The rule for roots (decision 0.2): shared words, the floor, the ceiling on homophones."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import shared_words as sw  # noqa: E402


def option(form: str, length: float, recognised_by: int = 9) -> dict:
    return {"sounds": tuple(form), "spelling": form, "syllables": round(length), "word_length": length,
            "recognised_by": recognised_by, "from": ["es"], "units": list(form)}


class SharedWordsTest(unittest.TestCase):
    def test_a_look_alike_joins_only_where_no_other_origin_is_recorded(self):
        cells = {"es": [("agua", "reflex", 2)], "pt": [("agua", "reflex", 2)], "ext": [("agua", "gloss", 2)],
                 "gl": [("aguar", "reflex", 2)]}
        descent = {"es": {"agua": {"aqua"}}, "pt": {"agua": {"aqua"}}, "ext": {}, "gl": {"aguar": {"aquor"}}}
        by_descent, latin, members = sw.share(cells, descent, {})
        self.assertEqual((by_descent, latin, set(members)), (2, "aqua", {"es", "pt", "ext"}))

    def test_the_latin_words_own_family_wins_a_tie(self):
        cells = {"es": [("hacer", "reflex", 2), ("adivinar", "gloss", 2)],
                 "pt": [("fazer", "reflex", 2), ("adivinhar", "gloss", 2)]}
        descent = {"es": {"hacer": {"facio"}, "adivinar": {"adivino"}},
                   "pt": {"fazer": {"facio"}, "adivinhar": {"adivino"}}}
        self.assertEqual(sw.share(cells, descent, {}, "facio")[1], "facio")
        self.assertEqual(sw.share(cells, descent, {})[1], "adivino")    # no own word: the alphabet

    def test_a_sound_with_no_rule_is_read_as_the_sound_it_varies_from(self):
        import smoothing
        norm = smoothing.norm_inventory(["a", "e", "i", "o", "u", "b", "d", "\u0261", "r", "j", "s"])
        for seq, lang, want in ((["b", "a", "\u0263", "a"], "oc", "b a \u0261 a"), (["a", "\u03b2", "a"], "sc", "a b a"),
                                (["j", "e", "r\u02b2"], "ro", "j e r"), (["d", "e\u0325", "r"], "eml", "d e r"),
                                (["e", "s", "u\u0308", "r"], "pms", "e s u r")):
            self.assertEqual(" ".join(smoothing.smooth(seq, lang, norm)), want)

    def test_spanish_jota_is_dj_but_between_vowels(self):
        import json
        import smoothing
        norm = smoothing.norm_inventory(json.loads(sw.NORMS.read_text(encoding="utf-8"))["consensus"])
        for word, want in (("x u b e n i l", "d\u0361\u0292 u b e n i l"), ("f r a n x a", "f r a n d\u0361\u0292 a"),
                           ("r e l o x", "r e l o d\u0361\u0292"), ("f a x a", "f a \u0283 a"),
                           ("k e x a r", "k e \u0283 a r")):
            self.assertEqual(" ".join(smoothing.smooth(word.split(), "es", norm)), want)

    def test_a_form_too_few_daughters_recognise_is_dropped(self):
        kept = sw.allowed([option("u", 1, 1), option("sol", 1, 5), option("sole", 2, 8)], floor=5)
        self.assertEqual([o["spelling"] for o in kept], ["sol", "sole"])

    def test_the_best_recognised_form_stays_where_none_reaches_the_floor(self):
        self.assertEqual([o["spelling"] for o in sw.allowed([option("a", 1, 1), option("ab", 2, 3)], floor=5)], ["ab"])

    def test_the_ceiling_makes_one_word_take_its_longer_form(self):
        options = {"mare": [option("mar", 1), option("mare", 2)], "mater": [option("mar", 1), option("mater", 2)]}
        chosen, homophones, proven = sw.choose(["mare", "mater"], options, set(), 5, 0)
        self.assertEqual(homophones, set())
        self.assertEqual(sorted(o["syllables"] for o in chosen.values()), [1, 2])
        self.assertTrue(proven)
        _, homophones, _ = sw.choose(["mare", "mater"], options, set(), 5, 100)
        self.assertEqual(homophones, {"mare", "mater"})

    def test_a_tie_goes_to_the_form_with_fewer_near_misses(self):
        moon = [option("lun", 1)]
        light = [option("lum", 1, 10), option("lus", 1, 10)]
        chosen, _, _ = sw.choose(["luna", "lumen"], {"luna": moon, "lumen": light}, set(), 5, 0)
        self.assertEqual(chosen["lumen"]["spelling"], "lus")     # equally recognised: the near miss decides
        light[1] = option("lus", 1, 9)
        chosen, _, _ = sw.choose(["luna", "lumen"], {"luna": moon, "lumen": light}, set(), 5, 0)
        self.assertEqual(chosen["lumen"]["spelling"], "lum")     # recognisability comes first (form answer 4)
        light[1] = option("luse", 2, 20)
        chosen, _, _ = sw.choose(["luna", "lumen"], {"luna": moon, "lumen": light}, set(), 5, 0)
        self.assertEqual(chosen["lumen"]["spelling"], "lum")     # a syllable more is never paid for it

    def test_a_near_miss_with_a_word_of_an_earlier_slice_counts(self):
        size, sw.SLICE = sw.SLICE, 1
        try:
            chosen, _, _ = sw.choose(["luna", "lumen"], {"luna": [option("lun", 1)],
                                     "lumen": [option("lum", 1, 10), option("lus", 1, 10)]}, set(), 5, 0)
        finally:
            sw.SLICE = size
        self.assertEqual(chosen["lumen"]["spelling"], "lus")

    def test_words_the_daughters_say_alike_are_no_homophones(self):
        options = {"planta": [option("plant", 1)], "planto": [option("plant", 1)]}
        _, homophones, _ = sw.choose(["planta", "planto"], options, {("planta", "planto")}, 5, 0)
        self.assertEqual(homophones, set())


if __name__ == "__main__":
    unittest.main()
