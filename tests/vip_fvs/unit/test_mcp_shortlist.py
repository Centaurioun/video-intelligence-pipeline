import pytest

from vip_fvs import mcp_server


def test_shortlist_bounds():
    valid = dict(library_ids=["one", "two"], english_query="ballet dancers")
    check = lambda **kw: mcp_server._valid_arguments("library_shortlist", valid | kw)
    assert check()
    assert not check(library_ids=["one", "one"])
    assert not check(library_ids=[])
    assert not check(english_query="   ")
    assert not check(alternatives=16)


def test_rank_interleave_boundaries_and_deduplication():
    from vip_fvs.personal_shortlist import shortlist

    def search(library_id, query, mode, top_k):
        assert query == "dance" and mode == "VIDEO"
        if library_id == "offline":
            return dict(status="ERROR", error_code="LIBRARY_OFFLINE")
        return dict(status="OK", generation=library_id, hits=[
            dict(source_sha256=k, occurrence_id=k, window_fingerprint=k, rank=i, start_pts=0, end_pts_exclusive=80,
                 timebase_num=1, timebase_den=10, relative_path="private")
            for i, k in enumerate(["common"] + [library_id + str(n) for n in range(8)], 1)
        ])

    result = shortlist(search, ["a", "b", "offline"], "dance", alternatives=3)
    assert result["unavailable"] == [{"library_id": "offline", "error_code": "LIBRARY_OFFLINE"}]
    assert len(result["hits"]) == 17
    assert "private" not in str(result)
    groups = result["selections"]
    assert len(groups) == 3
    assert all(g["available_seconds"] == 32 for g in groups)
    assert len(set.union(*(set(g["indices"]) for g in groups))) == 12
    sparse = shortlist(search, ["a"], "dance", alternatives=15, seconds=45)
    assert len(sparse["selections"]) == 1 and sparse["shortfall"] == 14


def test_reviewed_refs_require_current_generation_and_never_backfill():
    from vip_fvs.personal_shortlist import shortlist
    generation = "g"

    def search(**kw):
        return dict(status="OK", generation=generation, hits=[
            dict(source_sha256=str(n), occurrence_id=str(n), window_fingerprint=str(n),
                 start_pts=0, end_pts_exclusive=10, timebase_num=1, timebase_den=1)
            for n in range(5)])

    page = shortlist(search, ["a"], "dance")
    refs = [page["hits"][i]["review_ref"] for i in [3, 1]]
    result = shortlist(search, ["a"], "dance", reviewed_refs=refs)
    assert [h["occurrence_id"] for h in result["hits"]] == ["3", "1"]
    assert result["shortfall"] == 1 and not result["selections"]
    generation = "g2"
    assert shortlist(search, ["a"], "dance", reviewed_refs=refs)["error_code"] == "STALE_REVIEW"


def test_visual_reference_is_scoped_and_excluded():
    import base64
    import io
    from PIL import Image
    from vip_fvs.personal_shortlist import shortlist

    def search(**kwargs):
        return dict(status="OK", generation="g", hits=[
            dict(source_sha256=str(i), occurrence_id=str(i), window_fingerprint=str(i),
                 start_pts=0, end_pts_exclusive=8, timebase_num=1, timebase_den=1)
            for i in range(4)])

    def inspect(**kw):
        i = kw["source_ref"]
        if i == "3":
            return dict(status="ERROR")
        buf = io.BytesIO()
        Image.new("RGB", (16, 16), ["red", "blue", "tomato"][int(i)]).save(buf, "JPEG")
        return dict(status="OK", bundle=dict(generation="g", frames=[dict(
            source_ref=i, window_fingerprint=i, library_id="lib", pts=0, timebase_num=1, timebase_den=1)]),
            images=[dict(data_base64=base64.b64encode(buf.getvalue()))])

    args = (search, ["lib"], "dance")
    ref = shortlist(*args)["hits"][0]["review_ref"]
    assert shortlist(*args, similar_to=ref)["error_code"] == "VISUAL_DISCLOSURE_UNAUTHORIZED"
    ranked = shortlist(*args, similar_to=ref, inspect=inspect)
    assert [h["occurrence_id"] for h in ranked["hits"]] == ["2", "1"]
    assert ranked["visual_unavailable"] == 1
    assert shortlist(*args, similar_to="x"*32, inspect=inspect)["error_code"] == "STALE_REVIEW"


