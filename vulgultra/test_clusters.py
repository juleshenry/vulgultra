"""Onsets of three consonants, and where the last-resort e goes.

Found on 19 December 2026 by reading the two-lect mixtures word by word:

- An onset of obstruent + liquid + glide was illegal unless it began with f
  (which passed as s-like), so French trois came out as teʀwa, pluie as pelɥi,
  Spanish grueso as geɾweso, Romanian ploaie as pelwaje: a syllable too many.
- The e that mends a final obstruent + liquid went inside the cluster: French
  quatre as kateʀ, not katʀe; and mordre and arbre, which an e inside does not
  mend, were discarded.
- The Italian voice writes rr as rɾ, which gave Italian a second r sound.
"""

from __future__ import annotations

import shutil
import unittest

from vulgultra.g2p import transcribe_and_repair
from vulgultra.phonology import count_syllables, is_phonotactically_legal, legal_onset_triple, repair

VOICE = shutil.which("espeak-ng") is not None


class Onsets(unittest.TestCase):
    def test_obstruent_liquid_glide_is_an_onset(self) -> None:
        for onset in ("tʀw", "plɥ", "ɡɾw", "drj", "kɾj", "fʀw", "stɾ"):
            c1, c2, c3 = onset
            with self.subTest(onset=onset):
                self.assertTrue(legal_onset_triple(c1, c2, c3))

    def test_other_triples_are_not(self) -> None:
        for onset in ("tkw", "mlj", "ptɾ", "lɾj"):
            c1, c2, c3 = onset
            with self.subTest(onset=onset):
                self.assertFalse(legal_onset_triple(c1, c2, c3))

    def test_no_e_is_put_into_such_an_onset(self) -> None:
        for seq, sigma in (("t ʀ w a", 1), ("p l ɥ i", 1), ("ɡ ɾ w e s o", 2), ("p l w a j e", 2),
                           ("d r j a p t a", 2), ("p l j e v d͡ʒ a", 2)):
            with self.subTest(seq=seq):
                out = repair(seq.split())
                self.assertEqual(out, seq.split())
                self.assertEqual(count_syllables(out), sigma)

    @unittest.skipUnless(VOICE, "espeak-ng is not installed")
    def test_words_read_by_a_voice(self) -> None:
        for lang, word, sigma in (("fr", "trois", 1), ("fr", "droit", 1), ("fr", "pluie", 1), ("fr", "froid", 1),
                                  ("es", "grueso", 2), ("es", "tres", 1), ("es", "pueblo", 2)):
            with self.subTest(lang=lang, word=word):
                seq = transcribe_and_repair(word, lang)[1]
                self.assertEqual(count_syllables(seq), sigma)
                self.assertTrue(is_phonotactically_legal(seq))


class FinalClusters(unittest.TestCase):
    def test_the_e_follows_a_final_obstruent_and_liquid(self) -> None:
        for seq, out in (("k a t ʀ", "k a t ʀ e"), ("s a b l", "s a b l e"), ("v i v ʀ", "v i v ʀ e"),
                         ("m ɔ ʀ d ʀ", "m ɔ ʀ d ʀ e"), ("a ʀ b ʀ", "a ʀ b ʀ e"), ("s u f l", "s u f l e")):
            with self.subTest(seq=seq):
                self.assertEqual(repair(seq.split()), out.split())
                self.assertTrue(is_phonotactically_legal(out.split()))

    def test_other_final_clusters_are_mended_as_before(self) -> None:
        for seq, out in (("f r u k t", "f r u k e t"), ("d r e p t", "d r e p e t"), ("p ɔ k s", "p ɔ k e s")):
            with self.subTest(seq=seq):
                self.assertEqual(repair(seq.split()), out.split())

    def test_a_legal_word_is_left_alone(self) -> None:
        for seq in ("p o r t", "e s t", "k a t r o", "p a d r e", "a l t"):
            with self.subTest(seq=seq):
                self.assertEqual(repair(seq.split()), seq.split())


class ItalianLongR(unittest.TestCase):
    @unittest.skipUnless(VOICE, "espeak-ng is not installed")
    def test_rr_is_one_r(self) -> None:
        for word, seq in (("terra", "t ɛ r a"), ("corretto", "k o r ɛ t o"), ("mare", "m a r e")):
            with self.subTest(word=word):
                self.assertEqual(transcribe_and_repair(word, "it")[1], seq.split())


if __name__ == "__main__":
    unittest.main()
