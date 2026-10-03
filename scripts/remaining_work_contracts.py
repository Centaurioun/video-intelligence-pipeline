from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path

from gate0.canonical_json import canonical_bytes

GIT_BLOB = re.compile(r"^([0-9a-f]{40})$")


def canonical_transition_ledger_bytes(ledger: dict) -> bytes:
    """Serialize a transition ledger with canonical object keys and ordered arrays."""
    return canonical_bytes(ledger)


def transition_ledger_digest(ledger: dict) -> str:
    """Hash the canonical ledger payload, excluding its self-referential digest."""
    payload = {key: value for key, value in ledger.items() if key != "digest"}
    return hashlib.sha256(canonical_transition_ledger_bytes(payload)).hexdigest()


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
