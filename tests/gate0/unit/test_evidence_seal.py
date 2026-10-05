"""Successor N4B seal claim and explicit-handoff regressions."""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import multiprocessing
import os
import inspect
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
    N4BPublicationRefusedError,
)
from gate0.feasibility.macos_stage_b_evidence_authority import derive_generation_identity
from gate0.feasibility import macos_stage_b_evidence_anchor as anchor_mod
from gate0.feasibility import macos_stage_b_evidence_constants as constants_mod
from gate0.feasibility import macos_stage_b_evidence_git as git_mod
from gate0.feasibility import macos_stage_b_evidence_snapshot as snapshot_mod
from gate0.feasibility import macos_stage_b_evidence_projection as projection_mod
from gate0.feasibility import macos_stage_b_evidence_boundary as boundary_mod
from tests.gate0.unit.evidence_dag_fixtures import write_capture_bundle
from tests.gate0.unit.evidence_dag_interface_manifest import INTERFACE_MANIFEST


_EXPECTED_S9_PROJECTION_MEMBERS = (
    ("S9/executable-code-region.bin", "executable_code_region_bytes"),
    ("S9/Info.plist", "info_plist_bytes"),
    ("S9/CodeResources", "code_resources_bytes"),
    ("S9/superblob-index.bin", "superblob_index_bytes"),
    ("S9/CodeDirectory", "code_directory_bytes"),
    ("S9/Entitlements.blob", "entitlements_blob_bytes"),
    ("S9/DER-Entitlements.blob", "der_entitlements_blob_bytes"),
    ("S9/identity.json", "canonical_identity_json_bytes"),
)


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

    monkeypatch.setattr(projection_mod, "project_signed_image", forbidden_constructor)
    monkeypatch.setattr(boundary_mod, "_consume_n4a_primitive", forbidden_constructor)
    tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    primitive_constructors = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call) and (
            (isinstance(node.func, ast.Name) and node.func.id == "N4ABoundaryPrimitive")
            or (isinstance(node.func, ast.Attribute) and node.func.attr == "N4ABoundaryPrimitive")
        )
    ]
    assert primitive_constructors == []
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


def test_old_frozen_seal_signature_cannot_accept_new_handoff_contract(n4b_case):
    module = _seal_module()
    # Successor spec §5 fixes the parameter names independently of runtime code.
    assert tuple(inspect.signature(module.seal_n4b).parameters) == ("s7", "handoff")
    with pytest.raises(N4BPublicationRefusedError):
        module.seal_n4b(n4b_case["s7"], n4b_case["capability"])

    result = module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    assert result.parent_s7_commit_sha == n4b_case["s7"].commit_sha
    with pytest.raises(N4BPublicationRefusedError):
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])


def test_seal_member_paths_match_independent_literal_set(n4b_case):
    expected_paths = {
        "S9/executable-code-region.bin",
        "S9/Info.plist",
        "S9/CodeResources",
        "S9/superblob-index.bin",
        "S9/CodeDirectory",
        "S9/Entitlements.blob",
        "S9/DER-Entitlements.blob",
        "S9/identity.json",
    }
    before = _tree_entries(n4b_case["s7"].commit_sha, n4b_case["root"])
    result = _seal_module().seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    after = _tree_entries(result.commit_sha, n4b_case["root"])

    assert set(after) - set(before) == expected_paths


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


def _tree_entries(commit_sha, root):
    raw = git_mod._run_git(("ls-tree", "-rz", "--full-tree", commit_sha), root).stdout
    entries = {}
    for row in raw.split(b"\0"):
        if not row:
            continue
        metadata, path = row.split(b"\t", 1)
        mode, kind, oid = metadata.split(b" ", 2)
        entries[path.decode("utf-8", "strict")] = (
            mode.decode("ascii"), kind.decode("ascii"), oid.decode("ascii"),
        )
    return entries


