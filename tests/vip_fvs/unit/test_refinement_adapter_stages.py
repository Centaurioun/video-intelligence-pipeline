"""Synthetic characterization tests for refine_requested_candidate stage contracts."""
from __future__ import annotations

import hashlib
import importlib
import sys
import types
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from gate3.refinement_request import RefinementRequest
from vip_fvs import refinement_adapter
from vip_fvs.refinement_adapter import (
    RefinementRefusal,
    refine_requested_candidate,
)


@dataclass
class _StubSpec:
    measured: dict[str, Any] = field(
        default_factory=lambda: {
            "media_timescale": 1000,
            "pts_ticks": (0, 40, 80),
            "stream_index": 0,
        }
    )
    parse_error: Exception | None = None
    on_parse: Any = None
    validation: dict[str, Any] | None = None
    pts_table_error: Exception | None = None
    identity_result: Any = None
    identity_error: Exception | None = None
    refinement_record: dict[str, Any] | None = None
    on_refine: Any = None
    binding_eligible: bool = True


def _build_container_module(spec: _StubSpec, events: list[str]) -> types.ModuleType:
    container = types.ModuleType("gate3.container")
    container.EXPLICIT_SELECTION_DERIVATION = "explicitly_selected_trak_ordinal"

    def parse(path: Path, selected_stream_index: int | None = None) -> dict[str, Any]:
        events.append("parse")
        if spec.on_parse is not None:
            spec.on_parse(path, selected_stream_index)
        if spec.parse_error is not None:
            raise spec.parse_error
        return dict(spec.measured)

    container.parse_iso_bmff_timing = parse
    return container


def _build_refinement_module(spec: _StubSpec, events: list[str]) -> types.ModuleType:
    refinement = types.ModuleType("gate3.refinement")

    def refine(table: Any, requested: tuple[int, int], **kwargs: Any) -> dict[str, Any]:
        events.append("refine")
        if spec.on_refine is not None:
            spec.on_refine(table, requested, kwargs)
        if spec.refinement_record is not None:
            return dict(spec.refinement_record)
        return {
            "evidence_class": "MEASURED",
            "time_domain": "source_pts",
            "start_ticks": requested[0],
            "end_ticks": requested[1],
        }

    refinement.refine = refine
    refinement.is_binding_eligible = lambda record: spec.binding_eligible
    return refinement


