"""Gate-0 Revision-18 Task-6 snapshot and dependency-closure oracles."""
from __future__ import annotations

import hashlib
import json
import posixpath
import struct
from dataclasses import replace
from pathlib import PurePosixPath

import pytest

from gate0.feasibility.macos_stage_b_evidence_constants import (
    AuthorityTuple,
    CanonicalizationResult,
    CanonicalizationTerminalFamily,
    CensusNamespaceRow,
    DependencyInventoryEntry,
    EvidenceDagError,
    EvidenceFailureCode,
    CensusScopeTag,
    EntryKind,
    NativeManifestRow,
    ProducerSnapshotInputs,
    StableCensusResult,
    VerifierSnapshotInputs,
)
from gate0.feasibility.macos_stage_b_evidence_authority import derive_generation_identity
from gate0.feasibility import macos_stage_b_evidence_snapshot as snapshot_module
from gate0.feasibility.macos_stage_b_evidence_snapshot import (
    derive_frozen_snapshots,
    render_s2_from_s1,
)
from tests.gate0.unit.evidence_dag_fixtures import make_thin_arm64
from gate0.feasibility.macos_stage_b_evidence_runtime import serialize_native_manifest


_FAILURE = EvidenceFailureCode.DEPENDENCY_INVENTORY_DERIVATION_INVALID
_AUTHORITY = AuthorityTuple("a" * 40, "b" * 40, "c" * 40, "d" * 40, 1)
_GENERATION = derive_generation_identity(_AUTHORITY)
_ROOT = f"/private/tmp/vip-gate0/{_GENERATION}/root"
_FIXED_ROLES = (
    "worktree", "worktree_src", "python", "python_runtime", "model",
    "synthetic", "ffmpeg", "ffprobe", "output",
)


def _load_dylib(path: str) -> bytes:
    raw = path.encode("utf-8") + b"\0"
    size = (24 + len(raw) + 7) & ~7
    padding = b"\0" * (size - 24 - len(raw))
    command = struct.pack("<IIIIII", 0xC, size, 24, 0, 0, 0) + raw + padding
    return make_thin_arm64(ncmds=1, commands=command)


def _s4_bytes(*, optional_seeds=(), baseline_sha=None, member_count=None):
    echo = {
        "python_version": "3.14.7",
        "python_architecture": "arm64",
        "python_formula_lineage": "python@3.14",
        "python_executable_sha256": "87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634",
        "python_lock_path": "requirements/gate0-macos-stage-a.lock",
        "python_lock_sha256": "d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc",
        "python_base_runtime_root_identity": "PYTHON_BASE_RUNTIME_ROOT_V1",
        "python_base_runtime_root": "/opt/homebrew/Cellar/python@3.14/3.14.7",
        "python_native_runtime_closure_format": "PYTHON_NATIVE_RUNTIME_CLOSURE_V1",
        "python_native_closure_baseline_state": "MEASURED_AND_OWNER_PINNED",
        "python_native_closure_baseline_sha256": baseline_sha,
        "python_native_closure_baseline_member_count": member_count,
        "ffmpeg_version": "9.0.1",
        "ffmpeg_architecture": "arm64",
        "ffmpeg_executable_sha256": "9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1",
        "ffprobe_version": "9.0.1",
        "ffprobe_architecture": "arm64",
        "ffprobe_executable_sha256": "0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605",
        "ffmpeg_keg_root_identity": "HOMEBREW_FFMPEG_KEG_ROOT_V1",
        "ffmpeg_keg_root": "/opt/homebrew/Cellar/ffmpeg/9.0.1",
        "native_execution_architecture": "arm64",
        "optional_tool_seed_registry_v1": list(optional_seeds),
    }
    return json.dumps({"a2r_m1r_echo": echo}, sort_keys=True, separators=(",", ":")).encode()


