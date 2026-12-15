import json
from pathlib import Path
from decimal import Decimal

import pytest

from vip_fvs.media_presentation_contracts import HitKey, MediaSample, MediaScope, choose_cover


def _source():
    return {"catalog_sha256": "a" * 64, "occurrence_id": "occ-1", "source_revision_id": "rev-1", "source_sha256": "b" * 64, "stream_index": 0}


def _hit():
    return {"query_id": "q-1", "query_sha256": "c" * 64, "snapshot_sha256": "d" * 64, "compatibility_sha256": "e" * 64, "generation_id": "g-1", "revision_id": "r-1", "row_id": 1, "expected_ordinal": 2, "window_fingerprint": "f" * 64, "occurrence_id": "occ-1", "source_revision_id": "rev-1", "source_sha256": "b" * 64, "stream_index": 0, "start_pts": -4, "end_pts_exclusive": 10, "timebase_num": 1, "timebase_den": 1000}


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


def test_row_id_matches_producer_nonnegative_int64_identity():
    assert HitKey.from_dict({**_hit(), "row_id": (1 << 63) - 1}).row_id == (1 << 63) - 1
    for invalid in (-1, True, "1", (1 << 63)):
        with pytest.raises(ValueError):
            HitKey.from_dict({**_hit(), "row_id": invalid})


def test_shared_integer_fields_use_signed_int64_without_coercion():
    minimum, maximum = -(1 << 63), (1 << 63) - 1
    assert MediaSample.from_dict({**_sample(minimum), "pts": minimum}).pts == minimum
    assert MediaSample.from_dict({**_sample(maximum), "pts": maximum}).pts == maximum
    assert MediaSample.from_dict({**_sample(0), "timebase_num": maximum, "timebase_den": maximum}).timebase_num == maximum
    assert MediaScope.from_dict({"kind": "SOURCE", "source": {**_source(), "stream_index": maximum}}).source.stream_index == maximum
    assert HitKey.from_dict({**_hit(), "expected_ordinal": maximum, "stream_index": maximum, "timebase_num": maximum, "timebase_den": maximum}).expected_ordinal == maximum
    assert HitKey.from_dict({**_hit(), "start_pts": minimum, "end_pts_exclusive": 0}).start_pts == minimum
    assert HitKey.from_dict({**_hit(), "start_pts": maximum - 1, "end_pts_exclusive": maximum}).end_pts_exclusive == maximum
    beyond_binary64 = 9_007_199_254_740_993
    assert MediaSample.from_dict({**_sample(beyond_binary64), "pts": beyond_binary64}).pts == beyond_binary64
    assert HitKey.from_dict({**_hit(), "start_pts": beyond_binary64, "end_pts_exclusive": beyond_binary64 + 1}).start_pts == beyond_binary64
    assert HitKey.from_dict({**_hit(), "expected_ordinal": beyond_binary64, "stream_index": beyond_binary64}).expected_ordinal == beyond_binary64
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


def test_requested_position_numbers_are_normalized_without_lossy_integer_coercion():
    requested = json.loads(
        '{"integral_decimal":1.0,"integral_exponent":1e0,"fraction":1.25,"fractional_exponent":1.25e1,'
        '"boolean":true,"beyond_binary64_decimal":9007199254740993.0,'
        '"limits":{"min":-9223372036854775808,'
        '"max":9223372036854775807},"beyond_binary64":9007199254740993}',
        parse_float=Decimal,
    )
    normalized = MediaSample.from_dict({**_sample(0), "requested_position": requested})
    assert normalized.requested_position == {
        "integral_decimal": 1,
        "integral_exponent": 1,
        "fraction": 1.25,
        "fractional_exponent": 12.5,
        "boolean": True,
        "beyond_binary64_decimal": 9007199254740993,
        "limits": {"min": -(1 << 63), "max": (1 << 63) - 1},
        "beyond_binary64": 9007199254740993,
    }
    assert type(normalized.requested_position["integral_decimal"]) is int
    assert type(normalized.requested_position["boolean"]) is bool


