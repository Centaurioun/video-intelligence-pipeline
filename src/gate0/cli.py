"""Minimal Gate-0 command boundary, including read-only repeat."""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections.abc import Mapping
from pathlib import Path

from gate0.canonical_json import canonical_bytes
from gate0.config import ConfigError, load_config
from gate0.identity import digest_bytes, opaque_id, validate_opaque_id
from gate0.failure import AttemptRecord
from gate0.repeat import (
    RepeatExecutor,
    build_repeat_observation,
    frozen_input_digest,
    repeat_identity_projection,
)
from gate0.stages.lifecycle import advance_stage
from gate0.stages.report import (
    COMPARISON_NOT_PERFORMED,
    DIFFERENT,
    EQUAL,
    ReplayComparisonOutcome,
    measure_repeat_comparison,
)
from gate0.run_state import stage_order_decision


def _load_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise ValueError("MALFORMED_MANIFEST")
    if not isinstance(value, dict):
        raise ValueError("MALFORMED_MANIFEST")
    return value


def _atomic_publish(manifest_path: Path, ledger_path: Path, manifest: dict, ledger: dict) -> None:
    """Publish the two boundary artifacts together, restoring the first on failure."""
    original_manifest = manifest_path.read_bytes()
    original_ledger = ledger_path.read_bytes()
    temp_manifest = temp_ledger = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=manifest_path.parent,
                                        prefix=".manifest-", suffix=".tmp", delete=False) as h:
            temp_manifest = Path(h.name); h.write(json.dumps(manifest, sort_keys=True, indent=2) + "\n"); h.flush(); os.fsync(h.fileno())
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=ledger_path.parent,
                                        prefix=".ledger-", suffix=".tmp", delete=False) as h:
            temp_ledger = Path(h.name); h.write(json.dumps(ledger, sort_keys=True, indent=2) + "\n"); h.flush(); os.fsync(h.fileno())
        os.replace(temp_manifest, manifest_path); temp_manifest = None
        os.replace(temp_ledger, ledger_path); temp_ledger = None
    except OSError:
        if temp_manifest: temp_manifest.unlink(missing_ok=True)
        if temp_ledger: temp_ledger.unlink(missing_ok=True)
        try:
            manifest_path.write_bytes(original_manifest)
        except OSError:
            pass
        raise


SYNTHETIC_BINARY_VERSION_MARKER = "synthetic"
NOT_OBSERVED_BINARY_VERSION_MARKER = "NOT_OBSERVED"
BINARY_IDENTITY_REFUSAL = "SANDBOX_BINARY_IDENTITY"
BINARY_IDENTITY_NOT_OBSERVED_REFUSAL = "SANDBOX_BINARY_IDENTITY_NOT_OBSERVED"
BINARY_IDENTITY_MIXED_REFUSAL = "SANDBOX_BINARY_IDENTITY_MIXED"

#: V2-002: the caller-supplied ``--config`` is sandbox identity authority ONLY
#: through the canonical Gate-0 config contract (JSON schema + frozen invariants
#: + dependency lock).  A config that does not satisfy it is refused by this
#: name, before any field of it is consumed as authority.
SANDBOX_CONFIG_REFUSAL = "SANDBOX_CONFIG"
#: V2-003: ``PRODUCTION_SANDBOX_IDENTITY_AUTHORITY`` is
#: ``SCHEMA_VALIDATED_CONFIG + HOST_OBSERVATION_OF_CONFIGURED_BINARY``, so an
#: unobservable configured binary is a named prerequisite refusal even when the
#: transport declares the local/synthetic marker.
SANDBOX_CONFIGURED_BINARY_UNAVAILABLE_REFUSAL = "SANDBOX_CONFIGURED_BINARY_UNAVAILABLE"

#: The dependency lock is resolved from REPOSITORY-relative authority
#: (``<repo>/requirements/gate0.lock``) instead of the process CWD, so the
#: declared entrypoint (``cwd`` = repository root) and any other working
#: directory behave identically.
_REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DEPENDENCY_LOCK_PATH = _REPOSITORY_ROOT / "requirements/gate0.lock"


