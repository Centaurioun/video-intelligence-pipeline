"""Task 5 verifier authority, P2 and S3/S4 coherence regressions."""
from dataclasses import replace
import json

import pytest

from gate0.feasibility.macos_stage_b_evidence_constants import AuthorityTuple, EvidenceDagError, EvidenceFailureCode
from gate0.feasibility import macos_stage_b_evidence_authority as authority_mod
from gate0.feasibility.macos_stage_b_evidence_authority import (
    derive_generation_identity, validate_s4_echo, verify_s3_authority_echo,
    S4_NOT_OBSERVED_KEYS_V1, S4_MEASURED_AND_OWNER_PINNED_KEYS_V1,
)


@pytest.fixture
def evidence_dag_authority():
    return AuthorityTuple("a" * 40, "b" * 40, "c" * 40, "d" * 40, 1)


def mutate_lower_hex(value):
    return ("f" if value[0] != "f" else "e") + value[1:]


@pytest.mark.parametrize("field", ("base_controller_commit", "applicable_spec_blob", "applicable_plan_blob", "generation_ordinal"))
def test_generation_identity_mutates_with_each_normative_input(evidence_dag_authority, field):
    baseline = derive_generation_identity(evidence_dag_authority)
    value = getattr(evidence_dag_authority, field)
    replacement = value + 1 if field == "generation_ordinal" else mutate_lower_hex(value)
    assert derive_generation_identity(replace(evidence_dag_authority, **{field: replacement})) != baseline


class InvalidCase:
    def __init__(self, case_id, authority): self.case_id, self.authority = case_id, authority


@pytest.mark.parametrize("case", [
    InvalidCase("empty_identity", AuthorityTuple("", "b"*40, "c"*40, "d"*40, 1)),
    InvalidCase("uppercase_identity", AuthorityTuple("A"*40, "b"*40, "c"*40, "d"*40, 1)),
    InvalidCase("nonhex_identity", AuthorityTuple("g"*40, "b"*40, "c"*40, "d"*40, 1)),
    InvalidCase("wrong_width_identity", AuthorityTuple("a"*39, "b"*40, "c"*40, "d"*40, 1)),
    InvalidCase("u16_overflow_identity", AuthorityTuple("a"*65536, "b"*40, "c"*40, "d"*40, 1)),
    InvalidCase("ordinal_zero", AuthorityTuple("a"*40, "b"*40, "c"*40, "d"*40, 0)),
    InvalidCase("ordinal_negative", AuthorityTuple("a"*40, "b"*40, "c"*40, "d"*40, -1)),
    InvalidCase("ordinal_string", AuthorityTuple("a"*40, "b"*40, "c"*40, "d"*40, "1")),
    InvalidCase("ordinal_2pow64", AuthorityTuple("a"*40, "b"*40, "c"*40, "d"*40, 2**64)),
    InvalidCase("ordinal_over_u64", AuthorityTuple("a"*40, "b"*40, "c"*40, "d"*40, 2**64+1)),
], ids=lambda c: c.case_id)
def test_p2_invalid_preconditions_fail_before_hash(monkeypatch, case):
    calls = 0
    def forbidden(payload: bytes) -> str:
        nonlocal calls
        calls += 1
        raise AssertionError
    monkeypatch.setattr(authority_mod, "_sha256_generation_identity_payload", forbidden)
    with pytest.raises(EvidenceDagError) as exc:
        derive_generation_identity(case.authority)
    assert exc.value.code is EvidenceFailureCode.GENERATION_IDENTITY_COLLISION
    assert calls == 0


def test_s3_authority_echo_is_non_authoritative(evidence_dag_authority):
    identity = derive_generation_identity(evidence_dag_authority)
    echo = {name: getattr(evidence_dag_authority, name) for name in (
        "base_controller_commit", "applicable_spec_blob", "applicable_plan_blob", "design_record_blob", "generation_ordinal")}
    echo["generation_identity"] = identity
    verify_s3_authority_echo(echo, evidence_dag_authority, identity)
    for key in echo:
        changed = dict(echo)
        changed[key] = "0" * 40 if key != "generation_ordinal" else 2
        with pytest.raises(EvidenceDagError) as exc:
            verify_s3_authority_echo(changed, evidence_dag_authority, identity)
        assert exc.value.code is EvidenceFailureCode.AUTHORITY_ECHO_MISMATCH


def _s4(state="NOT_OBSERVED"):
    value = {key: "fixture" for key in S4_NOT_OBSERVED_KEYS_V1}
    value.update({
        "python_version": "3.14.7", "python_architecture": "arm64",
        "python_formula_lineage": "python@3.14",
        "python_executable_sha256": "87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634",
        "python_lock_path": "requirements/gate0-macos-stage-a.lock",
        "python_lock_sha256": "d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc",
        "python_base_runtime_root_identity": "PYTHON_BASE_RUNTIME_ROOT_V1",
        "python_native_runtime_closure_format": "PYTHON_NATIVE_RUNTIME_CLOSURE_V1",
        "ffmpeg_version": "9.0.1", "ffmpeg_architecture": "arm64",
        "ffmpeg_executable_sha256": "9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1",
        "ffprobe_version": "9.0.1", "ffprobe_architecture": "arm64",
        "ffprobe_executable_sha256": "0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605",
        "ffmpeg_keg_root_identity": "HOMEBREW_FFMPEG_KEG_ROOT_V1",
        "native_execution_architecture": "arm64",
        "optional_tool_seed_registry_v1": [],
        "python_native_closure_baseline_state": state,
    })
    if state == "MEASURED_AND_OWNER_PINNED":
        value["python_native_closure_baseline_sha256"] = "a" * 64
        value["python_native_closure_baseline_member_count"] = 0
    return {"a2r_m1r_echo": value}


