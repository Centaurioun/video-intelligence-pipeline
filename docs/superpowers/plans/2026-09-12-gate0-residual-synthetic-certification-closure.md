# Issue #13 — Gate-0 Residual Synthetic Certification Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` for focused candidate execution where the packet is suitably coupled, `superpowers:dispatching-parallel-agents` for the three genuinely independent Wave-1 packets, `superpowers:test-driven-development` for every behavior change, `superpowers:systematic-debugging` before fixing any unexpected failure, `superpowers:requesting-code-review` before candidate acceptance, and `superpowers:verification-before-completion` before any completion claim. Use `superpowers:receiving-code-review` before applying non-trivial review feedback.

**Status:** DRAFT FOR USER APPROVAL — exact residual-closure plan; no execution authorization and no Codex Goal created by this file.  
**Planning date:** 2026-09-12  
**Canonical evidence/code anchor used to write this plan:** `main@b8a05cc2fce21a4c7c48d68d54f1deff0c341c75`  
**Planning history branch:** `planning/superpowers-orchestration-v2`  
**Proposed execution run id:** `run-20260912-issue13-residual`  
**Tentative execution title:** `Issue #13 — Close Gate-0 Residual Synthetic Certification Blockers`

**Goal:** Close only the three known Gate-0 synthetic-certification blockers `G0-R1`, `G0-R2`, and `G0-R3`, then obtain a fresh whole-branch synthetic certification that returns either `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE` or `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK` without rerunning/reimplementing T00–T11 wholesale.

**Architecture:** One serial residual shared-contract freeze establishes the exact `run_manifest` and runtime/failure-ledger interfaces required by all three blockers. From that immutable `CONTRACT_FREEZE_SHA`, three isolated Luna Medium candidate lanes run in parallel: R1 launcher/attestation primitives, R2 durable predecessor-state primitives, and R3 semantic verifier closure. R1 and R2 then converge through one serialized CLI wiring packet because both consume `src/gate0/cli.py`. R3 remains path-disjoint. After scoped review/integration and deterministic checks, three fresh whole-branch certifiers run in parallel from one frozen `CERTIFICATION_BASE_SHA`. At most one whole-branch remediation/recertification generation is allowed.

**Tech Stack:** Python 3.11.9; pytest 8.3.3; repository-local `.venv-gate0`; Bash launcher; canonical UTF-8 JSON via existing `gate0.canonical_json`; SHA-256 via existing `gate0.identity`; current JSON schemas under `schemas/gate0/`; Git branches/worktrees and durable `docs/agent-runs/` evidence; no new package or service.

**Spec / authority:**

- current explicit user sequencing amendment;
- `AGENTS.md`;
- `docs/INDEX.md`;
- `docs/project/00_PROJECT_CHARTER.md`;
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`;
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
- `docs/implementation-spec-v1.1.md`;
- `docs/implementation-spec-v1.1.1-erratum.md`;
- `docs/plans/2026-09-12-gate0-implementation.md`;
- `docs/agent-runs/run-20260912-issue12/ledger.md`;
- `docs/agent-runs/run-20260912-issue12/lanes/recert-spec.md`;
- `docs/agent-runs/run-20260912-issue12/lanes/recert-det.md`;
- `docs/agent-runs/run-20260912-issue12/lanes/recert-policy.md`;
- `docs/audits/2026-09-12-issue13-residual-closure-planning-audit.md` on the planning branch.

---

# Global constraints

1. **No implementation starts from this plan alone.** A separate user-approved Codex Goal is required.
2. Before execution, the main agent must freshly synchronize canonical `main` under `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`; this plan's `b8a05cc2...` SHA is a planning anchor, not an execution base promise.
3. Use only the repository-local locked environment. No package installation, lockfile change, dependency upgrade, model download, provider/cloud request, external network egress, real archive/media execution, Gate 1–3 execution, production promotion, or destructive cleanup.
4. Source media remains immutable. No semantic/model timestamp may be promoted to exact edit evidence.
5. Every behavior change follows observed **RED -> minimal GREEN -> REFACTOR/regression**. A test that passes before the implementation change does not count as RED.
6. On any unexpected failure, stop patching and apply `superpowers:systematic-debugging`: reproduce, trace root cause, compare working patterns, form one hypothesis, then add/adjust the RED test before fixing.
7. The historical `143 passed` suite is the regression floor. The final count will be higher because Issue #13 adds tests; all still-applicable baseline behaviors must remain green. An old assertion may change only where this approved residual contract correction intentionally supersedes it, and the reason must be recorded in the lane memo/ledger.
8. Do not broaden Issue #13 into a T00–T11 rewrite. A newly discovered defect may be fixed only when it is a direct R1/R2/R3 dependency and the existing governing contract determines the answer. Otherwise persist the blocker and stop `NEEDS_WORK`.
9. Actual `/usr/bin/bwrap` and `/usr/bin/python3.11` execution may remain `NOT_OBSERVED` when unavailable. **Host absence alone is not a synthetic-certification failure** if the implementation, static contract, injected synthetic seam, persistence, and fail-closed behavior are complete and correctly preserve `NOT_OBSERVED`.
10. No controller/child updates `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` as part of its own success claim. After terminal Issue #13, independent reconciliation owns any global handoff refresh under `STATE_MAINTENANCE_PROTOCOL.md`.
11. Closeout must distinguish:
    - `CERTIFIED_CANDIDATE_SHA` — exact content state certified;
    - `CLOSEOUT_HEAD_SHA` — later evidence/documentation head, if any;
    - `REMOTE_DURABILITY` — independently observed remote ref equality after push/fetch.
12. Children are VERIFIED `gpt-5.6-luna` / reasoning `medium`, isolated branches/worktrees, with exact base SHA, exclusive write set, durable memo, compact handoff, and completed-inactive cleanup after disposition.
13. No child writes canonical `main`. The current main agent remains the sole canonical integrator for Issue #13.
14. No parallel candidate writers may own the same path. The shared contract packet lands first; all Wave-1 lanes bind its exact SHA.

---

# 1. Exact dependency graph

```text
Fresh synchronized main
        |
        v
