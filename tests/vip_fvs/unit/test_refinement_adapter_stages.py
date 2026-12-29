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
from vip_fvs.refinement_adapter import RefinementRefusal, refine_requested_candidate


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


class _StubTimeBase:
    def __init__(self, num: int, den: int) -> None:
        self.num = num
        self.den = den


class _StubStreamIdentityUnproven(ValueError):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _build_container_module(spec: _StubSpec, events: list[str]) -> types.ModuleType:
    container = types.ModuleType("gate3.container")
    container.EXPLICIT_SELECTION_DERIVATION = "explicitly_selected_trak_ordinal"
    container.parse_iso_bmff_timing = lambda path, selected_stream_index=None: _stub_parse(
        spec, events, path, selected_stream_index
    )
    return container


def _stub_parse(
    spec: _StubSpec,
    events: list[str],
    path: Path,
    selected_stream_index: int | None,
) -> dict[str, Any]:
    events.append("parse")
    if spec.on_parse is not None:
        spec.on_parse(path, selected_stream_index)
    if spec.parse_error is not None:
        raise spec.parse_error
    return dict(spec.measured)


def _stub_refine(
    spec: _StubSpec,
    events: list[str],
    call: tuple[Any, tuple[int, int], dict[str, Any]],
) -> dict[str, Any]:
    table, requested, kwargs = call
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


def _build_refinement_module(spec: _StubSpec, events: list[str]) -> types.ModuleType:
    refinement = types.ModuleType("gate3.refinement")
    refinement.refine = lambda table, requested, **kwargs: _stub_refine(
        spec, events, (table, requested, kwargs)
    )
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


class _StubPtsTable:
    error: Exception | None = None

    def __init__(self, time_base: Any, ticks: tuple[int, ...]) -> None:
        if self.error is not None:
            raise self.error
        self.time_base = time_base
        self.ticks = ticks

    def is_boundary_member(self, tick: int) -> bool:
        return tick in self.ticks


def _build_pts_and_rational_modules(spec: _StubSpec) -> tuple[types.ModuleType, types.ModuleType]:
    pts = types.ModuleType("gate3.pts")
    pts.PtsTable = type("PtsTable", (_StubPtsTable,), {"error": spec.pts_table_error})
    rational = types.ModuleType("gate3.rational")
    rational.TimeBase = _StubTimeBase
    return pts, rational


def _stub_require_identity(spec: _StubSpec, events: list[str]) -> Any:
    events.append("identity")
    if spec.identity_error is not None:
        raise _StubStreamIdentityUnproven(str(spec.identity_error))
    return spec.identity_result


def _build_identity_modules(
    spec: _StubSpec, events: list[str]
) -> tuple[types.ModuleType, types.ModuleType]:
    stream_identity = types.ModuleType("gate3.stream_identity")
    stream_identity.StreamIdentityUnproven = _StubStreamIdentityUnproven
    identity_gate = types.ModuleType("vip_fvs.stream_identity_gate")
    identity_gate.require_bound_stream_identity = lambda **kwargs: _stub_require_identity(
        spec, events
    )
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


def _measured(digest: str, **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "media_timescale": 1000,
        "pts_ticks": (0, 40, 80),
        "stream_index": 0,
        "source_bytes_sha256": digest,
    }
    payload.update(overrides)
    return payload


def _expect_refusal(
    env: tuple[Path, pytest.MonkeyPatch],
    spec: _StubSpec,
    expected_match: str,
    *,
    selected_stream_index: int = 0,
) -> list[str]:
    tmp_path, monkeypatch = env
    source, digest = _make_source(tmp_path)
    if spec.measured.get("source_bytes_sha256") == "<SOURCE_DIGEST>":
        spec.measured["source_bytes_sha256"] = digest
    events = _install_stubs(monkeypatch, spec)
    req = _make_request(source, digest, selected_stream_index=selected_stream_index)
    with pytest.raises(RefinementRefusal, match=expected_match):
        refine_requested_candidate(req, _hit(source, digest))
    return events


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

    with pytest.raises(
        RefinementRefusal, match=r"^named source digest does not match refinement request$"
    ):
        refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert seen == [source]
    assert events == []