def _inputs(*, image_bytes=None, s4_bytes=None):
    python_path = PurePosixPath("/opt/homebrew/Cellar/python@3.14/3.14.7/bin/python3.14")
    child_path = PurePosixPath("/opt/homebrew/Cellar/python@3.14/3.14.7/lib/libchild.dylib")
    if image_bytes is None:
        image_bytes = _load_dylib(str(child_path))
    child_bytes = make_thin_arm64(ncmds=0, commands=b"")
    native_images = ((python_path, image_bytes), (child_path, child_bytes))
    native_rows = (
        NativeManifestRow(CensusScopeTag.BASE_RUNTIME, b"bin/python3.14", hashlib.sha256(image_bytes).hexdigest()),
        NativeManifestRow(CensusScopeTag.BASE_RUNTIME, b"lib/libchild.dylib", hashlib.sha256(child_bytes).hexdigest()),
    )
    census_blank = StableCensusResult((), (), native_images, native_rows, b"", "", len(native_rows))
    manifest = serialize_native_manifest(census_blank)
    census = replace(census_blank, native_manifest_bytes=manifest, native_manifest_sha256=hashlib.sha256(manifest).hexdigest())
    roles = tuple((f"roots.{name}", f"{_ROOT}/roots/{name.replace('_', '-')}")
                  for name in _FIXED_ROLES)
    roles += (
        ("python_base_runtime_root", "/opt/homebrew/Cellar/python@3.14/3.14.7"),
        ("python_run_scoped_venv_root", f"/private/tmp/vip-gate0/{_GENERATION}/runtime/python-venv"),
        ("ffmpeg_keg_root", "/opt/homebrew/Cellar/ffmpeg/9.0.1"),
        ("seed.python", "/opt/homebrew/Cellar/python@3.14/3.14.7/bin/python3.14"),
        ("seed.ffmpeg", "/opt/homebrew/Cellar/ffmpeg/9.0.1/bin/ffmpeg"),
        ("seed.ffprobe", "/opt/homebrew/Cellar/ffmpeg/9.0.1/bin/ffprobe"),
        ("unreachable.cellar_candidate", "/opt/homebrew/Cellar/unreached/1.0/lib/libcandidate.dylib"),
    )
    verifier = VerifierSnapshotInputs(
        _AUTHORITY,
        _GENERATION,
        roles,
        census,
        _load_dylib(str(python_path)),
        _load_dylib(str(python_path)),
    )
    producer = ProducerSnapshotInputs(
        argv=("gate0", "run"),
        declared_output_root=f"{_ROOT}/roots/output",
        output_root_provenance_token="VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1",
        execution_mode="STAGE_A_AND_STAGE_B",
        target_safety_validation_ref="SYNTHETIC_ACCEPTED_TARGET_SAFETY_REF",
        s4_bytes=_s4_bytes(baseline_sha=census.native_manifest_sha256, member_count=census.native_member_count) if s4_bytes is None else s4_bytes,
    )
    return verifier, producer


@pytest.fixture
def no_host_observation(monkeypatch):
    monkeypatch.setattr(snapshot_module, "_canonical_host_path", lambda path: str(path))
    monkeypatch.setattr(snapshot_module, "_read_host_native_image", lambda path: pytest.fail(f"unexpected host read: {path}"))
    python_seed = _load_dylib("/opt/homebrew/Cellar/python@3.14/3.14.7/lib/libchild.dylib")
    tool_seed = _load_dylib("/opt/homebrew/Cellar/python@3.14/3.14.7/bin/python3.14")
    monkeypatch.setattr(snapshot_module, "_FFMPEG_SEED_SHA256", hashlib.sha256(tool_seed).hexdigest())
    monkeypatch.setattr(snapshot_module, "_FFPROBE_SEED_SHA256", hashlib.sha256(tool_seed).hexdigest())
    monkeypatch.setattr(snapshot_module, "_PYTHON_SEED_SHA256", hashlib.sha256(python_seed).hexdigest())


@pytest.fixture
def evidence_dag_snapshot(no_host_observation, monkeypatch):
    inputs = _inputs()
    census = inputs[0].stable_census
    monkeypatch.setattr(snapshot_module, "_OWNER_PINNED_NATIVE_PROFILE_V1",
                        (census.native_manifest_sha256, census.native_member_count), raising=False)
    return inputs


def test_producer_dependency_lists_do_not_define_s1(evidence_dag_snapshot):
    verifier, producer = evidence_dag_snapshot
    baseline = derive_frozen_snapshots(verifier, producer)
    hostile = replace(
        producer,
        argv=("--tool-dependency=/attacker/tool", "--python-dependency=/attacker/python"),
    )
    changed = derive_frozen_snapshots(verifier, hostile)
    assert b"/attacker/tool" not in changed.s1.data
    assert b"/attacker/python" not in changed.s1.data
    assert changed.s1.data == baseline.s1.data


