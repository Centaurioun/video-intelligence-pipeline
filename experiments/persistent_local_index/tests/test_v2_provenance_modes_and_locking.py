"""Unit and integration tests for schema v2 verification modes, narrow locks, and single-pass sealing.

All fixtures and embeddings in this module are synthetic test doubles used to
exercise the production schema v2 provenance, locking, search, and CLI paths
without loading model weights or invoking ffmpeg.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import threading
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from persistent_local_index import cli as cli_module
from persistent_local_index import generation_provenance as provenance
from persistent_local_index import indexer as indexer_module
from persistent_local_index import search as search_module
from persistent_local_index import siglip2_native
from persistent_local_index.media import SampledFrame, StreamInfo
from persistent_local_index.model_profile import ModelProfile
from persistent_local_index.model_space import SemanticSpace, build_generation_spec, canonical_json
from persistent_local_index.storage import WriterLock, generation_paths


def _make_v2_test_fixture(monkeypatch, tmp_path: Path, *, embed_hook=None):
    """Build a synthetic schema v2 spec and loader-issued test session."""
    from persistent_local_index.model_space import SIGLIP2_BASE_PROCESSOR_ASSETS

    asset_digests = tuple((name, "1" * 64) for name in sorted(SIGLIP2_BASE_PROCESSOR_ASSETS))
    processor_digest = hashlib.sha256(
        canonical_json({
            "identity_mapping": "vip-processor-assets-v1",
            "assets": [{"name": name, "sha256": digest} for name, digest in asset_digests],
        }).encode("utf-8")
    ).hexdigest()
    profile = ModelProfile(
        profile_id="vip-v2-siglip2-base-224",
        model_id="google/siglip2-base-patch16-224",
        family="siglip2",
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        weights_sha256="612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b",
        processor_asset_digests=asset_digests,
        processor_digest=processor_digest,
        image_preprocessing_digest="1" * 64,
        text_preprocessing_contract="siglip2-base-224:text-authentic:v1",
        image_size=224,
        patch_size=16,
        embedding_dim=768,
        output_dtype="float32",
        normalization="l2",
        loader_kind="siglip2-auto",
        device_backend="pytorch-cpu",
        precision_policy_id="siglip2-fp32-compute-fp32-output",
        precision_policy_version=1,
    )
    space = SemanticSpace(
        model_identity=profile.model_id,
        frozen_revision=profile.frozen_revision,
        weights_sha256=profile.weights_sha256,
        processor_digest=profile.processor_digest,
        image_preprocessing_digest=profile.image_preprocessing_digest,
        text_preprocessing_contract=profile.text_preprocessing_contract,
        embedding_dim=profile.embedding_dim,
        dtype=profile.output_dtype,
        normalization=profile.normalization,
    )
    spec = build_generation_spec(
        space,
        sampling_interval_seconds=4.5,
        schema_version=2,
        provenance_contract_version=1,
    )

    def _fake_embed_images(self, paths):
        if embed_hook is not None:
            embed_hook(paths)
        rows = []
        for path in paths:
            digest = hashlib.sha256(Path(path).read_bytes()).digest()
            rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
            vec = rng.standard_normal(self.dimension).astype(np.float32)
            rows.append(vec / np.linalg.norm(vec))
        return np.stack(rows).astype(np.float32)

    monkeypatch.setattr(
        siglip2_native.AuthenticSiglip2Session, "embed_images", _fake_embed_images
    )

    def _probe(_path):
        return StreamInfo(0, "synthetic", 16, 16, 1, 1000, 9.0)

    def _sample(path, _interval, staging_dir):
        staging_dir = Path(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        payload = Path(path).read_bytes()
        frames = []
        for idx in range(2):
            frame_path = staging_dir / f"frame_{idx:02d}.png"
            frame_path.write_bytes(payload + f":{idx}".encode("utf-8"))
            frames.append(
                SampledFrame(
                    pts=idx * 4500,
                    pts_time=idx * 4.5,
                    timebase_num=1,
                    timebase_den=1000,
                    timestamp_human=f"00:00:{idx * 4:02d}",
                    image_path=frame_path,
                )
            )
        return frames

    def _thumb(src, dst):
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        Path(dst).write_bytes(Path(src).read_bytes())

    monkeypatch.setattr(indexer_module, "probe_stream", _probe)
    monkeypatch.setattr(indexer_module, "sample_one_pass", _sample)
    monkeypatch.setattr(indexer_module, "make_thumbnail", _thumb)

    session = siglip2_native.AuthenticSiglip2Session(
        profile=profile,
        runtime_identity="synthetic-v2-test-runtime/v1",
        model=object(),
        processor=object(),
        device="cpu",
        model_root=tmp_path / "synthetic-model",
        dimension=768,
        _loader_capability=siglip2_native._AUTHENTIC_SESSION_CAPABILITY,
    )
    return spec, session


def _text_embedder_factory():
    def _embed(texts):
        rows = []
        for text in texts:
            digest = hashlib.sha256(text.encode("utf-8")).digest()
            rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
            vec = rng.standard_normal(768).astype(np.float32)
            rows.append(vec / np.linalg.norm(vec))
        return np.stack(rows).astype(np.float32)

    return _embed


def _latest_receipt_sha(gen_root: Path) -> str:
    receipts = sorted(
        (gen_root / "provenance" / "receipts").glob("*.json"),
        key=lambda p: p.stat().st_mtime_ns,
    )
    assert receipts, "expected at least one receipt"
    return receipts[-1].stem


def _flip_single_byte_preserving_readonly(path: Path, offset: int = 0) -> None:
    """Flip one byte in a read-only file and restore its read-only mode."""
    orig_mode = stat.S_IMODE(path.stat().st_mode)
    os.chmod(path, orig_mode | stat.S_IWUSR)
    try:
        data = bytearray(path.read_bytes())
        assert data, f"file {path} is empty"
        idx = offset if offset >= 0 else len(data) + offset
        data[idx] ^= 0x01
        path.write_bytes(bytes(data))
    finally:
        os.chmod(path, orig_mode)


def _create_attested_v2_generation(monkeypatch, tmp_path: Path, video_names=("a.mp4", "b.mp4")):
    spec, session = _make_v2_test_fixture(monkeypatch, tmp_path)
    media = tmp_path / "media"
    media.mkdir(parents=True, exist_ok=True)
    videos = []
    for name in video_names:
        v = media / name
        v.write_bytes(f"synthetic-video-payload-{name}".encode("utf-8"))
        videos.append(v)

    index_root = tmp_path / "index"
    summary = indexer_module.index_source_batch(
        videos,
        index_root,
        spec,
        session,
        execution_authorization_ref="test-auth-ref-001",
    )
    assert summary.indexed == len(videos)
    assert summary.failed == 0

    gen_root = index_root / "generations" / spec.generation_id
    paths = generation_paths(gen_root)
    receipt_sha = _latest_receipt_sha(gen_root)
    attestation_sha = provenance.write_generation_review_attestation(
        paths,
        receipt_sha,
        reviewer_identity="test-reviewer",
        finding="synthetic-approved",
    )
    return index_root, spec, session, paths, receipt_sha, attestation_sha


def test_full_mode_detects_single_byte_tampering_in_every_sealed_artifact(
    monkeypatch, tmp_path: Path
):
    for artifact_attr in ("manifest", "database", "vectors"):
        case_dir = tmp_path / f"tamper-{artifact_attr}"
        _root, _spec, _session, paths, _receipt_sha, att_sha = _create_attested_v2_generation(
            monkeypatch, case_dir
        )
        # Valid before tampering.
        verified = provenance.verify_generation_attestation(
            paths, att_sha, verification_mode="full"
        )
        assert verified.attestation_sha256 == att_sha

        target: Path = getattr(paths, artifact_attr)
        # For manifest.json, flip a whitespace/character inside a string value
        # or flip any byte; manifest JSON parse or digest check must fail closed.
        if artifact_attr == "manifest":
            orig_mode = stat.S_IMODE(target.stat().st_mode)
            os.chmod(target, orig_mode | stat.S_IWUSR)
            payload = json.loads(target.read_text(encoding="utf-8"))
            # Add a trailing space so JSON stays valid and same spec, but SHA-256 changes.
            raw = canonical_json(payload) + " "
            target.write_bytes(raw.encode("utf-8"))
            os.chmod(target, orig_mode)
        else:
            # Flip a byte in the middle of database or vectors.f32.
            _flip_single_byte_preserving_readonly(target, offset=len(target.read_bytes()) // 2)

        with pytest.raises(ValueError) as exc_info:
            provenance.verify_generation_attestation(
                paths, att_sha, verification_mode="full"
            )
        if artifact_attr == "vectors":
            assert "PROVENANCE_ARTIFACT_DIGEST_MISMATCH" in str(exc_info.value)
        elif artifact_attr == "manifest":
            assert "PROVENANCE_ARTIFACT_DIGEST_MISMATCH" in str(exc_info.value)
        else:
            # SQLite may raise either digest mismatch or database error on corrupted page;
            # verify_generation_attestation must fail closed.
            assert exc_info.value is not None


def test_sealed_header_mode_fails_closed_and_skips_full_vector_hashing(
    monkeypatch, tmp_path: Path
):
    index_root, spec, _session, paths, receipt_sha, att_sha = _create_attested_v2_generation(
        monkeypatch, tmp_path
    )

    # Spy on _artifact to prove zero full-file SHA-256 reads in sealed_header mode.
    hashed_paths: list[Path] = []
    real_artifact = provenance._artifact

    def spy_artifact(path: Path):
        hashed_paths.append(Path(path))
        return real_artifact(path)

    monkeypatch.setattr(provenance, "_artifact", spy_artifact)

    verified = provenance.verify_generation_attestation(
        paths, att_sha, verification_mode="sealed_header"
    )
    assert verified.attestation_sha256 == att_sha
    assert hashed_paths == [], f"sealed_header must not hash artifacts: {hashed_paths}"

    # Invalid mode fails closed.
    with pytest.raises(ValueError, match="PROVENANCE_VERIFICATION_MODE_INVALID"):
        provenance.verify_generation_attestation(paths, att_sha, verification_mode="fast")

    # 1. Writable sealed file fails closed in BOTH sealed_header and full modes.
    orig_vec_mode = stat.S_IMODE(paths.vectors.stat().st_mode)
    os.chmod(paths.vectors, orig_vec_mode | stat.S_IWUSR)
    try:
        with pytest.raises(ValueError, match="PROVENANCE_ARTIFACT_WRITABLE:vectors.f32"):
            provenance.verify_generation_attestation(
                paths, att_sha, verification_mode="sealed_header"
            )
        with pytest.raises(ValueError, match="PROVENANCE_ARTIFACT_WRITABLE:vectors.f32"):
            provenance.verify_generation_attestation(
                paths, att_sha, verification_mode="full"
            )
    finally:
        os.chmod(paths.vectors, orig_vec_mode)

    # 2. Extra -wal / -shm files fail closed.
    wal_path = Path(str(paths.database) + "-wal")
    wal_path.write_bytes(b"stale-wal")
    try:
        with pytest.raises(ValueError, match="PROVENANCE_SQLITE_WAL_AMBIGUOUS"):
            provenance.verify_generation_attestation(
                paths, att_sha, verification_mode="sealed_header"
            )
    finally:
        wal_path.unlink()

    shm_path = Path(str(paths.database) + "-shm")
    shm_path.write_bytes(b"stale-shm")
    try:
        with pytest.raises(ValueError, match="PROVENANCE_SQLITE_WAL_AMBIGUOUS"):
            provenance.verify_generation_attestation(
                paths, att_sha, verification_mode="sealed_header"
            )
    finally:
        shm_path.unlink()

    # 3. Truncated and extended vectors.f32 fail closed.
    original_vec_bytes = paths.vectors.read_bytes()
    for mutated in (original_vec_bytes[:-4], original_vec_bytes + b"\x00\x00\x00\x00"):
        os.chmod(paths.vectors, orig_vec_mode | stat.S_IWUSR)
        paths.vectors.write_bytes(mutated)
        os.chmod(paths.vectors, orig_vec_mode)
        with pytest.raises(ValueError, match="PROVENANCE_VECTOR_PREFIX_MISMATCH"):
            provenance.verify_generation_attestation(
                paths, att_sha, verification_mode="sealed_header"
            )
    os.chmod(paths.vectors, orig_vec_mode | stat.S_IWUSR)
    paths.vectors.write_bytes(original_vec_bytes)
    os.chmod(paths.vectors, orig_vec_mode)

    # 4. Tampered receipt JSON fails closed.
    receipt_path = paths.root / "provenance" / "receipts" / f"{receipt_sha}.json"
    orig_receipt_bytes = receipt_path.read_bytes()
    orig_receipt_mode = stat.S_IMODE(receipt_path.stat().st_mode)
    os.chmod(receipt_path, orig_receipt_mode | stat.S_IWUSR)
    receipt_path.write_bytes(orig_receipt_bytes + b" ")
    os.chmod(receipt_path, orig_receipt_mode)
    try:
        with pytest.raises(ValueError, match="RECEIPT_DIGEST_MISMATCH"):
            provenance.verify_generation_attestation(
                paths, att_sha, verification_mode="sealed_header"
            )
    finally:
        os.chmod(receipt_path, orig_receipt_mode | stat.S_IWUSR)
        receipt_path.write_bytes(orig_receipt_bytes)
        os.chmod(receipt_path, orig_receipt_mode)

    # 5. Tampered attestation JSON fails closed.
    att_path = paths.root / "provenance" / "attestations" / f"{att_sha}.json"
    orig_att_bytes = att_path.read_bytes()
    orig_att_mode = stat.S_IMODE(att_path.stat().st_mode)
    os.chmod(att_path, orig_att_mode | stat.S_IWUSR)
    att_path.write_bytes(orig_att_bytes + b" ")
    os.chmod(att_path, orig_att_mode)
    try:
        with pytest.raises(ValueError, match="ATTESTATION_DIGEST_MISMATCH"):
            provenance.verify_generation_attestation(
                paths, att_sha, verification_mode="sealed_header"
            )
    finally:
        os.chmod(att_path, orig_att_mode | stat.S_IWUSR)
        att_path.write_bytes(orig_att_bytes)
        os.chmod(att_path, orig_att_mode)

    # 6. Mismatched space_id in manifest fails closed.
    orig_manifest_bytes = paths.manifest.read_bytes()
    orig_manifest_mode = stat.S_IMODE(paths.manifest.stat().st_mode)
    tampered_manifest = json.loads(orig_manifest_bytes.decode("utf-8"))
    tampered_manifest["space_id"] = "f" * 64
    os.chmod(paths.manifest, orig_manifest_mode | stat.S_IWUSR)
    paths.manifest.write_bytes(canonical_json(tampered_manifest).encode("utf-8"))
    os.chmod(paths.manifest, orig_manifest_mode)
    try:
        with pytest.raises(
            ValueError,
            match="MANIFEST_SPACE_ID_MISMATCH|PROVENANCE_DATABASE_IDENTITY_MISMATCH|MANIFEST_COMPATIBILITY",
        ):
            provenance.verify_generation_attestation(
                paths, att_sha, verification_mode="sealed_header"
            )
    finally:
        os.chmod(paths.manifest, orig_manifest_mode | stat.S_IWUSR)
        paths.manifest.write_bytes(orig_manifest_bytes)
        os.chmod(paths.manifest, orig_manifest_mode)


def test_hot_path_queries_default_to_sealed_header_and_allow_full_override(
    monkeypatch, tmp_path: Path
):
    index_root, spec, _session, paths, _receipt_sha, att_sha = _create_attested_v2_generation(
        monkeypatch, tmp_path
    )

    hashed_paths: list[Path] = []
    real_artifact = provenance._artifact

    def spy_artifact(path: Path):
        hashed_paths.append(Path(path))
        return real_artifact(path)

    monkeypatch.setattr(provenance, "_artifact", spy_artifact)

    # Default query_generation uses sealed_header -> zero full-file hashes.
    hits = search_module.query_generation(
        index_root,
        spec,
        ["harbor"],
        _text_embedder_factory,
        top_k=2,
        expected_attestation_sha256=att_sha,
    )
    assert len(hits["harbor"]) == 2
    assert hashed_paths == []

    # Default query_generation_with_locations uses sealed_header -> zero full-file hashes.
    located = search_module.query_generation_with_locations(
        index_root,
        spec,
        ["harbor"],
        _text_embedder_factory,
        top_k=2,
        expected_attestation_sha256=att_sha,
    )
    assert len(located["harbor"]) == 2
    assert hashed_paths == []

    # Explicit verification_mode="full" hashes all three artifacts.
    hits_full = search_module.query_generation(
        index_root,
        spec,
        ["harbor"],
        _text_embedder_factory,
        top_k=2,
        expected_attestation_sha256=att_sha,
        verification_mode="full",
    )
    assert len(hits_full["harbor"]) == 2
    assert {p.name for p in hashed_paths} == {"manifest.json", "index.sqlite", "vectors.f32"}

    # Flip one byte in vectors.f32: full override catches it immediately.
    _flip_single_byte_preserving_readonly(paths.vectors, offset=16)
    with pytest.raises(ValueError, match="PROVENANCE_ARTIFACT_DIGEST_MISMATCH"):
        search_module.query_generation_with_locations(
            index_root,
            spec,
            ["harbor"],
            _text_embedder_factory,
            top_k=2,
            expected_attestation_sha256=att_sha,
            verification_mode="full",
        )


def test_cli_verify_and_verify_deep_modes(monkeypatch, tmp_path: Path, capsys):
    index_root, _spec, _session, paths, _receipt_sha, att_sha = _create_attested_v2_generation(
        monkeypatch, tmp_path
    )

    hashed_paths: list[Path] = []
    real_artifact = provenance._artifact
    monkeypatch.setattr(
        provenance,
        "_artifact",
        lambda path: (hashed_paths.append(Path(path)), real_artifact(path))[1],
    )

    # Default `verify` uses sealed_header (zero full hashes).
    rc = cli_module.main([
        "verify",
        "--index-root", str(index_root),
        "--generation-attestation-sha256", att_sha,
    ])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True
    assert out["verification_mode"] == "sealed_header"
    assert hashed_paths == []

    # `verify --deep` uses full mode and hashes all three artifacts.
    rc = cli_module.main([
        "verify",
        "--index-root", str(index_root),
        "--generation-attestation-sha256", att_sha,
        "--deep",
    ])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True
    assert out["verification_mode"] == "full"
    assert {p.name for p in hashed_paths} == {"manifest.json", "index.sqlite", "vectors.f32"}

    # Single-byte tamper in vectors.f32 is caught by `verify --deep`.
    _flip_single_byte_preserving_readonly(paths.vectors, offset=32)
    rc = cli_module.main([
        "verify",
        "--index-root", str(index_root),
        "--generation-attestation-sha256", att_sha,
        "--deep",
    ])
    assert rc == 4
    assert "PROVENANCE_ARTIFACT_DIGEST_MISMATCH" in capsys.readouterr().err


def test_v2_batch_append_hashes_artifact_set_at_most_once_at_seal_time(
    monkeypatch, tmp_path: Path
):
    index_root, spec, session, paths, _receipt_sha, att_sha = _create_attested_v2_generation(
        monkeypatch, tmp_path, video_names=("a.mp4",)
    )

    artifact_set_calls: list[int] = []
    real_artifact_set = provenance.artifact_set

    def counting_artifact_set(p, s):
        artifact_set_calls.append(1)
        return real_artifact_set(p, s)

    monkeypatch.setattr(provenance, "artifact_set", counting_artifact_set)

    media = tmp_path / "media"
    extra_videos = []
    for name in ("b.mp4", "c.mp4", "d.mp4"):
        v = media / name
        v.write_bytes(f"new-batch-video-{name}".encode("utf-8"))
        extra_videos.append(v)

    summary = indexer_module.index_source_batch(
        extra_videos,
        index_root,
        spec,
        session,
        base_attestation_sha256=att_sha,
        execution_authorization_ref="test-auth-ref-002",
    )
    assert summary.indexed == 3
    assert summary.failed == 0
    assert len(artifact_set_calls) == 1, f"expected 1 artifact_set call, got {len(artifact_set_calls)}"
    assert provenance.is_generation_sealed_readonly(paths)

    # Attest revision 2 and verify:
    # (a) re-running already-indexed videos still hashes artifact_set at most once and re-seals.
    receipt_2 = _latest_receipt_sha(paths.root)
    att_2 = provenance.write_generation_review_attestation(
        paths, receipt_2, reviewer_identity="test-reviewer", finding="rev2-approved"
    )
    artifact_set_calls.clear()
    unchanged_summary = indexer_module.index_source_batch(
        extra_videos,
        index_root,
        spec,
        session,
        base_attestation_sha256=att_2,
        execution_authorization_ref="test-auth-ref-003",
    )
    assert unchanged_summary.skipped == 3
    assert len(artifact_set_calls) == 1
    assert provenance.is_generation_sealed_readonly(paths)

    # (b) an empty no-op batch leaves artifacts byte-identical, hashes once, and writes no duplicate receipt.
    receipt_3 = _latest_receipt_sha(paths.root)
    att_3 = provenance.write_generation_review_attestation(
        paths, receipt_3, reviewer_identity="test-reviewer", finding="rev3-approved"
    )
    artifact_set_calls.clear()
    receipts_before = sorted((paths.root / "provenance" / "receipts").glob("*.json"))
    noop_summary = indexer_module.index_source_batch(
        (),
        index_root,
        spec,
        session,
        base_attestation_sha256=att_3,
        execution_authorization_ref="test-auth-ref-004",
    )
    assert noop_summary.indexed == 0
    assert noop_summary.failed == 0
    assert len(artifact_set_calls) == 1
    assert sorted((paths.root / "provenance" / "receipts").glob("*.json")) == receipts_before
    assert provenance.is_generation_sealed_readonly(paths)


def test_v2_query_does_not_block_during_decode_and_embed_staging(
    monkeypatch, tmp_path: Path
):
    embed_entered = threading.Event()
    release_embed = threading.Event()
    enable_gate = False

    def _gate_embed(_paths):
        if enable_gate:
            embed_entered.set()
            assert release_embed.wait(timeout=5.0), "embed gate timed out"

    spec, session = _make_v2_test_fixture(monkeypatch, tmp_path, embed_hook=_gate_embed)
    media = tmp_path / "media"
    media.mkdir(parents=True, exist_ok=True)
    v1 = media / "v1.mp4"
    v2 = media / "v2.mp4"
    v1.write_bytes(b"first-video")
    v2.write_bytes(b"second-video")

    index_root = tmp_path / "index"
    first = indexer_module.index_source_batch(
        [v1], index_root, spec, session, execution_authorization_ref="test-auth-init"
    )
    assert first.indexed == 1
    gen_root = index_root / "generations" / spec.generation_id
    paths = generation_paths(gen_root)
    att_sha = provenance.write_generation_review_attestation(
        paths,
        _latest_receipt_sha(gen_root),
        reviewer_identity="test-reviewer",
        finding="init-approved",
    )

    # Start a v2 append that pauses inside image embedding (staging phase).
    enable_gate = True
    append_result: list[object] = []
    append_error: list[BaseException] = []

    def _run_append():
        try:
            append_result.append(
                indexer_module.index_source_batch(
                    [v2],
                    index_root,
                    spec,
                    session,
                    base_attestation_sha256=att_sha,
                    execution_authorization_ref="test-auth-append",
                )
            )
        except BaseException as exc:  # noqa: BLE001
            append_error.append(exc)

    writer_thread = threading.Thread(target=_run_append)
    writer_thread.start()
    assert embed_entered.wait(timeout=5.0), "writer did not reach staging embed phase"

    # While writer is paused in staging/embedding, a concurrent v2 query MUST succeed
    # immediately without blocking on .creation.lock or writer.lock.
    t0 = time.monotonic()
    hits = search_module.query_generation(
        index_root,
        spec,
        ["concurrent-query"],
        _text_embedder_factory,
        top_k=2,
        expected_attestation_sha256=att_sha,
    )
    elapsed = time.monotonic() - t0
    assert len(hits["concurrent-query"]) == 2
    assert elapsed < 2.0, f"query appears to have blocked on writer: {elapsed:.3f}s"

    # Release writer and confirm commit & seal complete cleanly.
    release_embed.set()
    writer_thread.join(timeout=5.0)
    assert not writer_thread.is_alive()
    assert append_error == []
    assert append_result and append_result[0].indexed == 1
    assert provenance.is_generation_sealed_readonly(paths)
