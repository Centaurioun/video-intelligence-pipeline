"""Model-free R240 contract checks; these never admit actual-pilot artifacts."""
from __future__ import annotations

import hashlib
import base64
import json
import os
import platform
from pathlib import Path
import subprocess
import sys
import pytest

import persistent_local_index.video_persistence as persistence
from gate0.canonical_json import canonical_bytes


from persistent_local_index.video_persistence import (
    ActualPilotAdmissionTrustExpectation, observed_pilot_artifact_identities,
    _verify_admitted_video_revision_snapshot,
)


def _observe_synthetic_execution_identity(repo_root, video_identity):
    source_paths = {
        "local_semantic": repo_root / "src/vip_fvs/local_semantic.py",
        "model_loader": repo_root / "src/vip_fvs/eg2_model_loader.py",
        "qualification": repo_root / "src/vip_fvs/eg2_qualification.py",
        "observer": repo_root / "scripts/vip-eg2-direct-modality-qualification.py",
    }
    head, tree = subprocess.check_output(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD", "HEAD^{tree}"], text=True,
    ).splitlines()
    interpreter = Path(sys.executable)
    expected_coverage = [dict(item) for item in video_identity.expected_coverage]
    declared_inventory = [dict(item) for item in video_identity.declared_inventory]
    return {
        "source_commit": head,
        "source_tree": tree,
        "source_implementation_digests": {
            name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in source_paths.items()
        },
        "lexical_interpreter": str(interpreter),
        "lexical_interpreter_sha256": hashlib.sha256(interpreter.read_bytes()).hexdigest(),
        "environment_prefix": sys.prefix,
        "python_version": platform.python_version(),
        "platform": f"{platform.system().lower()}-{platform.machine().lower()}",
        "fixture_inventory_sha256": hashlib.sha256(canonical_bytes(declared_inventory)).hexdigest(),
        "expected_coverage_sha256": hashlib.sha256(canonical_bytes(expected_coverage)).hexdigest(),
        "expected_windows": [row["window_fingerprint"] for row in expected_coverage],
    }


