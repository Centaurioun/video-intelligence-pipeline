"""Pure record, schema, scope, and contract checks for remaining_work_authority."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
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
_SUPERSESSION_FLAGS = (
    "forward_only",
    "non_retroactive",
    "does_not_rewrite_historical_records",
)
_EXPECTED_CONTRACT_KEYS = (
    ("gate0_task4_successor_amendment", "task4_amendment"),
    ("gate0_projection_successor_spec", "successor_spec"),
    ("gate0_projection_successor_plan", "successor_implementation_plan"),
)


@dataclass(frozen=True)
class _AuthorityContext:
    """Bundled invocation context for authority scope validation."""

    root: Path
    node: dict
    prompt_core: dict
    core_digest: str


def _is_nonempty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value)


def _are_dicts(*values: object) -> bool:
    return all(isinstance(value, dict) for value in values)


def _is_valid_sha256(value: object) -> bool:
    return isinstance(value, str) and SHA256.fullmatch(value) is not None


def _file_sha256_matches(path: Path, expected: object) -> bool:
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected


def _resolve_confined_path(root: Path, rel: str) -> Path | None:
    path = (root / rel).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return None
    return path


def _parse_authority_json(raw: bytes) -> dict | None:
    try:
        record = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return record if isinstance(record, dict) else None


def _validate_ref_fields(ref: dict) -> tuple[str | None, str | None, str | None]:
    rel = ref.get("path")
    declared_digest = ref.get("sha256")
    if not _is_nonempty_str(rel):
        return None, None, "implementation_authorization_ref_invalid"
    if not _is_valid_sha256(declared_digest):
        return None, None, "implementation_authorization_ref_invalid"
    return rel, declared_digest, None


def _extract_valid_ref(node: dict) -> tuple[str | None, str | None, str | None]:
    ref = node.get("implementation_authorization_ref")
    if not isinstance(ref, dict):
        return None, None, "implementation_authorization_ref_missing"
    return _validate_ref_fields(ref)


def _adoption_text_references_v101(decision_text: str, core_digest: str) -> bool:
    if H3_A04_ADOPTION_STATUS not in decision_text:
        return False
    return core_digest in decision_text or H3_A04_V101_CORE_REF in decision_text


def _a04_adoption_doc_matches(root: Path, core_digest: str) -> bool:
    decision_path = root / H3_A04_ADOPTION_DOC
    if not decision_path.is_file():
        return False
    return _adoption_text_references_v101(decision_path.read_text(encoding="utf-8"), core_digest)


def _a04_adoption_files_match(root: Path, task: dict, core_digest: str) -> bool:
    """Verify the H3-A04 adoption document and v1.0.0 frozen core digests on disk."""
    if not _a04_adoption_doc_matches(root, core_digest):
        return False
    if not _file_sha256_matches(root / H3_A04_V100_CORE_MD_REF, task.get("core_md_sha256")):
        return False
    return _file_sha256_matches(root / H3_A04_V100_CORE_JSON_REF, task.get("core_json_sha256"))


def _is_planned_a04_node(node: dict) -> bool:
    return (
        node.get("id"),
        node.get("state"),
        node.get("candidate_generation"),
        node.get("overlay_ref"),
    ) == ("H3-A04", "PLANNED", None, None)


def _is_a04_v101_prompt_core(ctx: _AuthorityContext) -> bool:
    return (ctx.prompt_core.get("version"), ctx.core_digest) == (
        "h3-a04-core-v1.0.1",
        H3_A04_V101_CORE_SHA256,
    )


def _is_planned_a04_v101(ctx: _AuthorityContext) -> bool:
    return _is_planned_a04_node(ctx.node) and _is_a04_v101_prompt_core(ctx)


def _owner_adopted_planned_a04_contract_only(
    ctx: _AuthorityContext,
    task: dict,
) -> bool:
    """Allow Owner-adopted contract-only PLANNED state for H3-A04 without Task-6 authorization."""
    if not _are_dicts(ctx.node, task, ctx.prompt_core):
        return False
    if not _is_planned_a04_v101(ctx):
        return False
    return _a04_adoption_files_match(ctx.root, task, ctx.core_digest)


def _read_verified_authority_record(
    path: Path,
    declared_digest: str,
) -> tuple[dict | None, str | None, str | None]:
    raw = path.read_bytes()
    actual_digest = hashlib.sha256(raw).hexdigest()
    if actual_digest != declared_digest:
        return None, actual_digest, "implementation_authorization_record_hash_mismatch"
    record = _parse_authority_json(raw)
    if record is None:
        return None, actual_digest, "implementation_authorization_record_invalid"
    return record, actual_digest, None


def _load_confined_record(
    root: Path,
    rel: str,
    declared_digest: str,
) -> tuple[dict | None, str | None, str | None]:
    path = _resolve_confined_path(root, rel)
    if path is None:
        return None, None, "implementation_authorization_ref_escapes_repository"
    if not path.is_file():
        return None, None, "implementation_authorization_record_missing"
    return _read_verified_authority_record(path, declared_digest)


def _load_authority_record(
    root: Path,
    node: dict,
) -> tuple[dict | None, str | None, str | None]:
    """Validate authority reference, path confinement, SHA-256 digest, and JSON payload."""
    rel, declared_digest, problem = _extract_valid_ref(node)
    if problem is not None:
        return None, None, problem
    return _load_confined_record(root, rel, declared_digest)


def _has_current_record_header(record: dict) -> bool:
    return (record.get("schema_version"), record.get("status")) == (
        "owner-implementation-authorization.v1",
        "AUTHORIZED_FOR_IMPLEMENTATION_AND_TEST_EXECUTION",
    )


def _has_current_supersession_flags(supersession: dict) -> bool:
    return all(supersession.get(flag) is True for flag in _SUPERSESSION_FLAGS)


def _is_current_authority_record(record: dict, supersession: dict) -> bool:
    if not _has_current_record_header(record):
        return False
    historical = str(record.get("historical_state", ""))
    if not historical.startswith("Tasks 4–12 were PARKED / NOT AUTHORIZED"):
        return False
    return _has_current_supersession_flags(supersession)


def _validate_supersession_and_schema(record: dict) -> str | None:
    """Validate supersession invariants, schema version, status, and historical state."""
    supersession = record.get("supersession")
    if not isinstance(supersession, dict):
        return "implementation_authorization_record_invalid"
    if not _is_current_authority_record(record, supersession):
        return "implementation_authorization_record_not_current"
    return None


def _core_json_matches(root: Path, node: dict, task: dict) -> bool:
    expected_json_digest = task.get("core_json_sha256")
    if not _is_valid_sha256(expected_json_digest):
        return False
    core_meta_path = (root / node["prompt_core_ref"]).with_name("core.json")
    return _file_sha256_matches(core_meta_path, expected_json_digest)


def _extract_scope_and_frozen_cores(record: dict) -> tuple[dict | None, dict | None]:
    scope = record.get("scope")
    if not isinstance(scope, dict):
        return None, None
    frozen_cores = scope.get("frozen_cores")
    if not isinstance(frozen_cores, dict):
        return None, None
    return scope, frozen_cores


def _frozen_core_matches(ctx: _AuthorityContext, task: dict) -> bool:
    if (task.get("version"), task.get("core_md_sha256")) != (
        ctx.prompt_core.get("version"),
        ctx.core_digest,
    ):
        return False
    return _core_json_matches(ctx.root, ctx.node, task)


def _task_core_is_authorized(ctx: _AuthorityContext, task: dict) -> bool:
    return _owner_adopted_planned_a04_contract_only(ctx, task) or _frozen_core_matches(ctx, task)


def _validate_frozen_core_scope(
    ctx: _AuthorityContext,
    record: dict,
) -> tuple[dict | None, str | None]:
    """Validate authorization scope, task coverage, and frozen prompt core digests."""
    scope, frozen_cores = _extract_scope_and_frozen_cores(record)
    if frozen_cores is None:
        return None, "implementation_authorization_record_invalid"
    task = frozen_cores.get(ctx.node.get("id"))
    if not isinstance(task, dict):
        return None, "implementation_authorization_task_not_covered"
    if not _task_core_is_authorized(ctx, task):
        return None, "implementation_authorization_core_mismatch"
    return scope, None


def _index_consumed_contracts(consumed_contracts: list) -> dict:
    return {
        item.get("id"): item.get("fingerprint")
        for item in consumed_contracts
        if isinstance(item, dict)
    }


def _contract_fingerprint_matches(
    consumed: dict,
    authority_refs: dict,
    contract_id: str,
    ref_key: str,
) -> bool:
    expected_blob = authority_refs.get(ref_key, {}).get("blob")
    return isinstance(expected_blob, str) and consumed.get(contract_id) == expected_blob


def _all_contract_fingerprints_match(consumed: dict, authority_refs: dict) -> bool:
    return all(
        _contract_fingerprint_matches(consumed, authority_refs, contract_id, ref_key)
        for contract_id, ref_key in _EXPECTED_CONTRACT_KEYS
    )


def _validate_consumed_contracts(node: dict, authority_refs: dict) -> str | None:
    """Validate node consumed_contracts fingerprints match the governing authority blobs."""
    consumed_contracts = node.get("consumed_contracts")
    if not isinstance(consumed_contracts, list):
        return "implementation_authorization_governing_contract_mismatch"
    consumed = _index_consumed_contracts(consumed_contracts)
    if not _all_contract_fingerprints_match(consumed, authority_refs):
        return "implementation_authorization_governing_contract_mismatch"
    return None


def _validate_operation_class(scope: dict, operation_class: str) -> str | None:
    """Validate that the requested operation class is covered by authorization scope."""
    operations = scope.get("operation_classes")
    if not isinstance(operations, list) or operation_class not in operations:
        return "implementation_authorization_operation_not_covered"
    return None