P0  Residual shared-contract freeze
        |
        +--> CONTRACT_FREEZE_SHA
                 |
          +------+-------+
          |      |       |
          v      v       v
        R1A     R2A     R3A
      launcher  stage    semantic
      evidence  state    verifier
      primitives checker closure
          |      |       |
          |      |       +------------------+
          |      |                          |
          +--+---+                          |
             |                              |
             v                              |
        I1 CLI/process-boundary             |
           integration                      |
             |                              |
             +--------------+---------------+
                            |
                            v
                  deterministic integration
                        verification
                            |
                    CERTIFICATION_BASE_SHA
                            |
              +-------------+-------------+
              |             |             |
              v             v             v
           CERT-A         CERT-B         CERT-C
         spec/interface   determinism    policy/security
         stage/closure    TDD/attest     no-egress/source
              \             |             /
               +------------+------------+
                            |
                     union disposition
                            |
          PASS ------------+------------- BLOCKERS
           |                                |
           v                                v
       closeout                  at most one bounded
                                 remediation generation
                                           |
                                  fresh 3-lane recert
                                           |
                                PASS or NEEDS_WORK
```

Hard dependencies:

- `R1A`, `R2A`, and `R3A` require exact `CONTRACT_FREEZE_SHA` from P0.
- `I1` requires accepted R1A and R2A candidate SHAs/receipts.
- whole-branch certification requires R1A + R2A + R3A + I1 integrated and deterministic/static checks green.
- Pilot 1 remains blocked regardless of Issue #13 partial progress. It unblocks only after a fresh terminal `COMPLETE` result is independently reconciled.

---

# 2. Exclusive ownership matrix

| Packet | Exclusive write paths | Must not write |
|---|---|---|
| **P0-CONTRACT** | `schemas/gate0/run_manifest.json`; `schemas/gate0/runtime_and_failure_ledger.json`; `tests/gate0/unit/test_schemas.py`; lane memo | production Python, launcher, CLI, verifier, config |
| **R1A-ATTEST** | `scripts/gate0-run.sh`; `src/gate0/launcher_attestation.py` (new); `src/gate0/stages/preflight.py`; `config/gate0/default.json`; `tests/gate0/fixtures/golden/config.json`; `tests/gate0/unit/test_config.py`; `tests/gate0/integration/test_preflight_egress.py`; lane memo | `src/gate0/cli.py`; `src/gate0/stages/lifecycle.py`; validator/verifier; schemas |
| **R2A-ORDER** | `src/gate0/run_state.py` (new); `src/gate0/stages/lifecycle.py`; `tests/gate0/unit/test_run_state.py` (new); lane memo | CLI; launcher/preflight; validator/verifier; schemas |
| **R3A-CLOSURE** | `src/gate0/contracts/validator.py`; `scripts/verify-gate0.py`; `tests/gate0/integration/test_verifier.py`; `tests/gate0/integration/test_verifier_semantic_closure.py` (new); `tests/gate0/fixtures/semantic-closure/` (new, exact 13-result synthetic candidate); lane memo | CLI; launcher/preflight; lifecycle/run_state; schemas; config |
| **I1-CLI** | `src/gate0/cli.py`; `tests/gate0/integration/test_cli_repeatability.py`; lane memo | schemas; R1/R2 primitive files except by explicit reviewed dependency fix |
| **Main integration/closeout** | `docs/agent-runs/run-20260912-issue13-residual/ledger.md`; `docs/gate0/implementation-receipt.md`; task-local closeout evidence | global `docs/project/01...` handoff |
| **Certifiers** | unique certifier memo only | all implementation/test/schema/config files |

If execution discovers that one packet needs a path owned by another active packet, it **parks** and requests main-agent disposition; it does not take the path opportunistically.

---

# 3. Shared contract freeze — P0-CONTRACT (serial prerequisite)

## Objective

Make the already-governing run/evidence interfaces internally executable before parallel residual writers. This packet may correct only schema/interface defects directly required by R1/R2/R3.

## Files

**Modify:**

- `schemas/gate0/run_manifest.json`
- `schemas/gate0/runtime_and_failure_ledger.json`
- `tests/gate0/unit/test_schemas.py`

**Evidence:**

- `docs/agent-runs/run-20260912-issue13-residual/lanes/p0-contract.md`

## Interface freeze

### 3.1 Run-manifest status namespaces

Keep stage transition status separate from top-level run status.

Exact definitions:

```json
"stage_status": {
  "enum": ["PLANNED", "RUNNING", "SUCCEEDED", "PARTIAL", "FAILED", "CANCELLED", "BLOCKED"]
},
"run_status": {
  "enum": ["PLANNED", "RUNNING", "SUCCEEDED", "PARTIAL", "FAILED", "CANCELLED", "BLOCKED", "REPORTED"]
}
```

- top-level `run_manifest.status` -> `run_status`;
- `attempt.stage_status`, transition `from_status`, transition `to_status` -> `stage_status`;
- do **not** permit `REPORTED` as a stage transition.

### 3.2 Exact sandbox definition

Add the missing `$defs.sandbox` as a closed object requiring exactly:

```text
bwrap_path
bwrap_version
bwrap_digest
interpreter_path
interpreter_version
interpreter_digest
read_only_mounts
writable_mounts
clearenv
net_unshared
argv_digest
mount_policy_digest
child_network_sentinel
```

Digest fields are lowercase 64-hex. `clearenv`, `net_unshared`, and `child_network_sentinel` are `const: true`. Mount arrays contain non-empty strings.

### 3.3 Run-manifest required surface

The top-level `required` set must include the existing governing field-complete run surface:

```text
schema_version
run_id
gate_owner_id
source_revision_ids
config_digest
dependency_lock_digest
policy_decision_ids
thresholds
runtime
sandbox
invocations
blinding
stage_transitions
attempts
artifact_envelopes
representations
repeat_comparisons
status
```

`stop_reason` remains nullable/optional exactly as already declared.

Do not introduce a new result artifact or new owner.

### 3.4 Runtime/failure membership

Align `affected_refs` with the governing closed artifact-ID membership model:

```json
"affected_refs": {
  "type": "array",
  "items": {"$ref":"#/$defs/id"},
  "uniqueItems": true
}
```

The semantic validator, not JSON Schema alone, checks bytewise sorting and `membership_digest` equality.

### 3.5 EGRESS_BLOCKED evidence fields

Extend the same closed event family — no second event artifact — with optional fields:

```text
policy_decision_id: id
 tool_identity: string
 destination: string
 protocol: one of DNS | HTTP_PROXY | PROVIDER | LOOPBACK
 attempted_bytes: integer >= 0
 transmitted_bytes: integer >= 0
 payload: null
