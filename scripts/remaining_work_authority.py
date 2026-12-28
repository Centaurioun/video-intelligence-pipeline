from __future__ import annotations

import subprocess
from pathlib import Path

from _remaining_work_authority_checks import (
    AUTHORITY_PATHS,
    GIT_OID,
    H3_A04_ADOPTION_DOC,
    H3_A04_ADOPTION_STATUS,
    H3_A04_V100_CORE_JSON_REF,
    H3_A04_V100_CORE_MD_REF,
    H3_A04_V101_CORE_REF,
    H3_A04_V101_CORE_SHA256,
    SHA256,
    _AuthorityContext,
    _load_authority_record,
    _owner_adopted_planned_a04_contract_only,
    _validate_consumed_contracts,
    _validate_frozen_core_scope,
    _validate_operation_class,
    _validate_supersession_and_schema,
)

__all__ = [
    "AUTHORITY_PATHS",
    "GIT_OID",
    "H3_A04_ADOPTION_DOC",
    "H3_A04_ADOPTION_STATUS",
    "H3_A04_V100_CORE_JSON_REF",
    "H3_A04_V100_CORE_MD_REF",
    "H3_A04_V101_CORE_REF",
    "H3_A04_V101_CORE_SHA256",
    "SHA256",
    "_AuthorityContext",
    "_owner_adopted_planned_a04_contract_only",
    "validate_implementation_authority",
]


def _is_valid_git_oid(value: object) -> bool:
    return isinstance(value, str) and GIT_OID.fullmatch(value) is not None


def _is_valid_governing_ref(ref: dict, expected_path: str) -> bool:
    return (
        ref.get("path") == expected_path
        and _is_valid_git_oid(ref.get("blob"))
        and _is_valid_git_oid(ref.get("verified_at_commit"))
    )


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
        if not _is_valid_governing_ref(ref, expected_path):
            return None, "implementation_authorization_governing_contract_mismatch"
        verified_blob = subprocess.run(
            ["git", "-C", str(root), "rev-parse", f"{ref['verified_at_commit']}:{expected_path}"],
            text=True,
            capture_output=True,
            check=False,
        )
        if verified_blob.returncode != 0 or verified_blob.stdout.strip() != ref["blob"]:
            return None, "implementation_authorization_governing_blob_missing"
    return authority_refs, None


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

    ctx = _AuthorityContext(
        root=root,
        node=node,
        prompt_core=prompt_core,
        core_digest=core_digest,
    )
    scope, problem = _validate_frozen_core_scope(ctx, record)
    if problem is not None:
        return problem, actual_digest

    authority_refs, problem = _validate_governing_git_blobs(root, record)
    if problem is not None:
        return problem, actual_digest

    problem = _validate_consumed_contracts(node, authority_refs) or _validate_operation_class(
        scope, operation_class
    )
    return problem, actual_digest
