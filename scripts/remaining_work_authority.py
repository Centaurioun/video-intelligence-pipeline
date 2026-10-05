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

    if record.get("record_id") == "OWNER-AUTHORITY-ADDENDUM-H3-A04-V1.0.2-2026-10-04":
        return _validate_a04_v102_authority_addendum(
            root, node, prompt_core, core_digest, operation_class, record, actual_digest
        )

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


def _validate_a04_v102_authority_addendum(
    root: Path,
    node: dict,
    prompt_core: dict,
    core_digest: str,
    operation_class: str,
    record: dict,
    actual_digest: str,
) -> tuple[str | None, str | None]:
    """Validate the exact one-path H3-A04 v1.0.2 forward-only addendum."""
    prior = record.get("prior_core")
    successor = record.get("successor_core")
    delta = record.get("write_domain_delta")
    preservation = record.get("preservation")
    authorization = record.get("authorization")
    prior_auth = record.get("prior_owner_authority")
    if not all(
        isinstance(value, dict)
        for value in (prior, successor, delta, preservation, authorization, prior_auth)
    ):
        return "implementation_authorization_record_invalid", actual_digest

    constants_path = "src/gate0/feasibility/macos_stage_b_evidence_constants.py"
    if (
        record.get("schema_version") != "owner-implementation-authorization-addendum.v1"
        or record.get("status") != "AUTHORIZED_FOR_EXACT_H3_A04_V1.0.2_PATH_DELTA"
        or record.get("task_id") != "H3-A04"
        or record.get("authorization_source") != "owner act of launching H3-A04 v1.0.2 authority reconciliation"
        or node.get("id") != "H3-A04"
        or prompt_core.get("version") != "h3-a04-core-v1.0.2"
    ):
        return "implementation_authorization_record_not_current", actual_digest

    required_preservation = {
        "goal_unchanged": True,
        "dependencies_unchanged": True,
        "expected_deliverables_unchanged": True,
        "consumed_contracts_unchanged": True,
        "prohibited_scope_unchanged": True,
        "test_requirements_unchanged": True,
        "no_package_install_rule_unchanged": True,
        "behavioral_semantics_unchanged": True,
        "v1_0_1_core_unchanged": True,
        "v1_0_1_owner_record_unchanged": True,
    }
    if any(preservation.get(key) is not expected for key, expected in required_preservation.items()):
        return "implementation_authorization_record_not_current", actual_digest

    required_flags = {
        "no_broader_expansion": True,
        "implementation_authority_continues": True,
        "verification_authority_continues": True,
        "dispatch_authorized": False,
        "canonical_main_integration_authorized": False,
        "protected_archive_execution_authorized": False,
        "provider_cloud_authorized": False,
        "model_download_authorized": False,
        "gate_promotion_authorized": False,
    }
    if any(authorization.get(key) is not expected for key, expected in required_flags.items()):
        return "implementation_authorization_operation_not_covered", actual_digest
    mapped_operation = {
        "IMPLEMENTATION_AND_TEST_EXECUTION": "implementation_authority_continues",
        "VERIFICATION_AND_EVIDENCE_ADOPTION": "verification_authority_continues",
    }.get(operation_class)
    if mapped_operation is None or authorization.get(mapped_operation) is not True:
        return "implementation_authorization_operation_not_covered", actual_digest

    if (
        prior.get("version") != "h3-a04-core-v1.0.1"
        or prior.get("core_sha256") != "0adb9c9d15d038cb882a7e858cfacd3e8e1c1e972bb367a1481935c20881a463"
        or prior.get("metadata_sha256") != "a2d7626337ead46ad09e7abeb01d181f16e5a3710a8f1443bf2ea75e268e0a73"
        or successor.get("version") != prompt_core.get("version")
        or successor.get("core_sha256") != core_digest
        or prompt_core.get("sha256") != core_digest
    ):
        return "implementation_authorization_core_mismatch", actual_digest

    prior_auth_path = "docs/agent-runs/run-20261004-h3-a04-v101-owner-authority/owner-implementation-authorization.json"
    prior_auth_digest = "41ae7aec4ed690b060479c345a4c137d3074052f92b4300c6725311150b34bdb"
    try:
        prior_auth_bytes = (root / prior_auth_path).read_bytes()
    except OSError:
        return "implementation_authorization_governing_blob_missing", actual_digest
    if (
        prior_auth.get("path") != prior_auth_path
        or prior_auth.get("sha256") != prior_auth_digest
        or hashlib.sha256(prior_auth_bytes).hexdigest() != prior_auth_digest
    ):
        return "implementation_authorization_core_mismatch", actual_digest

    old_dir = root / ".orchestration/remaining-work/prompts/H3-A04/v1.0.1"
    new_dir = root / ".orchestration/remaining-work/prompts/H3-A04/v1.0.2"
    try:
        old_md = (old_dir / "core.md").read_bytes()
        new_md = (new_dir / "core.md").read_bytes()
        old_meta_raw = (old_dir / "core.json").read_bytes()
        new_meta_raw = (new_dir / "core.json").read_bytes()
        old_meta = json.loads(old_meta_raw)["prompt_core"]
        new_meta = json.loads(new_meta_raw)["prompt_core"]
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError):
        return "implementation_authorization_core_mismatch", actual_digest

    expected_added = [constants_path]
    if (
        delta.get("added") != expected_added
        or delta.get("removed") != []
        or delta.get("directories_or_globs") != []
        or delta.get("behavior_change") is not False
        or delta.get("contract_change") is not False
        or delta.get("no_other_write_domain_expansion") is not True
        or hashlib.sha256(old_md).hexdigest() != prior.get("core_sha256")
        or hashlib.sha256(old_meta_raw).hexdigest() != prior.get("metadata_sha256")
        or hashlib.sha256(new_md).hexdigest() != successor.get("core_sha256")
        or hashlib.sha256(new_meta_raw).hexdigest() != successor.get("metadata_sha256")
        or prompt_core != new_meta
        or not isinstance(old_meta.get("write_domain"), list)
        or new_meta.get("write_domain") != old_meta.get("write_domain") + expected_added
    ):
        return "implementation_authorization_core_mismatch", actual_digest

    ignored = {"version", "sha256", "write_domain"}
    if {k: v for k, v in old_meta.items() if k not in ignored} != {
        k: v for k, v in new_meta.items() if k not in ignored
    }:
        return "implementation_authorization_core_mismatch", actual_digest
    try:
        normalized_new_md = new_md.replace(
            b"h3-a04-core-v1.0.2", b"h3-a04-core-v1.0.1", 1
        )
        section = b"## Exclusive write domain\n"
        before, after = normalized_new_md.split(section, 1)
        normalized_new_md = before + section + after.replace(
            f"- {constants_path}\n".encode(), b"", 1
        )
    except UnicodeDecodeError:
        return "implementation_authorization_core_mismatch", actual_digest
    if normalized_new_md != old_md:
        return "implementation_authorization_core_mismatch", actual_digest
    return None, actual_digest
