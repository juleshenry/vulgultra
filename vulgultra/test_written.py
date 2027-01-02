"""How Vulgultra is written: the user's letters of 1 January 2027, a layer over
the sounds (phonology.written). "for my eyes, please use sh and ch"; j "as in
judge or 'pagode'"; "no 'k' please; use qu" with c before a, o, u; qu before a
or o says kw; "begna -> beña"; ʎ is "ly"; open e and o are plain."""

import unittest

from vulgultra.phonology import to_orthography, written

WORDS = [
    ("k e s t", "quest"), ("k i", "qui"), ("k e", "que"), ("k ɛ l", "quel"),
    ("k a n t a r", "cantar"), ("k o m o", "como"), ("k u", "cu"), ("a k t", "act"), ("s i n k", "sinc"),
    ("k w a t e", "quate"), ("k w a n d", "quand"), ("k w o", "quo"), ("k w e n t o", "cuento"), ("k w i", "cui"),
    ("k j a", "quia"),
    ("d͡ʒ o r n o", "jorno"), ("ʃ a", "sha"), ("t͡ʃ a", "cha"), ("a j a", "aya"),
    ("b ɛ n j a", "beña"), ("t e n j o", "teño"), ("f i l j o", "filyo"), ("b ɛ ɲ a", "beña"),
    ("n j", "ñ"), ("r e n j", "reñ"), ("s o l j", "soly"),
    ("p ɾ ɛ", "pre"), ("p e ɾ o", "pero"), ("p e r o", "pero"), ("o t ʀ e", "otre"), ("b ɔ n", "bon"),
    ("v e\u0303", "vẽ"), ("m a\u0303 w", "mãu"), ("b o\u0303", "bõ"),
    ("a ɡ w a", "agua"), ("f r i a", "fría"), ("o j e s", "oyes"), ("n o j", "noi"),
]


class Written(unittest.TestCase):
    def test_the_users_letters(self):
        for sounds, text in WORDS:
            with self.subTest(sounds=sounds):
                self.assertEqual(written(sounds.split()), text)

    def test_no_k_and_no_brackets_for_the_kept_sounds(self):
        for sounds, text in WORDS:
            self.assertNotIn("k", text, sounds)
            self.assertNotIn("⟨", text, sounds)

    def test_the_codes_own_notation_is_unchanged(self):
        # round trips and the order of equal forms use the one-letter notation
        self.assertEqual(to_orthography("k e s t".split()), "kest")
        self.assertEqual(to_orthography("ʃ a".split()), "xa")


if __name__ == "__main__":
    unittest.main()