```

Add a JSON-Schema conditional for `event_type == EGRESS_BLOCKED` requiring all six evidence fields above plus `transmitted_bytes == 0` and `payload == null`.

Do not make these fields mandatory for unrelated FAILURE/RETRY/INVALIDATION/ROLLBACK/TOMBSTONE/SECRET_SCAN rows.

### 3.6 Do not opportunistically normalize unrelated schema drift

If P0 tests reveal another mismatch, apply `systematic-debugging`. Correct it under P0 only if all are true:

1. R1/R2/R3 directly consumes the field;
2. the existing governing spec/plan unambiguously defines the desired value;
3. the correction does not create a new artifact/capability.

Otherwise record the defect and stop `NEEDS_WORK` rather than widening P0.

## TDD steps

- [ ] Add `test_run_manifest_schema_resolves_sandbox_and_requires_residual_state_surface()` to `tests/gate0/unit/test_schemas.py`.
- [ ] In that test assert `$defs.sandbox` exists, the top-level `sandbox.$ref` resolves, and the exact required residual fields are present.
- [ ] Add `test_run_and_stage_status_namespaces_are_distinct()` asserting `REPORTED` is allowed only in `run_status`.
- [ ] Add `test_runtime_ledger_egress_blocked_schema_carries_zero_byte_sentinel_evidence()` asserting the EGRESS conditional requires protocol/attempted/transmitted/payload/policy/tool/destination and fixes transmitted bytes to zero.
- [ ] Add `test_runtime_ledger_membership_is_artifact_id_set()` asserting `affected_refs.items` is the ID definition, not `ArtifactRef`.
- [ ] Run RED:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_schemas.py -q
```

Expected RED reasons on the current anchor:

- missing `$defs.sandbox`;
- `REPORTED` absent from a dedicated run-status namespace;
- EGRESS_BLOCKED fields/conditional absent;
- `affected_refs` points at full refs.

- [ ] Verify those are behavior/contract failures, not test syntax errors.
- [ ] Make the minimal schema changes described above.
- [ ] Run GREEN:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_schemas.py -q
```

- [ ] Run regression:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
git diff --check
```

- [ ] Request fresh scoped review of P0 contract only.
- [ ] Commit lane memo + candidate.
- [ ] Main agent verifies and integrates P0.
- [ ] Record exact integrated SHA as `CONTRACT_FREEZE_SHA` in the Issue #13 ledger.

**Hard stop:** Do not dispatch R1A/R2A/R3A until P0 is accepted and `CONTRACT_FREEZE_SHA` is immutable.

---

# 4. Approved/proposed launcher digest normalization

This section is the **one plan point that requires explicit user approval before an execution Goal is issued** because the repository demands exact config equality but never defined the digest preimage precisely.

The proposed rule is deliberately minimal and deterministic.

## 4.1 Canonical argv template

`argv_digest = digest_json(ARGV_TEMPLATE)` using repository `gate0.identity.digest_json()` and this exact ordered logical template:

```python
ARGV_TEMPLATE = (
    "/usr/bin/bwrap",
    "--die-with-parent",
    "--unshare-net",
    "--clearenv",
    "--ro-bind", "REPO_ROOT", "REPO_ROOT",
    "--ro-bind", "INPUT_ROOT", "INPUT_ROOT",
    "--bind", "OUTPUT_ROOT", "OUTPUT_ROOT",
    "--dev", "/dev",
    "--proc", "/proc",
    "--ro-bind", "/usr", "/usr",
    "--ro-bind", "/lib", "/lib",
    "--ro-bind", "/lib64", "/lib64",
    "--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache",
    "--chdir", "REPO_ROOT",
    "--setenv", "PATH", "/usr/bin:/bin",
    "--setenv", "PYTHONNOUSERSITE", "1",
    "--setenv", "PYTHONPATH", "REPO_ROOT/src",
    "--setenv", "GATE0_CHILD_NETWORK_SENTINEL", "1",
    "--setenv", "GATE0_SANDBOX_ATTESTATION_JSON", "ATTESTATION_JSON",
    "--", "/usr/bin/python3.11", "-m", "gate0.cli", "STAGE",
    "--run", "RUN_DIR",
    "--config", "config/gate0/default.json",
    "--input-root", "INPUT_ROOT",
    "--output-root", "OUTPUT_ROOT",
    "--run-id", "RUN_ID",
)
```

Expected digest under current canonical JSON rules:

`5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e`

Run-specific values are verified separately by CLI path/run-id invariants; they are normalized here so immutable config can bind the launcher **policy shape** without circularly hashing the attestation JSON that contains the digest.

## 4.2 Canonical mount policy

```python
MOUNT_POLICY = (
    {"mode": "ro", "source": "REPO_ROOT", "target": "REPO_ROOT"},
    {"mode": "ro", "source": "INPUT_ROOT", "target": "INPUT_ROOT"},
    {"mode": "rw", "source": "OUTPUT_ROOT", "target": "OUTPUT_ROOT"},
    {"mode": "dev", "target": "/dev"},
    {"mode": "proc", "target": "/proc"},
    {"mode": "ro", "source": "/usr", "target": "/usr"},
    {"mode": "ro", "source": "/lib", "target": "/lib"},
    {"mode": "ro", "source": "/lib64", "target": "/lib64"},
    {"mode": "ro", "source": "/etc/ld.so.cache", "target": "/etc/ld.so.cache"},
)
```

`mount_policy_digest = digest_json(MOUNT_POLICY)`:

`63640c6d0ca8685a3ddbcb059e493db50f90fa4da1f686756f98008b28bbd739`

## 4.3 Runtime identity remains separate

Do not invent observed bwrap/interpreter identity. The existing default config may continue to carry `NOT_OBSERVED`/zero placeholders for host-specific version/binary digests until an eligible host is explicitly measured and the run configuration is legitimately pinned.

The two policy-template digests above are not host measurements; they are deterministic contract digests and therefore should replace the current all-zero placeholders after approval.

---

# 5. R1A-ATTEST — launcher/attestation/evidence primitives (parallel Wave 1)

**Depends on:** exact `CONTRACT_FREEZE_SHA` and approval of Section 4.

## Files

**Create:**

- `src/gate0/launcher_attestation.py`

**Modify:**

- `scripts/gate0-run.sh`
- `src/gate0/stages/preflight.py`
- `config/gate0/default.json`
- `tests/gate0/fixtures/golden/config.json`
- `tests/gate0/unit/test_config.py`
- `tests/gate0/integration/test_preflight_egress.py`

**Evidence:**

- `docs/agent-runs/run-20260912-issue13-residual/lanes/r1-attestation.md`

## Minimal production API

`src/gate0/launcher_attestation.py` owns the launcher-policy normalization and attestation transport. Use the existing `SandboxAttestation` shape, moved/re-exported cleanly if needed to avoid circular imports.

