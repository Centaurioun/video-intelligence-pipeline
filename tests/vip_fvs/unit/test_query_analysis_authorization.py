from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from vip_fvs.pilot_authorization import PilotAuthorization
from vip_fvs.query_analysis_authorization import QueryAnalysisScope, require_query_analysis_authorization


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


def test_revocation_recheck_is_required_before_publication(tmp_path):
    scope = _scope(tmp_path)
    revoked = _authorization(scope, revoked=True)
    with pytest.raises(ValueError, match="QUERY_ANALYSIS_AUTHORIZATION_REVOKED"):
        require_query_analysis_authorization(revoked, scope)