def test_census_a_first_bytes_drive_parse_digest_materialization(evidence_dag_snapshot, monkeypatch):
    verifier, producer = evidence_dag_snapshot
    parsed = []
    original_parse = snapshot_module.MACHO_NATIVE_CONTAINER_PARSE_V1
    def observe_parse(image):
        parsed.append(image)
        return original_parse(image)
    monkeypatch.setattr(snapshot_module, "MACHO_NATIVE_CONTAINER_PARSE_V1", observe_parse)
    result = derive_frozen_snapshots(verifier, producer)
    source_path, first_image = verifier.stable_census.census_a_native_images[0]
    identity = f"{source_path}\n{hashlib.sha256(first_image).hexdigest()}"
    matches = tuple(x for x in result.dependency_inventory if x.canonical_source_identity == identity)
    assert len(matches) == 1
    assert matches[0].immutable_bytes is first_image
    assert any(image is first_image for image in parsed)
    with pytest.raises(EvidenceDagError):
        derive_frozen_snapshots(replace(verifier, stable_census=None), producer)
    with pytest.raises(EvidenceDagError):
        derive_frozen_snapshots(replace(verifier, authority=None), producer)
    with pytest.raises(EvidenceDagError):
        derive_frozen_snapshots(
            replace(verifier, authority=replace(verifier.authority, base_controller_commit="invalid")),
            producer,
        )
    with pytest.raises(EvidenceDagError):
        derive_frozen_snapshots(
            replace(verifier, authority=replace(verifier.authority, design_record_blob="invalid")),
            producer,
        )
    with pytest.raises(EvidenceDagError):
        derive_frozen_snapshots(replace(verifier, generation_identity="f" * 64), producer)
    with pytest.raises(EvidenceDagError):
        derive_frozen_snapshots(
            replace(verifier, stable_census=replace(verifier.stable_census, native_manifest_rows=None)),
            producer,
        )
    with pytest.raises(EvidenceDagError):
        derive_frozen_snapshots(
            replace(verifier, stable_census=replace(verifier.stable_census, namespace_b=(None,))),
            producer,
        )
    malformed_row = CensusNamespaceRow(
        CensusScopeTag.BASE_RUNTIME,
        b"link",
        EntryKind.SYMLINK,
        b"target",
        CanonicalizationResult(CanonicalizationTerminalFamily.CANONICALIZATION_FAILURE, None, None, 33),
        None,
    )
    with pytest.raises(EvidenceDagError):
        derive_frozen_snapshots(
            replace(verifier, stable_census=replace(
                verifier.stable_census, namespace_a=(malformed_row,), namespace_b=(malformed_row,))),
            producer,
        )


def test_context_sensitive_fixed_point_keeps_originating_context(evidence_dag_snapshot, monkeypatch):
    verifier, producer = evidence_dag_snapshot
    parsed_images = []
    original_parse = snapshot_module.MACHO_NATIVE_CONTAINER_PARSE_V1
    origins = []
    original_resolve = snapshot_module._resolve_install_name
    def observe_parse(image):
        parsed_images.append(image)
        return original_parse(image)
    def observe_resolve(name, loader, executable, rpaths):
        if loader == str(verifier.stable_census.census_a_native_images[0][0]):
            origins.append(executable)
        return original_resolve(name, loader, executable, rpaths)
    monkeypatch.setattr(snapshot_module, "MACHO_NATIVE_CONTAINER_PARSE_V1", observe_parse)
    monkeypatch.setattr(snapshot_module, "_resolve_install_name", observe_resolve)
    first = derive_frozen_snapshots(verifier, producer)
    reversed_roles = replace(verifier, canonical_roles=tuple(reversed(verifier.canonical_roles)))
    second = derive_frozen_snapshots(reversed_roles, producer)
    assert first.dependency_inventory == second.dependency_inventory
    assert first.s1.data == second.s1.data
    shared = verifier.stable_census.census_a_native_images[0][1]
    assert parsed_images.count(shared) == 6
    assert origins.count("/opt/homebrew/Cellar/ffmpeg/9.0.1/bin/ffmpeg") == 2
    assert origins.count("/opt/homebrew/Cellar/ffmpeg/9.0.1/bin/ffprobe") == 2
    assert origins.count("/opt/homebrew/Cellar/python@3.14/3.14.7/bin/python3.14") == 2
    child_path = "/opt/homebrew/Cellar/python@3.14/3.14.7/lib/libchild.dylib"
    assert sum(x.canonical_source_identity.startswith(child_path + "\n") for x in first.dependency_inventory) == 1
    monkeypatch.setattr(snapshot_module, "_canonical_host_path", lambda path: posixpath.normpath(str(path)))
    relative = snapshot_module._resolve_install_name(
        b"@loader_path/../lib/libchild.dylib",
        "/opt/homebrew/Cellar/ffmpeg/9.0.1/bin/ffmpeg",
        "/opt/homebrew/Cellar/ffmpeg/9.0.1/bin/ffmpeg",
        (),
    )
    assert relative == ("/opt/homebrew/Cellar/ffmpeg/9.0.1/lib/libchild.dylib",)


