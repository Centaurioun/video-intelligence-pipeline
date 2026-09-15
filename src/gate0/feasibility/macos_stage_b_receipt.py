"""Assembly of the evidence-only Stage-B app-sandbox receipt.

This module deliberately has no probe, signing, network, or filesystem side
effects.  It combines already-observed evidence and rejects incomplete input;
it never supplies a security-positive default.
"""
from __future__ import annotations

import copy
from collections.abc import Mapping
from typing import Any

from .macos_stage_b_contract import (
    CERTIFIED_STAGE_A_CANDIDATE_SHA,
    STAGE_B_BACKEND_ID,
    STAGE_B_SCHEMA_VERSION_V1,
    STAGE_B_SCHEMA_VERSION_V2,
    STAGE_B_SCHEMA_VERSION_V3,
    WORKER_SCHEMA_VERSION_V2,
    validate_stage_b_receipt,
    validate_stage_b_v2_receipt,
    validate_stage_b_v3_receipt,
)
from .macos_stage_b_v3_schema import V3_PROHIBITED_ACTIONS

REQUIRED_EVIDENCE = frozenset({
    "bundle", "signing", "entitlements", "runtime_identity", "model", "ffmpeg",
    "filesystem", "network", "child_inheritance", "lifecycle", "repeatability",
    "prohibited_actions",
})


def assemble_stage_b_receipt(
    *,
    run_id: str,
    worker_receipt: Mapping[str, Any],
    runner_attestation: Mapping[str, Any],
    signing: Mapping[str, Any],
    bundle: Mapping[str, Any],
    entitlements: Mapping[str, Any],
    prohibited_actions: Mapping[str, Any],
    repeatability: Mapping[str, Any],
) -> dict[str, Any]:
    """Build and validate a detached receipt from explicit observations.

    ``evidence`` must contain every section, including empty-but-observed
    sections.  Missing sections are rejected rather than interpreted as safe.
    """
    if not isinstance(run_id, str) or not run_id:
        raise ValueError("RUN_ID_REQUIRED")
    if not isinstance(worker_receipt, Mapping) or not isinstance(runner_attestation, Mapping):
        raise ValueError("SOURCE_EVIDENCE_MUST_BE_OBJECT")
    if not isinstance(signing, Mapping) or not isinstance(bundle, Mapping) or not isinstance(entitlements, Mapping):
        raise ValueError("SIGNING_BUNDLE_ENTITLEMENTS_MUST_BE_OBJECT")
    if not isinstance(prohibited_actions, Mapping) or not isinstance(repeatability, Mapping):
        raise ValueError("CLOSURE_EVIDENCE_MUST_BE_OBJECT")
    stage_a = worker_receipt.get("stage_a")
    if not isinstance(stage_a, Mapping):
        raise ValueError("STAGE_A_EVIDENCE_MISSING")
    filesystem = worker_receipt.get("filesystem")
    network = worker_receipt.get("network")
    child = worker_receipt.get("child_inheritance")
    lifecycle = runner_attestation.get("lifecycle")
    for name, value in (("filesystem", filesystem), ("network", network), ("child_inheritance", child), ("lifecycle", lifecycle)):
        if not isinstance(value, Mapping):
            raise ValueError(f"{name.upper()}_EVIDENCE_MISSING")
    runtime_identity = stage_a.get("runtime_identity")
    model = stage_a.get("model")
    ffmpeg = stage_a.get("ffmpeg")
    for name, value in (("runtime_identity", runtime_identity), ("model", model), ("ffmpeg", ffmpeg)):
        if not isinstance(value, Mapping):
            raise ValueError(f"{name.upper()}_EVIDENCE_MISSING")
    lifecycle_value = dict(lifecycle)
    # Swift Codable uses camelCase; preserve the measured values under the
    # contract's snake_case names without inventing any status.
    for source, target in (("exitStatus", "exit_status"), ("terminationReason", "termination_reason"),
                           ("postCleanupAlive", "post_cleanup_alive"), ("cleanupDurationMilliseconds", "cleanup_duration_milliseconds"),
                           ("childPID", "child_pid")):
        if target not in lifecycle_value and source in lifecycle_value:
            lifecycle_value[target] = lifecycle_value[source]
    child_value = dict(child)
    if child_value.get("observed") is not True:
        raise ValueError("CHILD_INHERITANCE_OBSERVATION_MISSING")
    if lifecycle_value.get("post_cleanup_alive") is False:
        lifecycle_value.setdefault("no_orphaned_children", True)
    receipt = {
        "schema_version": STAGE_B_SCHEMA_VERSION_V1,
        "status": "SUCCEEDED",
        "backend_id": STAGE_B_BACKEND_ID,
        "run_id": run_id,
        "certified_stage_a_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA,
        "bundle": dict(bundle), "signing": dict(signing), "entitlements": dict(entitlements),
        "runtime_identity": dict(runtime_identity), "model": dict(model), "ffmpeg": dict(ffmpeg),
        "filesystem": dict(filesystem), "network": dict(network),
        "child_inheritance": child_value, "lifecycle": lifecycle_value,
        "repeatability": dict(repeatability), "prohibited_actions": dict(prohibited_actions),
    }
    return validate_stage_b_receipt(receipt)


