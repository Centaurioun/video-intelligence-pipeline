"""Supplementary regression coverage for P1 VIDEO_REFERENCE build identity."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from vip_fvs.query_modality import ActivatedReferenceQuery, QueryModality, ReferenceQuery
from vip_fvs.reference_admission import prepare_and_consume_reference_query
from test_video_reference_retrieval import _make_reference_fixture


def _request() -> ActivatedReferenceQuery:
    return ActivatedReferenceQuery(
        modality=QueryModality.VIDEO_REFERENCE,
        reference=ReferenceQuery(
            reference_id="p3-video-reference-9",
            provenance_ref="p3-query-provenance-9",
            source_revision_ref="query-source-revision-9",
        ),
        runtime_identity="a" * 64,
    )


def test_f110_01_a_valid_video_build_spec_consumes_once(tmp_path: Path) -> None:
    fixture = _make_reference_fixture(tmp_path)

    result = prepare_and_consume_reference_query(
        _request(),
        registry=fixture["registry"],
        startup_context=fixture["startup_context"],
        runtime=fixture["runtime"],
    )

    assert result.target_representation == "VIDEO_WINDOW"
    assert result.video_revision_id == fixture["identity"].video_revision_id
    assert result.embedding == (1.0, 0.0)
    assert len(fixture["query_calls"]) == 1
    assert len(fixture["query_calls"][0]) == 1


@pytest.mark.parametrize(
    ("identity_field", "wrong_value", "expected_error"),
    [
        ("expected_generation_id", "f" * 64, "REFERENCE_VIDEO_GENERATION_MISMATCH"),
        ("expected_video_revision_id", "wrong-video-revision", "REFERENCE_VIDEO_REVISION_MISMATCH"),
        ("expected_space_id", "0" * 64, "REFERENCE_VIDEO_SPACE_MISMATCH"),
    ],
    ids=("wrong-generation", "wrong-revision", "wrong-space"),
)
def test_f110_01_bcd_identity_mismatches_refuse_before_encoding(
    tmp_path: Path, identity_field: str, wrong_value: str, expected_error: str
) -> None:
    fixture = _make_reference_fixture(tmp_path)
    startup_context = replace(fixture["startup_context"], **{identity_field: wrong_value})

    with pytest.raises(ValueError, match=expected_error):
        prepare_and_consume_reference_query(
            _request(),
            registry=fixture["registry"],
            startup_context=startup_context,
            runtime=fixture["runtime"],
        )

    assert fixture["query_calls"] == []
