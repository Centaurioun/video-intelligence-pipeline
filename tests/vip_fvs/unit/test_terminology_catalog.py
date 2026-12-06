from vip_fvs.terminology_catalog import CATALOG_VERSION, resolve_terms


def test_french_english_and_turkish_aliases_are_bounded_versioned_and_keep_query():
    for query, canonical in (("arabesque", "arabesque"), ("plie", "plié"),
                            ("piruet", "pirouette"), ("plié yapıyor", "plié")):
        result = resolve_terms(query)
        assert result.original_query == query
        assert result.catalog_version == CATALOG_VERSION
        assert canonical in result.canonical_terms
        assert len(result.canonical_terms) <= 4


def test_controlled_turkish_suffixes_and_phrase_aliases_are_reported():
    result = resolve_terms("dansçı plié yapıyor")
    assert "plié" in result.canonical_terms
    assert result.matches[0].matched_surface == "plié"
    assert result.matches[0].provenance == "BUILTIN_EXPLORATORY"
    suffixed = resolve_terms("arabesquede")
    assert suffixed.canonical_terms == ("arabesque",)


def test_arabesk_is_suggestion_only_and_unknown_text_stays_intact():
    ambiguous = resolve_terms("arabesk")
    assert ambiguous.ambiguous is True
    assert ambiguous.canonical_terms == ("arabesque",)
    unknown = resolve_terms("sahne ışığında çağdaş dans")
    assert unknown.original_query == "sahne ışığında çağdaş dans"
    assert unknown.canonical_terms == ()
