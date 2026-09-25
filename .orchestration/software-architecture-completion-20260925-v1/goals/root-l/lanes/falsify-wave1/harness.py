"""Shared probe harness for the falsify-wave1 lane (READ-ONLY w.r.t. the repo)."""
from __future__ import annotations

import json
import platform
import sys
import traceback

RESULTS = []


def record(probe, expect, observed, verdict, detail=""):
    RESULTS.append({
        "probe": probe,
        "expect": expect,
        "observed": observed,
        "verdict": verdict,
        "detail": detail,
    })


def attempt(probe, expect, fn, verdict_on_raise="HOLDS_fail_closed"):
    """Run fn(); classify raised vs returned."""
    try:
        value = fn()
    except BaseException as exc:  # noqa: BLE001 - probe deliberately broad
        record(probe, expect, f"RAISED {type(exc).__name__}: {exc}", verdict_on_raise,
               detail=repr(value_short(exc)))
        return ("raise", exc)
    record(probe, expect, f"RETURNED {value!r}", "REVIEW_returned", detail=value_short(value))
    return ("return", value)


def value_short(value):
    text = repr(value)
    return text if len(text) <= 400 else text[:400] + "...<truncated>"


BASE_SHA = "93a2379b2a3064d5b0a7233e67c83f3604c832a4"
BASE_IDENTITY_DIGEST_OBSERVED_WHEN_CLEAN = "2767c2cedc7d1b8830d39891417d6c475d8b14688e33a944fb6b2ab696fe6064"

#: Surfaces the sealed preregistration identity is bound to (D-L-12 scope).
IDENTITY_SURFACE = ("src/gate2", "schemas/gate2")


def resolve_at_base(sha=BASE_SHA):
    """Recompute the D-L-12 execution identity from the COMMITTED base tree.

    This is deliberately independent of the working tree: during this lane's run
    a concurrent sibling lane created ``src/gate2/faults.py`` and
    ``src/gate2/recovery.py``, which makes the real
    ``gate2.preregistration.resolve_execution_identity()`` raise its
    clean-surface precondition.  Binding to the committed base tree keeps every
    probe deterministic and reproducible.
    """
    import hashlib
    import subprocess

    root = "/Users/yusuf/Repos/video-intelligence-pipeline"

    def git(*args):
        return subprocess.run(["git", "-C", root, *args], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

    commit = git("rev-parse", sha).decode().strip()
    paths = git("ls-tree", "-r", "--name-only", commit, "--", *IDENTITY_SURFACE).decode().splitlines()
    identities = []
    for relative_path in sorted(paths):
        content = git("show", f"{commit}:{relative_path}")
        identities.append({"path": relative_path, "sha256": hashlib.sha256(content).hexdigest()})
    from gate0.canonical_json import canonical_bytes
    from gate0.identity import digest_bytes
    return commit, digest_bytes(canonical_bytes(identities))


def install_identity(commit=None, digest=None):
    """Point gate2.preregistration.resolve_execution_identity at fixed values."""
    if commit is None or digest is None:
        commit, digest = resolve_at_base()
    import gate2.preregistration as module
    module.resolve_execution_identity = lambda: (commit, digest)
    return commit, digest


def host_runtime_identity():
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "architecture": platform.machine(),
    }


