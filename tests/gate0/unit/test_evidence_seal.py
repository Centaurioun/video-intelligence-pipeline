"""Successor N4B seal claim and explicit-handoff regressions."""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from types import ModuleType
import importlib
import importlib.util

import pytest

from gate0.feasibility.macos_stage_b_evidence_constants import (
    AuthorityTuple, EvidenceDagError, FrozenArtifact, N4ASealHandoff,
)
from gate0.feasibility.macos_stage_b_evidence_authority import derive_generation_identity
from gate0.feasibility import macos_stage_b_evidence_anchor as anchor_mod
from gate0.feasibility import macos_stage_b_evidence_constants as constants_mod
from gate0.feasibility import macos_stage_b_evidence_git as git_mod
from gate0.feasibility import macos_stage_b_evidence_snapshot as snapshot_mod
from gate0.feasibility import macos_stage_b_evidence_boundary as boundary_mod
from tests.gate0.unit.evidence_dag_fixtures import write_capture_bundle


def _seal_module():
    spec = importlib.util.find_spec("gate0.feasibility.macos_stage_b_evidence_seal")
    assert spec is not None, "N4B explicit-handoff seal module is missing"
    return importlib.import_module("gate0.feasibility.macos_stage_b_evidence_seal")


@pytest.fixture
def n4b_case(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    env = {
        **os.environ,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_AUTHOR_NAME": "test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }

    def git(*args):
        return subprocess.run(
            ("git", *args), cwd=root, env=env, check=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ).stdout.decode().strip()

    git("init", "-q")
    git("checkout", "-q", "-b", "main")
    (root / "controller.json").write_bytes(b"{}")
    git("add", "controller.json")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD")
    blob = git("rev-parse", "HEAD:controller.json")
    authority = AuthorityTuple(base, blob, blob, blob, 1)
    generation = derive_generation_identity(authority)
    roots = {
        f"roots.{name}": f"/synthetic/{name}"
        for name in ("worktree", "worktree_src", "python", "python_runtime",
                     "model", "synthetic", "ffmpeg", "ffprobe", "output")
    }
    s1data = json.dumps(
        {"roots": roots, "tool_dependency_roots": [], "python_dependency_roots": []},
        sort_keys=True, separators=(",", ":"),
    ).encode()
    s1 = FrozenArtifact("S1", "S1.json", s1data, hashlib.sha256(s1data).hexdigest(), len(s1data))
    s2 = snapshot_mod.render_s2_from_s1(s1)
    s3data = b"{}"
    s3 = FrozenArtifact("S3", "S3.json", s3data, hashlib.sha256(s3data).hexdigest(), len(s3data))
    s4data = b"{}"
    s4 = FrozenArtifact("S4", "S4.json", s4data, hashlib.sha256(s4data).hexdigest(), len(s4data))
    artifacts = (s1, s2, s3, s4)
    monkeypatch.setattr(git_mod, "_discover_repository_root_from_module_location", lambda: root)
    anchor = anchor_mod.create_s7_anchor(base, artifacts)
    context = git_mod.verify_repository_context(authority, anchor.commit_sha)
    anchored_s1 = anchor_mod.resolve_anchored_s1(context, anchor)
    build_context = boundary_mod._create_verifier_owned_build_context(context, anchor)

    def fake_process(_s2, build, _private_s2_file, _env):
        write_capture_bundle(build.sealed_destination.application_path)
        return subprocess.CompletedProcess(("synthetic",), 0, b"", b"")

    monkeypatch.setattr(boundary_mod, "_run_stage_b_build_process", fake_process)
    s8 = ModuleType("gate0.feasibility.macos_stage_b_evidence_s8")
    s8._run_codesign_entitlements = lambda _app: subprocess.CompletedProcess(
        ("synthetic-codesign",), 0, b"synthetic entitlement bytes", b"",
    )
    monkeypatch.setitem(sys.modules, "gate0.feasibility.macos_stage_b_evidence_s8", s8)
    result = boundary_mod.measure_and_handoff_n4a(anchored_s1, s2, build_context)
    return {
        "root": root, "base": base, "s7": anchor, "context": context,
        "result": result, "handoff": result.n4b_handoff,
        "capability": result.seal_capability,
    }


def test_legacy_primitive_claim_first_blocks_n4b(n4b_case):
    measured = boundary_mod._consume_n4a_primitive(
        n4b_case["capability"], n4b_case["context"],
    )
    assert measured is n4b_case["handoff"].measured_primitive
    with pytest.raises(EvidenceDagError):
        _seal_module().seal_n4b(n4b_case["s7"], n4b_case["handoff"])


def test_n4b_claim_first_blocks_legacy_primitive_consume(n4b_case):
    result = _seal_module().seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    assert result.parent_s7_commit_sha == n4b_case["s7"].commit_sha
    with pytest.raises(EvidenceDagError):
        boundary_mod._consume_n4a_primitive(
            n4b_case["capability"], n4b_case["context"],
        )


def test_concurrent_legacy_and_n4b_claims_allow_at_most_one(n4b_case):
    barrier = threading.Barrier(2)
    outcomes = []
    outcome_lock = threading.Lock()

    def claim_n4b():
        barrier.wait()
        try:
            value = _seal_module().seal_n4b(n4b_case["s7"], n4b_case["handoff"])
        except BaseException as exc:
            value = exc
        with outcome_lock:
            outcomes.append(("n4b", value))

    def claim_legacy():
        barrier.wait()
        try:
            value = boundary_mod._consume_n4a_primitive(
                n4b_case["capability"], n4b_case["context"],
            )
        except BaseException as exc:
            value = exc
        with outcome_lock:
            outcomes.append(("legacy", value))

    workers = [threading.Thread(target=claim_n4b), threading.Thread(target=claim_legacy)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(timeout=10)
    assert all(not worker.is_alive() for worker in workers)
    assert len(outcomes) == 2
    successes = [value for _, value in outcomes if not isinstance(value, BaseException)]
    failures = [value for _, value in outcomes if isinstance(value, BaseException)]
    assert len(successes) == 1
    assert len(failures) == 1 and isinstance(failures[0], EvidenceDagError)


def test_n4b_claim_never_calls_compatibility_primitive_reader(n4b_case, monkeypatch):
    def forbidden(_record):
        raise AssertionError("N4B must not call the compatibility primitive reader")

    monkeypatch.setattr(boundary_mod, "_take_compatibility_primitive", forbidden)
    result = _seal_module().seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    assert result.parent_s7_commit_sha == n4b_case["s7"].commit_sha


def test_n4b_path_never_reads_compatibility_primitive_slot(n4b_case, monkeypatch):
    module = _seal_module()
    record = boundary_mod._REGISTRY[id(n4b_case["capability"])]

    class SlotFiveTrap(tuple):
        def __getitem__(self, index):
            if index == 5:
                raise AssertionError("N4B read compatibility primitive slot 5")
            return super().__getitem__(index)

    with boundary_mod._REGISTRY_LOCK:
        boundary_mod._REGISTRY[id(n4b_case["capability"])] = SlotFiveTrap(record)
    result = module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    assert result.parent_s7_commit_sha == n4b_case["s7"].commit_sha


def test_n4b_succeeds_with_compatibility_slot_cleared(n4b_case):
    capability = n4b_case["capability"]
    with boundary_mod._REGISTRY_LOCK:
        record = boundary_mod._REGISTRY[id(capability)]
        boundary_mod._REGISTRY[id(capability)] = (*record[:5], None, *record[6:])
    result = _seal_module().seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    assert result.parent_s7_commit_sha == n4b_case["s7"].commit_sha


def test_n4b_serializes_handoff_primitive_without_recomputation(n4b_case, monkeypatch):
    module = _seal_module()
    constructor_calls = []

    def forbidden_constructor(*_args, **_kwargs):
        constructor_calls.append(True)
        raise AssertionError("N4B must not recompute primitive members")

    monkeypatch.setattr(module, "N4ABoundaryPrimitive", forbidden_constructor, raising=False)
    result = module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    assert constructor_calls == []
    assert result.parent_s7_commit_sha == n4b_case["s7"].commit_sha
    assert result.identity_json_sha256 == hashlib.sha256(
        n4b_case["handoff"].projection.canonical_identity_json_bytes,
    ).hexdigest()


def test_unregistered_or_copied_handoff_is_rejected(n4b_case):
    original = n4b_case["handoff"]
    copied = copy.copy(original)
    assert copied == original and copied is not original
    with pytest.raises(EvidenceDagError):
        _seal_module().seal_n4b(n4b_case["s7"], copied)
    result = _seal_module().seal_n4b(n4b_case["s7"], original)
    assert result.parent_s7_commit_sha == n4b_case["s7"].commit_sha


def test_wrong_primitive_or_projection_alias_refuses(n4b_case):
    handoff = n4b_case["handoff"]
    forged = N4ASealHandoff(
        handoff.measured_primitive, handoff.capability,
        handoff.projection, handoff.source_application,
    )
    with pytest.raises(EvidenceDagError):
        _seal_module().seal_n4b(n4b_case["s7"], forged)
    assert _seal_module().seal_n4b(n4b_case["s7"], handoff).parent_s7_commit_sha == n4b_case["s7"].commit_sha


def test_valid_handoff_claim_precedes_content_validation(n4b_case):
    handoff = n4b_case["handoff"]
    projection = handoff.projection
    original_bytes = projection.canonical_identity_json_bytes
    object.__setattr__(projection, "canonical_identity_json_bytes", b"{}")
    try:
        with pytest.raises(EvidenceDagError):
            _seal_module().seal_n4b(n4b_case["s7"], handoff)
        object.__setattr__(projection, "canonical_identity_json_bytes", original_bytes)
        with pytest.raises(EvidenceDagError):
            _seal_module().seal_n4b(n4b_case["s7"], handoff)
    finally:
        object.__setattr__(projection, "canonical_identity_json_bytes", original_bytes)
