"""Contract, canonical serialization, and refusal-ordering tests for preview receipts."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Callable

import pytest

from tests.vip_fvs.unit._real_preview_test_support import (
    make_failed_real_record,
    make_succeeded_fixture_record,
    make_succeeded_real_record,
)
from vip_fvs.real_preview_receipt import (
    FixturePreviewReceipt,
    RealPreviewReceipt,
    fixture_receipt_digest,
    load_fixture_preview_receipt,
    load_real_preview_receipt,
    receipt_digest,
    save_fixture_preview_receipt,
    save_real_preview_receipt,
)


def test_canonical_digest_is_invariant_under_key_permutation_and_strict_on_disk(
    tmp_path: Path,
) -> None:
    original = make_failed_real_record()
    reversed_record = dict(reversed(list(original.items())))
    r1 = RealPreviewReceipt.create(original)
    r2 = RealPreviewReceipt.create(reversed_record)
    assert r1.record_digest == r2.record_digest == receipt_digest(original)

    saved = save_real_preview_receipt(r1, tmp_path / "canonical.json")
    raw = saved.read_bytes()
    assert raw.endswith(b"\n")
    assert raw[:-1].find(b"\n") == -1

    non_canonical = tmp_path / "pretty.json"
    non_canonical.write_text(json.dumps(r1.to_record(), indent=2) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="canonical encoding mismatch"):
        load_real_preview_receipt(non_canonical)

    no_newline = tmp_path / "no-lf.json"
    no_newline.write_bytes(raw[:-1])
    with pytest.raises(ValueError, match="canonical sealed JSON"):
        load_real_preview_receipt(no_newline)


def test_real_and_fixture_receipt_types_remain_strictly_disjoint(tmp_path: Path) -> None:
    real_inst = RealPreviewReceipt.create(make_failed_real_record())
    fix_inst = FixturePreviewReceipt.create(
        make_succeeded_fixture_record(tmp_path), authorized_output_root=tmp_path
    )
    assert not isinstance(real_inst, FixturePreviewReceipt)
    assert not isinstance(fix_inst, RealPreviewReceipt)
    assert fix_inst.record_digest == fixture_receipt_digest(fix_inst.record)

    with pytest.raises(TypeError, match="RealPreviewReceipt"):
        save_real_preview_receipt(fix_inst, tmp_path / "wrong.json", authorized_output_root=tmp_path)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="fixture preview receipt required"):
        save_fixture_preview_receipt(real_inst, tmp_path / "wrong.json")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "mutator,expected_pattern",
    [
        (lambda r: (r.pop("tooling"), r.update(schema="bad")), "fields mismatch"),
        (lambda r: r.update(schema="bad", receipt_id="", status="BAD"), "unexpected real preview receipt identity"),
        (lambda r: r.update(receipt_id="  ", status="BAD"), "receipt_id must be non-empty"),
        (lambda r: r.update(status="UNKNOWN", production_eligible=True), "invalid preview status"),
        (lambda r: r.update(production_eligible=0, source=[]), "cannot grant production/export authority"),
        (lambda r: r.update(export_eligible=1, lifecycle=[]), "cannot grant production/export authority"),
        (lambda r: (r["verifier"].update(evidence_class="SYNTH", status="BAD")), "MEASURED evidence"),
        (lambda r: (r["technical_qc"].update(status="BAD"), r.update(tooling={})), "technical_qc.status is not schema-compatible"),
        (lambda r: (r["authorization"].update(scope="PROD"), r.update(NOT_OBSERVED=[])), "invalid preview authorization scope"),
        (lambda r: (r.update(NOT_OBSERVED=[]), r["source"].update(source_sha256="bad")), "NOT_OBSERVED"),
        (lambda r: (r["source"].update(source_sha256="A" * 64), r["source"].update(source_byte_count=-1)), "source.source_sha256 must be a SHA-256"),
        (lambda r: r["source"].update(source_byte_count=True), "source.source_byte_count must be a non-negative integer"),
        (lambda r: r["preview"].update(source_start_pts=-1), "preview.source_start_pts must be a non-negative integer"),
        (lambda r: r["source"]["timebase"].update(den=-30), "timebase must be positive integers"),
        (lambda r: r.update(NOT_OBSERVED=[{"m3": "claim"}]), "contains non-preview claim"),
    ],
)
def test_real_receipt_compound_refusal_ordering(
    mutator: Callable[[dict[str, Any]], Any],
    expected_pattern: str,
) -> None:
    record = copy.deepcopy(make_failed_real_record())
    mutator(record)
    with pytest.raises(ValueError, match=expected_pattern):
        RealPreviewReceipt.create(record)


def test_succeeded_receipt_requires_distinct_verifier_and_qc_files_and_preserves_ntsc_pts(
    tmp_path: Path,
) -> None:
    record = make_succeeded_real_record(tmp_path)
    sealed = RealPreviewReceipt.create(record, authorized_output_root=tmp_path)
    assert sealed.record["source"]["timebase"] == {"num": 1001, "den": 30000}
    assert sealed.record["preview"]["source_start_pts"] == 1001
    assert sealed.record["preview"]["source_end_pts"] == 4004

    collided = copy.deepcopy(record)
    collided["technical_qc"]["artifact_ref"] = collided["verifier"]["artifact_ref"]
    collided["technical_qc"]["digest"] = collided["verifier"]["digest"]
    with pytest.raises(ValueError, match="distinct files"):
        RealPreviewReceipt.create(collided, authorized_output_root=tmp_path)


@pytest.mark.parametrize(
    "mutator,expected_pattern",
    [
        (lambda r: r["preview"].update(source_byte_count_before=1), "source byte-count mismatch"),
        (lambda r: r["preview"].update(source_sha256_after="f" * 64), "source digest mismatch"),
        (lambda r: r["verifier"].update(evidence_class="APPROX"), "verifier evidence_class must be MEASURED"),
        (lambda r: r["technical_qc"].update(status="UNKNOWN"), "invalid fixture preview technical_qc status"),
        (lambda r: r["lifecycle"].update(refinement_id=" "), "lifecycle.refinement_id must be non-empty"),
    ],
)
def test_fixture_receipt_validation_guards_source_and_evidence_integrity(
    tmp_path: Path,
    mutator: Callable[[dict[str, Any]], Any],
    expected_pattern: str,
) -> None:
    record = make_succeeded_fixture_record(tmp_path)
    mutator(record)
    with pytest.raises(ValueError, match=expected_pattern):
        FixturePreviewReceipt.create(record, authorized_output_root=tmp_path)


def test_fixture_receipt_save_and_load_enforces_output_root_containment(tmp_path: Path) -> None:
    out_root = tmp_path / "authorized"
    receipt = FixturePreviewReceipt.create(
        make_succeeded_fixture_record(out_root), authorized_output_root=out_root
    )
    outside = tmp_path / "outside-fixture.json"
    with pytest.raises(ValueError, match="outside authorized output root"):
        save_fixture_preview_receipt(receipt, outside, authorized_output_root=out_root)

    inside = save_fixture_preview_receipt(
        receipt, out_root / "fixture-receipt.json", authorized_output_root=out_root
    )
    other_root = tmp_path / "other"
    other_root.mkdir()
    with pytest.raises(ValueError, match="outside authorized output root"):
        load_fixture_preview_receipt(inside, authorized_output_root=other_root)
