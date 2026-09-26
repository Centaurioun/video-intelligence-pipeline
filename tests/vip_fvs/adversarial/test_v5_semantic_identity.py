"""V5 RED contracts for semantic-space and retrieval-generation identity binding."""
from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path

import pytest
from types import SimpleNamespace
from gate0.canonical_json import canonical_bytes

from persistent_local_index.model_space import semantic_space_id
from persistent_local_index.model_space import build_generation_spec
from vip_fvs.pilot_authorization import PilotAuthorizationError, require_prepare_authorization
from vip_fvs.review_bundle import ReviewBundle
from vip_fvs.real_source_service import RealSourceRequest, _authorize_prepare


def _source(tmp_path: Path) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / "generated-v5-source.mp4"
    path.write_bytes(b"generated V5 fixture; never archive media")
    return path


def _runtime_space():
    from vip_fvs.retrieval_adapter import fake_semantic_space

    return fake_semantic_space()


def _request(tmp_path: Path, space, *, semantic_id: str | None = None) -> RealSourceRequest:
    source = _source(tmp_path)
    from tests.vip_fvs.unit.test_real_source_service import _typed_request
    request = _typed_request(source, tmp_path, query="target phrase", source_revision_id="generated-v5-rev")
    request = replace(request, runtime=type("Runtime", (), {"semantic_space": space})())
    if semantic_id is not None:
        payload = json.loads(request.authorization_path.read_text(encoding="utf-8"))
        payload["semantic_space_id"] = semantic_id
        payload["record_digest"] = hashlib.sha256(
            canonical_bytes({key: value for key, value in payload.items() if key != "record_digest"})
        ).hexdigest()
        request.authorization_path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
        request = replace(request, authorization_record_digest=payload["record_digest"])
    return request


def test_semantic_space_id_changes_when_processor_identity_changes():
    original = _runtime_space()
    changed = replace(original, processor_digest="1" * 64)
    assert semantic_space_id(original) != semantic_space_id(changed)


def test_service_rejects_same_model_with_different_semantic_space(tmp_path: Path):
    space_a = _runtime_space()
    space_b = replace(space_a, processor_digest="1" * 64)
    request = _request(tmp_path, space_b, semantic_id=semantic_space_id(space_a))
    with pytest.raises(Exception, match="SEMANTIC_SPACE_ID_MISMATCH"):
        _authorize_prepare(request)


def test_service_rejects_revision_alias_and_accepts_canonical_id(tmp_path: Path):
    space = _runtime_space()
    revision_alias = _request(tmp_path / "alias", space, semantic_id=space.frozen_revision)
    with pytest.raises(Exception, match="SEMANTIC_SPACE_ID_MISMATCH"):
        _authorize_prepare(revision_alias)

    canonical = _request(tmp_path / "canonical", space, semantic_id=semantic_space_id(space))
    _authorize_prepare(canonical)


def test_post_runtime_owner_check_requires_canonical_semantic_space_id(tmp_path: Path):
    space = _runtime_space()
    request = _request(tmp_path, space)
    values = json.loads(request.authorization_path.read_text(encoding="utf-8"))
    values["source_path"] = request.source_path
    values["model_root"] = tmp_path / "model"
    values["runtime_root"] = tmp_path / "runtime"
    values["index_root"] = request.index_root
    values["output_root"] = request.output_root
    values.update(
        authorization_id="auth-v5", record_digest="record", policy_digest="1" * 64,
        scope_digest="2" * 64, index_digest=values["index_digest"],
    )
    auth = SimpleNamespace(**values)
    common = dict(
        authorization=auth, source_path=request.source_path, source_revision_id=request.source_revision_id,
        query=request.query, model_root=tmp_path / "model", model_identity=space.model_identity,
        model_revision=space.frozen_revision, weights_sha256=space.weights_sha256,
        index_root=request.index_root, output_root=request.output_root,
    )
    with pytest.raises(PilotAuthorizationError, match="SEMANTIC_SPACE_ID_MISMATCH"):
        require_prepare_authorization(**common, semantic_space_id=space.frozen_revision)
    require_prepare_authorization(**common, semantic_space_id=semantic_space_id(space))


def test_preprocessing_identity_changes_review_bundle_dependency_identity():
    from tests.vip_fvs.unit.test_review_bundle import payload

    space_a = _runtime_space()
    space_b = replace(space_a, processor_digest="1" * 64)
    generation_a = build_generation_spec(space_a)
    generation_b = build_generation_spec(space_b)

    payload_a = payload()
    payload_a["generation"].update(
        semantic_space_id=generation_a.space_id,
        generation_id=generation_a.generation_id,
    )
    payload_b = payload()
    payload_b["generation"].update(
        semantic_space_id=generation_b.space_id,
        generation_id=generation_b.generation_id,
    )
    bundle_a = ReviewBundle.create(payload_a, run_id="run-a", bundle_id="bundle-a", created_at="2026-09-21T12:00:00Z")
    bundle_b = ReviewBundle.create(payload_b, run_id="run-b", bundle_id="bundle-b", created_at="2026-09-21T12:00:00Z")

    assert generation_a.space_id != generation_b.space_id
    assert bundle_a.dependency_digest != bundle_b.dependency_digest
