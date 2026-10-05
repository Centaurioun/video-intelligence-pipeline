from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from contract_transition_ledger import CONTRACT_ID
from test_remaining_work_convergence import matrix_fixture as source_matrix_fixture

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "preflight-remaining-work-launch.py"


def load_mod():
    spec = importlib.util.spec_from_file_location("preflight_remaining_work_launch", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_a04_v101_owner_authority_binds_the_exact_activated_core():
    spec = importlib.util.spec_from_file_location(
        "remaining_work_authority",
        ROOT / "scripts" / "remaining_work_authority.py",
    )
    authority = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(authority)

    atlas = json.loads(
        (ROOT / ".orchestration/remaining-work/atlas/atlas.json").read_text()
    )
    node = next(item for item in atlas["nodes"] if item["id"] == "H3-A04")
    core_path = ROOT / node["prompt_core_ref"]
    core = json.loads(core_path.with_name("core.json").read_text())["prompt_core"]
    core_digest = hashlib.sha256(core_path.read_bytes()).hexdigest()

    problem, digest = authority.validate_implementation_authority(
        ROOT,
        node,
        core,
        core_digest,
        "IMPLEMENTATION_AND_TEST_EXECUTION",
    )

    assert problem is None
    assert digest == node["implementation_authorization_ref"]["sha256"]


def git(repo: Path, *args: str, check=True):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        text=True,
        capture_output=True,
        check=check,
    )


def make_packet_repo(tmp_path, *, open_problems=None, bad_contract=False, relevant_delta=False):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test User")

    core_ref = ".orchestration/remaining-work/prompts/H3-X01/core.md"
    core = repo / core_ref
    core.parent.mkdir(parents=True)
    core_text = "# H3-X01\nDo bounded work.\n"
    core.write_text(core_text)
    digest = hashlib.sha256(core_text.encode()).hexdigest()
    prompt_core = {
        "version": "h3-x01-core-v1.0.0",
        "sha256": digest,
        "goal": "Do bounded work.",
        "dependencies": [],
        "expected_deliverables": ["bounded result"],
        "read_scope": [
            "AGENTS.md",
            ".orchestration/remaining-work/CONTROLLER_START_HERE.md",
            ".orchestration/remaining-work/atlas/atlas.json",
            "src/task.py",
        ],
        "write_domain": ["src/task.py"],
        "consumed_contracts": [{"id": "contract_x", "fingerprint": "a" * 40}],
        "prohibited_scope": ["canonical-main integration"],
        "focused_tests": ["pytest -q"],
        "verification_hooks": ["verification-before-completion"],
        "h4_decomposition_guidance": ["one writer"],
        "parallelism_contract": [
            "DISPATCH_INDEPENDENT_H4_CONCURRENTLY",
            "ROOT_IS_CONTROL_PLANE",
            "RECYCLE_TERMINAL_CHILD_SLOTS",
            "EXCLUSIVE_WRITER_OWNERSHIP",
            "ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER",
            "VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD",
            "NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT",
        ],
        "failure_policy": {"systematic_debugging_on_unexpected_failure": True},
        "receipt_contract": {"required_fields": ["TASK"]},
        "executor_mode": "PARALLEL_PORTFOLIO",
        "resource_class": "LIGHTWEIGHT_CPU_TEST",
    }
    core.with_name("core.json").write_text(json.dumps({
        "schema_version": "remaining-work-frozen-core.v1",
        "task_id": "H3-X01",
        "prompt_core": prompt_core,
    }))

    (repo / "src").mkdir()
    (repo / "src/task.py").write_text("VALUE=1\n")
    (repo / "AGENTS.md").write_text("authority\n")
    (repo / ".orchestration/remaining-work").mkdir(parents=True, exist_ok=True)
    (repo / ".orchestration/remaining-work/CONTROLLER_START_HERE.md").write_text("controller\n")
    (repo / ".orchestration/remaining-work/atlas").mkdir(parents=True, exist_ok=True)
    atlas = {
        "schema_version": "remaining-work-atlas.v1",
        "resource_leases": {"LIGHTWEIGHT_CPU_TEST": 16},
        "nodes": [{
            "id": "H3-X01",
            "level": "H3",
            "title": "X",
            "state": "READY",
            "dependencies": [],
            "candidate_generation": None,
            "problem_ids": open_problems or [],
            "write_domain": ["src/task.py"],
            "consumed_contracts": [{"id": "contract_x", "fingerprint": "a" * 40}],
            "executor_mode": "PARALLEL_PORTFOLIO",
            "resource_class": "LIGHTWEIGHT_CPU_TEST",
            "prompt_core_ref": core_ref,
            "prompt_core_sha256": digest,
            "overlay_ref": core_ref.replace("core.md", "overlay.json"),
        }],
    }
    (repo / ".orchestration/remaining-work/atlas/atlas.json").write_text(json.dumps(atlas))
    fingerprint = "b" * 40 if bad_contract else "a" * 40
    (repo / ".orchestration/remaining-work/atlas/contract-registry.json").write_text(json.dumps({
        "entries": [{"id": "contract_x", "fingerprint": fingerprint, "kind": "GIT_COMMIT", "source": "test"}]
    }))
    (repo / ".orchestration/remaining-work/prompts/index.json").write_text(json.dumps({
        "entries": [{"task_id": "H3-X01", "sha256": digest}]
    }))

    git(repo, "add", ".")
    git(repo, "commit", "-m", "base")
    base = git(repo, "rev-parse", "HEAD").stdout.strip()

    if relevant_delta:
        (repo / "src/task.py").write_text("VALUE=2\n")
        git(repo, "add", "src/task.py")
        git(repo, "commit", "-m", "relevant change")

    overlay = core.with_name("overlay.json")
    overlay.write_text(json.dumps({
        "schema_version": "remaining-work-launch-overlay.v1",
        "task_id": "H3-X01",
        "version": "x-overlay-v1",
        "base_sha": base,
        "dependency_heads": {},
        "branch": "execution/h3-x01",
        "worktree": None,
        "open_problem_ids": open_problems or [],
        "contract_deltas": [],
        "resource_leases": {"LIGHTWEIGHT_CPU_TEST": 16},
        "resolved_model_identity": "gpt-5.6-luna | reasoning=medium | family=LUNA",
        "reconciled_at_head": base,
    }))
    git(repo, "add", str(overlay.relative_to(repo)))
    git(repo, "commit", "-m", "overlay")
    return repo, overlay.relative_to(repo), base


def make_g02_packet_repo(tmp_path, g01_fixture):
    """Adapt the generic synthetic packet fixture to an exact H3-G02 identity."""
    repo, overlay_ref, base = make_packet_repo(tmp_path)
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    node = atlas["nodes"][0]

    old_core_ref = node["prompt_core_ref"]
    old_overlay_ref = node["overlay_ref"]
    core_path = repo / old_core_ref
    core_json_path = core_path.with_name("core.json")
    new_core_ref = old_core_ref.replace("H3-X01", "H3-G02")
    new_overlay_ref = old_overlay_ref.replace("H3-X01", "H3-G02")
    new_core_path = repo / new_core_ref
    new_overlay_path = repo / new_overlay_ref
    new_core_path.parent.mkdir(parents=True, exist_ok=True)
    new_core_path.write_text(core_path.read_text().replace("H3-X01", "H3-G02"))
    core_json = json.loads(core_json_path.read_text())
    core_json["task_id"] = "H3-G02"
    core_json["prompt_core"]["version"] = "h3-g02-core-v1.0.0"
    old_overlay_path = repo / old_overlay_ref
    overlay = json.loads(old_overlay_path.read_text())
    overlay["task_id"] = "H3-G02"
    new_overlay_path.write_text(json.dumps(overlay))

    digest = hashlib.sha256(new_core_path.read_bytes()).hexdigest()
    core_json["prompt_core"]["sha256"] = digest
    core_json_path_new = new_core_path.with_name("core.json")
    core_json_path_new.write_text(json.dumps(core_json))
    node.update({
        "id": "H3-G02",
        "prompt_core_ref": new_core_ref,
        "prompt_core_sha256": digest,
        "overlay_ref": new_overlay_ref,
    })
    atlas_path.write_text(json.dumps(atlas))
    index_path = repo / ".orchestration/remaining-work/prompts/index.json"
    index = json.loads(index_path.read_text())
    index["entries"][0].update({"task_id": "H3-G02", "sha256": digest})
    index_path.write_text(json.dumps(index))
    git(repo, "rm", "-f", old_core_ref, str(Path(old_core_ref).with_name("core.json")), old_overlay_ref)
    git(repo, "add", ".")
    git(repo, "commit", "-m", "synthetic G02 packet identity")
    git(
        repo,
        "fetch",
        "--quiet",
        "--no-tags",
        str(g01_fixture["repo"]),
        "+refs/heads/*:refs/remotes/g01-matrix/*",
    )
    git(repo, "branch", "synthetic-target", g01_fixture["base_sha"])
    matrix_ref = ".orchestration/remaining-work/convergence/H3-G01/convergence-matrix.json"
    matrix_path = repo / matrix_ref
    matrix_path.parent.mkdir(parents=True, exist_ok=True)
    matrix_path.write_bytes(g01_fixture["path"].read_bytes())
    git(repo, "add", matrix_ref)
    git(repo, "commit", "-m", "synthetic G01 matrix artifact")
    return repo, Path(new_overlay_ref), base, matrix_path


