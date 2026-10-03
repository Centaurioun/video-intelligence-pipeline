from __future__ import annotations

import hashlib
import sys
import types

import pytest

from gate3.refinement_request import RefinementRequest
from vip_fvs.refinement_adapter import (
    RefinementRefusal,
    refine_requested_candidate,
    refine_retrieval_candidate,
)


def _fake_gate3(monkeypatch, *, binding=True, measured_stream=None, measured_ticks=None):
    container = types.ModuleType("gate3.container")
    container.parse_iso_bmff_timing = lambda path, selected_stream_index=None: {
        "media_timescale": 1000,
        "pts_ticks": (0, 779, 2048, 3072) if measured_ticks is None else measured_ticks,
        "stream_index": (0 if selected_stream_index is None else selected_stream_index)
        if measured_stream is None else measured_stream,
    }
    ingress = types.ModuleType("gate3.ingress")
    ingress.validate_candidate = lambda raw, **kwargs: {
        "disposition": "ADMITTED", "reason_codes": [], "downgrades": [],
        "record": {**raw, "binding_eligible": False},
    }
    pts = types.ModuleType("gate3.pts")
    class PtsTable:
        def __init__(self, time_base, ticks):
            self.time_base, self.ticks = time_base, ticks
        def is_boundary_member(self, tick):
            return tick in self.ticks
    pts.PtsTable = PtsTable
    rational = types.ModuleType("gate3.rational")
    class TimeBase:
        def __init__(self, num, den): self.num, self.den = num, den
    rational.TimeBase = TimeBase
    refinement = types.ModuleType("gate3.refinement")
    calls = {}
    def refine(table, requested, **kwargs):
        calls.setdefault("refinements", []).append((table, requested, kwargs))
        calls["table"], calls["requested"], calls["kwargs"] = table, requested, kwargs
        return {"evidence_class": "MEASURED", "time_domain": "source_pts",
                "start_ticks": requested[0], "end_ticks": requested[1],
                "request_identity": kwargs.get("request_identity")}
    refinement.refine = refine
    refinement.is_binding_eligible = lambda record: binding
    gate3 = types.ModuleType("gate3")
    for name, module in (("container", container), ("ingress", ingress),
                         ("pts", pts), ("rational", rational), ("refinement", refinement)):
        setattr(gate3, name, module)
        monkeypatch.setitem(sys.modules, "gate3." + name, module)
    monkeypatch.setitem(sys.modules, "gate3", gate3)
    return calls


def _hit(path, digest):
    return {"source_path": str(path), "source_sha256": digest, "pts": 779,
            "timebase_num": 1, "timebase_den": 1000, "rank": 1, "score": .9}


def _request(path, digest, **overrides):
    values = {
        "request_id": "request-1",
        "candidate_assertion_ref": "assertion-1",
        "source_revision_id": "rev-local-1",
        "source_locator": str(path),
        "expected_source_sha256": digest,
        "selected_stream_index": 0,
        "requested_start_pts": 779,
        "requested_end_pts": 2048,
        "producer_attempt_id": "attempt-1",
        "idempotency_key": "stage-key-1",
        "expected_timebase": (1, 1000),
    }
    values.update(overrides)
    return RefinementRequest(**values)


def test_request_path_binds_request_and_keeps_candidate_non_binding(tmp_path, monkeypatch):
    calls = _fake_gate3(monkeypatch)
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic-source")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()

    result = refine_requested_candidate(
        _request(source, digest), _hit(source, digest),
    )

    assert result.candidate["assertion_id"] == "assertion-1"
    assert result.candidate["evidence_class"] == "MATCHED"
    assert result.candidate["binding_eligible"] is False
    assert result.measured_refinement["evidence_class"] == "MEASURED"
    assert result.binding_eligible is True
    identity = calls["kwargs"]["request_identity"]
    assert identity["request_id"] == "request-1"
    assert identity["candidate_assertion_ref"] == "assertion-1"
    assert identity["idempotency_key"] == "stage-key-1"
    assert len(identity["request_digest"]) == 64


def test_request_path_requires_matching_source_digest(tmp_path, monkeypatch):
    _fake_gate3(monkeypatch)
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic-source")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    request = _request(source, digest)

    with pytest.raises(RefinementRefusal, match="digest"):
        refine_requested_candidate(request, _hit(source, "0" * 64))


