#!/usr/bin/env python3
"""Deterministic registry/Frozen Core/Atlas audit for scoped locator activation."""
from __future__ import annotations
import hashlib
import json
import subprocess
from pathlib import Path

BASE = "113f3597d772d9eeecb2ddbea22cc794e23d4e6b"
SOURCE_COMMIT = BASE
SOURCE_PATH = "docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md"
CONTRACT_ID = "locator_source_observation_semantics_v1"
FINGERPRINT = "8dcbaaff709457652c9bc46ccf627f3854ae4f66"
CANONICAL = "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"
TARGETS = {
    "H3-C02": ("h3-c02-core-v1.0.2", ".orchestration/remaining-work/prompts/H3-C02/v1.0.2/core.md", "DIRTY_BY_CONTRACT_DELTA"),
    "H3-C03": ("h3-c03-core-v1.0.2", ".orchestration/remaining-work/prompts/H3-C03/v1.0.2/core.md", "DIRTY_BY_CONTRACT_DELTA"),
    "H3-C04": ("h3-c04-core-v1.0.1", ".orchestration/remaining-work/prompts/H3-C04/v1.0.1/core.md", "PLANNED"),
    "H3-C05": ("h3-c05-core-v1.0.3", ".orchestration/remaining-work/prompts/H3-C05/v1.0.3/core.md", "PLANNED"),
}
E_BOUNDARY = {"H3-E01", "H3-E04", "H3-E05"}
EVIDENCE = Path(".orchestration/remaining-work/reconciliation/locator-contract-activation-m2-5-20261004")


def load(path: str | Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, text=True, capture_output=True).stdout.strip()


def base_json(path: str):
    return json.loads(subprocess.run(["git", "show", f"{BASE}:{path}"], check=True, text=True, capture_output=True).stdout)


