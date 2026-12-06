from vip_fvs.terminology_catalog import CATALOG_VERSION, resolve_terms


def test_legacy_aliases_and_turkish_normalization_are_preserved():
    aliases = {
        "develope": "développé", "developpe": "développé", "atitüd": "attitude derrière",
        "atitud": "attitude derrière", "plie": "plié", "pile": "plié",
        "pirüet": "pirouette", "yarim puant": "pointe / demi-pointe",
    }
    for query, canonical in aliases.items():
        result = resolve_terms(query)
        assert result.canonical_terms == (canonical,)
        assert result.catalog_version == CATALOG_VERSION
        assert result.matches[0].provenance == "pinned-ontology:38fb035e7646756b7d41593994852bee3f7256e5"


def test_multiword_french_and_turkish_aliases_match_distinct_concepts():
    for query, concept in (("attitude derrière", "attitude_derriere"),
                           ("demi pile", "demi_plie"),
                           ("bale sahnesi", "theatre")):
        result = resolve_terms(query)
        assert result.matches[0].concept_id == concept
        assert result.matches[0].matched_surface == query


def test_ambiguity_is_preserved_per_match_and_disambiguating_music_is_not_ballet():
    alone = resolve_terms("arabesk")
    assert alone.ambiguous is True
    assert alone.matches[0].ambiguous is True
    assert alone.canonical_terms == ("arabesque",)
    music = resolve_terms("arabesk müzik")
    assert music.matches[0].concept_id == "arabesk_music"
    assert all(match.concept_id != "arabesque" for match in music.matches)


def test_bounded_visual_and_canonical_expansions_keep_original_and_provenance():
    result = resolve_terms("dancer performs an arabesque")
    assert result.query_variants[0] == "dancer performs an arabesque"
    assert "ballet dancer standing on one supporting leg with working leg extended straight behind" in result.query_variants
    assert len(result.query_variants) <= 4
    assert result.variant_provenance[1][1] == "canonical_fr"
    assert result.review_state == "PENDING_BALLET_SME_REVIEW"


def test_four_concepts_still_respect_total_query_budget_including_original():
    result = resolve_terms("dancer performs arabesque attitude plie tendu degage")
    assert len(result.matches) == 4
    assert len(result.query_variants) <= 4


def test_unknown_language_remains_unexpanded_and_unmodified():
    query = "sahne ışığında çağdaş dans"
    result = resolve_terms(query)
    assert result.original_query == query
    assert result.canonical_terms == ()
    assert result.query_variants == (query,)
