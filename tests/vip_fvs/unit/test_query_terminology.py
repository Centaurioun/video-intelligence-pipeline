from __future__ import annotations

import unittest

from vip_fvs import query_modality as api


class QueryTerminologyTests(unittest.TestCase):
    def test_unicode_case_and_accents_normalize_for_lookup(self):
        self.assertEqual(api.normalize_lookup_text("  DÉGAGÉ  "), "degage")
        self.assertEqual(api.normalize_lookup_text("dégagé"), "degage")
        self.assertEqual(api.resolve_terminology("DÉGAGÉ").canonical_terms, ("dégagé",))
        decomposed = "de\u0301veloppe\u0301"
        result = api.resolve_terminology(decomposed)
        self.assertEqual(result.status, api.TerminologyStatus.CANONICAL)
        self.assertEqual(result.original_query, decomposed)

    def test_curated_turkish_and_unaccented_variants_resolve_without_rewriting_query(self):
        aliases = {
            "atitüd": "attitude",
            "pliye": "plié",
            "plie": "plié",
            "tendo": "tendu",
            "degage": "dégagé",
            "developpe": "développé",
            "pirüet": "pirouette",
            "releve": "relevé",
        }
        for query, canonical in aliases.items():
            with self.subTest(query=query):
                result = api.resolve_terminology(query)
                self.assertEqual(result.canonical_terms, (canonical,))
                self.assertEqual(result.original_query, query)
                self.assertEqual(result.status, api.TerminologyStatus.ALIAS)

    def test_pile_retains_ambiguous_plie_suggestion_without_expansion(self):
        result = api.resolve_terminology("pile")
        self.assertEqual(result.original_query, "pile")
        self.assertEqual(result.status, api.TerminologyStatus.AMBIGUOUS)
        self.assertEqual(result.canonical_terms, ("plié",))
        self.assertTrue(result.matches[0].ambiguous)
        self.assertEqual(result.query_variants, ("pile",))
        self.assertEqual(result.variant_provenance, (("pile", "original"),))

    def test_ambiguous_arabesk_is_flagged_and_original_query_is_retained(self):
        result = api.resolve_terminology("  arabesk müzik  ")
        self.assertEqual(result.original_query, "  arabesk müzik  ")
        self.assertEqual(result.status, api.TerminologyStatus.ALIAS)
        self.assertEqual(result.canonical_terms, ("musique arabesk",))
        self.assertEqual(tuple(match.concept_id for match in result.matches), ("arabesk_music",))
        self.assertFalse(result.matches[0].ambiguous)
        self.assertNotIn("arabesque", result.canonical_terms)
        self.assertTrue(all("arabesque" not in variant for variant in result.query_variants))
        ambiguous = api.resolve_terminology("arabesk")
        self.assertEqual(ambiguous.status, api.TerminologyStatus.AMBIGUOUS)
        self.assertEqual(ambiguous.canonical_terms, ("arabesque",))
        self.assertEqual(ambiguous.original_query, "arabesk")

    def test_unknown_open_vocabulary_query_stays_available_verbatim(self):
        query = "two people rehearse beside a window"
        result = api.resolve_terminology(query)
        self.assertEqual(result.status, api.TerminologyStatus.UNKNOWN)
        self.assertEqual(result.canonical_terms, ())
        self.assertEqual(result.original_query, query)

    def test_canonical_french_spelling_is_preserved(self):
        result = api.resolve_terminology("DÉVELOPPÉ")
        self.assertEqual(result.status, api.TerminologyStatus.CANONICAL)
        self.assertEqual(result.canonical_terms, ("développé",))


if __name__ == "__main__":
    unittest.main()