def sha(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


assertion_count = 0

def check(condition: bool, label: str):
    global assertion_count
    assertion_count += 1
    if not condition:
        raise AssertionError(label)

registry_path = ".orchestration/remaining-work/atlas/contract-registry.json"
atlas_path = ".orchestration/remaining-work/atlas/atlas.json"
index_path = ".orchestration/remaining-work/prompts/index.json"
registry = load(registry_path)
atlas = load(atlas_path)
index = load(index_path)
base_registry = base_json(registry_path)
base_atlas = base_json(atlas_path)
base_index = base_json(index_path)
reg_entries = registry["entries"]
scoped_entries = [e for e in reg_entries if e.get("id") == CONTRACT_ID]
check(len(scoped_entries) == 1, "registry has exactly one scoped entry")
scoped = scoped_entries[0]
check(scoped == {"id": CONTRACT_ID, "fingerprint": FINGERPRINT, "kind": "GIT_BLOB", "source": f"{SOURCE_PATH}@{SOURCE_COMMIT}"}, "scoped registry entry exact")
check(sum(1 for e in reg_entries if e.get("source") == f"{SOURCE_PATH}@{SOURCE_COMMIT}") == 1, "scoped immutable source identity is unique")
check(git("rev-parse", f"{SOURCE_COMMIT}:{SOURCE_PATH}") == FINGERPRINT, "registry source resolves to exact source blob")
check(git("hash-object", SOURCE_PATH) == FINGERPRINT, "working normative source has exact blob")

old_canonical = next(e for e in base_registry["entries"] if e.get("id") == "canonical_contracts")
new_canonical = next(e for e in reg_entries if e.get("id") == "canonical_contracts")
check(old_canonical == new_canonical, "canonical_contracts registry entry byte-semantic identity preserved")
check(new_canonical["fingerprint"] == CANONICAL, "canonical_contracts registry pin unchanged")
check(atlas["contract_registry"]["canonical_contracts"] == CANONICAL, "Atlas global canonical pin unchanged")
check(atlas["contract_registry"][CONTRACT_ID] == FINGERPRINT, "Atlas registry map contains exact scoped pin")

nodes = {n["id"]: n for n in atlas["nodes"]}
base_nodes = {n["id"]: n for n in base_atlas["nodes"]}
index_rows = {e["task_id"]: e for e in index["entries"]}
base_index_rows = {e["task_id"]: e for e in base_index["entries"]}
checks = 0
seen_consumers = []
for task, (version, core_ref, state) in TARGETS.items():
    node = nodes[task]
    meta = load(Path(core_ref).with_name("core.json"))
    core = meta["prompt_core"]
    digest = sha(core_ref)
    check(Path(core_ref).read_text().startswith(f"# {task} — Frozen Core {version}\n"), f"{task} markdown title matches successor version")
    predecessor_dir = {"H3-C02":"v1.0.1", "H3-C03":"v1.0.1", "H3-C04":None, "H3-C05":"v1.0.2"}[task]
    predecessor_root = Path(".orchestration/remaining-work/prompts") / task
    predecessor_json_path = str((predecessor_root / predecessor_dir / "core.json") if predecessor_dir else (predecessor_root / "core.json"))
    old_meta = base_json(predecessor_json_path)
    normalized_meta = json.loads(json.dumps(meta))
    normalized_core = normalized_meta["prompt_core"]
    old_core = old_meta["prompt_core"]
    normalized_core["version"] = old_core["version"]
    normalized_core["sha256"] = old_core["sha256"]
    normalized_core["consumed_contracts"] = [x for x in normalized_core["consumed_contracts"] if x.get("id") != CONTRACT_ID]
    check(normalized_meta == old_meta, f"{task} all unrelated Frozen Core JSON metadata preserved")
    check(meta["task_id"] == task and core["version"] == version, f"{task} exact core identity")
    check(core["sha256"] == digest, f"{task} metadata markdown SHA256")
    check(node["prompt_core_ref"] == core_ref and node["prompt_core_sha256"] == digest, f"{task} Atlas core binding")
    check(core["consumed_contracts"] == node["consumed_contracts"], f"{task} Atlas/core consumed contract equality")
    consumer = [x for x in core["consumed_contracts"] if x.get("id") == CONTRACT_ID]
    check(consumer == [{"id": CONTRACT_ID, "fingerprint": FINGERPRINT}], f"{task} scoped contract exact")
    prior = [x for x in base_nodes[task]["consumed_contracts"] if x.get("id") != CONTRACT_ID]
    current = [x for x in core["consumed_contracts"] if x.get("id") != CONTRACT_ID]
    check(current == prior, f"{task} unrelated consumed contracts preserved in core")
    prior_atlas = [x for x in base_nodes[task]["consumed_contracts"] if x.get("id") != CONTRACT_ID]
    check([x for x in node["consumed_contracts"] if x.get("id") != CONTRACT_ID] == prior_atlas, f"{task} unrelated consumed contracts preserved in Atlas")
    row = index_rows[task]
    check(row["version"] == version and row["core_ref"] == core_ref and row["sha256"] == digest and row["metadata_ref"] == str(Path(core_ref).with_name("core.json")), f"{task} prompt-index exact binding")
    check(row["atlas_state"] == state == node["state"], f"{task} prompt-index/Atlas disposition")
    check(node["candidate_generation"] is None, f"{task} no candidate carried across contract delta")
    if task == "H3-C03":
        v3 = [x for x in core["consumed_contracts"] if x.get("id") == "persistent_index_indexer"]
        check(v3 == [{"id": "persistent_index_indexer", "fingerprint": "8400a3fb52945a539995b041f72f1c1370f64d40"}], "C03 persistent indexer V3 preserved")
        ledger_path = ".orchestration/remaining-work/atlas/contract-transition-ledger.json"
        ledger = load(ledger_path)
        ledger_base = base_json(ledger_path)
        check(ledger == ledger_base, "Task11-13 persistent-indexer transition ledger unchanged")
        final_edge = next(e for e in ledger["edges"] if e.get("ordinal") == 2)
        check(final_edge["result_fingerprint"] == "8400a3fb52945a539995b041f72f1c1370f64d40", "Task12 V3 ledger edge retained")
        check(final_edge["producer_task_id"] == "H3-B02", "Task12 V3 producer retained")
    seen_consumers.append(task)
    checks += 1

all_core_consumers = []
for path in Path(".orchestration/remaining-work/prompts").rglob("core.json"):
    metadata = load(path)
    core = metadata.get("prompt_core", {})
    if any(x.get("id") == CONTRACT_ID for x in core.get("consumed_contracts", [])):
        all_core_consumers.append(metadata.get("task_id"))
check(sorted(all_core_consumers) == sorted(TARGETS), "exactly four and only four cores consume scoped contract")

# Only the four authorized prompt-index rows change.
for task in TARGETS:
    base_index_rows.pop(task)
    index_rows.pop(task)
check(index_rows == base_index_rows, "unrelated prompt-index rows unchanged")

# All nodes outside C02-C05 are preserved exactly; this includes E-boundary and historical VERIFIED nodes.
for task, old_node in base_nodes.items():
    if task not in TARGETS:
        check(nodes[task] == old_node, f"unrelated Atlas node unchanged: {task}")
for task in E_BOUNDARY:
    check(nodes[task] == base_nodes[task], f"E-boundary node unchanged: {task}")
    check(not any(x.get("id") == CONTRACT_ID for x in nodes[task]["consumed_contracts"]), f"E-boundary no conformance claim: {task}")
verified_ids = [task for task, n in base_nodes.items() if n.get("state") == "VERIFIED" and task not in TARGETS]
for task in verified_ids:
    check(nodes[task] == base_nodes[task], f"historical VERIFIED node unchanged: {task}")

# Cross-check disposition evidence, including C02 candidate identity and tree.
recon = load(EVIDENCE / "activation-reconciliation.json")
old_candidate = recon["node_dispositions"]["H3-C02"]["prior_candidate"]
check(old_candidate["sha"] == "33cfc22825970c1839e118a6f5769b593587245c", "C02 historical candidate SHA retained")
check(old_candidate["tree"] == "838bed612685bf6a3de0dd769ff0fe1025ad51ed", "C02 historical candidate tree retained")
check(recon["node_dispositions"]["H3-C02"]["predecessor_core"] == "h3-c02-core-v1.0.1", "C02 predecessor core retained")
check(recon["node_dispositions"]["H3-C02"]["state"] == nodes["H3-C02"]["state"], "C02 disposition evidence exact")
check(recon["node_dispositions"]["H3-C03"]["state"] == nodes["H3-C03"]["state"], "C03 disposition evidence exact")
check(recon["node_dispositions"]["H3-C04"]["state"] == nodes["H3-C04"]["state"], "C04 disposition evidence exact")
check(recon["node_dispositions"]["H3-C05"]["state"] == nodes["H3-C05"]["state"], "C05 disposition evidence exact")

report = {
    "schema_version": "locator-contract-activation-equality-audit.v1",
    "status": "PASS",
    "base_source_head": BASE,
    "source_commit": SOURCE_COMMIT,
    "source_path": SOURCE_PATH,
    "source_blob": git("rev-parse", f"{SOURCE_COMMIT}:{SOURCE_PATH}"),
    "contract_id": CONTRACT_ID,
    "contract_fingerprint": FINGERPRINT,
    "global_canonical_contracts_pin": CANONICAL,
    "consumer_tasks": sorted(all_core_consumers),
    "successor_cores": {
        task: {"version": TARGETS[task][0], "core_ref": TARGETS[task][1], "sha256": sha(TARGETS[task][1]), "state": nodes[task]["state"]}
        for task in TARGETS
    },
    "c03_indexer_v3": "8400a3fb52945a539995b041f72f1c1370f64d40",
    "e_boundary_untouched": sorted(E_BOUNDARY),
    "historical_verified_node_count_unchanged": len(verified_ids),
    "c02_prior_candidate": {"sha": old_candidate["sha"], "tree": old_candidate["tree"], "predecessor_core": "h3-c02-core-v1.0.1", "current_candidate_generation": None},
    "assertions_passed": assertion_count,
}
out = EVIDENCE / "equality-audit.json"
out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, indent=2))