def test_diverse_preserves_sources_and_postpones_lookalikes(monkeypatch):
    from PIL import Image
    from vip_fvs import personal_visual_variety as pools
    from vip_fvs.personal_shortlist import shortlist

    def search(**kw):
        return dict(status="OK", generation="g", hits=[
            dict(source_sha256=str(i), occurrence_id=str(i), window_fingerprint=str(i),
                 start_pts=0, end_pts_exclusive=8, timebase_num=1, timebase_den=1)
            for i in range(4)])

    def card(_, hit):
        value = [30, 31, 200, 100][int(hit["occurrence_id"])]
        return Image.new("RGB", (16, 16), (value,)*3), [0]*12, 0

    monkeypatch.setattr(pools, "_visual_card", card)
    assert shortlist(search, ["a"], "dance", diverse=True)["status"] == "ERROR"
    result = shortlist(search, ["a"], "dance", diverse=True, inspect=object())
    ids = [h["occurrence_id"] for h in result["hits"]]
    assert ids[:2] == ["0","2"]
    assert sorted(ids) == ["0","1","2","3"]


def test_variety_reaches_later_groups_without_losing_sources(monkeypatch):
    from vip_fvs import personal_visual_variety as pools
    from PIL import Image
    hits = list(range(40))
    def card(_, hit):
        value = (hit % 8) * 30
        return Image.new("RGB", (16, 16), (value,)*3), [0]*12, 0
    monkeypatch.setattr(pools, "_visual_card", card)
    ranked, compared = pools._diversify(None, hits, alternatives=15)
    assert compared == 24
    assert sorted(ranked) == hits and ranked[24:] == hits[24:]
    assert ranked[8] == 8 and ranked[9] > 9


def _make_hits(count, seconds=8):
    return [
        {
            "source_sha256": str(i),
            "occurrence_id": str(i),
            "window_fingerprint": str(i),
            "start_pts": 0,
            "end_pts_exclusive": seconds,
            "timebase_num": 1,
            "timebase_den": 1,
        }
        for i in range(count)
    ]


def _make_search(count, seconds=8):
    hits = _make_hits(count, seconds=seconds)

    def search(**_kwargs):
        return {"status": "OK", "generation": "g", "hits": list(hits)}

    return search


def _gray_card(value):
    from PIL import Image

    return Image.new("RGB", (16, 16), (value,) * 3), [0.0] * 12, 0.0


def _stub_cards(monkeypatch, card_map, calls):
    from vip_fvs import personal_visual_comparison as comparison

    def card(_inspect, hit):
        occurrence_id = hit["occurrence_id"]
        calls.append(occurrence_id)
        return card_map.get(occurrence_id)

    monkeypatch.setattr(comparison, "_visual_card", card)


def _reference_ref(search):
    from vip_fvs.personal_shortlist import shortlist

    return shortlist(search, ["lib"], "dance")["hits"][0]["review_ref"]


def _assert_unscored_tail(tail, expected_ids):
    assert [hit["occurrence_id"] for hit in tail] == expected_ids
    assert all("visual_distance" not in hit for hit in tail)
    assert all("rgb_layout_distance" not in hit for hit in tail)


@pytest.mark.parametrize(
    ("alternatives", "expected_limit"),
    [(1, 8), (2, 16), (3, 24), (5, 24)],
)
def test_similar_to_scales_comparison_limit_and_preserves_tail(
    monkeypatch, alternatives, expected_limit
):
    from vip_fvs.personal_shortlist import shortlist

    search = _make_search(40)
    ref = _reference_ref(search)
    card_map = {"0": _gray_card(0)}
    card_map.update({str(i): _gray_card((40 - i) * 5) for i in range(1, 40)})
    calls = []
    _stub_cards(monkeypatch, card_map, calls)

    result = shortlist(
        search, ["lib"], "dance",
        alternatives=alternatives, similar_to=ref, inspect=object(),
    )

    assert result["status"] == "OK"
    assert result["comparison_limit"] == expected_limit
    assert result["compared"] == expected_limit
    assert result["visual_unavailable"] == 0
    assert result["reference"] == ref
    assert result["comparison"] == "RGB_LAYOUT_HUE_V1"
    assert len(calls) == 1 + expected_limit
    scored = result["hits"][:expected_limit]
    assert [h["occurrence_id"] for h in scored] == [
        str(i) for i in range(expected_limit, 0, -1)
    ]
    assert all("visual_distance" in h and "rgb_layout_distance" in h for h in scored)
    _assert_unscored_tail(
        result["hits"][expected_limit:],
        [str(i) for i in range(expected_limit + 1, 40)],
    )


