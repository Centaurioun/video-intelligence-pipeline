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
