from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from gate0.canonical_json import canonical_bytes

GIT_BLOB = re.compile(r"^([0-9a-f]{40})$")
GIT_COMMIT = GIT_BLOB
LEDGER_CONTRACT_ID = "persistent_index_indexer"
LEDGER_SOURCE_PATH = "experiments/persistent_local_index/indexer.py"
LEDGER_GENESIS_COMMIT = "0f5b2c22965870578a4f57bd5fdcf84569c07a89"
LEDGER_GENESIS_TREE = "6f90ab49e1ecea10b2f416e047891f594e17f447"
LEDGER_V1_BLOB = "b61db24259cf53f76b687ea572c24bee0037295b"
LEDGER_SNAPSHOT_PATH = ".orchestration/remaining-work/atlas/contract-transition-ledger.json"


def canonical_transition_ledger_bytes(ledger: dict) -> bytes:
    """Serialize a transition ledger with canonical object keys and ordered arrays."""
    return canonical_bytes(ledger)


def transition_ledger_digest(ledger: dict) -> str:
    """Hash the canonical ledger payload, excluding its self-referential digest."""
    payload = {key: value for key, value in ledger.items() if key != "digest"}
    return hashlib.sha256(canonical_transition_ledger_bytes(payload)).hexdigest()


def _field(value: dict, *names: str) -> Any:
    for name in names:
        if name in value:
            return value[name]
    return None


