from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from dataclasses import replace
from pathlib import Path

import pytest

from vip_fvs.pilot_authorization import PilotAuthorization
import vip_fvs.query_analysis_authorization as authorization_module
from vip_fvs.query_analysis_authorization import QueryAnalysisScope, require_query_analysis_authorization


def _require_synthetic_fixture_grant(*args, **kwargs):
    loader = getattr(authorization_module, "load_synthetic_fixture_grant", None)
    operation = getattr(authorization_module, "require_synthetic_fixture_grant", None)
    assert callable(loader) and callable(operation), "synthetic fixture grant validator is not implemented"
    grant = loader(args[0])
    operation(grant, args[1], **kwargs)
    return grant


def _scope(tmp_path: Path) -> QueryAnalysisScope:
    src = tmp_path / "source.mp4"
    src.write_bytes(b"synthetic only")
    return QueryAnalysisScope(src, "revision-1", "c" * 64, "a" * 64, tmp_path / "model", "model-1", "rev-1", "b" * 64,
                              "space-1", tmp_path / "index", tmp_path / "output", 2)


def _authorization(scope: QueryAnalysisScope, **changes) -> PilotAuthorization:
    index_digest = hashlib.sha256(json.dumps(str(scope.index_root.resolve()), sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    values = dict(
        source_path=scope.source_path, source_sha256="c" * 64, purpose="query-driven semantic retrieval",
        model_root=scope.model_root, model_revision=scope.model_revision, weights_sha256=scope.weights_sha256,
        runtime_root=scope.model_root, index_root=scope.index_root, output_root=scope.output_root,
        allowed_stages=("decode", "embed", "index", "probe", "retrieve"), authorization_id="owner-grant-1",
        source_revision_id=scope.source_revision_id, model_identity=scope.model_identity, query_digest=scope.query_digest,
        semantic_space_id=scope.semantic_space_id, index_digest=index_digest, local_only=True,
        expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(), revoked=False,
        selected_stream_index=scope.selected_stream_index, record_digest="d" * 64, policy_digest="e" * 64,
        scope_digest="f" * 64,
    )
    values.update(changes)
    values["record_digest"] = None
    candidate = PilotAuthorization(**values)
    body = {
        "source_path": str(candidate.source_path), "source_sha256": candidate.source_sha256,
        "purpose": candidate.purpose, "model_root": str(candidate.model_root),
        "model_revision": candidate.model_revision, "weights_sha256": candidate.weights_sha256,
        "runtime_root": str(candidate.runtime_root), "index_root": str(candidate.index_root),
        "output_root": str(candidate.output_root), "allowed_stages": list(candidate.allowed_stages),
        "authorization_id": candidate.authorization_id, "source_revision_id": candidate.source_revision_id,
        "query_digest": candidate.query_digest, "semantic_space_id": candidate.semantic_space_id,
        "model_identity": candidate.model_identity, "index_digest": candidate.index_digest,
        "local_only": candidate.local_only, "expires_at": candidate.expires_at,
        "revoked": candidate.revoked, "selected_stream_index": candidate.selected_stream_index,
        "policy_digest": candidate.policy_digest, "scope_digest": candidate.scope_digest,
    }
    values["record_digest"] = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return PilotAuthorization(**values)


def test_missing_expired_or_revoked_grant_prevents_source_read(tmp_path):
    scope = _scope(tmp_path)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED"):
        require_query_analysis_authorization(None, scope)
    for fields, code in [
        ({"revoked": True}, "QUERY_ANALYSIS_AUTHORIZATION_REVOKED"),
        ({"expires_at": "2020-01-01T00:00:00+00:00"}, "QUERY_ANALYSIS_AUTHORIZATION_EXPIRED"),
    ]:
        auth = _authorization(scope, **fields)
        with pytest.raises(ValueError, match=code):
            require_query_analysis_authorization(auth, scope)


@pytest.mark.parametrize("field", ["source_revision_id", "source_sha256", "selected_stream_index", "model_identity", "model_revision", "semantic_space_id", "output_root"])
def test_mismatched_revision_stream_model_space_and_output_refuse(tmp_path, field):
    scope = _scope(tmp_path)
    auth = _authorization(scope)
    wrong = {"source_revision_id": "other", "source_sha256": "9" * 64, "selected_stream_index": 1, "model_identity": "other",
             "model_revision": "other", "semantic_space_id": "other", "output_root": tmp_path / "other"}[field]
    changed = QueryAnalysisScope(**{**scope.__dict__, field: wrong})
    with pytest.raises(ValueError):
        require_query_analysis_authorization(auth, changed)


def test_query_only_rights_do_not_require_refine(tmp_path):
    scope = _scope(tmp_path)
    require_query_analysis_authorization(_authorization(scope), scope)


def test_grant_lacking_query_retrieval_stage_refuses(tmp_path):
    scope = _scope(tmp_path)
    auth = _authorization(scope, allowed_stages=("decode", "embed", "index", "probe"))
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_OPERATION_SCOPE_MISMATCH"):
        require_query_analysis_authorization(auth, scope)


def test_refine_grant_is_not_treated_as_query_only(tmp_path):
    scope = _scope(tmp_path)
    auth = _authorization(scope, allowed_stages=("decode", "embed", "index", "probe", "retrieve", "refine"))
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_OPERATION_SCOPE_MISMATCH"):
        require_query_analysis_authorization(auth, scope)


def test_grant_without_exact_query_scope_is_not_authorized(tmp_path):
    scope = _scope(tmp_path)
    auth = _authorization(scope, query_digest=None)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED"):
        require_query_analysis_authorization(auth, scope)


def test_direct_pilot_authorization_with_inconsistent_record_digest_refuses(tmp_path):
    scope = _scope(tmp_path)
    auth = replace(_authorization(scope), record_digest="d" * 64)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_RECORD_DIGEST_MISMATCH"):
        require_query_analysis_authorization(auth, scope)


def test_revocation_recheck_is_required_before_publication(tmp_path):
    scope = _scope(tmp_path)
    revoked = _authorization(scope, revoked=True)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_AUTHORIZATION_REVOKED"):
        require_query_analysis_authorization(revoked, scope)


def _synthetic_fixture_grant(tmp_path: Path, **changes):
    source = tmp_path / "fixture.mp4"
    source.write_bytes(b"generated synthetic fixture")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    output = tmp_path / "output"
    output.mkdir(exist_ok=True)
    grant = {
        "schema_version": 1,
        "grant_kind": "SYNTHETIC_FIXTURE_ONLY",
        "source_kind": "synthetic",
        "generator": "unit-generated-fixture",
        "operation": "analyze-local",
        "occurrence_id": "fixture-occurrence-01",
        "authorization_id": "fixture-grant-01",
        "source_locator": str(source.resolve()),
        "source_revision_id": "fixture-revision-01",
        "source_sha256": digest,
        "source_byte_count": source.stat().st_size,
        "selected_stream_index": 0,
        "timebase_num": 1,
        "timebase_den": 5,
        "query_digest": hashlib.sha256(b"red kite").hexdigest(),
        "model_identity": "synthetic-model",
        "model_revision": "synthetic-model-revision",
        "weights_sha256": "1" * 64,
        "semantic_space_id": "synthetic-space-v1",
        "output_root": str(output.resolve()),
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        "revoked": False,
    }
    grant.update(changes)
    grant_path = tmp_path / "fixture.grant.json"
    grant_path.write_text(json.dumps(grant, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    scope = {
        "source_locator": str(source.resolve()), "source_revision_id": "fixture-revision-01",
        "authorization_id": "fixture-grant-01",
        "source_sha256": digest, "source_byte_count": source.stat().st_size,
        "occurrence_id": "fixture-occurrence-01", "selected_stream_index": 0,
        "timebase_num": 1, "timebase_den": 5,
        "query_digest": hashlib.sha256(b"red kite").hexdigest(),
        "model_identity": "synthetic-model", "model_revision": "synthetic-model-revision",
        "weights_sha256": "1" * 64,
        "semantic_space_id": "synthetic-space-v1", "output_root": str(output.resolve()),
        "operation": "analyze-local",
    }
    return grant_path, scope


def test_synthetic_fixture_grant_requires_explicit_fixture_identity_and_exact_scope(tmp_path):
    grant_path, scope = _synthetic_fixture_grant(tmp_path)
    grant = _require_synthetic_fixture_grant(grant_path, scope)
    assert grant.occurrence_id == "fixture-occurrence-01"
    assert grant.source_revision_id == "fixture-revision-01"
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED"):
        _require_synthetic_fixture_grant(grant_path, scope, real_mode=True)


@pytest.mark.parametrize("field", ["occurrence_id", "source_revision_id", "source_sha256", "source_byte_count",
                                    "selected_stream_index", "timebase_num", "timebase_den", "query_digest",
                                    "model_identity", "model_revision", "weights_sha256", "semantic_space_id",
                                    "output_root", "operation"])
def test_synthetic_fixture_grant_refuses_scope_mismatch(tmp_path, field):
    grant_path, scope = _synthetic_fixture_grant(tmp_path)
    scope[field] = "mismatch"
    with pytest.raises(ValueError, match="SYNTHETIC_FIXTURE_GRANT_SCOPE_MISMATCH"):
        _require_synthetic_fixture_grant(grant_path, scope)


@pytest.mark.parametrize("changes,code", [
    ({"revoked": True}, "SYNTHETIC_FIXTURE_GRANT_REVOKED"),
    ({"expires_at": "2020-01-01T00:00:00+00:00"}, "SYNTHETIC_FIXTURE_GRANT_EXPIRED"),
])
def test_synthetic_fixture_grant_rechecks_expiry_and_revocation(tmp_path, changes, code):
    grant_path, scope = _synthetic_fixture_grant(tmp_path, **changes)
    with pytest.raises(ValueError, match=code):
        _require_synthetic_fixture_grant(grant_path, scope)
