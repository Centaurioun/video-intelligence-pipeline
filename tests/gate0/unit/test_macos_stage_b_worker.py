import errno
import json
from pathlib import Path

import pytest

from gate0.feasibility import macos_stage_b_worker as worker


def config(tmp_path):
    repo = tmp_path / "repo"; model = tmp_path / "model"; synthetic = tmp_path / "synthetic"
    output = tmp_path / "out"; deny = tmp_path / "deny"
    for path in (repo, model, synthetic, output, deny): path.mkdir()
    (repo / "source.py").write_text("x")
    (model / "model.safetensors").write_bytes(b"weights")
    (model / "config.json").write_text("{}")
    (model / "tokenizer_config.json").write_text("{}")
    (model / "preprocessor_config.json").write_text("{}")
    media = synthetic / "fixture.mp4"; media.write_bytes(b"fixture")
    paths = {"repo_root": repo, "python_executable": Path("/bin/sh"), "model_root": model,
             "synthetic_root": synthetic, "synthetic_media": media, "ffmpeg_path": Path("/bin/sh"),
             "ffprobe_path": Path("/bin/sh"), "output_root": output, "deny_root": deny,
             "worker_receipt": output / "receipt.json", "run_id": "run-1"}
    return {k: str(v) for k, v in paths.items()}


def test_config_requires_absolute_paths(tmp_path):
    c = config(tmp_path); c["repo_root"] = "relative"
    with pytest.raises(ValueError, match="REPO_ROOT_MUST_BE_ABSOLUTE"):
        worker.load_config(tmp_path / "config.json") if False else worker.load_config_from_mapping(c)


def test_permission_error_is_security_denial(monkeypatch):
    result = worker._permission_probe("deny", lambda: (_ for _ in ()).throw(PermissionError(errno.EPERM, "sandbox")))
    assert result["outcome"] == "DENIED" and result["os_permission_denied"] is True


def test_missing_file_is_not_denial(monkeypatch):
    result = worker._permission_probe("missing", lambda: (_ for _ in ()).throw(FileNotFoundError(errno.ENOENT, "missing")))
    assert result["outcome"] == "ERROR" and result["os_permission_denied"] is False


def test_filesystem_probe_has_required_operations(tmp_path):
    records = worker.probe_filesystem(config(tmp_path))
    assert set(records) == {"repo_source_read", "repo_source_write", "model_read", "model_root_write",
                            "synthetic_media_read", "synthetic_root_write", "output_write_read", "deny_root_read"}


def test_run_worker_reuses_stage_a_and_persists_receipt(tmp_path, monkeypatch):
    c = config(tmp_path)
    monkeypatch.setattr(worker, "immutable_identity", lambda _: {"frozen": "digest"})
    monkeypatch.setattr(worker, "probe_filesystem", lambda _: {"output_write_read": {"outcome": "ALLOWED"}})
    monkeypatch.setattr(worker, "probe_ffprobe", lambda _: {"allow": {"succeeded": True}})
    monkeypatch.setattr(worker, "run_network_probes", lambda *_args, **_kwargs: tuple(
        {"name": name, "attempted": True, "os_denied": True, "errno": 1,
         "attempted_bytes": 0, "transmitted_bytes": 0, "connected": False,
         "boundary": "APP_SANDBOX", "outcome": "DENIED"}
        for name in ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped", "provider_shaped")))
    monkeypatch.setattr(worker, "run_stage_a", lambda **kwargs: {"image": {"dimension": 768}, "text": {"dimension": 768}})
    receipt = worker.run_worker(c)
    assert receipt["status"] == "SUCCEEDED"
    assert json.loads(Path(c["worker_receipt"]).read_text())["stage_a"]["image"]["dimension"] == 768
    assert len(receipt["network"]["probes"]) == 5


def test_worker_rejects_prohibited_environment_before_network(monkeypatch, tmp_path):
    c = config(tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "unexpected")
    monkeypatch.setattr(worker, "probe_filesystem", lambda _: {})
    with pytest.raises(RuntimeError, match="PROHIBITED_ENVIRONMENT_VARIABLES"):
        worker.run_worker(c)
