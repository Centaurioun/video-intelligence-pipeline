"""Unit and JSON Schema contract tests for dedicated RETRIEVAL authorization."""
from __future__ import annotations

import dataclasses
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from vip_fvs import retrieval_authorization as ra
from vip_fvs.pilot_authorization import PilotAuthorization


def _schema_validator() -> Draft202012Validator:
    schema_path = (
        Path(__file__).resolve().parents[3]
        / "schemas"
        / "vip_fvs"
        / "retrieval_authorization.v1.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker())


def _payload(tmp_path: Path, **overrides: object) -> dict[str, object]:
    index_root = tmp_path / "index"
    model_root = tmp_path / "model"
    record: dict[str, object] = {
        "schema_version": ra.RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION,
        "authorization_id": "retrieval-auth-001",
        "purpose": "synthetic local retrieval contract test",
        "index_root": str(index_root.resolve()),
        "index_digest": ra.compute_index_digest(index_root),
        "generation_id": "gen-abc123",
        "model_root": str(model_root.resolve()),
        "model_identity": "google/siglip2-base-patch16-224",
        "model_revision": "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        "weights_sha256": "a" * 64,
        "semantic_space_id": "space-abc123",
        "allowed_stages": ["query"],
        "local_only": True,
        "revoked": False,
        "expires_at": "2999-01-01T00:00:00+00:00",
        "policy_digest": "b" * 64,
        "scope_digest": "c" * 64,
    }
    record.update(overrides)
    if "record_digest" not in overrides:
        record["record_digest"] = ra.compute_retrieval_record_digest(record)
    return record


def _write_auth(tmp_path: Path, name: str = "retrieval-auth.json", **overrides: object) -> tuple[Path, dict[str, object]]:
    payload = _payload(tmp_path, **overrides)
    path = tmp_path / name
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path, payload


def test_schema_accepts_valid_single_and_multi_source_records(tmp_path: Path) -> None:
    validator = _schema_validator()

    single_path, single_payload = _write_auth(tmp_path, "single.json")
    assert validator.is_valid(single_payload)
    single_token = ra.load_retrieval_authorization(single_path)
    assert single_token.manifest_digest is None
    assert single_token.query_digest is None
    assert single_token.allowed_stages == ("query",)

    multi_path, multi_payload = _write_auth(
        tmp_path,
        "multi.json",
        manifest_digest="d" * 64,
        query_digest=ra.compute_query_digest("red harbor"),
    )
    assert validator.is_valid(multi_payload)
    multi_token = ra.load_retrieval_authorization(multi_path)
    assert multi_token.manifest_digest == "d" * 64
    assert multi_token.query_digest == ra.compute_query_digest("red harbor")


@pytest.mark.parametrize(
    ("stage_list", "expected_code"),
    [
        (["BUILD"], "BUILD_STAGE_FORBIDDEN"),
        (["query", "BUILD"], "BUILD_STAGE_FORBIDDEN"),
        (["query", "decode"], "BUILD_STAGE_FORBIDDEN"),
        (["query", "embed"], "BUILD_STAGE_FORBIDDEN"),
        (["query", "index"], "BUILD_STAGE_FORBIDDEN"),
        (["query", "refine"], "BUILD_STAGE_FORBIDDEN"),
        (["query", "render"], "BUILD_STAGE_FORBIDDEN"),
        (["query", "export"], "BUILD_STAGE_FORBIDDEN"),
        (["query", "other"], "OPERATION_SCOPE_MISMATCH"),
        (["query", "query"], "ALLOWED_STAGES_DUPLICATED"),
        ([], "ALLOWED_STAGES_INVALID"),
    ],
)
def test_loader_rejects_build_refine_or_invalid_stages(
    tmp_path: Path, stage_list: list[str], expected_code: str,
) -> None:
    validator = _schema_validator()
    path, payload = _write_auth(tmp_path, allowed_stages=stage_list)
    assert not validator.is_valid(payload)
    with pytest.raises(ra.RetrievalAuthorizationError, match=expected_code):
        ra.load_retrieval_authorization(path)


def test_loader_rejects_legacy_pilot_build_token(tmp_path: Path) -> None:
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic")
    legacy = {
        "source_path": str(source.resolve()),
        "source_sha256": "1" * 64,
        "purpose": "build pilot",
        "model_root": str((tmp_path / "model").resolve()),
        "model_revision": "r1",
        "weights_sha256": "2" * 64,
        "runtime_root": str((tmp_path / "runtime").resolve()),
        "index_root": str((tmp_path / "index").resolve()),
        "output_root": str((tmp_path / "output").resolve()),
        "allowed_stages": ["decode", "embed", "index", "query"],
    }
    path = tmp_path / "pilot.json"
    path.write_text(json.dumps(legacy), encoding="utf-8")
    with pytest.raises(ra.RetrievalAuthorizationError, match="BUILD_TOKEN_FORBIDDEN"):
        ra.load_retrieval_authorization(path)


@pytest.mark.parametrize(
    ("overrides", "expected_code"),
    [
        ({"record_digest": "0" * 64}, "RECORD_DIGEST_MISMATCH"),
        ({"local_only": False}, "LOCAL_ONLY_REQUIRED"),
        ({"revoked": "false"}, "REVOCATION_FLAG_INVALID"),
        ({"revoked": 0}, "REVOCATION_FLAG_INVALID"),
        ({"revoked": None}, "REVOCATION_FLAG_INVALID"),
        ({"expires_at": "not-a-timestamp"}, "EXPIRY_INVALID"),
        ({"expires_at": "2999-01-01T00:00:00"}, "EXPIRY_INVALID"),
        ({"schema_version": "vip_fvs.retrieval_authorization.v99"}, "SCHEMA_INVALID"),
        ({"index_root": "relative/index"}, "INDEX_ROOT_MUST_BE_ABSOLUTE"),
        ({"model_root": "relative/model"}, "MODEL_ROOT_MUST_BE_ABSOLUTE"),
        ({"index_digest": "not-a-sha"}, "INDEX_DIGEST_INVALID"),
        ({"weights_sha256": "not-a-sha"}, "WEIGHTS_SHA256_INVALID"),
        ({"manifest_digest": None}, "MANIFEST_DIGEST_INVALID"),
        ({"query_digest": None}, "QUERY_DIGEST_INVALID"),
        ({"extra_unknown_field": True}, "SCHEMA_INVALID"),
    ],
)
def test_loader_rejects_malformed_or_tampered_records(
    tmp_path: Path, overrides: dict[str, object], expected_code: str,
) -> None:
    path, _ = _write_auth(tmp_path, **overrides)
    with pytest.raises(ra.RetrievalAuthorizationError, match=expected_code):
        ra.load_retrieval_authorization(path)


def test_loader_rejects_duplicate_json_keys_and_symlinks(tmp_path: Path) -> None:
    path, payload = _write_auth(tmp_path, "valid.json")
    symlink = tmp_path / "link.json"
    symlink.symlink_to(path)
    with pytest.raises(ra.RetrievalAuthorizationError, match="SYMLINK_REFUSED"):
        ra.load_retrieval_authorization(symlink)

    dup_path = tmp_path / "dup.json"
    raw = json.dumps(payload)
    dup_raw = raw[:-1] + ', "revoked": true}'
    dup_path.write_text(dup_raw, encoding="utf-8")
    with pytest.raises(ra.RetrievalAuthorizationError, match="SCHEMA_INVALID"):
        ra.load_retrieval_authorization(dup_path)


def test_require_retrieval_authorization_enforces_lifecycle_digest_and_scope(tmp_path: Path) -> None:
    path, payload = _write_auth(
        tmp_path,
        manifest_digest="d" * 64,
        query_digest=ra.compute_query_digest("sunset"),
    )
    token = ra.load_retrieval_authorization(path)
    now = datetime(2026, 12, 24, 0, 0, tzinfo=timezone.utc)

    # Valid call passes.
    ra.require_retrieval_authorization(
        token,
        index_root=tmp_path / "index",
        model_root=tmp_path / "model",
        generation_id="gen-abc123",
        semantic_space_id="space-abc123",
        manifest_digest="d" * 64,
        require_manifest_digest=True,
        model_identity="google/siglip2-base-patch16-224",
        model_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        weights_sha256="a" * 64,
        query="sunset",
        now=now,
    )

    # Missing token fails closed.
    with pytest.raises(ra.RetrievalAuthorizationError, match="RETRIEVAL_AUTHORIZATION_REQUIRED"):
        ra.require_retrieval_authorization(
            None,
            index_root=tmp_path / "index",
            generation_id="gen-abc123",
            semantic_space_id="space-abc123",
            model_identity="google/siglip2-base-patch16-224",
            model_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
            weights_sha256="a" * 64,
            now=now,
        )

    # PilotAuthorization BUILD token fails closed.
    source = tmp_path / "src.mp4"
    source.write_bytes(b"abc")
    build_token = PilotAuthorization(
        source_path=source,
        source_sha256="1" * 64,
        purpose="build",
        model_root=tmp_path / "model",
        model_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        weights_sha256="a" * 64,
        runtime_root=tmp_path / "runtime",
        index_root=tmp_path / "index",
        output_root=tmp_path / "output",
        allowed_stages=("decode", "embed", "index", "query"),
    )
    with pytest.raises(ra.RetrievalAuthorizationError, match="BUILD_TOKEN_FORBIDDEN"):
        ra.require_retrieval_authorization(
            build_token,
            index_root=tmp_path / "index",
            generation_id="gen-abc123",
            semantic_space_id="space-abc123",
            model_identity="google/siglip2-base-patch16-224",
            model_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
            weights_sha256="a" * 64,
            now=now,
        )

    # Forged in-memory record_digest fails closed.
    tampered = dataclasses.replace(token, generation_id="gen-tampered")
    with pytest.raises(ra.RetrievalAuthorizationError, match="RECORD_DIGEST_MISMATCH"):
        ra.require_retrieval_authorization(
            tampered,
            index_root=tmp_path / "index",
            generation_id="gen-tampered",
            semantic_space_id="space-abc123",
            model_identity="google/siglip2-base-patch16-224",
            model_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
            weights_sha256="a" * 64,
            now=now,
        )

    # Revoked and expired fail closed.
    revoked_path, _ = _write_auth(tmp_path, "revoked.json", revoked=True)
    with pytest.raises(ra.RetrievalAuthorizationError, match="RETRIEVAL_AUTHORIZATION_REVOKED"):
        ra.require_retrieval_authorization(
            ra.load_retrieval_authorization(revoked_path),
            index_root=tmp_path / "index",
            generation_id="gen-abc123",
            semantic_space_id="space-abc123",
            model_identity="google/siglip2-base-patch16-224",
            model_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
            weights_sha256="a" * 64,
            now=now,
        )

    expired_path, _ = _write_auth(tmp_path, "expired.json", expires_at="2020-01-01T00:00:00+00:00")
    with pytest.raises(ra.RetrievalAuthorizationError, match="RETRIEVAL_AUTHORIZATION_EXPIRED"):
        ra.require_retrieval_authorization(
            ra.load_retrieval_authorization(expired_path),
            index_root=tmp_path / "index",
            generation_id="gen-abc123",
            semantic_space_id="space-abc123",
            model_identity="google/siglip2-base-patch16-224",
            model_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
            weights_sha256="a" * 64,
            now=now,
        )

    # Scope mismatches fail closed.
    mismatches = [
        ({"generation_id": "gen-other"}, "GENERATION_ID_MISMATCH"),
        ({"semantic_space_id": "space-other"}, "SEMANTIC_SPACE_ID_MISMATCH"),
        ({"manifest_digest": "e" * 64, "require_manifest_digest": True}, "MANIFEST_DIGEST_MISMATCH"),
        ({"model_identity": "other/model"}, "MODEL_IDENTITY_MISMATCH"),
        ({"model_revision": "other-rev"}, "MODEL_REVISION_MISMATCH"),
        ({"weights_sha256": "f" * 64}, "WEIGHTS_DIGEST_MISMATCH"),
        ({"index_root": tmp_path / "other-index"}, "INDEX_ROOT_MISMATCH"),
        ({"query": "different query"}, "QUERY_DIGEST_MISMATCH"),
    ]
    for change, code in mismatches:
        kwargs = dict(
            index_root=tmp_path / "index",
            model_root=tmp_path / "model",
            generation_id="gen-abc123",
            semantic_space_id="space-abc123",
            manifest_digest="d" * 64,
            require_manifest_digest=True,
            model_identity="google/siglip2-base-patch16-224",
            model_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
            weights_sha256="a" * 64,
            query="sunset",
            now=now,
        )
        kwargs.update(change)
        with pytest.raises(ra.RetrievalAuthorizationError, match=code):
            ra.require_retrieval_authorization(token, **kwargs)