Required public primitives:

```python
def expected_argv_digest() -> str: ...
def expected_mount_policy_digest() -> str: ...
def build_launcher_attestation(
    sandbox_config: Mapping[str, object],
    *,
    binary_probe: Callable[[Path], tuple[str, str]],
) -> SandboxAttestation: ...
def encode_attestation(attestation: SandboxAttestation) -> str: ...
def decode_attestation(value: str) -> SandboxAttestation: ...
def sentinel_ledger_events(
    *, run_id: str, attempt_id: str, policy_decision_id: str,
    egress_manifest_digest: str, now: str,
) -> tuple[dict[str, object], ...]: ...
```

`binary_probe(path)` returns `(version, sha256_digest)` and is injectable so the synthetic tests do not require actual bwrap/Python.

`build_launcher_attestation()`:

- validates the approved template digests against config;
- observes bwrap/interpreter version+digest through the probe;
- copies the closed mount/boolean contract;
- sets `child_network_sentinel=True` only for the declared child sentinel policy;
- never labels unavailable real runtime as observed.

`encode_attestation()` emits canonical JSON text for transport. `decode_attestation()` rejects malformed, missing, open-field, non-canonical, or wrong-digest input.

## Shell wiring

Modify `scripts/gate0-run.sh` so the supported path is:

1. validate required env inputs;
2. fail closed if `/usr/bin/bwrap` or `/usr/bin/python3.11` is unavailable;
3. call a small repository helper entry in `gate0.launcher_attestation` to emit the attestation JSON before bwrap;
4. pass it into the child with:

```text
--setenv GATE0_SANDBOX_ATTESTATION_JSON "$ATTESTATION_JSON"
```

5. add:

```text
--setenv PYTHONPATH "$REPO_ROOT/src"
```

because bwrap uses `--clearenv` and this repository is a `src/` layout without a root package-install surface;
6. retain `GATE0_CHILD_NETWORK_SENTINEL=1`;
7. retain no-network/no-fallback behavior.

Do not add network probes to the shell and do not add a host-network fallback.

## Preflight primitive

`src/gate0/stages/preflight.py` must be able to:

- parse the launcher-produced attestation transport;
- compare it to the config-bound sandbox contract;
- keep actual host execution `NOT_OBSERVED` when the shell cannot run;
- produce the existing four synthetic denied child-sentinel events through `EgressGuard` when the child-sentinel contract is enabled;
- expose the attestation and sentinel events to I1 for atomic binding into the owning result artifacts.

R1A does **not** edit `src/gate0/cli.py`.

## TDD steps

- [ ] Replace the current zero-placeholder assertions in `test_sandbox_attestation_digest_fields_are_config_bound` with the two approved exact policy-template digests.
- [ ] Add `test_launcher_policy_template_digest_is_stable_and_config_bound()`.
- [ ] Add `test_mount_policy_digest_is_stable_and_config_bound()`.
- [ ] Add `test_attestation_transport_round_trips_canonical_closed_json()`.
- [ ] Add `test_attestation_transport_rejects_missing_extra_or_tampered_fields()`.
- [ ] Add `test_synthetic_binary_probe_produces_complete_attestation_without_claiming_real_host_execution()`.
- [ ] Extend launcher static test to require `PYTHONPATH`, `GATE0_SANDBOX_ATTESTATION_JSON`, and no fallback.
- [ ] Add `test_sentinel_ledger_events_are_four_joinable_zero_byte_payload_free_denials()`.
- [ ] Run RED:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_config.py \
  tests/gate0/integration/test_preflight_egress.py -q
```

Expected current failures include zero config digests, missing launcher-attestation module/transport, missing shell attestation/PYTHONPATH wiring, and no serializable sentinel-ledger projection.

- [ ] Implement only the minimal primitives/shell wiring above.
- [ ] Run GREEN with the same command.
- [ ] Run regression:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_config.py \
  tests/gate0/integration/test_preflight_egress.py \
  tests/gate0/unit/test_failure_retention.py \
  tests/gate0/unit/test_rollback.py -q
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
git diff --check
```

- [ ] Record actual host launcher availability separately. If required binaries are absent, memo says `HOST_PROCESS_BOUNDARY=NOT_OBSERVED`; this is not converted to PASS or FAIL.
- [ ] Request fresh scoped review: attestation completeness, canonical digest binding, transport safety, zero-byte sentinel semantics, no fallback, no network/provider side effect.

---

# 6. R2A-ORDER — durable predecessor-state primitive (parallel Wave 1)

**Depends on:** exact `CONTRACT_FREEZE_SHA`.

## Files

**Create:**

- `src/gate0/run_state.py`
- `tests/gate0/unit/test_run_state.py`

**Modify:**

- `src/gate0/stages/lifecycle.py`

**Evidence:**

- `docs/agent-runs/run-20260912-issue13-residual/lanes/r2-order.md`

## Exact stage-order contract

In `src/gate0/stages/lifecycle.py` define one authority:

```python
STAGE_ORDER = (
    "prepare", "inventory", "split", "label", "preflight",
    "extract", "embed", "rank", "evaluate", "report",
)

STAGE_PREDECESSOR = {
    "prepare": None,
    "inventory": "prepare",
    "split": "inventory",
    "label": "split",
    "preflight": "label",
    "extract": "preflight",
    "embed": "extract",
    "rank": "embed",
    "evaluate": "rank",
    "report": "evaluate",
}
```

`repeat` is not in this table; it is a read-only operation allowed only from a `REPORTED` run under its existing repeat contract.

## Run-state API

`src/gate0/run_state.py` exposes:

```python
@dataclass(frozen=True)
class StageOrderDecision:
    allowed: bool
    stage: str
    predecessor: str | None
    reason: str | None


def stage_order_decision(stage: str, manifest: Mapping[str, object] | None) -> StageOrderDecision: ...
```

Rules:

1. unknown stage -> programmer/contract error, not `allowed=True`;
2. `prepare` is allowed only when there is no completed/running stage history for the run;
3. every other stage requires a manifest and at least one transition for its **immediate predecessor** with `to_status == "SUCCEEDED"`;
4. predecessor `PARTIAL`, `FAILED`, `BLOCKED`, `CANCELLED`, `RUNNING`, or missing -> blocked;
5. success of a later stage never substitutes for missing immediate predecessor evidence;
6. if the requested stage already has a terminal transition, direct re-entry is blocked; retry/repeat semantics remain owned by the existing attempt/repeat contracts;
7. malformed transition rows or mismatched run ids fail closed rather than being ignored.