@pytest.fixture(scope="module")
def g01_matrix_fixture(tmp_path_factory):
    fixture = source_matrix_fixture.__wrapped__(tmp_path_factory)
    fixture["path"] = fixture["repo"].parent / "matrix.json"
    return fixture


def g02_matrix_binding(document):
    selection_refs = {
        json.dumps(ref, sort_keys=True, separators=(",", ":")): ref
        for ref in document["candidates"][0]["evidence_refs"]
        if ref["locator"]["path"].endswith("selection-manifest.json")
    }
    assert len(selection_refs) == 1
    return {
        "$binding": {
            "matrix_digest": document["matrix_digest"],
            "selection_manifest_ref": json.loads(json.dumps(next(iter(selection_refs.values())))),
            "root_task_ids": list(document["root_task_ids"]),
            "integration_order_constraints": json.loads(json.dumps(document["integration_order"]["constraints"])),
            "requested_actions": [],
        },
        **{
            candidate["task_id"]: {
                "candidate_sha": candidate["candidate_sha"],
                "tree_sha": candidate["tree_sha"],
                "candidate_generation": candidate["candidate_generation"],
            }
            for candidate in document["candidates"]
        },
    }


def write_g01_matrix(fixture):
    from scripts.remaining_work_convergence_canonical import canonical_json_bytes, compute_matrix_digest

    document = json.loads(json.dumps(fixture["document"]))
    document["matrix_digest"] = compute_matrix_digest(document)
    data = canonical_json_bytes(document)
    fixture["path"].write_bytes(data)
    return document