def _repository_object_ids(root):
    result = subprocess.run(
        ("git", "cat-file", "--batch-all-objects", "--batch-check=%(objectname)"),
        cwd=root, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    return frozenset(result.stdout.decode("ascii", "strict").splitlines())


def _publication_lock_process(repo, attempted, acquired, release):
    module = _seal_module()
    attempted.set()
    with module._publication_lock(Path(repo)):
        acquired.set()
        release.wait(10)


def _install_tree_drift(module, n4b_case, monkeypatch, drift, *, commit_calls=None):
    original = module._git_input
    commit_calls = [] if commit_calls is None else commit_calls

    def injected(
        argv, cwd, input_bytes, *, index_file=None,
        object_directory=None, alternate_object_directory=None,
    ):
        if "commit-tree" in argv:
            commit_calls.append(argv)
            if drift == "wrong-parent":
                parent_index = argv.index("-p") + 1
                argv = (*argv[:parent_index], n4b_case["base"], *argv[parent_index + 1:])
        if argv == ("write-tree",) and drift in {"extra-path", "inherited-entry"}:
            if drift == "extra-path":
                blob = original(
                    ("hash-object", "-w", "--stdin"), cwd, b"unexpected",
                    object_directory=object_directory,
                    alternate_object_directory=alternate_object_directory,
                )
                path = "S9/unexpected.bin"
            else:
                blob = original(
                    ("hash-object", "-w", "--stdin"), cwd, b"changed S1",
                    object_directory=object_directory,
                    alternate_object_directory=alternate_object_directory,
                )
                path = "S1.json"
            oid = blob.decode("ascii", "strict").strip()
            update = ("update-index", "--add", "--cacheinfo", "100644", oid, path)
            if drift == "inherited-entry":
                update = ("update-index", "--cacheinfo", "100644", oid, path)
            original(
                update, cwd, b"", index_file=index_file,
                object_directory=object_directory,
                alternate_object_directory=alternate_object_directory,
            )
        if argv and argv[0] == "hash-object" and drift in {"projection-bytes", "identity-self-reference"}:
            projection = n4b_case["handoff"].projection
            target = (projection.info_plist_bytes if drift == "projection-bytes"
                      else projection.canonical_identity_json_bytes)
            if input_bytes == target:
                input_bytes = b"tampered committed bytes"
        return original(
            argv, cwd, input_bytes, index_file=index_file,
            object_directory=object_directory,
            alternate_object_directory=alternate_object_directory,
        )

    monkeypatch.setattr(module, "_git_input", injected)
    return commit_calls


def test_b_parent_is_exact_s7(n4b_case, monkeypatch):
    module = _seal_module()
    _install_tree_drift(module, n4b_case, monkeypatch, "wrong-parent")
    with pytest.raises(EvidenceDagError) as captured:
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    assert type(captured.value).__name__ == "N4BPublicationRefusedError"
    assert captured.value.outcome is constants_mod.N4BPublicationOutcome.REFUSED


def test_b_adds_exact_eight_fixed_projection_paths(n4b_case, monkeypatch):
    module = _seal_module()
    _install_tree_drift(module, n4b_case, monkeypatch, "extra-path")
    with pytest.raises(EvidenceDagError) as captured:
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    assert type(captured.value).__name__ == "N4BPublicationRefusedError"
    assert captured.value.outcome is constants_mod.N4BPublicationOutcome.REFUSED


def test_inherited_s7_entries_are_unchanged(n4b_case, monkeypatch):
    module = _seal_module()
    _install_tree_drift(module, n4b_case, monkeypatch, "inherited-entry")
    with pytest.raises(EvidenceDagError):
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])


def test_committed_blobs_match_handoff_projection_bytes(n4b_case, monkeypatch):
    module = _seal_module()
    _install_tree_drift(module, n4b_case, monkeypatch, "projection-bytes")
    with pytest.raises(EvidenceDagError):
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])


