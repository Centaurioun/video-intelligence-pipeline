import json
from pathlib import Path

import pytest

from vip_fvs.media_presentation_contracts import HitKey, MediaSample, MediaScope, choose_cover


def _source():
    return {"catalog_sha256": "a" * 64, "occurrence_id": "occ-1", "source_revision_id": "rev-1", "source_sha256": "b" * 64, "stream_index": 0}


def _hit():
    return {"query_id": "q-1", "query_sha256": "c" * 64, "snapshot_sha256": "d" * 64, "compatibility_sha256": "e" * 64, "generation_id": "g-1", "revision_id": "r-1", "row_id": "row-1", "expected_ordinal": 2, "window_fingerprint": "f" * 64, "occurrence_id": "occ-1", "source_revision_id": "rev-1", "source_sha256": "b" * 64, "stream_index": 0, "start_pts": -4, "end_pts_exclusive": 10, "timebase_num": 1, "timebase_den": 1000}


def _sample(pts, *, sample_id="s"):
    return {"sample_id": sample_id, "pts": pts, "timebase_num": 1, "timebase_den": 1000, "timing_basis": "SOURCE_NATIVE_PTS", "requested_position": None, "media_state": "READY", "derivative_id": "deriv", "profile": "CARD", "artifact_sha256": "1" * 64, "mime": "image/png", "byte_length": 100, "width": 10, "height": 10, "parent_commitment_sha256": "2" * 64}


def test_source_scope_rejects_wrong_shape_and_path():
    with pytest.raises(ValueError):
        MediaScope.from_dict({"kind": "SOURCE", "source": {**_source(), "path": "/tmp/private"}})
    scope = MediaScope.from_dict({"kind": "SOURCE", "source": _source()})
    changed = MediaScope.from_dict({"kind": "SOURCE", "source": {**_source(), "occurrence_id": "occ-2"}})
    changed_stream = MediaScope.from_dict({"kind": "SOURCE", "source": {**_source(), "stream_index": 1}})
    assert scope != changed
    assert scope != changed_stream


def test_window_key_retains_all_identity():
    hit = HitKey.from_dict(_hit())
    assert hit.to_dict() == _hit()
    assert MediaScope.from_dict({"kind": "WINDOW", "hit": _hit()}) != MediaScope.from_dict({"kind": "WINDOW", "hit": {**_hit(), "occurrence_id": "occ-2"}})
    assert MediaScope.from_dict({"kind": "WINDOW", "hit": _hit()}) != MediaScope.from_dict({"kind": "WINDOW", "hit": {**_hit(), "stream_index": 1}})
    assert MediaScope.from_dict({"kind": "WINDOW", "hit": _hit()}) != MediaScope.from_dict({"kind": "WINDOW", "hit": {**_hit(), "window_fingerprint": "9" * 64}})
    assert hit.start_pts == -4


