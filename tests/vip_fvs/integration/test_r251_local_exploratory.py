"""Synthetic integration checks for the LOCAL_EXPLORATORY supervisor handoff."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import textwrap
from datetime import datetime, timezone
from types import SimpleNamespace

import numpy as np
import pytest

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
        binding, grant, consume_reservation=lambda _grant: True,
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
    assert observed["env"]["TMPDIR"] == str(namespace / "tmp")
    assert observed["env"]["TMP"] == observed["env"]["TEMP"] == str(namespace / "tmp")
    assert observed["local_exploratory_reservation"]["binding_sha256"] == binding.sha256
    assert observed["local_exploratory_reservation"]["grant_sha256"] == expected_grant_sha256
    assert observed["local_exploratory_reservation"]["temp_root"] == str(namespace / "tmp")


@pytest.mark.parametrize("fail_encoding", [False, True])
def test_real_supervisor_runs_nonqualifying_child_and_reconciles_one_shot_reservation(tmp_path, fail_encoding):
    repo = tmp_path / "fixture-child-repo"
    (repo / "src/vip_fvs").mkdir(parents=True)
    (repo / "src/gate0").mkdir(parents=True)
    (repo / "experiments/gate0").mkdir(parents=True)
    (repo / "fixture.txt").write_text("synthetic-only child fixture\n", encoding="utf-8")
    source_root = Path(__file__).resolve().parents[3]
    for relpath in (
        "eg2_candidate_identity.py", "eg2_runtime.py", "local_exploratory.py", "pilot_execution.py",
    ):
        shutil.copyfile(source_root / "src/vip_fvs" / relpath, repo / "src/vip_fvs" / relpath)
    copied_local = repo / "src/vip_fvs/local_exploratory.py"
    text = copied_local.read_text(encoding="utf-8")
    start = text.index("def _verify_current_local_exploratory_runtime(")
    end = text.index("\ndef run_local_exploratory_attempt(", start)
    copied_local.write_text(
        text[:start] + "def _verify_current_local_exploratory_runtime(_record, _root):\n    return None\n" + text[end:],
        encoding="utf-8",
    )
    (repo / "src/vip_fvs/__init__.py").write_text("", encoding="utf-8")
    (repo / "src/gate0/__init__.py").write_text("", encoding="utf-8")
    shutil.copyfile(source_root / "src/gate0/canonical_json.py", repo / "src/gate0/canonical_json.py")
    (repo / "src/vip_fvs/pilot_runtime.py").write_text(textwrap.dedent("""
        from types import SimpleNamespace
        def verify_qualified_technical_identity(**_kwargs):
            identity = SimpleNamespace(test_only_fixture=True)
            profile = SimpleNamespace(representation_identity=identity)
            return SimpleNamespace(profiles=(profile,))
    """), encoding="utf-8")
    (repo / "src/vip_fvs/video_retrieval.py").write_text(textwrap.dedent("""
        import numpy as np
        def score_video_window_vectors(query_vector, window_vectors, _profile):
            q = query_vector / np.linalg.norm(query_vector)
            rows = window_vectors / np.linalg.norm(window_vectors, axis=1, keepdims=True)
            return tuple((float(score), index) for index, score in enumerate(rows @ q))
    """), encoding="utf-8")
    (repo / "src/vip_fvs/eg2_model_loader.py").write_text(textwrap.dedent("""
        import os
        from types import SimpleNamespace
        import numpy as np
        from vip_fvs.eg2_candidate_identity import validate_trusted_precall_binding
        from vip_fvs.eg2_runtime import EG2ResourceSnapshot
        PINNED_EG2_MODEL_REVISION = "f9972ac22e696a105c482202646979e33e4b5a1e"
        class FixturePointRuntime:
            def embed_texts(self, _queries):
                return np.asarray([[1.0, 0.0, 0.0]], dtype="float32")
        class FixtureVideoRuntime:
            def __init__(self, profile): self.profile = profile
            def encode_video_windows(self, _windows):
                if os.environ.get("R251_FIXTURE_FAIL_VIDEO") == "1":
                    raise RuntimeError("SYNTHETIC_FIXTURE_ENCODING_FAILURE")
                return SimpleNamespace(vectors=np.asarray([[0.0,1.0,0.0],[0.8,0.6,0.0],[1.0,0.0,0.0]], dtype="float32"))
        def _build_direct_modality_eg2_profiles(identity):
            return tuple(SimpleNamespace(
                representation_identity=identity, profile_fingerprint=fingerprint,
                window_construction_id="fixture-construction", sampling_policy_id="fixture-sampling",
                sampling_policy_version=1, dimension=3,
            ) for fingerprint in ("7"*64, "8"*64))
        def load_controlled_local_eg2_runtime(**kwargs):
            validate_trusted_precall_binding(
                kwargs["precall_binding"], expected_digest=kwargs["expected_binding_digest"],
                expected_values=kwargs["expected_binding_values"],
            )
            profile = _build_direct_modality_eg2_profiles(kwargs["direct_modality_identity"])[1]
            return FixturePointRuntime(), FixtureVideoRuntime(profile)
        def sample_local_mps_resources(_started, _temp_root): return EG2ResourceSnapshot(0.0, 0, 0, 0, 0)
    """), encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=R251 Fixture", "-c",
                    "user.email=r251-fixture@example.invalid", "commit", "-q", "-m", "fixture"], check=True)
    commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD^{tree}"], text=True).strip()

    namespace = tmp_path / "evidence-kanıt" / "attempt-001"
    artifact_root = tmp_path / "fixture-frames"
    artifact_root.mkdir()
    binding_path, grant_path = tmp_path / "binding.json", tmp_path / "grant.json"
    manifest_path = tmp_path / "manifest.json"
    preflight_path, receipt_path = tmp_path / "preflight.json", tmp_path / "receipt.json"
    qualification_binding_path = tmp_path / "qualification-binding.json"
    preflight_path.write_text("{}", encoding="utf-8")
    receipt_path.write_text("{}", encoding="utf-8")
    qualification_binding_path.write_text("{}", encoding="utf-8")
    record = _local_record()
    _bind_fixture_repository(record, commit, tree)
    record["output_root"] = str(namespace)
    record["attempt_id"] = "r251-subprocess-fixture"
    scope = record["exploratory_execution"]
    scope["execution"]["attempt_id"] = record["attempt_id"]
    scope["handling"]["evidence_namespace"] = str(namespace)
    scope["source"]["source_revision_id"] = "fixture-revision-001"
    command = list(record["command"])
    replacements = {
        "--manifest": manifest_path, "--binding": binding_path, "--grant": grant_path,
        "--preflight": preflight_path, "--receipt": receipt_path,
        "--qualification-binding": qualification_binding_path,
    }
    for index in range(3, len(command), 2):
        command[index + 1] = str(replacements[command[index]])
    record["command"] = command
    scope["execution"]["command"] = command
    scope["execution"]["configuration_sha256"] = local_exploratory_configuration_sha256(record)

    from PIL import Image
    windows = []
    for ordinal in range(3):
        start_pts = 90_000 + ordinal * 90_000
        frame_ids, frame_pts, frames = [], [], []
        for frame_index in range(8):
            frame_id = f"fixture-w{ordinal}-f{frame_index}"
            pts = start_pts + frame_index * 5_000
            image_path = artifact_root / f"{frame_id}.png"
            Image.new("RGB", (2, 2), (ordinal * 20, frame_index * 10, 30)).save(image_path)
            digest = hashlib.sha256(image_path.read_bytes()).hexdigest()
            frame_ids.append(frame_id)
            frame_pts.append(pts)
            frames.append({"frame_id": frame_id, "pts": pts, "sha256": digest, "path": str(image_path)})
        windows.append({
            "expected_ordinal": ordinal, "stream_index": 0, "start_pts": start_pts,
            "end_pts_exclusive": start_pts + 45_000, "timebase_num": 1, "timebase_den": 30_000,
            "frames": frames,
        })
    scope["workload"]["windows_sha256"] = hashlib.sha256(json.dumps(
        windows, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")).hexdigest()
    manifest = {
        "schema_id": "vip07.r250.s07-exploratory-workload.v1",
        "source_id": scope["source"]["source_id"],
        "source_revision_id": scope["source"]["source_revision_id"],
        "source_sha256": scope["source"]["source_sha256"],
        "workload_sha256": scope["workload"]["workload_sha256"],
        "query": scope["workload"]["query"], "windows": windows,
    }
    manifest_raw = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    manifest_path.write_bytes(manifest_raw)
    scope["workload"]["manifest_sha256"] = hashlib.sha256(manifest_raw).hexdigest()
    scope["workload"]["windows_sha256"] = hashlib.sha256(json.dumps(
        windows, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")).hexdigest()
    record["command"] = command
    scope["execution"]["command"] = command
    scope["execution"]["configuration_sha256"] = local_exploratory_configuration_sha256(record)
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    binding_path.write_bytes(json.dumps(binding.canonical_record(), sort_keys=True, separators=(",", ":"),
                               ensure_ascii=True).encode("ascii"))
    grant_raw = _grant_bytes(binding, valid_from="2026-01-01T00:00:00Z", expires_at="2030-01-01T00:00:00Z")
    grant_path.write_bytes(grant_raw)

    runner = PilotAttemptRunner(namespace)
    result = run_local_exploratory_attempt(
        runner=runner, binding_path=binding_path, expected_binding_sha256=binding.sha256,
        grant_path=grant_path, expected_grant_sha256=hashlib.sha256(grant_raw).hexdigest(),
        manifest_path=manifest_path, cwd=repo,
        env={"R251_FIXTURE_FAIL_VIDEO": "1"} if fail_encoding else None,
    )

    attempt_record = json.loads((namespace / f"{record['attempt_id']}.json").read_bytes())
    consumed_record = json.loads((namespace / f"local-exploratory-{record['attempt_id']}.consumed.json").read_bytes())
    assert attempt_record["status"] == ("FAILED" if fail_encoding else "SUCCEEDED")
    assert consumed_record["binding_sha256"] == binding.sha256
    assert consumed_record["grant_sha256"] == hashlib.sha256(grant_raw).hexdigest()
    assert consumed_record["child_pid"] != consumed_record["supervisor_pid"]
    if fail_encoding:
        failure_record = json.loads((namespace / "local-exploratory-failure.json").read_bytes())
        assert result.status == "FAILED"
        assert b"SYNTHETIC_FIXTURE_ENCODING_FAILURE" in result.stderr
        assert failure_record["failed_phase"] == "ENCODING_OR_RANKING"
        assert failure_record["model_loads"] == 1
        assert failure_record["encoded_inputs"] == 3
        assert len(failure_record["input_ledger"]) == 1
        assert not (namespace / "local-exploratory-result.json").exists()
    else:
        assert result.status == "SUCCEEDED", result.stderr.decode("utf-8", "replace")
        assert result.returncode == 0
        result_record = json.loads((namespace / "local-exploratory-result.json").read_bytes())
        assert result_record["model_loads"] == 1
        assert result_record["encoded_inputs"] == 4
        assert len(result_record["hits"]) == 3
        assert result_record["production_qualified"] is False
        assert result_record["operational_admission"] == "NONE"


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
