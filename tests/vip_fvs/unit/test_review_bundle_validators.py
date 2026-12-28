"""Characterization tests for ReviewBundle validator contracts and rejection order."""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Self

import pytest

from tests.vip_fvs.unit.test_review_bundle import (
    _v4_payload,
    payload,
    payload_with_e01_artifact,
)
from vip_fvs.review_bundle import (
    RECORD_TYPE,
    V1_SCHEMA_VERSION,
    V2_SCHEMA_VERSION,
    V3_SCHEMA_VERSION,
    V4_SCHEMA_VERSION,
    ReviewBundle,
    _canonical,
    _resolve_artifact_identity,
    _validate_payload,
    _validate_request_identity,
    dependency_digest,
    load_review_bundle,
    record_digest,
    save_review_bundle,
)
from vip_fvs.source_snapshot import SourceSnapshotStore


def _rehash_request_identity(identity: dict[str, Any]) -> None:
    identity["request_digest"] = hashlib.sha256(_canonical(dict(identity["request"]))).hexdigest()


def _make_v2_bundle(tmp_path: Path) -> ReviewBundle:
    return ReviewBundle.create(
        payload_with_e01_artifact(tmp_path),
        run_id="run-1",
        bundle_id="bundle-1",
        created_at="2026-09-21T12:00:00Z",
    )


def _make_v4_bundle(tmp_path: Path) -> ReviewBundle:
    return ReviewBundle.create(
        _v4_payload(tmp_path),
        run_id="run-1",
        bundle_id="bundle-1",
        created_at="2026-09-21T12:00:00Z",
    )


def _attach_snapshot(bundle_payload: dict[str, Any], tmp_path: Path) -> dict[str, Any]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    source_path = tmp_path / "snapshot-source.mp4"
    source_path.write_bytes(b"generated snapshot characterization bytes")
    snapshot = SourceSnapshotStore(
        tmp_path / "snapshot-store",
        max_source_bytes=1024,
        max_store_bytes=8192,
    ).capture(
        source_path,
        expected_sha256=hashlib.sha256(source_path.read_bytes()).hexdigest(),
        authorization_id="auth:validator-characterization",
        source_revision_id=bundle_payload["source"]["source_revision_id"],
    ).as_evidence()
    bundle_payload["source"].update({
        "source_locator": snapshot["source_locator"],
        "snapshot": snapshot,
        "source_sha256": snapshot["snapshot_sha256"],
        "source_byte_count": snapshot["source_byte_count"],
    })
    if "candidate_provenance" in bundle_payload:
        bundle_payload["candidate_provenance"]["source_sha256"] = snapshot["snapshot_sha256"]
    if "request_identity" in bundle_payload["refinement"]:
        identity = bundle_payload["refinement"]["request_identity"]
        identity["request"]["source_locator"] = snapshot["snapshot_path"]
        identity["request"]["expected_source_sha256"] = snapshot["snapshot_sha256"]
        _rehash_request_identity(identity)
    return snapshot


def test_validate_payload_accepts_valid_v1_v2_v3_v4_payloads(tmp_path: Path) -> None:
    _validate_payload(payload(), version=V1_SCHEMA_VERSION)

    v2_payload = _make_v2_bundle(tmp_path / "v2").payload
    _validate_payload(v2_payload, version=V2_SCHEMA_VERSION)

    v3_payload = copy.deepcopy(v2_payload)
    _attach_snapshot(v3_payload, tmp_path / "v3")
    _validate_payload(v3_payload, version=V3_SCHEMA_VERSION)

    v4_payload = _make_v4_bundle(tmp_path / "v4").payload
    _validate_payload(v4_payload, version=V4_SCHEMA_VERSION)

    v4_with_snapshot = copy.deepcopy(v4_payload)
    _attach_snapshot(v4_with_snapshot, tmp_path / "v4-snap")
    _validate_payload(v4_with_snapshot, version=V4_SCHEMA_VERSION)


