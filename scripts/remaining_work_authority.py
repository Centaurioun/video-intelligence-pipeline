from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

SHA256 = re.compile(r"^[0-9a-f]{64}$")
GIT_OID = re.compile(r"^[0-9a-f]{40}$")
H3_A04_ADOPTION_DOC = "docs/decisions/2026-10-26-h3-a04-option-b-owner-adoption-v101.md"
H3_A04_ADOPTION_STATUS = "ADOPTED — GOVERNING CONTRACT INTERPRETATION ONLY; TASK-6 IMPLEMENTATION NOT_AUTHORIZED"
H3_A04_V101_CORE_REF = ".orchestration/remaining-work/prompts/H3-A04/v1.0.1/core.md"
H3_A04_V101_CORE_SHA256 = "04e13d9659a389d3ee32e8de308aeebb86435c4c4c68da771745c136fcfdc2df"
H3_A04_V100_CORE_MD_REF = ".orchestration/remaining-work/prompts/H3-A04/core.md"
H3_A04_V100_CORE_JSON_REF = ".orchestration/remaining-work/prompts/H3-A04/core.json"
AUTHORITY_PATHS = {
    "task4_amendment": "docs/superpowers/specs/2026-10-02-g0-task4-post-task3-successor-amendment.md",
    "successor_spec": "docs/superpowers/specs/2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md",
    "successor_implementation_plan": "docs/superpowers/plans/2026-09-27-g0-v7-task9-projection-dataflow-successor-implementation-plan.md",
}


def _a04_adoption_files_match(root: Path, task: dict, core_digest: str) -> bool:
    """Verify the H3-A04 adoption document and v1.0.0 frozen core digests on disk."""
    decision_path = root / H3_A04_ADOPTION_DOC
    if not decision_path.is_file():
        return False
    decision_text = decision_path.read_text(encoding="utf-8")
    if H3_A04_ADOPTION_STATUS not in decision_text:
        return False
    if core_digest not in decision_text and H3_A04_V101_CORE_REF not in decision_text:
        return False

    v100_core_md = root / H3_A04_V100_CORE_MD_REF
    v100_core_json = root / H3_A04_V100_CORE_JSON_REF
    if not v100_core_md.is_file() or not v100_core_json.is_file():
        return False
    if hashlib.sha256(v100_core_md.read_bytes()).hexdigest() != task.get("core_md_sha256"):
        return False
    return hashlib.sha256(v100_core_json.read_bytes()).hexdigest() == task.get("core_json_sha256")


def _owner_adopted_planned_a04_contract_only(
    root: Path,
    node: dict,
    task: dict,
    prompt_core: dict,
    core_digest: str,
) -> bool:
    """Allow Owner-adopted contract-only PLANNED state for H3-A04 without Task-6 authorization."""
    if not isinstance(node, dict) or not isinstance(task, dict) or not isinstance(prompt_core, dict):
        return False
    if (
        node.get("id") != "H3-A04"
        or node.get("state") != "PLANNED"
        or node.get("candidate_generation") is not None
        or node.get("overlay_ref") is not None
    ):
        return False
    if (
        prompt_core.get("version") != "h3-a04-core-v1.0.1"
        or core_digest != H3_A04_V101_CORE_SHA256
    ):
        return False
    return _a04_adoption_files_match(root, task, core_digest)


def _load_authority_record(
    root: Path,
    node: dict,
) -> tuple[dict | None, str | None, str | None]:
    """Validate authority reference, path confinement, SHA-256 digest, and JSON payload."""
    ref = node.get("implementation_authorization_ref")
    if not isinstance(ref, dict):
        return None, None, "implementation_authorization_ref_missing"
    rel = ref.get("path")
    declared_digest = ref.get("sha256")
    if (
        not isinstance(rel, str)
        or not rel
        or not isinstance(declared_digest, str)
        or SHA256.fullmatch(declared_digest) is None
    ):
        return None, None, "implementation_authorization_ref_invalid"
    path = (root / rel).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return None, None, "implementation_authorization_ref_escapes_repository"
    if not path.is_file():
        return None, None, "implementation_authorization_record_missing"
    raw = path.read_bytes()
    actual_digest = hashlib.sha256(raw).hexdigest()
    if actual_digest != declared_digest:
        return None, actual_digest, "implementation_authorization_record_hash_mismatch"
    try:
        record = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, actual_digest, "implementation_authorization_record_invalid"
    if not isinstance(record, dict):
        return None, actual_digest, "implementation_authorization_record_invalid"
    return record, actual_digest, None


def _validate_supersession_and_schema(record: dict) -> str | None:
    """Validate supersession invariants, schema version, status, and historical state."""
    supersession = record.get("supersession")
    if not isinstance(supersession, dict):
        return "implementation_authorization_record_invalid"
    if (
        record.get("schema_version") != "owner-implementation-authorization.v1"
        or record.get("status") != "AUTHORIZED_FOR_IMPLEMENTATION_AND_TEST_EXECUTION"
        or not str(record.get("historical_state", "")).startswith(
            "Tasks 4–12 were PARKED / NOT AUTHORIZED"
        )
        or supersession.get("forward_only") is not True
        or supersession.get("non_retroactive") is not True
        or supersession.get("does_not_rewrite_historical_records") is not True
    ):
        return "implementation_authorization_record_not_current"
    return None