This packet only produces the pure durable-state decision. It does not edit CLI dispatch.

## TDD steps

- [ ] Write `test_prepare_requires_empty_stage_history()`.
- [ ] Write `test_inventory_requires_prepare_succeeded()`.
- [ ] Write `test_predecessor_partial_failed_blocked_cancelled_or_running_is_rejected()`.
- [ ] Write `test_later_stage_success_does_not_fill_missing_immediate_predecessor()`.
- [ ] Write `test_duplicate_terminal_stage_reentry_is_rejected()`.
- [ ] Write `test_malformed_or_cross_run_transition_fails_closed()`.
- [ ] Run RED:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_run_state.py -q
```

Expected RED: module/API/stage predecessor authority does not exist.

- [ ] Implement the smallest pure checker and shared constants.
- [ ] Run GREEN.
- [ ] Run lifecycle regression:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_run_state.py \
  tests/gate0/unit/test_failure_retention.py \
  tests/gate0/unit/test_rollback.py \
  tests/gate0/integration/test_cli_repeatability.py -q
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
git diff --check
```

- [ ] Request fresh scoped review for immediate-predecessor semantics and fail-closed malformed state handling.

---

# 7. R3A-CLOSURE — semantic verifier closure (parallel Wave 1)

**Depends on:** exact `CONTRACT_FREEZE_SHA`.

## Files

**Modify:**

- `src/gate0/contracts/validator.py`
- `scripts/verify-gate0.py`
- `tests/gate0/integration/test_verifier.py`

**Create:**

- `tests/gate0/integration/test_verifier_semantic_closure.py`
- exact synthetic candidate files under `tests/gate0/fixtures/semantic-closure/` for all 13 result filenames

**Evidence:**

- `docs/agent-runs/run-20260912-issue13-residual/lanes/r3-closure.md`

## 7.1 Verifier candidate loading

Add:

```text
--candidate-root PATH
```

When `--foreign-keys` or `--manifest-closure` is requested, the verifier must require a complete candidate root. It must not print a semantic PASS from registry structure alone.

Loader rules:

- `.json` -> JSON object;
- `.jsonl` -> ordered list of parsed records;
- `gate_decision.md` -> exact UTF-8 text;
- all 13 names must be present and no fourteenth result artifact is accepted;
- parse/missing/extra errors -> exit 30 and `VERIFY_INVALID`/contract-invalid message;
- static/synthetic mode never claims real FFmpeg/model/host behavior.

The existing registry/schema check remains a separate structural check.

## 7.2 Semantic closure extensions

Extend `validate_artifact_set()` with narrowly named helpers. Required checks:

### A. exact envelope/owner/dependency references

- one logical envelope for each of the 13 owners at a closed candidate boundary;
- artifact IDs unique;
- every `input_artifact_ref` resolves by exact artifact ID + type + payload digest;
- unresolved, wrong-type, wrong-digest, duplicate-owner, or missing-owner references fail.

Preserve the existing discovery authorization/policy FK/cardinality/scope checks.

### B. invalidation/rollback membership digest

For every runtime-ledger event of type `INVALIDATION` or `ROLLBACK`:

- `affected_refs` is unique and bytewise sorted;
- every affected artifact id resolves to the candidate envelope set;
- `membership_digest == SHA-256(LF-joined artifact IDs)` using the existing `gate0.failure.membership_digest()` algorithm;
- wrong digest, duplicate, unsorted, or unknown membership fails.

### C. tombstone non-searchability

Collect artifact IDs affected by terminal tombstone evidence. Fail if:

- a tombstoned artifact is still `AVAILABLE` in its envelope; or
- `ranked_candidates.jsonl`'s envelope/dependency closure consumes a tombstoned artifact as an active input.

Do not infer that absence of a tombstone means retention executed in reality.

### D. target-slot aggregation declaration

For `window_sample_manifest.jsonl`:

- `target_id` is unique;
- `(window_id, tick)` is unique;
- duplicate `selected_frame_id` across distinct target rows is legal and must not collapse those target rows;
- target rows are checked as target slots, not unique frames.

For each semantic representation record used by ranking, require the already-implemented target-slot declaration:

```text
pooling == "MEAN_TARGET_SLOTS"
accumulation_order == "target_tick_ascending_serial"
```

and bind `sampling_manifest_digest` to the sampling artifact payload digest.

This is a static contract assertion only; it does not recompute model vectors.

If this RED exposes a directly conflicting `run_manifest` schema enum, apply `systematic-debugging`. It may be corrected only if the governing plan and existing implementation unambiguously agree on the value; otherwise stop `NEEDS_WORK` rather than inventing a new representation contract.

### E. child-process deny-boundary sentinel closure

Require one complete sentinel group for the preflight attempt:

```text
protocols == {DNS, HTTP_PROXY, PROVIDER, LOOPBACK}
all decision/outcome represent DENY/BLOCKED semantics
attempted_bytes > 0
transmitted_bytes == 0
payload is null
same attempt_id
same policy_decision_id
```

Join that attempt ID to the preflight attempt/stage evidence in `run_manifest.json`. Require `run_manifest.sandbox.child_network_sentinel == true` and a complete sandbox attestation object.

This establishes synthetic/static evidence binding only. It must not claim actual kernel namespace enforcement.

## 7.3 Checked-in synthetic semantic-closure candidate

Create exactly these 13 fixture files under `tests/gate0/fixtures/semantic-closure/`:

```text
source_manifest.json
discovery_authorizations.jsonl
policy_decisions.jsonl
split_manifest.json
queries.jsonl
gold_events.jsonl
window_judgments.jsonl
window_sample_manifest.jsonl
run_manifest.json
ranked_candidates.jsonl
runtime_and_failure_ledger.json
metrics.json
gate_decision.md
```

Use deterministic opaque IDs and fixed digest literals. The candidate must include:

- one source revision;
- one DISCOVER/ALLOW policy and discovery authorization;
- one processing policy used by preflight evidence;
- two target slots in the same window that intentionally select the **same frame ID**, proving duplicate frame selection does not collapse target slots;
- one semantic representation with `MEAN_TARGET_SLOTS` and `target_tick_ascending_serial`;
- one ranked candidate depending on that representation;
- one valid invalidation/rollback membership example with exact membership digest;
- one non-active tombstone example not consumed by ranking;
- complete four-protocol child sentinel events joined to the preflight attempt;
- all 13 artifact envelopes with exact typed dependency references.

No media, vectors, model weights, secrets, locators outside the synthetic fixture, or provider identifiers are required.

## TDD steps