def test_validate_payload_rejects_unsupported_version_and_partial_v4_snapshot(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="^unsupported ReviewBundle schema version$"):
        _validate_payload(payload(), version="vip_fvs.review_bundle.v99")

    v4_payload = _make_v4_bundle(tmp_path / "v4-partial").payload
    locator_only = copy.deepcopy(v4_payload)
    locator_only["source"]["source_locator"] = "/tmp/source.mp4"
    with pytest.raises(ValueError, match="^v4 source snapshot identity must be complete$"):
        _validate_payload(locator_only, version=V4_SCHEMA_VERSION)

    snapshot_only = copy.deepcopy(v4_payload)
    snapshot = _attach_snapshot(copy.deepcopy(v4_payload), tmp_path / "snap")
    snapshot_only["source"]["snapshot"] = snapshot
    with pytest.raises(ValueError, match=r"source keys mismatch \(missing=\['source_locator'\], extra=\[\]\)"):
        _validate_payload(snapshot_only, version=V4_SCHEMA_VERSION)


@pytest.mark.parametrize(
    "field",
    ["source_locator", "source_sha256", "source_byte_count"],
)
def test_validate_payload_rejects_source_snapshot_mismatches(tmp_path: Path, field: str) -> None:
    v3_payload = _make_v2_bundle(tmp_path / "base").payload
    _attach_snapshot(v3_payload, tmp_path / "snap")
    if field == "source_locator":
        v3_payload["source"]["source_locator"] = "/tmp/different-locator.mp4"
    elif field == "source_sha256":
        v3_payload["source"]["source_sha256"] = "1" * 64
    else:
        v3_payload["source"]["source_byte_count"] += 1

    with pytest.raises(ValueError, match="^source snapshot identity does not match source$"):
        _validate_payload(v3_payload, version=V3_SCHEMA_VERSION)


@pytest.mark.parametrize(
    ("mutate", "expected_message"),
    [
        (
            lambda p: p["candidate"].update(
                semantic_interval={
                    "start": 1.0,
                    "end": 2.0,
                    "time_domain": "semantic_seconds",
                    "endpoint_semantics": "half_open",
                },
            ),
            "^v4 POINT candidate semantic_interval must be null$",
        ),
        (
            lambda p: p["candidate_provenance"].update(schema_id="wrong.schema"),
            "^candidate_provenance must identify the closed POINT schema$",
        ),
        (
            lambda p: p["candidate_provenance"].update(location_kind="INTERVAL"),
            "^candidate_provenance must identify the closed POINT schema$",
        ),
        (
            lambda p: p["candidate_provenance"]["location"].update(domain="semantic_seconds"),
            "^candidate point domain must be source_pts$",
        ),
        (
            lambda p: p["candidate_provenance"].update(evidence_class="MEASURED"),
            "^candidate provenance must remain non-binding MATCHED evidence$",
        ),
        (
            lambda p: p["candidate_provenance"].update(binding_eligible=True),
            "^candidate provenance must remain non-binding MATCHED evidence$",
        ),
        (
            lambda p: p["candidate_provenance"].update(candidate_assertion_ref="other-candidate"),
            "^candidate POINT provenance identity does not match bundle$",
        ),
        (
            lambda p: p["candidate_provenance"].update(model_id="other-model"),
            "^candidate POINT provenance identity does not match bundle$",
        ),
        (
            lambda p: p["candidate_provenance"]["location"]["timebase"].update(denominator=999),
            "^candidate POINT provenance identity does not match bundle$",
        ),
    ],
)
def test_validate_payload_v4_point_provenance_messages(
    tmp_path: Path,
    mutate: Any,
    expected_message: str,
) -> None:
    v4_payload = _make_v4_bundle(tmp_path).payload
    mutate(v4_payload)
    with pytest.raises(ValueError, match=expected_message):
        _validate_payload(v4_payload, version=V4_SCHEMA_VERSION)