def valid_payload(commit=None, digest=None):
    """A fully valid preregistration payload bound to the committed base identity."""
    if commit is None or digest is None:
        commit, digest = resolve_at_base()
    from gate2.preregistration import ROOT_C_BASELINE_SHA
    return {
        "schema_version": "1.0",
        "protocol_version": "1.0",
        "preregistration_id": "prereg-baseline-1",
        "generation_id": "generation-1",
        "parent_generation_id": None,
        "execution_commit": commit,
        "execution_digest": digest,
        "root_c_commit": ROOT_C_BASELINE_SHA,
        "workload_generator": "synthetic",
        "workload_version": "1",
        "seed": 7,
        "scenario": "bounded-search-baseline",
        "fixture_digests": {"fixture-1": "2" * 64},
        "dimension_bounds": {"rows": {"minimum": 1, "maximum": 10}},
        "expected_run_ids": ["run-1"],
        "expected_attempt_ids": ["attempt-1", "attempt-2", "attempt-3"],
        "fresh_process_requirements": {"attempt-1": True, "attempt-2": True, "attempt-3": True},
        "fault_point": "none",
        "fault_schedule": "none",
        "fault_injection_confirmation": {"required": False, "method": "not-applicable"},
        "metrics": [{
            "metric_id": "query_latency", "unit": "ms", "derivation": "monotonic-clock",
            "aggregation": "raw", "required": True, "denominator": "all-attempts", "exclusions": [],
        }],
        "threshold": {"metric_id": "query_latency", "operator": "lte", "value": 100},
        "threshold_rationale": "Bounded local comparison question",
        "runtime_identity": host_runtime_identity(),
        "environment_identity": {"platform": "local"},
        "configuration_identity": {"mode": "baseline"},
        "resource_bounds": {"max_rows": 10, "max_seconds": 30},
        "artifact_policy_refs": {
            name: {"decision": "ALLOW", "decision_id": f"policy-{name}"}
            for name in ("preregistration", "workload", "attempts", "observations",
                         "fault_recovery", "decision", "bundle")
        },
        "scope": "synthetic_local",
        "allowed_exclusions": [],
        "candidate_mechanisms": [{
            "mechanism_id": "mechanism-a",
            "cause_id": "cause-a",
            "addresses_metric_id": "query_latency",
            "description": "short vector append truncates the committed generation",
        }],
        "blocked_pre_attempt_state": {
            "permitted": False,
            "reason": "this protocol never permits a blocked pre-attempt state",
        },
    }


def seal_valid(**overrides):
    from gate2.preregistration import seal_preregistration
    payload = valid_payload()
    payload.update(overrides)
    return seal_preregistration(payload)


def emit(name):
    print(json.dumps({"probe_file": name, "results": RESULTS}, indent=1, sort_keys=True))
    hard = [r for r in RESULTS if r["verdict"] in ("DEFECT", "REVIEW_returned")]
    print(f"# {name}: {len(RESULTS)} probes, {len(hard)} suspicious")
    return 0


# --- measurement helpers -------------------------------------------------
def attempt_record(attempt_id, state, validity, run_id="run-1", prereg_id=None, reason=None):
    from gate2.contracts import AttemptRecord, AttemptTerminalState, ProtocolValidity
    return AttemptRecord(
        run_id=run_id, attempt_id=attempt_id, process_id=f"proc-{attempt_id}",
        terminal_state=AttemptTerminalState(state), validity=ProtocolValidity(validity),
        preregistration_id=prereg_id, exclusion_reason=reason,
    )


def observed_row(attempt_id, value, metric_id="query_latency", unit="ms",
                 derivation="monotonic-clock", digest="2" * 64, run_id="run-1", **kw):
    from gate2.contracts import Availability, MetricObservation
    fields = dict(
        metric_id=metric_id, unit=unit, value=value, derivation=derivation,
        source_digest=digest, run_id=run_id, attempt_id=attempt_id,
        evidence_class=None, availability=Availability.OBSERVED, reason=None,
        is_assertion=False,
    )
    fields.update(kw)
    return MetricObservation(**fields)


def not_observed_row(attempt_id, reason, metric_id="query_latency", unit="ms",
                     derivation="monotonic-clock", digest="2" * 64, run_id="run-1", **kw):
    from gate2.contracts import Availability, MetricObservation
    fields = dict(
        metric_id=metric_id, unit=unit, value=None, derivation=derivation,
        source_digest=digest, run_id=run_id, attempt_id=attempt_id,
        evidence_class=None, availability=Availability.NOT_OBSERVED, reason=reason,
        is_assertion=False,
    )
    fields.update(kw)
    return MetricObservation(**fields)


def traceback_text():
    return traceback.format_exc()


# Deterministic execution identity: patch the module attribute exactly the way
# the repository's own tests do, so no probe depends on a transiently clean
# working tree (a concurrent sibling lane is writing src/gate2 during this run).
BASE_COMMIT, BASE_DIGEST = install_identity()