def _validate_frozen_core_scope(
    root: Path,
    node: dict,
    record: dict,
    prompt_core: dict,
    core_digest: str,
) -> tuple[dict | None, str | None]:
    """Validate authorization scope, task coverage, and frozen prompt core digests."""
    scope = record.get("scope")
    if not isinstance(scope, dict):
        return None, "implementation_authorization_record_invalid"
    frozen_cores = scope.get("frozen_cores")
    if not isinstance(frozen_cores, dict):
        return None, "implementation_authorization_record_invalid"
    task = frozen_cores.get(node.get("id"))
    if not isinstance(task, dict):
        return None, "implementation_authorization_task_not_covered"
    if not _owner_adopted_planned_a04_contract_only(
        root, node, task, prompt_core, core_digest
    ):
        if task.get("version") != prompt_core.get("version") or task.get(
            "core_md_sha256"
        ) != core_digest:
            return None, "implementation_authorization_core_mismatch"
        core_meta_path = (root / node["prompt_core_ref"]).with_name("core.json")
        expected_json_digest = task.get("core_json_sha256")
        if (
            not isinstance(expected_json_digest, str)
            or SHA256.fullmatch(expected_json_digest) is None
            or not core_meta_path.is_file()
            or hashlib.sha256(core_meta_path.read_bytes()).hexdigest() != expected_json_digest
        ):
            return None, "implementation_authorization_core_mismatch"
    return scope, None


def _validate_governing_git_blobs(
    root: Path,
    record: dict,
) -> tuple[dict | None, str | None]:
    """Validate authority_inputs structure and verify governing git blobs in AUTHORITY_PATHS order."""
    authority_refs = record.get("authority_inputs")
    if not isinstance(authority_refs, dict):
        return None, "implementation_authorization_record_invalid"
    if any(not isinstance(authority_refs.get(key), dict) for key in AUTHORITY_PATHS):
        return None, "implementation_authorization_record_invalid"
    for key, expected_path in AUTHORITY_PATHS.items():
        ref = authority_refs[key]
        blob = ref.get("blob")
        verified_at = ref.get("verified_at_commit")
        if (
            ref.get("path") != expected_path
            or not isinstance(blob, str)
            or GIT_OID.fullmatch(blob) is None
            or not isinstance(verified_at, str)
            or GIT_OID.fullmatch(verified_at) is None
        ):
            return None, "implementation_authorization_governing_contract_mismatch"
        verified_blob = subprocess.run(
            ["git", "-C", str(root), "rev-parse", f"{verified_at}:{expected_path}"],
            text=True,
            capture_output=True,
            check=False,
        )
        if verified_blob.returncode != 0 or verified_blob.stdout.strip() != blob:
            return None, "implementation_authorization_governing_blob_missing"
    return authority_refs, None


def _validate_consumed_contracts(node: dict, authority_refs: dict) -> str | None:
    """Validate node consumed_contracts fingerprints match the governing authority blobs."""
    expected_contracts = {
        "gate0_task4_successor_amendment": authority_refs.get("task4_amendment", {}).get("blob"),
        "gate0_projection_successor_spec": authority_refs.get("successor_spec", {}).get("blob"),
        "gate0_projection_successor_plan": authority_refs.get(
            "successor_implementation_plan", {}
        ).get("blob"),
    }
    consumed_contracts = node.get("consumed_contracts")
    if not isinstance(consumed_contracts, list):
        return "implementation_authorization_governing_contract_mismatch"
    consumed = {
        item.get("id"): item.get("fingerprint")
        for item in consumed_contracts
        if isinstance(item, dict)
    }
    if any(
        not isinstance(value, str) or consumed.get(contract_id) != value
        for contract_id, value in expected_contracts.items()
    ):
        return "implementation_authorization_governing_contract_mismatch"
    return None


def _validate_operation_class(scope: dict, operation_class: str) -> str | None:
    """Validate that the requested operation class is covered by authorization scope."""
    operations = scope.get("operation_classes")
    if not isinstance(operations, list) or operation_class not in operations:
        return "implementation_authorization_operation_not_covered"
    return None


def validate_implementation_authority(
    root: Path,
    node: dict,
    prompt_core: dict,
    core_digest: str,
    operation_class: str,
) -> tuple[str | None, str | None]:
    """Return (problem, authorization_digest) for an explicitly required authority."""
    if node.get("implementation_authorization_required") is not True:
        return None, None

    record, actual_digest, problem = _load_authority_record(root, node)
    if problem is not None:
        return problem, actual_digest

    problem = _validate_supersession_and_schema(record)
    if problem is not None:
        return problem, actual_digest

    scope, problem = _validate_frozen_core_scope(
        root, node, record, prompt_core, core_digest
    )
    if problem is not None:
        return problem, actual_digest

    authority_refs, problem = _validate_governing_git_blobs(root, record)
    if problem is not None:
        return problem, actual_digest

    problem = _validate_consumed_contracts(node, authority_refs)
    if problem is not None:
        return problem, actual_digest

    problem = _validate_operation_class(scope, operation_class)
    if problem is not None:
        return problem, actual_digest

    return None, actual_digest