def _r240_operational_child_script():
    return r'''
import base64, hashlib, json, os, platform, sys
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from test_eg2_candidate_identity import (
    _fixed_fake_runtime_inputs, _operational_expected, _operational_test_trust,
    _run_fixed_fake_runtime,
)
from test_pilot_index import _sign
from gate0.canonical_json import canonical_bytes
from vip_fvs import eg2_candidate_identity as identity, pilot_authority, pilot_execution
from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding
from vip_fvs.pilot_authority import verify_pilot_build_authority, verify_pilot_operational_release

m=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
record=m["record"]
fixture_root=Path(m["fixture_root"])
reconstructed, model_root, direct_identity, profiles, window, video_identity = _fixed_fake_runtime_inputs(
    fixture_root, record=record)
if canonical_bytes(reconstructed)!=canonical_bytes(record):
    raise SystemExit("BINDING_RECONSTRUCTION_MISMATCH")
build_payload=m["build_payload"]
build_envelope=base64.b64decode(m["build_envelope_b64"],validate=True)
expected_build_envelope,build_trust=_sign(build_payload)
build_digest=m["build_authority_sha256"]
if expected_build_envelope!=build_envelope or hashlib.sha256(canonical_bytes(build_payload)).hexdigest()!=build_digest:
    raise SystemExit("BUILD_ENVELOPE_COMMITMENT_MISMATCH")
build=verify_pilot_build_authority(build_envelope,expected_digest=build_digest,
    trust_snapshot=build_trust,now=m["build_now"],expected_payload=build_payload)
operational_payload=m["operational_payload"]
release_envelope=base64.b64decode(m["release_envelope_b64"],validate=True)
release_digest=m["release_sha256"]
trust=_operational_test_trust(operational_payload)
release=verify_pilot_operational_release(release_envelope,expected_digest=release_digest,
    trust_snapshot=trust,now=datetime.now(timezone.utc),expected_payload=operational_payload,
    current_trust_snapshot=lambda: trust)
status=pilot_authority.verify_operational_release_snapshot(release)
command=m["command"]
config=m["configuration"]
workload_material={"build_authority_sha256":build.digest,"assets":build_payload["corpus"]["assets"],
    "window_fingerprints":build_payload["planned_index"]["window_fingerprints"],
    "attempt_id":record["attempt_id"],"reservation_id":record["operational_execution"]["source_workload"]["reservation_id"],
    "evidence_namespace":record["operational_execution"]["source_workload"]["evidence_namespace"]}
workload_sha=hashlib.sha256(canonical_bytes(workload_material)).hexdigest()
repo_root=Path(m["repo_root"])
observed_head,observed_tree=subprocess.check_output(
    ["git","-C",str(repo_root),"rev-parse","HEAD","HEAD^{tree}"],text=True).splitlines()
source_paths={
    "local_semantic":repo_root/"src/vip_fvs/local_semantic.py",
    "model_loader":repo_root/"src/vip_fvs/eg2_model_loader.py",
    "qualification":repo_root/"src/vip_fvs/eg2_qualification.py",
    "observer":repo_root/"scripts/vip-eg2-direct-modality-qualification.py",
}
observed_sources={name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in source_paths.items()}
observed_interpreter=Path(sys.executable)
observed_coverage=[dict(row) for row in video_identity.expected_coverage]
observed_inventory=[dict(row) for row in video_identity.declared_inventory]
observed_configuration=hashlib.sha256(canonical_bytes(config)).hexdigest()
if (command!=record["operational_execution"]["execution"]["command"]
    or list(sys.orig_argv)!=command
    or observed_configuration!=record["operational_execution"]["execution"]["configuration_sha256"]
    or config!=m["configuration"]
    or workload_sha!=record["operational_execution"]["source_workload"]["workload_sha256"]
    or workload_sha!=status["workload_sha256"]
    or build.digest!=status["build_authority_sha256"]
    or status["execution_identity_sha256"]!=identity.operational_execution_identity_sha256(record)
    or status["runtime_representation_identity_sha256"]!=identity.operational_runtime_representation_identity_sha256(record)
    or status["source_window_authorization_sha256"]!=identity.operational_source_window_authorization_sha256(record)
    or status["source_commit"]!=observed_head or record["source_commit"]!=observed_head
    or status["source_tree"]!=observed_tree or record["source_tree"]!=observed_tree
    or dict(status["source_implementation_digests"])!=observed_sources
    or record["source_implementation_digests"]!=observed_sources
    or tuple(sorted({row["authorization_ref"] for row in build_payload["corpus"]["assets"]}))
       !=tuple(sorted(record["operational_execution"]["source_workload"]["authorization_refs"]))
    or record["operational_execution"]["source_workload"]["corpus_id"]!=build_payload["authority_id"]
    or tuple(row["window_fingerprint"] for row in video_identity.expected_coverage)
       !=tuple(build_payload["planned_index"]["window_fingerprints"])
    or status["attempt_id"]!=record["attempt_id"]
    or status["reservation_id"]!=record["operational_execution"]["source_workload"]["reservation_id"]
    or status["evidence_namespace"]!=record["operational_execution"]["source_workload"]["evidence_namespace"]
    or not pilot_execution._operational_namespace_matches(Path(m["reservation_dir"]),status["evidence_namespace"])
    or str(observed_interpreter)!=record["lexical_interpreter"]
    or hashlib.sha256(observed_interpreter.read_bytes()).hexdigest()!=record["lexical_interpreter_sha256"]
    or sys.prefix!=record["environment_prefix"]
    or platform.python_version()!=record["python_version"]
    or f"{platform.system().lower()}-{platform.machine().lower()}"!=record["platform"]
    or hashlib.sha256(canonical_bytes(observed_inventory)).hexdigest()!=record["fixture_inventory_sha256"]
    or hashlib.sha256(canonical_bytes(observed_coverage)).hexdigest()!=record["expected_coverage_sha256"]
    or [row["window_fingerprint"] for row in observed_coverage]!=build_payload["planned_index"]["window_fingerprints"]
    or status["test_only"] is not True
    or status["operational_scope_sha256"]!=record["operational_execution"]["release"]["operational_scope_sha256"]
    or hashlib.sha256(Path(identity.__file__).read_bytes()).hexdigest()!=status["operational_validator_sha256"]
    ):
    raise SystemExit("SUPERVISED_OBSERVED_COMMITMENT_MISMATCH")
binding=EG2CandidatePrecallBinding.from_json(canonical_bytes(record))
if binding.sha256!=m["binding_sha256"] or m["binding_expected_values"]!=_operational_expected(record):
    raise SystemExit("BINDING_DIGEST_MISMATCH")
result=_run_fixed_fake_runtime(record,release,m["reservation_dir"],model_root,direct_identity,profiles,window)
if result.constructor_calls!=1 or result.qualifying or result.provenance!="TEST_ONLY_FAKE_CONSTRUCTOR":
    raise SystemExit("FIXED_FAKE_LOADER_RESULT_INVALID")
marker=Path(m["result_path"])
marker.write_text(json.dumps({"constructor_calls":result.constructor_calls,"qualifying":result.qualifying,
    "provenance":result.provenance,"shared_loader_pair":result.shared_loader_pair,
    "point_is_test_double":result.point_runtime.is_test_double,
    "video_is_test_double":result.video_runtime.is_test_double},sort_keys=True),encoding="utf-8")
print(marker.read_text(encoding="utf-8"),flush=True)
'''


