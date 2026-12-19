from __future__ import annotations

import unittest

from vip_fvs import query_modality as api


class QueryTerminologyTests(unittest.TestCase):
    def test_assisted_expansion_keeps_original_constraints_and_bounds_fanout(self):
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        from persistent_local_index.search import MetadataFilter
        from vip_fvs import multi_query

        original = "DÉGAGÉ, no music"
        constraints = MetadataFilter(codec="h264")
        assistance = Mock(return_value=("dégagé ballet extension", original,
                                        "visual extension", "extra", "overflow"))
        observed = {}

        def retrieve(queries, **kwargs):
            observed["queries"] = queries
            observed["filter"] = kwargs["metadata_filter"]
            return SimpleNamespace(status="NO_MATCH", candidates=(), queries=queries)

        with patch.object(multi_query, "discover_multi_query", side_effect=retrieve):
            result = multi_query.discover_with_terminology(
                original, context=object(), metadata_filter=constraints,
                assisted_expander=assistance,
            )

        self.assertEqual(result.original_query, original)
        self.assertEqual(observed["queries"], (original, "dégagé ballet extension",
                                               "visual extension", "extra"))
        self.assertIs(observed["filter"], constraints)
        assistance.assert_called_once_with(original, constraints)

    def test_empty_invalid_or_unavailable_assistance_uses_local_fallback(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from vip_fvs import multi_query

        query = "arabesk müzik"
        observed = []

        def retrieve(queries, **kwargs):
            observed.append((queries, kwargs["metadata_filter"]))
            return SimpleNamespace(status="NO_MATCH", candidates=(), queries=queries)

        expanders = (
            lambda *_: (),
            lambda *_: ("valid", None),
            lambda *_: (_ for _ in ()).throw(RuntimeError("assistance unavailable")),
        )
        expected = tuple(dict.fromkeys((query, *multi_query.resolve_terminology(query).query_variants)))
        with patch.object(multi_query, "discover_multi_query", side_effect=retrieve):
            for expander in expanders:
                result = multi_query.discover_with_terminology(
                    query, context=object(), assisted_expander=expander,
                )
                self.assertEqual(result.original_query, query)
                self.assertEqual(observed[-1][0], expected)
                self.assertIsNone(observed[-1][1])

            free_query = "two people rehearse beside a window"
            result = multi_query.discover_with_terminology(
                free_query, context=object(), assisted_expander=lambda *_: (),
            )
            self.assertEqual(result.original_query, free_query)
            self.assertEqual(observed[-1][0], (free_query,))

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