- [ ] Add a positive verifier test that runs:

```bash
PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py \
  --schemas --foreign-keys --artifact-count=13 \
  --manifest-closure --synthetic-only \
  --candidate-root tests/gate0/fixtures/semantic-closure
```

and requires semantic `foreign_keys=PASS`/closure output without the phrase `structural gate`.

- [ ] Add RED mutations/tests for each independent semantic failure:
  - missing envelope owner;
  - wrong dependency ref digest;
  - incorrect invalidation membership digest;
  - tombstoned active dependency consumed by ranking;
  - duplicate target row collapsed/target-id collision;
  - wrong representation pooling/accumulation order;
  - missing sentinel protocol;
  - sentinel `transmitted_bytes=1` or non-null payload;
  - sentinel attempt not joined to preflight;
  - `--foreign-keys` without a candidate root fails closed instead of printing PASS.
- [ ] Run RED:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/integration/test_verifier.py \
  tests/gate0/integration/test_verifier_semantic_closure.py \
  tests/gate0/unit/test_schemas.py -q
```

Expected current failures: verifier has no candidate-root semantic path and validator lacks the named complete closure checks.

- [ ] Implement the smallest loader/validator extensions above.
- [ ] Run GREEN.
- [ ] Run related regressions:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_schemas.py \
  tests/gate0/unit/test_failure_retention.py \
  tests/gate0/unit/test_rollback.py \
  tests/gate0/unit/test_arms.py \
  tests/gate0/integration/test_verifier.py \
  tests/gate0/integration/test_verifier_semantic_closure.py -q
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
git diff --check
```

- [ ] Request fresh scoped review for semantic closure, false-PASS risk, and no overclaim of runtime evidence.

---

# 8. Wave-1 dispatch and review protocol

After P0 integration, freeze one exact `CONTRACT_FREEZE_SHA` and dispatch `R1A-ATTEST`, `R2A-ORDER`, and `R3A-CLOSURE` **in the same wave** because their exclusive write sets do not overlap.

Each lane receives:

- `RUN_ID=run-20260912-issue13-residual`;
- unique lane ID;
- exact `CONTRACT_FREEZE_SHA`;
- VERIFIED Luna Medium;
- exact read scope;
- exact exclusive write set above;
- network/model/provider/archive prohibition;
- mandatory TDD + systematic-debugging routing;
- durable memo path.

When candidate lanes hand off, dispatch one fresh review lane per candidate, concurrently where possible, all review-only except their unique memos.

Main agent dispositions are explicit `INTEGRATED`, `REJECTED`, or `PARKED`. A child report is never acceptance by itself.

R1/R2 review may complete independently of R3. As soon as accepted R1A and R2A are integrated, I1 becomes READY even if an unrelated R3 review is still running. That is the intended rolling-frontier behavior.

---

# 9. I1-CLI — serialize R1 attestation ingress and R2 predecessor enforcement

**Depends on:** accepted/integrated R1A + R2A exact SHAs/receipts.  
**Does not depend on:** R3A.

## Files

**Modify:**

- `src/gate0/cli.py`
- `tests/gate0/integration/test_cli_repeatability.py`

**Evidence:**

- `docs/agent-runs/run-20260912-issue13-residual/lanes/i1-cli.md`

## 9.1 Common non-repeat run identity

For every legal non-repeat stage:

- parse existing required args;
- resolve `--run` and `--output-root`;
- require `run == output_root / run_id`, otherwise exit 20;
- load `run_manifest.json` when the stage requires an existing predecessor state;
- malformed/missing manifest -> prerequisite block, not accidental traceback.

## 9.2 Durable predecessor gate

Call `stage_order_decision(stage, manifest)` before stage projection.

On disallowed order print a stable machine-readable projection such as:

```json
{
  "command": "inventory",
  "status": "BLOCKED_PREREQUISITE",
  "reason": "STAGE_PREDECESSOR",
  "predecessor": "prepare"
}
```

and return exit 20.

A syntactically legal command with satisfied predecessor may continue to the currently implemented synthetic/non-executing projection and return `NOT_OBSERVED`/20. **Do not use Issue #13 to wire every T02–T11 stage implementation into the CLI.** R2 closes ordered-state enforcement, not wholesale runtime orchestration.

## 9.3 Preflight attestation ingress/binding

For `preflight`, after the `label` predecessor gate succeeds:

1. require `GATE0_SANDBOX_ATTESTATION_JSON` and `GATE0_CHILD_NETWORK_SENTINEL=1` at the child boundary;
2. decode the closed attestation;
3. load canonical config and require exact sandbox equality under the approved contract;
4. derive/publish the four synthetic deny-sentinel ledger rows through the R1 primitive;
5. atomically bind:
   - `run_manifest.json.sandbox = attestation.to_dict()`;
   - the four EGRESS_BLOCKED rows into `runtime_and_failure_ledger.json`;
6. if attestation/sentinel evidence is missing, malformed, mismatched, non-zero-transmit, or cannot be published consistently, fail closed with exit 20 and named `SANDBOX_ATTESTATION`/sentinel prerequisite rather than returning synthetic success;
7. after successful binding, preserve the current boundary that actual host sandbox enforcement is not claimed merely because synthetic evidence is bound.

### Atomic two-artifact binding

Use temp files in the same directories, fsync each, and replace only after both serialized forms validate. If replacement of the second artifact fails, restore the first artifact from its pre-write bytes. A partial attestation/ledger publication must not be accepted as a successful boundary.

No new result file is created.

## 9.4 Repeat behavior

Keep the existing repeat contract:

- only from a top-level `REPORTED` run;
- same run-id/output-root identity;
- frozen-input digest binding;
- atomic manifest update;
- no relaxation of malformed comparison closure.

## TDD steps

- [ ] Replace `test_cli_rejects_unknown_or_out_of_order_stage` with separate unknown-stage and legal-out-of-order tests.
- [ ] Add `test_inventory_without_prepare_success_is_blocked()`.
- [ ] Add `test_inventory_with_prepare_success_reaches_not_observed_projection()`.
- [ ] Add `test_preflight_without_label_success_is_blocked_before_attestation()`.
- [ ] Add `test_preflight_with_label_success_but_missing_attestation_is_blocked()`.
- [ ] Add `test_preflight_binds_closed_attestation_and_four_sentinel_rows_atomically()` using synthetic env/fixtures only.
- [ ] Add `test_preflight_rejects_attestation_digest_mismatch()`.
- [ ] Add `test_preflight_publication_failure_restores_both_prior_artifacts()` using an injectable replacement seam or filesystem failure seam; no monkeypatch of policy meaning.
- [ ] Keep repeat REPORTED tests green under the P0 run-status schema correction.
- [ ] Run RED:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/integration/test_cli_repeatability.py -q
```

Expected current failures: legal out-of-order stages are accepted into `NOT_OBSERVED`, no attestation env is consumed, and no run/ledger binding exists.

- [ ] Implement minimal integration.
- [ ] Run GREEN.
- [ ] Run focused combined regression:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_run_state.py \
  tests/gate0/integration/test_preflight_egress.py \
  tests/gate0/integration/test_cli_repeatability.py -q
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
git diff --check
```

