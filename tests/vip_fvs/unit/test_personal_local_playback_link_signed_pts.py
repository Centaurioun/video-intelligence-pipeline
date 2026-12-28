from __future__ import annotations

import pytest

from vip_fvs.personal_local_video import (
    PersonalLocalContractError,
    build_personal_local_playback_link,
)


I64_MIN = -(1 << 63)
I64_MAX = (1 << 63) - 1


def _hit(*, start: int = -3003, end: int = 6006) -> dict[str, object]:
    return {
        "representation_kind": "VIDEO_WINDOW",
        "source_sha256": "a" * 64,
        "stream_index": 0,
        "start_pts": start,
        "end_pts_exclusive": end,
        "timebase_num": 1,
        "timebase_den": 90_000,
        "occurrence_bindings": [{
            "occurrence_id": "occurrence-1",
            "source_revision_id": "revision-1",
            "source_sha256": "a" * 64,
        }],
    }


def _mapping(hit: dict[str, object], *, start_seconds: float = 0.0,
             end_seconds: float = 0.1) -> dict[str, object]:
    return {
        "source_identity": "occurrence-1",
        "source_revision_id": "revision-1",
        "source_sha256": "a" * 64,
        "stream_index": hit["stream_index"],
        "start_pts": hit["start_pts"],
        "end_pts_exclusive": hit["end_pts_exclusive"],
        "timebase_num": hit["timebase_num"],
        "timebase_den": hit["timebase_den"],
        "player_seek_start_seconds": start_seconds,
        "player_seek_end_seconds": end_seconds,
    }


def test_source_pts_stays_signed_and_seek_is_unavailable_without_player_mapping():
    link = build_personal_local_playback_link(_hit())

    assert (link["start_pts"], link["end_pts_exclusive"]) == (-3003, 6006)
    assert link["seek_available"] is False
    assert link["player_seek_start_seconds"] is None
    assert link["player_seek_end_seconds"] is None


def test_exact_player_mapping_keeps_player_coordinates_separate_from_source_pts():
    hit = _hit()
    link = build_personal_local_playback_link(hit, player_mapping=_mapping(hit))

    assert (link["start_pts"], link["end_pts_exclusive"]) == (-3003, 6006)
    assert link["player_seek_start_seconds"] == 0.0
    assert link["player_seek_end_seconds"] == 0.1
    assert link["seek_available"] is True


@pytest.mark.parametrize(
    "mapping",
    (
        lambda hit: _mapping(hit, start_seconds=-0.01),
        lambda hit: {**_mapping(hit), "start_pts": 0},
        lambda hit: {**_mapping(hit), "source_revision_id": "other-revision"},
    ),
)
def test_inexact_or_negative_player_mapping_stays_unavailable(mapping):
    hit = _hit()
    link = build_personal_local_playback_link(hit, player_mapping=mapping(hit))

    assert link["start_pts"] == -3003
    assert link["seek_available"] is False
    assert link["player_seek_start_seconds"] is None


@pytest.mark.parametrize(
    "hit",
    (
        _hit(start=I64_MIN - 1, end=0),
        _hit(start=I64_MAX, end=I64_MAX + 1),
        _hit(start=True, end=2),
        _hit(start=-1, end=2.0),
    ),
)
def test_playback_projection_rejects_non_i64_or_non_integer_source_pts(hit):
    with pytest.raises(PersonalLocalContractError, match="TEMPORAL_IDENTITY_INVALID"):
        build_personal_local_playback_link(hit)