def test_b_contains_no_commit_tree_or_post_b_self_reference(n4b_case):
    module = _seal_module()
    result = module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    identity = git_mod.read_blob_at(result.commit_sha, "S9/identity.json")
    document = json.loads(identity.decode("utf-8", "strict"))
    validated = projection_mod._validate_canonical_identity_document(document)
    assert projection_mod._serialize_canonical_identity_json(validated) == identity
    assert result.commit_sha.encode("ascii") not in identity
    assert result.tree_sha.encode("ascii") not in identity
    assert n4b_case["s7"].commit_sha.encode("ascii") not in identity


def test_n4b_rejects_identity_blob_with_post_b_self_reference(n4b_case, monkeypatch):
    module = _seal_module()
    _install_tree_drift(module, n4b_case, monkeypatch, "identity-self-reference")
    with pytest.raises(EvidenceDagError):
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])


def test_refused_seal_leaves_no_partial_b(n4b_case, monkeypatch):
    module = _seal_module()
    commit_calls = _install_tree_drift(
        module, n4b_case, monkeypatch, "extra-path", commit_calls=[],
    )
    with pytest.raises(EvidenceDagError):
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    assert commit_calls == []


def test_refused_seal_leaves_real_object_database_unchanged(n4b_case, monkeypatch):
    module = _seal_module()
    _install_tree_drift(module, n4b_case, monkeypatch, "extra-path")
    objects_before = _repository_object_ids(n4b_case["root"])
    with pytest.raises(EvidenceDagError):
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    objects_after = _repository_object_ids(n4b_case["root"])
    assert objects_after == objects_before, (
        f"real repository object set changed; before={sorted(objects_before)!r}; "
        f"after={sorted(objects_after)!r}; "
        f"new={sorted(objects_after - objects_before)!r}; "
        f"missing={sorted(objects_before - objects_after)!r}"
    )


def test_failed_object_index_publication_leaves_real_object_database_unchanged(
    n4b_case, monkeypatch,
):
    module = _seal_module()
    objects_before = _repository_object_ids(n4b_case["root"])
    original_link = module.os.link
    original_unlink = module.Path.unlink
    link_calls = []

    def fail_pack_link(source, destination, *args, **kwargs):
        link_calls.append((source, destination))
        if Path(destination).suffix == ".pack":
            raise OSError("synthetic final pack-link failure")
        return original_link(source, destination, *args, **kwargs)

    def fail_orphan_index_cleanup(path, *args, **kwargs):
        if path.suffix == ".idx" and path.name.startswith("pack-"):
            raise OSError("synthetic orphan-index cleanup failure")
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr(module.os, "link", fail_pack_link)
    monkeypatch.setattr(module.Path, "unlink", fail_orphan_index_cleanup)
    with pytest.raises(EvidenceDagError) as captured:
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    objects_after = _repository_object_ids(n4b_case["root"])
    assert len(link_calls) == 2, (
        "seal did not refuse the injected final pack-publication failure; "
        f"link_calls={len(link_calls)}; before={sorted(objects_before)!r}; "
        f"after={sorted(objects_after)!r}; "
        f"new={sorted(objects_after - objects_before)!r}"
    )
    assert objects_after == objects_before
    assert [Path(destination).suffix for _source, destination in link_calls] == [
        ".idx", ".pack",
    ]
    assert captured.value.outcome is constants_mod.N4BPublicationOutcome.REFUSED
    assert "residue" in captured.value.reason
    assert Path(link_calls[0][1]).exists()
    assert not Path(link_calls[-1][1]).exists()


