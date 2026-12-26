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


def _preflight_scope(scope: QueryAnalysisScope):
    return authorization_module.QueryAnalysisPreflightScope(
        source_path=scope.source_path,
        source_revision_id=scope.source_revision_id,
        query_digest=scope.query_digest,
        model_root=scope.model_root,
        model_identity=scope.model_identity,
        model_revision=scope.model_revision,
        weights_sha256=scope.weights_sha256,
        index_root=scope.index_root,
        output_root=scope.output_root,
        selected_stream_index=scope.selected_stream_index,
    )


def test_preflight_authorization_symbol_and_valid_path(tmp_path):
    assert hasattr(authorization_module, "QueryAnalysisPreflightScope")
    assert hasattr(authorization_module, "preflight_query_analysis_authorization")
    assert "QueryAnalysisPreflightScope" in authorization_module.__all__
    assert "preflight_query_analysis_authorization" in authorization_module.__all__
    scope = _scope(tmp_path)
    auth = _authorization(scope)
    authorization_module.preflight_query_analysis_authorization(auth, _preflight_scope(scope))


def test_preflight_authorization_rejects_missing_tampered_revoked_expired_locality_and_stages(tmp_path):
    scope = _scope(tmp_path)
    preflight = _preflight_scope(scope)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED"):
        authorization_module.preflight_query_analysis_authorization(None, preflight)

    missing_sem = _authorization(scope, semantic_space_id=None)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED"):
        authorization_module.preflight_query_analysis_authorization(missing_sem, preflight)

    whitespace_sem = _authorization(scope)
    object.__setattr__(whitespace_sem, "semantic_space_id", "   ")
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED"):
        authorization_module.preflight_query_analysis_authorization(whitespace_sem, preflight)

    tampered = replace(_authorization(scope), record_digest="d" * 64)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_RECORD_DIGEST_MISMATCH"):
        authorization_module.preflight_query_analysis_authorization(tampered, preflight)

    for fields, code in [
        ({"revoked": True}, "QUERY_ANALYSIS_AUTHORIZATION_REVOKED"),
        ({"expires_at": "2020-01-01T00:00:00+00:00"}, "QUERY_ANALYSIS_AUTHORIZATION_EXPIRED"),
        ({"allowed_stages": ("decode", "embed", "index", "probe")}, "QUERY_ANALYSIS_OPERATION_SCOPE_MISMATCH"),
        ({"allowed_stages": ("decode", "embed", "index", "probe", "retrieve", "refine")}, "QUERY_ANALYSIS_OPERATION_SCOPE_MISMATCH"),
    ]:
        auth = _authorization(scope, **fields)
        with pytest.raises(ValueError, match=code):
            authorization_module.preflight_query_analysis_authorization(auth, preflight)

    local_none = _authorization(scope)
    object.__setattr__(local_none, "local_only", None)
    object.__setattr__(local_none, "record_digest", authorization_module._loaded_authorization_record_digest(local_none))
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED"):
        authorization_module.preflight_query_analysis_authorization(local_none, preflight)

    local_false = _authorization(scope)
    object.__setattr__(local_false, "local_only", False)
    body_local_false = {
        "source_path": str(local_false.source_path), "source_sha256": local_false.source_sha256,
        "purpose": local_false.purpose, "model_root": str(local_false.model_root),
        "model_revision": local_false.model_revision, "weights_sha256": local_false.weights_sha256,
        "runtime_root": str(local_false.runtime_root), "index_root": str(local_false.index_root),
        "output_root": str(local_false.output_root), "allowed_stages": list(local_false.allowed_stages),
        "authorization_id": local_false.authorization_id, "source_revision_id": local_false.source_revision_id,
        "query_digest": local_false.query_digest, "semantic_space_id": local_false.semantic_space_id,
        "model_identity": local_false.model_identity, "index_digest": local_false.index_digest,
        "local_only": False, "expires_at": local_false.expires_at,
        "revoked": local_false.revoked, "selected_stream_index": local_false.selected_stream_index,
        "policy_digest": local_false.policy_digest, "scope_digest": local_false.scope_digest,
    }
    object.__setattr__(local_false, "record_digest", hashlib.sha256(json.dumps(body_local_false, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest())
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_LOCAL_ONLY_REQUIRED"):
        authorization_module.preflight_query_analysis_authorization(local_false, preflight)


def test_preflight_and_full_authorization_require_nonnegative_stream_on_both_sides(tmp_path):
    scope = _scope(tmp_path)
    preflight = _preflight_scope(scope)
    auth_no_stream = _authorization(scope, selected_stream_index=None)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_STREAM_SCOPE_REQUIRED"):
        authorization_module.preflight_query_analysis_authorization(auth_no_stream, preflight)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_STREAM_SCOPE_REQUIRED"):
        require_query_analysis_authorization(auth_no_stream, scope)

    auth_valid = _authorization(scope)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_STREAM_SCOPE_REQUIRED"):
        authorization_module.preflight_query_analysis_authorization(auth_valid, replace(preflight, selected_stream_index=None))


@pytest.mark.parametrize(
    ("field", "wrong_value", "expected_code"),
    [
        ("source_path", Path("/other/source.mp4"), "QUERY_ANALYSIS_SOURCE_PATH_SCOPE_MISMATCH"),
        ("source_revision_id", "revision-other", "QUERY_ANALYSIS_SOURCE_REVISION_SCOPE_MISMATCH"),
        ("query_digest", "9" * 64, "QUERY_ANALYSIS_QUERY_DIGEST_SCOPE_MISMATCH"),
        ("model_root", Path("/other/model"), "QUERY_ANALYSIS_MODEL_ROOT_SCOPE_MISMATCH"),
        ("model_identity", "other-model", "QUERY_ANALYSIS_MODEL_IDENTITY_SCOPE_MISMATCH"),
        ("model_revision", "other-rev", "QUERY_ANALYSIS_MODEL_REVISION_SCOPE_MISMATCH"),
        ("weights_sha256", "9" * 64, "QUERY_ANALYSIS_WEIGHTS_DIGEST_SCOPE_MISMATCH"),
        ("index_root", Path("/other/index"), "QUERY_ANALYSIS_INDEX_ROOT_SCOPE_MISMATCH"),
        ("output_root", Path("/other/output"), "QUERY_ANALYSIS_OUTPUT_ROOT_SCOPE_MISMATCH"),
        ("selected_stream_index", 1, "QUERY_ANALYSIS_STREAM_SCOPE_MISMATCH"),
    ],
)
def test_preflight_authorization_rejects_scope_mismatches(tmp_path, field, wrong_value, expected_code):
    scope = _scope(tmp_path)
    auth = _authorization(scope)
    preflight = replace(_preflight_scope(scope), **{field: wrong_value})
    with pytest.raises(ValueError, match=expected_code):
        authorization_module.preflight_query_analysis_authorization(auth, preflight)


def test_preflight_authorization_rejects_index_digest_mismatch(tmp_path):
    scope = _scope(tmp_path)
    auth = _authorization(scope, index_digest="0" * 64)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_INDEX_DIGEST_MISMATCH"):
        authorization_module.preflight_query_analysis_authorization(auth, _preflight_scope(scope))


def test_full_authorization_rejects_empty_or_mismatched_semantic_space_and_source_digest(tmp_path):
    import inspect

    assert "verify_semantic_space" not in inspect.signature(require_query_analysis_authorization).parameters
    scope = _scope(tmp_path)
    auth = _authorization(scope)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED"):
        require_query_analysis_authorization(auth, replace(scope, semantic_space_id=""))
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED"):
        require_query_analysis_authorization(auth, replace(scope, source_sha256="not-a-digest"))
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_SEMANTIC_SPACE_SCOPE_MISMATCH"):
        require_query_analysis_authorization(auth, replace(scope, semantic_space_id="wrong-space"))
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_SOURCE_DIGEST_SCOPE_MISMATCH"):
        require_query_analysis_authorization(auth, replace(scope, source_sha256="9" * 64))