def _build_ingress_module(spec: _StubSpec, events: list[str]) -> types.ModuleType:
    ingress = types.ModuleType("gate3.ingress")

    def validate(raw: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        events.append("ingress")
        if spec.validation is not None:
            return dict(spec.validation)
        return {
            "disposition": "ADMITTED",
            "reason_codes": [],
            "record": {**raw, "binding_eligible": False},
        }

    ingress.validate_candidate = validate
    return ingress


def _build_pts_and_rational_modules(spec: _StubSpec) -> tuple[types.ModuleType, types.ModuleType]:
    pts = types.ModuleType("gate3.pts")

    class PtsTable:
        def __init__(self, time_base: Any, ticks: tuple[int, ...]) -> None:
            if spec.pts_table_error is not None:
                raise spec.pts_table_error
            self.time_base = time_base
            self.ticks = ticks

        def is_boundary_member(self, tick: int) -> bool:
            return tick in self.ticks

    pts.PtsTable = PtsTable
    rational = types.ModuleType("gate3.rational")

    class TimeBase:
        def __init__(self, num: int, den: int) -> None:
            self.num = num
            self.den = den

    rational.TimeBase = TimeBase
    return pts, rational


def _build_identity_modules(
    spec: _StubSpec, events: list[str]
) -> tuple[types.ModuleType, types.ModuleType]:
    stream_identity = types.ModuleType("gate3.stream_identity")

    class StreamIdentityUnproven(ValueError):
        def __init__(self, reason: str) -> None:
            super().__init__(reason)
            self.reason = reason

    stream_identity.StreamIdentityUnproven = StreamIdentityUnproven
    identity_gate = types.ModuleType("vip_fvs.stream_identity_gate")

    def require_identity(**kwargs: Any) -> Any:
        events.append("identity")
        if spec.identity_error is not None:
            raise StreamIdentityUnproven(str(spec.identity_error))
        return spec.identity_result

    identity_gate.require_bound_stream_identity = require_identity
    return stream_identity, identity_gate


def _install_stubs(monkeypatch: pytest.MonkeyPatch, spec: _StubSpec | None = None) -> list[str]:
    importlib.import_module("gate3.stream_identity")
    cfg = spec or _StubSpec()
    events: list[str] = []
    container = _build_container_module(cfg, events)
    ingress = _build_ingress_module(cfg, events)
    pts, rational = _build_pts_and_rational_modules(cfg)
    refinement = _build_refinement_module(cfg, events)
    stream_identity, identity_gate = _build_identity_modules(cfg, events)

    gate3 = types.ModuleType("gate3")
    submodules = (
        ("container", container),
        ("ingress", ingress),
        ("pts", pts),
        ("rational", rational),
        ("refinement", refinement),
        ("stream_identity", stream_identity),
    )
    for name, module in submodules:
        setattr(gate3, name, module)
        monkeypatch.setitem(sys.modules, f"gate3.{name}", module)
    monkeypatch.setitem(sys.modules, "gate3", gate3)
    monkeypatch.setitem(sys.modules, "vip_fvs.stream_identity_gate", identity_gate)
    return events


def _make_source(tmp_path: Path, payload: bytes = b"synthetic-bytes") -> tuple[Path, str]:
    path = tmp_path / "clip.mp4"
    path.write_bytes(payload)
    return path, hashlib.sha256(payload).hexdigest()


def _make_request(
    source: Path,
    digest: str,
    *,
    selected_stream_index: int = 0,
    expected_timebase: tuple[int, int] | None = (1, 1000),
) -> RefinementRequest:
    return RefinementRequest(
        request_id="req-1",
        candidate_assertion_ref="cand-1",
        source_revision_id="rev-1",
        source_locator=str(source),
        expected_source_sha256=digest,
        selected_stream_index=selected_stream_index,
        requested_start_pts=40,
        requested_end_pts=80,
        producer_attempt_id="attempt-1",
        idempotency_key="idem-1",
        expected_timebase=expected_timebase,
    )


def _hit(source: Path, digest: str) -> dict[str, Any]:
    return {"source_path": str(source), "source_sha256": digest, "pts": 40}


def test_request_type_check_runs_before_imports_and_digest(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[Path] = []
    monkeypatch.setattr(refinement_adapter, "_sha256", lambda p: calls.append(p) or "0" * 64)
    with pytest.raises(TypeError, match=r"^request must be a RefinementRequest$"):
        refine_requested_candidate({"not": "a-request"}, {})  # type: ignore[arg-type]
    assert calls == []


def test_source_digest_mismatch_refuses_before_ingress_and_uses_sha256_seam(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, digest = _make_source(tmp_path)
    events = _install_stubs(monkeypatch)
    seen: list[Path] = []
    monkeypatch.setattr(refinement_adapter, "_sha256", lambda p: seen.append(p) or "f" * 64)
    req = _make_request(source, digest)

    with pytest.raises(
        RefinementRefusal, match=r"^named source digest does not match refinement request$"
    ):
        refine_requested_candidate(req, _hit(source, digest))
    assert seen == [source]
    assert events == []


def test_ingress_rejected_disposition_includes_reason_codes_before_timing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, digest = _make_source(tmp_path)
    spec = _StubSpec(validation={"disposition": "REJECTED", "reason_codes": ["R1", "R2"]})
    events = _install_stubs(monkeypatch, spec)

    with pytest.raises(RefinementRefusal, match=r"^Gate-3 ingress rejected candidate: R1,R2$"):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress"]


@pytest.mark.parametrize(
    "record",
    [
        "not-a-mapping",
        {"evidence_class": "MEASURED", "binding_eligible": False},
        {"evidence_class": "MATCHED", "binding_eligible": True},
        {"evidence_class": "MATCHED", "binding_eligible": 0},
    ],
)
def test_ingress_admitted_must_remain_matched_and_non_binding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, record: Any
) -> None:
    source, digest = _make_source(tmp_path)
    spec = _StubSpec(validation={"disposition": "ADMITTED", "record": record})
    events = _install_stubs(monkeypatch, spec)

    with pytest.raises(
        RefinementRefusal, match=r"^semantic candidate must remain MATCHED and non-binding$"
    ):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress"]


@pytest.mark.parametrize("error", [OSError("io fail"), ValueError("bad moov")])
def test_timing_parse_error_refuses_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    source, digest = _make_source(tmp_path)
    events = _install_stubs(monkeypatch, _StubSpec(parse_error=error))

    with pytest.raises(RefinementRefusal, match=r"^named source timing could not be measured$"):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress", "parse"]


@pytest.mark.parametrize("bad_digest", [123, True, "0" * 64])
def test_measured_source_digest_type_and_value_checked_before_identity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_digest: Any
) -> None:
    source, digest = _make_source(tmp_path)
    measured = {
        "media_timescale": 1000,
        "pts_ticks": (0, 40, 80),
        "stream_index": 0,
        "source_bytes_sha256": bad_digest,
        "stream_identity_derivation": "explicitly_selected_trak_ordinal",
        "stream_count": 2,
    }
    events = _install_stubs(monkeypatch, _StubSpec(measured=measured))

    with pytest.raises(
        RefinementRefusal, match=r"^measured source digest does not match refinement request$"
    ):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress", "parse"]


def test_legacy_parser_omitting_digest_falls_back_to_sha256_and_detects_mutation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, digest = _make_source(tmp_path)
    spec = _StubSpec(on_parse=lambda path, _idx: path.write_bytes(b"mutated-during-parse"))
    events = _install_stubs(monkeypatch, spec)

    with pytest.raises(RefinementRefusal, match=r"^source changed during refinement$"):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress", "parse"]


def test_legacy_parser_omitting_digest_succeeds_when_bytes_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, digest = _make_source(tmp_path)
    events = _install_stubs(monkeypatch, _StubSpec())

    result = refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert result.binding_eligible is True
    assert result.source_digest_before == result.source_digest_after == digest
    assert events == ["ingress", "parse", "refine"]


def test_multistream_explicit_ordinal_requires_bound_identity_exception_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, digest = _make_source(tmp_path)
    measured = {
        "media_timescale": 1000,
        "pts_ticks": (0, 40, 80),
        "stream_index": 99,
        "source_bytes_sha256": digest,
        "stream_identity_derivation": "explicitly_selected_trak_ordinal",
        "stream_count": 2,
    }
    spec = _StubSpec(measured=measured, identity_error=ValueError("PROBE-MISSING"))
    events = _install_stubs(monkeypatch, spec)

    with pytest.raises(RefinementRefusal, match=r"^stream identity is unproven: PROBE-MISSING$"):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress", "parse", "identity"]


@pytest.mark.parametrize(
    ("reason", "expected"),
    [
        ("MISMATCHED-TRACK", r"^stream identity is unproven: MISMATCHED-TRACK$"),
        (None, r"^stream identity is unproven: BOUND-EVIDENCE-UNAVAILABLE$"),
    ],
)
def test_multistream_non_proven_identity_refuses_with_reason_or_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reason: str | None, expected: str
) -> None:
    source, digest = _make_source(tmp_path)
    measured = {
        "media_timescale": 1000,
        "pts_ticks": (0, 40, 80),
        "stream_index": 0,
        "source_bytes_sha256": digest,
        "stream_identity_derivation": "explicitly_selected_trak_ordinal",
        "stream_count": 2,
    }
    identity_obj = types.SimpleNamespace(state="REFUSED", reason=reason)
    events = _install_stubs(monkeypatch, _StubSpec(measured=measured, identity_result=identity_obj))

    with pytest.raises(RefinementRefusal, match=expected):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress", "parse", "identity"]