def test_compatibility_wrapper_requires_expected_source_digest(tmp_path, monkeypatch):
    _fake_gate3(monkeypatch)
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic-source")
    hit = {"source_path": str(source), "pts": 779}

    with pytest.raises(RefinementRefusal, match="expected source digest"):
        refine_retrieval_candidate(hit, source_revision_id="rev-1", requested_pts=(779, 2048))


def test_request_path_refuses_symlink_even_when_target_digest_matches(tmp_path, monkeypatch):
    calls = _fake_gate3(monkeypatch)
    target = tmp_path / "target.mp4"
    target.write_bytes(b"synthetic-source")
    link = tmp_path / "source.mp4"
    link.symlink_to(target)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()

    with pytest.raises(RefinementRefusal, match="regular file|symlink"):
        refine_requested_candidate(_request(link, digest), _hit(link, digest))
    assert "requested" not in calls


@pytest.mark.parametrize("source_kind", ["directory", "unavailable"])
def test_request_path_requires_named_regular_file(tmp_path, monkeypatch, source_kind):
    calls = _fake_gate3(monkeypatch)
    source = tmp_path / "source.mp4"
    if source_kind == "directory":
        source.mkdir()
    digest = hashlib.sha256(b"some-source").hexdigest()

    with pytest.raises(RefinementRefusal, match="regular file|symlink|unavailable"):
        refine_requested_candidate(_request(source, digest), _hit(source, digest))
    assert "requested" not in calls


def test_request_path_refuses_declared_timebase_contradiction(tmp_path, monkeypatch):
    calls = _fake_gate3(monkeypatch)
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic-source")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()

    with pytest.raises(RefinementRefusal, match="timebase"):
        refine_requested_candidate(
            _request(source, digest, expected_timebase=(1, 25)),
            _hit(source, digest),
        )
    assert "requested" not in calls


def test_request_path_refuses_measured_stream_mismatch(tmp_path, monkeypatch):
    calls = _fake_gate3(monkeypatch, measured_stream=0)
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic-source")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()

    with pytest.raises(RefinementRefusal, match="stream"):
        refine_requested_candidate(
            _request(source, digest, selected_stream_index=1), _hit(source, digest),
        )
    assert "requested" not in calls


def test_request_path_refuses_unmeasured_start_endpoint(tmp_path, monkeypatch):
    calls = _fake_gate3(monkeypatch)
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic-source")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()

    with pytest.raises(RefinementRefusal, match="endpoint"):
        refine_requested_candidate(
            _request(source, digest, requested_start_pts=780), _hit(source, digest),
        )
    assert "requested" not in calls


@pytest.mark.parametrize("ticks", [(0, 779.0, 2048), (0, 779, True, 2048)])
def test_request_path_refuses_coerced_measured_pts(tmp_path, monkeypatch, ticks):
    calls = _fake_gate3(monkeypatch, measured_ticks=ticks)
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic-source")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()

    with pytest.raises(RefinementRefusal, match="exact integers"):
        refine_requested_candidate(_request(source, digest), _hit(source, digest))
    assert "requested" not in calls


def test_request_identity_distinguishes_changed_request_and_is_repeatable(tmp_path, monkeypatch):
    calls = _fake_gate3(monkeypatch)
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic-source")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    original = _request(source, digest)
    changed = _request(source, digest, requested_start_pts=0)

    refine_requested_candidate(original, _hit(source, digest))
    original_digest = calls["kwargs"]["request_identity"]["request_digest"]
    refine_requested_candidate(original, _hit(source, digest))
    repeated_digest = calls["kwargs"]["request_identity"]["request_digest"]
    refine_requested_candidate(changed, _hit(source, digest))
    changed_digest = calls["kwargs"]["request_identity"]["request_digest"]

    assert original_digest == repeated_digest
    assert original_digest != changed_digest


def test_request_path_refuses_source_changed_during_refinement(tmp_path, monkeypatch):
    calls = _fake_gate3(monkeypatch)
    source = tmp_path / "source.mp4"
    source.write_bytes(b"before")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    refinement = sys.modules["gate3.refinement"]
    def mutate_after_refine(table, requested, **kwargs):
        calls["table"] = table
        result = {"evidence_class": "MEASURED", "time_domain": "source_pts",
                  "start_ticks": requested[0], "end_ticks": requested[1],
                  "request_identity": kwargs.get("request_identity")}
        source.write_bytes(b"after")
        return result
    refinement.refine = mutate_after_refine

    with pytest.raises(RefinementRefusal, match="changed"):
        refine_requested_candidate(_request(source, digest), _hit(source, digest))
    assert calls["table"].ticks == (0, 779, 2048, 3072)