- [ ] Request fresh scoped review of ordered-state enforcement, attestation ingress, atomic two-artifact evidence binding, and repeat non-regression.

---

# 10. Integration and deterministic verification boundary

Once R1A, R2A, R3A, and I1 have accepted candidates:

1. fetch/verify each exact candidate SHA and lane memo;
2. verify candidate base/dependency bindings;
3. integrate in dependency order;
4. do not resolve semantic conflicts by silent manual merging;
5. run deterministic/static tooling **before** whole-branch certifiers.

## Required focused commands

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_schemas.py -q

PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_config.py \
  tests/gate0/integration/test_preflight_egress.py -q

PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_run_state.py \
  tests/gate0/integration/test_cli_repeatability.py -q

PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/integration/test_verifier.py \
  tests/gate0/integration/test_verifier_semantic_closure.py -q

PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_failure_retention.py \
  tests/gate0/unit/test_rollback.py \
  tests/gate0/unit/test_arms.py -q
```

## Full synthetic regression

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
```

All still-applicable Issue #12 baseline tests plus all Issue #13 tests must pass.

## Full Gate-0 verifier

```bash
PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py \
  --synthetic-only \
  --deny-network \
  --schemas \
  --foreign-keys \
  --artifact-count=13 \
  --secrets \
  --redaction \
  --prohibited-artifacts \
  --no-provider \
  --repeatability \
  --repeat-comparison-closure \
  --manifest-closure \
  --candidate-root tests/gate0/fixtures/semantic-closure
```

The command must no longer describe `--foreign-keys` as structural-only.

## Repository checks

```bash
git diff --check
bash scripts/verify-workspace.sh
```

Run the repository's existing tracked-secret/high-confidence secret audit command used by the current workspace verification protocol. Do not invent a weaker substitute.

If all deterministic checks pass, freeze the exact current integration SHA as:

`CERTIFICATION_BASE_SHA`

No implementation file changes are allowed between that freeze and initial certification dispatch.

---

# 11. Fresh whole-branch certification — three parallel lanes

Dispatch exactly three fresh VERIFIED Luna Medium review-only certifiers from the same `CERTIFICATION_BASE_SHA`.

## CERT-A — spec / interface / ordered-stage / semantic closure

**Memo:** `docs/agent-runs/run-20260912-issue13-residual/lanes/cert-spec-interface.md`

Must independently verify:

- R1/R2/R3 against v1.1 + v1.1.1 + governing plan;
- run-manifest and runtime-ledger closed interfaces;
- legal predecessor enforcement against durable state;
- `repeat` only from reported run;
- semantic `--foreign-keys`/manifest closure from actual candidate artifacts;
- exact 13 result owners/no fourteenth artifact;
- dependency refs/membership digest/tombstone non-searchability/target-slot declaration/sentinel joins;
- no unapproved contract widening.

Verdict: `PASS` or `NEEDS_WORK` with blocker list.

## CERT-B — determinism / TDD / process-attestation evidence

**Memo:** `docs/agent-runs/run-20260912-issue13-residual/lanes/cert-determinism-attestation.md`

Must independently verify:

- Issue #13 RED -> GREEN -> regression evidence exists for every behavior-changing packet;
- approved launcher template and mount policy digest values are deterministic;
- attestation transport is canonical/closed/fail-closed;
- sandbox evidence is bound to `run_manifest.json`;
- four sentinel rows are joined and zero-transmit/payload-free;
- static launcher has no fallback and has importable `PYTHONPATH` under `--clearenv`;
- actual unavailable bwrap/Python execution remains `NOT_OBSERVED`, not synthetic PASS;
- repeatability/determinism regressions remain green.

Verdict: `PASS` or `NEEDS_WORK`.

## CERT-C — policy / security / no-egress / source preservation

**Memo:** `docs/agent-runs/run-20260912-issue13-residual/lanes/cert-policy-security.md`

Must independently verify:

- no package/dependency/network/provider/model/archive/Gate1–3 side effects;
- no secret-bearing evidence persisted;
- denied sentinel events have no payload and zero transmitted bytes;
- source-preservation contract remains intact;
- policy decisions remain fail-closed;
- no new provider/network call surface;
- exact local-only scope and `NOT_OBSERVED` boundaries preserved.

Verdict: `PASS` or `NEEDS_WORK`.

## Certification union

The main agent reads all three memos, deduplicates findings, and records one union in the run ledger.

- If all three PASS and deterministic checks remain green -> proceed to closeout.
- If any justified blocker remains -> at most one bounded whole-branch remediation generation is permitted.

---

# 12. One permitted whole-branch remediation generation

If initial certification finds blockers:

1. freeze the certification findings; do not add speculative improvements;
2. partition only the justified blockers by exclusive write ownership;
3. use `systematic-debugging` before fixes;
4. for every behavior change add observed RED before production/schema change;
5. run candidate-level GREEN/regression;
6. integrate once;
7. rerun the deterministic verification boundary;
8. freeze a new SHA;
9. dispatch **three fresh** certifier lanes with the same A/B/C scopes.

No second whole-branch remediation generation is allowed under this plan.