def test_competing_pack_visibility_after_link_error_is_reread_before_success(
    n4b_case, monkeypatch,
):
    module = _seal_module()
    root = n4b_case["root"]
    objects_before = _repository_object_ids(root)
    original_link = module.os.link
    original_git_input = module._git_input
    original_unlink = module.Path.unlink
    competitor_finished = threading.Event()
    competitor_errors = []
    pack_visible = False
    real_odb_reads = []
    final_unlinks = []

    def competing_pack_link(source, destination):
        try:
            original_link(source, destination)
        except Exception as exc:
            competitor_errors.append(exc)
        finally:
            competitor_finished.set()

    def fail_after_competitor_makes_pack_visible(source, destination, *args, **kwargs):
        nonlocal pack_visible
        if Path(destination).suffix == ".pack":
            competitor = threading.Thread(
                target=competing_pack_link, args=(source, destination), daemon=True,
            )
            competitor.start()
            assert competitor_finished.wait(5)
            competitor.join(5)
            assert not competitor_errors, competitor_errors
            pack_visible = True
            raise OSError("synthetic losing pack-link race")
        return original_link(source, destination, *args, **kwargs)

    def observe_real_odb_reads(
        argv, cwd, input_bytes, *, index_file=None,
        object_directory=None, alternate_object_directory=None,
    ):
        if pack_visible and object_directory is None and alternate_object_directory is None:
            real_odb_reads.append(argv)
        return original_git_input(
            argv, cwd, input_bytes, index_file=index_file,
            object_directory=object_directory,
            alternate_object_directory=alternate_object_directory,
        )

    def record_final_unlink(path, *args, **kwargs):
        if Path(path).suffix in {".pack", ".idx"}:
            final_unlinks.append(Path(path))
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr(module.os, "link", fail_after_competitor_makes_pack_visible)
    monkeypatch.setattr(module, "_git_input", observe_real_odb_reads)
    monkeypatch.setattr(module.Path, "unlink", record_final_unlink)
    result = module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])

    assert result.outcome is constants_mod.N4BPublicationOutcome.SUCCESS
    assert pack_visible and competitor_finished.is_set()
    assert real_odb_reads and ("cat-file", "-t", result.commit_sha) in real_odb_reads
    assert _repository_object_ids(root) - objects_before
    assert not final_unlinks
    assert git_mod.commit_parent(result.commit_sha) == n4b_case["s7"].commit_sha


def test_index_directory_sync_failure_refuses_before_pack_visibility(n4b_case, monkeypatch):
    module = _seal_module()
    objects_before = _repository_object_ids(n4b_case["root"])
    syncs = []

    def fail_index_sync(path):
        syncs.append(Path(path))
        raise OSError("synthetic index directory sync failure")

    monkeypatch.setattr(module, "_fsync_directory", fail_index_sync, raising=False)
    with pytest.raises(EvidenceDagError) as captured:
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    assert captured.value.outcome is constants_mod.N4BPublicationOutcome.REFUSED
    assert syncs and all(path.name == "pack" for path in syncs)
    assert _repository_object_ids(n4b_case["root"]) == objects_before
    assert not list((n4b_case["root"] / ".git" / "objects" / "pack").glob("pack-*.pack"))


def test_pack_directory_sync_failure_is_indeterminate_without_rollback(n4b_case, monkeypatch):
    module = _seal_module()
    original_unlink = module.Path.unlink
    sync_count = 0
    final_unlinks = []

    def fail_second_sync(path):
        nonlocal sync_count
        sync_count += 1
        if sync_count == 2:
            raise OSError("synthetic post-pack directory sync failure")

    def record_final_unlink(path, *args, **kwargs):
        if Path(path).suffix in {".pack", ".idx"}:
            final_unlinks.append(Path(path))
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr(module, "_fsync_directory", fail_second_sync, raising=False)
    monkeypatch.setattr(module.Path, "unlink", record_final_unlink)
    with pytest.raises(EvidenceDagError) as captured:
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    error = captured.value
    assert type(error).__name__ == "N4BPublicationIndeterminateError"
    assert error.outcome is constants_mod.N4BPublicationOutcome.PUBLICATION_INDETERMINATE
    assert error.failed_check == "pack_directory_sync"
    assert sync_count == 2
    assert not final_unlinks
    pack_path = n4b_case["root"] / ".git" / "objects" / "pack" / f"pack-{error.pack_sha}.pack"
    assert pack_path.exists()


