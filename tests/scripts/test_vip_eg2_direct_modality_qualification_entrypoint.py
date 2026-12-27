from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import subprocess
import sys


SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "scripts"
    / "vip-eg2-direct-modality-qualification.py"
)


def load_entrypoint():
    spec = importlib.util.spec_from_file_location("vip_eg2_qualification_entrypoint", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_entrypoint_forwards_exact_arguments_offline_without_loading_model(monkeypatch):
    entrypoint = load_entrypoint()
    calls = []
    args = [
        "--representation-version", "direct-modality-v2",
        "--model-root", "/model",
        "--work-root", "/evidence/attempt-007",
        "--campaign-id", "vip07-r223-eg2-shared-retrieval-007",
        "--precall-binding", "/authority/binding.json",
        "--expected-binding-sha256", "a" * 64,
        "--execution-release", "/authority/release.json",
        "--execution-mode", "preflight-only",
        "--b12-qualification-binding", "/authority/b12-binding.json",
        "--expected-b12-binding-sha256", "b" * 64,
        "--b12-authority-binding", "/authority/b12-authority.json",
        "--expected-b12-authority-sha256", "c" * 64,
    ]

    def run(command, *, capture_output, check, env, text):
        calls.append((command, capture_output, check, env, text))
        return subprocess.CompletedProcess(command, 0, "ready\n", "")

    monkeypatch.setattr(entrypoint.subprocess, "run", run)
    assert entrypoint.main(args) == 0

    command, capture_output, check, env, text = calls[0]
    assert command == [sys.executable, "-m", "vip_fvs.eg2_qualification", *args]
    assert (capture_output, check, text) == (True, False, True)
    assert env["PYTHONPATH"].split(os.pathsep)[0] == str(SCRIPT.parents[1] / "src")
    assert env["HF_HUB_OFFLINE"] == "1"
    assert env["TRANSFORMERS_OFFLINE"] == "1"
    assert env["PYTHONDONTWRITEBYTECODE"] == "1"


def test_entrypoint_propagates_qualification_failure(monkeypatch):
    entrypoint = load_entrypoint()
    command = [sys.executable, "-m", "vip_fvs.eg2_qualification"]
    monkeypatch.setattr(
        entrypoint.subprocess,
        "run",
        lambda actual, **_kwargs: subprocess.CompletedProcess(actual, 17, "", "refused\n"),
    )

    assert entrypoint.main([]) == 17
