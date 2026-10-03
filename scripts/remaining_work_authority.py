from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

SHA256 = re.compile(r"^[0-9a-f]{64}$")
AUTHORITY_PATHS = {
    "task4_amendment": "docs/superpowers/specs/2026-10-02-g0-task4-post-task3-successor-amendment.md",
    "successor_spec": "docs/superpowers/specs/2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md",
    "successor_implementation_plan": "docs/superpowers/plans/2026-09-27-g0-v7-task9-projection-dataflow-successor-implementation-plan.md",
}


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

    ref = node.get("implementation_authorization_ref")
    if not isinstance(ref, dict):
        return "implementation_authorization_ref_missing", None
    rel = ref.get("path")
    declared_digest = ref.get("sha256")
    if (
        not isinstance(rel, str)
        or not rel
        or not isinstance(declared_digest, str)
        or SHA256.fullmatch(declared_digest) is None
    ):
        return "implementation_authorization_ref_invalid", None
    path = (root / rel).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return "implementation_authorization_ref_escapes_repository", None
    if not path.is_file():
        return "implementation_authorization_record_missing", None
    raw = path.read_bytes()
    actual_digest = hashlib.sha256(raw).hexdigest()
    if actual_digest != declared_digest:
        return "implementation_authorization_record_hash_mismatch", actual_digest
    try:
        record = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "implementation_authorization_record_invalid", actual_digest
    if not isinstance(record, dict):
        return "implementation_authorization_record_invalid", actual_digest

    if record.get("record_id") == "OWNER-AUTHORIZATION-H3-A04-V1.0.1-2026-10-04":
        return _validate_a04_v101_owner_authority(
            root, node, prompt_core, core_digest, operation_class, record, actual_digest
        )

    supersession = record.get("supersession")
    if not isinstance(supersession, dict):
        return "implementation_authorization_record_invalid", actual_digest
    if (
        record.get("schema_version") != "owner-implementation-authorization.v1"
        or record.get("status") != "AUTHORIZED_FOR_IMPLEMENTATION_AND_TEST_EXECUTION"
        or not str(record.get("historical_state", "")).startswith("Tasks 4–12 were PARKED / NOT AUTHORIZED")
        or supersession.get("forward_only") is not True
        or supersession.get("non_retroactive") is not True
        or supersession.get("does_not_rewrite_historical_records") is not True
    ):
        return "implementation_authorization_record_not_current", actual_digest

    scope = record.get("scope")
    if not isinstance(scope, dict):
        return "implementation_authorization_record_invalid", actual_digest
    frozen_cores = scope.get("frozen_cores")
    if not isinstance(frozen_cores, dict):
        return "implementation_authorization_record_invalid", actual_digest
    task = frozen_cores.get(node.get("id"))
    if not isinstance(task, dict):
        return "implementation_authorization_task_not_covered", actual_digest
    if task.get("version") != prompt_core.get("version") or task.get(
        "core_md_sha256"
    ) != core_digest:
        return "implementation_authorization_core_mismatch", actual_digest
    core_meta_path = (root / node["prompt_core_ref"]).with_name("core.json")
    expected_json_digest = task.get("core_json_sha256")
    if (
        not isinstance(expected_json_digest, str)
        or SHA256.fullmatch(expected_json_digest) is None
        or not core_meta_path.is_file()
        or hashlib.sha256(core_meta_path.read_bytes()).hexdigest() != expected_json_digest
    ):
        return "implementation_authorization_core_mismatch", actual_digest

    authority_refs = record.get("authority_inputs")
    if not isinstance(authority_refs, dict):
        return "implementation_authorization_record_invalid", actual_digest
    if any(not isinstance(authority_refs.get(key), dict) for key in AUTHORITY_PATHS):
        return "implementation_authorization_record_invalid", actual_digest
    for key, expected_path in AUTHORITY_PATHS.items():
        ref_key = "successor_implementation_plan" if key == "successor_implementation_plan" else key
        ref = authority_refs.get(ref_key)
        blob = ref.get("blob") if isinstance(ref, dict) else None
        verified_at = ref.get("verified_at_commit") if isinstance(ref, dict) else None
        if (
            not isinstance(ref, dict)
            or ref.get("path") != expected_path
            or not isinstance(blob, str)
            or not re.fullmatch(r"[0-9a-f]{40}", blob)
            or not isinstance(verified_at, str)
            or not re.fullmatch(r"[0-9a-f]{40}", verified_at)
        ):
            return "implementation_authorization_governing_contract_mismatch", actual_digest
        verified_blob = subprocess.run(
            ["git", "-C", str(root), "rev-parse", f"{verified_at}:{expected_path}"],
            text=True,
            capture_output=True,
            check=False,
        )
        if verified_blob.returncode != 0 or verified_blob.stdout.strip() != blob:
            return "implementation_authorization_governing_blob_missing", actual_digest
    expected_contracts = {
        "gate0_task4_successor_amendment": authority_refs.get("task4_amendment", {}).get("blob"),
        "gate0_projection_successor_spec": authority_refs.get("successor_spec", {}).get("blob"),
        "gate0_projection_successor_plan": authority_refs.get("successor_implementation_plan", {}).get("blob"),
    }
    consumed_contracts = node.get("consumed_contracts")
    if not isinstance(consumed_contracts, list):
        return "implementation_authorization_governing_contract_mismatch", actual_digest
    consumed = {
        item.get("id"): item.get("fingerprint")
        for item in consumed_contracts
        if isinstance(item, dict)
    }
    if any(
        not isinstance(value, str)
        or consumed.get(contract_id) != value
        for contract_id, value in expected_contracts.items()
    ):
        return "implementation_authorization_governing_contract_mismatch", actual_digest

    operations = scope.get("operation_classes")
    if not isinstance(operations, list) or operation_class not in operations:
        return "implementation_authorization_operation_not_covered", actual_digest
    return None, actual_digest