def test_publication_lock_serializes_processes_and_keeps_stable_file(n4b_case):
    module = _seal_module()
    assert hasattr(module, "_publication_lock"), "same-repository publisher lock is missing"
    context = multiprocessing.get_context("spawn")
    attempted_first, attempted_second = context.Event(), context.Event()
    acquired_first, acquired_second = context.Event(), context.Event()
    release_first, release_second = context.Event(), context.Event()
    first = context.Process(
        target=_publication_lock_process,
        args=(str(n4b_case["root"]), attempted_first, acquired_first, release_first),
    )
    second = context.Process(
        target=_publication_lock_process,
        args=(str(n4b_case["root"]), attempted_second, acquired_second, release_second),
    )
    first.start()
    try:
        assert attempted_first.wait(5) and acquired_first.wait(5)
        second.start()
        assert attempted_second.wait(5)
        assert not acquired_second.wait(0.2)
    finally:
        release_first.set()
    try:
        assert acquired_second.wait(5)
    finally:
        release_second.set()
        first.join(5)
        second.join(5)
    assert first.exitcode == 0 and second.exitcode == 0
    lock_files = list((n4b_case["root"] / ".git").glob("*n4b*lock*"))
    assert len(lock_files) == 1 and lock_files[0].is_file()


def test_concurrent_git_readers_see_absence_then_complete_pack(n4b_case, monkeypatch):
    module = _seal_module()
    root = n4b_case["root"]
    objects_before = _repository_object_ids(root)
    original_link = module.os.link
    original_sync = module._fsync_directory
    index_visible = threading.Event()
    allow_pack = threading.Event()
    pack_visible = threading.Event()
    reader_stop = threading.Event()
    reader_errors = []
    reader_observations = []
    events = []

    def observe_link(source, destination, *args, **kwargs):
        suffix = Path(destination).suffix
        result = original_link(source, destination, *args, **kwargs)
        if suffix in {".idx", ".pack"}:
            events.append(f"link:{suffix}")
        if suffix == ".idx":
            index_visible.set()
            if not allow_pack.wait(10):
                raise AssertionError("test did not release the final pack link")
        elif suffix == ".pack":
            pack_visible.set()
        return result

    def observe_sync(path):
        events.append("fsync:pack-directory")
        return original_sync(path)

    def ordinary_reader():
        while not reader_stop.is_set():
            observed = _repository_object_ids(root)
            new_objects = observed - objects_before
            reader_observations.append(new_objects)
            if new_objects:
                pack_dir = root / ".git" / "objects" / "pack"
                indexes = list(pack_dir.glob("pack-*.idx"))
                try:
                    indexed = set()
                    for index_path in indexes:
                        shown = subprocess.run(
                            ("git", "show-index"), cwd=root, input=index_path.read_bytes(),
                            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        ).stdout.decode("ascii", "strict").splitlines()
                        indexed.update(row.split()[1] for row in shown if row.split())
                    if new_objects != indexed:
                        reader_errors.append(("partial-set", new_objects, indexed))
                    checked = subprocess.run(
                        ("git", "cat-file", "--batch-check"), cwd=root,
                        input=("".join(f"{oid}\n" for oid in sorted(indexed))).encode("ascii"),
                        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    ).stdout.decode("ascii", "strict").splitlines()
                    if len(checked) != len(indexed) or any(" missing" in line for line in checked):
                        reader_errors.append(("unreadable-indexed-object", checked, indexed))
                except Exception as exc:  # surfaced as a test assertion below
                    reader_errors.append((type(exc).__name__, str(exc)))
                if pack_visible.is_set():
                    return

    monkeypatch.setattr(module.os, "link", observe_link)
    monkeypatch.setattr(module, "_fsync_directory", observe_sync)
    reader = threading.Thread(target=ordinary_reader, daemon=True)
    reader.start()
    outcome = []
    failures = []

    def publish():
        try:
            outcome.append(module.seal_n4b(n4b_case["s7"], n4b_case["handoff"]))
        except Exception as exc:
            failures.append(exc)

    publisher = threading.Thread(target=publish, daemon=True)
    publisher.start()
    try:
        assert index_visible.wait(10)
        # The index alone is not a visibility boundary for ordinary Git readers.
        assert _repository_object_ids(root) == objects_before
        assert all(not observed for observed in reader_observations)
    finally:
        allow_pack.set()
    publisher.join(15)
    reader.join(15)
    reader_stop.set()
    assert not publisher.is_alive()
    assert not reader.is_alive()
    assert not failures, failures
    assert len(outcome) == 1
    assert pack_visible.is_set()
    assert reader_observations
    assert all(not observed or observed == reader_observations[-1] for observed in reader_observations)
    assert reader_observations[-1], "reader never observed the complete candidate pack"
    assert not reader_errors, reader_errors
    assert events == [
        "link:.idx", "fsync:pack-directory", "link:.pack", "fsync:pack-directory",
    ]


