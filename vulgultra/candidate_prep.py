"""Candidate preparation: G2P, repair, legality, and σ-shortlisting."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from typing import Any

from vulgultra.g2p import transcribe_and_repair
from vulgultra.optimizer import Candidate
from vulgultra.phonology import (
    configure_inventory, count_syllables, count_violations, to_orthography,
)
from vulgultra.grid import form_records


def build_candidates(
    concepts: dict[str, dict[str, Any]],
    transcribe: Callable[[str, str, str], tuple[str, list[str]]] | None = None,
    length: Callable[..., int] | None = None,
) -> dict[str, list[Candidate]]:
    """Build auditable candidates, then keep only each concept's shortest legal forms.

    The observed inventory is configured from the complete input grid before
    the shortlist is made. Selection itself never sees source spread or
    morpheme-uniformity scores. ``transcribe`` lets a report shortlist the
    same grid under a different transcription. ``length`` (sounds, part of
    speech, meaning, the lects that attest the form) is what "shortest"
    counts: the bare root's syllables by default, or
    ``word_length.measure("word", lects)`` for the words the endings build on
    it. Its ``slack``, if it has one, is how much longer than the shortest a
    form may be and stay.
    """
    transcribe = transcribe or transcribe_and_repair
    prepared: list[tuple[str, str, str, dict[str, str], str, list[str]]] = []
    observed: set[str] = set()
    rejected: Counter[str] = Counter()
    for concept_id, lang_forms in concepts.items():
        meta = lang_forms.get("__meta__", {})
        pos = str(meta.get("pos") or "") if isinstance(meta, dict) else ""
        for lang, raw_forms in lang_forms.items():
            if lang == "__meta__":
                continue
            for record in form_records(raw_forms):
                try:
                    ipa, seq = transcribe(record["form"], lang, pos)
                    if seq:
                        prepared.append((concept_id, pos, lang, record, ipa, seq))
                        observed.update(seq)
                except Exception:
                    rejected[lang] += 1

    configure_inventory(observed)
    candidates: dict[str, list[Candidate]] = {}
    for concept_id, pos, lang, record, ipa, seq in prepared:
        try:
            if not seq or count_violations(seq):
                continue
            candidate = Candidate(
                concept=concept_id,
                source_lang=lang,
                source_word=record["form"],
                ipa=ipa,
                vulgultra_phonemes=seq,
                orthography=to_orthography(seq),
                syllables=count_syllables(seq),
                violations=0,
                evidence=record.get("evidence", "grid"),
                relation=record.get("relation", "direct"),
                pos=pos,
            )
            candidates.setdefault(concept_id, []).append(candidate)
        except Exception:
            rejected[lang] += 1

    for concept_id, values in list(candidates.items()):
        slack = 0
        if length is None:
            sizes = [candidate.syllables for candidate in values]
        else:
            attested: dict[tuple[str, ...], set[str]] = {}
            for c in values:
                attested.setdefault(tuple(c.vulgultra_phonemes), set()).add(c.source_lang)
            sizes = [length(c.vulgultra_phonemes, c.pos, c.concept, attested[tuple(c.vulgultra_phonemes)])
                     for c in values]
            slack = length.slack(values[0].pos, concept_id) if hasattr(length, "slack") else 0
        minimum = min(sizes)
        candidates[concept_id] = [candidate for candidate, size in zip(values, sizes)
                                  if size <= minimum + slack]
    if rejected:
        by_lect = ", ".join(f"{lang} {n}" for lang, n in rejected.most_common())
        print(f"  Warning: {sum(rejected.values())} forms rejected by G2P ({by_lect}); "
              "itemised in docs/eval/orthography_gaps.md")
    return candidates