def test_real_gate3_refinement_binds_request_and_measured_source_bytes(tmp_path):
    from gate3.fixturegen import build_mp4

    source = tmp_path / "synthetic.mp4"
    source.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    request = _request(source, digest, requested_start_pts=40, requested_end_pts=80)
    candidate = _hit(source, digest)

    result = refine_requested_candidate(request, candidate)
    repeated = refine_requested_candidate(request, candidate)
    changed_request = _request(
        source, digest, request_id="request-2", requested_start_pts=0, requested_end_pts=80,
    )
    changed = refine_requested_candidate(changed_request, candidate)
    measured = result.measured_refinement

    assert result.binding_eligible is True
    assert measured["evidence_class"] == "MEASURED"
    assert measured["attempt_id"] == request.producer_attempt_id
    assert measured["source_revision_id"] == request.source_revision_id
    assert measured["source_content_digest"] == digest
    assert measured["stream_index"] == request.selected_stream_index
    assert measured["time_base"] == {"num": 1, "den": 1000}
    assert measured["evidence_digest"]
    binding = next(
        entry for entry in measured["validation_results"]
        if entry.get("check") == "C2_named_byte_binding"
    )
    assert binding["request_identity"]["request_id"] == request.request_id
    from copy import deepcopy
    from gate3.authority import RECORD_KIND_REFINEMENT, assert_evidence_digest
    tampered = deepcopy(measured)
    tampered_binding = next(
        entry for entry in tampered["validation_results"]
        if entry.get("check") == "C2_named_byte_binding"
    )
    tampered_binding["request_identity"]["request_id"] = "forged-request"
    assert assert_evidence_digest(RECORD_KIND_REFINEMENT, tampered).reason == "AUTHORITY_EVIDENCE_DIGEST_MISMATCH"
    assert measured["refinement_id"] == repeated.measured_refinement["refinement_id"]
    assert measured["refinement_id"] != changed.measured_refinement["refinement_id"]


def test_real_gate3_refuses_unmeasured_end_and_accepts_measured_tail(tmp_path):
    from gate3.fixturegen import build_mp4

    source = tmp_path / "synthetic.mp4"
    source.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    candidate = _hit(source, digest)

    with pytest.raises(RefinementRefusal, match="binding-eligible"):
        refine_requested_candidate(
            _request(source, digest, requested_start_pts=40, requested_end_pts=81), candidate,
        )

    tail = refine_requested_candidate(
        _request(source, digest, requested_start_pts=40, requested_end_pts=120), candidate,
    )
    assert tail.binding_eligible is True
    assert tail.measured_refinement["end_is_stream_tail"] is True
    assert tail.measured_refinement["evidence_class"] == "MEASURED"


def test_semantic_hit_stays_non_binding_and_preserves_integer_pts(tmp_path, monkeypatch):
    calls = _fake_gate3(monkeypatch)
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic-source")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    result = refine_retrieval_candidate(
        _hit(source, digest), source_revision_id="rev-local-1",
        requested_pts=(779, 2048), stream_index=0, attempt_id="a-1",
    )
    assert result.candidate["binding_eligible"] is False
    assert result.measured_refinement["evidence_class"] == "MEASURED"
    assert result.binding_eligible is True
    assert result.source_digest_before == result.source_digest_after == digest
    assert calls["requested"] == (779, 2048)
    assert calls["kwargs"]["time_domain"] == "source_pts"
    assert calls["kwargs"]["precision"] == "source-pts"


def test_replaced_or_mutated_source_is_refused(tmp_path, monkeypatch):
    _fake_gate3(monkeypatch)
    source = tmp_path / "source.mp4"
    source.write_bytes(b"original")
    with pytest.raises(RefinementRefusal, match="digest"):
        refine_retrieval_candidate(
            _hit(source, "0" * 64), source_revision_id="rev-local-1",
            requested_pts=(779, 2048),
        )


def test_nonuniform_pts_are_used_verbatim_never_nominal_fps(tmp_path, monkeypatch):
    calls = _fake_gate3(monkeypatch)
    source = tmp_path / "source.mp4"
    source.write_bytes(b"vfr")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    refine_retrieval_candidate(
        _hit(source, digest), source_revision_id="rev-vfr",
        requested_pts=(779, 2048), declared_rate=25,
    )
    assert calls["table"].ticks == (0, 779, 2048, 3072)
    assert calls["requested"] != (19, 51)