def test_shared_integer_fields_use_signed_int64_without_coercion():
    minimum, maximum = -(1 << 63), (1 << 63) - 1
    assert MediaSample.from_dict({**_sample(minimum), "pts": minimum}).pts == minimum
    assert MediaSample.from_dict({**_sample(maximum), "pts": maximum}).pts == maximum
    assert MediaSample.from_dict({**_sample(0), "timebase_num": maximum, "timebase_den": maximum}).timebase_num == maximum
    assert MediaScope.from_dict({"kind": "SOURCE", "source": {**_source(), "stream_index": maximum}}).source.stream_index == maximum
    assert HitKey.from_dict({**_hit(), "expected_ordinal": maximum, "stream_index": maximum, "timebase_num": maximum, "timebase_den": maximum}).expected_ordinal == maximum
    assert HitKey.from_dict({**_hit(), "start_pts": minimum, "end_pts_exclusive": 0}).start_pts == minimum
    assert HitKey.from_dict({**_hit(), "start_pts": maximum - 1, "end_pts_exclusive": maximum}).end_pts_exclusive == maximum
    assert MediaSample.from_dict({**_sample(0), "requested_position": {"numerator": minimum, "denominator": maximum}}).requested_position == {"numerator": minimum, "denominator": maximum}

    integer_fields = [
        lambda n: MediaScope.from_dict({"kind": "SOURCE", "source": {**_source(), "stream_index": n}}),
        lambda n: HitKey.from_dict({**_hit(), "expected_ordinal": n}),
        lambda n: HitKey.from_dict({**_hit(), "stream_index": n}),
        lambda n: HitKey.from_dict({**_hit(), "start_pts": n}),
        lambda n: HitKey.from_dict({**_hit(), "end_pts_exclusive": n}),
        lambda n: HitKey.from_dict({**_hit(), "timebase_num": n}),
        lambda n: HitKey.from_dict({**_hit(), "timebase_den": n}),
        lambda n: MediaSample.from_dict({**_sample(0), "pts": n}),
        lambda n: MediaSample.from_dict({**_sample(0), "timebase_num": n}),
        lambda n: MediaSample.from_dict({**_sample(0), "timebase_den": n}),
        lambda n: MediaSample.from_dict({**_sample(0), "byte_length": n}),
        lambda n: MediaSample.from_dict({**_sample(0), "width": n}),
        lambda n: MediaSample.from_dict({**_sample(0), "height": n}),
    ]
    for parse in integer_fields:
        for outside in (minimum - 1, maximum + 1, True):
            with pytest.raises(ValueError):
                parse(outside)
    for requested in ({"numerator": minimum - 1}, {"denominator": maximum + 1}):
        with pytest.raises(ValueError):
            MediaSample.from_dict({**_sample(0), "requested_position": requested})
    with pytest.raises(ValueError):
        HitKey.from_dict({**_hit(), "start_pts": 10, "end_pts_exclusive": 10})
    with pytest.raises(ValueError):
        HitKey.from_dict({**_hit(), "timebase_num": 0})
    with pytest.raises(ValueError):
        HitKey.from_dict({**_hit(), "timebase_den": -1})
    for field in ("timebase_num", "timebase_den"):
        for invalid_timebase in (0, -1):
            with pytest.raises(ValueError):
                MediaSample.from_dict({**_sample(0), field: invalid_timebase})
    with pytest.raises(ValueError):
        HitKey.from_dict({**_hit(), "start_pts": 11, "end_pts_exclusive": 10})
    with pytest.raises(ValueError):
        MediaSample.from_dict({**_sample(0), "width": maximum, "height": maximum})


def test_sample_limits_and_half_open_time():
    good = MediaSample.from_dict(_sample(-1))
    assert good.pts == -1
    root = Path(__file__).resolve().parents[3]
    fixture = json.loads((root / "tests/contracts/bridge_wire/ui04_media_manifest_ready.json").read_text())
    fixture_scope = MediaScope.from_dict(fixture["scope"])
    fixture_sample = MediaSample.from_dict(fixture["sample"])
    assert fixture_sample.to_dict() == fixture["sample"]
    fixture_sample.validate_for_scope(fixture_scope)
    with pytest.raises(ValueError):
        MediaSample.from_dict({**_sample(True), "pts": True})
    with pytest.raises(ValueError):
        MediaSample.from_dict({**_sample(0), "timebase_den": 0})
    with pytest.raises(ValueError):
        MediaSample.from_dict({**_sample(0), "mystery": 1})
    window = MediaScope.from_dict({"kind": "WINDOW", "hit": _hit()})
    at_end = MediaSample.from_dict({**_sample(10), "pts": 10})
    with pytest.raises(ValueError):
        at_end.validate_for_scope(window)
    with pytest.raises(ValueError):
        MediaSample.from_dict({**_sample(0), "byte_length": 40961})
    with pytest.raises(ValueError):
        MediaSample.from_dict({**_sample(0), "width": 1001, "height": 1000})


def test_choose_cover_is_middle_admitted_sample():
    samples = tuple(MediaSample.from_dict(_sample(i, sample_id=f"s{i}")) for i in range(4))
    assert choose_cover(samples).sample_id == "s1"
    assert choose_cover(()) is None
