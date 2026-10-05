"""Machine-readable verification and publication interface checks."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "verify-protected-model-release.py"
PROCESSOR = ("config.json", "preprocessor_config.json", "special_tokens_map.json", "spiece.model", "tokenizer.json", "tokenizer_config.json")


def make_inputs(tmp_path):
    import runpy
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from persistent_local_index.model_release_manifest import (
        compute_full_release_manifest_digest, compute_release_file_set_digest,
        compute_role_assignment_digest, compute_source_file_set_digest,
        compute_weight_set_manifest_digest,
    )
    payload = runpy.run_path(str(Path(__file__).with_name("test_model_release_manifest.py")))["_valid_v2_payload"]()
    files = {"model.safetensors": b"abc", **{name: b"x" for name in PROCESSOR}}
    records = [{"relative_path": name, "role": "runtime_weight" if name == "model.safetensors" else "runtime_processor_tokenizer_asset", "byte_size": len(data), "sha256": hashlib.sha256(data).hexdigest()} for name, data in sorted(files.items())]
    payload["source_file_set"] = records
    payload["release_file_set"] = records
    payload["source_file_set_digest"] = compute_source_file_set_digest(records)
    payload["release_file_set_digest"] = compute_release_file_set_digest(records)
    payload["raw_weights_content_sha256"] = records[0]["sha256"]
    payload["weight_set_manifest_digest"] = compute_weight_set_manifest_digest([records[0]])
    payload["role_assignment_digest"] = compute_role_assignment_digest(records)
    for key in ("expected_raw_weights_content_sha256", "expected_source_file_set_digest", "expected_release_file_set_digest", "expected_weight_set_manifest_digest", "expected_role_assignment_digest"):
        payload["selection_authority"][key] = payload.get(key.removeprefix("expected_"), records[0]["sha256"])
    payload["full_release_manifest_digest"] = "0" * 64
    payload["full_release_manifest_digest"] = compute_full_release_manifest_digest(payload)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(payload, sort_keys=True))
    source, release, destination = (tmp_path / name for name in ("source", "release", "out"))
    source.mkdir(); release.mkdir(); destination.mkdir()
    for name, data in files.items():
        (source / name).write_bytes(data)
        (release / name).write_bytes(data)
    return manifest, source, release, destination, files


def invoke(manifest, source, release, *args):
    return subprocess.run([sys.executable, str(SCRIPT), "--manifest", str(manifest), "--source-root", str(source), "--release-root", str(release), *map(str, args)], capture_output=True, text=True, check=False)


def test_cli_verify_only_reports_required_digests_without_writes(tmp_path):
    manifest, source, release, destination, files = make_inputs(tmp_path)
    def tree_state(root):
        return sorted((p.name, p.stat().st_dev, p.stat().st_ino, p.stat().st_mtime_ns, p.read_bytes()) for p in root.iterdir())
    snapshot = (manifest.stat().st_dev, manifest.stat().st_ino, manifest.stat().st_mtime_ns, manifest.read_bytes(), tree_state(source), tree_state(release), sorted(p.name for p in tmp_path.iterdir()))
    result = invoke(manifest, source, release, "--verify-only")
    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout)
    assert output["status"] == "INTEGRITY_VERIFIED_NOT_ADMITTED"
    assert all(output.get(key) for key in ("full_release_manifest_digest", "source_file_set_digest", "release_file_set_digest"))
    assert snapshot == (manifest.stat().st_dev, manifest.stat().st_ino, manifest.stat().st_mtime_ns, manifest.read_bytes(), tree_state(source), tree_state(release), sorted(p.name for p in tmp_path.iterdir()))


def test_cli_publication_reports_digests_and_path(tmp_path):
    manifest, source, release, destination, files = make_inputs(tmp_path)
    result = invoke(manifest, source, release, "--publish-synthetic-to", destination)
    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout)
    assert output["status"] == "PUBLISHED_NOT_ADMITTED"
    assert output["published_path"] == str(destination / "generation-1")
    assert all(output.get(key) for key in ("full_release_manifest_digest", "source_file_set_digest", "release_file_set_digest"))
    assert {p.name: p.read_bytes() for p in (destination / "generation-1").iterdir()} == files


def test_cli_refusal_contains_stage_and_reason(tmp_path):
    manifest = tmp_path / "bad.json"
    manifest.write_text('{"schema_version":"protected-model-release-manifest.v99"}')
    result = invoke(manifest, tmp_path / "missing-source", tmp_path / "missing-release", "--verify-only")
    assert result.returncode == 2
    output = json.loads(result.stderr)
    assert output["status"] == "REFUSED"
    assert output["stage"] == "CLI" and output["reason"]


def test_cli_labels_postcommit_diagnostic_failure_distinctly(tmp_path, monkeypatch, capsys):
    import runpy
    import persistent_local_index.protected_model_release as publisher
    manifest, source, release, destination, _files = make_inputs(tmp_path)
    def committed_diagnostic_failure(*args, **kwargs):
        (destination / "generation-1").mkdir()
        raise publisher.ReleaseVerificationError("PUBLISHED_DIAGNOSTIC_FAILURE", "INJECTED")
    monkeypatch.setattr(publisher, "stage_and_publish_synthetic_release", committed_diagnostic_failure)
    cli = runpy.run_path(str(SCRIPT))["main"]
    assert cli(["--manifest", str(manifest), "--source-root", str(source), "--release-root", str(release), "--publish-synthetic-to", str(destination)]) == 2
    output = json.loads(capsys.readouterr().err)
    assert output["status"] == "PUBLISHED_DIAGNOSTIC_FAILURE"
    assert output["stage"] == "PUBLISHED_DIAGNOSTIC_FAILURE"
    assert output["reason"] == "INJECTED"
    assert (destination / "generation-1").is_dir()