@pytest.mark.parametrize(
    "case",
    [
        (
            _StubSpec(validation={"disposition": "REJECTED", "reason_codes": ["R1", "R2"]}),
            r"^Gate-3 ingress rejected candidate: R1,R2$",
            ["ingress"],
        ),
        (
            _StubSpec(validation={"disposition": "ADMITTED", "record": "not-a-mapping"}),
            r"^semantic candidate must remain MATCHED and non-binding$",
            ["ingress"],
        ),
        (
            _StubSpec(
                validation={
                    "disposition": "ADMITTED",
                    "record": {"evidence_class": "MEASURED", "binding_eligible": False},
                }
            ),
            r"^semantic candidate must remain MATCHED and non-binding$",
            ["ingress"],
        ),
        (
            _StubSpec(
                validation={
                    "disposition": "ADMITTED",
                    "record": {"evidence_class": "MATCHED", "binding_eligible": True},
                }
            ),
            r"^semantic candidate must remain MATCHED and non-binding$",
            ["ingress"],
        ),
        (
            _StubSpec(
                validation={
                    "disposition": "ADMITTED",
                    "record": {"evidence_class": "MATCHED", "binding_eligible": 0},
                }
            ),
            r"^semantic candidate must remain MATCHED and non-binding$",
            ["ingress"],
        ),
        (
            _StubSpec(parse_error=OSError("io fail")),
            r"^named source timing could not be measured$",
            ["ingress", "parse"],
        ),
        (
            _StubSpec(parse_error=ValueError("bad moov")),
            r"^named source timing could not be measured$",
            ["ingress", "parse"],
        ),
        (
            _StubSpec(on_parse=lambda path, _idx: path.write_bytes(b"mutated-during-parse")),
            r"^source changed during refinement$",
            ["ingress", "parse"],
        ),
        (
            _StubSpec(pts_table_error=ValueError("unsorted")),
            r"^measured source PTS table is invalid$",
            ["ingress", "parse"],
        ),
        (
            _StubSpec(
                binding_eligible=False,
                refinement_record={"evidence_class": "MATCHED", "blocked": "rate-mismatch"},
            ),
            r"^Gate-3 refinement is not binding-eligible: rate-mismatch$",
            ["ingress", "parse", "refine"],
        ),
        (
            _StubSpec(binding_eligible=False, refinement_record={"evidence_class": "MATCHED"}),
            r"^Gate-3 refinement is not binding-eligible: authority predicate refused$",
            ["ingress", "parse", "refine"],
        ),
        (
            _StubSpec(binding_eligible=True, refinement_record={"evidence_class": "MATCHED"}),
            r"^binding-eligible refinement lacks MEASURED evidence class$",
            ["ingress", "parse", "refine"],
        ),
    ],
)
def test_stage_refusal_contracts_and_event_ordering(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: tuple[_StubSpec, str, list[str]],
) -> None:
    spec, expected, expected_events = case
    events = _expect_refusal((tmp_path, monkeypatch), spec, expected)
    assert events == expected_events


@pytest.mark.parametrize(
    "case",
    [
        (
            {
                "source_bytes_sha256": 123,
                "stream_identity_derivation": "explicitly_selected_trak_ordinal",
                "stream_count": 2,
            },
            0,
            r"^measured source digest does not match refinement request$",
        ),
        (
            {
                "source_bytes_sha256": True,
                "stream_identity_derivation": "explicitly_selected_trak_ordinal",
                "stream_count": 2,
            },
            0,
            r"^measured source digest does not match refinement request$",
        ),
        (
            {
                "source_bytes_sha256": "0" * 64,
                "stream_identity_derivation": "explicitly_selected_trak_ordinal",
                "stream_count": 2,
            },
            0,
            r"^measured source digest does not match refinement request$",
        ),
        ({"stream_index": False}, 0, r"^measured stream does not match requested stream$"),
        ({"stream_index": True}, 1, r"^measured stream does not match requested stream$"),
        ({"stream_index": "0"}, 0, r"^measured stream does not match requested stream$"),
        ({"stream_index": 1}, 0, r"^measured stream does not match requested stream$"),
        ({"media_timescale": True}, 0, r"^measured media timebase is invalid$"),
        ({"media_timescale": False}, 0, r"^measured media timebase is invalid$"),
        ({"media_timescale": 0}, 0, r"^measured media timebase is invalid$"),
        ({"media_timescale": -1000}, 0, r"^measured media timebase is invalid$"),
        ({"media_timescale": 1000.0}, 0, r"^measured media timebase is invalid$"),
        ({"media_timescale": None}, 0, r"^measured media timebase is invalid$"),
        (
            {"media_timescale": 90_000, "pts_ticks": "invalid-not-a-sequence"},
            0,
            r"^declared expected timebase contradicts measured source timebase$",
        ),
        ({"pts_ticks": None}, 0, r"^measured source PTS table must contain exact integers$"),
        ({"pts_ticks": "0,40,80"}, 0, r"^measured source PTS table must contain exact integers$"),
        (
            {"pts_ticks": (False, 40, 80)},
            0,
            r"^measured source PTS table must contain exact integers$",
        ),
        (
            {"pts_ticks": [0, True, 80]},
            0,
            r"^measured source PTS table must contain exact integers$",
        ),
        (
            {"pts_ticks": (0, 40.0, 80)},
            0,
            r"^measured source PTS table must contain exact integers$",
        ),
        (
            {"pts_ticks": (0, 80, 120)},
            0,
            r"^requested start endpoint is not a measured source PTS$",
        ),
    ],
)
def test_measured_payload_validation_and_ordering(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: tuple[dict[str, Any], int, str],
) -> None:
    overrides, selected, expected = case
    spec = _StubSpec(measured=_measured("<SOURCE_DIGEST>", **overrides))
    events = _expect_refusal(
        (tmp_path, monkeypatch),
        spec,
        expected,
        selected_stream_index=selected,
    )
    assert events == ["ingress", "parse"]