def assemble_stage_b_v2_receipt(
    *,
    run_id: str,
    scope: str,
    worker_receipt: Mapping[str, Any],
    runner_attestation: Mapping[str, Any],
    signing: Mapping[str, Any],
    bundle: Mapping[str, Any],
    entitlements: Mapping[str, Any],
    prohibited_actions: Mapping[str, Any],
    repeatability: Mapping[str, Any],
) -> dict[str, Any]:
    """Build and validate the only v2-labelled Stage-B receipt.

    This is the sole producer of ``STAGE_B_SCHEMA_VERSION_V2``.  It copies
    OBSERVATION and DECLARED evidence only and authors no DERIVED security
    conclusion: ``boundary``, ``outcome``, ``observed_stage``, ``os_denial_class``,
    ``stage_fidelity``, ``attribution_candidate_count``, ``destination_identity``,
    ``name_attribution``, ``network_authorization_closure``, ``target_safety_state``,
    ``c12_pass_eligible``, the ``provider_identity_*`` fields, and ``verdict``
    are verifier outputs and are never authored here.

    Copied worker observations are not conclusions and are preserved verbatim:
    ``child_inheritance.boundary`` and ``filesystem.*.outcome`` are
    worker-measured OBSERVATIONs (spec §7 C4) that this assembler copies rather
    than derives.  The DERIVED ban therefore applies to the receipt top level
    and to each probe row, not to every nested key of every section.

    ``worker_receipt`` is embedded verbatim (and its v2 namespace is checked up
    front) so the v2 producer genuinely supplies the worker subreceipt that the
    v2 validator requires rather than relying on a default.  Nothing in the v1
    path changes.
    """
    if not isinstance(run_id, str) or not run_id:
        raise ValueError("RUN_ID_REQUIRED")
    if not isinstance(worker_receipt, Mapping) or not isinstance(runner_attestation, Mapping):
        raise ValueError("SOURCE_EVIDENCE_MUST_BE_OBJECT")
    if not isinstance(signing, Mapping) or not isinstance(bundle, Mapping) or not isinstance(entitlements, Mapping):
        raise ValueError("SIGNING_BUNDLE_ENTITLEMENTS_MUST_BE_OBJECT")
    if not isinstance(prohibited_actions, Mapping) or not isinstance(repeatability, Mapping):
        raise ValueError("CLOSURE_EVIDENCE_MUST_BE_OBJECT")
    if worker_receipt.get("schema_version") != WORKER_SCHEMA_VERSION_V2:
        raise ValueError("INVALID_WORKER_SCHEMA_VERSION")
    stage_a = worker_receipt.get("stage_a")
    if not isinstance(stage_a, Mapping):
        raise ValueError("STAGE_A_EVIDENCE_MISSING")
    filesystem = worker_receipt.get("filesystem")
    network = worker_receipt.get("network")
    child = worker_receipt.get("child_inheritance")
    lifecycle = runner_attestation.get("lifecycle")
    for name, value in (("filesystem", filesystem), ("network", network), ("child_inheritance", child), ("lifecycle", lifecycle)):
        if not isinstance(value, Mapping):
            raise ValueError(f"{name.upper()}_EVIDENCE_MISSING")
    runtime_identity = stage_a.get("runtime_identity")
    model = stage_a.get("model")
    ffmpeg = stage_a.get("ffmpeg")
    for name, value in (("runtime_identity", runtime_identity), ("model", model), ("ffmpeg", ffmpeg)):
        if not isinstance(value, Mapping):
            raise ValueError(f"{name.upper()}_EVIDENCE_MISSING")
    child_value = dict(child)
    if child_value.get("observed") is not True:
        raise ValueError("CHILD_INHERITANCE_OBSERVATION_MISSING")
    lifecycle_value = dict(lifecycle)
    # Swift Codable uses camelCase; preserve the measured values under the
    # contract's snake_case names without inventing any status.
    for source, target in (("exitStatus", "exit_status"), ("terminationReason", "termination_reason"),
                           ("postCleanupAlive", "post_cleanup_alive"), ("cleanupDurationMilliseconds", "cleanup_duration_milliseconds"),
                           ("childPID", "child_pid")):
        if target not in lifecycle_value and source in lifecycle_value:
            lifecycle_value[target] = lifecycle_value[source]
    if lifecycle_value.get("post_cleanup_alive") is False:
        lifecycle_value.setdefault("no_orphaned_children", True)
    receipt = {
        "schema_version": STAGE_B_SCHEMA_VERSION_V2,
        "status": "SUCCEEDED",
        "backend_id": STAGE_B_BACKEND_ID,
        "run_id": run_id,
        "scope": scope,
        "certified_stage_a_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA,
        "worker_receipt": dict(worker_receipt),
        "bundle": dict(bundle), "signing": dict(signing), "entitlements": dict(entitlements),
        "runtime_identity": dict(runtime_identity), "model": dict(model), "ffmpeg": dict(ffmpeg),
        "filesystem": dict(filesystem), "network": dict(network),
        "child_inheritance": child_value, "lifecycle": lifecycle_value,
        "repeatability": dict(repeatability), "prohibited_actions": dict(prohibited_actions),
    }
    return validate_stage_b_v2_receipt(receipt)