def test_observed_artifact_identities_are_separate_and_output_bound():
    seal = {
        "generation_id": "a" * 64, "revision_id": "00000000-0000-4000-8000-000000000001",
        "immutable_manifest_sha256": "b" * 64, "logical_records_sha256": "c" * 64,
    }
    observed = observed_pilot_artifact_identities(
        runtime_identity="runtime-r240", space={"dimension": 2}, policy={"normalization": "l2"},
        declared_inventory=({"source_sha256": "d" * 64},),
        expected_coverage=({"window_fingerprint": "e" * 64},), seal=seal,
        artifact_inventory={"manifest": "f" * 64, "database": "1" * 64,
                     "vectors": "2" * 64, "seal": "3" * 64},
    )
    assert set(observed) == {
        "observed_index_representation_sha256", "observed_inventory_coverage_sha256",
        "execution_output_evidence_sha256",
    }
    assert len(set(observed.values())) == 3

    changed = observed_pilot_artifact_identities(
        runtime_identity="runtime-r240", space={"dimension": 2}, policy={"normalization": "l2"},
        declared_inventory=({"source_sha256": "d" * 64},),
        expected_coverage=({"window_fingerprint": "e" * 64},), seal=seal,
        artifact_inventory={"manifest": "f" * 64, "database": "1" * 64,
                     "vectors": "2" * 64, "seal": "4" * 64},
    )
    assert changed["observed_index_representation_sha256"] == observed["observed_index_representation_sha256"]
    assert changed["observed_inventory_coverage_sha256"] == observed["observed_inventory_coverage_sha256"]
    assert changed["execution_output_evidence_sha256"] != observed["execution_output_evidence_sha256"]
    # The observed index digest uses a plain persisted identity projection, not R239's domain.
    assert observed["observed_index_representation_sha256"] == hashlib.sha256(
        b'{"policy":{"normalization":"l2"},"runtime_identity":"runtime-r240","space":{"dimension":2}}'
    ).hexdigest()


def test_actual_pilot_commitment_reconciliation_keeps_authorization_and_output_distinct():
    authority = {
        "authorization_digest": "0" * 64,
        "authorization_ref": "test-only://r240/authority",
        "execution_identity_sha256": "1" * 64,
        "build_authority_sha256": "2" * 64,
        "runtime_representation_identity_sha256": "3" * 64,
        "source_window_authorization_sha256": "4" * 64,
        "output_evidence_sha256": "7" * 64,
    }
    observed = {
        "observed_index_representation_sha256": "5" * 64,
        "observed_inventory_coverage_sha256": "6" * 64,
        "execution_output_evidence_sha256": "7" * 64,
    }
    reconciled = persistence._reconcile_actual_pilot_output_commitments(authority, observed)
    assert set(reconciled) == {
        "runtime_representation_identity_sha256", "source_window_authorization_sha256",
        "observed_index_representation_sha256", "observed_inventory_coverage_sha256",
        "output_evidence_sha256", "execution_output_evidence_sha256",
    }
    assert len(set(reconciled.values())) == 5
    assert reconciled["output_evidence_sha256"] == reconciled["execution_output_evidence_sha256"]
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OUTPUT_EVIDENCE_MISMATCH"):
        persistence._reconcile_actual_pilot_output_commitments(
            authority, {**observed, "execution_output_evidence_sha256": "8" * 64},
        )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_AUTHORITY_VERIFICATION_INVALID"):
        persistence._reconcile_actual_pilot_output_commitments(
            {**authority, "unexpected": "claim"}, observed,
        )