@pytest.mark.parametrize(
    ("identity_kwargs", "expected"),
    [
        (
            {"identity_error": ValueError("PROBE-MISSING")},
            r"^stream identity is unproven: PROBE-MISSING$",
        ),
        (
            {"identity_result": types.SimpleNamespace(state="REFUSED", reason="MISMATCHED-TRACK")},
            r"^stream identity is unproven: MISMATCHED-TRACK$",
        ),
        (
            {"identity_result": types.SimpleNamespace(state="REFUSED", reason=None)},
            r"^stream identity is unproven: BOUND-EVIDENCE-UNAVAILABLE$",
        ),
    ],
)
def test_multistream_identity_refusal_paths_precede_stream_index_check(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    identity_kwargs: dict[str, Any],
    expected: str,
) -> None:
    measured = _measured(
        "<SOURCE_DIGEST>",
        stream_index=99,
        stream_identity_derivation="explicitly_selected_trak_ordinal",
        stream_count=2,
    )
    spec = _StubSpec(measured=measured, **identity_kwargs)
    events = _expect_refusal((tmp_path, monkeypatch), spec, expected)
    assert events == ["ingress", "parse", "identity"]


@pytest.mark.parametrize(
    "case",
    [
        ({}, {}, ["ingress", "parse", "refine"]),
        (
            {
                "source_bytes_sha256": "<SOURCE_DIGEST>",
                "stream_identity_derivation": "explicitly_selected_trak_ordinal",
                "stream_count": 2,
            },
            {"identity_result": types.SimpleNamespace(state="PROVEN", reason=None)},
            ["ingress", "parse", "identity", "refine"],
        ),
        (
            {
                "source_bytes_sha256": "<SOURCE_DIGEST>",
                "stream_identity_derivation": "explicitly_selected_trak_ordinal",
                "stream_count": True,
            },
            {"identity_error": ValueError("SHOULD-NOT-RUN")},
            ["ingress", "parse", "refine"],
        ),
    ],
)
def test_success_paths_preserve_legacy_digest_proven_identity_and_bool_guard(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: tuple[dict[str, Any], dict[str, Any], list[str]],
) -> None:
    measured_overrides, identity_kwargs, expected_events = case
    source, digest = _make_source(tmp_path)
    measured: dict[str, Any] = {
        "media_timescale": 1000,
        "pts_ticks": (0, 40, 80),
        "stream_index": 0,
        **measured_overrides,
    }
    if measured.get("source_bytes_sha256") == "<SOURCE_DIGEST>":
        measured["source_bytes_sha256"] = digest
    events = _install_stubs(monkeypatch, _StubSpec(measured=measured, **identity_kwargs))

    result = refine_requested_candidate(_make_request(source, digest), _hit(source, digest))
    assert result.binding_eligible is True
    assert result.source_digest_before == result.source_digest_after == digest
    assert events == expected_events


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