@pytest.mark.parametrize(
    ("mutate", "expected_message"),
    [
        (
            lambda identity, _p: identity["request"].update(requested_start_pts=5, requested_end_pts=5),
            "^request interval must be non-degenerate$",
        ),
        (
            lambda identity, _p: identity["request"].update(expected_timebase=[1]),
            "^expected_timebase must be null or a two-integer pair$",
        ),
        (
            lambda identity, _p: identity["request"].update(expected_timebase=[0, 1000]),
            r"^expected_timebase\[0\] must be an integer >= 1$",
        ),
        (
            lambda identity, _p: identity.update(request_id="different-id"),
            "^request identity fields do not match nested request$",
        ),
        (
            lambda identity, _p: identity.update(request_digest="f" * 64),
            "^request identity digest mismatch$",
        ),
        (
            lambda identity, _p: (
                identity["request"].update(source_revision_id="other-rev"),
                _rehash_request_identity(identity),
            ),
            "^request identity does not match bundle source/refinement$",
        ),
        (
            lambda identity, p: (
                p["source"]["timebase"].update(num=2),
                p["refinement"]["timebase"].update(num=2),
            ),
            "^v2 source and refinement timebases must be equal canonical 1/timescale pairs$",
        ),
        (
            lambda identity, _p: (
                identity["request"].update(expected_timebase=[2, 25]),
                _rehash_request_identity(identity),
            ),
            "^request timebase must use the byte-measured canonical rational$",
        ),
    ],
)
def test_validate_request_identity_rejections(
    tmp_path: Path,
    mutate: Any,
    expected_message: str,
) -> None:
    v2_payload = _make_v2_bundle(tmp_path).payload
    identity = copy.deepcopy(v2_payload["refinement"]["request_identity"])
    mutate(identity, v2_payload)
    with pytest.raises(ValueError, match=expected_message):
        _validate_request_identity(identity, v2_payload)


def test_validate_request_identity_checks_snapshot_path_and_non_mapping(tmp_path: Path) -> None:
    v3_payload = _make_v2_bundle(tmp_path / "base").payload
    _attach_snapshot(v3_payload, tmp_path / "snap")
    identity = copy.deepcopy(v3_payload["refinement"]["request_identity"])
    identity["request"]["source_locator"] = "/tmp/wrong-snapshot-path.mp4"
    _rehash_request_identity(identity)

    with pytest.raises(ValueError, match="^request identity must name verified snapshot path$"):
        _validate_request_identity(identity, v3_payload)

    with pytest.raises(ValueError, match=r"^refinement\.request_identity must be an object$"):
        _validate_request_identity("not-a-mapping", v3_payload)

    bad_request = copy.deepcopy(v3_payload["refinement"]["request_identity"])
    bad_request["request"] = "not-a-mapping"
    with pytest.raises(ValueError, match=r"^refinement\.request_identity\.request must be an object$"):
        _validate_request_identity(bad_request, v3_payload)


def test_resolve_artifact_identity_canonical_newline_and_json_errors(tmp_path: Path) -> None:
    v2_payload = _make_v2_bundle(tmp_path).payload
    artifact_path = Path(v2_payload["refinement"]["evidence_artifact_ref"])
    raw_with_lf = artifact_path.read_bytes()
    assert raw_with_lf.endswith(b"\n")

    # Canonical JSON without trailing newline is accepted.
    artifact_path.write_bytes(raw_with_lf[:-1])
    resolved_no_lf = _resolve_artifact_identity(v2_payload)
    assert resolved_no_lf == v2_payload["refinement"]["request_identity"]

    # Double trailing newline is not canonical JSON.
    artifact_path.write_bytes(raw_with_lf + b"\n")
    with pytest.raises(ValueError, match="^persisted refinement artifact is not canonical JSON$"):
        _resolve_artifact_identity(v2_payload)

    # Pretty-printed JSON is not canonical JSON.
    artifact_obj = json.loads(raw_with_lf.decode("utf-8"))
    artifact_path.write_text(json.dumps(artifact_obj, indent=2) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="^persisted refinement artifact is not canonical JSON$"):
        _resolve_artifact_identity(v2_payload)

    # Non-object JSON is rejected.
    artifact_path.write_text("[]\n", encoding="utf-8")
    with pytest.raises(ValueError, match="^persisted refinement artifact must be an object$"):
        _resolve_artifact_identity(v2_payload)

    # Corrupt JSON is rejected with chained cause.
    artifact_path.write_bytes(b"{not-json")
    with pytest.raises(ValueError, match="^persisted refinement artifact is unavailable or invalid$") as exc_info:
        _resolve_artifact_identity(v2_payload)
    assert isinstance(exc_info.value.__cause__, json.JSONDecodeError)


