"""RED-first tests for the exact developer-local pilot authorization boundary.

These tests deliberately exercise the contract before its implementation is
present.  Real mode must validate the owner-supplied authorization envelope
before opening a model, decoding media, or mutating a persistent index.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from vip_fvs import coordinator, local_semantic, pilot_authorization


def test_authorization_schema_rejects_partial_v2_extension(tmp_path: Path) -> None:
    schema_path = Path(__file__).resolve().parents[3] / "schemas" / "vip_fvs" / "pilot_authorization.v2.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())

    path, legacy = _write_authorization(tmp_path)
    assert validator.is_valid(legacy)
    assert pilot_authorization.load_pilot_authorization(path)

    partial_v2 = {**legacy, "schema_version": "vip_fvs.pilot_authorization.v2"}
    path.write_text(json.dumps(partial_v2), encoding="utf-8")
    assert not validator.is_valid(partial_v2)
    with pytest.raises(pilot_authorization.PilotAuthorizationError, match="SCHEMA_INVALID"):
        pilot_authorization.load_pilot_authorization(path)


@pytest.mark.parametrize(("field", "value", "reason"), [
    ("authorization_id", 7, "AUTHORIZATION_ID_INVALID"),
    ("source_revision_id", [], "SOURCE_REVISION_ID_INVALID"),
    ("model_identity", {"nested": True}, "MODEL_IDENTITY_INVALID"),
    ("semantic_space_id", False, "SEMANTIC_SPACE_ID_INVALID"),
    ("selected_stream_index", 1.5, "STREAM_INVALID"),
    ("source_revision_id", " ", "SOURCE_REVISION_ID_INVALID"),
    ("expires_at", "not-a-date", "EXPIRY_INVALID"),
    ("expires_at", "2099-01-01T00:00+00:00", "EXPIRY_INVALID"),
])
def test_prepare_authorization_parser_rejects_schema_invalid_field_types(
    tmp_path: Path, field: str, value: object, reason: str,
) -> None:
    payload = _authorization_payload(tmp_path)
    payload.update({
        "authorization_id": "auth:type-check", "source_revision_id": "revision:type-check",
        "query_digest": "1" * 64, "semantic_space_id": "2" * 64,
        "model_identity": "model:type-check", "index_digest": "3" * 64,
        "local_only": True, "expires_at": "2099-01-01T00:00:00+00:00",
        "revoked": False, "selected_stream_index": 0,
        "policy_digest": "4" * 64, "scope_digest": "5" * 64,
    })
    payload[field] = value
    payload["record_digest"] = hashlib.sha256(
        json.dumps({key: item for key, item in payload.items() if key != "record_digest"},
                   sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    schema_path = Path(__file__).resolve().parents[3] / "schemas" / "vip_fvs" / "pilot_authorization.v2.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    assert not Draft202012Validator(schema, format_checker=FormatChecker()).is_valid(payload)
    path = tmp_path / "typed-authorization.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(pilot_authorization.PilotAuthorizationError, match=reason):
        pilot_authorization.load_pilot_authorization(path)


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


def test_non_source_scope_failure_happens_before_source_content_hash(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    payload = _authorization_payload(tmp_path)
    authorization_path, _ = _write_authorization(tmp_path)
    authorization = pilot_authorization.load_pilot_authorization(authorization_path)
    hash_calls: list[Path] = []

    def source_hash(path: Path) -> str:
        hash_calls.append(path)
        raise AssertionError("source content opened before scope validation")

    monkeypatch.setattr(pilot_authorization, "_sha256", source_hash)
    wrong_contract = _model_contract(payload)
    wrong_contract.weights_sha256 = "0" * 64

    with pytest.raises(ValueError, match="WEIGHTS_DIGEST_MISMATCH"):
        pilot_authorization.require_pilot_authorization(
            authorization,
            source_path=Path(str(payload["source_path"])),
            model_contract=wrong_contract,
            index_root=Path(str(payload["index_root"])),
            output_root=Path(str(payload["output_root"])),
        )

    assert hash_calls == []


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"revoked": True}, "PILOT_AUTHORIZATION_REVOKED"),
        ({"expires_at": "2000-01-01T00:00:00+00:00"}, "PILOT_AUTHORIZATION_EXPIRED"),
    ],
)
def test_revoked_or_expired_authorization_fails_before_source_content_hash(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, changes: dict[str, object], reason: str
) -> None:
    payload = _authorization_payload(tmp_path)
    payload.update({
        "schema_version": "vip_fvs.pilot_authorization.v2",
        "authorization_id": "auth:lifecycle-test", "source_revision_id": "revision:lifecycle-test",
        "query_digest": "1" * 64, "semantic_space_id": "2" * 64,
        "model_identity": "model:lifecycle-test", "index_digest": "3" * 64,
        "local_only": True, "expires_at": "2099-01-01T00:00:00+00:00",
        "revoked": False, "selected_stream_index": 0,
        "policy_digest": "4" * 64, "scope_digest": "5" * 64,
        "corpus_separation_ref": {
            "schema_version": "vip_fvs.corpus_separation_ref.v1",
            "artifact_id": "synthetic:untrusted-evidence",
            "artifact_schema_version": "vip_fvs.corpus_separation_evidence.v1",
            "canonical_content_sha256": "6" * 64,
            "authorized_root_id": "synthetic-root",
            "issuer_policy_ref": "synthetic-policy:v1",
        },
        "allowed_stages": ["decode", "embed", "index", "probe", "retrieve", "refine"],
    })
    payload.update(changes)
    payload["record_digest"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    path = tmp_path / "auth.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    authorization = pilot_authorization.load_pilot_authorization(path)
    monkeypatch.setattr(
        pilot_authorization, "_sha256",
        lambda _path: pytest.fail("source content opened before lifecycle rejection"),
    )
    with pytest.raises(ValueError, match=reason):
        pilot_authorization.require_pilot_authorization(
            authorization, source_path=Path(str(payload["source_path"])),
            model_contract=_model_contract(payload), index_root=Path(str(payload["index_root"])),
            output_root=Path(str(payload["output_root"])),
        )


def test_index_local_snapshot_binding_is_checked_before_source_content_hash(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    payload = _authorization_payload(tmp_path)
    path, _ = _write_authorization(tmp_path)
    authorization = pilot_authorization.load_pilot_authorization(path)
    monkeypatch.setattr(
        pilot_authorization, "_sha256",
        lambda _path: pytest.fail("source content opened before snapshot binding validation"),
    )

    with pytest.raises(ValueError, match="SNAPSHOT_BINDING_REQUIRED"):
        coordinator.require_index_local_authorization(
            authorization,
            source_path=Path(str(payload["source_path"])),
            model_contract=_model_contract(payload),
            index_root=Path(str(payload["index_root"])),
            output_root=Path(str(payload["output_root"])),
        )


def test_extended_authorization_rejects_coerced_revocation_flag_at_load(tmp_path: Path) -> None:
    payload = _authorization_payload(tmp_path)
    payload.update({
        "authorization_id": "auth:strict-revocation",
        "source_revision_id": "revision:strict-revocation",
        "query_digest": "1" * 64,
        "semantic_space_id": "2" * 64,
        "model_identity": "model:strict-revocation",
        "index_digest": "3" * 64,
        "local_only": True,
        "expires_at": "2099-01-01T00:00:00+00:00",
        "revoked": 0,
        "selected_stream_index": 0,
        "policy_digest": "4" * 64,
        "scope_digest": "5" * 64,
        "allowed_stages": ["decode", "embed", "index", "probe", "retrieve", "refine"],
    })
    payload["record_digest"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    path = tmp_path / "invalid-revocation.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="REVOCATION_FLAG_INVALID"):
        pilot_authorization.load_pilot_authorization(path)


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


def test_opt_in_corpus_separation_reference_is_validated_and_legacy_omission_remains_valid(tmp_path: Path) -> None:
    legacy_path, _ = _write_authorization(tmp_path)
    assert pilot_authorization.load_pilot_authorization(legacy_path).corpus_separation_ref is None

    payload = _authorization_payload(tmp_path)
    payload.update({
        "schema_version": "vip_fvs.pilot_authorization.v2",
        "authorization_id": "auth:corpus-test", "source_revision_id": "synthetic:candidate",
        "query_digest": "1" * 64, "semantic_space_id": "2" * 64,
        "model_identity": "model:synthetic", "index_digest": "3" * 64,
        "local_only": True, "expires_at": "2099-01-01T00:00:00+00:00",
        "revoked": False, "selected_stream_index": 0,
        "policy_digest": "4" * 64, "scope_digest": "5" * 64,
        "allowed_stages": ["decode", "embed", "index"],
        "corpus_separation_ref": {
            "schema_version": "vip_fvs.corpus_separation_ref.v1", "artifact_id": "synthetic:evidence",
            "artifact_schema_version": "vip_fvs.corpus_separation_evidence.v1",
            "canonical_content_sha256": "a" * 64, "authorized_root_id": "synthetic-root",
            "issuer_policy_ref": "synthetic-policy:v1",
        },
    })
    payload["record_digest"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    path = tmp_path / "auth-with-corpus-ref.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    authorization = pilot_authorization.load_pilot_authorization(path)
    assert authorization.corpus_separation_ref == payload["corpus_separation_ref"]

    payload["corpus_separation_ref"] = {**payload["corpus_separation_ref"], "unexpected": True}
    payload["record_digest"] = hashlib.sha256(
        json.dumps({k: v for k, v in payload.items() if k != "record_digest"}, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="DECLARATION_INVALID"):
        pilot_authorization.load_pilot_authorization(path)


def test_pilot_authorization_duplicate_json_key_refuses(tmp_path: Path) -> None:
    payload = _authorization_payload(tmp_path)
    encoded = json.dumps(payload)
    encoded = encoded.replace('"source_sha256":', '"source_sha256":"' + "0" * 64 + '","source_sha256":', 1)
    path = tmp_path / "duplicate-key.json"
    path.write_text(encoded, encoding="utf-8")
    with pytest.raises(ValueError, match="PILOT_AUTHORIZATION_SCHEMA_INVALID"):
        pilot_authorization.load_pilot_authorization(path)


def _v3_payload(tmp_path: Path, *, index_root: Path | None = None, query: str = "target phrase") -> dict[str, object]:
    payload = _authorization_payload(tmp_path)
    if index_root is not None:
        payload["index_root"] = str(index_root.resolve())
    payload.update({
        "schema_version": pilot_authorization.AUTHORIZATION_V3,
        "authorization_id": "auth:v3-canonical",
        "source_revision_id": "revision:v3-canonical",
        "query_digest": pilot_authorization.query_digest(query),
        "semantic_space_id": "2" * 64,
        "model_identity": "model:v3-canonical",
        "index_digest": pilot_authorization.index_digest(Path(str(payload["index_root"]))),
        "local_only": True,
        "expires_at": "2099-01-01T00:00:00+00:00",
        "revoked": False,
        "selected_stream_index": 0,
        "policy_digest": "4" * 64,
        "scope_digest": "5" * 64,
        "allowed_stages": ["decode", "embed", "index", "probe", "retrieve", "refine"],
    })
    payload["record_digest"] = pilot_authorization.record_digest(payload)
    return payload


@pytest.mark.parametrize("raw_query", ["red kite", " red kite ", "café", "  café\n\t"])
def test_canonical_query_digest_matches_across_modules(raw_query: str) -> None:
    from vip_fvs import core_analysis

    expected = hashlib.sha256(
        json.dumps(raw_query.strip(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    assert pilot_authorization.query_digest(raw_query) == expected
    assert core_analysis._query_digest(raw_query) == expected
    assert pilot_authorization.query_digest(raw_query) == pilot_authorization.query_digest(raw_query.strip())


def test_canonical_query_digest_rejects_non_string_and_normalizes_whitespace() -> None:
    assert pilot_authorization.query_digest("   \t\n ") == pilot_authorization.query_digest("")
    with pytest.raises(pilot_authorization.PilotAuthorizationError, match="PILOT_AUTHORIZATION_QUERY_INVALID"):
        pilot_authorization.query_digest(None)  # type: ignore[arg-type]


def test_v3_schema_conformance_and_fail_closed_validation(tmp_path: Path) -> None:
    schema_path = Path(__file__).resolve().parents[3] / "schemas" / "vip_fvs" / "pilot_authorization.v3.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())

    v3_without_ref = _v3_payload(tmp_path)
    assert validator.is_valid(v3_without_ref)
    path = tmp_path / "v3-no-ref.json"
    path.write_text(json.dumps(v3_without_ref), encoding="utf-8")
    loaded = pilot_authorization.load_pilot_authorization(path)
    assert loaded.schema_version == pilot_authorization.AUTHORIZATION_V3
    assert loaded.record_digest == pilot_authorization.record_digest(loaded)

    v3_with_ref = {
        **v3_without_ref,
        "corpus_separation_ref": {
            "schema_version": "vip_fvs.corpus_separation_ref.v1",
            "artifact_id": "synthetic:evidence",
            "artifact_schema_version": "vip_fvs.corpus_separation_evidence.v1",
            "canonical_content_sha256": "a" * 64,
            "authorized_root_id": "synthetic-root",
            "issuer_policy_ref": "synthetic-policy:v1",
        },
    }
    v3_with_ref["record_digest"] = pilot_authorization.record_digest(v3_with_ref)
    assert validator.is_valid(v3_with_ref)
    path_ref = tmp_path / "v3-with-ref.json"
    path_ref.write_text(json.dumps(v3_with_ref), encoding="utf-8")
    loaded_ref = pilot_authorization.load_pilot_authorization(path_ref)
    assert loaded_ref.corpus_separation_ref == v3_with_ref["corpus_separation_ref"]
    assert loaded_ref.record_digest == pilot_authorization.record_digest(loaded_ref)

    for bad_changes in (
        {"local_only": None},
        {"local_only": False},
        {"schema_version": pilot_authorization.AUTHORIZATION_V2},
        {"unexpected_extra": "nope"},
    ):
        invalid = {**v3_without_ref, **bad_changes}
        assert not validator.is_valid(invalid)


@pytest.mark.parametrize("bad_local_only", [None, False, 1])
def test_strict_local_only_enforced_at_load_and_construction(tmp_path: Path, bad_local_only: object) -> None:
    payload = _v3_payload(tmp_path)
    payload["local_only"] = bad_local_only
    payload["record_digest"] = hashlib.sha256(
        json.dumps({k: v for k, v in payload.items() if k != "record_digest"},
                   sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    path = tmp_path / "bad-local-only.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(pilot_authorization.PilotAuthorizationError, match="LOCAL_ONLY_REQUIRED"):
        pilot_authorization.load_pilot_authorization(path)

    valid_payload = _v3_payload(tmp_path)
    with pytest.raises(pilot_authorization.PilotAuthorizationError, match="LOCAL_ONLY_REQUIRED"):
        pilot_authorization.PilotAuthorization(
            source_path=Path(str(valid_payload["source_path"])),
            source_sha256=str(valid_payload["source_sha256"]),
            purpose=str(valid_payload["purpose"]),
            model_root=Path(str(valid_payload["model_root"])),
            model_revision=str(valid_payload["model_revision"]),
            weights_sha256=str(valid_payload["weights_sha256"]),
            runtime_root=Path(str(valid_payload["runtime_root"])),
            index_root=Path(str(valid_payload["index_root"])),
            output_root=Path(str(valid_payload["output_root"])),
            allowed_stages=tuple(valid_payload["allowed_stages"]),
            authorization_id=str(valid_payload["authorization_id"]),
            source_revision_id=str(valid_payload["source_revision_id"]),
            query_digest=str(valid_payload["query_digest"]),
            semantic_space_id=str(valid_payload["semantic_space_id"]),
            model_identity=str(valid_payload["model_identity"]),
            index_digest=str(valid_payload["index_digest"]),
            local_only=bad_local_only,  # type: ignore[arg-type]
            expires_at=str(valid_payload["expires_at"]),
            revoked=False,
            selected_stream_index=0,
            policy_digest=str(valid_payload["policy_digest"]),
            scope_digest=str(valid_payload["scope_digest"]),
            record_digest=str(valid_payload["record_digest"]),
            schema_version=pilot_authorization.AUTHORIZATION_V3,
        )


def test_require_pilot_authorization_enforces_strict_local_only_and_preserves_legacy_base(tmp_path: Path) -> None:
    legacy_path, legacy_payload = _write_authorization(tmp_path)
    legacy_auth = pilot_authorization.load_pilot_authorization(legacy_path)
    assert legacy_auth.local_only is None

    # Legacy 10-field base record remains accepted when locality is not explicitly required.
    pilot_authorization.require_pilot_authorization(
        legacy_auth,
        source_path=Path(str(legacy_payload["source_path"])),
        model_contract=_model_contract(legacy_payload),
        index_root=Path(str(legacy_payload["index_root"])),
        output_root=Path(str(legacy_payload["output_root"])),
    )

    # When require_local_only=True, even legacy local_only=None is rejected.
    with pytest.raises(pilot_authorization.PilotAuthorizationError, match="LOCAL_ONLY_REQUIRED"):
        pilot_authorization.require_pilot_authorization(
            legacy_auth,
            source_path=Path(str(legacy_payload["source_path"])),
            model_contract=_model_contract(legacy_payload),
            index_root=Path(str(legacy_payload["index_root"])),
            output_root=Path(str(legacy_payload["output_root"])),
            require_local_only=True,
        )

    # Mutated extended record with local_only=None is rejected even without require_local_only=True.
    v3_payload = _v3_payload(tmp_path)
    v3_path = tmp_path / "v3-mutated.json"
    v3_path.write_text(json.dumps(v3_payload), encoding="utf-8")
    v3_auth = pilot_authorization.load_pilot_authorization(v3_path)
    object.__setattr__(v3_auth, "local_only", None)
    with pytest.raises(pilot_authorization.PilotAuthorizationError, match="LOCAL_ONLY_REQUIRED"):
        pilot_authorization.require_pilot_authorization(
            v3_auth,
            source_path=Path(str(v3_payload["source_path"])),
            model_contract=_model_contract(v3_payload),
            index_root=Path(str(v3_payload["index_root"])),
            output_root=Path(str(v3_payload["output_root"])),
        )


def test_require_prepare_authorization_recomputes_record_digest_and_requires_v3(tmp_path: Path) -> None:
    payload = _v3_payload(tmp_path)
    path = tmp_path / "v3-prepare.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    auth = pilot_authorization.load_pilot_authorization(path)
    kwargs = dict(
        source_path=Path(str(payload["source_path"])),
        source_revision_id=str(payload["source_revision_id"]),
        query="target phrase",
        model_root=Path(str(payload["model_root"])),
        model_identity=str(payload["model_identity"]),
        model_revision=str(payload["model_revision"]),
        weights_sha256=str(payload["weights_sha256"]),
        semantic_space_id=str(payload["semantic_space_id"]),
        index_root=Path(str(payload["index_root"])),
        output_root=Path(str(payload["output_root"])),
        selected_stream_index=0,
    )
    assert pilot_authorization.require_prepare_authorization(auth, **kwargs) is None

    # Tampered record_digest is caught directly inside require_prepare_authorization.
    tampered = pilot_authorization.load_pilot_authorization(path)
    object.__setattr__(tampered, "record_digest", "f" * 64)
    with pytest.raises(pilot_authorization.PilotAuthorizationError, match="PREPARE_AUTHORIZATION_RECORD_DIGEST_MISMATCH"):
        pilot_authorization.require_prepare_authorization(tampered, **kwargs)

    # Malformed record_digest is rejected at construction and in require_prepare_authorization.
    with pytest.raises(pilot_authorization.PilotAuthorizationError, match="PILOT_AUTHORIZATION_RECORD_DIGEST_INVALID"):
        pilot_authorization.PilotAuthorization(
            source_path=auth.source_path,
            source_sha256=auth.source_sha256,
            purpose=auth.purpose,
            model_root=auth.model_root,
            model_revision=auth.model_revision,
            weights_sha256=auth.weights_sha256,
            runtime_root=auth.runtime_root,
            index_root=auth.index_root,
            output_root=auth.output_root,
            allowed_stages=auth.allowed_stages,
            authorization_id=auth.authorization_id,
            source_revision_id=auth.source_revision_id,
            query_digest=auth.query_digest,
            semantic_space_id=auth.semantic_space_id,
            model_identity=auth.model_identity,
            index_digest=auth.index_digest,
            local_only=True,
            expires_at=auth.expires_at,
            revoked=False,
            selected_stream_index=0,
            policy_digest=auth.policy_digest,
            scope_digest=auth.scope_digest,
            record_digest="not-a-hex-digest",
            schema_version=pilot_authorization.AUTHORIZATION_V3,
        )

    # Legacy v2 schema is refused fail-closed without auto-upgrade.
    v2_auth = pilot_authorization.load_pilot_authorization(path)
    object.__setattr__(v2_auth, "schema_version", pilot_authorization.AUTHORIZATION_V2)
    object.__setattr__(v2_auth, "record_digest", pilot_authorization.record_digest(v2_auth))
    with pytest.raises(pilot_authorization.PilotAuthorizationError, match="PREPARE_AUTHORIZATION_SCHEMA_VERSION_MISMATCH"):
        pilot_authorization.require_prepare_authorization(v2_auth, **kwargs)


def test_content_bound_index_digest_empty_single_multi_symlink_and_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    empty_root = tmp_path / "empty-index"
    assert pilot_authorization.index_digest(empty_root) == pilot_authorization.EMPTY_INDEX_DIGEST
    (empty_root / "generations").mkdir(parents=True)
    assert pilot_authorization.index_digest(empty_root) == pilot_authorization.EMPTY_INDEX_DIGEST

    # Single generation matches raw manifest.json bytes SHA-256.
    gen_a = empty_root / "generations" / "gen-a"
    gen_a.mkdir()
    manifest_a = b'{"generation_id":"gen-a","schema_version":"v1"}\n'
    (gen_a / "manifest.json").write_bytes(manifest_a)
    expected_single = hashlib.sha256(manifest_a).hexdigest()
    assert pilot_authorization.index_digest(empty_root) == expected_single

    # Symlinked and relative index_root produce the exact same content-bound digest.
    symlink_root = tmp_path / "index-link"
    symlink_root.symlink_to(empty_root, target_is_directory=True)
    assert pilot_authorization.index_digest(symlink_root) == expected_single
    monkeypatch.chdir(tmp_path)
    assert pilot_authorization.index_digest(Path("empty-index")) == expected_single

    # Mutating manifest bytes changes the digest.
    manifest_a_v2 = b'{"generation_id":"gen-a","schema_version":"v2"}\n'
    (gen_a / "manifest.json").write_bytes(manifest_a_v2)
    assert pilot_authorization.index_digest(empty_root) != expected_single
    assert pilot_authorization.index_digest(empty_root) == hashlib.sha256(manifest_a_v2).hexdigest()

    # Multi-generation produces canonical sorted generation manifest digest.
    gen_b = empty_root / "generations" / "gen-b"
    gen_b.mkdir()
    manifest_b = b'{"generation_id":"gen-b","schema_version":"v1"}\n'
    (gen_b / "manifest.json").write_bytes(manifest_b)
    multi = pilot_authorization.index_digest(empty_root)
    assert multi != hashlib.sha256(manifest_a_v2).hexdigest()
    assert pilot_authorization.index_digest(empty_root, generation_id="gen-b") == hashlib.sha256(manifest_b).hexdigest()

    # Missing or symlinked manifest inside a generation fails closed.
    bad_root = tmp_path / "bad-index"
    bad_gen = bad_root / "generations" / "gen-broken"
    bad_gen.mkdir(parents=True)
    with pytest.raises(pilot_authorization.PilotAuthorizationError, match="INDEX_MANIFEST_INVALID"):
        pilot_authorization.index_digest(bad_root)

    target_manifest = tmp_path / "outside-manifest.json"
    target_manifest.write_bytes(b"{}")
    (bad_gen / "manifest.json").symlink_to(target_manifest)
    with pytest.raises(pilot_authorization.PilotAuthorizationError, match="INDEX_MANIFEST_INVALID"):
        pilot_authorization.index_digest(bad_root)