def _git_bytes(root: Path, revision: str, path: str) -> bytes | None:
    result = subprocess.run(
        ["git", "-C", str(root), "show", f"{revision}:{path}"],
        capture_output=True,
        check=False,
    )
    return result.stdout if result.returncode == 0 else None


def _validate_a04_v101_owner_authority(
    root: Path,
    node: dict,
    prompt_core: dict,
    core_digest: str,
    operation_class: str,
    record: dict,
    actual_digest: str,
) -> tuple[str | None, str | None]:
    """Validate the exact, forward-only H3-A04 v1.0.1 owner ruling."""
    ruling = record.get("owner_ruling")
    binding = record.get("task_binding")
    proposal = record.get("proposal_binding")
    rebind = record.get("core_rebind")
    delta = record.get("exact_write_domain_delta")
    authorization = record.get("authorization")
    if not all(isinstance(value, dict) for value in (ruling, binding, proposal, rebind, delta, authorization)):
        return "implementation_authorization_record_invalid", actual_digest

    if (
        record.get("schema_version") != "owner-implementation-authorization.v1"
        or record.get("status") != "AUTHORIZED_FOR_H3_A04_IMPLEMENTATION_AND_VERIFICATION"
        or node.get("id") != "H3-A04"
        or binding.get("task_id") != "H3-A04"
        or binding.get("successor_task_ids") != [6]
        or ruling.get("source") != "direct owner instruction in the 2026-10-04 controller session"
        or ruling.get("approved_core_version") != "h3-a04-core-v1.0.1"
        or ruling.get("approved_core_sha256") != core_digest
        or prompt_core.get("version") != "h3-a04-core-v1.0.1"
    ):
        return "implementation_authorization_record_not_current", actual_digest

    allowed_ops = {
        "CORE_ACTIVATION",
        "EXACT_H3_A04_AUTHORITY_REBIND",
        "H3_A04_IMPLEMENTATION",
        "H3_A04_VERIFICATION",
    }
    if set(ruling.get("authorized_operations", [])) != allowed_ops:
        return "implementation_authorization_operation_not_covered", actual_digest
    required_flags = {
        "core_activation_authorized": True,
        "exact_authority_rebind_authorized": True,
        "implementation_authorized": True,
        "verification_authorized": True,
        "dispatch_authorized": False,
        "canonical_main_integration_authorized": False,
        "protected_archive_execution_authorized": False,
        "provider_cloud_authorized": False,
        "model_download_authorized": False,
        "gate_promotion_authorized": False,
        "broader_write_domain_authorized": False,
    }
    if any(authorization.get(key) is not expected for key, expected in required_flags.items()):
        return "implementation_authorization_operation_not_covered", actual_digest
    mapped_operation = {
        "IMPLEMENTATION_AND_TEST_EXECUTION": "H3_A04_IMPLEMENTATION",
        "VERIFICATION_AND_EVIDENCE_ADOPTION": "H3_A04_VERIFICATION",
    }.get(operation_class)
    if mapped_operation not in ruling.get("authorized_operations", []):
        return "implementation_authorization_operation_not_covered", actual_digest

    historical = record.get("historical_authority")
    if not isinstance(historical, dict):
        return "implementation_authorization_record_invalid", actual_digest
    historical_ref = historical.get("record_ref")
    historical_sha = historical.get("record_sha256")
    if not isinstance(historical_ref, str) or not isinstance(historical_sha, str):
        return "implementation_authorization_record_invalid", actual_digest
    try:
        historical_raw = (root / historical_ref).read_bytes()
    except OSError:
        return "implementation_authorization_governing_blob_missing", actual_digest
    if hashlib.sha256(historical_raw).hexdigest() != historical_sha:
        return "implementation_authorization_governing_blob_missing", actual_digest

    new_binding = rebind.get("new")
    old_binding = rebind.get("old")
    if not isinstance(new_binding, dict) or not isinstance(old_binding, dict):
        return "implementation_authorization_record_invalid", actual_digest
    if (
        new_binding.get("version") != prompt_core.get("version")
        or new_binding.get("core_sha256") != core_digest
        or old_binding.get("version") != "h3-a04-core-v1.0.0"
        or prompt_core.get("sha256") != core_digest
    ):
        return "implementation_authorization_core_mismatch", actual_digest
    core_meta_path = (root / node["prompt_core_ref"]).with_name("core.json")
    historical_core_md_path = core_meta_path.parent.parent / "core.md"
    historical_core_json_path = core_meta_path.parent.parent / "core.json"
    try:
        active_meta_raw = core_meta_path.read_bytes()
        active_meta = json.loads(active_meta_raw)
        historical_core = json.loads(historical_core_json_path.read_text(encoding="utf-8"))["prompt_core"]
        historical_md = historical_core_md_path.read_bytes()
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError):
        return "implementation_authorization_core_mismatch", actual_digest
    if (
        hashlib.sha256(active_meta_raw).hexdigest() != new_binding.get("metadata_sha256")
        or hashlib.sha256(historical_md).hexdigest() != old_binding.get("core_sha256")
        or hashlib.sha256(historical_core_json_path.read_bytes()).hexdigest() != old_binding.get("metadata_sha256")
    ):
        return "implementation_authorization_core_mismatch", actual_digest

    expected_added = {
        "tests/gate0/unit/evidence_dag_fixtures.py",
        "tests/gate0/unit/evidence_dag_interface_manifest.py",
    }
    old_domain = historical_core.get("write_domain")
    new_domain = prompt_core.get("write_domain")
    if (
        not isinstance(old_domain, list)
        or not isinstance(new_domain, list)
        or set(new_domain) - set(old_domain) != expected_added
        or set(old_domain) - set(new_domain)
        or delta.get("added") != sorted(expected_added)
        or delta.get("removed") != []
        or delta.get("directories_or_globs") != []
        or delta.get("behavior_change") is not False
        or delta.get("contract_change") is not False
        or delta.get("no_other_write_domain_expansion") is not True
    ):
        return "implementation_authorization_core_mismatch", actual_digest

    proposal_head = proposal.get("proposal_head")
    proposal_path = proposal.get("proposal_path")
    if (
        proposal.get("proposal_branch") != "codex/h3-a04-v101-core-proposal-20261003"
        or proposal.get("proposal_status_at_bound_head") != "PROPOSED_NOT_ACTIVE"
        or not isinstance(proposal_head, str)
        or not isinstance(proposal_path, str)
    ):
        return "implementation_authorization_record_invalid", actual_digest
    proposal_bytes = _git_bytes(root, proposal_head, proposal_path)
    if proposal_bytes is None:
        return "implementation_authorization_governing_blob_missing", actual_digest
    try:
        proposal_doc = json.loads(proposal_bytes)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "implementation_authorization_record_invalid", actual_digest
    core_proposal_path = ".orchestration/remaining-work/prompts/H3-A04/v1.0.1-proposed/core.md"
    meta_proposal_path = ".orchestration/remaining-work/prompts/H3-A04/v1.0.1-proposed/core.json"
    proposed_core = _git_bytes(root, proposal_head, core_proposal_path)
    proposed_meta = _git_bytes(root, proposal_head, meta_proposal_path)
    proposal_core_binding = proposal_doc.get("core_binding")
    if (
        proposal_doc.get("status") != "PROPOSED_NOT_ACTIVE"
        or not isinstance(proposed_core, bytes)
        or not isinstance(proposed_meta, bytes)
        or hashlib.sha256(proposed_core).hexdigest() != core_digest
        or hashlib.sha256(proposed_meta).hexdigest() != new_binding.get("metadata_sha256")
        or not isinstance(proposal_core_binding, dict)
        or proposal_core_binding.get("new_core_sha256") != core_digest
    ):
        return "implementation_authorization_core_mismatch", actual_digest
    operation_list = record.get("authorization", {})
    if operation_class == "VERIFICATION_AND_EVIDENCE_ADOPTION" and operation_list.get("verification_authorized") is not True:
        return "implementation_authorization_operation_not_covered", actual_digest
    return None, actual_digest
