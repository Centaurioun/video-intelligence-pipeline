"""Subprocess integration against a generated local persistent index."""
from __future__ import annotations

import hashlib
import json
import base64
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from vip_fvs.cli import _fake_runtime
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
from vip_fvs.source_playback_policy import SourcePlaybackAuthorization
from vip_fvs.preview_catalog import render_synthetic_preview
from vip_fvs.source_adapter import (
    MultiSourceManifest,
    SourceManifestEntry,
    _canonical_manifest_bytes,
    _manifest_body,
    save_multi_source_manifest,
)


def _start_bridge(root: Path, manifest_path: Path, index_root: Path,
                  playback_policy_path: Path | None = None,
                  preview_cache_root: Path | None = None):
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(root / "src"), str(root / "experiments")))
    return subprocess.Popen(
        [sys.executable, "-m", "vip_fvs.bridge", "--manifest", str(manifest_path),
         "--index-root", str(index_root), "--fake-embedder",
         "--collections-db", str(index_root / "collections.sqlite3"),
         *( ["--source-playback-policy", str(playback_policy_path)] if playback_policy_path else [] ),
         *( ["--preview-cache-root", str(preview_cache_root)] if preview_cache_root else [] )],
        cwd=root, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def _write_source_playback_policy(path: Path, *, decision: str = "ALLOW",
                                  revocation_ref: str | None = None) -> None:
    policy = SourcePlaybackAuthorization(
        policy_decision_id="synthetic_playback_policy",
        revision_scope=("bridge-synthetic-r1",), purpose="SOURCE_PLAYBACK",
        sensitivity_consent="SYNTHETIC", allowed_artifact_types=("source_media",),
        provider_model_boundary="LOCAL_ONLY", retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z", revocation_ref=revocation_ref,
        egress_manifest_digest="2" * 64, decision=decision, effective_at_use=True,
    )
    path.write_text(json.dumps({
        "expected_egress_manifest_digest": "2" * 64,
        "decisions": [policy.to_dict()],
    }), encoding="utf-8")


def _send(process: subprocess.Popen, value: dict) -> dict:
    assert process.stdin is not None and process.stdout is not None
    process.stdin.write(json.dumps(value, separators=(",", ":")).encode() + b"\n")
    process.stdin.flush()
    line = process.stdout.readline()
    assert line.endswith(b"\n"), (
        f"bridge exited with {process.poll()}; stderr="
        f"{process.stderr.read() if process.stderr and process.poll() is not None else b'unavailable'}"
    )
    return json.loads(line)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg unavailable for generated synthetic media")
def test_persistent_process_uses_shared_discovery_and_invalidates_refs_on_restart(tmp_path: Path):
    root = Path(__file__).resolve().parents[3]
    source = tmp_path / "synthetic.mp4"
    subprocess.run(
        [shutil.which("ffmpeg"), "-v", "error", "-y", "-f", "lavfi", "-i",
         "color=c=red:s=64x48:d=6:r=5", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(source)],
        check=True, capture_output=True,
    )
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    entry = SourceManifestEntry(
        revision_id="bridge-synthetic-r1", content_id="bridge-synthetic-content",
        source_path=source, source_sha256=digest, selected_stream_index=0,
        selection_source="generated-synthetic-fixture", inventory_digest="1" * 64,
        policy_decision_ref="synthetic-policy", custody_state="PRESERVED",
    )
    body = _manifest_body((entry,))
    manifest = MultiSourceManifest(
        (entry,), hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest()
    )
    manifest_path = tmp_path / "manifest.json"
    save_multi_source_manifest(manifest, manifest_path)
    index_root = tmp_path / "index"
    runtime = _fake_runtime()
    engine = PersistentLocalSemanticIndexEngine()
    spec = engine.build_generation_spec(runtime.semantic_space)
    engine.index_source(source, index_root, spec, runtime.image_embedder)
    from vip_fvs.multi_source_index import _bind_completed_manifest
    _bind_completed_manifest(manifest, index_root, spec.generation_id, spec.space_id)

    policy_path = tmp_path / "source-playback-policy.json"
    _write_source_playback_policy(policy_path)
    preview_cache_root = index_root / "preview-cache"
    with pytest.raises(ValueError, match="SYNTHETIC_PREVIEW_OPT_IN_REQUIRED"):
        render_synthetic_preview(
            source, preview_cache_root, source_revision_id=entry.revision_id,
            stream_index=0,
        )
    rendered = render_synthetic_preview(
        source, preview_cache_root, source_revision_id=entry.revision_id,
        stream_index=0, synthetic_opt_in=True,
    )
    assert rendered["preview_kind"] == "CONTACT_SHEET"
    filmstrip_rendered = render_synthetic_preview(
        source, preview_cache_root, source_revision_id=entry.revision_id,
        stream_index=0, kind="FILMSTRIP", synthetic_opt_in=True,
    )
    assert filmstrip_rendered["preview_kind"] == "FILMSTRIP"
    process = _start_bridge(root, manifest_path, index_root, policy_path, preview_cache_root)
    initial_identity = _send(process, {
        "protocol_version": 1, "request_id": "identity-1", "operation": "index_manager",
        "arguments": {},
    })["result"]["process_identity"]
    library = _send(process, {
        "protocol_version": 1, "request_id": "library-1", "operation": "library",
        "arguments": {"limit": 10},
    })
    assert library["status"] == "OK"
    assert len(library["result"]["sources"]) == 1
    assert library["result"]["sources"][0]["source_availability"] == "AVAILABLE"
    assert library["result"]["sources"][0]["index_evidence_state"] == "INDEXED"
    assert "candidates" not in library["result"]
    created = _send(process, {
        "protocol_version": 1, "request_id": "collection-1", "operation": "collection_create",
        "arguments": {"title": "Synthetic review"},
    })
    assert created["status"] == "OK"
    collection_id = created["result"]["collection"]["collection_id"]
    reopened_collection = _send(process, {
        "protocol_version": 1, "request_id": "collection-2", "operation": "collection_detail",
        "arguments": {"collection_id": collection_id},
    })
    assert reopened_collection["result"]["collection"]["title"] == "Synthetic review"
    assert reopened_collection["result"]["selections"] == []
    search = _send(process, {
        "protocol_version": 1, "request_id": "search-1", "operation": "search",
        "arguments": {"query": "red performance", "top_k": 3},
    })
    assert search["status"] == "OK"
    assert search["result"]["candidates"]
    candidate = search["result"]["candidates"][0]
    assert "source_path" not in candidate and "source_sha256" not in candidate
    detail = _send(process, {
        "protocol_version": 1, "request_id": "detail-1", "operation": "candidate_detail",
        "arguments": {"candidate_ref": candidate["candidate_ref"]},
    })
    assert detail["status"] == "OK"
    assert detail["result"]["candidate"]["candidate_ref"] == candidate["candidate_ref"]
    preview = _send(process, {
        "protocol_version": 1, "request_id": "preview-1", "operation": "source_playback",
        "arguments": {"candidate_ref": candidate["candidate_ref"]},
    })
    assert preview["status"] == "OK"
    assert preview["result"]["availability"] == "AVAILABLE"
    assert preview["result"]["source_verification_state"] == "VERIFIED_AT_ADMISSION"
    assert preview["result"]["playback_identity_continuity"] == "NOT_ESTABLISHED"
    assert preview["result"]["source_locator"] == str(source)
    _write_source_playback_policy(policy_path, decision="DENY")
    denied = _send(process, {
        "protocol_version": 1, "request_id": "preview-denied", "operation": "source_playback",
        "arguments": {"candidate_ref": candidate["candidate_ref"]},
    })
    assert denied["result"]["source_locator"] is None
    assert denied["result"]["error_code"] == "SOURCE_PLAYBACK_UNAVAILABLE"
    _write_source_playback_policy(policy_path, revocation_ref="synthetic-revocation")
    revoked = _send(process, {
        "protocol_version": 1, "request_id": "preview-revoked", "operation": "source_playback",
        "arguments": {"candidate_ref": candidate["candidate_ref"]},
    })
    assert revoked["result"]["source_locator"] is None
    policy_path.unlink()
    unavailable_policy = _send(process, {
        "protocol_version": 1, "request_id": "preview-policy-unavailable", "operation": "source_playback",
        "arguments": {"candidate_ref": candidate["candidate_ref"]},
    })
    assert unavailable_policy["result"]["source_locator"] is None
    _write_source_playback_policy(policy_path)
    source.write_bytes(b"changed synthetic source")
    stale_source = _send(process, {
        "protocol_version": 1, "request_id": "preview-stale", "operation": "source_playback",
        "arguments": {"candidate_ref": candidate["candidate_ref"]},
    })
    assert stale_source["result"] == {
        "status": "UNAVAILABLE", "availability": "UNAVAILABLE",
        "source_verification_state": "UNAVAILABLE",
        "playback_identity_continuity": "NOT_ESTABLISHED",
        "error_code": "SOURCE_PLAYBACK_UNAVAILABLE", "source_locator": None,
    }
    detached = source.with_suffix(".detached")
    source.rename(detached)
    cached = _send(process, {
        "protocol_version": 1, "request_id": "cached-preview", "operation": "cached_preview",
        "arguments": {"candidate_ref": candidate["candidate_ref"], "preview_kind": "CONTACT_SHEET"},
    })
    assert cached["status"] == "OK"
    assert cached["result"]["availability"] == "AVAILABLE"
    assert cached["result"]["timing_basis"] == "REQUESTED_OFFSETS_NOT_NATIVE_PTS"
    assert cached["result"]["requested_sample_offsets_seconds"] == [0, 1, 2, 3, 4, 5]
    image_bytes = base64.b64decode(cached["result"]["preview_bytes_base64"], validate=True)
    assert image_bytes.startswith(b"\xff\xd8")
    assert "source_locator" not in cached["result"]
    filmstrip = _send(process, {
        "protocol_version": 1, "request_id": "cached-filmstrip", "operation": "cached_preview",
        "arguments": {"candidate_ref": candidate["candidate_ref"], "preview_kind": "FILMSTRIP"},
    })
    assert filmstrip["result"]["availability"] == "AVAILABLE"
    assert filmstrip["result"]["layout"] == "6x1"
    assert base64.b64decode(filmstrip["result"]["preview_bytes_base64"], validate=True).startswith(b"\xff\xd8")
    missing = _send(process, {
        "protocol_version": 1, "request_id": "cached-preview-missing", "operation": "cached_preview",
        "arguments": {"candidate_ref": candidate["candidate_ref"], "preview_kind": "UNKNOWN"},
    })
    assert missing["result"]["availability"] == "UNAVAILABLE"
    assert missing["result"]["preview_bytes_base64"] is None
    process.stdin.close()
    assert process.wait(timeout=20) == 0
    assert process.stderr.read() == b""

    restarted = _start_bridge(root, manifest_path, index_root, policy_path, preview_cache_root)
    restarted_identity = _send(restarted, {
        "protocol_version": 1, "request_id": "identity-2", "operation": "index_manager",
        "arguments": {},
    })["result"]["process_identity"]
    assert restarted_identity["run_id"] != initial_identity["run_id"]
    assert restarted_identity["config_fingerprint"] == initial_identity["config_fingerprint"]
    stale = _send(restarted, {
        "protocol_version": 1, "request_id": "stale-1", "operation": "candidate_detail",
        "arguments": {"candidate_ref": candidate["candidate_ref"]},
    })
    assert stale["status"] == "ERROR"
    assert stale["result"]["error_code"] == "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"
    stale_preview = _send(restarted, {
        "protocol_version": 1, "request_id": "stale-preview", "operation": "source_playback",
        "arguments": {"candidate_ref": candidate["candidate_ref"]},
    })
    assert stale_preview["result"]["status"] == "ERROR"
    assert stale_preview["result"]["error_code"] == "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"
    assert stale_preview["result"]["source_locator"] is None
    durable_collection = _send(restarted, {
        "protocol_version": 1, "request_id": "collection-after-restart",
        "operation": "collection_detail", "arguments": {"collection_id": collection_id},
    })
    assert durable_collection["result"]["collection"]["title"] == "Synthetic review"
    restarted.stdin.close()
    assert restarted.wait(timeout=20) == 0
