"""TDD integration tests for verified multi-occurrence attribution (W1/M1)."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from gate0.policy import PolicyDecision
from vip_fvs import candidate_quality, source_adapter
from vip_fvs.cli_multi_source import _synthetic_admission, _synthetic_profile
from vip_fvs.local_semantic import CheckedLocalSemanticRuntime
from vip_fvs.multi_source_index import index_multi_source_manifest
from vip_fvs.multi_source_retrieval import retrieve_multi_source
from vip_fvs.reels_contracts import (
    MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
    SOURCE_OCCURRENCE_AMBIGUOUS,
    OccurrenceStreamBinding,
)
from vip_fvs.retrieval_adapter import fake_image_embedder, fake_semantic_space, fake_text_embedder
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine


def _cli_env() -> dict[str, str]:
    worktree_root = Path(__file__).resolve().parents[3]
    env = dict(os.environ)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = os.pathsep.join(
        (str(worktree_root / "src"), str(worktree_root / "experiments"), str(worktree_root / "scripts"))
    )
    return env


def _run_cli(args: list[str]) -> subprocess.CompletedProcess[str]:
    worktree_root = Path(__file__).resolve().parents[3]
    return subprocess.run(
        [sys.executable, "-m", "vip_fvs.cli", *args],
        cwd=worktree_root,
        env=_cli_env(),
        capture_output=True,
        text=True,
        check=False,
    )


def _generate_synthetic_fixture(tmp_path: Path) -> tuple[Path, Path, Path, dict[str, str]]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not shutil.which("ffprobe"):
        pytest.skip("ffmpeg/ffprobe not available")
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    amber = media_dir / "amber.mp4"
    amber_copy = media_dir / "amber_copy.mp4"
    azure = media_dir / "azure.mp4"
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i",
            "color=c=red:s=64x48:d=1:r=4", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(amber),
        ],
        check=True, capture_output=True,
    )
    amber_copy.write_bytes(amber.read_bytes())
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i",
            "color=c=blue:s=64x48:d=1:r=4", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(azure),
        ],
        check=True, capture_output=True,
    )
    digests = {
        "amber": hashlib.sha256(amber.read_bytes()).hexdigest(),
        "amber_copy": hashlib.sha256(amber_copy.read_bytes()).hexdigest(),
        "azure": hashlib.sha256(azure.read_bytes()).hexdigest(),
    }
    assert digests["amber"] == digests["amber_copy"]
    assert digests["amber"] != digests["azure"]
    return amber, amber_copy, azure, digests


def _inventory_synthetic_bindings(
    named_paths: tuple[tuple[str, Path], ...],
    inventory_root: Path,
    now: str,
) -> tuple[source_adapter.SourceBinding, ...]:
    expected_egress = "a" * 64
    bindings = []
    for name, path in named_paths:
        rev = f"synthetic_{name}"
        pol = PolicyDecision(
            policy_decision_id=f"pol_{name}",
            revision_scope=(rev,),
            purpose="DISCOVER",
            sensitivity_consent="SYNTHETIC",
            allowed_artifact_types=("source_manifest", "discovery_authorization"),
            provider_model_boundary="local_only",
            retention_class="SOURCE_REFERENCE",
            expires_at="2099-01-01T00:00:00Z",
            revocation_ref=None,
            egress_manifest_digest=expected_egress,
            decision="ALLOW",
            effective_at_use=True,
        )
        bindings.append(
            source_adapter.inventory_source(
                path,
                inventory_root / rev,
                pol,
                occurrence_id=f"occ_{name}",
                revision_id=rev,
                content_id=f"cnt_{name}",
                selected_stream_index=0,
                now=now,
                expected_egress_manifest_digest=expected_egress,
            )
        )
    return tuple(bindings)


def test_end_to_end_verified_multi_occurrence_attribution_cli_and_python(tmp_path: Path) -> None:
    amber, amber_copy, azure, before_digests = _generate_synthetic_fixture(tmp_path)
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    bindings = _inventory_synthetic_bindings(
        (("amber", amber), ("amber_copy", amber_copy), ("azure", azure)),
        tmp_path / "inventory",
        now,
    )

    manifest_v1 = source_adapter.build_multi_source_manifest(tuple(bindings))
    manifest_v1_path = tmp_path / "manifest_v1.json"
    source_adapter.save_multi_source_manifest(manifest_v1, manifest_v1_path, authorized_output_root=tmp_path)

    manifest_v1_1 = source_adapter.build_multi_source_manifest(
        tuple(bindings), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )
    manifest_v1_1_path = tmp_path / "manifest_v1_1.json"
    source_adapter.save_multi_source_manifest(manifest_v1_1, manifest_v1_1_path, authorized_output_root=tmp_path)

    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps(_synthetic_profile(), sort_keys=True, separators=(",", ":")), encoding="utf-8")

    from vip_fvs.cli import _fake_profile_runtime

    runtime = _fake_profile_runtime(str(profile_path))
    engine = PersistentLocalSemanticIndexEngine()

    # Index under v1.1 manifest.
    adm_dir_11 = tmp_path / "adm_11"
    adm_dir_11.mkdir()
    att_11 = []
    auth_11 = []
    for entry in manifest_v1_1.entries:
        ap, bp = _synthetic_admission(entry, adm_dir_11)
        att_11.append(json.loads(ap.read_text(encoding="utf-8")))
        auth_11.append(json.loads(bp.read_text(encoding="utf-8"))["authorization"])
    idx_root_11 = tmp_path / "index_v1_1"
    idx_res_11 = index_multi_source_manifest(
        manifest_v1_1,
        index_root=idx_root_11,
        engine=engine,
        semantic_space=runtime.semantic_space,
        image_embedder=runtime.image_embedder,
        authorize_source=lambda _e: True,
        synthetic_attestations=att_11,
        synthetic_authorizations=auth_11,
    )
    assert [r.disposition for r in idx_res_11.results] == ["INDEXED", "REUSED_DUPLICATE", "INDEXED"]

    # Legacy CLI query-multi WITHOUT --attribute-verified-occurrences fails with SOURCE_OCCURRENCE_AMBIGUOUS.
    legacy_cli = _run_cli([
        "query-multi", "--manifest", str(manifest_v1_1_path), "--index-root", str(idx_root_11),
        "--query", "synthetic clip", "--top-k", "10", "--fake-embedder", "--model-profile-json", str(profile_path),
    ])
    assert legacy_cli.returncode != 0
    assert json.loads(legacy_cli.stdout)["error"] == SOURCE_OCCURRENCE_AMBIGUOUS

    # Opt-in CLI query-multi WITH --attribute-verified-occurrences succeeds deterministically across runs!
    q1 = _run_cli([
        "query-multi", "--manifest", str(manifest_v1_1_path), "--index-root", str(idx_root_11),
        "--query", "synthetic clip", "--top-k", "10", "--fake-embedder", "--model-profile-json", str(profile_path),
        "--attribute-verified-occurrences",
    ])
    q2 = _run_cli([
        "query-multi", "--manifest", str(manifest_v1_1_path), "--index-root", str(idx_root_11),
        "--query", "synthetic clip", "--top-k", "10", "--fake-embedder", "--model-profile-json", str(profile_path),
        "--attribute-verified-occurrences",
    ])
    assert q1.returncode == 0, q1.stdout + q1.stderr
    assert q1.stdout == q2.stdout
    payload = json.loads(q1.stdout)
    assert payload["operation"] == "query-multi"
    assert len(payload["candidates"]) >= 3
    occ_ids = {c["occurrence_id"] for c in payload["candidates"]}
    assert {"occ_amber", "occ_amber_copy", "occ_azure"} <= occ_ids
    for c in payload["candidates"]:
        assert c["candidate_type"] == "POINT"
        assert c["evidence_class"] == "MATCHED"
        assert c["binding_eligible"] is False
        assert c["selected_stream_index"] == 0
        assert c["stream_attribution_state"] == "VERIFIED"

    # Python API retrieve_multi_source + OccurrenceStreamBinding + candidate_quality integration.
    py_res = retrieve_multi_source(
        idx_root_11,
        manifest_v1_1,
        "synthetic clip",
        runtime=runtime,
        semantic_space=runtime.semantic_space,
        engine=engine,
        top_k=10,
        allow_verified_multi_occurrence_attribution=True,
    )
    for cand in py_res.candidates:
        binding = OccurrenceStreamBinding.from_candidate(
            cand, manifest_digest=py_res.manifest_digest, inventory_digest=cand.inventory_digest
        )
        binding.require_verified_attribution()
    quality_report = candidate_quality.diversify_candidates(
        py_res.candidates, manifest=manifest_v1_1, runtime=runtime, query="synthetic clip"
    )
    assert quality_report.coverage.represented_occurrence_count == 3
    assert quality_report.coverage.semantic_quality_claimed is False
    assert any(g.group_kind == "IDENTICAL_CONTENT_OCCURRENCES" for g in quality_report.duplicate_groups)

    # Also test v1 index: opt-in without inventory fails; with source_manifest.json succeeds.
    adm_dir_1 = tmp_path / "adm_1"
    adm_dir_1.mkdir()
    att_1 = []
    auth_1 = []
    for entry in manifest_v1.entries:
        ap, bp = _synthetic_admission(entry, adm_dir_1)
        att_1.append(json.loads(ap.read_text(encoding="utf-8")))
        auth_1.append(json.loads(bp.read_text(encoding="utf-8"))["authorization"])
    idx_root_1 = tmp_path / "index_v1"
    index_multi_source_manifest(
        manifest_v1,
        index_root=idx_root_1,
        engine=engine,
        semantic_space=runtime.semantic_space,
        image_embedder=runtime.image_embedder,
        authorize_source=lambda _e: True,
        synthetic_attestations=att_1,
        synthetic_authorizations=auth_1,
    )
    v1_no_inv = _run_cli([
        "query-multi", "--manifest", str(manifest_v1_path), "--index-root", str(idx_root_1),
        "--query", "synthetic clip", "--top-k", "10", "--fake-embedder", "--model-profile-json", str(profile_path),
        "--attribute-verified-occurrences",
    ])
    assert v1_no_inv.returncode != 0
    assert json.loads(v1_no_inv.stdout)["error"] == OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST

    # Symlinked manifest refused at CLI query-multi boundary.
    sym_manifest = tmp_path / "sym_manifest.json"
    sym_manifest.symlink_to(manifest_v1_1_path)
    sym_cli = _run_cli([
        "query-multi", "--manifest", str(sym_manifest), "--index-root", str(idx_root_11),
        "--query", "synthetic clip", "--top-k", "10", "--fake-embedder", "--model-profile-json", str(profile_path),
        "--attribute-verified-occurrences",
    ])
    assert sym_cli.returncode != 0

    # Verify source bytes remained immutable.
    for name, path in (("amber", amber), ("amber_copy", amber_copy), ("azure", azure)):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == before_digests[name]


def test_cli_index_multi_refuses_symlinked_index_root_and_pre_read_profile_links(
    tmp_path: Path,
) -> None:
    amber, _, _, _ = _generate_synthetic_fixture(tmp_path)
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    pol = PolicyDecision(
        policy_decision_id="pol_amber_only",
        revision_scope=("synthetic_amber",),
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
        amber,
        tmp_path / "inventory" / "synthetic_amber",
        pol,
        occurrence_id="occ_amber",
        revision_id="synthetic_amber",
        content_id="cnt_amber",
        selected_stream_index=0,
        now=now,
        expected_egress_manifest_digest="a" * 64,
    )
    manifest = source_adapter.build_multi_source_manifest(
        (binding,), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )
    manifest_path = tmp_path / "manifest_v1_1.json"
    source_adapter.save_multi_source_manifest(
        manifest, manifest_path, authorized_output_root=tmp_path
    )
    profile_path = tmp_path / "profile.json"
    profile_path.write_text(
        json.dumps(_synthetic_profile(), sort_keys=True, separators=(",", ":")),
        encoding="utf-8",
    )
    adm_dir = tmp_path / "adm"
    adm_dir.mkdir()
    ap, bp = _synthetic_admission(manifest.entries[0], adm_dir)

    # 1. CLI index-multi with symlinked index_root must fail BEFORE writing any generation files.
    idx_target = tmp_path / "idx_target"
    idx_target.mkdir()
    idx_sym = tmp_path / "idx_sym"
    idx_sym.symlink_to(idx_target)
    sym_idx_cli = _run_cli([
        "index-multi",
        "--manifest", str(manifest_path),
        "--index-root", str(idx_sym),
        "--fake-embedder",
        "--model-profile-json", str(profile_path),
        "--synthetic-attestation", str(ap),
        "--synthetic-binding", str(bp),
    ])
    assert sym_idx_cli.returncode != 0
    assert json.loads(sym_idx_cli.stdout)["error"] == "MULTI_SOURCE_INDEX_BINDING_INVALID"
    assert list(idx_target.rglob("*")) == []

    # 2. _fake_profile_runtime & CLI query-multi validate model_profile_json BEFORE reading bytes.
    from vip_fvs.cli import _fake_profile_runtime

    malformed_target = tmp_path / "not_json.txt"
    malformed_target.write_text("{not-valid-json", encoding="utf-8")
    sym_malformed = tmp_path / "sym_malformed_profile.json"
    sym_malformed.symlink_to(malformed_target)
    with pytest.raises(ValueError, match="MODEL_PROFILE_SYMLINK_REFUSED"):
        _fake_profile_runtime(str(sym_malformed))

    hl_profile = tmp_path / "hl_profile.json"
    os.link(profile_path, hl_profile)
    try:
        with pytest.raises(ValueError, match="MODEL_PROFILE_HARDLINK_REFUSED"):
            _fake_profile_runtime(str(hl_profile))
    finally:
        hl_profile.unlink()

    sym_cli_profile = _run_cli([
        "query-multi",
        "--manifest", str(manifest_path),
        "--index-root", str(idx_target),
        "--query", "synthetic clip",
        "--top-k", "5",
        "--fake-embedder",
        "--model-profile-json", str(sym_malformed),
        "--attribute-verified-occurrences",
    ])
    assert sym_cli_profile.returncode != 0
    assert json.loads(sym_cli_profile.stdout)["error"] == "MODEL_PROFILE_SYMLINK_REFUSED"