def _git_object_text(root: Path, expression: str) -> str | None:
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--verify", expression],
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def _snapshot_from_git(root: Path, commit: str) -> dict | None:
    if not GIT_COMMIT.fullmatch(commit):
        return None
    result = subprocess.run(
        ["git", "-C", str(root), "show", f"{commit}:{LEDGER_SNAPSHOT_PATH}"],
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    try:
        snapshot = json.loads(result.stdout)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return snapshot if isinstance(snapshot, dict) else None


def _history_is_append_only(root: Path, ledger: dict) -> bool:
    sequence = ledger.get("sequence")
    previous = ledger.get("previous_snapshot")
    if sequence == 1:
        return previous is None
    if not isinstance(sequence, int) or sequence < 2 or not isinstance(previous, dict):
        return False
    commit = _field(previous, "commit_sha", "commit")
    expected_digest = previous.get("digest")
    if not isinstance(commit, str) or not GIT_COMMIT.fullmatch(commit):
        return False
    snapshot = _snapshot_from_git(root, commit)
    if snapshot is None or snapshot.get("sequence") != sequence - 1:
        return False
    try:
        actual_digest = transition_ledger_digest(snapshot)
    except (AttributeError, TypeError, ValueError):
        return False
    if actual_digest != expected_digest or snapshot.get("digest") != expected_digest:
        return False
    old_edges = snapshot.get("edges")
    new_edges = ledger.get("edges")
    return (
        isinstance(old_edges, list)
        and isinstance(new_edges, list)
        and len(new_edges) >= len(old_edges)
        and new_edges[: len(old_edges)] == old_edges
        and snapshot.get("baseline") == ledger.get("baseline")
    )


def validate_transition_ledger(
    root: Path,
    ledger: dict,
    registry_by_id: dict[str, dict],
    atlas_by_id: dict[str, dict],
) -> list[str]:
    """Validate the fixed baseline, ordered continuity, one registry tip, and snapshot history."""
    errors: list[str] = []
    if not isinstance(ledger, dict):
        return ["ledger_baseline_invalid"]

    baseline = ledger.get("baseline")
    anchor = ledger.get("genesis_anchor")
    if not isinstance(baseline, dict) or not isinstance(anchor, dict):
        errors.append("ledger_baseline_invalid")
        return errors
    if (
        ledger.get("contract_id") != LEDGER_CONTRACT_ID
        or _field(anchor, "commit_sha", "commit") != LEDGER_GENESIS_COMMIT
        or _field(anchor, "tree_sha", "tree") != LEDGER_GENESIS_TREE
        or baseline.get("contract_id", LEDGER_CONTRACT_ID) != LEDGER_CONTRACT_ID
        or baseline.get("kind") != "GIT_BLOB"
        or baseline.get("fingerprint") != LEDGER_V1_BLOB
        or _field(baseline, "source_path", "source") != LEDGER_SOURCE_PATH
        or _field(baseline, "commit_sha", "commit") != LEDGER_GENESIS_COMMIT
        or _field(baseline, "tree_sha", "tree") != LEDGER_GENESIS_TREE
        or _field(baseline, "blob_sha", "blob") != LEDGER_V1_BLOB
    ):
        errors.append("ledger_baseline_invalid")

    edges = ledger.get("edges")
    if not isinstance(edges, list) or not edges:
        errors.append("ledger_edge_missing")
        edges = []
    ordinals = [edge.get("ordinal") if isinstance(edge, dict) else None for edge in edges]
    if ordinals != list(range(1, len(edges) + 1)):
        errors.append("ledger_ordinal_invalid")
        if not ordinals or ordinals[0] != 1 or any(
            not isinstance(ordinal, int) or ordinal != index
            for index, ordinal in enumerate(ordinals, start=1)
        ):
            errors.append("ledger_edge_missing")

    prior_result = baseline.get("fingerprint")
    for edge in edges:
        if not isinstance(edge, dict):
            errors.append("ledger_predecessor_mismatch")
            continue
        predecessor = edge.get("predecessor_fingerprint")
        if predecessor != prior_result:
            errors.append("ledger_predecessor_mismatch")
        if edge.get("contract_id", LEDGER_CONTRACT_ID) != LEDGER_CONTRACT_ID:
            errors.append("ledger_baseline_invalid")
        prior_result = edge.get("result_fingerprint")

    if edges and isinstance(edges[-1], dict):
        registry = registry_by_id.get(LEDGER_CONTRACT_ID)
        tip = edges[-1].get("result_fingerprint")
        if not isinstance(registry, dict) or registry.get("fingerprint") != tip:
            errors.append("ledger_predecessor_mismatch")
        else:
            source = registry.get("source")
            edge = edges[-1]
            candidate = _field(edge, "candidate_commit_sha", "candidate_commit")
            if source != f"{LEDGER_SOURCE_PATH}@{candidate}":
                errors.append("ledger_predecessor_mismatch")
            producer = _field(edge, "producer_task_id", "producer_task")
            node = atlas_by_id.get(producer) if isinstance(producer, str) else None
            candidate_generation = node.get("candidate_generation") if isinstance(node, dict) else None
            if not isinstance(candidate_generation, dict) or candidate_generation.get("sha") != candidate:
                errors.append("ledger_predecessor_mismatch")

    if ledger.get("sequence") == 1:
        if ledger.get("previous_snapshot") is not None:
            errors.append("ledger_history_rewrite")
    elif not _history_is_append_only(root, ledger):
        errors.append("ledger_history_rewrite")

    return list(dict.fromkeys(errors))


def _candidate_blob(root: Path, candidate_sha: str, entry: dict) -> str | None:
    """Resolve a contract's exact source blob only when provenance pins this candidate."""
    source = entry.get("source")
    if not isinstance(source, str) or "@" not in source:
        return None
    path, revision = source.rsplit("@", 1)
    if revision != candidate_sha or not path or path.startswith("/") or ".." in Path(path).parts:
        return None
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--verify", f"{candidate_sha}:{path}"],
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    blob = result.stdout.strip()
    return blob if GIT_BLOB.fullmatch(blob) else None


def authorized_self_transition(
    root: Path,
    node: dict,
    contract: dict,
    current_fingerprint: str | None,
    registry_by_id: dict,
) -> bool:
    """Allow a producer's historical input only for its exact registered output blob."""
    contract_id = contract.get("id")
    old_fingerprint = contract.get("fingerprint")
    if node.get("state") not in {"BUILD_GREEN", "VERIFY_READY", "VERIFYING", "VERIFIED"}:
        return False
    candidate = node.get("candidate_generation")
    if not isinstance(candidate, dict):
        return False
    candidate_sha = candidate.get("sha")
    if not isinstance(candidate_sha, str) or not GIT_BLOB.fullmatch(candidate_sha):
        return False

    consumed = {
        item.get("id"): item.get("fingerprint")
        for item in node.get("consumed_contracts", [])
        if isinstance(item, dict)
    }
    historical = candidate.get("contract_fingerprints")
    if not isinstance(historical, dict) or historical != consumed:
        return False
    if historical.get(contract_id) != old_fingerprint:
        return False

    produced = {
        item.get("id"): item.get("fingerprint")
        for item in node.get("produced_contracts", [])
        if isinstance(item, dict)
    }
    new_fingerprint = produced.get(contract_id)
    if not isinstance(new_fingerprint, str) or new_fingerprint != current_fingerprint:
        return False

    registry_entry = registry_by_id.get(contract_id)
    if not isinstance(registry_entry, dict):
        return False
    if registry_entry.get("kind") != "GIT_BLOB" or registry_entry.get("fingerprint") != new_fingerprint:
        return False
    candidate_blob = _candidate_blob(root, candidate_sha, registry_entry)
    return candidate_blob is not None and candidate_blob == new_fingerprint


def produced_blob_mismatches(root: Path, node: dict, registry_by_id: dict) -> list[str]:
    """Return output IDs whose candidate-pinned GIT_BLOB provenance disagrees with their claim."""
    candidate = node.get("candidate_generation")
    if not isinstance(candidate, dict) or not isinstance(candidate.get("sha"), str):
        return []
    mismatches = []
    for item in node.get("produced_contracts", []):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            continue
        registry_entry = registry_by_id.get(item["id"])
        if not isinstance(registry_entry, dict) or registry_entry.get("kind") != "GIT_BLOB":
            continue
        source = registry_entry.get("source")
        source_revision = source.rsplit("@", 1)[-1] if isinstance(source, str) and "@" in source else None
        if source_revision != candidate["sha"]:
            mismatches.append(item["id"])
            continue
        candidate_blob = _candidate_blob(root, candidate["sha"], registry_entry)
        if candidate_blob is None or candidate_blob != item.get("fingerprint"):
            mismatches.append(item["id"])
    return mismatches