def test_s4_not_observed_exact_key_set():
    data = _s4()
    expected_python_root = "/synthetic/python@3.14/3.14.7"
    expected_ffmpeg_root = "/synthetic/ffmpeg/9.0.1"
    data["a2r_m1r_echo"]["python_base_runtime_root"] = expected_python_root
    data["a2r_m1r_echo"]["ffmpeg_keg_root"] = expected_ffmpeg_root
    assert set(validate_s4_echo(data, verifier_python_base_runtime_root=expected_python_root,
                                verifier_ffmpeg_keg_root=expected_ffmpeg_root)) == S4_NOT_OBSERVED_KEYS_V1
    for key, expected in (("python_base_runtime_root", expected_python_root),
                          ("ffmpeg_keg_root", expected_ffmpeg_root)):
        conflict = _s4()
        conflict["a2r_m1r_echo"][key] = expected + "/producer-conflict"
        with pytest.raises(EvidenceDagError):
            validate_s4_echo(conflict, verifier_python_base_runtime_root=expected_python_root,
                             verifier_ffmpeg_keg_root=expected_ffmpeg_root)
    data["a2r_m1r_echo"]["python_native_closure_baseline_sha256"] = ""
    with pytest.raises(EvidenceDagError): validate_s4_echo(data, verifier_python_base_runtime_root=expected_python_root, verifier_ffmpeg_keg_root=expected_ffmpeg_root)
    data = _s4()
    data["a2r_m1r_echo"]["alias"] = "value"
    with pytest.raises(EvidenceDagError): validate_s4_echo(data, verifier_python_base_runtime_root=expected_python_root, verifier_ffmpeg_keg_root=expected_ffmpeg_root)
    with pytest.raises(EvidenceDagError):
        validate_s4_echo(b'{"a2r_m1r_echo":{"x":1,"x":2}}', verifier_python_base_runtime_root=expected_python_root, verifier_ffmpeg_keg_root=expected_ffmpeg_root)


def test_s4_measured_owner_pinned_exact_key_set():
    data = _s4("MEASURED_AND_OWNER_PINNED")
    python_root = "/synthetic/python@3.14/3.14.7"
    ffmpeg_root = "/synthetic/ffmpeg/9.0.1"
    data["a2r_m1r_echo"]["python_base_runtime_root"] = python_root
    data["a2r_m1r_echo"]["ffmpeg_keg_root"] = ffmpeg_root
    assert set(validate_s4_echo(data, verifier_python_base_runtime_root=python_root,
                                verifier_ffmpeg_keg_root=ffmpeg_root)) == S4_MEASURED_AND_OWNER_PINNED_KEYS_V1
    data["a2r_m1r_echo"]["python_native_closure_baseline_member_count"] = True
    with pytest.raises(EvidenceDagError): validate_s4_echo(data, verifier_python_base_runtime_root=python_root, verifier_ffmpeg_keg_root=ffmpeg_root)


def test_applicable_plan_blob_comes_from_fixed_controller_path(monkeypatch):
    seen = []
    def blob(commit, path):
        seen.append((commit, path))
        return {authority_mod.PLAN_PATH: "a"*40, authority_mod.SPEC_PATH: "b"*40,
                authority_mod.DESIGN_RECORD_PATH: "c"*40}[path]
    monkeypatch.setattr(authority_mod, "blob_id_at", blob)
    monkeypatch.setattr(authority_mod, "reachable_committed_generation_identities", lambda commit: ())
    result = authority_mod.derive_authority_tuple("d"*40, "e"*40)
    assert result.applicable_plan_blob == "a"*40
    assert ("d"*40, authority_mod.PLAN_PATH) in seen


def test_generation_ordinal_is_distinct_committed_count_plus_one(monkeypatch):
    monkeypatch.setattr(authority_mod, "blob_id_at", lambda commit, path: "a"*40)
    monkeypatch.setattr(authority_mod, "reachable_committed_generation_identities", lambda commit: ("1"*64, "2"*64, "1"*64))
    result = authority_mod.derive_authority_tuple("a"*40, "b"*40)
    assert result.generation_ordinal == 3


def test_committed_generation_identity_reuse_rejected(monkeypatch):
    base = AuthorityTuple("a"*40, "b"*40, "c"*40, "d"*40, 1)
    identity = derive_generation_identity(base)
    monkeypatch.setattr(authority_mod, "derive_authority_tuple", lambda controller, evaluation: base)
    monkeypatch.setattr(authority_mod, "reachable_committed_generation_identities", lambda commit: (identity,))
    with pytest.raises(EvidenceDagError) as exc:
        authority_mod.derive_generation_authority("a"*40, "e"*40)
    assert exc.value.code is EvidenceFailureCode.GENERATION_IDENTITY_COLLISION
