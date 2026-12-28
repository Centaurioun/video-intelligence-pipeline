"""Synthetic adversarial tests for multi-source attestation enforcement and dispatch."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import sqlite3
from types import SimpleNamespace

import numpy as np
import pytest

from gate0.policy import PolicyDecision
from persistent_local_index import generation_provenance, model_space, search as pli_search
from persistent_local_index.model_space import canonical_json
from persistent_local_index.storage import (
    PersistedSample,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    open_or_create_generation,
)
from vip_fvs import multi_source_retrieval, source_adapter
from vip_fvs._attestation_dispatch import supports_expected_attestation_kwarg
from vip_fvs.local_semantic import CheckedLocalSemanticRuntime
from vip_fvs.multi_source_index import _manifest_binding, _persist_manifest_binding
from vip_fvs.reels_contracts import MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
from vip_fvs.retrieval_adapter import fake_image_embedder, fake_semantic_space, fake_text_embedder
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine

_PUBLIC_ERROR_CODE_RE = re.compile(r"\A[A-Z][A-Z0-9_:-]{0,119}\Z")


def _make_runtime(embedder=None) -> CheckedLocalSemanticRuntime:
    return CheckedLocalSemanticRuntime(
        image_embedder=fake_image_embedder,
        text_embedder=embedder or fake_text_embedder,
        semantic_space=fake_semantic_space(),
        fake=True,
        runtime_identity="test-adversarial-att",
    )


def _make_manifest(tmp_path: Path):
    media_dir = tmp_path / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    clip = media_dir / "clip.mp4"
    clip.write_bytes(b"synthetic-clip-bytes")
    policy = PolicyDecision(
        policy_decision_id="pol_adv",
        revision_scope=("rev_adv",),
        purpose="DISCOVER",
        sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_manifest", "discovery_authorization"),
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None,
        egress_manifest_digest="a" * 64,
        decision="ALLOW",
        effective_at_use=True,
    )
    binding = source_adapter.inventory_source(
        clip, tmp_path / "inv", policy,
        occurrence_id="occ_adv", revision_id="rev_adv",
        selected_stream_index=0, now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest="a" * 64,
    )
    manifest = source_adapter.build_multi_source_manifest(
        (binding,), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )
    return clip, binding, manifest


def _write_canonical_json(directory: Path, payload: dict) -> str:
    raw = canonical_json(payload).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{digest}.json").write_bytes(raw)
    return digest


def _seed_attested_index(tmp_path: Path, schema_version: int):
    clip, binding, manifest = _make_manifest(tmp_path)
    space = fake_semantic_space()
    spec = model_space.build_generation_spec(
        space,
        schema_version=schema_version,
        provenance_contract_version=1 if schema_version == 2 else None,
    )
    index_root = tmp_path / f"idx_v{schema_version}"
    permit = _V2_WRITE_PERMIT if schema_version == 2 else None
    paths = open_or_create_generation(index_root, spec, _v2_write_permit=permit)
    if schema_version == 2:
        (index_root / "generations" / ".creation.lock").touch()
    _seed_row_for_binding(paths, spec, binding)
    valid_digest = _seal_attestation(paths, spec)
    _persist_manifest_binding(
        index_root, _manifest_binding(manifest, spec.generation_id, spec.space_id)
    )
    return index_root, manifest, spec, valid_digest, binding


def _seed_row_for_binding(paths, spec, binding) -> None:
    permit = _V2_WRITE_PERMIT if spec.schema_version == 2 else None
    dim = spec.space.embedding_dim
    vec = np.ones((1, dim), dtype=np.float32)
    vec /= np.linalg.norm(vec)
    sample = PersistedSample(
        pts=0, timebase_num=1, timebase_den=90000, pts_time=0.0,
        timestamp_human="00:00:00.000", thumbnail_stage_path=paths.staging / "thumb.jpg",
    )
    meta = {
        "size_bytes": 1, "stream_index": 0, "codec": "h264",
        "width": 64, "height": 64, "timebase_num": 1,
        "timebase_den": 90000, "duration_seconds": 1.0, "source_revision": None,
    }
    conn = connect_db(paths, _v2_write_permit=permit)
    try:
        append_source_segment(
            paths, conn, source_sha256=binding.source_sha256, source_metadata=meta,
            samples=[sample], normalized_vectors=vec, expected_dim=dim,
            stream_index=0, _v2_write_permit=permit,
        )
        with conn:
            conn.execute(
                "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
                " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)",
                (str(binding.source_path), binding.source_sha256, 1, 1, "2026-01-01T00:00:00+00:00"),
            )
    finally:
        conn.close()


def _seal_attestation(
    paths, spec, *, version: int = 2, verdict: str | None = "APPROVED"
) -> str:
    conn = sqlite3.connect(paths.database)
    try:
        conn.execute("PRAGMA journal_mode=DELETE")
    finally:
        conn.close()
    artifacts, rows, vector_bytes = generation_provenance.artifact_set(paths, spec)
    receipt = {
        "schema_version": spec.schema_version, "provenance_contract_version": 1,
        "artifact_revision": 1, "base_receipt_sha256": None, "base_attestation_sha256": None,
        "generation_id": spec.generation_id, "space_id": spec.space_id,
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy,
        "model_identity": spec.space.model_identity, "model_revision": spec.space.frozen_revision,
        "weights_sha256": spec.space.weights_sha256, "processor_digest": spec.space.processor_digest,
        "image_preprocessing_digest": spec.space.image_preprocessing_digest,
        "runtime_identity": "synthetic-adv-runtime", "device": "cpu",
        "execution_authorization_ref": "auth-ref-adv-1", "producer_source_sha": "1" * 40,
        "producer_source_tree_sha256": "2" * 64,
        "source_sha256s": list(generation_provenance._complete_source_hashes(paths)),
        "committed_rows": rows, "committed_vector_bytes": vector_bytes, "artifacts": artifacts,
    }
    receipt_sha = _write_canonical_json(paths.root / "provenance" / "receipts", receipt)
    attestation = {
        "attestation_contract_version": version, "generation_id": spec.generation_id,
        "artifact_revision": 1, "receipt_sha256": receipt_sha, "artifacts": artifacts,
        "reviewer_identity": "adv-reviewer", "finding": "approved-synthetic-adv",
    }
    if verdict is not None:
        attestation["verdict"] = verdict
    return _write_canonical_json(paths.root / "provenance" / "attestations", attestation)


class _PinnedSpecPersistentEngine(PersistentLocalSemanticIndexEngine):
    """Persistent engine pinned to a specific v1 or v2 GenerationSpec."""

    def __init__(self, spec) -> None:
        self._spec = spec

    def build_generation_spec(self, space):
        return self._spec


def _make_hit(src: Path, sha: str) -> SimpleNamespace:
    return SimpleNamespace(
        query="red", rank=1, score=0.9, row_id=0,
        source_path=str(src), source_sha256=sha,
        pts=10, timebase_num=1, timebase_den=25,
        timestamp_human="00:00:00.400", thumbnail_path=None,
        thumbnail_status="MISSING", stream_index=0,
    )


def _spy_embedder_and_scorer(monkeypatch):
    embed_calls: list[int] = []
    score_calls: list[int] = []
    orig_scores = pli_search._scores_for

    def _embed(texts):
        embed_calls.append(len(texts))
        return fake_text_embedder(texts)

    def _scores(matrix, query_vec):
        score_calls.append(int(matrix.shape[0]))
        return orig_scores(matrix, query_vec)

    monkeypatch.setattr(pli_search, "_scores_for", _scores)
    return _make_runtime(_embed), embed_calls, score_calls


@pytest.mark.parametrize("schema_version", [1, 2])
@pytest.mark.parametrize("allow_multi", [False, True])
def test_persistent_engine_enforces_attestation_before_scoring_end_to_end(
    monkeypatch, tmp_path: Path, schema_version: int, allow_multi: bool
) -> None:
    index_root, manifest, spec, valid_digest, binding = _seed_attested_index(
        tmp_path, schema_version
    )
    rt, embed_calls, score_calls = _spy_embedder_and_scorer(monkeypatch)
    engine = _PinnedSpecPersistentEngine(spec)
    wrong_digest = ("e" if valid_digest[0] != "e" else "0") + valid_digest[1:]

    with pytest.raises(ValueError) as exc_info:
        multi_source_retrieval.retrieve_multi_source(
            index_root, manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine,
            top_k=1, allow_verified_multi_occurrence_attribution=allow_multi,
            expected_attestation_sha256=wrong_digest,
        )
    assert str(exc_info.value) == "ATTESTATION_NOT_FOUND_OR_INVALID"
    assert _PUBLIC_ERROR_CODE_RE.fullmatch(str(exc_info.value))
    assert embed_calls == []
    assert score_calls == []

    res = multi_source_retrieval.retrieve_multi_source(
        index_root, manifest, "red",
        runtime=rt, semantic_space=rt.semantic_space, engine=engine,
        top_k=1, allow_verified_multi_occurrence_attribution=allow_multi,
        expected_attestation_sha256=valid_digest,
    )
    assert len(res.candidates) == 1
    cand = res.candidates[0]
    assert cand.source_sha256 == binding.source_sha256
    assert cand.occurrence_id == "occ_adv"
    assert cand.occurrence_identity_state == "VERIFIED"
    assert cand.stream_attribution_state == "VERIFIED"
    assert len(embed_calls) == 1
    assert len(score_calls) == 1


@pytest.mark.parametrize("allow_multi", [False, True])
def test_persistent_engine_preserves_v1_no_digest_and_rejects_v2_no_digest(
    monkeypatch, tmp_path: Path, allow_multi: bool
) -> None:
    v1_root, v1_manifest, v1_spec, _, _ = _seed_attested_index(tmp_path / "v1", 1)
    v2_root, v2_manifest, v2_spec, _, _ = _seed_attested_index(tmp_path / "v2", 2)
    rt, embed_calls, score_calls = _spy_embedder_and_scorer(monkeypatch)

    with pytest.raises(ValueError, match="GENERATION_ATTESTATION_REQUIRED"):
        multi_source_retrieval.retrieve_multi_source(
            v2_root, v2_manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space,
            engine=_PinnedSpecPersistentEngine(v2_spec),
            top_k=1, allow_verified_multi_occurrence_attribution=allow_multi,
            expected_attestation_sha256=None,
        )
    assert embed_calls == []
    assert score_calls == []

    res = multi_source_retrieval.retrieve_multi_source(
        v1_root, v1_manifest, "red",
        runtime=rt, semantic_space=rt.semantic_space,
        engine=_PinnedSpecPersistentEngine(v1_spec),
        top_k=1, allow_verified_multi_occurrence_attribution=allow_multi,
        expected_attestation_sha256=None,
    )
    assert len(res.candidates) == 1


@pytest.mark.parametrize(
    "bad_digest",
    [
        "A" * 64,
        "A" + "a" * 63,
        "a" * 63,
        "a" * 65,
        "g" * 64,
        "",
        " " + "a" * 64,
        "a" * 64 + "\n",
        12345,
        b"a" * 64,
    ],
)
def test_malformed_digests_rejected_with_sanitized_code_everywhere(
    tmp_path: Path, bad_digest: object
) -> None:
    clip, binding, manifest = _make_manifest(tmp_path)
    rt = _make_runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    calls: list[str] = []

    class _SpyEngine:
        def build_generation_spec(self, space):
            return spec

        def query(self, *args, top_k, expected_attestation_sha256=None):
            calls.append("query")
            return {"red": (_make_hit(clip, binding.source_sha256),)}

    for allow_multi in (False, True):
        with pytest.raises(ValueError) as exc_info:
            multi_source_retrieval.retrieve_multi_source(
                tmp_path / "no_idx", manifest, "red",
                runtime=rt, semantic_space=rt.semantic_space, engine=_SpyEngine(),
                top_k=1, allow_verified_multi_occurrence_attribution=allow_multi,
                expected_attestation_sha256=bad_digest,  # type: ignore[arg-type]
            )
        msg = str(exc_info.value)
        assert msg == "ATTESTATION_DIGEST_INVALID"
        assert _PUBLIC_ERROR_CODE_RE.fullmatch(msg)
    assert calls == []

    persistent = PersistentLocalSemanticIndexEngine()
    with pytest.raises(ValueError, match="ATTESTATION_DIGEST_INVALID"):
        persistent.query(
            tmp_path / "no_idx", spec, ["red"], rt.text_embedder,
            top_k=1, expected_attestation_sha256=bad_digest,  # type: ignore[arg-type]
        )
    with pytest.raises(ValueError, match="ATTESTATION_DIGEST_INVALID"):
        persistent.query_multi_locations(
            tmp_path / "no_idx", spec, ["red"], rt.text_embedder,
            top_k=1, expected_attestation_sha256=bad_digest,  # type: ignore[arg-type]
        )


def test_keyword_signature_compatibility_explicit_variadic_and_positional_only() -> None:
    def explicit_kw(*, top_k, expected_attestation_sha256=None):
        return None

    def variadic_kw(*, top_k, **kwargs):
        return None

    def positional_only(expected_attestation_sha256=None, /, *, top_k):
        return None

    def legacy_only(*, top_k):
        return None

    assert supports_expected_attestation_kwarg(explicit_kw) is True
    assert supports_expected_attestation_kwarg(variadic_kw) is True
    assert supports_expected_attestation_kwarg(positional_only) is False
    assert supports_expected_attestation_kwarg(legacy_only) is False
    assert supports_expected_attestation_kwarg(object()) is False


@pytest.mark.parametrize("allow_multi", [False, True])
def test_variadic_kwargs_and_ignoring_injected_engine_boundary(
    tmp_path: Path, allow_multi: bool
) -> None:
    """Documents the explicit injection boundary: accepting **kwargs or the
    keyword proves call compatibility only; an arbitrary injected engine may
    ignore the digest without running verify_generation_attestation.
    """
    clip, binding, manifest = _make_manifest(tmp_path)
    rt = _make_runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    seen: list[str | None] = []
    bogus_digest = "d" * 64

    class _IgnoringVariadicEngine:
        def build_generation_spec(self, space):
            return spec

        def query(self, *args, top_k, **kwargs):
            seen.append(kwargs.get("expected_attestation_sha256"))
            return {"red": (_make_hit(clip, binding.source_sha256),)}

    res = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", manifest, "red",
        runtime=rt, semantic_space=rt.semantic_space, engine=_IgnoringVariadicEngine(),
        top_k=1, allow_verified_multi_occurrence_attribution=allow_multi,
        expected_attestation_sha256=bogus_digest,
    )
    assert seen == [bogus_digest]
    assert len(res.candidates) == 1


@pytest.mark.parametrize("allow_multi", [False, True])
def test_never_retries_without_digest_after_verifier_failure(
    tmp_path: Path, allow_multi: bool
) -> None:
    _, _, manifest = _make_manifest(tmp_path)
    rt = _make_runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    seen: list[str | None] = []
    digest = "c" * 64

    class _FailingAttestingEngine:
        def build_generation_spec(self, space):
            return spec

        def query(self, *args, top_k, expected_attestation_sha256=None):
            seen.append(expected_attestation_sha256)
            raise ValueError("ATTESTATION_NOT_FOUND_OR_INVALID")

    with pytest.raises(ValueError, match="ATTESTATION_NOT_FOUND_OR_INVALID"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=_FailingAttestingEngine(),
            top_k=1, allow_verified_multi_occurrence_attribution=allow_multi,
            expected_attestation_sha256=digest,
        )
    assert seen == [digest]


def test_missing_multi_location_capability_fails_closed_with_digest_and_allows_none(
    tmp_path: Path,
) -> None:
    clip, binding, manifest = _make_manifest(tmp_path)
    rt = _make_runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    calls: list[str] = []

    class _LegacyMultiMethodEngine:
        def build_generation_spec(self, space):
            return spec

        def query(self, *args, top_k, expected_attestation_sha256=None):
            calls.append("query")
            return {"red": (_make_hit(clip, binding.source_sha256),)}

        def query_multi_locations(self, *args, top_k):
            calls.append("query_multi")
            return {"red": (_make_hit(clip, binding.source_sha256),)}

    engine = _LegacyMultiMethodEngine()
    with pytest.raises(ValueError, match="ENGINE_ATTESTATION_UNSUPPORTED"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine,
            top_k=1, allow_verified_multi_occurrence_attribution=True,
            expected_attestation_sha256="b" * 64,
        )
    assert calls == []

    res = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", manifest, "red",
        runtime=rt, semantic_space=rt.semantic_space, engine=engine,
        top_k=1, allow_verified_multi_occurrence_attribution=True,
        expected_attestation_sha256=None,
    )
    assert calls == ["query_multi"]
    assert len(res.candidates) == 1


@pytest.mark.parametrize(
    "case",
    [
        (2, "REJECTED", "ATTESTATION_VERDICT_NOT_APPROVED"),
        (2, "INCONCLUSIVE", "ATTESTATION_VERDICT_NOT_APPROVED"),
        (1, None, "ATTESTATION_CONTRACT_V1_REFUSED"),
    ],
)
def test_adverse_verdict_or_legacy_v1_attestation_refused_before_embedder(
    tmp_path: Path, monkeypatch, case: tuple[int, str | None, str]
) -> None:
    version, verdict, expected_code = case
    clip, binding, manifest = _make_manifest(tmp_path)
    rt = _make_runtime()
    spec = model_space.build_generation_spec(
        rt.semantic_space, schema_version=2, provenance_contract_version=1
    )
    index_root = tmp_path / f"adv_v{version}_{verdict}"
    paths = open_or_create_generation(index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT)
    (index_root / "generations" / ".creation.lock").touch()
    _seed_row_for_binding(paths, spec, binding)
    digest = _seal_attestation(paths, spec, version=version, verdict=verdict)
    _persist_manifest_binding(
        index_root, _manifest_binding(manifest, spec.generation_id, spec.space_id)
    )
    rt, embed_calls, score_calls = _spy_embedder_and_scorer(monkeypatch)
    engine = _PinnedSpecPersistentEngine(spec)

    with pytest.raises(ValueError, match=expected_code):
        multi_source_retrieval.retrieve_multi_source(
            index_root, manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine,
            top_k=1, expected_attestation_sha256=digest,
        )
    assert embed_calls == []
    assert score_calls == []


def test_symlinked_attestation_file_refused_before_embedder(
    tmp_path: Path, monkeypatch
) -> None:
    clip, binding, manifest = _make_manifest(tmp_path)
    rt = _make_runtime()
    spec = model_space.build_generation_spec(
        rt.semantic_space, schema_version=2, provenance_contract_version=1
    )
    index_root = tmp_path / "adv_symlink_att"
    paths = open_or_create_generation(index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT)
    (index_root / "generations" / ".creation.lock").touch()
    _seed_row_for_binding(paths, spec, binding)
    digest = _seal_attestation(paths, spec)
    _persist_manifest_binding(
        index_root, _manifest_binding(manifest, spec.generation_id, spec.space_id)
    )

    att_file = paths.root / "provenance" / "attestations" / f"{digest}.json"
    relocated = tmp_path / "external_att.json"
    att_file.rename(relocated)
    att_file.symlink_to(relocated)

    rt, embed_calls, score_calls = _spy_embedder_and_scorer(monkeypatch)
    engine = _PinnedSpecPersistentEngine(spec)

    with pytest.raises(ValueError, match="INDEX_SYMLINK_REFUSED"):
        multi_source_retrieval.retrieve_multi_source(
            index_root, manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine,
            top_k=1, expected_attestation_sha256=digest,
        )
    assert embed_calls == []
    assert score_calls == []