def test_requested_position_rejects_ambiguous_integer_ranges_and_nonfinite_numbers():
    for token in (
        "9223372036854775808",
        "-9223372036854775809",
        "1e400",
        "-1e400",
    ):
        with pytest.raises(ValueError):
            requested = json.loads("{\"n\":" + token + "}", parse_float=Decimal)
            MediaSample.from_dict({**_sample(0), "requested_position": requested})
    for value in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            MediaSample.from_dict({**_sample(0), "requested_position": {"n": value}})


def test_requested_position_rejects_lossy_decimal_float_projection():
    for token in (
        "0.99999999999999999999999999999999999999",
        "1.00000000000000000000000000000000000001",
        "9007199254740993.5",
        "1e-400",
    ):
        requested = json.loads("{\"n\":" + token + "}", parse_float=Decimal)
        with pytest.raises(ValueError):
            MediaSample.from_dict({**_sample(0), "requested_position": requested})


def test_requested_position_fractional_decimal_round_trip_matches_wire_value():
    requested = json.loads(
        '{"ordinary":[0.1,0.125],"exponent":1.25e1,"fractional_exponent":1.25e-1,"nested":{"ordinary":0.1}}',
        parse_float=Decimal,
    )
    normalized = MediaSample.from_dict({**_sample(0), "requested_position": requested})
    encoded = json.dumps(normalized.to_dict()["requested_position"], separators=(",", ":"))
    decoded = json.loads(encoded, parse_float=Decimal)
    assert decoded == requested


def test_requested_position_rejects_high_precision_fraction_that_wire_float_changes():
    requested = json.loads('{"n":0.123456789012345678901}', parse_float=Decimal)
    with pytest.raises(ValueError):
        MediaSample.from_dict({**_sample(0), "requested_position": requested})


def test_temporal_identity_rejects_fractional_float_values():
    with pytest.raises(ValueError):
        HitKey.from_dict({**_hit(), "start_pts": 1.0})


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
    with pytest.raises(ValueError, match="TIMEBASE"):
        MediaSample.from_dict({**_sample(0), "timebase_num": 2}).validate_for_scope(window)
    with pytest.raises(ValueError):
        MediaSample.from_dict({**_sample(0), "byte_length": 40961})
    with pytest.raises(ValueError):
        MediaSample.from_dict({**_sample(0), "width": 1001, "height": 1000})


def test_nullable_fields_round_trip_explicit_nulls_for_every_media_state():
    root = Path(__file__).resolve().parents[3]
    source = json.loads((root / "tests/contracts/bridge_wire/ui04_media_manifest_ready.json").read_text())["sample"]
    for sample in (source, {**_sample(0), "media_state": "WITHHELD", "derivative_id": None, "artifact_sha256": None, "mime": None, "byte_length": None, "width": None, "height": None}):
        sample = {**sample, "requested_position": None}
        decoded = MediaSample.from_dict(sample)
        encoded = decoded.to_dict()
        assert all(key in encoded for key in MediaSample.FIELDS)
        assert encoded["requested_position"] is None
        assert MediaSample.from_dict(encoded).to_dict() == encoded


def test_requested_position_size_limit_applies_to_all_media_states():
    non_ready = {**_sample(0), "media_state": "WITHHELD", "derivative_id": None, "artifact_sha256": None, "mime": None, "byte_length": None, "width": None, "height": None,
                 "requested_position": {"value": "x" * 1100}}
    with pytest.raises(ValueError):
        MediaSample.from_dict(non_ready)


def test_retained_window_is_not_actionable_before_t9():
    retained = MediaScope.from_dict({"kind": "RETAINED_WINDOW", "selection_id": "selection-1"})
    with pytest.raises(ValueError, match="T9"):
        MediaSample.from_dict(_sample(0)).validate_for_scope(retained)


def test_choose_cover_is_middle_admitted_sample():
    samples = tuple(MediaSample.from_dict(_sample(i, sample_id=f"s{i}")) for i in range(4))
    assert choose_cover(samples).sample_id == "s1"
    assert choose_cover(()) is None