If any material blocker remains after recertification:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK`

Do not enter an unbounded perfection loop.

---

# 13. Closeout evidence and remote durability

## 13.1 CERTIFIED_CANDIDATE_SHA

After the final successful whole-branch certification and all required commands are freshly rerun, record the exact content SHA as:

`CERTIFIED_CANDIDATE_SHA=<sha>`

The implementation receipt must say that substantive certification ran on this SHA.

## 13.2 Closeout bookkeeping

Only after `CERTIFIED_CANDIDATE_SHA` is fixed may the main agent update task-local evidence:

- `docs/agent-runs/run-20260912-issue13-residual/ledger.md`
- `docs/gate0/implementation-receipt.md`

The receipt must state:

- the three residuals and their disposition;
- exact synthetic checks performed;
- actual host process-boundary status (`NOT_OBSERVED` if unavailable);
- no real archive/media/model/provider/cloud/Gate1–3 execution;
- `CERTIFIED_CANDIDATE_SHA`;
- whether any later commit is evidence/documentation-only.

Do **not** update `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` from the execution controller.

After those bookkeeping commits, record:

`CLOSEOUT_HEAD_SHA=<sha>`

Do not claim that substantive tests ran on `CLOSEOUT_HEAD_SHA` unless they actually did.

## 13.3 Push and REMOTE_DURABILITY

Before push:

```bash
git fetch --prune origin
git diff --check
bash scripts/verify-workspace.sh
```

Run the required secret audit. Push non-force only if fast-forward safe.

After push:

```bash
git fetch --prune origin
```

Verify external ref equality:

```text
local main == origin/main == CLOSEOUT_HEAD_SHA
```

Then run:

```bash
bash scripts/verify-workspace.sh --require-pushed
```

Only this post-push observation records:

`REMOTE_DURABILITY=VERIFIED_AT_<CLOSEOUT_HEAD_SHA>`

Do not create another commit merely to make that commit self-attest its own remote state. If a durable remote-durability record is required after observation, use the GitHub Issue/status surface as a pointer or let the independent reconciliation agent record it in the global handoff after verifying the remote ref.

---

# 14. Exact terminal disposition semantics

## COMPLETE

Return:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`

only if all are true:

1. P0 shared residual contracts are internally valid and frozen;
2. R1 launcher/attestation production, propagation, synthetic sentinel evidence, persistence, and run-manifest binding are closed;
3. R2 legal stage order is enforced against durable predecessor state;
4. R3 semantic verifier consumes a complete candidate artifact set and establishes all named closure checks rather than structural-only PASS;
5. full Gate-0 synthetic suite is green with all still-applicable historical tests plus new Issue #13 tests;
6. full synthetic verifier command is green;
7. all three final certifiers PASS with no blocking finding;
8. policy/security/no-egress/source-preservation boundaries remain green;
9. no forbidden side effect occurred;
10. `CERTIFIED_CANDIDATE_SHA` is recorded accurately;
11. any post-certification bookkeeping diff is independently verified as evidence/documentation-only or receives appropriate revalidation;
12. safe non-force push succeeds and `--require-pushed` passes;
13. `REMOTE_DURABILITY` is independently observed;
14. unavailable real host bwrap/Python behavior, if still unavailable, is explicitly `NOT_OBSERVED` rather than silently promoted.

`COMPLETE` means **synthetic implementation/certification complete**, not Gate-0 experimental outcome PASS and not real-runtime feasibility established.

## NEEDS_WORK

Return:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK`

if any of the following remains after the single permitted recertification generation:

- R1/R2/R3 blocker not closed;
- final certifier blocker;
- full synthetic regression failure;
- semantic verifier false-PASS/closure gap;
- an implementation fix requires an unapproved architecture/spec decision;
- an unexpected direct dependency defect cannot be bounded safely;
- a forbidden side effect occurred;
- certification evidence cannot be bound to an immutable SHA.

**Do not** return NEEDS_WORK merely because the execution host lacks eligible bwrap/Python binaries, provided the synthetic/static implementation gap is genuinely closed and host execution remains correctly `NOT_OBSERVED`.

Synchronization state is reported separately as exactly one of:

- `SYNCED`
- `SYNC_BLOCKED_<reason>`

A correct synthetic candidate with failed remote synchronization is not `SYNCED` and must not be represented as remotely durable.

---

# 15. Durable evidence layout

The execution Goal, when separately approved, should create:

```text
docs/agent-runs/run-20260912-issue13-residual/
  ledger.md
  lanes/
    p0-contract.md
    r1-attestation.md
    r1-review.md
    r2-order.md
    r2-review.md
    r3-closure.md
    r3-review.md
    i1-cli.md
    i1-review.md
    cert-spec-interface.md
    cert-determinism-attestation.md
    cert-policy-security.md
    [whole-remediation.md if needed]
    [recert-spec-interface.md if needed]
    [recert-determinism-attestation.md if needed]
    [recert-policy-security.md if needed]
```

Every candidate memo records:

- run/lane id;
- exact base SHA;
- effective model/reasoning;
- exclusive write paths;
- RED command + observed failure reason;
- GREEN command;
- regression commands;
- candidate head SHA;
- changed paths;
- blockers/NOT_OBSERVED facts;
- compact handoff.

The main-owned ledger records dependency-materialized READY state. It must never state R2/R3/R1 as READY before `CONTRACT_FREEZE_SHA`, and I1 is never READY before accepted R1A+R2A immutable evidence.

---

# 16. Plan self-review

## Requirement coverage

- dependency structure: explicit in Sections 1 and 8–9;
- exclusive write sets: Section 2;
- shared schema/interface freeze: Section 3;
- RED tests + expected failures: Sections 3, 5, 6, 7, 9;
- minimal GREEN behavior: same task sections;
- regression commands: task sections + Section 10;
- review/certification boundaries: Sections 8, 11, 12;
- durable evidence paths: Section 15;
- exact stop conditions: Sections 12 and 14;
- COMPLETE/NEEDS_WORK semantics: Section 14;
- closeout SHA discipline: Section 13;
- no Pilot-1 activation: global constraints + terminal semantics.

## Placeholder scan

No implementation behavior is left as `TODO`/`TBD`. The only unresolved decision is explicit, bounded, and named in Section 4: the canonical preimage semantics for `argv_digest` / `mount_policy_digest`.

## Scope check

This remains one bounded residual-certification closure project. It deliberately excludes:

- real runtime certification;
- Gate-0 corpus/model experiment;
- Gate 1–3;
- Pilot-1 orchestration;
- generalized schema normalization;
- package/runtime migration;
- new scheduler/service/UI/storage systems.

## Internal consistency

- shared contracts serialize before parallel writers;
- R1/R2 path conflict is deferred to one I1 integration packet;
- R3 remains independent;
- TDD prerequisite precedes implementation;
- final certification is fresh and three-lane;
- closeout semantics avoid self-attesting SHA recursion;
- global project handoff remains independent-reconciliation owned.

---

# 17. Approval gate

This plan is executable only after the user approves it, including the Section 4 digest normalization rule.

Approval of this plan would authorize preparation of a separate Codex execution Goal; it would **not itself** authorize execution until that Goal is explicitly issued under the current user authorization boundary.

Pilot 1 remains blocked until the future Issue #13 run terminates with fresh `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE` and that result is independently reconciled into repository-backed project state.