def test_production_path_oracle_is_independent_of_member_field_table(n4b_case, monkeypatch):
    module = _seal_module()
    original_fields = module._MEMBER_FIELDS
    monkeypatch.setattr(module, "_MEMBER_FIELDS", (
        ("unexpected.bin", original_fields[0][1]), *original_fields[1:],
    ))
    objects_before = _repository_object_ids(n4b_case["root"])
    with pytest.raises(EvidenceDagError) as captured:
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    assert type(captured.value).__name__ == "N4BPublicationRefusedError"
    assert captured.value.outcome is constants_mod.N4BPublicationOutcome.REFUSED
    assert _repository_object_ids(n4b_case["root"]) == objects_before
    assert not list((n4b_case["root"] / ".git" / "objects" / "pack").glob("pack-*.pack"))


def test_postpublication_real_odb_read_failure_is_indeterminate_and_never_cleaned(
    n4b_case, monkeypatch,
):
    module = _seal_module()
    original_link = module.os.link
    original_git_input = module._git_input
    original_unlink = module.Path.unlink
    pack_visible = False
    real_reads = []
    final_unlinks = []
    candidate_commit = None

    def observe_pack_link(source, destination, *args, **kwargs):
        nonlocal pack_visible
        result = original_link(source, destination, *args, **kwargs)
        if Path(destination).suffix == ".pack":
            pack_visible = True
        return result

    def fail_first_real_odb_read(
        argv, cwd, input_bytes, *, index_file=None,
        object_directory=None, alternate_object_directory=None,
    ):
        nonlocal candidate_commit
        if pack_visible and object_directory is None and alternate_object_directory is None:
            real_reads.append((argv, object_directory, alternate_object_directory))
            if argv and argv[0] == "cat-file" and len(argv) >= 3 and argv[1] == "-t":
                candidate_commit = argv[2]
                raise OSError("synthetic real ODB read failure")
        return original_git_input(
            argv, cwd, input_bytes, index_file=index_file,
            object_directory=object_directory,
            alternate_object_directory=alternate_object_directory,
        )

    def record_final_unlink(path, *args, **kwargs):
        if pack_visible and Path(path).suffix in {".pack", ".idx"}:
            final_unlinks.append(Path(path))
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr(module.os, "link", observe_pack_link)
    monkeypatch.setattr(module, "_git_input", fail_first_real_odb_read)
    monkeypatch.setattr(module.Path, "unlink", record_final_unlink)

    with pytest.raises(EvidenceDagError) as captured:
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])

    error = captured.value
    assert type(error).__name__ == "N4BPublicationIndeterminateError"
    assert error.outcome is constants_mod.N4BPublicationOutcome.PUBLICATION_INDETERMINATE
    assert candidate_commit is not None
    assert getattr(error, "candidate_commit_sha", None) == candidate_commit
    assert len(getattr(error, "candidate_tree_sha", "")) == 40
    assert len(getattr(error, "pack_sha", "")) == 40
    assert getattr(error, "failed_check", None) == "real_odb_commit_type"
    with pytest.raises(AttributeError):
        error.pack_sha = "0" * 40
    assert not hasattr(error, "cleanup")
    assert real_reads and all(
        object_directory is None and alternate_object_directory is None
        for _argv, object_directory, alternate_object_directory in real_reads
    )
    assert not final_unlinks
    assert list((n4b_case["root"] / ".git" / "objects" / "pack").glob(
        f"pack-{error.pack_sha}.pack",
    ))
    assert not any(
        error.candidate_commit_sha in line
        for line in subprocess.run(
            ("git", "for-each-ref", "--format=%(objectname)"),
            cwd=n4b_case["root"], check=True, stdout=subprocess.PIPE,
        ).stdout.decode("ascii").splitlines()
    )