def test_multistream_proven_identity_proceeds_to_refinement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, digest = _make_source(tmp_path)
    measured = {
        "media_timescale": 1000,
        "pts_ticks": (0, 40, 80),
        "stream_index": 0,
        "source_bytes_sha256": digest,
        "stream_identity_derivation": "explicitly_selected_trak_ordinal",
        "stream_count": 2,
    }
    identity_obj = types.SimpleNamespace(state="PROVEN", reason=None)
    events = _install_stubs(monkeypatch, _StubSpec(measured=measured, identity_result=identity_obj))

    result = refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert result.binding_eligible is True
    assert events == ["ingress", "parse", "identity", "refine"]


def test_boolean_stream_count_does_not_trigger_multistream_identity_gate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, digest = _make_source(tmp_path)
    measured = {
        "media_timescale": 1000,
        "pts_ticks": (0, 40, 80),
        "stream_index": 0,
        "source_bytes_sha256": digest,
        "stream_identity_derivation": "explicitly_selected_trak_ordinal",
        "stream_count": True,
    }
    events = _install_stubs(
        monkeypatch, _StubSpec(measured=measured, identity_error=ValueError("SHOULD-NOT-RUN"))
    )

    result = refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert result.binding_eligible is True
    assert events == ["ingress", "parse", "refine"]


@pytest.mark.parametrize(("selected", "measured_stream"), [(0, False), (1, True), (0, "0"), (0, 1)])
def test_stream_index_rejects_booleans_and_mismatches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, selected: int, measured_stream: Any
) -> None:
    source, digest = _make_source(tmp_path)
    measured = {
        "media_timescale": 1000,
        "pts_ticks": (0, 40, 80),
        "stream_index": measured_stream,
        "source_bytes_sha256": digest,
    }
    events = _install_stubs(monkeypatch, _StubSpec(measured=measured))
    req = _make_request(source, digest, selected_stream_index=selected)

    with pytest.raises(
        RefinementRefusal, match=r"^measured stream does not match requested stream$"
    ):
        refine_requested_candidate(req, _hit(source, digest))
    assert events == ["ingress", "parse"]