def _thaw(value: object) -> object:
    """Recursively rebuild plain JSON data from the frozen validated config.

    ``gate0.config.load_config`` returns an immutable, tuple-frozen projection.
    The boundary's own comparisons and the sentinel-event projection are written
    against plain JSON shapes (lists, dicts), so the validated content is thawed
    once -- after validation -- instead of being re-read from disk.
    """
    if isinstance(value, Mapping):
        return {key: _thaw(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_thaw(item) for item in value]
    return value


def _binary_identity_refusal(attestation, sandbox_config: dict) -> str | None:
    """Bind each declared binary to config, then re-observe the real ones.

    The local/synthetic transport marker is scoped PER BINARY: the one binary
    that carries it keeps the pre-existing shape-only binding, while the other
    binary must still bind to ``config.sandbox`` and, when it declares a real
    observation, be re-observed on this host. Path/version/digest mismatches, a
    mixed synthetic/real claim, and a never-observed declaration are named,
    fail-closed refusals instead of silent acceptance.
    """
    from gate0.launcher_attestation import attestation_identity_refusal
    try:
        return attestation_identity_refusal(attestation, sandbox_config)
    except (AttributeError, KeyError, TypeError, ValueError):
        return BINARY_IDENTITY_REFUSAL


def _observe_configured_binaries(sandbox_config: Mapping[str, object]) -> dict[str, tuple[str, str]] | None:
    """V2-003: an accepted declaration is still not authority without observation.

    ``PRODUCTION_SANDBOX_IDENTITY_AUTHORITY = SCHEMA_VALIDATED_CONFIG +
    HOST_OBSERVATION_OF_CONFIGURED_BINARY``.  The local/synthetic transport
    marker carries no host identity at all, so it can no longer be sufficient on
    its own: when a configured launcher/interpreter binary cannot actually be
    observed on THIS host, the named prerequisite refusal wins and nothing is
    persisted -- no sandbox block, no launcher identity, no sentinel events.

    This is the production decision path.  The design's sanctioned hermetic
    affordance is the keyword-only probe seam on
    ``gate0.launcher_attestation.attestation_identity_refusal``, which this module
    deliberately never passes and which is not reachable from CLI arguments,
    config keys or environment variables.
    """
    from gate0.launcher_attestation import (
        DECLARED_BINARIES,
        NOT_OBSERVED_VERSION,
        probe_binary_command_identity,
    )
    observed_identities: dict[str, tuple[str, str]] = {}
    for role, path_key, _version_key, _digest_key in DECLARED_BINARIES:
        try:
            observed_version, observed_digest = probe_binary_command_identity(
                Path(str(sandbox_config[path_key])))
        except (KeyError, OSError, TypeError, ValueError):
            return None
        if observed_version == NOT_OBSERVED_VERSION or not observed_digest:
            return None
        observed_identities[role] = (observed_version, observed_digest)
    return observed_identities


def _observed_identity_conflict(observed: Mapping[str, object],
                                observed_identities: Mapping[str, tuple[str, str]]) -> bool:
    """True when a persisted identity field would contradict what was observed.

    The persisted sandbox block is EVIDENCE. F-SANDBOX-002 showed it could assert
    an identity the same call had just contradicted (a persisted synthetic/zero
    placeholder while the host observation returned a real version and digest).
    A declaration that carries no host identity at all -- the synthetic marker or
    the NOT_OBSERVED marker -- is a placeholder, so the OBSERVED value is
    substituted for it. A declaration that DOES assert a concrete identity must
    agree with the observation; otherwise no attestation may be persisted.

    V-ST-003: this function used to carry a provably unreachable ``x != x``
    comparison against the same ``observed`` field on both sides (the re-attack
    lane enumerated 2160 paths and none reached it). No path observation exists
    here -- ``observed_identities`` maps a role to ``(version, digest)`` only --
    so there was no intended check to restore and the dead branch was simply
    deleted, behaviour-preserving.
    """
    from gate0.launcher_attestation import NOT_OBSERVED_VERSION
    for role, _path_key, version_key, digest_key in __import__(
            "gate0.launcher_attestation", fromlist=["DECLARED_BINARIES"]).DECLARED_BINARIES:
        observation = observed_identities.get(role)
        if observation is None:
            return True
        observed_version, observed_digest = observation
        declared_version = str(observed.get(version_key))
        declared_digest = str(observed.get(digest_key))
        placeholder_version = declared_version in (SYNTHETIC_BINARY_VERSION_MARKER,
                                                   NOT_OBSERVED_VERSION)
        placeholder_digest = declared_digest in ("", "0" * 64)
        if not placeholder_version and declared_version != observed_version:
            return True
        if not placeholder_digest and declared_digest != observed_digest:
            return True
    return False


def _persisted_sandbox_identity(observed: Mapping[str, object],
                                observed_identities: Mapping[str, tuple[str, str]]) -> dict[str, object]:
    """The sandbox block with placeholder identity fields replaced by observations."""
    from gate0.launcher_attestation import DECLARED_BINARIES
    block = dict(observed)
    for role, _path_key, version_key, digest_key in DECLARED_BINARIES:
        observed_version, observed_digest = observed_identities[role]
        block[version_key] = observed_version
        block[digest_key] = observed_digest
    return block


def _preflight_binding(run: Path, config_path: Path, run_id: str) -> tuple[int, dict[str, object]]:
    """Validate child attestation and persist its deny-boundary evidence.

    V2-002: the caller-supplied ``--config`` is consumed ONLY through
    ``gate0.config.load_config`` -- the canonical Gate-0 config contract (JSON
    schema, frozen invariants and the dependency lock).  A raw ``_load_json``
    read is not authority, and a schema-invalid config is the named
    ``SANDBOX_CONFIG`` refusal that persists nothing.
    """
    from gate0.launcher_attestation import decode_attestation, sentinel_ledger_events
    try:
        loaded = load_config(config_path, lock_path=DEPENDENCY_LOCK_PATH)
        config = _thaw(loaded.config)
        sandbox_config = config["sandbox"]
    except (ConfigError, KeyError, TypeError, ValueError):
        return 20, {"command": "preflight", "status": "BLOCKED_PREREQUISITE",
                    "reason": SANDBOX_CONFIG_REFUSAL}
    try:
        manifest_path, ledger_path = run / "run_manifest.json", run / "runtime_and_failure_ledger.json"
        manifest = _load_json(manifest_path)
        ledger = _load_json(ledger_path)
        attestation_json = os.environ.get("GATE0_SANDBOX_ATTESTATION_JSON")
        if not attestation_json or os.environ.get("GATE0_CHILD_NETWORK_SENTINEL") != "1":
            raise ValueError("SANDBOX_ATTESTATION")
        attestation = decode_attestation(attestation_json)
        observed = attestation.to_dict()
        # Host binary identity is observed at the boundary and may be NOT_OBSERVED;
        # policy shape and digests remain config-bound.
        for key in ("read_only_mounts", "writable_mounts", "clearenv", "net_unshared",
                    "child_network_sentinel", "argv_digest", "mount_policy_digest"):
            if observed.get(key) != sandbox_config.get(key):
                raise ValueError("SANDBOX_ATTESTATION")
        # A self-declared sandbox is not an observation: each declared binary
        # identity must bind to config.sandbox and a real declaration must be
        # re-observed on this host before the attestation is persisted. This
        # refusal returns before any manifest/ledger mutation.
        refusal = _binary_identity_refusal(attestation, sandbox_config)
        observed_identities: dict[str, tuple[str, str]] | None = None
        if refusal is None:
            # V2-003: even a fully self-consistent declaration is not production
            # authority until the CONFIGURED binaries are observed on this host.
            observed_identities = _observe_configured_binaries(sandbox_config)
            if observed_identities is None:
                refusal = SANDBOX_CONFIGURED_BINARY_UNAVAILABLE_REFUSAL
            elif _observed_identity_conflict(observed, observed_identities):
                # The declaration contradicts the host observation, so persisting
                # it would record false launcher evidence.
                refusal = BINARY_IDENTITY_REFUSAL
        if refusal is not None:
            return 20, {"command": "preflight", "status": "BLOCKED_PREREQUISITE", "reason": refusal}
        policy_ids = manifest.get("policy_decision_ids")
        policy_id = policy_ids[-1] if isinstance(policy_ids, list) and policy_ids else "policy_unknown"
        attempt_id = "attempt_preflight"
        events = []
        for event in sentinel_ledger_events(run_id=run_id, attempt_id=attempt_id,
                 policy_decision_id=policy_id, egress_manifest_digest=config["policy"]["egress_manifest_digest"],
                 now="1970-01-01T00:00:00Z"):
            row = event.copy()
            row.update({"event_type": "EGRESS_BLOCKED", "affected_refs": [],
                        "reason": "child network denied", "occurred_at": "1970-01-01T00:00:00Z"})
            events.append(row)
        current = ledger.get("events")
        if not isinstance(current, list):
            raise ValueError("EGRESS_SENTINEL")
        ledger["events"] = [*current, *events]
        manifest["sandbox"] = _persisted_sandbox_identity(observed, observed_identities)
        _atomic_publish(manifest_path, ledger_path, manifest, ledger)
        return 20, {"command": "preflight", "status": "NOT_OBSERVED", "evidence_state": "NOT_OBSERVED"}
    except (KeyError, TypeError, ValueError, OSError, json.JSONDecodeError):
        return 20, {"command": "preflight", "status": "BLOCKED_PREREQUISITE", "reason": "SANDBOX_ATTESTATION"}


def _repeat_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--run", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--input-root", required=True)
    parser.add_argument("--output-root", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--mode", choices=("frozen-index", "full-pipeline"), required=True)
    parser.add_argument("--predecessor-run-id", required=True)
    parser.add_argument("--frozen-input-digest", required=True)
    return parser


def _stage_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(add_help=False)
    for name in ("run", "config", "input-root", "output-root", "run-id"):
        parser.add_argument(f"--{name}", required=True)
    return parser


COMPARISON_RECORD_FIELDS = {"comparison_id", "attempt_id", "mode", "expected_input_digest",
                            "observed_input_digest", "equal", "evidence_state",
                            "source_revision_ids", "metrics_digest", "created_at",
                            "first_difference", "expected_observation_id",
                            "observed_observation_id", "expected_projection_digest",
                            "observed_projection_digest"}

# The named refusal for a production repeat invocation that has no authorized
# mode-specific executor. Production never fabricates a repeat success from the
# predecessor's own bytes.
REPEAT_EXECUTOR_UNAVAILABLE = "REPEAT_EXECUTOR_UNAVAILABLE"
# The predecessor's own persisted mode-bound digest claim disagrees with the
# identity its bytes carry: a self-inconsistent predecessor is refused by name
# before any executor runs and before any success evidence could be appended.
REPEAT_PREDECESSOR_INCONSISTENT = "REPEAT_PREDECESSOR_INCONSISTENT"

# A predecessor with no persisted provenance at all (absent or null) cannot
# supply a baseline identity.
REPEAT_PREDECESSOR_PROVENANCE_ABSENT = "REPEAT_PREDECESSOR_PROVENANCE_ABSENT"

# The frozen ``artifact_type`` that marks a persisted repeat-attempt OBSERVATION
# reference. A repeat attempt records the identity of the repeat observation it
# was produced from here, so a sealed comparison row is re-validated against an
# independently PRODUCED observation identity on the bound attempt instead of
# against the predecessor manifest's own recomputable baseline (R7 DEFECT 2).
REPEAT_OBSERVATION_ARTIFACT_TYPE = "run_manifest.json"


def _is_sha256(value: object) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def _predecessor_observation_id(predecessor_run_id: str) -> str:
    """The deterministic predecessor-side observation identity.

    ``$defs.id`` forbids ``:`` (``^[a-z0-9][a-z0-9_-]{0,127}$``), so this is an
    opaque id derived from the predecessor run identity rather than the
    historical ``f"predecessor:{run_id}"`` literal that failed the row's own
    schema. It stays deterministic for a given predecessor, which is what
    mode-scoped idempotency is keyed on.
    """
    return opaque_id("predecessor", {"run_id": predecessor_run_id})


def _observation_ref_id(attempt_id: str) -> str:
    return opaque_id("observation", {"attempt_id": attempt_id})


def _observation_ref(attempt_id: str, projection_digest: str) -> dict[str, str]:
    """The persisted repeat-attempt observation reference (schema-shaped)."""
    return {"artifact_id": _observation_ref_id(attempt_id),
            "payload_digest": projection_digest,
            "artifact_type": REPEAT_OBSERVATION_ARTIFACT_TYPE}


def _attempt_observation_digest(attempt: Mapping[str, object]) -> str | None:
    """The projection identity PERSISTED on a repeat attempt, if any.

    The identity lives on the attempt record the observation was produced from,
    so a hand-forged comparison row cannot supply its own authority: there must
    be a real attempt-side observation identity for the row's
    ``observed_projection_digest`` to match.
    """
    refs = attempt.get("output_artifact_refs")
    if not isinstance(refs, list):
        return None
    ref_id = _observation_ref_id(str(attempt.get("attempt_id")))
    for ref in refs:
        if not isinstance(ref, Mapping):
            continue
        if ref.get("artifact_type") != REPEAT_OBSERVATION_ARTIFACT_TYPE:
            continue
        if ref.get("artifact_id") != ref_id:
            continue
        value = ref.get("payload_digest")
        if _is_sha256(value):
            return str(value)
    return None


def _repeat_row_refusal_reason(row: Mapping[str, object]) -> str | None:
    """Named reason the row would violate ``schemas/gate0/run_manifest.json``.

    R7 DEFECT 1: the candidate emitted ``expected_observation_id =
    "predecessor:<run_id>"``, which carries ``:`` and therefore fails the
    registered schema's own ``$defs.id`` pattern
    (``^[a-z0-9][a-z0-9_-]{0,127}$``) even though nothing validated a PRODUCED
    row. This check runs before the row is appended, so a schema-violating row
    can never be persisted. The authoritative schema test lives in
    ``tests/gate0/integration/test_repeat_measured.py``; this is the write-side
    guard. ``$defs.id`` is deliberately NOT loosened: colons still fail.

    R9 / V-REPEAT-004: the guard is now the verifier's check moved to the write
    side rather than a narrower approximation of it. It validates EVERY
    ``source_revision_ids`` element against ``$defs.id`` (``uniqueItems``
    included), the ``created_at`` and ``evidence_state`` string types, and the
    declared MEASURED EQUAL coherence (a row claiming ``equal: true`` must be
    ``MEASURED`` with equal input and projection digests and no
    ``first_difference``). A predecessor that is itself non-conformant is
    therefore refused at write time instead of persisting a row its own schema
    rejects.
    """
    if set(row) != COMPARISON_RECORD_FIELDS:
        return "REPEAT_COMPARISON_FIELD_MISMATCH"
    for key in ("expected_observation_id", "observed_observation_id", "attempt_id", "comparison_id"):
        try:
            validate_opaque_id(str(row.get(key)))
        except ValueError:
            return "REPEAT_OBSERVATION_ID_NOT_SCHEMA_CONFORMANT"
    for key in ("expected_input_digest", "observed_input_digest", "metrics_digest",
                "expected_projection_digest", "observed_projection_digest"):
        if not _is_sha256(row.get(key)):
            return "REPEAT_COMPARISON_DIGEST_INVALID"
    if not isinstance(row.get("equal"), bool):
        return "REPEAT_COMPARISON_EQUAL_INVALID"
    if row.get("mode") not in ("frozen-index", "full-pipeline"):
        return "REPEAT_COMPARISON_MODE_INVALID"
    revisions = row.get("source_revision_ids")
    if not isinstance(revisions, list) or any(not isinstance(value, str) for value in revisions):
        return "REPEAT_COMPARISON_SOURCE_REVISIONS_INVALID"
    for value in revisions:
        try:
            validate_opaque_id(value)
        except ValueError:
            return "REPEAT_COMPARISON_SOURCE_REVISIONS_INVALID"
    if len(revisions) != len(set(revisions)):
        return "REPEAT_COMPARISON_SOURCE_REVISIONS_INVALID"
    if not isinstance(row.get("created_at"), str):
        return "REPEAT_COMPARISON_CREATED_AT_INVALID"
    if not isinstance(row.get("evidence_state"), str):
        return "REPEAT_COMPARISON_EVIDENCE_STATE_INVALID"
    if row.get("first_difference") is not None and not isinstance(row.get("first_difference"), str):
        return "REPEAT_COMPARISON_FIRST_DIFFERENCE_INVALID"
    # The declared MEASURED EQUAL coherence, mirrored by `_sealed_comparison`
    # (read side) and `check_persisted_repeat_rows` (verifier). An EQUAL that
    # names its own contradiction is refused before it is persisted.
    if row.get("equal") is True:
        if row.get("evidence_state") != "MEASURED":
            return "REPEAT_COMPARISON_EVIDENCE_STATE_INVALID"
        if row.get("expected_input_digest") != row.get("observed_input_digest"):
            return "REPEAT_COMPARISON_INPUT_DIGEST_MISMATCH"
        if row.get("first_difference") not in (None, ""):
            return "REPEAT_COMPARISON_FIRST_DIFFERENCE_INVALID"
        if row.get("expected_projection_digest") != row.get("observed_projection_digest"):
            return "REPEAT_COMPARISON_PROJECTION_DIGEST_MISMATCH"
    return None


def _refusal_payload(mode: str, run_id: str, reason: str) -> dict[str, object]:
    """The machine-readable fail-closed projection shared by every refusal."""
    return {"command": "repeat", "mode": mode, "run_id": run_id,
            "status": COMPARISON_NOT_PERFORMED, "equal": None,
            "evidence_state": "NOT_OBSERVED", "reason": reason}


def _runtime_tool_environment_digest(manifest: Mapping[str, object]) -> str:
    """The predecessor's declared tool identity, with the historical default."""
    runtime = manifest.get("runtime")
    value = runtime.get("tool_environment_digest") if isinstance(runtime, Mapping) else None
    return value if _is_sha256(value) else "0" * 64


def _stored_mode_digest(manifest: Mapping[str, object], mode: str) -> str | None:
    """The predecessor's own persisted mode-bound frozen-input digest claim."""
    digests = manifest.get("frozen_input_digests")
    if isinstance(digests, Mapping):
        value = digests.get(mode)
        if isinstance(value, str):
            return value
    if mode == "frozen-index":
        value = manifest.get("frozen_input_digest")
        if isinstance(value, str):
            return value
    return None


def _sealed_comparison(*, mode: str, digest: str, predecessor_run_id: str,
                       manifest: Mapping[str, object]) -> dict[str, object] | None:
    """The mode-scoped sealed comparison for this exact request, if still valid.

    Idempotency key: ``(predecessor_run_id, mode, frozen_input_digest,
    config_digest, tool_environment_digest)``. A stored ``equal: true`` literal
    is NEVER sufficient authority: the row must carry the full provenance shape
    (both observation identities, matching projection digests, a re-derived
    baseline projection digest) and its referenced repeat attempt must still
    exist as a ``SUCCEEDED`` repeat attempt bound to the same input/config/tool
    identity.

    R7 DEFECT 2: the row's ``observed_projection_digest`` must additionally
    match the observation identity PERSISTED on that attempt. Comparing against
    the predecessor manifest's own recomputable baseline was forgeable -- a hand
    written manifest with zero prior runs could claim the baseline as its own
    observed projection and name any SUCCEEDED repeat attempt. A forged row with
    no corresponding persisted attempt-side observation identity is not
    returned, so the caller falls through to a fresh measurement or the named
    refusal. A stale or self-inconsistent sealed row is likewise not returned.

    R9 DEFECT 2 / V-REPEAT-002: a row claiming MEASURED EQUAL must be
    INTERNALLY COHERENT. Its own echoed evidence must agree with the equality it
    asserts: the expected and observed input digests must both equal the
    requested digest (and each other), ``first_difference`` must be null/empty,
    and the two compared projection digests must be present and equal. A row
    that echoes a contradiction is not an authority and is re-measured (or the
    caller fails closed) instead of being returned as EQUAL.
    """
    config_digest = manifest.get("config_digest")
    if not _is_sha256(config_digest):
        return None
    tool_environment_digest = _runtime_tool_environment_digest(manifest)
    expected_observation_id = _predecessor_observation_id(predecessor_run_id)
    try:
        baseline_digest = digest_bytes(canonical_bytes(repeat_identity_projection(manifest)))
    except (TypeError, ValueError):
        return None
    attempts = {row.get("attempt_id"): row for row in manifest.get("attempts", [])
                if isinstance(row, Mapping)}
    for row in manifest.get("repeat_comparisons", []):
        if not isinstance(row, Mapping) or set(row) != COMPARISON_RECORD_FIELDS:
            continue
        if row.get("mode") != mode or row.get("expected_input_digest") != digest:
            continue
        if row.get("equal") is not True or row.get("evidence_state") != "MEASURED":
            continue
        # R9 DEFECT 2: the echoed measured identity must agree with the equality
        # the row asserts. `equal: true` / `MEASURED` with a differing input
        # identity or a named difference locus is a contradiction, not a seal.
        if row.get("observed_input_digest") != digest:
            continue
        if row.get("first_difference") not in (None, ""):
            continue
        if row.get("expected_observation_id") != expected_observation_id:
            continue
        observed_observation_id = row.get("observed_observation_id")
        if not isinstance(observed_observation_id, str) or not observed_observation_id:
            continue
        if observed_observation_id == expected_observation_id:
            continue
        try:
            validate_opaque_id(observed_observation_id)
        except ValueError:
            continue
        if row.get("attempt_id") != observed_observation_id:
            continue
        expected_projection_digest = row.get("expected_projection_digest")
        if not _is_sha256(expected_projection_digest):
            continue
        if expected_projection_digest != row.get("observed_projection_digest"):
            continue
        if expected_projection_digest != baseline_digest:
            continue
        attempt = attempts.get(observed_observation_id)
        if not isinstance(attempt, Mapping):
            continue
        if attempt.get("stage") != "repeat" or attempt.get("stage_status") != "SUCCEEDED":
            continue
        if attempt.get("input_digest") != digest or attempt.get("config_digest") != config_digest:
            continue
        if attempt.get("tool_environment_digest") != tool_environment_digest:
            continue
        # The persisted attempt-side observation identity: the produced
        # projection this repeat attempt was actually built from.
        persisted_projection_digest = _attempt_observation_digest(attempt)
        if persisted_projection_digest is None:
            continue
        if persisted_projection_digest != row.get("observed_projection_digest"):
            continue
        return dict(row)
    return None


def _sealed_payload(mode: str, run_id: str, row: Mapping[str, object]) -> dict[str, object]:
    """Project a re-validated sealed comparison onto the CLI vocabulary."""
    return {"command": "repeat", "mode": mode, "run_id": run_id, "status": EQUAL,
            "equal": True, "evidence_state": "MEASURED",
            "expected_input_digest": row.get("expected_input_digest"),
            "observed_input_digest": row.get("observed_input_digest"),
            "first_difference": row.get("first_difference"), "reason": ""}


def _outcome_payload(mode: str, run_id: str, outcome: ReplayComparisonOutcome) -> dict[str, object]:
    """Project a MEASURED outcome onto the CLI's machine-readable vocabulary."""
    evidence = outcome.evidence
    return {
        "command": "repeat",
        "mode": mode,
        "run_id": run_id,
        "status": outcome.state,
        "equal": outcome.equal,
        "evidence_state": outcome.evidence_state,
        "expected_input_digest": None if evidence is None else evidence.expected_input_digest,
        "observed_input_digest": None if evidence is None else evidence.observed_input_digest,
        "first_difference": outcome.first_difference,
        "reason": outcome.reason,
    }


def _repeat(argv: list[str], *, repeat_executor: RepeatExecutor | None = None) -> int:
    # argparse accepts repeated options; the exact contract permits each once.
    names = {"--mode", "--predecessor-run-id", "--frozen-input-digest", "--run", "--config", "--input-root", "--output-root", "--run-id"}
    if any(argv.count(name) != 1 for name in names):
        return 40
    try:
        args = _repeat_parser().parse_args(argv)
    except SystemExit:
        return 40
    digest = args.frozen_input_digest
    if not _is_sha256(digest):
        return 20
    run = Path(args.run).resolve()
    output_root = Path(args.output_root).resolve()
    if args.predecessor_run_id != args.run_id or run != output_root / args.run_id:
        return 20
    config_path = Path(args.config).resolve()
    input_root = Path(args.input_root).resolve()
    manifest_path = run / "run_manifest.json"
    # `_load_json` enforces a JSON *object*: valid JSON that is not an object
    # (`[]`, `"text"`, `5`) is the same named MALFORMED_MANIFEST refusal as
    # invalid JSON, never an uncaught `AttributeError` from `.get` below.
    try:
        manifest = _load_json(manifest_path)
    except ValueError:
        return 20
    if manifest.get("run_id") != args.predecessor_run_id or manifest.get("status") != "REPORTED":
        return 20
    # The persisted record must be internally consistent BEFORE it is measured:
    # its declared top-level identity fields must agree with the persisted
    # `frozen_input` provenance sub-record. A rewritten `frozen_input` alone
    # (the attacker recomputes the digest claims to match their tampered bytes,
    # but the declared identity still names the original artifacts) is a
    # self-inconsistent record and is refused here. Consistency is still
    # MEASURED below: this check establishes that the record is well-formed, not
    # that it is repeatable.
    #
    # The refusal is EMITTED, not silent.  The sealed closure decides the
    # projection -- a mapping whose declared identity disagrees with the
    # persisted `frozen_input` measures DIFFERENT with the differing key, and
    # provenance that is absent or not a mapping is the named
    # COMPARISON_NOT_PERFORMED -- so the machine-readable evidence is not
    # discarded and the exit code stays the non-EQUAL 20 of every other refusal.
    frozen = manifest.get("frozen_input")
    consistent = isinstance(frozen, dict) and all(
        manifest.get(key) == frozen.get(key) for key in
        ("source_revision_ids", "sample_manifest_digest", "representation_digests",
         "ranking_digest", "metrics_digest", "config_digest")
    )
    if consistent:
        # The predecessor's OWN persisted mode-bound digest claim must agree
        # with the identity its bytes carry. A stale/rewritten claim is a
        # self-inconsistent predecessor and is refused before any executor runs
        # (and before any success evidence could be appended).
        try:
            rederived = frozen_input_digest(args.mode, manifest)
        except (TypeError, ValueError):
            consistent = False
        else:
            stored_claim = _stored_mode_digest(manifest, args.mode)
            if stored_claim is not None and stored_claim != rederived:
                consistent = False
    if not consistent:
        # A self-inconsistent predecessor is refused by NAME, directly. It is not
        # a measured repeat: routing it through `measure_repeat_comparison` with
        # the same manifest as both sides would reintroduce exactly the
        # same-record self-comparison route the final architecture forbids.
        reason = (REPEAT_PREDECESSOR_PROVENANCE_ABSENT if frozen is None
                  else REPEAT_PREDECESSOR_INCONSISTENT)
        print(json.dumps(_refusal_payload(args.mode, args.run_id, reason), sort_keys=True))
        return 20
    comparisons = manifest.get("repeat_comparisons", [])
    if not isinstance(comparisons, list):
        return 20
    for comparison in comparisons:
        if not isinstance(comparison, dict) or set(comparison) != COMPARISON_RECORD_FIELDS:
            return 20
    # PRODUCTION FAIL-CLOSED: no authorized mode-specific executor exists, so
    # the ordinary production CLI cannot produce an independent repeat
    # observation. It must NOT replay the predecessor's own bytes into a
    # fabricated EQUAL. Nothing is compared, appended or transitioned.
    if repeat_executor is None:
        print(json.dumps(_refusal_payload(args.mode, args.run_id, REPEAT_EXECUTOR_UNAVAILABLE),
                         sort_keys=True))
        return 20
    # Mode-scoped idempotency: an EXACT previously sealed comparison for this
    # (predecessor, mode, frozen input, config, tool environment) key is
    # returned without invoking the executor and without appending rows. A
    # stored `equal: true` literal alone is never sufficient authority.
    sealed = _sealed_comparison(mode=args.mode, digest=digest,
                                predecessor_run_id=args.predecessor_run_id, manifest=manifest)
    if sealed is not None:
        print(json.dumps(_sealed_payload(args.mode, args.run_id, sealed), sort_keys=True))
        return 0
    try:
        predecessor_digest = frozen_input_digest(args.mode, manifest)
    except (TypeError, ValueError):
        print(json.dumps(_refusal_payload(args.mode, args.run_id, "REPEAT_FROZEN_INPUT_UNAVAILABLE"),
                         sort_keys=True))
        return 20
    # The repeat attempt identity is minted BEFORE the executor runs, so the
    # produced record is bound to an identity the executor cannot choose.
    observed_attempt_id = opaque_id("attempt", {"run_id": args.run_id, "stage": "repeat", "digest": digest})
    try:
        produced = repeat_executor(mode=args.mode, predecessor=manifest, run_dir=run,
                                   config_path=config_path, input_root=input_root)
    except Exception:  # executor failure is a named refusal, never a traceback
        print(json.dumps(_refusal_payload(args.mode, args.run_id, "REPEAT_EXECUTOR_FAILED"),
                         sort_keys=True))
        return 20
    if not isinstance(produced, Mapping):
        print(json.dumps(_refusal_payload(args.mode, args.run_id, "REPEAT_EXECUTOR_OUTPUT_INVALID"),
                         sort_keys=True))
        return 20
    try:
        produced_digest = frozen_input_digest(args.mode, produced)
        # R7 DEFECT 3: the frozen-input digest is DERIVED inside
        # `build_repeat_observation` from the record itself; the values below are
        # passed only as a checked echo, and a mismatch raises.
        expected_observation = build_repeat_observation(
            attempt_id=_predecessor_observation_id(args.predecessor_run_id),
            predecessor_run_id=args.predecessor_run_id, mode=args.mode,
            frozen_input_digest_value=predecessor_digest, produced_record=manifest)
        observed_observation = build_repeat_observation(
            attempt_id=observed_attempt_id, predecessor_run_id=args.predecessor_run_id,
            mode=args.mode, frozen_input_digest_value=produced_digest,
            produced_record=produced)
    except (TypeError, ValueError):
        print(json.dumps(_refusal_payload(args.mode, args.run_id, "REPEAT_OBSERVATION_INVALID"),
                         sort_keys=True))
        return 20
    outcome = measure_repeat_comparison(mode=args.mode,
                                        expected_observation=expected_observation,
                                        observed_observation=observed_observation,
                                        claimed_input_digest=digest)
    payload = _outcome_payload(args.mode, args.run_id, outcome)
    if outcome.state != EQUAL:
        # A comparison that was not MEASURED EQUAL appends no comparison, no
        # attempt and no stage transition; the evidence (including
        # COMPARISON_NOT_PERFORMED / DIFFERENT) is still emitted.
        print(json.dumps(payload, sort_keys=True))
        return 20
    evidence = outcome.evidence
    comparison = {
        "comparison_id": opaque_id("comparison", {"run_id": args.run_id, "mode": args.mode, "digest": digest}),
        "attempt_id": observed_attempt_id,
        "mode": args.mode,
        "expected_input_digest": evidence.expected_input_digest,
        "observed_input_digest": evidence.observed_input_digest,
        "equal": outcome.equal, "evidence_state": outcome.evidence_state,
        "source_revision_ids": manifest.get("source_revision_ids", []),
        "metrics_digest": manifest.get("metrics_digest", "0" * 64),
        "created_at": "1970-01-01T00:00:00Z", "first_difference": outcome.first_difference,
        "expected_observation_id": evidence.expected_attempt_id,
        "observed_observation_id": evidence.observed_attempt_id,
        "expected_projection_digest": evidence.expected_projection_digest,
        "observed_projection_digest": evidence.observed_projection_digest,
    }
    if set(comparison) != COMPARISON_RECORD_FIELDS:
        return 20
    # R7 DEFECT 1: never persist a repeat row that violates its own registered
    # schema (`$defs.repeat` / `$defs.id`). The colon-bearing predecessor
    # literal did exactly that while every test stayed green.
    row_refusal = _repeat_row_refusal_reason(comparison)
    if row_refusal is not None:
        print(json.dumps(_refusal_payload(args.mode, args.run_id, row_refusal), sort_keys=True))
        return 20
    config_digest = manifest.get("config_digest")
    target_set_digest = manifest.get("sample_manifest_digest")
    tool_environment_digest = _runtime_tool_environment_digest(manifest)
    if not all(_is_sha256(value) for value in (config_digest, target_set_digest, tool_environment_digest)):
        return 20
    attempt = AttemptRecord.create(args.run_id, "repeat", digest, config_digest, tool_environment_digest,
                                   target_set_digest, attempt_id=comparison["attempt_id"], stage_status="SUCCEEDED", exit_code=0)
    # R7 DEFECT 2: persist the repeat-attempt OBSERVATION identity this attempt
    # was produced from, so `_sealed_comparison` can re-validate a sealed row
    # against an independently produced observation identity on the bound
    # attempt rather than against the predecessor's own recomputable baseline.
    attempt_row = {**attempt.to_dict(),
                   "output_artifact_refs": [
                       _observation_ref(attempt.attempt_id,
                                        str(comparison["observed_projection_digest"]))]} \
        if _is_sha256(comparison["observed_projection_digest"]) else attempt.to_dict()
    try:
        running = advance_stage(args.run_id, attempt.attempt_id, "repeat", "PLANNED", "RUNNING", digest, config_digest)
        terminal = advance_stage(args.run_id, attempt.attempt_id, "repeat", "RUNNING", "SUCCEEDED", digest, config_digest)
    except ValueError:
        return 20
    # One measured record per mode: a re-measured mode replaces its stale
    # record (and its deterministically identified attempt) instead of
    # accumulating duplicates. The freshly measured attempt row always replaces
    # any prior row for the same attempt id, so the persisted attempt-side
    # OBSERVATION identity can never be left stale behind a newer row.
    existing_comparisons = [row for row in comparisons if row.get("mode") != args.mode]
    known_transitions = {row.get("transition_id") for row in manifest.get("stage_transitions", [])
                         if isinstance(row, dict)}
    manifest["attempts"] = [row for row in manifest.get("attempts", [])
                            if not (isinstance(row, dict)
                                    and row.get("attempt_id") == attempt.attempt_id)] + [attempt_row]
    manifest["stage_transitions"] = [*manifest.get("stage_transitions", []),
                                     *[row.to_dict() for row in (running, terminal)
                                       if row.transition_id not in known_transitions]]
    manifest["repeat_comparisons"] = [*existing_comparisons, comparison]
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=run, prefix=".repeat-", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, manifest_path)
    except OSError:
        if "temporary" in locals():
            temporary.unlink(missing_ok=True)
        return 40
    print(json.dumps(payload, sort_keys=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    values = list(sys.argv[1:] if argv is None else argv)
    legal = ("prepare", "inventory", "split", "label", "preflight", "extract", "embed", "rank", "evaluate", "report", "repeat")
    if not values or values[0] not in legal:
        return 40
    if values[0] != "repeat":
        if any(flag in values[1:] for flag in ("--stage", "--repeat", "--mode")):
            return 40
        try:
            args = _stage_parser().parse_args(values[1:])
        except SystemExit:
            return 40
        run = Path(args.run).resolve()
        output_root = Path(args.output_root).resolve()
        if run != output_root / args.run_id:
            return 20
        manifest = None
        if values[0] != "prepare":
            try:
                manifest = _load_json(run / "run_manifest.json")
            except ValueError:
                return 20
        try:
            decision = stage_order_decision(values[0], manifest)
        except ValueError:
            return 40
        if not decision.allowed:
            print(json.dumps({"command": values[0], "status": "BLOCKED_PREREQUISITE",
                              "reason": decision.reason, "predecessor": decision.predecessor}, sort_keys=True))
            return 20
        if values[0] == "preflight":
            code, projection = _preflight_binding(run, Path(args.config), args.run_id)
            print(json.dumps(projection, sort_keys=True))
            return code
        print(json.dumps({"command": values[0], "status": "NOT_OBSERVED", "evidence_state": "NOT_OBSERVED"}, sort_keys=True))
        return 20
    return _repeat(values[1:])


if __name__ == "__main__":
    raise SystemExit(main())