def make_ledger_packet(
    tmp_path,
    *,
    task_id="H3-B01",
    ledger_present=True,
    forged=False,
    consumer_fingerprint=None,
):
    """Build a packet repo with authenticated synthetic V1 -> V2 -> V3 history."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    repo, overlay_ref, base = make_packet_repo(tmp_path)
    scripts_path = str(ROOT / "scripts")
    tests_path = str(ROOT / "tests/scripts")
    for path in (scripts_path, tests_path):
        if path not in sys.path:
            sys.path.insert(0, path)
    history_spec = importlib.util.spec_from_file_location(
        "ledger_contract_history_test", ROOT / "tests/scripts/test_remaining_work_contracts.py"
    )
    history_module = importlib.util.module_from_spec(history_spec)
    history_spec.loader.exec_module(history_module)
    authoritative_parent = tmp_path / "authoritative-history"
    authoritative_parent.mkdir()
    history_root, ledger, historical_registry, historical_atlas = history_module.schema_shaped_repository_history(
        authoritative_parent
    )
    history_head = git(history_root, "rev-parse", "HEAD").stdout.strip()
    evidence_commits = {
        history_head,
        ledger["genesis_anchor"]["commit_sha"],
        *(edge["candidate_commit_sha"] for edge in ledger["edges"]),
        ledger["previous_snapshot"]["commit_sha"],
    }
    for index, commit in enumerate(sorted(evidence_commits)):
        git(history_root, "update-ref", f"refs/heads/ledger-evidence-{index}", commit)
    git(
        repo,
        "fetch",
        "--quiet",
        "--no-tags",
        str(history_root),
        "+refs/heads/*:refs/remotes/ledger-fixture/*",
    )
    history = {
        "root": history_root,
        "ledger": ledger,
        "registry_by_id": historical_registry,
        "atlas_by_id": historical_atlas,
        "v1_blob": ledger["baseline"]["fingerprint"],
        "v2_blob": ledger["edges"][0]["result_fingerprint"],
        "v3_blob": ledger["edges"][-1]["result_fingerprint"],
        "b01_commit": ledger["edges"][0]["candidate_commit_sha"],
        "b01_tree": ledger["edges"][0]["candidate_tree_sha"],
        "b02_commit": ledger["edges"][1]["candidate_commit_sha"],
        "b02_tree": ledger["edges"][1]["candidate_tree_sha"],
    }
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    packet_node = atlas["nodes"][0]
    consumed_fingerprint = {
        "V1": history["v1_blob"],
        "V2": history["v2_blob"],
        "V3": history["v3_blob"],
    }.get(consumer_fingerprint, consumer_fingerprint or history["v1_blob"])
    packet_node.update({
        "id": task_id,
        "state": "VERIFY_READY",
        "candidate_generation": {
            "sha": history["b01_commit"] if task_id == "H3-B01" else history["b02_commit"],
            "tree": history["b01_tree"] if task_id == "H3-B01" else history["b02_tree"],
            "prompt_core_version": "h3-x01-core-v1.0.0",
            "overlay_version": "x-overlay-v1",
            "contract_fingerprints": {CONTRACT_ID: history["v1_blob"]},
        },
        "consumed_contracts": [{
            "id": CONTRACT_ID,
            "fingerprint": consumed_fingerprint,
        }],
        "produced_contracts": [],
    })
    atlas["nodes"] = [
        packet_node,
        *(
            {"id": key, **node}
            for key, node in history["atlas_by_id"].items()
            if key != task_id
        ),
    ]
    atlas_path.write_text(json.dumps(atlas))
    overlay_path = repo / overlay_ref
    overlay = json.loads(overlay_path.read_text())
    overlay["task_id"] = task_id
    overlay_path.write_text(json.dumps(overlay))
    index_path = repo / ".orchestration/remaining-work/prompts/index.json"
    index = json.loads(index_path.read_text())
    index["entries"][0]["task_id"] = task_id
    index_path.write_text(json.dumps(index))
    core_json_path = (repo / packet_node["prompt_core_ref"]).with_name("core.json")
    core_json = json.loads(core_json_path.read_text())
    core_json["task_id"] = task_id
    core_json["prompt_core"]["consumed_contracts"] = packet_node["consumed_contracts"]
    core_json_path.write_text(json.dumps(core_json))
    registry_path = repo / ".orchestration/remaining-work/atlas/contract-registry.json"
    registry = json.loads(registry_path.read_text())
    registry["entries"].append({"id": CONTRACT_ID, **historical_registry[CONTRACT_ID]})
    registry_path.write_text(json.dumps(registry))
    if ledger_present:
        if forged:
            ledger = {**ledger, "digest": "0" * 64}
        ledger_path = repo / ".orchestration/remaining-work/atlas/contract-transition-ledger.json"
        ledger_path.write_text(json.dumps(ledger))
    return repo, overlay_ref, base, history


def test_packet_preflight_passes_descendant_main_with_only_launch_metadata(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "PASS", got
    assert got["base_sha"] == base
    assert got["workspace_action"] == "CREATE_ISOLATED_WORKTREE"


def test_packet_preflight_rejects_task_relevant_main_delta_as_stale(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path, relevant_delta=True)
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "STALE_IN_FLIGHT"
    assert any("task_relevant_main_delta" in p for p in got["problems"])


def test_packet_preflight_rejects_contract_fingerprint_drift(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path, bad_contract=True)
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "DIRTY_BY_CONTRACT_DELTA"


def _authorize_fixture_transition(repo: Path, overlay_ref: Path, base: str, *, bad_output=False):
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    node = atlas["nodes"][0]
    candidate_blob = git(repo, "rev-parse", f"{base}:src/task.py").stdout.strip()
    node.update({
        "state": "VERIFY_READY",
        "candidate_generation": {
            "sha": base,
            "tree": git(repo, "rev-parse", f"{base}^{{tree}}").stdout.strip(),
            "prompt_core_version": "h3-x01-core-v1.0.0",
            "overlay_version": "x-overlay-v1",
            "contract_fingerprints": {"contract_x": "a" * 40},
        },
        "produced_contracts": [{
            "id": "contract_x",
            "fingerprint": ("c" * 40) if bad_output else candidate_blob,
        }],
    })
    atlas_path.write_text(json.dumps(atlas))
    registry_path = repo / ".orchestration/remaining-work/atlas/contract-registry.json"
    registry_path.write_text(json.dumps({
        "entries": [{
            "id": "contract_x",
            "fingerprint": candidate_blob,
            "kind": "GIT_BLOB",
            "source": f"src/task.py@{base}",
        }]
    }))
    return candidate_blob


def test_packet_preflight_accepts_exact_producer_self_transition(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    _authorize_fixture_transition(repo, overlay, base)
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "PASS"
    assert got["checks"]["contract_fingerprints"] == "MATCH"


def test_packet_preflight_accepts_no_ledger_self_transition_for_generic_undeclared_contract(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    candidate_blob = git(repo, "rev-parse", f"{base}:src/task.py").stdout.strip()
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    node = atlas["nodes"][0]
    node["state"] = "VERIFY_READY"
    generic_id = "generic_undeclared_contract"
    node["consumed_contracts"] = [{"id": generic_id, "fingerprint": "d" * 40}]
    node["candidate_generation"] = {
        "sha": base,
        "tree": git(repo, "rev-parse", f"{base}^{{tree}}").stdout.strip(),
        "prompt_core_version": "h3-x01-core-v1.0.0",
        "overlay_version": "x-overlay-v1",
        "contract_fingerprints": {generic_id: "d" * 40},
    }
    node["produced_contracts"] = [{"id": generic_id, "fingerprint": candidate_blob}]
    atlas_path.write_text(json.dumps(atlas))
    core_path = repo / node["prompt_core_ref"]
    core_json_path = core_path.with_name("core.json")
    core_json = json.loads(core_json_path.read_text())
    core_json["prompt_core"]["consumed_contracts"] = node["consumed_contracts"]
    core_json_path.write_text(json.dumps(core_json))
    registry_path = repo / ".orchestration/remaining-work/atlas/contract-registry.json"
    registry_path.write_text(json.dumps({"entries": [{
        "id": generic_id,
        "fingerprint": candidate_blob,
        "kind": "GIT_BLOB",
        "source": f"src/task.py@{base}",
    }]}))

    got = m.packet_preflight(repo, "H3-X01", overlay)

    assert got["status"] == "PASS", got
    assert got["checks"]["contract_fingerprints"] == "MATCH"
    assert "contract_transition_ledger" not in got["checks"]


def test_packet_preflight_rejects_producer_claim_not_matching_candidate_blob(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    _authorize_fixture_transition(repo, overlay, base, bad_output=True)
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "DIRTY_BY_CONTRACT_DELTA"
    assert "produced_contract_fingerprint_mismatch" in got["problems"]


def test_packet_preflight_rejects_open_problem_before_build(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path, open_problems=["P-1"])
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert "open_problems_present" in got["problems"]


def _require_fixture_authority(
    repo: Path, overlay_ref: Path, *, authorized_task_id="H3-X01"
):
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    node = atlas["nodes"][0]
    node["implementation_authorization_required"] = True
    record_rel = "docs/agent-runs/run-test/owner-implementation-authorization.json"
    record_path = repo / record_rel
    record_path.parent.mkdir(parents=True, exist_ok=True)
    core_path = repo / node["prompt_core_ref"]
    core_json = json.loads(core_path.with_name("core.json").read_text())
    authority_paths = {
        "task4_amendment": "docs/superpowers/specs/2026-10-02-g0-task4-post-task3-successor-amendment.md",
        "successor_spec": "docs/superpowers/specs/2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md",
        "successor_implementation_plan": "docs/superpowers/plans/2026-09-27-g0-v7-task9-projection-dataflow-successor-implementation-plan.md",
    }
    authority_refs = {}
    authority_blobs = {}
    for key, rel in authority_paths.items():
        source = repo / rel
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(f"historical authority {key}\n")
        blob = git(repo, "hash-object", "-w", str(source)).stdout.strip()
        authority_blobs[key] = blob
    git(repo, "add", *authority_paths.values())
    git(repo, "commit", "-m", "test authority source blobs")
    verified_at_commit = git(repo, "rev-parse", "HEAD").stdout.strip()
    authority_refs = {
        key: {"path": rel, "blob": authority_blobs[key], "verified_at_commit": verified_at_commit}
        for key, rel in authority_paths.items()
    }
    governing = {
        "gate0_task4_successor_amendment": authority_blobs["task4_amendment"],
        "gate0_projection_successor_spec": authority_blobs["successor_spec"],
        "gate0_projection_successor_plan": authority_blobs["successor_implementation_plan"],
    }
    node["consumed_contracts"].extend(
        {"id": key, "fingerprint": value} for key, value in governing.items()
    )
    core_json["prompt_core"]["consumed_contracts"] = node["consumed_contracts"]
    core_json_path = core_path.with_name("core.json")
    core_json_path.write_text(json.dumps(core_json))
    registry_path = repo / ".orchestration/remaining-work/atlas/contract-registry.json"
    registry = json.loads(registry_path.read_text())
    registry["entries"].extend(
        {"id": key, "fingerprint": value, "kind": "GIT_COMMIT", "source": "test"}
        for key, value in governing.items()
    )
    registry_path.write_text(json.dumps(registry))
    record = {
        "schema_version": "owner-implementation-authorization.v1",
        "effective_date": "2026-10-03",
        "status": "AUTHORIZED_FOR_IMPLEMENTATION_AND_TEST_EXECUTION",
        "historical_state": "Tasks 4–12 were PARKED / NOT AUTHORIZED before this ruling.",
        "supersession": {
            "forward_only": True,
            "non_retroactive": True,
            "does_not_rewrite_historical_records": True,
        },
        "authority_inputs": authority_refs,
        "scope": {
          "operation_classes": ["IMPLEMENTATION_AND_TEST_EXECUTION"],
          "frozen_cores": {
            authorized_task_id: {
                "version": core_json["prompt_core"]["version"],
                "core_md_sha256": hashlib.sha256(core_path.read_bytes()).hexdigest(),
                "core_json_sha256": hashlib.sha256(core_json_path.read_bytes()).hexdigest(),
            }
          },
        },
        "exclusions": ["PROTECTED_MEDIA", "PROVIDER", "PRODUCTION", "GATE_PROMOTION"],
    }
    record_path.write_text(json.dumps(record, sort_keys=True) + "\n")
    auth_ref = {
        "path": record_rel,
        "sha256": hashlib.sha256(record_path.read_bytes()).hexdigest(),
    }
    node["implementation_authorization_ref"] = auth_ref
    atlas_path.write_text(json.dumps(atlas))
    overlay_path = repo / overlay_ref
    overlay = json.loads(overlay_path.read_text())
    overlay["implementation_authorization_ref"] = auth_ref
    overlay["requested_operation_class"] = "IMPLEMENTATION_AND_TEST_EXECUTION"
    overlay_path.write_text(json.dumps(overlay))
    return record_path


def test_packet_preflight_refuses_historical_no_authorization(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    atlas["nodes"][0]["implementation_authorization_required"] = True
    atlas["nodes"][0]["historical_implementation_authority"] = "PARKED / NOT AUTHORIZED"
    atlas_path.write_text(json.dumps(atlas))
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert "implementation_authorization_ref_missing" in got["problems"]


def test_packet_preflight_accepts_later_exact_task_core_authorization(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    _require_fixture_authority(repo, overlay)
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "PASS"
    assert got["checks"]["implementation_authority"] == "MATCH"


def test_packet_preflight_rejects_semantically_changed_frozen_core(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    _require_fixture_authority(repo, overlay)
    core_path = repo / ".orchestration/remaining-work/prompts/H3-X01/core.md"
    core_path.write_text(core_path.read_text() + "Changed authority scope.\n")
    digest = hashlib.sha256(core_path.read_bytes()).hexdigest()
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    atlas["nodes"][0]["prompt_core_sha256"] = digest
    atlas_path.write_text(json.dumps(atlas))
    idx_path = repo / ".orchestration/remaining-work/prompts/index.json"
    idx = json.loads(idx_path.read_text())
    idx["entries"][0]["sha256"] = digest
    idx_path.write_text(json.dumps(idx))
    core_json_path = core_path.with_name("core.json")
    core_json = json.loads(core_json_path.read_text())
    core_json["prompt_core"]["sha256"] = digest
    core_json_path.write_text(json.dumps(core_json))
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert "implementation_authorization_core_mismatch" in got["problems"]


def test_packet_preflight_does_not_extend_authority_to_unrelated_task(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    _require_fixture_authority(repo, overlay, authorized_task_id="H3-B01")
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert "implementation_authorization_task_not_covered" in got["problems"]


def test_packet_preflight_does_not_extend_authority_to_excluded_operation(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    _require_fixture_authority(repo, overlay)
    got = m.packet_preflight(
        repo, "H3-X01", overlay, operation_class="PROTECTED_MEDIA_EXECUTION"
    )
    assert got["status"] == "FAIL"
    assert "implementation_authorization_operation_not_covered" in got["problems"]


def test_packet_preflight_leaves_historical_amendment_unchanged(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    _require_fixture_authority(repo, overlay)
    historical = repo / "docs/superpowers/specs/2026-10-02-g0-task4-post-task3-successor-amendment.md"
    before = historical.read_bytes()
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "PASS"
    assert historical.read_bytes() == before


@pytest.mark.parametrize(
    ("path", "malformed"),
    [
        (("supersession",), "invalid"),
        (("authority_inputs", "task4_amendment"), ["invalid"]),
    ],
)
def test_packet_preflight_structures_malformed_authority_records_as_blocked(
    tmp_path, path, malformed
):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    record_path = _require_fixture_authority(repo, overlay)
    record = json.loads(record_path.read_text())
    target = record
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = malformed
    record_path.write_text(json.dumps(record, sort_keys=True) + "\n")
    auth_ref = {
        "path": str(record_path.relative_to(repo)),
        "sha256": hashlib.sha256(record_path.read_bytes()).hexdigest(),
    }
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    atlas["nodes"][0]["implementation_authorization_ref"] = auth_ref
    atlas_path.write_text(json.dumps(atlas))
    overlay_data = json.loads((repo / overlay).read_text())
    overlay_data["implementation_authorization_ref"] = auth_ref
    (repo / overlay).write_text(json.dumps(overlay_data))

    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert "implementation_authorization_record_invalid" in got["problems"]


def test_workspace_preflight_rejects_dirty_isolated_worktree_without_cleanup(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    wt = tmp_path / "wt"
    git(repo, "worktree", "add", "-b", "execution/h3-x01", str(wt), base)
    (wt / "dirty.txt").write_text("do not delete")
    got = m.workspace_preflight(repo, "H3-X01", overlay, wt)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert "worktree_not_clean" in got["problems"]
    assert (wt / "dirty.txt").exists()


def test_bootstrap_metadata_names_exact_verified_superpowers_skills():
    meta = json.loads(
        (ROOT / ".orchestration/remaining-work/prompts/_template/launch-bootstrap-v2.json").read_text()
    )
    text = (
        ROOT / ".orchestration/remaining-work/prompts/_template/launch-bootstrap-v2.md"
    ).read_text()
    expected = {
        "using-superpowers",
        "using-git-worktrees",
        "dispatching-parallel-agents",
        "test-driven-development",
        "systematic-debugging",
        "verification-before-completion",
        "requesting-code-review",
        "receiving-code-review",
    }
    assert set(meta["verified_superpowers_skills"]) == expected
    for skill in expected:
        assert skill in text
    assert meta["forbidden_default_skill"] == "subagent-driven-development"
    assert "PER_TASK_REVIEW_REQUIRED" in text


def test_packet_preflight_rejects_core_hash_drift_before_build(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    core = repo / ".orchestration/remaining-work/prompts/H3-X01/core.md"
    core.write_text(core.read_text() + "drift\n")
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "DIRTY_BY_CONTRACT_DELTA"
    assert "core_hash_mismatch" in got["problems"]


def test_packet_preflight_rejects_overlay_contract_delta_before_build(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    overlay_path = repo / overlay
    payload = json.loads(overlay_path.read_text())
    payload["contract_deltas"] = [{"contract_id": "contract_x", "reason": "changed"}]
    overlay_path.write_text(json.dumps(payload))
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "DIRTY_BY_CONTRACT_DELTA"
    assert "contract_deltas_present" in got["problems"]


def test_packet_preflight_rejects_valid_nonancestor_base_as_stale(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    tree = git(repo, "write-tree").stdout.strip()
    other = subprocess.run(
        ["git", "-C", str(repo), "commit-tree", tree],
        input="unrelated root\n",
        text=True,
        capture_output=True,
        check=True,
    ).stdout.strip()
    overlay_path = repo / overlay
    payload = json.loads(overlay_path.read_text())
    payload["base_sha"] = other
    payload["reconciled_at_head"] = other
    overlay_path.write_text(json.dumps(payload))
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "STALE_IN_FLIGHT"
    assert "base_not_ancestor_of_current_main" in got["problems"]


def test_packet_preflight_rejects_dependency_head_mismatch_as_stale(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    dep = {
        "id": "H3-Y01",
        "level": "H3",
        "title": "Y",
        "state": "BUILD_GREEN",
        "dependencies": [],
        "candidate_generation": {
            "sha": base,
            "tree": "b" * 40,
            "prompt_core_version": "y-core-v1",
            "overlay_version": "y-overlay-v1",
            "contract_fingerprints": {},
        },
        "write_domain": ["src/y.py"],
        "consumed_contracts": [],
        "executor_mode": "PARALLEL_PORTFOLIO",
        "resource_class": "LIGHTWEIGHT_CPU_TEST",
        "prompt_core_ref": None,
        "prompt_core_sha256": None,
    }
    atlas["nodes"].append(dep)
    atlas["nodes"][0]["dependencies"] = [
        {"node_id": "H3-Y01", "kind": "HARD_BUILD_DEPENDENCY"}
    ]
    atlas_path.write_text(json.dumps(atlas))
    core_meta_path = repo / ".orchestration/remaining-work/prompts/H3-X01/core.json"
    core_meta = json.loads(core_meta_path.read_text())
    core_meta["prompt_core"]["dependencies"] = atlas["nodes"][0]["dependencies"]
    core_meta_path.write_text(json.dumps(core_meta))
    overlay_path = repo / overlay
    payload = json.loads(overlay_path.read_text())
    payload["dependency_heads"] = {"H3-Y01": "0" * 40}
    overlay_path.write_text(json.dumps(payload))
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "STALE_IN_FLIGHT"
    assert "dependency_head_mismatch:H3-Y01" in got["problems"]


@pytest.mark.parametrize("producer_id", ["H3-B01", "H3-B02"])
def test_packet_preflight_accepts_exact_ledger_historical_producers(tmp_path, producer_id):
    m = load_mod()
    repo, overlay, _, _ = make_ledger_packet(tmp_path, task_id=producer_id)
    got = m.packet_preflight(repo, producer_id, overlay)
    assert got["status"] == "PASS", got
    assert got["checks"]["contract_fingerprints"] == "MATCH"


@pytest.mark.parametrize("consumer_fingerprint", ["V1", "V2"])
def test_packet_preflight_rejects_ordinary_stale_consumer(tmp_path, consumer_fingerprint):
    m = load_mod()
    repo, overlay, _, history = make_ledger_packet(
        tmp_path,
        task_id="H3-ORDINARY-CONSUMER",
        consumer_fingerprint=consumer_fingerprint,
    )
    got = m.packet_preflight(repo, "H3-ORDINARY-CONSUMER", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "DIRTY_BY_CONTRACT_DELTA"
    assert f"contract_fingerprint_mismatch:{CONTRACT_ID}" in got["problems"]


def test_packet_preflight_accepts_reconciled_v3_consumer(tmp_path):
    m = load_mod()
    repo, overlay, _, history = make_ledger_packet(
        tmp_path,
        task_id="H3-V3-CONSUMER",
        consumer_fingerprint="V3",
    )
    # Its candidate consumed record and launch core represent the reconciled V3 tip.
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    atlas["nodes"][0]["candidate_generation"]["contract_fingerprints"][CONTRACT_ID] = history["v3_blob"]
    atlas_path.write_text(json.dumps(atlas))
    core_path = repo / atlas["nodes"][0]["prompt_core_ref"]
    core_meta_path = core_path.with_name("core.json")
    core_meta = json.loads(core_meta_path.read_text())
    core_meta["prompt_core"]["consumed_contracts"] = atlas["nodes"][0]["consumed_contracts"]
    core_meta_path.write_text(json.dumps(core_meta))
    got = m.packet_preflight(repo, "H3-V3-CONSUMER", overlay)
    assert got["status"] == "PASS"
    assert got["checks"]["contract_transition_ledger"] == "VALID"
    assert history["registry_by_id"][CONTRACT_ID]["fingerprint"] == history["v3_blob"]


def test_packet_preflight_rejects_missing_or_forged_transition_ledger(tmp_path):
    m = load_mod()
    for ledger_present, forged in ((False, False), (True, True)):
        case = tmp_path / f"case-{ledger_present}-{forged}"
        repo, overlay, _, _ = make_ledger_packet(
            case,
            task_id="H3-ORDINARY-CONSUMER",
            ledger_present=ledger_present,
            forged=forged,
        )
        got = m.packet_preflight(repo, "H3-ORDINARY-CONSUMER", overlay)
        assert got["status"] == "FAIL"
        assert got["recommended_state"] == "DIRTY_BY_CONTRACT_DELTA"
        if ledger_present:
            assert any("contract_transition_ledger_invalid" in item for item in got["problems"])
        else:
            assert got["problems"] == ["contract_transition_ledger_missing"]


def test_packet_preflight_rejects_parseable_malformed_ledger_without_raising(tmp_path):
    m = load_mod()
    repo, overlay, _, history = make_ledger_packet(tmp_path)
    ledger_path = repo / ".orchestration/remaining-work/atlas/contract-transition-ledger.json"
    ledger = json.loads(ledger_path.read_text())
    ledger.pop("digest")
    ledger["edges"][0]["edge_id"] = {"malformed": "unhashable"}
    ledger["digest"] = hashlib.sha256(
        json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        .encode("utf-8")
    ).hexdigest()
    ledger_path.write_text(json.dumps(ledger))
    got = m.packet_preflight(repo, "H3-B01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "DIRTY_BY_CONTRACT_DELTA"
    assert any("ledger_structure_invalid" in item for item in got["problems"])


def test_packet_preflight_historical_ledger_does_not_authorize_unrelated_consumer(tmp_path):
    m = load_mod()
    repo, overlay, _, _ = make_ledger_packet(
        tmp_path, task_id="H3-ORDINARY-CONSUMER"
    )
    got = m.packet_preflight(repo, "H3-ORDINARY-CONSUMER", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "DIRTY_BY_CONTRACT_DELTA"


def test_packet_preflight_does_not_apply_ledger_to_other_declared_contract(tmp_path):
    m = load_mod()
    repo, overlay, _, history = make_ledger_packet(
        tmp_path, task_id="H3-OTHER-CONSUMER"
    )
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    node = atlas["nodes"][0]
    contract_id = "another_declared_contract"
    node["consumed_contracts"] = [{"id": contract_id, "fingerprint": "d" * 40}]
    node["produced_contracts"] = []
    atlas_path.write_text(json.dumps(atlas))
    core_path = repo / node["prompt_core_ref"]
    core_json_path = core_path.with_name("core.json")
    core_json = json.loads(core_json_path.read_text())
    core_json["prompt_core"]["consumed_contracts"] = node["consumed_contracts"]
    core_json_path.write_text(json.dumps(core_json))
    registry_path = repo / ".orchestration/remaining-work/atlas/contract-registry.json"
    registry = json.loads(registry_path.read_text())
    registry["entries"].append({
        "id": contract_id,
        "fingerprint": history["v3_blob"],
        "kind": "GIT_BLOB",
        "source": "unrelated.py@fixture",
    })
    registry_path.write_text(json.dumps(registry))

    got = m.packet_preflight(repo, "H3-OTHER-CONSUMER", overlay)

    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "DIRTY_BY_CONTRACT_DELTA"
    assert f"contract_fingerprint_mismatch:{contract_id}" in got["problems"]


def _git_blob_sha(repo: Path, commit: str, path: str) -> str:
    payload = git(repo, "show", f"{commit}:{path}").stdout.encode()
    return hashlib.sha256(payload).hexdigest()


@pytest.mark.parametrize(
    ("commit", "path", "expected"),
    [
        ("7b840ae7f1194106ff8abc1878698ce64b0b3f95", ".orchestration/remaining-work/prompts/H3-B01/core.json", "6396f880adbe145b52f80861100137a55da21eb77b3215a24c58e6e57d6e746c"),
        ("39c19905eef4f6856faa765bab15d9f4366e14a4", ".orchestration/remaining-work/prompts/H3-B01/core.md", "b3edce675ab69373cee9b994f5e8c54ce402c8baaa6b46128b6619b8e03dcc32"),
        ("7b840ae7f1194106ff8abc1878698ce64b0b3f95", ".orchestration/remaining-work/prompts/H3-B02/core.json", "f7d9ef48c6dfda3ce6418033b06a93fe1c1cff5c615095c649e4a97c01cd2f5a"),
        ("dcfec68a392e5f5d24468c78d1f7f3c095a90c2e", ".orchestration/remaining-work/prompts/H3-B02/core.md", "7e532821f894e1355ec476e9b5c8b45b1bc8d4e9bae5dc34990b813c990c93ae"),
        ("f3d6968592278b84d2b8b82fe331a3e3d2ccc8a4", ".orchestration/remaining-work/prompts/H3-B02/overlay.json", "8f2450269563cd29e5dca9146847b450b5eb9fc92afab18d37465266b4be25b3"),
        ("54297577c6f8c18a8e7636ac53beb016af98d3ff", ".orchestration/remaining-work/runs/H3-B01/evidence.json", "0183d6fe8866e9bf57032c438f7d263b5b7634358c00039458d7ee76355cba2f"),
        ("a0936efd6a53cbca230ba45f68f720f8e05457e3", ".orchestration/remaining-work/runs/H3-B02/run.json", "2295961ec709ef87270ddb107e19d2b125336386acd29b0933e067e6d6921ba7"),
        ("45b22d6a17f41cd1683dd20b2a2a4d344986ed55", ".orchestration/remaining-work/prompts/H3-C03/core.json", "59924210bcd5ab2c5931d5a8fa11fb4893119e2bbf032376f975215d9a451daf"),
        ("423607f4022fdfb2df2cf576352b18fb01ad548d", ".orchestration/remaining-work/prompts/H3-C03/core.md", "4acfcc8ba04c8f7dcf8c26ba3f6f6d9905204552302efec18651fdf7b287dc02"),
    ],
)
def test_historical_frozen_artifact_sha256_is_unchanged(commit, path, expected):
    assert _git_blob_sha(ROOT, commit, path) == expected


@pytest.mark.parametrize("task_id", ["H3-B01", "H3-B02"])
def test_packet_preflight_keeps_historical_projection_inputs_at_v1(tmp_path, task_id):
    m = load_mod()
    repo, overlay, _, history = make_ledger_packet(
        tmp_path, task_id=task_id, consumer_fingerprint="V1"
    )
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    before = json.loads(atlas_path.read_text())
    node_before = before["nodes"][0]
    consumed_before = node_before["consumed_contracts"]
    candidate_fingerprints_before = node_before["candidate_generation"]["contract_fingerprints"]

    got = m.packet_preflight(repo, task_id, overlay)

    after_node = json.loads(atlas_path.read_text())["nodes"][0]
    assert got["status"] == "PASS", got
    assert history["registry_by_id"][CONTRACT_ID]["fingerprint"] == history["v3_blob"]
    assert after_node["consumed_contracts"] == consumed_before
    assert after_node["consumed_contracts"] == [{
        "id": CONTRACT_ID,
        "fingerprint": history["v1_blob"],
    }]
    assert after_node["candidate_generation"]["contract_fingerprints"] == candidate_fingerprints_before
    assert candidate_fingerprints_before[CONTRACT_ID] == history["v1_blob"]


def test_packet_preflight_keeps_historical_artifact_bytes_unchanged(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    historical = {
        ("54297577c6f8c18a8e7636ac53beb016af98d3ff", ".orchestration/remaining-work/prompts/H3-B01/core.json"): "6396f880adbe145b52f80861100137a55da21eb77b3215a24c58e6e57d6e746c",
        ("54297577c6f8c18a8e7636ac53beb016af98d3ff", ".orchestration/remaining-work/prompts/H3-B01/core.md"): "b3edce675ab69373cee9b994f5e8c54ce402c8baaa6b46128b6619b8e03dcc32",
        ("a0936efd6a53cbca230ba45f68f720f8e05457e3", ".orchestration/remaining-work/prompts/H3-B02/core.json"): "f7d9ef48c6dfda3ce6418033b06a93fe1c1cff5c615095c649e4a97c01cd2f5a",
        ("a0936efd6a53cbca230ba45f68f720f8e05457e3", ".orchestration/remaining-work/prompts/H3-B02/core.md"): "7e532821f894e1355ec476e9b5c8b45b1bc8d4e9bae5dc34990b813c990c93ae",
        ("f3d6968592278b84d2b8b82fe331a3e3d2ccc8a4", ".orchestration/remaining-work/prompts/H3-B02/overlay.json"): "8f2450269563cd29e5dca9146847b450b5eb9fc92afab18d37465266b4be25b3",
        ("54297577c6f8c18a8e7636ac53beb016af98d3ff", ".orchestration/remaining-work/runs/H3-B01/evidence.json"): "0183d6fe8866e9bf57032c438f7d263b5b7634358c00039458d7ee76355cba2f",
        ("a0936efd6a53cbca230ba45f68f720f8e05457e3", ".orchestration/remaining-work/runs/H3-B02/run.json"): "2295961ec709ef87270ddb107e19d2b125336386acd29b0933e067e6d6921ba7",
        ("45b22d6a17f41cd1683dd20b2a2a4d344986ed55", ".orchestration/remaining-work/prompts/H3-C03/core.json"): "59924210bcd5ab2c5931d5a8fa11fb4893119e2bbf032376f975215d9a451daf",
        ("423607f4022fdfb2df2cf576352b18fb01ad548d", ".orchestration/remaining-work/prompts/H3-C03/core.md"): "4acfcc8ba04c8f7dcf8c26ba3f6f6d9905204552302efec18651fdf7b287dc02",
    }
    before = {}
    for (commit, path), expected in historical.items():
        payload = subprocess.run(
            ["git", "-C", str(ROOT), "show", f"{commit}:{path}"],
            check=True,
            capture_output=True,
        ).stdout
        assert hashlib.sha256(payload).hexdigest() == expected, f"{commit}:{path}"
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
        before[path] = hashlib.sha256(payload).hexdigest()

    result = m.packet_preflight(repo, "H3-X01", overlay)

    assert result["status"] == "PASS", result
    assert {
        path: hashlib.sha256((repo / path).read_bytes()).hexdigest()
        for path in before
    } == before


def test_packet_preflight_historical_ledger_does_not_authorize_unrelated_producer(tmp_path):
    m = load_mod()
    repo, overlay, _, _ = make_ledger_packet(
        tmp_path, task_id="H3-B01-ALIAS"
    )
    got = m.packet_preflight(repo, "H3-B01-ALIAS", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "DIRTY_BY_CONTRACT_DELTA"
    assert f"contract_fingerprint_mismatch:{CONTRACT_ID}" in got["problems"]


def test_packet_preflight_rejects_unsatisfied_dependency_state_before_build(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    atlas["nodes"].append({
        "id": "H3-Y01",
        "level": "H3",
        "title": "Y",
        "state": "PLANNED",
        "dependencies": [],
        "candidate_generation": None,
        "write_domain": ["src/y.py"],
        "consumed_contracts": [],
        "executor_mode": "PARALLEL_PORTFOLIO",
        "resource_class": "LIGHTWEIGHT_CPU_TEST",
        "prompt_core_ref": None,
        "prompt_core_sha256": None,
    })
    atlas["nodes"][0]["dependencies"] = [
        {"node_id": "H3-Y01", "kind": "HARD_BUILD_DEPENDENCY"}
    ]
    atlas_path.write_text(json.dumps(atlas))
    core_meta_path = repo / ".orchestration/remaining-work/prompts/H3-X01/core.json"
    core_meta = json.loads(core_meta_path.read_text())
    core_meta["prompt_core"]["dependencies"] = atlas["nodes"][0]["dependencies"]
    core_meta_path.write_text(json.dumps(core_meta))
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert "dependency_not_ready:H3-Y01:HARD_BUILD_DEPENDENCY" in got["problems"]


def test_packet_preflight_rejects_atlas_problem_missing_from_overlay(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    atlas["nodes"][0]["problem_ids"] = ["P-current"]
    atlas_path.write_text(json.dumps(atlas))
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert "problem_set_mismatch" in got["problems"]


def test_packet_preflight_rejects_resource_lease_drift(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    atlas["resource_leases"]["LIGHTWEIGHT_CPU_TEST"] = 8
    atlas_path.write_text(json.dumps(atlas))
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert "resource_lease_mismatch:LIGHTWEIGHT_CPU_TEST" in got["problems"]


def test_packet_preflight_prefers_fresh_origin_main_when_local_main_is_behind(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)
    local_main = git(repo, "rev-parse", "main").stdout.strip()
    tree = git(repo, "write-tree").stdout.strip()
    remote_main = subprocess.run(
        ["git", "-C", str(repo), "commit-tree", tree, "-p", local_main],
        input="remote metadata descendant\n",
        text=True,
        capture_output=True,
        check=True,
    ).stdout.strip()
    git(repo, "update-ref", "refs/remotes/origin/main", remote_main)
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "PASS"
    assert got["checks"]["current_main_ref"] == "origin/main"
    assert got["current_main_sha"] == remote_main


def test_workspace_preflight_rechecks_packet_state_after_worktree_creation(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    wt = tmp_path / "wt-recheck"
    git(repo, "worktree", "add", "-b", "execution/h3-x01", str(wt), base)
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    atlas["nodes"][0]["problem_ids"] = ["P-after-packet"]
    atlas_path.write_text(json.dumps(atlas))
    got = m.workspace_preflight(repo, "H3-X01", overlay, wt)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert "problem_set_mismatch" in got["problems"]


def _add_materializable_dependency(repo: Path, overlay: Path, base: str, *, candidate_sha: str | None = None):
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    if candidate_sha is None:
        tree = git(repo, "rev-parse", f"{base}^{{tree}}").stdout.strip()
        candidate_sha = subprocess.run(
            ["git", "-C", str(repo), "commit-tree", tree, "-p", base],
            input="dependency candidate\n",
            text=True,
            capture_output=True,
            check=True,
        ).stdout.strip()
    else:
        tree = "b" * 40
    dep = {
        "id": "H3-Y01",
        "level": "H3",
        "title": "Y",
        "state": "BUILD_GREEN",
        "dependencies": [],
        "candidate_generation": {
            "sha": candidate_sha,
            "tree": tree,
            "prompt_core_version": "y-core-v1",
            "overlay_version": "y-overlay-v1",
            "contract_fingerprints": {},
        },
        "problem_ids": [],
        "write_domain": ["src/y.py"],
        "consumed_contracts": [],
        "executor_mode": "PARALLEL_PORTFOLIO",
        "resource_class": "LIGHTWEIGHT_CPU_TEST",
        "prompt_core_ref": None,
        "prompt_core_sha256": None,
    }
    atlas["nodes"].append(dep)
    atlas["nodes"][0]["dependencies"] = [
        {"node_id": "H3-Y01", "kind": "HARD_BUILD_DEPENDENCY"}
    ]
    atlas_path.write_text(json.dumps(atlas))
    core_meta_path = repo / ".orchestration/remaining-work/prompts/H3-X01/core.json"
    core_meta = json.loads(core_meta_path.read_text())
    core_meta["prompt_core"]["dependencies"] = atlas["nodes"][0]["dependencies"]
    core_meta_path.write_text(json.dumps(core_meta))
    overlay_path = repo / overlay
    payload = json.loads(overlay_path.read_text())
    payload["dependency_heads"] = {"H3-Y01": candidate_sha}
    overlay_path.write_text(json.dumps(payload))
    return candidate_sha


def test_packet_preflight_rejects_dependency_commit_missing_locally(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    missing = "d" * 40
    _add_materializable_dependency(repo, overlay, base, candidate_sha=missing)
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert "dependency_commit_missing:H3-Y01" in got["problems"]


def test_workspace_preflight_requires_exact_dependency_head_materialized(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    dependency_sha = _add_materializable_dependency(repo, overlay, base)
    wt = tmp_path / "wt-dependency"
    git(repo, "worktree", "add", "-b", "execution/h3-x01", str(wt), base)

    before = m.workspace_preflight(repo, "H3-X01", overlay, wt)
    assert before["status"] == "FAIL"
    assert before["recommended_state"] == "STALE_IN_FLIGHT"
    assert "dependency_not_materialized:H3-Y01" in before["problems"]

    git(wt, "merge", "--no-ff", "--no-edit", dependency_sha)
    after = m.workspace_preflight(repo, "H3-X01", overlay, wt)
    assert after["status"] == "PASS"
    assert after["checks"]["dependency_materialization"] == {"H3-Y01": dependency_sha}


def _promote_fixture_to_verify(repo: Path, candidate_sha: str):
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    atlas["nodes"][0]["state"] = "VERIFY_READY"
    atlas["nodes"][0]["candidate_generation"] = {
        "sha": candidate_sha,
        "tree": git(repo, "rev-parse", f"{candidate_sha}^{{tree}}").stdout.strip(),
        "prompt_core_version": "h3-x01-core-v1.0.0",
        "overlay_version": "x-overlay-v1",
        "contract_fingerprints": {"contract_x": "a" * 40},
    }
    atlas_path.write_text(json.dumps(atlas))


def _make_diverged_verify_topology(repo: Path, overlay: Path, initial_base: str):
    """Build canonical-main/base and candidate histories with a shared ancestor."""
    # The overlay base is advanced on canonical main, while a dependency and
    # its candidate are committed on a sibling history from the shared ancestor.
    (repo / "src/task.py").write_text("VALUE=2\n")
    git(repo, "add", "src/task.py")
    git(repo, "commit", "-m", "canonical main overlay base")
    overlay_base = git(repo, "rev-parse", "HEAD").stdout.strip()

    dependency_tree = git(repo, "rev-parse", f"{initial_base}^{{tree}}").stdout.strip()
    dependency_sha = subprocess.run(
        ["git", "-C", str(repo), "commit-tree", dependency_tree, "-p", initial_base],
        input="dependency candidate\n",
        text=True,
        capture_output=True,
        check=True,
    ).stdout.strip()
    candidate_sha = subprocess.run(
        ["git", "-C", str(repo), "commit-tree", dependency_tree, "-p", dependency_sha],
        input="verify candidate\n",
        text=True,
        capture_output=True,
        check=True,
    ).stdout.strip()

    dependency = {
        "id": "H3-Y01",
        "level": "H3",
        "title": "Y",
        "state": "BUILD_GREEN",
        "dependencies": [],
        "candidate_generation": {
            "sha": dependency_sha,
            "tree": dependency_tree,
            "prompt_core_version": "y-core-v1",
            "overlay_version": "y-overlay-v1",
            "contract_fingerprints": {},
        },
        "problem_ids": [],
        "write_domain": ["src/y.py"],
        "consumed_contracts": [],
        "executor_mode": "PARALLEL_PORTFOLIO",
        "resource_class": "LIGHTWEIGHT_CPU_TEST",
        "prompt_core_ref": None,
        "prompt_core_sha256": None,
    }
    dependency_edge = [{"node_id": "H3-Y01", "kind": "HARD_BUILD_DEPENDENCY"}]
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    atlas["nodes"][0]["dependencies"] = dependency_edge
    atlas["nodes"].append(dependency)
    atlas_path.write_text(json.dumps(atlas))

    core_meta_path = repo / ".orchestration/remaining-work/prompts/H3-X01/core.json"
    core_meta = json.loads(core_meta_path.read_text())
    core_meta["prompt_core"]["dependencies"] = dependency_edge
    core_meta_path.write_text(json.dumps(core_meta))

    payload = json.loads((repo / overlay).read_text())
    payload["base_sha"] = overlay_base
    payload["dependency_heads"] = {"H3-Y01": dependency_sha}
    (repo / overlay).write_text(json.dumps(payload))
    _promote_fixture_to_verify(repo, candidate_sha)

    # Persist only launch-control metadata on canonical main after the frozen base.
    git(repo, "add", ".orchestration/remaining-work")
    git(repo, "commit", "-m", "record verify candidate metadata")
    return overlay_base, dependency_sha, candidate_sha


def test_workspace_preflight_verify_accepts_detached_exact_candidate(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    _promote_fixture_to_verify(repo, base)
    wt = tmp_path / "wt-verify-exact"
    git(repo, "worktree", "add", "--detach", str(wt), base)
    got = m.workspace_preflight(repo, "H3-X01", overlay, wt)
    assert got["status"] == "PASS"
    assert got["lane"] == "VERIFY"
    assert got["head_sha"] == base
    assert got["checks"]["candidate_generation"] == base


def test_workspace_preflight_verify_accepts_exact_candidate_diverged_from_overlay_base(tmp_path):
    m = load_mod()
    repo, overlay, initial_base = make_packet_repo(tmp_path)
    overlay_base, dependency_sha, candidate_sha = _make_diverged_verify_topology(
        repo, overlay, initial_base
    )

    assert git(repo, "merge-base", "--is-ancestor", overlay_base, "main", check=False).returncode == 0
    assert git(repo, "merge-base", "--is-ancestor", candidate_sha, overlay_base, check=False).returncode != 0
    assert git(repo, "merge-base", "--is-ancestor", dependency_sha, candidate_sha, check=False).returncode == 0

    wt = tmp_path / "wt-verify-diverged-exact"
    git(repo, "worktree", "add", "--detach", str(wt), candidate_sha)
    got = m.workspace_preflight(repo, "H3-X01", overlay, wt)

    assert got["status"] == "PASS", got
    assert got["lane"] == "VERIFY"
    assert got["head_sha"] == candidate_sha
    assert got["checks"]["candidate_generation"] == candidate_sha
    assert got["checks"]["dependency_materialization"] == {"H3-Y01": dependency_sha}


def test_workspace_preflight_verify_rejects_exact_candidate_missing_dependency_ancestry(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    dependency_sha = _add_materializable_dependency(repo, overlay, base)
    _promote_fixture_to_verify(repo, base)
    wt = tmp_path / "wt-verify-missing-dependency"
    git(repo, "worktree", "add", "--detach", str(wt), base)

    got = m.workspace_preflight(repo, "H3-X01", overlay, wt)

    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "STALE_IN_FLIGHT"
    assert f"dependency_not_materialized:H3-Y01" in got["problems"]
    assert dependency_sha != base


def _create_sibling_commit(repo: Path, base: str) -> str:
    tree = git(repo, "rev-parse", f"{base}^{{tree}}").stdout.strip()
    return subprocess.run(
        ["git", "-C", str(repo), "commit-tree", tree],
        input="sibling candidate\n",
        text=True,
        capture_output=True,
        check=True,
    ).stdout.strip()


def test_workspace_preflight_build_still_requires_overlay_base_ancestry(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    sibling = _create_sibling_commit(repo, base)
    wt = tmp_path / "wt-build-wrong-base"
    git(repo, "worktree", "add", "-b", "execution/h3-x01", str(wt), sibling)

    got = m.workspace_preflight(repo, "H3-X01", overlay, wt)

    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "STALE_IN_FLIGHT"
    assert "workspace_head_not_descendant_of_base" in got["problems"]


def test_workspace_preflight_repair_still_requires_overlay_base_ancestry(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    sibling = _create_sibling_commit(repo, base)
    atlas_path = repo / ".orchestration/remaining-work/atlas/atlas.json"
    atlas = json.loads(atlas_path.read_text())
    atlas["nodes"][0]["state"] = "REPAIRING"
    atlas["nodes"][0]["candidate_generation"] = {"sha": sibling}
    atlas_path.write_text(json.dumps(atlas))
    wt = tmp_path / "wt-repair-wrong-base"
    git(repo, "worktree", "add", "-b", "execution/h3-x01", str(wt), sibling)

    got = m.workspace_preflight(repo, "H3-X01", overlay, wt)

    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "STALE_IN_FLIGHT"
    assert "workspace_head_not_descendant_of_base" in got["problems"]


def test_workspace_preflight_verify_rejects_noncandidate_head(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    _promote_fixture_to_verify(repo, base)
    wrong = git(repo, "rev-parse", "HEAD").stdout.strip()
    assert wrong != base
    wt = tmp_path / "wt-verify-wrong"
    git(repo, "worktree", "add", "--detach", str(wt), wrong)
    got = m.workspace_preflight(repo, "H3-X01", overlay, wt)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "STALE_IN_FLIGHT"
    assert "verify_head_not_exact_candidate" in got["problems"]


def _call_g02_preflight(m, repo, overlay, matrix_path, binding):
    return m.packet_preflight(
        repo,
        "H3-G02",
        overlay,
        convergence_matrix_path=matrix_path,
        convergence_matrix_binding=binding,
    )


def test_g02_packet_preflight_accepts_exact_matrix_binding(tmp_path, g01_matrix_fixture):
    m = load_mod()
    document = write_g01_matrix(g01_matrix_fixture)
    repo, overlay, _, matrix_path = make_g02_packet_repo(tmp_path, g01_matrix_fixture)

    got = _call_g02_preflight(
        m, repo, overlay, matrix_path, g02_matrix_binding(document)
    )

    assert got["status"] == "PASS", got
    assert got["checks"]["g02_convergence_matrix"] == document["matrix_digest"]


def test_g02_workspace_preflight_reuses_the_exact_matrix_binding(tmp_path, g01_matrix_fixture):
    m = load_mod()
    document = write_g01_matrix(g01_matrix_fixture)
    repo, overlay, _, matrix_path = make_g02_packet_repo(tmp_path, g01_matrix_fixture)

    got = m.workspace_preflight(
        repo,
        "H3-G02",
        overlay,
        tmp_path / "not-created-worktree",
        convergence_matrix_path=matrix_path,
        convergence_matrix_binding=g02_matrix_binding(document),
    )

    assert got["status"] == "FAIL"
    assert got["problems"] == ["worktree_missing"]


def test_g02_packet_preflight_rejects_missing_matrix(tmp_path, g01_matrix_fixture):
    m = load_mod()
    write_g01_matrix(g01_matrix_fixture)
    repo, overlay, _, _ = make_g02_packet_repo(tmp_path, g01_matrix_fixture)

    got = m.packet_preflight(repo, "H3-G02", overlay)

    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert any("matrix" in problem.lower() for problem in got["problems"])


@pytest.mark.parametrize(
    ("mutation", "problem_fragment"),
    [
        (lambda binding: binding["$binding"].update(matrix_digest="0" * 64), "MATRIX_DIGEST"),
        (lambda binding: binding["H3-A07"].update(candidate_sha="0" * 40), "CANDIDATE_BINDING"),
        (lambda binding: binding["H3-A07"].update(tree_sha="0" * 40), "CANDIDATE_BINDING"),
        (lambda binding: binding["$binding"].update(root_task_ids=list(reversed(binding["$binding"]["root_task_ids"]))), "ROOT_BINDING"),
        (lambda binding: binding["H3-A07"].update(candidate_generation="newer-generation"), "CANDIDATE_GENERATION"),
    ],
    ids=["digest", "root-sha", "root-tree", "root-order", "root-generation"],
)
def test_g02_packet_preflight_refuses_changed_matrix_binding_before_writer(
    tmp_path, g01_matrix_fixture, mutation, problem_fragment
):
    m = load_mod()
    document = write_g01_matrix(g01_matrix_fixture)
    repo, overlay, _, matrix_path = make_g02_packet_repo(tmp_path, g01_matrix_fixture)
    binding = g02_matrix_binding(document)
    mutation(binding)
    head_before = git(repo, "rev-parse", "HEAD").stdout.strip()
    status_before = git(repo, "status", "--porcelain").stdout

    got = _call_g02_preflight(
        m, repo, overlay, matrix_path, binding
    )

    assert got["status"] == "FAIL", got
    assert got["recommended_state"] in {"BLOCKED", "STALE_IN_FLIGHT"}
    assert any(problem_fragment in problem for problem in got["problems"])
    assert git(repo, "rev-parse", "HEAD").stdout.strip() == head_before
    assert git(repo, "status", "--porcelain").stdout == status_before


def test_g02_packet_preflight_refuses_substituted_selection_manifest_before_writer(
    tmp_path, g01_matrix_fixture
):
    m = load_mod()
    document = write_g01_matrix(g01_matrix_fixture)
    repo, overlay, _, matrix_path = make_g02_packet_repo(tmp_path, g01_matrix_fixture)
    binding = g02_matrix_binding(document)
    binding["$binding"]["selection_manifest_ref"]["sha256"] = "f" * 64
    head_before = git(repo, "rev-parse", "HEAD").stdout.strip()
    status_before = git(repo, "status", "--porcelain").stdout

    got = _call_g02_preflight(m, repo, overlay, matrix_path, binding)

    assert got["status"] == "FAIL", got
    assert got["recommended_state"] in {"BLOCKED", "STALE_IN_FLIGHT"}
    assert any("SELECTION_MANIFEST" in problem for problem in got["problems"])
    assert git(repo, "rev-parse", "HEAD").stdout.strip() == head_before
    assert git(repo, "status", "--porcelain").stdout == status_before


def test_g02_packet_preflight_refuses_moved_approved_target_before_writer(tmp_path, g01_matrix_fixture):
    m = load_mod()
    document = write_g01_matrix(g01_matrix_fixture)
    repo, overlay, _, matrix_path = make_g02_packet_repo(tmp_path, g01_matrix_fixture)
    moved = git(
        repo,
        "commit-tree",
        document["candidates"][0]["tree_sha"],
        "-p",
        g01_matrix_fixture["base_sha"],
        check=False,
    )
    assert moved.returncode == 0, moved.stderr
    git(repo, "update-ref", "refs/heads/synthetic-target", moved.stdout.strip())
    target_before = git(repo, "rev-parse", "refs/heads/synthetic-target").stdout.strip()
    head_before = git(repo, "rev-parse", "HEAD").stdout.strip()
    status_before = git(repo, "status", "--porcelain").stdout

    got = _call_g02_preflight(m, repo, overlay, matrix_path, g02_matrix_binding(document))

    assert got["status"] == "FAIL", got
    assert got["recommended_state"] == "STALE_IN_FLIGHT"
    assert any("APPROVED_TARGET_MOVED" in problem for problem in got["problems"])
    assert git(repo, "rev-parse", "HEAD").stdout.strip() == head_before
    assert git(repo, "rev-parse", "refs/heads/synthetic-target").stdout.strip() == target_before
    assert git(repo, "status", "--porcelain").stdout == status_before


def test_non_g02_packet_preflight_keeps_existing_outcome_without_matrix(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path)

    got = m.packet_preflight(repo, "H3-X01", overlay)

    assert got["status"] == "PASS", got
    assert "g02_convergence_matrix" not in got["checks"]