def test_optional_seed_registry_is_empty(evidence_dag_snapshot, monkeypatch):
    verifier, producer = evidence_dag_snapshot
    # Census membership grants Python profile authority, but a disconnected
    # native image is not in the dependency closure without a lawful edge.
    disconnected_path = PurePosixPath("/opt/homebrew/Cellar/python@3.14/3.14.7/lib/libdisconnected.dylib")
    disconnected_bytes = make_thin_arm64(ncmds=0, commands=b"")
    census = verifier.stable_census
    rows = census.native_manifest_rows + (
        NativeManifestRow(CensusScopeTag.BASE_RUNTIME, b"lib/libdisconnected.dylib", hashlib.sha256(disconnected_bytes).hexdigest()),
    )
    images = census.census_a_native_images + ((disconnected_path, disconnected_bytes),)
    candidate_census = replace(census, census_a_native_images=images, native_manifest_rows=rows,
                               native_member_count=len(rows), native_manifest_bytes=b"", native_manifest_sha256="")
    manifest = serialize_native_manifest(candidate_census)
    candidate_census = replace(candidate_census, native_manifest_bytes=manifest,
                                native_manifest_sha256=hashlib.sha256(manifest).hexdigest())
    candidate_verifier = replace(verifier, stable_census=candidate_census)
    monkeypatch.setattr(snapshot_module, "_OWNER_PINNED_NATIVE_PROFILE_V1",
                        (candidate_census.native_manifest_sha256, candidate_census.native_member_count), raising=False)
    candidate_producer = replace(producer, s4_bytes=_s4_bytes(
        baseline_sha=candidate_census.native_manifest_sha256,
        member_count=candidate_census.native_member_count,
    ))
    disconnected = derive_frozen_snapshots(candidate_verifier, candidate_producer)
    assert not any(item.canonical_source_identity.startswith(str(disconnected_path) + "\n")
                   for item in disconnected.dependency_inventory)
    monkeypatch.setattr(snapshot_module, "_OWNER_PINNED_NATIVE_PROFILE_V1",
                        (census.native_manifest_sha256, census.native_member_count), raising=False)
    result = derive_frozen_snapshots(verifier, producer)
    assert all(x.family in ("PYTHON", "TOOL") for x in result.dependency_inventory)
    assert len(tuple(x for x in result.dependency_inventory if x.family == "PYTHON")) == 2
    assert not any(x.canonical_source_identity.startswith(verifier.canonical_roles[-1][1] + "\n")
                   for x in result.dependency_inventory)
    assert json.loads(result.s4.data)["a2r_m1r_echo"]["optional_tool_seed_registry_v1"] == []
    invalid = replace(producer, s4_bytes=_s4_bytes(
        optional_seeds=("/synthetic/optional",),
        baseline_sha=verifier.stable_census.native_manifest_sha256,
        member_count=verifier.stable_census.native_member_count,
    ))
    with pytest.raises(EvidenceDagError) as exc:
        derive_frozen_snapshots(verifier, invalid)
    assert exc.value.code is _FAILURE
    # A producer echo matching its own Census-A cannot authorize a profile while
    # the independently owner-pinned baseline remains NOT_OBSERVED.
    monkeypatch.setattr(snapshot_module, "_OWNER_PINNED_NATIVE_PROFILE_V1", None, raising=False)
    with pytest.raises(EvidenceDagError):
        derive_frozen_snapshots(verifier, producer)


def test_p24_envelope_reference_acceptance(evidence_dag_snapshot):
    verifier, producer = evidence_dag_snapshot
    result = derive_frozen_snapshots(verifier, producer)
    s3 = json.loads(result.s3.data)
    assert s3["execution_mode"] == producer.execution_mode
    assert s3["target_safety_validation_ref"] == producer.target_safety_validation_ref
    invalid_mode = replace(producer, execution_mode="UNKNOWN_MODE")
    with pytest.raises(EvidenceDagError) as exc:
        derive_frozen_snapshots(verifier, invalid_mode)
    assert exc.value.code is EvidenceFailureCode.ENVELOPE_REFERENCE_NOT_ACCEPTED


def test_target_safety_predicate_is_not_resurrected(evidence_dag_snapshot):
    verifier, producer = evidence_dag_snapshot
    result = derive_frozen_snapshots(verifier, producer)
    s3 = json.loads(result.s3.data)
    assert "target_safety_validation_ref" in s3
    assert "target_safety_passed" not in s3
    assert "target_safety_result" not in s3
    assert "target_safety" not in s3
