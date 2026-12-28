"""Historical readback invariance, frozen-asset integrity, and Erratum B compatibility (W7/M7).

Verifies that VIP/ANTIGRAVITY-TEAMWORK-MEGA-GOAL/01 preserves:
1. Byte-for-byte SHA-256 invariance of frozen governance/contract baselines:
   - src/gate0/ (59 files)
   - src/gate3/ (33 files)
   - docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md (and GOLD_ACCEPTED=false)
   - src/vip_fvs/reels_contracts.py (Wave 0 contract freeze SHA-256)
   - experiments/retrieval_quality/metrics.py and review_input.py
2. Manifest v1 vs. v1.1 backward compatibility (Erratum B):
   - Default build_multi_source_manifest emits vip_fvs.multi_source_manifest.v1 with exact 11 entry keys
     and identical canonical JSON bytes/digest.
   - Loading a historical v1 manifest sets entry.occurrence_id is None and
     entry.occurrence_identity_state == "NOT_RECORDED_IN_V1_MANIFEST" without synthesizing
     occurrence_id from revision_id.
   - Multi-occurrence attribution against an unresolved v1 manifest with identical-byte sources
     fails closed with OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST, while recovery via verified
     Gate-0 source_manifest.json / InventoryPayload or a vip_fvs.multi_source_manifest.v1.1
     manifest succeeds.
3. Legacy single-location query_generation and default retrieve_multi_source compatibility:
   - experiments.persistent_local_index.search.query_generation and default
     retrieve_multi_source(..., allow_verified_multi_occurrence_attribution=False) continue
     raising SOURCE_OCCURRENCE_AMBIGUOUS when source_location_count != 1.
4. Historical retrieval-quality metrics and review_input invariance:
   - experiments.retrieval_quality.metrics.evaluate and review_input functions behave identically
     and preserve NOT_DEFINED_NO_POSITIVES and NOT_COMPUTABLE_INCOMPLETE_POOL protocol semantics.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
import sqlite3

import pytest

from experiments.retrieval_quality.metrics import evaluate
from experiments.retrieval_quality.review_input import (
    BINARY_RELEVANCE_THRESHOLD,
    ReviewInput,
    score_synthetic,
    validate_review_csv,
)
import gate0
from gate0.policy import PolicyDecision
import gate3
import persistent_local_index
from persistent_local_index import model_space, search, storage
import vip_fvs
from vip_fvs import multi_source_index, multi_source_retrieval, reels_contracts, source_adapter
from vip_fvs.local_semantic import CheckedLocalSemanticRuntime
from vip_fvs.reels_contracts import (
    MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    MULTI_SOURCE_MANIFEST_V1_SCHEMA,
    OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
    SOURCE_OCCURRENCE_AMBIGUOUS,
    OccurrenceStreamBinding,
)
from vip_fvs.retrieval_adapter import fake_image_embedder, fake_semantic_space, fake_text_embedder
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine


WORKTREE_ROOT = Path(__file__).resolve().parents[2]

EXPECTED_GATE0_FILE_COUNT = 59
EXPECTED_GATE0_TREE_SHA256 = "ea46f41a05ce168607d88fb5516b4e8f3cd30c71af88ef4252e24b4f58ac599d"

EXPECTED_GATE3_FILE_COUNT = 33
EXPECTED_GATE3_TREE_SHA256 = "a25978c99d86ac0d86efd30c38bc832b4f649d6676fa1cd4a0a2b74e4fe17e0d"

EXPECTED_QUERY_PROTOCOL_SHA256 = "2752c2903058ac554e92a8fe8cd0b1029d460f2ae65138d8255c418e94e68f99"
EXPECTED_REELS_CONTRACTS_SHA256 = "e96cef04acfd6c3b9dd53bc2cf6630cff2348cf8eafee925054368bc9e578b19"

EXPECTED_V1_ENTRY_KEYS = (
    "revision_id",
    "content_id",
    "source_path",
    "source_sha256",
    "selected_stream_index",
    "selection_source",
    "inventory_digest",
    "policy_decision_ref",
    "custody_state",
    "inventory_artifact_id",
    "inventory_payload_digest",
)
EXPECTED_V1_1_ENTRY_KEYS = (*EXPECTED_V1_ENTRY_KEYS, "occurrence_id")


def _compute_tree_sha256(directory: Path) -> tuple[int, str]:
    files = sorted(
        p
        for p in directory.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )
    outer = hashlib.sha256()
    for path in files:
        file_sha = hashlib.sha256(path.read_bytes()).hexdigest()
        rel = path.relative_to(WORKTREE_ROOT).as_posix()
        outer.update(f"{file_sha}  {rel}\n".encode("utf-8"))
    return len(files), outer.hexdigest()


def _policy(revision_ids: tuple[str, ...], *, decision_id: str) -> PolicyDecision:
    return PolicyDecision(
        policy_decision_id=decision_id,
        revision_scope=revision_ids,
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


def _runtime() -> CheckedLocalSemanticRuntime:
    return CheckedLocalSemanticRuntime(
        image_embedder=fake_image_embedder,
        text_embedder=fake_text_embedder,
        semantic_space=fake_semantic_space(),
        fake=True,
        runtime_identity="test-fake-m7-compat",
    )


def _seed_index_generation_for_manifest(
    index_root: Path,
    manifest: source_adapter.MultiSourceManifest,
    *,
    query_text: str = "amber synthetic",
    pts: int = 40,
    tb_num: int = 1,
    tb_den: int = 25,
) -> tuple[model_space.GenerationSpec, storage.GenerationPaths]:
    space = fake_semantic_space()
    spec = model_space.build_generation_spec(space)
    paths = storage.open_or_create_generation(index_root, spec)
    vec = fake_text_embedder([query_text])[0].astype("<f4")

    by_digest: dict[str, list[source_adapter.SourceManifestEntry]] = {}
    for entry in manifest.entries:
        by_digest.setdefault(entry.source_sha256, []).append(entry)

    with storage.WriterLock(paths.lock):
        conn = storage.connect_db(paths)
        try:
            with conn:
                row_id = 0
                vector_chunks: list[bytes] = []
                for sha, group in sorted(by_digest.items()):
                    stream_idx = group[0].selected_stream_index
                    conn.execute(
                        "INSERT INTO source_objects "
                        "(source_sha256, size_bytes, stream_index, codec, width, height, "
                        "timebase_num, timebase_den, state, row_start, row_end, active) "
                        "VALUES (?, 24, ?, 'h264', 64, 48, ?, ?, 'COMPLETE', ?, ?, 1)",
                        (sha, stream_idx, tb_num, tb_den, row_id, row_id + 1),
                    )
                    for entry in group:
                        conn.execute(
                            "INSERT INTO source_locations "
                            "(path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at) "
                            "VALUES (?, ?, 24, 1, '2026-01-01T00:00:00Z')",
                            (str(entry.source_path), sha),
                        )
                    conn.execute(
                        "INSERT INTO samples "
                        "(row_id, source_sha256, stream_index, pts, timebase_num, timebase_den, "
                        "pts_time, timestamp_human, thumbnail_relpath, active) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, '00:00:01.600', '', 1)",
                        (row_id, sha, stream_idx, pts, tb_num, tb_den, float(pts * tb_num / tb_den)),
                    )
                    vector_chunks.append(vec.tobytes())
                    row_id += 1
                conn.execute(
                    "UPDATE generation_state SET committed_row_count=?, committed_vector_bytes=? "
                    "WHERE generation_id=?",
                    (row_id, row_id * space.embedding_dim * 4, spec.generation_id),
                )
        finally:
            conn.close()
        paths.vectors.write_bytes(b"".join(vector_chunks))
        manifest_doc = model_space.load_manifest(paths.manifest)
        manifest_doc["committed_rows"] = len(by_digest)
        paths.manifest.write_bytes(
            json.dumps(manifest_doc, sort_keys=True, separators=(",", ":")).encode("utf-8")
        )

    multi_source_index._bind_completed_manifest(
        manifest,
        index_root,
        spec.generation_id,
        spec.space_id,
    )
    return spec, paths


def test_frozen_baseline_tree_and_file_sha256_invariance() -> None:
    # Erratum C: verify runtime module import origin lies strictly inside WORKTREE_ROOT.
    for mod in (vip_fvs, gate0, gate3, persistent_local_index, search, reels_contracts):
        raw_origin = getattr(mod, "__file__", None)
        if raw_origin is None:
            subpaths = list(getattr(mod, "__path__", ()))
            assert subpaths, f"{mod.__name__} has neither __file__ nor __path__"
            raw_origin = subpaths[0]
        mod_path = Path(raw_origin).resolve()
        assert mod_path.is_relative_to(WORKTREE_ROOT), f"{mod.__name__} loaded outside worktree: {mod_path}"

    g0_count, g0_hash = _compute_tree_sha256(WORKTREE_ROOT / "src" / "gate0")
    assert g0_count == EXPECTED_GATE0_FILE_COUNT
    assert g0_hash == EXPECTED_GATE0_TREE_SHA256

    g3_count, g3_hash = _compute_tree_sha256(WORKTREE_ROOT / "src" / "gate3")
    assert g3_count == EXPECTED_GATE3_FILE_COUNT
    assert g3_hash == EXPECTED_GATE3_TREE_SHA256

    protocol_path = (
        WORKTREE_ROOT
        / "docs"
        / "agent-runs"
        / "vip-retrieval-quality-01"
        / "QUERY_AND_LABEL_PROTOCOL.md"
    )
    protocol_bytes = protocol_path.read_bytes()
    assert hashlib.sha256(protocol_bytes).hexdigest() == EXPECTED_QUERY_PROTOCOL_SHA256
    protocol_text = protocol_bytes.decode("utf-8")
    assert "NOT_DEFINED_NO_POSITIVES" in protocol_text
    assert "NOT_COMPUTABLE_INCOMPLETE_POOL" in protocol_text

    # Verify historical retrieval-quality run documents keep GOLD_ACCEPTED false.
    results_summary = (
        WORKTREE_ROOT
        / "docs"
        / "agent-runs"
        / "vip-retrieval-quality-01"
        / "RESULTS_SUMMARY.md"
    ).read_text(encoding="utf-8")
    assert "`GOLD_ACCEPTED` remains false" in results_summary

    prospective_protocol = (
        WORKTREE_ROOT
        / "docs"
        / "agent-runs"
        / "vip-retrieval-quality-01"
        / "PROSPECTIVE_5PLUS5_AI_PANEL_PROTOCOL.md"
    ).read_text(encoding="utf-8")
    assert "GOLD_ACCEPTED=false" in prospective_protocol
    assert "human_gold_accepted=false" in prospective_protocol

    contracts_path = WORKTREE_ROOT / "src" / "vip_fvs" / "reels_contracts.py"
    assert hashlib.sha256(contracts_path.read_bytes()).hexdigest() == EXPECTED_REELS_CONTRACTS_SHA256


def test_manifest_v1_default_exactness_and_no_revision_id_synthesis(tmp_path: Path) -> None:
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    src_a = media_dir / "clip_a.mp4"
    src_b = media_dir / "clip_b.mp4"
    src_a.write_bytes(b"synthetic-mp4-bytes-a")
    src_b.write_bytes(b"synthetic-mp4-bytes-b")

    b_a = source_adapter.inventory_source(
        src_a,
        tmp_path / "inv_a",
        _policy(("rev_a",), decision_id="pol_a"),
        occurrence_id="occ_unique_a",
        revision_id="rev_a",
        content_id="cnt_a",
        selected_stream_index=0,
        now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest="a" * 64,
    )
    b_b = source_adapter.inventory_source(
        src_b,
        tmp_path / "inv_b",
        _policy(("rev_b",), decision_id="pol_b"),
        occurrence_id="occ_unique_b",
        revision_id="rev_b",
        content_id="cnt_b",
        selected_stream_index=0,
        now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest="a" * 64,
    )

    manifest_v1 = source_adapter.build_multi_source_manifest((b_b, b_a))
    assert manifest_v1.schema_version == MULTI_SOURCE_MANIFEST_V1_SCHEMA
    assert [e.revision_id for e in manifest_v1.entries] == ["rev_a", "rev_b"]

    for entry in manifest_v1.entries:
        assert entry.occurrence_id is None
        assert entry.occurrence_identity_state == "NOT_RECORDED_IN_V1_MANIFEST"

    v1_file = tmp_path / "manifest_v1.json"
    source_adapter.save_multi_source_manifest(manifest_v1, v1_file, authorized_output_root=tmp_path)
    raw_bytes = v1_file.read_bytes()
    doc = json.loads(raw_bytes.decode("utf-8"))
    assert doc["schema_version"] == "vip_fvs.multi_source_manifest.v1"
    assert set(doc.keys()) == {"schema_version", "entries", "manifest_digest"}
    for row in doc["entries"]:
        assert tuple(row.keys()) == tuple(sorted(EXPECTED_V1_ENTRY_KEYS))
        assert set(row.keys()) == set(EXPECTED_V1_ENTRY_KEYS)
        assert "occurrence_id" not in row

    expected_body = {
        "entries": doc["entries"],
        "schema_version": "vip_fvs.multi_source_manifest.v1",
    }
    expected_body_bytes = json.dumps(
        expected_body, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    expected_digest = hashlib.sha256(expected_body_bytes).hexdigest()
    assert manifest_v1.manifest_digest == expected_digest
    assert doc["manifest_digest"] == expected_digest
    assert raw_bytes == json.dumps(
        {**expected_body, "manifest_digest": expected_digest},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    loaded_v1 = source_adapter.load_multi_source_manifest(v1_file, allowed_root=tmp_path)
    assert loaded_v1 == manifest_v1
    for entry in loaded_v1.entries:
        assert entry.occurrence_id is None
        assert entry.occurrence_identity_state == "NOT_RECORDED_IN_V1_MANIFEST"
        assert entry.occurrence_id != entry.revision_id

    # Synthesizing occurrence_id from revision_id or source_sha256 is rejected.
    with pytest.raises(ValueError, match="revision_id"):
        source_adapter.SourceManifestEntry(
            revision_id="rev_a",
            content_id="cnt_a",
            source_path=src_a,
            source_sha256=b_a.source_sha256,
            selected_stream_index=0,
            selection_source="config",
            inventory_digest=b_a.inventory.inventory_digest,
            policy_decision_ref="pol_a",
            custody_state="PRESERVED",
            occurrence_id="rev_a",
        )
    with pytest.raises(ValueError, match="content digest|source_sha256"):
        source_adapter.SourceManifestEntry(
            revision_id="rev_a",
            content_id="cnt_a",
            source_path=src_a,
            source_sha256=b_a.source_sha256,
            selected_stream_index=0,
            selection_source="config",
            inventory_digest=b_a.inventory.inventory_digest,
            policy_decision_ref="pol_a",
            custody_state="PRESERVED",
            occurrence_id=b_a.source_sha256,
        )


def test_v1_identical_bytes_multi_occurrence_fails_closed_until_verified_recovery_or_v1_1(
    tmp_path: Path,
) -> None:
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    dup_1 = media_dir / "dup_1.mp4"
    dup_2 = media_dir / "dup_2.mp4"
    same_bytes = b"identical-synthetic-media-payload-01"
    dup_1.write_bytes(same_bytes)
    dup_2.write_bytes(same_bytes)

    b1 = source_adapter.inventory_source(
        dup_1,
        tmp_path / "inv_1",
        _policy(("rev_dup_1",), decision_id="pol_dup_1"),
        occurrence_id="occ_dup_1",
        revision_id="rev_dup_1",
        content_id="cnt_dup",
        selected_stream_index=0,
        now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest="a" * 64,
    )
    b2 = source_adapter.inventory_source(
        dup_2,
        tmp_path / "inv_2",
        _policy(("rev_dup_2",), decision_id="pol_dup_2"),
        occurrence_id="occ_dup_2",
        revision_id="rev_dup_2",
        content_id="cnt_dup",
        selected_stream_index=0,
        now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest="a" * 64,
    )

    manifest_v1 = source_adapter.build_multi_source_manifest((b1, b2))
    manifest_v1_1 = source_adapter.build_multi_source_manifest(
        (b1, b2), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )
    assert manifest_v1.manifest_digest != manifest_v1_1.manifest_digest

    v1_1_path = tmp_path / "manifest_v1_1.json"
    source_adapter.save_multi_source_manifest(manifest_v1_1, v1_1_path, authorized_output_root=tmp_path)
    doc_v1_1 = json.loads(v1_1_path.read_text(encoding="utf-8"))
    assert doc_v1_1["schema_version"] == MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    for row in doc_v1_1["entries"]:
        assert set(row.keys()) == set(EXPECTED_V1_1_ENTRY_KEYS)
    assert [row["occurrence_id"] for row in doc_v1_1["entries"]] == ["occ_dup_1", "occ_dup_2"]

    idx_v1 = tmp_path / "idx_v1"
    spec_v1, _ = _seed_index_generation_for_manifest(idx_v1, manifest_v1)
    engine = PersistentLocalSemanticIndexEngine()
    rt = _runtime()

    # Legacy query_generation and default retrieve_multi_source both raise SOURCE_OCCURRENCE_AMBIGUOUS.
    with pytest.raises(ValueError, match=SOURCE_OCCURRENCE_AMBIGUOUS):
        search.query_generation(idx_v1, spec_v1, ["amber synthetic"], fake_text_embedder, top_k=5)

    with pytest.raises(ValueError, match=SOURCE_OCCURRENCE_AMBIGUOUS):
        multi_source_retrieval.retrieve_multi_source(
            idx_v1,
            manifest_v1,
            "amber synthetic",
            runtime=rt,
            semantic_space=rt.semantic_space,
            engine=engine,
            top_k=5,
        )

    # Opt-in multi-occurrence attribution against unresolved v1 manifest fails closed.
    with pytest.raises(ValueError, match=OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        multi_source_retrieval.retrieve_multi_source(
            idx_v1,
            manifest_v1,
            "amber synthetic",
            runtime=rt,
            semantic_space=rt.semantic_space,
            engine=engine,
            top_k=5,
            allow_verified_multi_occurrence_attribution=True,
        )

    # Recovery via verified Gate-0 InventoryPayload succeeds.
    res_from_inv = multi_source_retrieval.retrieve_multi_source(
        idx_v1,
        manifest_v1,
        "amber synthetic",
        runtime=rt,
        semantic_space=rt.semantic_space,
        engine=engine,
        top_k=5,
        allow_verified_multi_occurrence_attribution=True,
        inventory_payloads=(b1.inventory, b2.inventory),
    )
    assert [c.occurrence_id for c in res_from_inv.candidates] == ["occ_dup_1", "occ_dup_2"]
    assert all(c.occurrence_identity_state == "VERIFIED" for c in res_from_inv.candidates)

    # Recovery via verified Gate-0 source_manifest.json files succeeds.
    sm_1 = tmp_path / "inv_1" / "source_manifest.json"
    sm_2 = tmp_path / "inv_2" / "source_manifest.json"
    res_from_sm = multi_source_retrieval.retrieve_multi_source(
        idx_v1,
        manifest_v1,
        "amber synthetic",
        runtime=rt,
        semantic_space=rt.semantic_space,
        engine=engine,
        top_k=5,
        allow_verified_multi_occurrence_attribution=True,
        source_manifest_paths=(sm_1, sm_2),
        allowed_inventory_root=tmp_path,
    )
    assert [c.occurrence_id for c in res_from_sm.candidates] == ["occ_dup_1", "occ_dup_2"]

    # Direct v1.1 manifest attribution succeeds without external inventory files.
    idx_v1_1 = tmp_path / "idx_v1_1"
    _seed_index_generation_for_manifest(idx_v1_1, manifest_v1_1)
    res_v1_1 = multi_source_retrieval.retrieve_multi_source(
        idx_v1_1,
        manifest_v1_1,
        "amber synthetic",
        runtime=rt,
        semantic_space=rt.semantic_space,
        engine=engine,
        top_k=5,
        allow_verified_multi_occurrence_attribution=True,
    )
    assert [c.occurrence_id for c in res_v1_1.candidates] == ["occ_dup_1", "occ_dup_2"]
    for cand in res_v1_1.candidates:
        binding = OccurrenceStreamBinding.from_candidate(
            cand, manifest_digest=res_v1_1.manifest_digest, inventory_digest=cand.inventory_digest
        )
        binding.require_verified_attribution()


def test_historical_retrieval_quality_metrics_and_review_input_invariance() -> None:
    q_digest = "a" * 64
    g_digest = "b" * 64

    queries = [
        {"query_id": "Q-I01-F01", "has_positive": True, "judged_pool_complete": True},
        {"query_id": "Q-I01-F02", "has_positive": True, "judged_pool_complete": False},
        {"query_id": "Q-I01-F03", "has_positive": False, "judged_pool_complete": True},
        {"query_id": "Q-I01-F04", "has_positive": True, "judged_pool_complete": False},
    ]
    rankings = [
        {"query_id": "Q-I01-F01", "candidate_id": "c1", "rank": 1, "query_digest": q_digest, "generation_digest": g_digest},
        {"query_id": "Q-I01-F01", "candidate_id": "c2", "rank": 2, "query_digest": q_digest, "generation_digest": g_digest},
        {"query_id": "Q-I01-F02", "candidate_id": "c1", "rank": 1, "query_digest": q_digest, "generation_digest": g_digest},
        {"query_id": "Q-I01-F03", "candidate_id": "c1", "rank": 1, "query_digest": q_digest, "generation_digest": g_digest},
    ]
    judgments = [
        {"query_id": "Q-I01-F01", "candidate_id": "c1", "grade": 3, "judged": True, "query_digest": q_digest, "generation_digest": g_digest},
        {"query_id": "Q-I01-F01", "candidate_id": "c2", "grade": 0, "judged": True, "query_digest": q_digest, "generation_digest": g_digest},
        {"query_id": "Q-I01-F02", "candidate_id": "c1", "grade": 2, "judged": True, "query_digest": q_digest, "generation_digest": g_digest},
        {"query_id": "Q-I01-F02", "candidate_id": "c2", "grade": 1, "judged": False, "query_digest": q_digest, "generation_digest": g_digest},
        {"query_id": "Q-I01-F03", "candidate_id": "c1", "grade": 0, "judged": True, "query_digest": q_digest, "generation_digest": g_digest},
    ]

    out = evaluate(queries, rankings, judgments, query_digest=q_digest, generation_digest=g_digest)

    # Complete positive pool computes exact recall.
    assert out["Q-I01-F01"]["population"] == "positive"
    assert out["Q-I01-F01"]["judged_pool_complete"] is True
    assert out["Q-I01-F01"]["metrics"]["P@1"] == 1.0
    assert out["Q-I01-F01"]["metrics"]["RR"] == 1.0
    assert out["Q-I01-F01"]["metrics"]["recall"] == 1.0

    # Incomplete pool (NOT_COMPUTABLE_INCOMPLETE_POOL protocol rule) leaves recall as None.
    assert out["Q-I01-F02"]["population"] == "positive"
    assert out["Q-I01-F02"]["judged_pool_complete"] is False
    assert out["Q-I01-F02"]["metrics"]["recall"] is None

    # No-positive complete pool (NOT_DEFINED_NO_POSITIVES protocol rule) emits population="no_positive", metrics=None.
    assert out["Q-I01-F03"] == {
        "population": "no_positive",
        "metrics": None,
        "judged_pool_complete": True,
    }

    # Unjudged query emits population="unjudged", metrics=None.
    assert out["Q-I01-F04"] == {"population": "unjudged", "metrics": None}

    # Verify review_input.py synthetic scoring and non-gold flags remain invariant.
    src_rev = "1" * 64
    frame_sha = "2" * 64
    query_sha = "3" * 64
    gen_sha = "4" * 64
    pool_csv = (
        "frame_id,source_id,source_revision_sha256,occurrence_id,frame_sha256\n"
        f"f1,s1,{src_rev},occ1,{frame_sha}\n"
    ).encode("utf-8")
    intents_csv = f"intent_id,query_sha256\ni1,{query_sha}\n".encode("utf-8")
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(("frame_id", "intent_id", "reviewer_id", "grade"))
    writer.writerow(("f1", "i1", "rev-1", 2))
    review_bytes = buf.getvalue().encode("utf-8")

    review = validate_review_csv(
        review_bytes,
        frozen_pool_csv=pool_csv,
        frozen_pool_sha256=hashlib.sha256(pool_csv).hexdigest(),
        frozen_intents_csv=intents_csv,
        frozen_intents_sha256=hashlib.sha256(intents_csv).hexdigest(),
        expected_reviewer_id="rev-1",
        expected_generation_sha256=gen_sha,
        synthetic_fixture_id="synthetic-fixture-m7-check",
    )
    assert isinstance(review, ReviewInput)
    assert review.status == "COMPLETE"
    assert review.synthetic_only is True
    assert review.human_gold_accepted is False
    assert review.owner_gold_accepted is False
    assert BINARY_RELEVANCE_THRESHOLD == 2

    scores = score_synthetic(
        review,
        [
            {
                "frame_id": "f1",
                "intent_id": "i1",
                "query_sha256": query_sha,
                "generation_sha256": gen_sha,
                "source_id": "s1",
                "source_revision_sha256": src_rev,
                "occurrence_id": "occ1",
                "frame_sha256": frame_sha,
                "rank": 1,
            }
        ],
    )
    assert scores["i1"]["Success@1"] == 1
    assert scores["i1"]["pooled_nDCG@10"] == pytest.approx(1.0)