def test_similar_to_backfills_unavailable_cards_and_keeps_tail(monkeypatch):
    from vip_fvs.personal_shortlist import shortlist

    search = _make_search(25)
    ref = _reference_ref(search)
    missing = {"2", "4", "6"}
    card_map = {"0": _gray_card(0)}
    card_map.update({
        str(i): _gray_card(i * 10) for i in range(1, 25) if str(i) not in missing
    })
    calls = []
    _stub_cards(monkeypatch, card_map, calls)

    result = shortlist(
        search, ["lib"], "dance", alternatives=1, similar_to=ref, inspect=object()
    )

    assert result["comparison_limit"] == 8
    assert result["compared"] == 8
    assert result["visual_unavailable"] == 3
    assert calls == [str(i) for i in range(12)]
    expected_scored = [str(i) for i in range(1, 12) if str(i) not in missing]
    assert [h["occurrence_id"] for h in result["hits"][:8]] == expected_scored
    _assert_unscored_tail(result["hits"][8:], [str(i) for i in range(12, 25)])


@pytest.mark.parametrize(
    ("alternatives", "expected_limit", "expected_ceiling"),
    [(1, 8, 16), (2, 16, 32), (3, 24, 32)],
)
def test_similar_to_enforces_attempt_ceiling_under_total_card_failure(
    monkeypatch, alternatives, expected_limit, expected_ceiling
):
    from vip_fvs.personal_shortlist import shortlist

    search = _make_search(50)
    ref = _reference_ref(search)
    calls = []
    _stub_cards(monkeypatch, {"0": _gray_card(0)}, calls)

    result = shortlist(
        search, ["lib"], "dance",
        alternatives=alternatives, similar_to=ref, inspect=object(),
    )

    assert result["status"] == "OK"
    assert result["comparison_limit"] == expected_limit
    assert result["compared"] == 0
    assert result["visual_unavailable"] == expected_ceiling
    assert len(calls) == 1 + expected_ceiling
    _assert_unscored_tail(
        result["hits"], [str(i) for i in range(expected_ceiling + 1, 50)]
    )


def test_similar_to_target_unavailable_returns_frame_evidence_unavailable(monkeypatch):
    from vip_fvs.personal_shortlist import shortlist

    search = _make_search(5)
    ref = _reference_ref(search)
    _stub_cards(monkeypatch, {}, [])

    result = shortlist(search, ["lib"], "dance", similar_to=ref, inspect=object())
    assert result == {"status": "ERROR", "error_code": "FRAME_EVIDENCE_UNAVAILABLE"}


@pytest.mark.parametrize("seconds", [30, 45])
def test_similar_to_multi_alternative_reaches_zero_shortfall(monkeypatch, seconds):
    from vip_fvs.personal_shortlist import shortlist

    search = _make_search(35, seconds=8)
    ref = _reference_ref(search)
    card_map = {str(i): _gray_card((i * 7) % 250) for i in range(35)}
    _stub_cards(monkeypatch, card_map, [])

    result = shortlist(
        search, ["lib"], "dance",
        alternatives=3, seconds=seconds, similar_to=ref, inspect=object(),
    )

    assert result["status"] == "OK"
    assert result["comparison_limit"] == 24
    assert result["compared"] == 24
    assert result["shortfall"] == 0
    assert len(result["selections"]) == 3
    assert all(group["available_seconds"] >= seconds for group in result["selections"])


def test_library_shortlist_description_documents_scaled_similar_to():
    tool = next(t for t in mcp_server._TOOLS if t.name == "library_shortlist")
    assert "up to 24 other hits across alternatives" in tool.description
    assert "remaining semantic hits for grouping" in tool.description
    assert tool.inputSchema["properties"]["similar_to"] == {
        "type": "string",
        "minLength": 32,
        "maxLength": 32,
    }