def test_resolve_artifact_identity_e01_revalidation_wrapping(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    v2_payload = _make_v2_bundle(tmp_path).payload
    from gate3 import authority
    from gate3 import refinement as gate3_refinement

    # Failure 1: authority digest check returns wrong digest.
    monkeypatch.setattr(authority, "assert_evidence_digest", lambda _kind, _artifact: "0" * 64)
    with pytest.raises(ValueError, match="^persisted refinement failed current E01 revalidation$") as exc_info:
        _resolve_artifact_identity(v2_payload)
    assert isinstance(exc_info.value.__cause__, ValueError)
    assert str(exc_info.value.__cause__) == "persisted refinement evidence digest is invalid"

    # Failure 2: is_binding_eligible returns False.
    monkeypatch.undo()
    monkeypatch.setattr(gate3_refinement, "is_binding_eligible", lambda _artifact: False)
    with pytest.raises(ValueError, match="^persisted refinement failed current E01 revalidation$") as exc_info2:
        _resolve_artifact_identity(v2_payload)
    assert isinstance(exc_info2.value.__cause__, ValueError)
    assert str(exc_info2.value.__cause__) == "persisted refinement is not currently byte-authoritative"


@pytest.mark.parametrize(
    "field",
    [
        "refinement_id",
        "attempt_id",
        "source_revision_id",
        "source_content_digest",
        "stream_index",
        "time_domain",
        "start_ticks",
        "end_ticks",
        "time_base",
    ],
)
def test_resolve_artifact_identity_rejects_each_of_nine_identity_mismatches(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    field: str,
) -> None:
    v2_payload = _make_v2_bundle(tmp_path).payload
    artifact_path = Path(v2_payload["refinement"]["evidence_artifact_ref"])
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    if field in {"refinement_id", "attempt_id", "source_revision_id", "time_domain"}:
        artifact[field] = "mismatched-value"
    elif field == "source_content_digest":
        artifact[field] = "a" * 64
    elif field in {"stream_index", "start_ticks", "end_ticks"}:
        artifact[field] = artifact[field] + 1
    else:
        artifact[field] = {"num": 1, "den": artifact[field]["den"] + 1}

    artifact_path.write_bytes(_canonical(artifact) + b"\n")

    from gate3 import authority
    from gate3 import refinement as gate3_refinement

    monkeypatch.setattr(authority, "assert_evidence_digest", lambda _kind, _art: v2_payload["refinement"]["evidence_digest"])
    monkeypatch.setattr(gate3_refinement, "is_binding_eligible", lambda _art: True)

    with pytest.raises(ValueError, match="^persisted refinement identity does not match bundle$"):
        _resolve_artifact_identity(v2_payload)


def test_from_record_fallback_sets_current_e01_validated_false_on_artifact_failure(tmp_path: Path) -> None:
    bundle = _make_v2_bundle(tmp_path)
    record = bundle.to_record()
    assert ReviewBundle.from_record(record).current_e01_validated is True

    artifact_path = Path(record["payload"]["refinement"]["evidence_artifact_ref"])
    artifact_path.unlink()
    reloaded = ReviewBundle.from_record(record)
    assert reloaded.current_e01_validated is False
    assert reloaded.to_record() == record


def test_rejection_order_and_type_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Public entrypoints raise TypeError for non-Mapping / non-ReviewBundle inputs.
    with pytest.raises(TypeError, match="^payload must be an object$"):
        dependency_digest(["not-a-mapping"])  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="^payload must be an object$"):
        ReviewBundle.create(["not-a-mapping"], run_id="r", bundle_id="b", created_at="t")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="^bundle must be a ReviewBundle$"):
        save_review_bundle("not-a-bundle", tmp_path / "out.json")  # type: ignore[arg-type]

    # Multi-fault order 1: top-level key mismatch precedes review_status / field errors.
    bad_keys_and_status = payload()
    bad_keys_and_status["extra"] = 1
    bad_keys_and_status["review_status"] = "APPROVED"
    with pytest.raises(ValueError, match=r"^payload keys mismatch"):
        _validate_payload(bad_keys_and_status, version=V1_SCHEMA_VERSION)

    # Multi-fault order 2: section key mismatch precedes field value errors.
    bad_section_keys_and_value = payload()
    bad_section_keys_and_value["source"]["extra"] = 1
    bad_section_keys_and_value["source"]["source_sha256"] = "not-a-digest"
    with pytest.raises(ValueError, match=r"^source keys mismatch"):
        _validate_payload(bad_section_keys_and_value, version=V1_SCHEMA_VERSION)

    # Multi-fault order 3: candidate non-binding check precedes refinement status and presentation display_only.
    multi_flag_fault = payload()
    multi_flag_fault["candidate"]["binding_eligible"] = True
    multi_flag_fault["refinement"]["status"] = "PROPOSED"
    multi_flag_fault["presentation"]["display_only"] = False
    with pytest.raises(ValueError, match="^candidate must remain non-binding MATCHED evidence$"):
        _validate_payload(multi_flag_fault, version=V1_SCHEMA_VERSION)

    # _validate_finite runs at the end of _validate_payload after cross-identity checks.
    import vip_fvs.review_bundle as rb

    finite_calls: list[Any] = []
    real_validate_finite = rb._validate_finite

    def _spy_validate_finite(value: Any) -> None:
        finite_calls.append(value)
        real_validate_finite(value)

    monkeypatch.setattr(rb, "_validate_finite", _spy_validate_finite)

    cross_identity_fault = payload()
    cross_identity_fault["refinement"]["attempt_id"] = "wrong-attempt"
    with pytest.raises(ValueError, match="^refinement source identity must match source and generation$"):
        _validate_payload(cross_identity_fault, version=V1_SCHEMA_VERSION)
    assert finite_calls == []

    valid_v1 = payload()
    _validate_payload(valid_v1, version=V1_SCHEMA_VERSION)
    assert finite_calls and finite_calls[0] is valid_v1


