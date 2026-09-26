"""RED-first tests for the exact developer-local pilot authorization boundary.

These tests deliberately exercise the contract before its implementation is
present.  Real mode must validate the owner-supplied authorization envelope
before opening a model, decoding media, or mutating a persistent index.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import coordinator, local_semantic, pilot_authorization
from gate0.canonical_json import canonical_bytes


def _authorization_payload(tmp_path: Path, *, source: Path | None = None) -> dict[str, object]:
    source = source or (tmp_path / "developer.mp4")
    source.write_bytes(b"synthetic developer-local source")
    model_root = tmp_path / "model"
    index_root = tmp_path / "index"
    output_root = tmp_path / "output"
    return {
        "source_path": str(source.resolve()),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "purpose": "bounded developer-local semantic retrieval pilot",
        "model_root": str(model_root.resolve()),
        "model_revision": "7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        "weights_sha256": "2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        "runtime_root": str((tmp_path / "runtime").resolve()),
        "index_root": str(index_root.resolve()),
        "output_root": str(output_root.resolve()),
        "allowed_stages": ["decode", "thumbnail", "embed", "index", "query"],
    }


def _write_authorization(tmp_path: Path, **changes: object) -> tuple[Path, dict[str, object]]:
    payload = _authorization_payload(tmp_path)
    payload.update(changes)
    path = tmp_path / "pilot-authorization.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path, payload


def _model_contract(payload: dict[str, object]) -> SimpleNamespace:
    return SimpleNamespace(
        model_root=Path(str(payload["model_root"])),
        model_revision=str(payload["model_revision"]),
        weights_sha256=str(payload["weights_sha256"]),
    )


def _extended_authorization_payload(tmp_path: Path, *, source: Path | None = None) -> dict[str, object]:
    """Build a synthetic prepare artifact with a canonical record digest."""
    payload = _authorization_payload(tmp_path, source=source)
    payload.update({
        "authorization_id": "synthetic-prepare-auth",
        "source_revision_id": "synthetic-revision",
        "query_digest": hashlib.sha256(b'"synthetic query"').hexdigest(),
        "semantic_space_id": "synthetic-space",
        "model_identity": "synthetic-model",
        "index_digest": "1" * 64,
        "local_only": True,
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
        "revoked": False,
        "selected_stream_index": 0,
        "policy_digest": "2" * 64,
        "scope_digest": "3" * 64,
    })
    payload["allowed_stages"] = ["decode", "embed", "index", "probe", "retrieve", "refine"]
    payload["purpose"] = "REAL_SOURCE_FVS_PREPARE_ACCEPTANCE"
    payload["record_digest"] = hashlib.sha256(canonical_bytes(payload)).hexdigest()
    return payload


def test_legacy_authorization_retains_base_contract(tmp_path: Path) -> None:
    path, payload = _write_authorization(tmp_path)
    authorization = pilot_authorization.load_pilot_authorization(path)

    assert authorization.purpose == "bounded developer-local semantic retrieval pilot"
    assert authorization.allowed_stages == ("decode", "thumbnail", "embed", "index", "query")
    pilot_authorization.require_pilot_authorization(
        authorization,
        source_path=Path(str(payload["source_path"])),
        model_contract=_model_contract(payload),
        index_root=Path(str(payload["index_root"])),
        output_root=Path(str(payload["output_root"])),
    )
    assert authorization.expires_at is None
    assert authorization.record_digest is None


def test_legacy_parser_does_not_reinterpret_prepare_artifact(tmp_path: Path) -> None:
    payload = _extended_authorization_payload(tmp_path)
    path = tmp_path / "prepare-authorization.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    authorization = pilot_authorization.load_pilot_authorization(path)
    assert authorization.purpose == "REAL_SOURCE_FVS_PREPARE_ACCEPTANCE"
    assert authorization.allowed_stages == tuple(payload["allowed_stages"])
    assert authorization.record_digest == payload["record_digest"]
    pilot_authorization.require_pilot_authorization(
        authorization,
        source_path=Path(str(payload["source_path"])),
        model_contract=_model_contract(payload),
        index_root=Path(str(payload["index_root"])),
        output_root=Path(str(payload["output_root"])),
    )
    with pytest.raises(ValueError, match="PREPARE_AUTHORIZATION"):
        pilot_authorization.require_prepare_authorization(
            authorization,
            source_path=Path(str(payload["source_path"])),
            source_revision_id=str(payload["source_revision_id"]),
            query="synthetic query",
            model_root=Path(str(payload["model_root"])),
            model_identity=str(payload["model_identity"]),
            model_revision=str(payload["model_revision"]),
            weights_sha256=str(payload["weights_sha256"]),
            index_root=Path(str(payload["index_root"])),
            output_root=Path(str(payload["output_root"])),
            now=datetime.now(timezone.utc),
        )


def test_legacy_artifact_is_rejected_by_prepare_only_parser(tmp_path: Path) -> None:
    path, _ = _write_authorization(tmp_path)
    with pytest.raises(ValueError, match="PREPARE_AUTHORIZATION"):
        pilot_authorization.load_prepare_authorization_artifact(path)


def _write_prepare_artifact(tmp_path: Path, **changes: object) -> tuple[Path, dict[str, object]]:
    payload = _extended_authorization_payload(tmp_path)
    payload.update(changes)
    payload["record_digest"] = hashlib.sha256(
        canonical_bytes({key: value for key, value in payload.items() if key != "record_digest"})
    ).hexdigest()
    path = tmp_path / "prepare-artifact.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path, payload


@pytest.mark.parametrize(("contents", "reason"), [
    (None, "PREPARE_AUTHORIZATION_UNREADABLE"),
    ("{bad", "PREPARE_AUTHORIZATION_UNREADABLE"),
    ("[]", "PREPARE_AUTHORIZATION_SCHEMA_INVALID"),
])
def test_prepare_parser_rejects_missing_unreadable_or_malformed_artifact(
    tmp_path: Path, contents: str | None, reason: str
) -> None:
    path = tmp_path / "absent.json"
    if contents is not None:
        path.write_text(contents, encoding="utf-8")
    with pytest.raises(ValueError, match=reason):
        pilot_authorization.load_prepare_authorization_artifact(path)


@pytest.mark.parametrize("mutation", ["extra", "missing", "bad_record_digest", "stale_digest", "relative_path", "bad_stages"])
def test_prepare_parser_rejects_closed_schema_and_invalid_values(
    tmp_path: Path, mutation: str
) -> None:
    changes: dict[str, object] = {}
    if mutation == "extra":
        changes["unexpected"] = "value"
    elif mutation == "missing":
        path, payload = _write_prepare_artifact(tmp_path)
        payload.pop("source_revision_id")
        path.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(ValueError, match="PREPARE_AUTHORIZATION_SCHEMA_INVALID"):
            pilot_authorization.load_prepare_authorization_artifact(path)
        return
    elif mutation == "bad_record_digest":
        path, payload = _write_prepare_artifact(tmp_path)
        payload["record_digest"] = "not-a-digest"
        path.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(ValueError, match="PREPARE_AUTHORIZATION_RECORD_DIGEST_INVALID"):
            pilot_authorization.load_prepare_authorization_artifact(path)
        return
    elif mutation == "stale_digest":
        path, payload = _write_prepare_artifact(tmp_path)
        payload["purpose"] = "tampered"
        path.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(ValueError, match="PREPARE_AUTHORIZATION_RECORD_DIGEST_MISMATCH"):
            pilot_authorization.load_prepare_authorization_artifact(path)
        return
    elif mutation == "relative_path":
        changes["source_path"] = "relative/video.mp4"
    else:
        changes["allowed_stages"] = "decode,embed,index,probe,retrieve,refine"
    path, _ = _write_prepare_artifact(tmp_path, **changes)
    reason = {
        "extra": "PREPARE_AUTHORIZATION_SCHEMA_INVALID",
        "bad_record_digest": "PREPARE_AUTHORIZATION_RECORD_DIGEST_INVALID",
        "relative_path": "PREPARE_AUTHORIZATION_SOURCE_PATH_MUST_BE_ABSOLUTE_LEXICAL",
        "bad_stages": "PREPARE_AUTHORIZATION_ALLOWED_STAGES_INVALID",
    }[mutation]
    with pytest.raises(ValueError, match=reason):
        pilot_authorization.load_prepare_authorization_artifact(path)


@pytest.mark.parametrize("lexical_path", [
    "/var//media/clip.mp4",
    "/var/media/clip.mp4/",
    "/var/./media/clip.mp4",
])
def test_prepare_parser_rejects_path_spellings_normalized_by_path(
    tmp_path: Path, lexical_path: str
) -> None:
    path, _ = _write_prepare_artifact(tmp_path, source_path=lexical_path)
    with pytest.raises(ValueError, match="PREPARE_AUTHORIZATION_SOURCE_PATH_MUST_BE_ABSOLUTE_LEXICAL"):
        pilot_authorization.load_prepare_authorization_artifact(path)


def test_valid_prepare_artifact_is_immutable_and_uses_lexical_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path, payload = _write_prepare_artifact(tmp_path)
    source_path = str(payload["source_path"])
    original_resolve = Path.resolve
    def reject_source_resolve(candidate: Path, *args: object, **kwargs: object) -> Path:
        if str(candidate) == source_path:
            raise AssertionError("Stage A attempted source Path.resolve")
        return original_resolve(candidate, *args, **kwargs)
    monkeypatch.setattr(Path, "resolve", reject_source_resolve)

    artifact = pilot_authorization.load_prepare_authorization_artifact(path)
    assert artifact.record_digest == payload["record_digest"]
    assert artifact.values["source_path"] == Path(source_path)
    assert artifact.values["allowed_stages"] == tuple(payload["allowed_stages"])
    with pytest.raises(TypeError):
        artifact.values["purpose"] = "mutated"  # type: ignore[index]
    payload["purpose"] = "caller mutation"
    assert artifact.values["purpose"] == "REAL_SOURCE_FVS_PREPARE_ACCEPTANCE"


def _processing_spies(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    calls: list[str] = []
    monkeypatch.setattr(
        local_semantic,
        "build_local_semantic_runtime",
        lambda *args, **kwargs: calls.append("model")
        or SimpleNamespace(),
    )
    monkeypatch.setattr(
        coordinator,
        "decode_source",
        lambda *args, **kwargs: calls.append("decode"),
        raising=False,
    )
    monkeypatch.setattr(
        coordinator,
        "index_inputs",
        lambda *args, **kwargs: calls.append("index"),
        raising=False,
    )
    return calls


def test_missing_authorization_stops_before_processing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls = _processing_spies(monkeypatch)

    with pytest.raises(ValueError, match="REAL_MEDIA_AUTHORIZATION_REQUIRED"):
        coordinator.run_vertical_slice(
            tmp_path / "developer.mp4",
            "query",
            tmp_path / "index",
            fake_embedder=False,
            local_semantic_config=SimpleNamespace(),
            pilot_authorization=None,
        )

    assert calls == []


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("source_sha256", "0" * 64),
        ("model_root", "/different/absolute/model-root"),
        ("model_revision", "different-frozen-revision"),
        ("weights_sha256", "1" * 64),
        ("index_root", "/different/absolute/index-root"),
        ("output_root", "/different/absolute/output-root"),
    ],
)
def test_mismatched_exact_authorization_field_stops_before_processing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    field: str,
    replacement: object,
) -> None:
    expected = _authorization_payload(tmp_path)
    authorization_path, payload = _write_authorization(tmp_path, **{field: replacement})
    authorization = pilot_authorization.load_pilot_authorization(authorization_path)
    calls = _processing_spies(monkeypatch)

    with pytest.raises(ValueError):
        pilot_authorization.require_pilot_authorization(
            authorization,
            source_path=Path(str(expected["source_path"])),
            model_contract=_model_contract(expected),
            index_root=Path(str(expected["index_root"])),
            output_root=Path(str(expected["output_root"])),
        )

    assert calls == []


def test_valid_but_mismatched_source_path_reaches_requirement_check(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    expected = _authorization_payload(tmp_path)
    alternate_source = tmp_path / "other-developer-file.mp4"
    alternate_source.write_bytes(b"another synthetic developer-local source")
    authorization_path, _ = _write_authorization(
        tmp_path, source_path=str(alternate_source.resolve())
    )
    calls = _processing_spies(monkeypatch)

    authorization = pilot_authorization.load_pilot_authorization(authorization_path)
    with pytest.raises(ValueError, match="SOURCE_PATH_MISMATCH"):
        pilot_authorization.require_pilot_authorization(
            authorization,
            source_path=Path(str(expected["source_path"])),
            model_contract=_model_contract(expected),
            index_root=Path(str(expected["index_root"])),
            output_root=Path(str(expected["output_root"])),
        )

    assert calls == []


@pytest.mark.parametrize("missing", [
    "source_path",
    "source_sha256",
    "purpose",
    "model_root",
    "model_revision",
    "weights_sha256",
    "runtime_root",
    "index_root",
    "output_root",
    "allowed_stages",
])
def test_missing_exact_authorization_field_is_rejected(tmp_path: Path, missing: str) -> None:
    payload = _authorization_payload(tmp_path)
    payload.pop(missing)
    path = tmp_path / "missing-field.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="AUTHORIZATION"):
        pilot_authorization.load_pilot_authorization(path)


def test_relative_source_path_is_rejected_at_load_before_processing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = _processing_spies(monkeypatch)
    authorization_path, _ = _write_authorization(tmp_path, source_path="developer.mp4")

    with pytest.raises(ValueError, match="SOURCE_PATH_MUST_BE_ABSOLUTE"):
        pilot_authorization.load_pilot_authorization(authorization_path)

    assert calls == []


def test_missing_required_stage_is_rejected_at_load_before_processing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = _processing_spies(monkeypatch)
    authorization_path, _ = _write_authorization(
        tmp_path, allowed_stages=["decode", "thumbnail", "query"]
    )

    with pytest.raises(ValueError, match="REQUIRED_STAGE_ABSENT"):
        pilot_authorization.load_pilot_authorization(authorization_path)

    assert calls == []


def test_directory_source_artifact_is_rejected_at_load_before_processing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    source_dir = tmp_path / "developer-media"
    source_dir.mkdir()
    authorization_path, _ = _write_authorization(tmp_path, source_path=str(source_dir.resolve()))
    calls = _processing_spies(monkeypatch)

    with pytest.raises(ValueError, match="SOURCE_NOT_REGULAR_FILE"):
        pilot_authorization.load_pilot_authorization(authorization_path)

    assert calls == []


def _prepare_context(payload: dict[str, object], source: Path, *, stream: object = 0):
    return pilot_authorization.PrepareAuthorizationContext(
        source_path=Path(str(payload["source_path"])), source_revision_id=str(payload["source_revision_id"]),
        query="synthetic query", model_root=Path(str(payload["model_root"])),
        model_identity=str(payload["model_identity"]), model_revision=str(payload["model_revision"]),
        weights_sha256=str(payload["weights_sha256"]), semantic_space_id=str(payload["semantic_space_id"]),
        index_root=Path(str(payload["index_root"])), index_digest=str(payload["index_digest"]),
        output_root=Path(str(payload["output_root"])), run_dir=source.parent / "run", device="cpu",
        selected_stream_index=stream,
    )


def _seal_prepare_payload(payload: dict[str, object], context: object) -> dict[str, object]:
    from dataclasses import replace
    policy = {
        "allowed_stages": payload["allowed_stages"], "authorization_id": payload["authorization_id"],
        "excluded_operations": ["human_decision", "real_plan", "preview", "render", "export", "production", "gate_promotion", "sibling_directory_traversal"],
        "local_only": payload["local_only"], "model_download_allowed": False,
        "provider_network_allowed": False, "purpose": payload["purpose"], "revoked": payload["revoked"],
        "terminal_state": "AWAITING_EDITORIAL_DECISION",
    }
    scope = {name: value for name, value in {
        "device": context.device, "index_root": str(context.index_root), "model_identity": payload["model_identity"],
        "model_revision": payload["model_revision"], "output_root": str(context.output_root),
        "query_digest": payload["query_digest"], "run_dir": str(context.run_dir),
        "selected_stream_index": payload["selected_stream_index"], "semantic_space_id": payload["semantic_space_id"],
        "source_revision_id": payload["source_revision_id"], "source_sha256": payload["source_sha256"],
        "weights_sha256": payload["weights_sha256"],
    }.items()}
    payload["policy_digest"] = hashlib.sha256(canonical_bytes(policy)).hexdigest()
    payload["scope_digest"] = hashlib.sha256(canonical_bytes(scope)).hexdigest()
    payload["record_digest"] = hashlib.sha256(canonical_bytes({k:v for k,v in payload.items() if k != "record_digest"})).hexdigest()
    return payload


@pytest.mark.parametrize(("change", "reason"), [
    ({"purpose": "alternate"}, "PREPARE_AUTHORIZATION_PURPOSE_MISMATCH"),
    ({"allowed_stages": ["decode", "embed", "index", "probe", "refine", "retrieve"]}, "PREPARE_AUTHORIZATION_STAGE_MISMATCH"),
    ({"selected_stream_index": True}, "PREPARE_AUTHORIZATION_STREAM_INVALID"),
    ({"revoked": True}, "PREPARE_AUTHORIZATION_REVOKED"),
    ({"local_only": False}, "PREPARE_AUTHORIZATION_LOCAL_ONLY_REQUIRED"),
    ({"expires_at": "2000-01-01T00:00:00+00:00"}, "PREPARE_AUTHORIZATION_EXPIRED"),
])
def test_canonical_prepare_validator_refuses_invalid_semantics(tmp_path: Path, change: dict[str, object], reason: str) -> None:
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic")
    payload = _extended_authorization_payload(tmp_path, source=source)
    context = _prepare_context(payload, source)
    payload.update(change)
    _seal_prepare_payload(payload, context)
    artifact = pilot_authorization.PrepareAuthorizationArtifact(payload, str(payload["record_digest"]))
    with pytest.raises(ValueError, match=reason):
        pilot_authorization.validate_prepare_authorization(artifact, context, phase="artifact", now=datetime.now(timezone.utc))


def test_canonical_prepare_validator_accepts_exact_scope_and_pins_policy_refs(tmp_path: Path) -> None:
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic")
    payload = _extended_authorization_payload(tmp_path, source=source)
    context = _prepare_context(payload, source)
    _seal_prepare_payload(payload, context)
    artifact = pilot_authorization.PrepareAuthorizationArtifact(payload, str(payload["record_digest"]))
    accepted = pilot_authorization.validate_prepare_authorization(artifact, context, phase="artifact", now=datetime.now(timezone.utc))
    assert accepted.discovery_policy_ref == accepted.refinement_policy_ref == payload["authorization_id"]
    assert accepted.selected_stream_index == 0


@pytest.mark.parametrize(("field", "reason"), [
    ("policy_digest", "PREPARE_AUTHORIZATION_POLICY_DIGEST_MISMATCH"),
    ("scope_digest", "PREPARE_AUTHORIZATION_SCOPE_DIGEST_MISMATCH"),
])
def test_format_valid_but_wrong_prepare_preimage_digest_is_refused(
    tmp_path: Path, field: str, reason: str
) -> None:
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic")
    payload = _extended_authorization_payload(tmp_path, source=source)
    context = _prepare_context(payload, source)
    _seal_prepare_payload(payload, context)
    payload[field] = "f" * 64
    payload["record_digest"] = hashlib.sha256(
        canonical_bytes({k: v for k, v in payload.items() if k != "record_digest"})
    ).hexdigest()
    artifact = pilot_authorization.PrepareAuthorizationArtifact(payload, str(payload["record_digest"]))
    with pytest.raises(ValueError, match=reason):
        pilot_authorization.validate_prepare_authorization(artifact, context, phase="artifact")


def test_prepare_stream_must_match_exact_request_but_nonzero_is_allowed(tmp_path: Path) -> None:
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic")
    payload = _extended_authorization_payload(tmp_path, source=source)
    context = _prepare_context(payload, source, stream=1)
    payload["selected_stream_index"] = 1
    _seal_prepare_payload(payload, context)
    artifact = pilot_authorization.PrepareAuthorizationArtifact(payload, str(payload["record_digest"]))
    assert pilot_authorization.validate_prepare_authorization(
        artifact, context, phase="artifact"
    ).selected_stream_index == 1
    mismatched = _prepare_context(payload, source, stream=2)
    with pytest.raises(ValueError, match="PREPARE_AUTHORIZATION_STREAM_SCOPE_MISMATCH"):
        pilot_authorization.validate_prepare_authorization(artifact, mismatched, phase="artifact")


def test_prepare_source_identity_is_checked_only_by_separate_stage(tmp_path: Path) -> None:
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic")
    payload = _extended_authorization_payload(tmp_path, source=source)
    context = _prepare_context(payload, source)
    _seal_prepare_payload(payload, context)
    accepted = pilot_authorization.validate_prepare_authorization(
        pilot_authorization.PrepareAuthorizationArtifact(payload, str(payload["record_digest"])),
        context, phase="artifact",
    )
    pilot_authorization.validate_prepare_source_identity(accepted, context)
    source.write_bytes(b"changed synthetic")
    with pytest.raises(ValueError, match="PREPARE_AUTHORIZATION_SOURCE_DIGEST_MISMATCH"):
        pilot_authorization.validate_prepare_source_identity(accepted, context)


@pytest.mark.parametrize("field", [
    "source_path", "source_sha256", "purpose", "model_root", "model_revision",
    "weights_sha256", "runtime_root", "index_root", "output_root", "allowed_stages",
    "authorization_id", "source_revision_id", "query_digest", "semantic_space_id",
    "model_identity", "index_digest", "local_only", "expires_at", "revoked",
    "selected_stream_index", "policy_digest", "scope_digest",
])
def test_any_stale_record_digest_field_mutation_is_rejected_before_semantics(
    tmp_path: Path, field: str,
) -> None:
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic")
    payload = _extended_authorization_payload(tmp_path, source=source)
    original_record_digest = str(payload["record_digest"])
    replacements: dict[str, object] = {
        "source_path": str(tmp_path / "other.bin"), "source_sha256": "a" * 64,
        "purpose": "tampered", "model_root": str(tmp_path / "other-model"),
        "model_revision": "other-revision", "weights_sha256": "b" * 64,
        "runtime_root": str(tmp_path / "other-runtime"), "index_root": str(tmp_path / "other-index"),
        "output_root": str(tmp_path / "other-output"), "allowed_stages": ["decode"],
        "authorization_id": "other-auth", "source_revision_id": "other-source",
        "query_digest": "c" * 64, "semantic_space_id": "other-space",
        "model_identity": "other-model", "index_digest": "d" * 64,
        "local_only": False, "expires_at": "2099-01-01T00:00:00+00:00",
        "revoked": True, "selected_stream_index": 1, "policy_digest": "e" * 64,
        "scope_digest": "f" * 64,
    }
    payload[field] = replacements[field]
    # Leave the original record_digest in the mutated content and invocation
    # pin. Canonical recomputation must catch the stale content before any
    # semantic validation can accept it.
    artifact = pilot_authorization.PrepareAuthorizationArtifact(payload, original_record_digest)
    context = _prepare_context(payload, source)
    with pytest.raises(ValueError, match="PREPARE_AUTHORIZATION_RECORD_DIGEST_MISMATCH"):
        pilot_authorization.validate_prepare_authorization(artifact, context, phase="artifact")


@pytest.mark.parametrize(("stages", "reason"), [
    ([], "PREPARE_AUTHORIZATION_STAGE_MISMATCH"),
    (["decode", "embed", "index", "probe", "retrieve", "refine", "refine"], "PREPARE_AUTHORIZATION_STAGE_MISMATCH"),
    (["decode", "embed", "index", "probe", "retrieve", "refine", "extra"], "PREPARE_AUTHORIZATION_STAGE_MISMATCH"),
    (["decode", "embed", "probe", "index", "retrieve", "refine"], "PREPARE_AUTHORIZATION_STAGE_MISMATCH"),
    ("decode,embed,index,probe,retrieve,refine", "PREPARE_AUTHORIZATION_STAGE_MISMATCH"),
    (["decode", 1, "index", "probe", "retrieve", "refine"], "PREPARE_AUTHORIZATION_STAGE_MISMATCH"),
])
def test_stage_contract_rejects_missing_duplicate_extra_reordered_and_wrong_types(
    tmp_path: Path, stages: object, reason: str,
) -> None:
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic")
    payload = _extended_authorization_payload(tmp_path, source=source)
    payload["allowed_stages"] = stages
    payload["record_digest"] = hashlib.sha256(canonical_bytes(
        {k: v for k, v in payload.items() if k != "record_digest"}
    )).hexdigest()
    artifact = pilot_authorization.PrepareAuthorizationArtifact(payload, str(payload["record_digest"]))
    context = _prepare_context(payload, source)
    with pytest.raises(ValueError, match=reason):
        pilot_authorization.validate_prepare_authorization(artifact, context, phase="artifact")


@pytest.mark.parametrize("stream", [None, True, "1", "01", -1])
def test_stream_contract_rejects_missing_bool_string_and_negative_values(
    tmp_path: Path, stream: object,
) -> None:
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic")
    payload = _extended_authorization_payload(tmp_path, source=source)
    payload["selected_stream_index"] = stream
    payload["record_digest"] = hashlib.sha256(canonical_bytes(
        {k: v for k, v in payload.items() if k != "record_digest"}
    )).hexdigest()
    artifact = pilot_authorization.PrepareAuthorizationArtifact(payload, str(payload["record_digest"]))
    context = _prepare_context(payload, source, stream=stream)
    with pytest.raises(ValueError, match="PREPARE_AUTHORIZATION_STREAM_INVALID"):
        pilot_authorization.validate_prepare_authorization(artifact, context, phase="artifact")


@pytest.mark.parametrize(("field", "replacement", "reason"), [
    ("source_path", Path("/other/source.bin"), "SOURCE_PATH_MISMATCH"),
    ("source_revision_id", "other-revision", "SOURCE_REVISION_ID_MISMATCH"),
    ("query", "other query", "QUERY_DIGEST_MISMATCH"),
    ("model_root", Path("/other/model"), "MODEL_ROOT_MISMATCH"),
    ("model_identity", "other-model", "MODEL_IDENTITY_MISMATCH"),
    ("model_revision", "other-revision", "MODEL_REVISION_MISMATCH"),
    ("index_root", Path("/other/index"), "INDEX_ROOT_MISMATCH"),
    ("output_root", Path("/other/output"), "OUTPUT_ROOT_MISMATCH"),
])
def test_context_scope_mismatches_are_rejected_after_record_reseal(
    tmp_path: Path, field: str, replacement: object, reason: str,
) -> None:
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic")
    payload = _extended_authorization_payload(tmp_path, source=source)
    context = _prepare_context(payload, source)
    _seal_prepare_payload(payload, context)
    artifact = pilot_authorization.PrepareAuthorizationArtifact(payload, str(payload["record_digest"]))
    altered = replace(context, **{field: replacement})
    with pytest.raises(ValueError, match=f"PREPARE_AUTHORIZATION_{reason}"):
        pilot_authorization.validate_prepare_authorization(artifact, altered, phase="runtime")


def test_run_and_device_are_owner_bound_scope_only_and_wrong_preimages_have_no_fallback(
    tmp_path: Path,
) -> None:
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic")
    payload = _extended_authorization_payload(tmp_path, source=source)
    context = _prepare_context(payload, source)
    _seal_prepare_payload(payload, context)
    artifact = pilot_authorization.PrepareAuthorizationArtifact(payload, str(payload["record_digest"]))
    for altered in (replace(context, run_dir=tmp_path / "other-run"), replace(context, device="cuda")):
        with pytest.raises(ValueError, match="PREPARE_AUTHORIZATION_(SCOPE_DIGEST_MISMATCH|DEVICE)"):
            pilot_authorization.validate_prepare_authorization(artifact, altered, phase="runtime")
    assert not hasattr(artifact, "policy_identity")
    assert not hasattr(artifact, "generated_policy_digest")