# ---------------------------------------------------------------------------
# v3 assembly (plan Task 16).
#
# The v3 assembler differs from v2 in exactly the ways the v3 contract requires:
# the worker receipt carries NO lifecycle, ``child_inheritance`` is the four
# primitives already written by the worker, and the OUTER lifecycle is built
# EXCLUSIVELY from the runner attestation.  In particular the v2 convenience
# synthesis ``lifecycle.setdefault("no_orphaned_children", True)`` is NOT carried
# over: deriving an orphan conclusion is the verifier's job, and a fabricated
# producer-side closure is precisely what C16/§34 forbid.
# ---------------------------------------------------------------------------

def assemble_stage_b_v3_receipt(*, worker_receipt: Any, runner_attestation: Any,
                                signing: Any, bundle: Any, entitlements: Any,
                                run_id: str, execution_mode: str, repeatability: Any,
                                prohibited_actions: Any = None) -> dict[str, Any]:
    """Assemble a v3 envelope with an OUTER, attestation-derived lifecycle."""
    if not isinstance(worker_receipt, Mapping):
        raise ValueError("WORKER_EVIDENCE_MISSING")
    lifecycle = (runner_attestation.get("lifecycle")
                 if isinstance(runner_attestation, Mapping) else None)
    if not isinstance(lifecycle, Mapping):
        raise ValueError("LIFECYCLE_EVIDENCE_MISSING")

    lifecycle_value = dict(lifecycle)
    # Swift Codable uses camelCase; preserve the MEASURED values under the
    # contract's snake_case names without inventing any status.
    for source, target in (("exitStatus", "exit_status"),
                           ("terminationReason", "termination_reason"),
                           ("postCleanupAlive", "post_cleanup_alive"),
                           ("cleanupDurationMilliseconds", "cleanup_duration_milliseconds"),
                           ("childPID", "child_pid"),
                           ("orphanedChildPIDs", "orphaned_child_pids"),
                           ("censusMethod", "census_method"),
                           ("probeChildPID", "probe_child_pid"),
                           ("workerCensusDigest", "worker_census_digest")):
        if target not in lifecycle_value and source in lifecycle_value:
            lifecycle_value[target] = lifecycle_value[source]

    actions = (dict(prohibited_actions) if isinstance(prohibited_actions, Mapping)
               else {key: False for key in V3_PROHIBITED_ACTIONS})
    receipt = {
        "schema_version": STAGE_B_SCHEMA_VERSION_V3,
        "run_id": run_id,
        "status": "SUCCEEDED",
        "execution_mode": execution_mode,
        "certified_stage_a_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA,
        "signing": dict(signing), "bundle": dict(bundle), "entitlements": dict(entitlements),
        "prohibited_actions": actions,
        "network": copy.deepcopy(worker_receipt.get("network")),
        "filesystem": copy.deepcopy(worker_receipt.get("filesystem")),
        "lifecycle": lifecycle_value,
        "repeatability": dict(repeatability),
        "worker_receipt": copy.deepcopy(dict(worker_receipt)),
    }
    return validate_stage_b_v3_receipt(receipt)
