from __future__ import annotations

import pytest

from vip_fvs.media_source_overview import (
    MediaSourceOverviewDenied,
    choose_source_pts,
    preparation_status,
    prepare_source_overview,
)
from vip_fvs.media_presentation_contracts import SourceKey


def _source(digest: str = "a" * 64) -> SourceKey:
    return SourceKey("b" * 64, "occurrence-1", "revision-1", digest, 0)


def test_native_pts_spread_dedup_and_short_source():
    assert choose_source_pts((0, 3, 17, 41), start_pts=0, end_pts_exclusive=42, count=6) == (0, 3, 17, 41)
    assert choose_source_pts((0, 3, 17, 41), start_pts=0, end_pts_exclusive=41, count=6) == (0, 3, 17)
    assert choose_source_pts((0, 1, 3), start_pts=0, end_pts_exclusive=4, count=3) == (0, 1, 3)
    assert choose_source_pts((0, 3, 17, 17, 41), start_pts=0, end_pts_exclusive=42, count=3) == (0, 17, 41)


@pytest.mark.parametrize("points,start,end,count", [
    ((), 0, 10, 6), ((1, 2), 0, 0, 6), ((1, 2), 2, 1, 6), ((1, 2), 0, 3, 0),
])
def test_empty_or_invalid_interval_is_not_fabricated(points, start, end, count):
    if not points:
        assert choose_source_pts(points, start_pts=start, end_pts_exclusive=end, count=count) == ()
    else:
        with pytest.raises(ValueError):
            choose_source_pts(points, start_pts=start, end_pts_exclusive=end, count=count)


def test_status_is_pure_and_changed_source_is_denied():
    class Service:
        source_key = _source()
        def summary(self, source):
            assert source == self.source_key
            return {"source": source.to_dict(), "evidence_domain": "SYNTHETIC_FIXTURE", "sample_count": 0}
        def manifest(self, scope, limit, offset):
            return {"samples": [], "physical_sample_count": 0, "manifest_commitment_sha256": "c" * 64}

    service = Service()
    status = preparation_status(service.source_key, admission=object(), service=service)
    assert status["coverage"] == "UNKNOWN"
    assert status["state"] == "UNAVAILABLE"
    assert status["sample_count"] == 0
    with pytest.raises(MediaSourceOverviewDenied, match="SOURCE_MISMATCH"):
        preparation_status(_source("d" * 64), admission=object(), service=service)


def test_prepare_reuses_admitted_pts_without_original_source_access():
    class Service:
        source_key = _source()
        def summary(self, source):
            return {"source": source.to_dict(), "evidence_domain": "SYNTHETIC_FIXTURE", "sample_count": 2}
        def manifest(self, scope, limit, offset):
            return {"samples": [
                {"sample_id": "f0", "pts": 3, "timebase_num": 1, "timebase_den": 30,
                 "timing_basis": "SOURCE_NATIVE_PTS", "media_state": "READY", "profile": "CARD"},
                {"sample_id": "f1", "pts": 17, "timebase_num": 1, "timebase_den": 30,
                 "timing_basis": "SOURCE_NATIVE_PTS", "media_state": "MISSING", "profile": "CARD"},
            ], "physical_sample_count": 2, "manifest_commitment_sha256": "c" * 64}
        def image(self, *args, **kwargs):
            raise AssertionError("reuse overview must not read image bytes or original source")

    result = prepare_source_overview(Service.source_key, admission=object(), service=Service())
    assert result["state"] == "REUSED"
    assert result["coverage"] == "SPARSE"
    assert result["samples"] == [{"sample_id": "f0", "pts": 3, "timebase_num": 1,
                                   "timebase_den": 30, "media_state": "READY"}]


def test_unavailable_preparation_is_resumable_and_preserves_catalog():
    class Service:
        source_key = _source()
        catalog = b"existing-sealed-catalog"
        def summary(self, source):
            return {"source": source.to_dict(), "evidence_domain": "SYNTHETIC_FIXTURE", "sample_count": 0}
        def manifest(self, scope, limit, offset):
            return {"samples": [], "physical_sample_count": 0, "manifest_commitment_sha256": "c" * 64}
        def catalog_bytes(self):
            return self.catalog
        def catalog_seal_bytes(self):
            return b"existing-seal"

    service = Service()
    before = (service.catalog_bytes(), service.catalog_seal_bytes())
    first = prepare_source_overview(service.source_key, admission=object(), service=service)
    second = preparation_status(service.source_key, admission=object(), service=service)
    assert first["state"] == "UNAVAILABLE"
    assert second["recovery_eligible"] is False
    assert (service.catalog_bytes(), service.catalog_seal_bytes()) == before