def test_actual_pilot_reader_accepts_writer_schema_then_rejects_signed_test_only_authority(tmp_path):
    """The shared receipt shape parses, but genuine test-only authority cannot admit it."""
    from test_eg2_candidate_identity import _signed_operational_fixture
    from vip_fvs import pilot_authority

    _record, _payload, _envelope, _digest, _trust, _current, proof = _signed_operational_fixture()
    generation_id = "a" * 64
    revision_id = "00000000-0000-4000-8000-000000000001"
    verified = pilot_authority.verify_operational_release_snapshot(proof)
    manifest = {
        "schema_id": "vip07.video-manifest.v1", "video_generation_id": generation_id,
        "video_revision_id": revision_id, "video_space_id": "e" * 64,
        "video_policy_id": "f" * 64, "space": {}, "policy": {},
        "generation": {name: "x" for name in persistence._GENERATION_FIELDS},
    }
    manifest["generation"].update({"schema_id": "vip07.video-generation.v1",
                                   "qualification_mode": "REAL_EG2"})
    seal = {
        "schema_id": "vip07.video-seal-receipt.v1", "generation_id": generation_id,
        "revision_id": revision_id, "space_id": "e" * 64, "policy_id": "f" * 64,
        "d01_fingerprint": "1" * 64, "declared_inventory_sha256": "2" * 64,
        "expected_coverage_sha256": "3" * 64, "immutable_manifest_sha256": "0" * 64,
        "logical_records_sha256": "4" * 64, "sqlite_file_sha256": "5" * 64,
        "vector_file_sha256": "6" * 64, "vector_dimension": 2, "vector_dtype": "<f4",
        "normalization_tolerance": 1e-6, "committed_window_count": 0,
        "committed_vector_bytes": 0, "coverage_state": "COMPLETE", "qualification_mode": "REAL_EG2",
    }
    seal["immutable_manifest_sha256"] = persistence._domain_sha(
        b"VIP07:VIDEO-MANIFEST:v1\x00", canonical_bytes(manifest)
    )
    # This synthetic receipt is only a schema probe. It is paired with a genuine
    # verifier-issued test-only proof, which must be rejected at the actual gate.
    receipt = {
        "schema_id": "vip07.actual-pilot-video-admission-receipt.v1",
        "generation_id": generation_id, "revision_id": revision_id,
        "operational_authorization": pilot_authority._plain_authority_value(verified),
        "runtime_representation_identity_sha256": "b" * 64,
        "source_window_authorization_sha256": "c" * 64,
        "output_evidence_sha256": "d" * 64,
        "observed_index_representation_sha256": "7" * 64,
        "observed_inventory_coverage_sha256": "8" * 64,
        "execution_output_evidence_sha256": "d" * 64,
        "artifact_inventory": {"manifest": "9" * 64, "database": "a" * 64,
                               "vectors": "b" * 64, "seal": "c" * 64},
        "seal_receipt_sha256": persistence._domain_sha(
            b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", canonical_bytes(seal)
        ),
        "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE", "decision": "ACTUAL_PILOT_ONLY_ADMITTED",
    }
    assert set(receipt) == persistence._ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS
    receipt_bytes = canonical_bytes(receipt)
    trust = ActualPilotAdmissionTrustExpectation(
        generation_id, revision_id, persistence._actual_pilot_admission_receipt_sha256(receipt),
        proof, pilot_authority.verify_actual_pilot_operational_authority,
    )
    paths = persistence.video_revision_paths(tmp_path, generation_id, revision_id)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_AUTHORITY_NO_LONGER_VALID"):
        _verify_admitted_video_revision_snapshot(
            paths, trust,
            {"manifest": canonical_bytes(manifest), "database": b"{}", "vectors": b"",
             "seal": canonical_bytes(seal), "admission": receipt_bytes},
            allow_actual_pilot=True,
        )


@pytest.mark.parametrize("contradiction", [None, "commit", "tree", "implementation", "interpreter",
                                             "python", "configuration", "windows"])
