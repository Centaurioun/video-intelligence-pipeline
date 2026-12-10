"""Synthetic integration checks for the LOCAL_EXPLORATORY supervisor handoff."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
from datetime import datetime, timezone
from types import SimpleNamespace

import numpy as np

from test_local_exploratory import _expected_values, _grant_bytes, _local_record, _synthetic_windows
from test_video_retrieval import _profile
from vip_fvs.eg2_candidate_identity import (
    EG2CandidatePrecallBinding,
    local_exploratory_configuration_sha256,
    local_exploratory_scope,
    validate_trusted_precall_binding,
)
from vip_fvs.eg2_runtime import EG2QualificationSession, EG2ResourceLimits, EG2ResourceSnapshot
from vip_fvs.pilot_execution import PilotAttemptRunner
from vip_fvs.local_exploratory import (
    _budgeted_local_encodings,
    _verify_execution_checkout,
    rank_local_exploratory_windows,
    run_local_exploratory_attempt,
    verify_local_exploratory_grant,
)


def _fixture_repository(tmp_path):
    repo = tmp_path / "fixture-repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "fixture.txt").write_text("nonqualifying source identity fixture\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "fixture.txt"], check=True)
    subprocess.run([
        "git", "-C", str(repo), "-c", "user.name=R251 Fixture", "-c",
        "user.email=r251-fixture@example.invalid", "commit", "-q", "-m", "fixture",
    ], check=True)
    commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD^{tree}"], text=True).strip()
    return repo, commit, tree


def _bind_fixture_repository(record, commit, tree):
    record["source_commit"] = commit
    record["source_tree"] = tree
    scope = record["exploratory_execution"]
    scope["execution"]["configuration_sha256"] = local_exploratory_configuration_sha256(record)


def test_synthetic_lifecycle_has_one_loader_boundary_four_inputs_and_three_ranked_windows():
    record = _local_record()
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    grant_raw = _grant_bytes(binding)
    grant = verify_local_exploratory_grant(
        grant_raw, expected_sha256=hashlib.sha256(grant_raw).hexdigest(), binding=binding,
    )
    profile = _profile()
    windows = _synthetic_windows(profile, record["exploratory_execution"]["source"]["source_sha256"])
    constructor_calls = []
    session = EG2QualificationSession(
        EG2ResourceLimits(max_model_loads=1, max_encoded_inputs=4), campaign_id="r251-fixture-lifecycle",
    )

    class PointRuntime:
        def embed_texts(self, _queries):
            return np.asarray([[1.0, 0.0]], dtype="float32")

    class VideoRuntime:
        def __init__(self, runtime_profile):
            self.profile = runtime_profile

        def encode_video_windows(self, _windows):
            return SimpleNamespace(vectors=np.asarray(
                [[0.0, 1.0], [0.8, 0.6], [1.0, 0.0]], dtype="float32",
            ))

    def fake_qualified_loader():
        validate_trusted_precall_binding(
            binding, expected_digest=binding.sha256, expected_values=_expected_values(record),
            before_load=lambda: constructor_calls.append("NONQUALIFYING_FAKE_CONSTRUCTOR"),
        )
        return PointRuntime(), VideoRuntime(profile)

    with local_exploratory_scope(
        binding, grant,
        now_utc=lambda: datetime(2026, 12, 10, 12, tzinfo=timezone.utc),
    ):
        point_runtime, video_runtime = session.execute_model_load(fake_qualified_loader)

    query_vector, video_vectors = _budgeted_local_encodings(
        session=session, point_runtime=point_runtime, video_runtime=video_runtime,
        windows=windows, query=record["exploratory_execution"]["workload"]["query"],
        resource_sampler=lambda: EG2ResourceSnapshot(0.0, 0, 0, 0, 0),
    )
    result = rank_local_exploratory_windows(
        query=record["exploratory_execution"]["workload"]["query"],
        query_vector=query_vector, video_vectors=video_vectors, windows=windows,
        profile=profile, binding_record=record,
    )

    assert constructor_calls == ["NONQUALIFYING_FAKE_CONSTRUCTOR"]
    assert session.model_loads == 1
    assert session.encoded_inputs == 4
    assert len(result.hits) == 3
    assert result.production_qualified is False
    assert result.operational_admission == "NONE"


def test_parent_binds_exact_one_shot_identity_and_offline_supervisor_environment(tmp_path, monkeypatch):
    repo, commit, tree = _fixture_repository(tmp_path)
    namespace = tmp_path / "evidence" / "attempt-001"
    binding_path = tmp_path / "binding.json"
    grant_path = tmp_path / "grant.json"
    manifest_path = tmp_path / "manifest.json"
    manifest_raw = b'{"synthetic_fixture":true}'
    manifest_path.write_bytes(manifest_raw)

    record = _local_record()
    _bind_fixture_repository(record, commit, tree)
    record["output_root"] = str(namespace)
    scope = record["exploratory_execution"]
    scope["handling"]["evidence_namespace"] = str(namespace)
    scope["workload"]["manifest_sha256"] = hashlib.sha256(manifest_raw).hexdigest()
    command = list(record["command"])
    for index, value in enumerate(command):
        if value == "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/workload.json":
            command[index] = str(manifest_path)
        elif value == "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/binding.json":
            command[index] = str(binding_path)
        elif value == "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/grant.json":
            command[index] = str(grant_path)
    record["command"] = command
    scope["execution"]["command"] = command
    scope["execution"]["configuration_sha256"] = local_exploratory_configuration_sha256(record)
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    binding_path.write_bytes(json.dumps(
        binding.canonical_record(), sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii"))
    grant_raw = _grant_bytes(binding)
    grant_path.write_bytes(grant_raw)
    expected_grant_sha256 = hashlib.sha256(grant_raw).hexdigest()
    runner = PilotAttemptRunner(namespace)
    observed = {}

    def fake_run(self, **kwargs):
        observed.update(kwargs)
        return "FIXTURE_HANDOFF_ONLY"

    monkeypatch.setattr(PilotAttemptRunner, "run", fake_run)
    result = run_local_exploratory_attempt(
        runner=runner, binding_path=binding_path, expected_binding_sha256=binding.sha256,
        grant_path=grant_path, expected_grant_sha256=expected_grant_sha256,
        manifest_path=manifest_path, cwd=repo,
    )

    assert result == "FIXTURE_HANDOFF_ONLY"
    assert observed["attempt_id"] == record["attempt_id"]
    assert observed["input_sha256"] == scope["workload"]["workload_sha256"]
    assert observed["config_sha256"] == scope["execution"]["configuration_sha256"]
    assert observed["policy_sha256"] == expected_grant_sha256
    assert observed["timeout_seconds"] == record["resource_ceilings"]["max_wall_clock_seconds"]
    assert observed["command"] == command
    assert observed["env"]["VIP_LOCAL_EXPLORATORY_EXPECTED_BINDING_SHA256"] == binding.sha256
    assert observed["env"]["VIP_LOCAL_EXPLORATORY_EXPECTED_GRANT_SHA256"] == expected_grant_sha256
    assert observed["env"]["VIP_LOCAL_EXPLORATORY_PARENT_SUPERVISED"] == "1"
    assert observed["env"]["HF_HUB_OFFLINE"] == "1"
    assert observed["env"]["TRANSFORMERS_OFFLINE"] == "1"
    assert observed["env"]["PYTHONDONTWRITEBYTECODE"] == "1"
    assert observed["env"]["PYTHONPATH"] == f"{repo / 'src'}:{repo / 'experiments'}"


def test_parent_refuses_manifest_path_different_from_bound_command(tmp_path, monkeypatch):
    repo, commit, tree = _fixture_repository(tmp_path)
    namespace = tmp_path / "evidence" / "attempt-001"
    binding_path = tmp_path / "binding.json"
    grant_path = tmp_path / "grant.json"
    manifest_path = tmp_path / "manifest.json"
    alternate_manifest_path = tmp_path / "alternate-manifest.json"
    manifest_raw = b'{"synthetic_fixture":true}'
    manifest_path.write_bytes(manifest_raw)
    alternate_manifest_path.write_bytes(manifest_raw)

    record = _local_record()
    _bind_fixture_repository(record, commit, tree)
    record["output_root"] = str(namespace)
    scope = record["exploratory_execution"]
    scope["handling"]["evidence_namespace"] = str(namespace)
    scope["workload"]["manifest_sha256"] = hashlib.sha256(manifest_raw).hexdigest()
    command = list(record["command"])
    for index, value in enumerate(command):
        if value == "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/workload.json":
            command[index] = str(manifest_path)
        elif value == "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/binding.json":
            command[index] = str(binding_path)
        elif value == "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/grant.json":
            command[index] = str(grant_path)
    record["command"] = command
    scope["execution"]["command"] = command
    scope["execution"]["configuration_sha256"] = local_exploratory_configuration_sha256(record)
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    binding_path.write_bytes(json.dumps(
        binding.canonical_record(), sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii"))
    grant_raw = _grant_bytes(binding)
    grant_path.write_bytes(grant_raw)
    runner = PilotAttemptRunner(namespace)
    invoked = []
    monkeypatch.setattr(PilotAttemptRunner, "run", lambda _self, **_kwargs: invoked.append(True))

    import pytest

    with pytest.raises(ValueError, match="ARTIFACT_PATH_MISMATCH"):
        run_local_exploratory_attempt(
            runner=runner, binding_path=binding_path, expected_binding_sha256=binding.sha256,
            grant_path=grant_path, expected_grant_sha256=hashlib.sha256(grant_raw).hexdigest(),
            manifest_path=alternate_manifest_path, cwd=repo,
        )
    assert invoked == []
    assert not namespace.exists()


def test_parent_refuses_checkout_with_different_bound_tree_before_reservation(tmp_path, monkeypatch):
    repo, commit, tree = _fixture_repository(tmp_path)
    namespace = tmp_path / "evidence" / "attempt-001"
    binding_path = tmp_path / "binding.json"
    grant_path = tmp_path / "grant.json"
    manifest_path = tmp_path / "manifest.json"
    manifest_raw = b'{"synthetic_fixture":true}'
    manifest_path.write_bytes(manifest_raw)

    record = _local_record()
    _bind_fixture_repository(record, commit, "f" * 40)
    record["output_root"] = str(namespace)
    scope = record["exploratory_execution"]
    scope["handling"]["evidence_namespace"] = str(namespace)
    scope["workload"]["manifest_sha256"] = hashlib.sha256(manifest_raw).hexdigest()
    command = list(record["command"])
    for index, value in enumerate(command):
        if value == "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/workload.json":
            command[index] = str(manifest_path)
        elif value == "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/binding.json":
            command[index] = str(binding_path)
        elif value == "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/grant.json":
            command[index] = str(grant_path)
    record["command"] = command
    scope["execution"]["command"] = command
    scope["execution"]["configuration_sha256"] = local_exploratory_configuration_sha256(record)
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    binding_path.write_bytes(json.dumps(
        binding.canonical_record(), sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii"))
    grant_raw = _grant_bytes(binding)
    grant_path.write_bytes(grant_raw)
    runner = PilotAttemptRunner(namespace)
    invoked = []
    monkeypatch.setattr(PilotAttemptRunner, "run", lambda _self, **_kwargs: invoked.append(True))

    import pytest

    with pytest.raises(ValueError, match="SOURCE_IDENTITY_MISMATCH"):
        run_local_exploratory_attempt(
            runner=runner, binding_path=binding_path, expected_binding_sha256=binding.sha256,
            grant_path=grant_path, expected_grant_sha256=hashlib.sha256(grant_raw).hexdigest(),
            manifest_path=manifest_path, cwd=repo,
        )
    assert invoked == []
    assert not namespace.exists()


def test_checkout_identity_verifier_refuses_dirty_execution_source(tmp_path):
    repo, commit, tree = _fixture_repository(tmp_path)
    (repo / "fixture.txt").write_text("modified after bound commit\n", encoding="utf-8")
    with __import__("pytest").raises(ValueError, match="SOURCE_CHECKOUT_DIRTY"):
        _verify_execution_checkout(repo, {"source_commit": commit, "source_tree": tree})