@pytest.mark.parametrize(
    ("mutate", "expected_message"),
    [
        (
            lambda p: p.update(decision={"verdict": "approve"}, bundle_id="", created_at=""),
            "^ReviewBundle must await an editorial decision and have null decision$",
        ),
        (
            lambda p: p.update(bundle_id="", run_id="", created_at=""),
            "^bundle_id must be a non-empty string of at most 256 characters$",
        ),
        (
            lambda p: p.update(run_id="", created_at=""),
            "^run_id must be a non-empty string of at most 256 characters$",
        ),
        (
            lambda p: p.update(created_at="", dependency_digest="not-a-digest"),
            "^created_at must be a non-empty string$",
        ),
        (
            lambda p: p.update(created_at=123, dependency_digest="not-a-digest"),
            "^created_at must be a non-empty string$",
        ),
        (
            lambda p: p.update(dependency_digest="not-a-digest", source="not-an-object"),
            "^dependency_digest must be a SHA-256 hex digest$",
        ),
        (
            lambda p: p.update(source="not-an-object", authorization={}),
            "^source must be an object$",
        ),
    ],
)
def test_validate_payload_envelope_first_error_order(
    mutate: Any,
    expected_message: str,
) -> None:
    candidate_payload = payload()
    mutate(candidate_payload)
    with pytest.raises(ValueError, match=expected_message):
        _validate_payload(candidate_payload, version=V1_SCHEMA_VERSION)


def _make_v1_bundle() -> ReviewBundle:
    v1_payload = payload()
    v1_payload["dependency_digest"] = dependency_digest(v1_payload)
    record = {
        "record_id": v1_payload["bundle_id"],
        "record_type": RECORD_TYPE,
        "record_schema_version": V1_SCHEMA_VERSION,
        "payload": v1_payload,
    }
    record["record_digest"] = record_digest({**record, "record_digest": ""})
    return ReviewBundle.from_record(record)