def test_normal_b_tree_reads_back_exact_git_objects(n4b_case):
    module = _seal_module()
    result = module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    assert result.outcome is constants_mod.N4BPublicationOutcome.SUCCESS
    parent = git_mod.commit_parent(result.commit_sha)
    assert parent == n4b_case["s7"].commit_sha
    before = _tree_entries(n4b_case["s7"].commit_sha, n4b_case["root"])
    after = _tree_entries(result.commit_sha, n4b_case["root"])
    expected = {path for path, _field in _EXPECTED_S9_PROJECTION_MEMBERS}
    assert set(after) - set(before) == expected
    assert {path: after[path] for path in before} == before
    for path, field_name in _EXPECTED_S9_PROJECTION_MEMBERS:
        assert git_mod.read_blob_at(
            result.commit_sha, path,
        ) == getattr(n4b_case["handoff"].projection, field_name)

# H3-A06 Task 10: downstream compatibility is frozen by the interface manifest.
def test_downstream_task10_subject_remains_transient_application():
    downstream = INTERFACE_MANIFEST["successor_downstream"]
    assert downstream["task10"] == {
        "n5_subject": "N4ATransientApplication",
        "subject_source": "N4AProductionResult.transient_application",
        "retargeting_forbidden": ["N4ASealHandoff", "S9"],
    }


def test_task11_p19_p20_and_measurement_only_keys_are_unchanged():
    downstream = INTERFACE_MANIFEST["successor_downstream"]
    assert downstream["task11"] == {
        "predicates": ["P19", "P20"],
        "p19_contract": "Every declared reference resolves to exactly one arm of §9.4, with the reference class tagged.",
        "p20_contract": "The verifier assigns each recorded evidence value to exactly one declared retention mode; measurement-only is limited to the two closed-set digests, their P12 elision binding, and an absent pre-image.",
        "p20_recording_artifacts": ["S8", "S9", "S11", "S12", "S10"],
        "p20_modes": ["RETAINED_OBJECT", "RETAINED_SEAL_TIME_MEASUREMENT_ONLY"],
        "p20_unbound_special_slots_outside_domain": [-4, -6],
        "measurement_only_digest_keys": [
            "requirements_blob_sha256",
            "cms_signature_blob_sha256",
        ],
    }


def test_tasks12_13_14_16_s9_inventory_is_exact():
    downstream = INTERFACE_MANIFEST["successor_downstream"]
    expected_members = [
        ["S9/executable-code-region.bin", "executable_code_region_bytes"],
        ["S9/Info.plist", "info_plist_bytes"],
        ["S9/CodeResources", "code_resources_bytes"],
        ["S9/superblob-index.bin", "superblob_index_bytes"],
        ["S9/CodeDirectory", "code_directory_bytes"],
        ["S9/Entitlements.blob", "entitlements_blob_bytes"],
        ["S9/DER-Entitlements.blob", "der_entitlements_blob_bytes"],
        ["S9/identity.json", "canonical_identity_json_bytes"],
    ]
    assert downstream["tasks12_13_14_16_s9_members"] == expected_members
    assert len({path for path, _field in expected_members}) == 8
    assert len({field for _path, field in expected_members}) == 8


def test_task15_has_no_successor_behavior_delta():
    downstream = INTERFACE_MANIFEST["successor_downstream"]
    assert downstream["task15"] == {
        "behavior_delta": [],
        "authority_delta": [],
    }