@pytest.mark.parametrize("bad_timescale", [True, False, 0, -1000, 1000.0, None])
def test_media_timescale_rejects_booleans_and_non_positive_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_timescale: Any
) -> None:
    source, digest = _make_source(tmp_path)
    measured = {
        "media_timescale": bad_timescale,
        "pts_ticks": (0, 40, 80),
        "stream_index": 0,
        "source_bytes_sha256": digest,
    }
    events = _install_stubs(monkeypatch, _StubSpec(measured=measured))

    with pytest.raises(RefinementRefusal, match=r"^measured media timebase is invalid$"):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress", "parse"]


def test_expected_timebase_contradiction_refuses_before_pts_validation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, digest = _make_source(tmp_path)
    measured = {
        "media_timescale": 90_000,
        "pts_ticks": "invalid-not-a-sequence",
        "stream_index": 0,
        "source_bytes_sha256": digest,
    }
    events = _install_stubs(monkeypatch, _StubSpec(measured=measured))

    with pytest.raises(
        RefinementRefusal,
        match=r"^declared expected timebase contradicts measured source timebase$",
    ):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress", "parse"]


@pytest.mark.parametrize(
    "bad_ticks",
    [None, "0,40,80", (False, 40, 80), [0, True, 80], (0, 40.0, 80)],
)
def test_pts_ticks_rejects_non_sequences_booleans_and_floats(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_ticks: Any
) -> None:
    source, digest = _make_source(tmp_path)
    measured = {
        "media_timescale": 1000,
        "pts_ticks": bad_ticks,
        "stream_index": 0,
        "source_bytes_sha256": digest,
    }
    events = _install_stubs(monkeypatch, _StubSpec(measured=measured))

    with pytest.raises(
        RefinementRefusal, match=r"^measured source PTS table must contain exact integers$"
    ):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress", "parse"]


def test_pts_table_value_error_and_start_boundary_membership(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, digest = _make_source(tmp_path)
    _install_stubs(monkeypatch, _StubSpec(pts_table_error=ValueError("unsorted")))
    with pytest.raises(RefinementRefusal, match=r"^measured source PTS table is invalid$"):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))

    measured = {
        "media_timescale": 1000,
        "pts_ticks": (0, 80, 120),
        "stream_index": 0,
        "source_bytes_sha256": digest,
    }
    events = _install_stubs(monkeypatch, _StubSpec(measured=measured))
    with pytest.raises(
        RefinementRefusal, match=r"^requested start endpoint is not a measured source PTS$"
    ):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress", "parse"]


def test_post_refinement_mid_run_mutation_runs_before_binding_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, digest = _make_source(tmp_path)
    spec = _StubSpec(
        on_refine=lambda _t, _r, _kw: source.write_bytes(b"changed-during-refine"),
        binding_eligible=False,
        refinement_record={"evidence_class": "MATCHED", "blocked": "would-block"},
    )
    events = _install_stubs(monkeypatch, spec)

    with pytest.raises(RefinementRefusal, match=r"^source changed during refinement$"):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress", "parse", "refine"]


@pytest.mark.parametrize(
    ("record", "expected"),
    [
        (
            {"evidence_class": "MATCHED", "blocked": "rate-mismatch"},
            r"^Gate-3 refinement is not binding-eligible: rate-mismatch$",
        ),
        (
            {"evidence_class": "MATCHED"},
            r"^Gate-3 refinement is not binding-eligible: authority predicate refused$",
        ),
    ],
)
def test_post_refinement_binding_eligibility_refusal_messages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, record: dict[str, Any], expected: str
) -> None:
    source, digest = _make_source(tmp_path)
    spec = _StubSpec(binding_eligible=False, refinement_record=record)
    events = _install_stubs(monkeypatch, spec)

    with pytest.raises(RefinementRefusal, match=expected):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress", "parse", "refine"]


def test_post_refinement_requires_measured_evidence_class(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, digest = _make_source(tmp_path)
    spec = _StubSpec(binding_eligible=True, refinement_record={"evidence_class": "MATCHED"})
    events = _install_stubs(monkeypatch, spec)

    with pytest.raises(
        RefinementRefusal,
        match=r"^binding-eligible refinement lacks MEASURED evidence class$",
    ):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert events == ["ingress", "parse", "refine"]