def test_r243_supervised_child_observes_signed_execution_identity_before_fake_loader(tmp_path, contradiction):
    from test_eg2_candidate_identity import (
        _fixed_fake_runtime_inputs, _operational_test_trust, _signed_operational_fixture,
        _operational_expected, _verified_build_for_video_identity,
    )
    from test_pilot_index import _sign, _NOW
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding,
        operational_execution_identity_sha256, operational_runtime_representation_identity_sha256,
    )
    from vip_fvs.pilot_authority import verify_operational_release_snapshot
    from vip_fvs.pilot_execution import PilotAttemptError, PilotAttemptRunner

    fixture_root = tmp_path / "child-fixture"
    fixture_root.mkdir()
    record, _model_root, _direct_identity, _profiles, _window, video_identity = \
        _fixed_fake_runtime_inputs(fixture_root)
    repo_root = Path(__file__).resolve().parents[3]
    observed = _observe_synthetic_execution_identity(repo_root, video_identity)
    record.update({key: observed[key] for key in (
        "source_commit", "source_tree", "source_implementation_digests", "lexical_interpreter",
        "lexical_interpreter_sha256", "environment_prefix", "python_version", "platform",
        "fixture_inventory_sha256", "expected_coverage_sha256",
    )})
    record["operational_execution"]["build_authority"].update({key: observed[key] for key in (
        "source_commit", "source_tree", "source_implementation_digests",
    )})
    if contradiction == "commit":
        record["source_commit"] = record["operational_execution"]["build_authority"]["source_commit"] = "0" * 40
    elif contradiction == "tree":
        record["source_tree"] = record["operational_execution"]["build_authority"]["source_tree"] = "0" * 40
    elif contradiction == "implementation":
        record["source_implementation_digests"]["observer"] = "0" * 64
        record["operational_execution"]["build_authority"]["source_implementation_digests"] = dict(
            record["source_implementation_digests"]
        )
    elif contradiction == "interpreter":
        record["lexical_interpreter_sha256"] = "0" * 64
    elif contradiction == "python":
        record["python_version"] = "3.0.0-contradiction"
    build_authority, build_payload, sign_build = _verified_build_for_video_identity(video_identity)
    build_envelope, build_trust = sign_build(build_payload)
    build_digest = hashlib.sha256(canonical_bytes(build_payload)).hexdigest()
    assert build_digest == build_authority.digest

    attempt_id = "r242-child-attempt-001"
    reservation_id = "r242-child-reservation-001"
    evidence_namespace = str((tmp_path / "r242-test-only-child").resolve())
    assets = build_payload["corpus"]["assets"]
    authorization_refs = sorted({item["authorization_ref"] for item in assets})
    workload_material = {
        "build_authority_sha256": build_digest,
        "assets": assets,
        "window_fingerprints": build_payload["planned_index"]["window_fingerprints"],
        "attempt_id": attempt_id,
        "reservation_id": reservation_id,
        "evidence_namespace": evidence_namespace,
    }
    workload_sha256 = hashlib.sha256(canonical_bytes(workload_material)).hexdigest()
    configuration = {
        "attempt_id": attempt_id, "mode": "TEST_ONLY_FAKE_LOADER",
        "workload_sha256": workload_sha256,
        "runtime_representation_identity_sha256": operational_runtime_representation_identity_sha256(record),
    }
    configuration_sha256 = hashlib.sha256(canonical_bytes(configuration)).hexdigest()
    if contradiction == "configuration":
        configuration_sha256 = "0" * 64
    elif contradiction == "windows":
        record["expected_coverage_sha256"] = "0" * 64
    fixture_path = tmp_path / "r242-child-input.json"
    result_path = tmp_path / "r242-child-result.json"
    reservation_dir = Path(evidence_namespace)
    reservation_dir.mkdir(parents=True)
    command = [sys.executable, "-c", _r240_operational_child_script(), str(fixture_path)]

    record["attempt_id"] = attempt_id
    operational = record["operational_execution"]
    operational["build_authority"].update({
        "envelope_sha256": build_digest, "operation": "BUILD",
    })
    operational["source_workload"].update({
        "source_id": "r242-synthetic-source", "corpus_id": build_payload["authority_id"],
        "authorization_refs": authorization_refs, "workload_sha256": workload_sha256,
        "reservation_id": reservation_id, "evidence_namespace": evidence_namespace,
    })
    operational["execution"].update({
        "command": command, "configuration_sha256": configuration_sha256,
    })
    from vip_fvs.eg2_candidate_identity import operational_scope_sha256
    operational["release"]["operational_scope_sha256"] = operational_scope_sha256(record)
    record, release_payload, release_envelope, release_digest, _trust, _current, release_proof = \
        _signed_operational_fixture(record=record)
    assert release_proof.test_only is True
    assert release_payload["build_authority_sha256"] == build_digest
    proof_status = verify_operational_release_snapshot(release_proof)
    expected_binding = _operational_expected(record)
    try:
        binding = EG2CandidatePrecallBinding.from_mapping(record)
    except ValueError as exc:
        if contradiction not in {"interpreter", "python"}:
            raise
        assert "EG2_PRECALL_BINDING_INVALID:PINNED_MODEL_OR_RUNTIME" in str(exc)
        assert list(reservation_dir.glob("operational-*.consumed.json")) == []
        assert not result_path.exists()
        return

    fixture_path.write_bytes(canonical_bytes({
        "record": record,
        "binding_sha256": binding.sha256,
        "binding_expected_values": expected_binding,
        "build_payload": build_payload,
        "build_envelope_b64": base64.b64encode(build_envelope).decode("ascii"),
        "build_authority_sha256": build_digest,
        "build_now": _NOW,
        "operational_payload": release_payload,
        "release_envelope_b64": base64.b64encode(release_envelope).decode("ascii"),
        "release_sha256": release_digest,
        "command": command,
        "configuration": configuration,
        "fixture_root": str(fixture_root),
        "reservation_dir": str(reservation_dir),
        "result_path": str(result_path),
        "repo_root": str(repo_root),
    }))

    reservation = {key: proof_status[key] for key in (
        "reservation_id", "workload_sha256", "release_sha256", "evidence_namespace",
        "build_authority_sha256", "runtime_representation_identity_sha256",
    )}
    reservation.update({
        "execution_command": command,
        "configuration_sha256": configuration_sha256,
        "execution_identity_sha256": operational_execution_identity_sha256(record),
        "runtime_representation_identity_sha256": operational_runtime_representation_identity_sha256(record),
    })
    child_env = dict(os.environ)
    child_env["PYTHONPATH"] = os.pathsep.join((
        str(Path(__file__).resolve().parents[1] / "unit"),
        str(Path(__file__).resolve().parents[1] / "integration"),
        str(Path(__file__).resolve().parents[3] / "src"),
        str(Path(__file__).resolve().parents[3] / "experiments"),
        child_env.get("PYTHONPATH", ""),
    ))
    result = PilotAttemptRunner(reservation_dir).run(
        attempt_id=attempt_id, command=command, input_sha256=workload_sha256,
        config_sha256=configuration_sha256,
        policy_sha256=hashlib.sha256(canonical_bytes(build_payload["sampling"])).hexdigest(),
        timeout_seconds=30, cwd=Path(__file__).resolve().parents[3], env=child_env,
        operational_reservation=reservation,
    )
    if contradiction is not None:
        assert result.status == "FAILED", result.stderr.decode(errors="replace")
        assert b"SUPERVISED_OBSERVED_COMMITMENT_MISMATCH" in result.stderr
        assert list(reservation_dir.glob("operational-*.consumed.json")) == []
        assert not result_path.exists()
        return
    assert result.status == "SUCCEEDED", result.stderr.decode(errors="replace")
    outcome = json.loads(result_path.read_text(encoding="utf-8"))
    assert outcome == {
        "constructor_calls": 1, "qualifying": False,
        "provenance": "TEST_ONLY_FAKE_CONSTRUCTOR", "shared_loader_pair": True,
        "point_is_test_double": True, "video_is_test_double": True,
    }
    consumed = list(reservation_dir.glob("operational-*.consumed.json"))
    assert len(consumed) == 1
    consumed_record = json.loads(consumed[0].read_text(encoding="utf-8"))
    assert consumed_record["attempt_id"] == attempt_id
    assert consumed_record["release_sha256"] == release_digest
    durable_attempt = json.loads((reservation_dir / f"{attempt_id}.json").read_text(encoding="utf-8"))
    assert durable_attempt["operational_reservation"]["build_authority_sha256"] == build_digest
    with pytest.raises(PilotAttemptError, match="ATTEMPT_ALREADY_RESERVED"):
        PilotAttemptRunner(reservation_dir).run(
            attempt_id=attempt_id, command=command, input_sha256=workload_sha256,
            config_sha256=configuration_sha256,
            policy_sha256=hashlib.sha256(canonical_bytes(build_payload["sampling"])).hexdigest(),
            timeout_seconds=30, cwd=Path(__file__).resolve().parents[3], env=child_env,
            operational_reservation=reservation,
        )