def test_save_review_bundle_rejects_v1_and_changed_request_identity(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    v1_bundle = _make_v1_bundle()
    target = tmp_path / "v1-bundle.json"
    with pytest.raises(
        ValueError,
        match="^historical v1 ReviewBundle is immutable and cannot be republished$",
    ):
        save_review_bundle(v1_bundle, target)
    assert not target.exists()

    v2_bundle = _make_v2_bundle(tmp_path / "v2")
    import vip_fvs.review_bundle as rb

    drifted_identity = copy.deepcopy(v2_bundle.payload["refinement"]["request_identity"])
    drifted_identity["request_id"] = "drifted-request-id"
    monkeypatch.setattr(rb, "_resolve_artifact_identity", lambda _payload: drifted_identity)
    with pytest.raises(
        ValueError,
        match="^persisted refinement request identity changed before publication$",
    ):
        save_review_bundle(v2_bundle, tmp_path / "drifted.json")
    assert not (tmp_path / "drifted.json").exists()


def test_save_review_bundle_cleans_up_on_interrupted_write(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bundle = _make_v2_bundle(tmp_path / "src")
    out_dir = tmp_path / "out"
    target = out_dir / "review-bundle.json"
    real_fdopen = os.fdopen

    class _InterruptingHandle:
        def __init__(self, inner: Any) -> None:
            self._inner = inner

        def __enter__(self) -> Self:
            self._inner.__enter__()
            return self

        def __exit__(
            self,
            exc_type: type[BaseException] | None,
            exc: BaseException | None,
            tb: object,
        ) -> Any:
            return self._inner.__exit__(exc_type, exc, tb)

        def write(self, data: bytes) -> int:
            self._inner.write(data[:16])
            raise OSError("simulated interrupted write")

    monkeypatch.setattr(os, "fdopen", lambda fd, mode: _InterruptingHandle(real_fdopen(fd, mode)))
    with pytest.raises(OSError, match="^simulated interrupted write$"):
        save_review_bundle(bundle, target)

    assert not target.exists()
    assert list(out_dir.iterdir()) == []


def test_save_review_bundle_cleans_up_on_interrupted_fsync_and_link(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bundle = _make_v2_bundle(tmp_path / "src")
    fsync_dir = tmp_path / "fsync-fail"
    fsync_target = fsync_dir / "review-bundle.json"

    monkeypatch.setattr(os, "fsync", lambda _fd: (_ for _ in ()).throw(OSError("simulated fsync failure")))
    with pytest.raises(OSError, match="^simulated fsync failure$"):
        save_review_bundle(bundle, fsync_target)
    assert not fsync_target.exists()
    assert list(fsync_dir.iterdir()) == []

    monkeypatch.undo()
    link_dir = tmp_path / "link-fail"
    link_target = link_dir / "review-bundle.json"
    monkeypatch.setattr(os, "link", lambda _src, _dst: (_ for _ in ()).throw(OSError("simulated link failure")))
    with pytest.raises(OSError, match="^simulated link failure$"):
        save_review_bundle(bundle, link_target)
    assert not link_target.exists()
    assert list(link_dir.iterdir()) == []


def test_save_review_bundle_idempotent_and_conflict_preserve_atomic_state(tmp_path: Path) -> None:
    bundle_a = _make_v2_bundle(tmp_path / "a")
    bundle_b = ReviewBundle.create(
        payload_with_e01_artifact(tmp_path / "b"),
        run_id="run-1",
        bundle_id="bundle-2",
        created_at="2026-09-21T12:00:00Z",
    )
    out_dir = tmp_path / "pub"
    target = out_dir / "review-bundle.json"

    saved_first = save_review_bundle(bundle_a, target)
    assert saved_first == target
    sealed_bytes = target.read_bytes()

    # Idempotent republish succeeds and leaves no temp files.
    saved_again = save_review_bundle(bundle_a, target)
    assert saved_again == target
    assert target.read_bytes() == sealed_bytes
    assert [p.name for p in out_dir.iterdir()] == ["review-bundle.json"]

    # Conflicting bundle fails closed without clobbering or leaking temp files.
    with pytest.raises(
        ValueError,
        match="^sealed ReviewBundle already exists with a different digest$",
    ):
        save_review_bundle(bundle_b, target)
    assert target.read_bytes() == sealed_bytes
    assert load_review_bundle(target).record_digest == bundle_a.record_digest
    assert [p.name for p in out_dir.iterdir()] == ["review-bundle.json"]
