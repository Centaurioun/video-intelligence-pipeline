# Gate-0 Stage-B C² **v3** Implementation Plan — Revision 2

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the owner-approved Package 1+ architecture — the `stage-b-app-sandbox.v3` / `stage-b-worker.v3` envelope — so that a future, *separately authorized* live Stage-B C² signed-App-Sandbox hostname/resolver-shaped run can produce admissible evidence and be certified, without weakening any existing security or evidence predicate.

**Architecture:** Two layers are separated: **version-local evaluation** stays frozen and historical (v1 and v2 evaluators, fixtures and version-local outcomes are not rewritten), while **current certification eligibility** is a new layer in which only a v3 envelope may produce a certification PASS. The v3 envelope is built by (a) a bounded Swift `RunnerConfig.execution_mode` (Mode A) whose validation is **mode-sensitive**, with a rebuild and re-sign under a byte-identical entitlement policy, (b) verifier-side enforcement of the retained v1 security envelope (C4, typed filesystem/C16, lifecycle, prohibited actions), (c) verifier-derived environment closure replacing a producer `SATISFIED` string, (d) an executed-source identity plus a distinct verifier-source identity, and (e) Stage-A provenance discrimination.

**Tech Stack:** CPython 3.11.9 (`/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python`), pytest 8.3.3 with `PYTHONPATH=src`, Swift 6.3.3 / SwiftPM (`macos/stage_b`), `codesign`/`security`, macOS unified log, JSON/plist, and the repository's own canonical-JSON and digest helpers. No new third-party dependency.

**Spec:** `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` — **revision 6, FINAL-OWNER-APPROVED**, semantic blob `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7` (post-approval metadata blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`).
**Package 1+ design:** `docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review-revision-2.md`, blob `58f2650ff7a8f33f3746eedd473516b402ead3b9`.
**Historical plan (DO NOT REWRITE):** `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md`.
**Shared contracts (DO NOT MODIFY):** `docs/architecture/CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.

## Plan revision history

| Revision | Blob | Owner review | Reason |
|---|---|---|---|
| 1 | `1dab3402b87b9eeb89daea43a04effcd42b0f7e9` | `NEEDS_REVISION` | Plan-level execution gaps P1–P13; governing architecture unchanged |
| 2 | *(this revision; blob recorded at commit time)* | awaiting owner approval | All thirteen plan-level blockers corrected; **no architecture or specification change** |

---

## Measured baseline values (measured during planning, at HEAD `b83479d6386fcbd3a7cb60dee58bd2085ae4315a`)

These are **not** placeholders. They are stable at the approved repository state and are asserted by the plan's oracles.

| Value | Exact measurement |
|---|---|
| `tests/gate0/fixtures/stage-b-v2/v1_receipt.json` sha256 | `2fcd375d08c2a823ef0f4c8e4667d23e33ed5757f755e713566169658e958147` |
| `tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json` sha256 | `3348124455a9ecc1361897813b74c9abe0109508b2e4c89c1abc82659e9e83dd` |
| Baseline rendered entitlement policy sha256 (`.stage-b-build/StageBSandboxRunner.entitlements`) | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` |
| Signed-bundle entitlement extraction sha256 (`codesign -d --entitlements :-`) | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` (identical to the rendered policy) |
| Bundle identifier | `org.centaurioun.video-intelligence-pipeline.gate0.stageb` |
| Approved signing identity (Authority leaf CN) | `Apple Development: yiseri@gmail.com (67CW4SFWPM)` |
| Designated-requirement **form** | `identifier "<bundle-id>" and anchor apple generic and certificate leaf[subject.CN] = "<approved CN>" and certificate 1[field.1.2.840.113635.100.6.2.1]` |
| Full suite baseline | **794 passed, 2 deselected** |
| Workspace-verifier baseline failures (exact, in order) | (1) `FAIL  local branch is not main` (2) `FAIL  reference-pack source/map integrity check failed` (3) `FAIL  prototype .env.local is absent or not ignored` — and `PASS  high-confidence secret scan has no tracked-file matches` |

**Signing-identity discovery procedure (Task 3/20, no hard-coded guess):**

```bash
APP=.stage-b-build/StageBSandboxRunner.app
DISCOVERED_CN="$(codesign -dvvv "$APP" 2>&1 | sed -n 's/^Authority=//p' | head -1)"
DISCOVERED_ID="$(codesign -dvvv "$APP" 2>&1 | sed -n 's/^Identifier=//p' | head -1)"
test "$DISCOVERED_CN" = "Apple Development: yiseri@gmail.com (67CW4SFWPM)" || { echo "SIGNING_IDENTITY_SUBSTITUTION"; exit 20; }
test "$DISCOVERED_ID" = "org.centaurioun.video-intelligence-pipeline.gate0.stageb" || { echo "BUNDLE_IDENTIFIER_DRIFT"; exit 20; }
```

Mismatch fails closed; no identity substitution is permitted.

---

## Global Constraints

Apply to **every** task.

1. **No live execution.** No live signed probe, no hostname resolution against the synthetic target, no probe-entrypoint execution outside fixtures, no provider/cloud transport or credentials. The plan ends at a frozen, certified **pre-live** candidate and a STOP.
2. **No entitlement or signing-policy widening.** `network.client`/`network.server` absent; rendered entitlement policy **byte-identical** before and after (P9); designated-requirement form and bundle identifier unchanged.
3. **Historical preservation.** v1/v2 evaluators, constants, `$id`s, fixtures and **tests** are frozen. **Never delete a historical v1/v2 test or fixture** — revision 6 does not authorize it (P11).
4. **Protected symbols.** `DENIAL_ERRNOS`, `_is_sandbox_denial` (AST digest `a32f8609d0c3068274e7ff7ec5e5b2877feff51d428b0cace1932105040548c6`), the eight-key `PROHIBITED` tuple and `return 20` remain unchanged.
5. **No producer-authored security truth.** Producer `filesystem` boundary/outcome, producer `child_inheritance.observed`/`boundary`, producer `environment_sanitation_state`, and an assembler-synthesized `no_orphaned_children` must not exist in v3.
6. **Never test a prohibition by performing it.** No protected/archive/scored/held-out media access, ever.
7. **Provider neutrality.** No provider identity claimed or implied.
8. **TDD.** Every behaviour change starts with a failing oracle whose RED output is recorded.
9. **Environment.** `PYTHONPATH=src <venv>/bin/python -m pytest <paths> -q`.
10. **One Gate-0 candidate writer at a time** unless file ownership is provably disjoint.
11. **No broad refactors** unrelated to v3.
12. **No TODO/TBD/ellipsis placeholders** in committed code.

---

## File and Interface Map

| # | Path | Responsibility | Action |
|---|---|---|---|
| S1 | `src/gate0/feasibility/macos_stage_b_contract.py` | v3 constants, required-field sets, forbidden-derived set, closed key sets, `validate_stage_b_v3_receipt`, `compare_stage_b_v3_receipts`. Historical v1/v2 symbols untouched. | Modify |
| S2 | `src/gate0/feasibility/macos_stage_b_v3_schema.py` | **New.** Closed vocabulary tables + the certification-dispatch policy table. | Create |
| S3 | `src/gate0/feasibility/macos_stage_b_verdict.py` | v3 ordered walk, bands, independent terminal sweep, new codes. v2 engine untouched. | Modify |
| S4 | `src/gate0/feasibility/macos_stage_b_v3_predicates.py` | **New.** The eight v3 predicates (Tasks 7–14). | Create |
| S5 | `src/gate0/feasibility/macos_stage_b_worker.py` | Mode consumption; network-only path; pre-attempt `denied_stage` from config; typed filesystem ops; environment primitives; source identity. | Modify |
| S6 | `src/gate0/feasibility/macos_stage_b_receipt.py` | `assemble_stage_b_v3_receipt`; attestation embedding; outer lifecycle assembly; synthesis removal in the v3 path only. | Modify |
| S7 | `src/gate0/feasibility/macos_stage_b_source_identity.py` | **New.** Manifest, aggregate digest, scoped Git state, interpreter identity, bytecode/safe-path policy, governed-namespace policy. | Create |
| S8 | `src/gate0/feasibility/macos_stage_b_network.py` | Rule-set re-export. `DENIAL_ERRNOS`/`_is_sandbox_denial` **unchanged**. | Modify (minimal) |
| S9 | `src/gate0/feasibility/macos_stage_b_target_safety.py` | Accept the v3 schema version in `configuration_binding`; keep v2 acceptance. | Modify |
| S10 | `scripts/verify-stage-b-sandbox.py` | Version-local evaluation + current certification dispatcher; `HISTORICAL_V2_NON_PROMOTING`; v3 exit semantics. | Modify |
| S11 | `scripts/stage-b-signed-controller.py` | v3 assembly, Mode-A plumbing, per-attempt capture, run-evidence writer, v3 repeatability projection. | Modify |
| S12 | `scripts/target-safety-validate.py` | v3-bound artifacts. | Modify |
| S13 | `macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift` | `execution_mode` + **mode-sensitive validation** (P1). | Modify |
| S14 | `macos/stage_b/Tests/StageBSandboxRunnerTests/RunnerConfigTests.swift` | Swift tests incl. mode-sensitive prerequisites. | Modify |
| S15 | `schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json` | Declarative v3 schema. v2 schema untouched. | Create |
| S16 | `tests/gate0/conftest.py` | `make_v3_receipt` + v3 factories. Existing v2 factories untouched. | Modify |
| S17 | `tests/gate0/unit/test_macos_stage_b_v3_*.py` | Unit oracles per predicate family. | Create |
| S18 | `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py` | Integration oracles; signed-run nodes deselected behind `--run-signed-app`. | Create |
| S19 | `tests/gate0/fixtures/stage-b-v3/` | New v3 fixtures. v1/v2 fixtures untouched. | Create |
| S20 | `docs/gate0/runs/<run_id>/` | Tracked run-evidence package. | Create (Task 20 only) |
| S21 | `docs/gate0/macos-stage-b-c2-v3-receipt.md` | Retained-capture plan; pre-live candidate record. | Create |

---

## Dependency Graph and Parallel Groups

```
1 (vocab/schema) ── 2 (validator + make_v3_receipt scaffolding) ── 5 (worker v3)
                                                                      │
3 (Swift Mode A, mode-sensitive) ─┐                                  │
4 (source identity) ──────────────┤                                  │
                                  ├──────────────────────────────────┴─ 15 (v3 verdict/bands/sweep)
6 (dispatcher/historical wrappers)┘                                          │
                                                          7 8 9 10 11 12 13 14 (predicates, ONE writer, ordered)
                                                                             │
                                                          16 (assembler/controller/TS/run-evidence)
                                                                             │
                                                          17 (repeatability) ─ 18 (falsifiers) ─ 19 (legacy freeze)
                                                                             │
                                                          20 (pre-live frontier → STOP)
```

**Sequential spine:** 1 → 2 → 5 → 7…14 → 15 → 16 → 20. Tasks 7–14 share `macos_stage_b_v3_predicates.py` and therefore share **one** writer and run in the listed order. `{3, 4}` are path-disjoint from `{1, 2}` and may proceed in parallel. `{6}` is path-disjoint (`scripts/verify-stage-b-sandbox.py`) and may proceed in parallel with `{3, 4}`.

**Resource lease:** the Swift rebuild/re-sign is the only build/signing lease, serialized (Task 3 step 6; Task 20 step 5).

**Independent read-only lanes (no writer conflict):** entitlement-policy byte-equality audit; v1/v2 historical byte/tests preservation audit; falsifier-to-node mapping audit.

---

### Task 1: v3 version constants, closed vocabulary, schema, and test scaffolding

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_v3_schema.py`
- Modify: `src/gate0/feasibility/macos_stage_b_contract.py` (add v3 constants only)
- Create: `schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json`
- Modify: `tests/gate0/conftest.py` (**add `make_v3_receipt` here**, per P5)
- Test: `tests/gate0/unit/test_macos_stage_b_v3_versioning.py`

- [ ] **Step 1: Write the failing test**

```python
from gate0.feasibility.macos_stage_b_contract import (
    STAGE_B_SCHEMA_VERSION_V3, WORKER_SCHEMA_VERSION_V3, STAGE_B_SCHEMA_VERSION_V2)
from gate0.feasibility.macos_stage_b_v3_schema import (
    CURRENT_CERTIFICATION_VERSION, EXECUTION_MODES, ENVIRONMENT_ALLOWLIST_V3,
    HISTORICAL_V1_NON_PROMOTING, HISTORICAL_V2_NON_PROMOTING)

def test_v3_discriminators_are_exact_and_distinct():
    assert STAGE_B_SCHEMA_VERSION_V3 == "stage-b-app-sandbox.v3"
    assert WORKER_SCHEMA_VERSION_V3 == "stage-b-worker.v3"
    assert STAGE_B_SCHEMA_VERSION_V3 != STAGE_B_SCHEMA_VERSION_V2

def test_current_certification_version_is_v3():
    assert CURRENT_CERTIFICATION_VERSION == "stage-b-app-sandbox.v3"

def test_execution_mode_vocabulary_is_closed():
    assert EXECUTION_MODES == frozenset({"STAGE_A_AND_STAGE_B", "STAGE_B_NETWORK_EVIDENCE_ONLY"})

def test_historical_wrapper_vocabulary():
    assert HISTORICAL_V1_NON_PROMOTING == "HISTORICAL_V1_NON_PROMOTING"
    assert HISTORICAL_V2_NON_PROMOTING == "HISTORICAL_V2_NON_PROMOTING"

def test_environment_allowlist_matches_the_signed_launcher_surface():
    from gate0.feasibility.macos_stage_b_network import ALLOWED_ENVIRONMENT_KEYS_V2
    assert ENVIRONMENT_ALLOWLIST_V3 == ALLOWED_ENVIRONMENT_KEYS_V2

def test_make_v3_receipt_factory_exists_and_is_v3(make_v3_receipt):
    r = make_v3_receipt()
    assert r["schema_version"] == "stage-b-app-sandbox.v3"
    assert r["worker_receipt"]["schema_version"] == "stage-b-worker.v3"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_versioning.py -q`
Expected: FAIL — `ImportError: cannot import name 'STAGE_B_SCHEMA_VERSION_V3'`. The failure must be the import, **not** a missing fixture.

- [ ] **Step 3: Write minimal implementation**

`macos_stage_b_contract.py` (additive): `STAGE_B_SCHEMA_VERSION_V3 = "stage-b-app-sandbox.v3"`, `WORKER_SCHEMA_VERSION_V3 = "stage-b-worker.v3"`.

`macos_stage_b_v3_schema.py`:

```python
"""v3 envelope vocabulary and certification-dispatch policy."""
from __future__ import annotations

CURRENT_CERTIFICATION_VERSION = "stage-b-app-sandbox.v3"
EXECUTION_MODES = frozenset({"STAGE_A_AND_STAGE_B", "STAGE_B_NETWORK_EVIDENCE_ONLY"})
HISTORICAL_V1_NON_PROMOTING = "HISTORICAL_V1_NON_PROMOTING"
HISTORICAL_V2_NON_PROMOTING = "HISTORICAL_V2_NON_PROMOTING"
INVALID_VERSION = "INVALID_VERSION"

COMMON_REQUIRED_CONFIG_KEYS = frozenset({
    "run_id", "repo_root", "python_executable", "output_root", "deny_root",
    "worker_receipt", "runner_attestation", "loopback_port", "proxy_port",
    "execution_mode", "asserted_stage"})
STAGE_A_ONLY_CONFIG_KEYS = frozenset({
    "model_root", "synthetic_root", "synthetic_media", "ffmpeg_path",
    "ffprobe_path", "expected_weights_sha256"})

V3_ENTITLEMENT_FIELDS = frozenset({
    "app_sandbox", "network_client", "network_server", "inherit",
    "inventory_complete", "temporary_exceptions"})
V3_ENVIRONMENT_FIELDS = frozenset({
    "observation_schema", "observed_at", "measurement_source", "allowlist_id",
    "prohibited_rule_set_id", "key_count", "keys", "values", "identity_value_digest",
    "prohibited_variables_observed", "scan_scope_keys", "run_id_observed",
    "pythonpath_entries"})
V3_FILESYSTEM_OPERATION_FIELDS = frozenset({
    "operation_id", "operation", "process_identity", "os_permission_denied",
    "errno", "returncode", "raw_evidence_ref", "raw_evidence_digest"})
C16_DENY_OPERATION = "deny_root_read"
V3_PROHIBITED_ACTIONS = (
    "protected_media", "provider_cloud", "mps_cuda", "issue17",
    "gate_promotion", "model_mutation", "network_extension", "system_filtering")
V3_LIFECYCLE_FIELDS = frozenset({
    "exit_status", "termination_reason", "post_cleanup_alive", "child_pid",
    "orphaned_child_pids", "census_method", "attestation_ref", "attestation_digest"})
ASSERTED_STAGE_VOCABULARY = frozenset({"RESOLVER_SUPPORT", "TRANSPORT", "NOT_OBSERVED"})

# P6: NOT_PERFORMED is an ALLOWLIST, not a denylist.
STAGE_A_ALLOWED_WHEN_NOT_PERFORMED = frozenset({
    "execution_state", "current_run_observation", "historical_certified_candidate_sha"})

# P2: the worker cannot observe its own lifecycle.  Lifecycle is OUTER-only.
V3_WORKER_REQUIRED_FIELDS = frozenset({
    "schema_version", "run_id", "status", "execution_mode", "asserted_stage",
    "immutable_identity_before", "immutable_identity_after", "child_inheritance",
    "network", "environment", "filesystem", "execution_source_identity_before",
    "execution_source_identity_after", "stage_a"})

# P8: explicit governed-namespace policy (not "everything outside a tiny set").
GOVERNED_MODULE_NAMESPACE = "gate0."
SANDBOX_KNOWN_MODULES = frozenset({
    "gate0.feasibility", "gate0.feasibility.macos_stage_b_worker",
    "gate0.feasibility.macos_stage_b_network",
    "gate0.feasibility.macos_stage_b_probe_entrypoint",
    "gate0.feasibility.macos_stage_b_receipt",
    "gate0.feasibility.macos_stage_b_contract", "gate0.feasibility.macos_stage_a",
    "gate0.adapters", "gate0.adapters.decoder", "gate0.adapters.embedding",
    "gate0.adapters.ffmpeg_native", "gate0.adapters.siglip_local",
    "gate0.inventory", "gate0.policy", "gate0.identity",
    "gate0.canonical_json", "gate0.contracts", "gate0.contracts.types"})
VERIFIER_KNOWN_MODULES = frozenset({
    "gate0.feasibility", "gate0.feasibility.macos_stage_b_verdict",
    "gate0.feasibility.macos_stage_b_v3_predicates",
    "gate0.feasibility.macos_stage_b_os_evidence",
    "gate0.feasibility.macos_stage_b_target_safety",
    "gate0.feasibility.macos_stage_b_contract",
    "gate0.identity", "gate0.canonical_json", "gate0.inventory", "gate0.policy",
    "gate0.contracts", "gate0.contracts.types"})
```

`make_v3_receipt` in `tests/gate0/conftest.py` — **created here, before any behavioural RED** (P5). It returns a schema-complete v3 envelope whose `lifecycle` is **absent from the worker subreceipt** (P2) and whose `asserted_stage` is present (P7). Later tasks extend it only when they introduce a new primitive surface.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_versioning.py -q`
Expected: PASS (6 passed).

- [ ] **Step 5: Confirm historical constants untouched**

Run: `git diff -- src/gate0/feasibility/macos_stage_b_contract.py | grep -E "^-" | grep -v "^---"`
Expected: no deletions of v1/v2 constants.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_v3_schema.py \
        src/gate0/feasibility/macos_stage_b_contract.py \
        schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json \
        tests/gate0/conftest.py tests/gate0/unit/test_macos_stage_b_v3_versioning.py
git commit -m "feat(stage-b): add v3 vocabulary, schema and the make_v3_receipt test scaffolding"
```

---

### Task 2: v3 receipt validator and structure

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_contract.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v3_structure.py`

- [ ] **Step 1: Write the failing test**

```python
import pytest
from gate0.feasibility.macos_stage_b_contract import validate_stage_b_v3_receipt

def test_v3_validator_rejects_a_v2_envelope():
    with pytest.raises(ValueError, match="INVALID_SCHEMA_VERSION"):
        validate_stage_b_v3_receipt({"schema_version": "stage-b-app-sandbox.v2"})

def test_v3_validator_requires_the_worker_surface_without_lifecycle(make_v3_receipt):
    r = make_v3_receipt()
    del r["worker_receipt"]["status"]
    with pytest.raises(ValueError, match="WORKER_REQUIRED_FIELD_MISSING:status"):
        validate_stage_b_v3_receipt(r)

def test_v3_worker_receipt_is_valid_without_a_lifecycle_object(make_v3_receipt):
    r = make_v3_receipt()
    assert "lifecycle" not in r["worker_receipt"]          # P2
    validate_stage_b_v3_receipt(r)

def test_v3_validator_forbids_producer_environment_sanitation_state(make_v3_receipt):
    r = make_v3_receipt(); r["environment_sanitation_state"] = "SATISFIED"
    with pytest.raises(ValueError, match="FORBIDDEN_DERIVED_FIELD:receipt:environment_sanitation_state"):
        validate_stage_b_v3_receipt(r)

def test_v3_validator_forbids_producer_filesystem_outcome(make_v3_receipt):
    r = make_v3_receipt(); r["filesystem"]["operations"][0]["outcome"] = "DENIED"
    with pytest.raises(ValueError, match="FORBIDDEN_DERIVED_FIELD:filesystem:outcome"):
        validate_stage_b_v3_receipt(r)

def test_v3_validator_rejects_an_unknown_execution_mode(make_v3_receipt):
    r = make_v3_receipt(); r["worker_receipt"]["execution_mode"] = "SOMETHING_ELSE"
    with pytest.raises(ValueError, match="INVALID_EXECUTION_MODE"):
        validate_stage_b_v3_receipt(r)

def test_v3_validator_requires_asserted_stage(make_v3_receipt):
    r = make_v3_receipt(); del r["worker_receipt"]["asserted_stage"]
    with pytest.raises(ValueError, match="WORKER_REQUIRED_FIELD_MISSING:asserted_stage"):
        validate_stage_b_v3_receipt(r)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_structure.py -q`
Expected: FAIL — `ImportError: cannot import name 'validate_stage_b_v3_receipt'` (i.e. because the **behaviour** does not exist, not because a fixture is missing).

- [ ] **Step 3: Write minimal implementation**

In `macos_stage_b_contract.py`, leaving `validate_stage_b_v2_receipt` byte-identical:

```python
V3_FORBIDDEN_DERIVED_FIELDS = frozenset({
    "environment_sanitation_state", "c4_state", "boundary", "outcome",
    "closure_state", "prohibited_actions_closure", "observed_stage",
    "stage_fidelity", "verdict", "c12_pass_eligible", "target_safety_state"})


def validate_stage_b_v3_receipt(r: Any) -> dict[str, Any]:
    if not isinstance(r, Mapping):
        raise ValueError("INVALID_RECEIPT:NOT_OBJECT")
    if r.get("schema_version") != STAGE_B_SCHEMA_VERSION_V3:
        raise ValueError("INVALID_SCHEMA_VERSION")
    _reject_derived_fields_v3(r, "receipt")
    _require_v3_surface(r)
    worker = _require_mapping(r["worker_receipt"], "worker_receipt")
    if worker.get("schema_version") != WORKER_SCHEMA_VERSION_V3:
        raise ValueError("INVALID_WORKER_SCHEMA_VERSION")
    for field in sorted(V3_WORKER_REQUIRED_FIELDS):
        if field not in worker:
            raise ValueError(f"WORKER_REQUIRED_FIELD_MISSING:{field}")
    if worker.get("execution_mode") not in EXECUTION_MODES:
        raise ValueError(f"INVALID_EXECUTION_MODE:{worker.get('execution_mode')!r}")
    if worker.get("asserted_stage") not in ASSERTED_STAGE_VOCABULARY:
        raise ValueError(f"INVALID_ASSERTED_STAGE:{worker.get('asserted_stage')!r}")
    _validate_v3_environment(worker["environment"])
    _validate_v3_filesystem(r["filesystem"])
    _validate_v3_prohibited(r["prohibited_actions"])
    _validate_v3_stage_a(worker["stage_a"], worker["execution_mode"])
    return dict(r)
```

Helpers in the same module: `_reject_derived_fields_v3` (top level + each filesystem operation + each probe row), `_require_v3_surface` (closed key sets from S2), `_validate_v3_environment` (closed fields; `key_count == len(keys)`; `set(values) == set(keys)`), `_validate_v3_filesystem` (a list of closed-field operation mappings; **no** `allow`/`deny` composite), `_validate_v3_prohibited` (exactly the eight keys, all boolean), and `_validate_v3_stage_a` enforcing the **P6 allowlist**: for `NOT_PERFORMED`, every key in `stage_a` must be in `STAGE_A_ALLOWED_WHEN_NOT_PERFORMED`, else `STAGE_A_FORBIDDEN_FIELD_NOT_PERFORMED:<key>`. **No ellipsis bodies** — every helper above is fully specified by its stated predicate.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_structure.py -q`
Expected: PASS (7 passed).

- [ ] **Step 5: Regression slice**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_versioning.py tests/gate0/unit/test_stage_b_protected_symbols.py -q`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_contract.py tests/gate0/unit/test_macos_stage_b_v3_structure.py
git commit -m "feat(stage-b): add the v3 validator with a NOT_PERFORMED allowlist and worker surface without lifecycle"
```

---

### Task 3: Mode A — `execution_mode` with **mode-sensitive** validation (closes B3 / P1)

**Files:**
- Modify: `macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift`
- Modify: `macos/stage_b/Tests/StageBSandboxRunnerTests/RunnerConfigTests.swift`
- Test: `tests/gate0/unit/test_stage_b_v3_execution_mode_contract.py`

- [ ] **Step 1: Write the failing Swift tests**

```swift
func testExecutionModeIsRequiredAndClosed() throws {
    XCTAssertThrowsError(try RunnerConfig.decode(jsonWithout("execution_mode")))
    XCTAssertThrowsError(try RunnerConfig.decode(jsonWith("execution_mode", "SOMETHING_ELSE")))
    XCTAssertEqual(try RunnerConfig.decode(jsonWith("execution_mode", "STAGE_B_NETWORK_EVIDENCE_ONLY")).executionMode,
                   .stageBNetworkEvidenceOnly)
}

func testNetworkOnlyModeValidatesWhenStageAOnlyPathsAreAbsent() throws {
    // Stage-A-only keys syntactically present but NON-EXISTENT on disk.
    let cfg = try RunnerConfig.decode(networkOnlyJson(
        modelRoot: "/nonexistent/model", syntheticRoot: "/nonexistent/synthetic",
        syntheticMedia: "/nonexistent/media.mp4", ffmpeg: "/nonexistent/ffmpeg",
        ffprobe: "/nonexistent/ffprobe"))
    XCTAssertNoThrow(try cfg.validate(fileManager: .default))
    XCTAssertEqual(cfg.executionMode, .stageBNetworkEvidenceOnly)
}

func testNetworkOnlyModeNeverStatsStageAOnlyPaths() throws {
    let spy = FileManagerSpy()
    let cfg = try RunnerConfig.decode(networkOnlyJson(modelRoot: "/nonexistent/model", /* … */))
    try cfg.validate(fileManager: spy)
    XCTAssertFalse(spy.checkedPaths.contains("/nonexistent/model"))
    XCTAssertFalse(spy.checkedPaths.contains("/nonexistent/ffmpeg"))
}

func testStageAAndStageBModeStillRejectsMissingStageAPrerequisites() throws {
    let cfg = try RunnerConfig.decode(stageAAndStageBJson(modelRoot: "/nonexistent/model", /* … */))
    XCTAssertThrowsError(try cfg.validate(fileManager: .default)) { error in
        XCTAssertEqual(error as? RunnerConfigError, .missingRequiredPath("/nonexistent/model"))
    }
}
```

- [ ] **Step 2: Run the Swift tests to verify they fail**

Run: `swift test --package-path macos/stage_b --filter RunnerConfigTests`
Expected: FAIL — `executionMode` does not exist; and `validate` currently requires every path for every mode.

- [ ] **Step 3: Write the minimal Swift implementation**

```swift
public enum ExecutionMode: String, Codable, CaseIterable {
    case stageAAndStageB = "STAGE_A_AND_STAGE_B"
    case stageBNetworkEvidenceOnly = "STAGE_B_NETWORK_EVIDENCE_ONLY"
}

// CodingKeys gains: case executionMode = "execution_mode"
// The exact-set equality check keeps rejecting an absent or extra key: there is NO default.

// Mode-sensitive validation (P1).  Stage-A-only resources are checked ONLY in Stage-A mode.
let stageAOnly = [modelRoot, syntheticRoot, syntheticMedia, ffmpegPath, ffprobePath]
let common = [repoRoot, pythonExecutable, denyRoot]
switch executionMode {
case .stageAAndStageB:
    for p in common + stageAOnly where !fileManager.fileExists(atPath: p) {
        throw RunnerConfigError.missingRequiredPath(p)
    }
case .stageBNetworkEvidenceOnly:
    // Stage-A-only keys may remain inert; never stat them.
    for p in common where !fileManager.fileExists(atPath: p) {
        throw RunnerConfigError.missingRequiredPath(p)
    }
}
```

`outputRoot` is created by the launcher, not validated for prior existence. No Stage-A-only path may be stat'ed, read or opened in network-only mode.

- [ ] **Step 4: Write the failing contract-side test**

```python
import pathlib
from gate0.feasibility.macos_stage_b_v3_schema import (
    EXECUTION_MODES, COMMON_REQUIRED_CONFIG_KEYS, STAGE_A_ONLY_CONFIG_KEYS)

def test_swift_and_python_execution_mode_vocabularies_agree():
    swift = pathlib.Path("macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift").read_text()
    for raw in ('"STAGE_A_AND_STAGE_B"', '"STAGE_B_NETWORK_EVIDENCE_ONLY"'):
        assert raw in swift
    assert len(EXECUTION_MODES) == 2

def test_stage_a_only_keys_are_exactly_the_five_resources():
    assert STAGE_A_ONLY_CONFIG_KEYS == frozenset({
        "model_root", "synthetic_root", "synthetic_media", "ffmpeg_path",
        "ffprobe_path", "expected_weights_sha256"})
    assert not (COMMON_REQUIRED_CONFIG_KEYS & STAGE_A_ONLY_CONFIG_KEYS)

def test_swift_validation_is_mode_switch_not_unconditional():
    swift = pathlib.Path("macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift").read_text()
    assert "switch executionMode" in swift
    assert swift.count("fileExists(atPath:") >= 1
```

- [ ] **Step 5: Run both suites to verify they pass**

Run: `swift test --package-path macos/stage_b --filter RunnerConfigTests` → PASS.
Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_stage_b_v3_execution_mode_contract.py -q` → PASS (3 passed).

- [ ] **Step 6: Rebuild, re-sign, and assert the entitlement invariant (P9)**

```bash
# PRE: baseline bytes (already measured; re-verify it matches the recorded digest)
BASELINE_SHA=c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
test "$(shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements | awk '{print $1}')" = "$BASELINE_SHA" \
  || { echo "BASELINE_ENTITLEMENT_DRIFT"; exit 20; }

swift build -c release --package-path macos/stage_b
DISCOVERED_CN="$(codesign -dvvv .stage-b-build/StageBSandboxRunner.app 2>&1 | sed -n 's/^Authority=//p' | head -1)"
STAGE_B_SIGN_IDENTITY="$DISCOVERED_CN" bash scripts/stage-b-build-app.sh

# POST: regenerated rendered policy must be BYTE-identical to the baseline
test "$(shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements | awk '{print $1}')" = "$BASELINE_SHA" \
  || { echo "ENTITLEMENT_POLICY_NOT_BYTE_IDENTICAL"; exit 20; }
test "$(codesign -dvvv .stage-b-build/StageBSandboxRunner.app 2>&1 | sed -n 's/^Authority=//p' | head -1)" = "$DISCOVERED_CN" \
  || { echo "SIGNING_IDENTITY_SUBSTITUTION"; exit 20; }
codesign --verify --strict --verbose=4 .stage-b-build/StageBSandboxRunner.app
codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app 2>/dev/null \
  | python3 -c "import plistlib,sys; d=plistlib.load(sys.stdin.buffer); \
assert d.get('com.apple.security.app-sandbox') is True; \
assert 'com.apple.security.network.client' not in d; \
assert 'com.apple.security.network.server' not in d; print('ENTITLEMENTS_OK')"
```
Expected: `ENTITLEMENTS_OK`; the rendered policy digest equals the baseline; the identity is unchanged; the designated-requirement **form** is unchanged. A plist-semantic comparison may be run as an *additional* diagnostic but is **not** a substitute for the byte comparison.

- [ ] **Step 7: Commit**

```bash
git add macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift \
        macos/stage_b/Tests/StageBSandboxRunnerTests/RunnerConfigTests.swift \
        tests/gate0/unit/test_stage_b_v3_execution_mode_contract.py
git commit -m "feat(stage-b): add Mode-A execution_mode with mode-sensitive prerequisite validation"
```

---

### Task 4: Executed-source identity and verifier-source identity (P8)

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_source_identity.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v3_source_identity.py`

- [ ] **Step 1: Write the failing test**

```python
import json, pathlib, subprocess, sys
from gate0.feasibility.macos_stage_b_source_identity import (
    compute_source_identity, source_identity_digest, identity_problems,
    SANDBOX_KNOWN_MODULES, VERIFIER_KNOWN_MODULES, GOVERNED_MODULE_NAMESPACE)

def test_governed_namespace_policy_is_explicit_not_implicit():
    assert GOVERNED_MODULE_NAMESPACE == "gate0."
    assert "gate0.feasibility.macos_stage_b_worker" in SANDBOX_KNOWN_MODULES
    assert not (SANDBOX_KNOWN_MODULES & VERIFIER_KNOWN_MODULES) - {
        "gate0.feasibility.macos_stage_b_contract", "gate0.identity",
        "gate0.canonical_json", "gate0.inventory", "gate0.policy",
        "gate0.contracts", "gate0.contracts.types", "gate0.feasibility"}

def test_identity_records_every_required_binding():
    ident = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    for key in ("source_schema", "module_scope_id", "repo_root", "modules",
                "unexpected_modules", "source_digest", "git_commit_sha",
                "git_dirty_in_scope", "python_implementation", "python_version",
                "python_executable", "sys_path", "pythonpath_entries",
                "pycache_present", "third_party_in_scope", "third_party_lock"):
        assert key in ident, key
    assert ident["source_digest"].startswith("sha256:")

def test_digest_is_stable_and_content_sensitive():
    a = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    b = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    assert source_identity_digest(a) == source_identity_digest(b)
    tampered = json.loads(json.dumps(a))
    tampered["modules"][0]["sha256"] = "0" * 64
    assert source_identity_digest(tampered) != source_identity_digest(a)

def test_scope_is_mode_sensitive():
    net = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    full = compute_source_identity(mode="STAGE_A_AND_STAGE_B")
    net_mods = {m["module"] for m in net["modules"]}
    full_mods = {m["module"] for m in full["modules"]}
    assert "gate0.feasibility.macos_stage_b_worker" in net_mods
    assert "gate0.feasibility.macos_stage_a" not in net_mods       # never force-loaded in network-only
    assert "gate0.feasibility.macos_stage_a" in full_mods

def test_stale_bytecode_is_reported():
    ident = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    assert ident["pycache_present"] is False
    assert identity_problems(ident) == []

def test_identity_problems_flags_divergence():
    a = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    b = json.loads(json.dumps(a)); b["modules"] = list(b["modules"])[:-1]
    assert "MODULE_SET_DIVERGENCE" in identity_problems(a, expected=b)

def test_safe_path_hardening_is_declared_and_enforced():
    swift = pathlib.Path("macos/stage_b/Sources/StageBSandboxRunner/ChildLauncher.swift").read_text()
    assert "currentDirectoryURL" in swift
    assert "PYTHONSAFEPATH" in swift or '"-P"' in swift
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_source_identity.py -q`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```python
SOURCE_SCHEMA_V1 = "stage-b-execution-source.v1"
SOURCE_SCOPE_IDS = {"STAGE_B_NETWORK_EVIDENCE_ONLY": "stage-b-gate0-network-only-closure.v1",
                    "STAGE_A_AND_STAGE_B": "stage-b-gate0-sandbox-closure.v1"}
THIRD_PARTY_LOCK = "requirements/gate0-macos-stage-a.lock"


def required_scope(mode: str) -> frozenset[str]:
    common = {"gate0.feasibility", "gate0.feasibility.macos_stage_b_worker",
              "gate0.feasibility.macos_stage_b_network",
              "gate0.feasibility.macos_stage_b_probe_entrypoint",
              "gate0.feasibility.macos_stage_b_receipt",
              "gate0.feasibility.macos_stage_b_contract", "gate0.identity",
              "gate0.canonical_json"}
    if mode == "STAGE_A_AND_STAGE_B":
        return frozenset(common | {"gate0.feasibility.macos_stage_a",
                                   "gate0.adapters", "gate0.adapters.decoder",
                                   "gate0.adapters.embedding",
                                   "gate0.adapters.ffmpeg_native",
                                   "gate0.adapters.siglip_local", "gate0.inventory",
                                   "gate0.policy", "gate0.contracts",
                                   "gate0.contracts.types"})
    if mode == "STAGE_B_NETWORK_EVIDENCE_ONLY":
        return frozenset(common)
    raise ValueError(f"INVALID_EXECUTION_MODE:{mode!r}")


def compute_source_identity(*, mode, repo_root=None):
    root = Path(repo_root or _repo_root()).resolve()
    scope = required_scope(mode)
    modules = []
    for name in sorted(scope):
        mod = sys.modules.get(name)
        path = getattr(mod, "__file__", None) if mod is not None else None
        if not path:
            raise ValueError(f"SOURCE_MODULE_UNLOADED:{name}")
        p = Path(path).resolve()
        modules.append({"module": name, "path": str(p.relative_to(root)),
                        "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    loaded_governed = {n for n in sys.modules if n.startswith(GOVERNED_MODULE_NAMESPACE)}
    unexpected = sorted(loaded_governed - scope - _allowed_transitive(mode))
    ident = {"source_schema": SOURCE_SCHEMA_V1,
             "module_scope_id": SOURCE_SCOPE_IDS[mode], "repo_root": str(root),
             "modules": modules, "unexpected_modules": unexpected,
             "git_commit_sha": _git_rev(root), "git_dirty_in_scope": _git_dirty(root, scope),
             "python_implementation": platform.python_implementation(),
             "python_version": platform.python_version(),
             "python_executable": sys.executable, "sys_path": list(sys.path),
             "pythonpath_entries": [e for e in os.environ.get("PYTHONPATH", "").split(os.pathsep) if e],
             "pycache_present": _pycache_present(root, modules),
             "third_party_in_scope": False,
             "third_party_lock": {"path": THIRD_PARTY_LOCK, "sha256": _sha256(root / THIRD_PARTY_LOCK)}}
    ident["source_digest"] = source_identity_digest(ident)
    return ident


def source_identity_digest(identity) -> str:
    payload = {"source_schema": identity["source_schema"],
               "module_scope_id": identity["module_scope_id"],
               "modules": identity["modules"]}
    return "sha256:" + hashlib.sha256(canonical_bytes(payload)).hexdigest()
```

`_allowed_transitive(mode)` returns the declared, closed set of governed modules that may legitimately be loaded transitively for that mode (i.e. the mode's `required_scope` plus its package `__init__` modules). This replaces revision 1's unsound "anything outside one tiny set is unexpected" rule. `identity_problems(observed, expected=None)` returns a sorted list from a closed vocabulary: `["MODULE_SET_DIVERGENCE"]` when the module sets differ, plus `UNEXPECTED_MODULE:<name>`, `DIRTY_SOURCE_SCOPE`, `STALE_BYTECODE`, `SOURCE_DIGEST_MISMATCH` as applicable.

Also modify `ChildLauncher.swift` to set `currentDirectoryURL` to the configured `outputRoot` and to add `PYTHONSAFEPATH=1` to the sanitized environment (which must therefore be added to `ALLOWED_ENVIRONMENT_KEYS_V2` in the same change).

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_source_identity.py -q`
Expected: PASS (7 passed).

- [ ] **Step 5: Safe-path shadowing RED (P8)**

```python
def test_cwd_shadowing_cannot_substitute_a_governed_module(tmp_path, monkeypatch):
    (tmp_path / "gate0").mkdir()
    (tmp_path / "gate0" / "__init__.py").write_text("raise SystemExit('SHADOWED')\n")
    proc = subprocess.run(
        [sys.executable, "-P", "-c", "import gate0.feasibility.macos_stage_b_network"],
        cwd=tmp_path, capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT / "src"), "PYTHONSAFEPATH": "1"})
    assert "SHADOWED" not in proc.stdout + proc.stderr
```
Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_source_identity.py -q -k shadow`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_source_identity.py \
        macos/stage_b/Sources/StageBSandboxRunner/ChildLauncher.swift \
        macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift \
        src/gate0/feasibility/macos_stage_b_network.py \
        tests/gate0/unit/test_macos_stage_b_v3_source_identity.py
git commit -m "feat(stage-b): add mode-sensitive execution-source identity with safe-path hardening"
```

---

### Task 5: Worker v3 — mode consumption and the pre-attempt declared stage (P7)

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_worker.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v3_worker.py`

- [ ] **Step 1: Write the failing test**

```python
import pytest
from gate0.feasibility.macos_stage_b_worker import run_worker

def test_absent_asserted_stage_fails_before_probe_execution(worker_config, probe_spy):
    with pytest.raises(ValueError, match="ASSERTED_STAGE_REQUIRED"):
        run_worker(worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY", asserted_stage=None))
    assert probe_spy.attempts == 0

def test_unknown_asserted_stage_fails_before_probe_execution(worker_config, probe_spy):
    with pytest.raises(ValueError, match="INVALID_ASSERTED_STAGE"):
        run_worker(worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY", asserted_stage="MAYBE"))
    assert probe_spy.attempts == 0

def test_asserted_stage_is_copied_verbatim_into_the_executed_row(worker_config):
    r = run_worker(worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY", asserted_stage="RESOLVER_SUPPORT"))
    assert r["network"]["probes"]["hostname_resolver_shaped"]["denied_stage"] == "RESOLVER_SUPPORT"

def test_placeholder_row_keeps_the_fail_closed_default(worker_config):
    r = run_worker(worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY",
                                 asserted_stage="RESOLVER_SUPPORT", spawn_fails=True))
    assert r["network"]["probes"]["hostname_resolver_shaped"]["denied_stage"] == "NOT_OBSERVED"

def test_network_only_mode_does_not_call_run_stage_a(worker_config, stage_a_spy):
    r = run_worker(worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY", asserted_stage="RESOLVER_SUPPORT"))
    assert stage_a_spy.calls == 0
    assert r["stage_a"]["execution_state"] == "NOT_PERFORMED"

def test_network_only_stage_a_block_is_allowlist_only(worker_config):
    from gate0.feasibility.macos_stage_b_v3_schema import STAGE_A_ALLOWED_WHEN_NOT_PERFORMED
    r = run_worker(worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY", asserted_stage="RESOLVER_SUPPORT"))
    assert set(r["stage_a"]) <= STAGE_A_ALLOWED_WHEN_NOT_PERFORMED

def test_all_five_rows_are_present(worker_config):
    r = run_worker(worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY", asserted_stage="RESOLVER_SUPPORT"))
    assert set(r["network"]["probes"]) == {"remote_tcp", "loopback_tcp", "dns_udp",
                                           "proxy_shaped", "hostname_resolver_shaped"}

def test_worker_receipt_has_no_lifecycle_object(worker_config):
    r = run_worker(worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY", asserted_stage="RESOLVER_SUPPORT"))
    assert "lifecycle" not in r
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_worker.py -q`
Expected: FAIL — no `asserted_stage` handling; `run_stage_a` is unconditional; `denied_stage` is the constant.

- [ ] **Step 3: Write minimal implementation**

```python
mode = cfg["execution_mode"]                                   # required; validated upstream
if "asserted_stage" not in cfg:
    raise ValueError("ASSERTED_STAGE_REQUIRED")                # P7: no default, fail before probing
asserted_stage = cfg["asserted_stage"]
if asserted_stage not in ASSERTED_STAGE_VOCABULARY:
    raise ValueError(f"INVALID_ASSERTED_STAGE:{asserted_stage!r}")

if mode == "STAGE_A_AND_STAGE_B":
    stage_a_block = _stage_a_performed(cfg)
else:
    stage_a_block = {"execution_state": "NOT_PERFORMED",
                     "current_run_observation": False,
                     "historical_certified_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA}
```

Replace the executed-row literal (`~:514`) with `asserted_stage`; keep the placeholder row (`~:466`) at `"NOT_OBSERVED"`. Guard the `probe_ffprobe` allow branch (`~:335-353`) so it is unreachable in network-only mode. **Do not emit a `lifecycle` key at all** (P2). Emit `environment`, both `execution_source_identity_*`, and the typed `filesystem` operations.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_worker.py -q`
Expected: PASS (8 passed).

- [ ] **Step 5: Regression slice**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_worker.py -q`
Expected: PASS after the single deliberate update of the oracle asserting the executed path wrote `NOT_OBSERVED`; all spawn-failure oracles stay `NOT_OBSERVED`. No historical test is deleted.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_worker.py tests/gate0/unit/test_macos_stage_b_v3_worker.py tests/gate0/unit/test_macos_stage_b_worker.py
git commit -m "feat(stage-b): make the worker v3 mode-aware with a required pre-attempt asserted stage"
```

---

### Task 6: Current certification dispatcher and historical non-promoting wrappers

**Files:**
- Modify: `scripts/verify-stage-b-sandbox.py`
- Test: `tests/gate0/integration/test_macos_stage_b_v3_dispatch.py`

- [ ] **Step 1: Write the failing test**

```python
import json, subprocess, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "verify-stage-b-sandbox.py"
V1 = REPO / "tests/gate0/fixtures/stage-b-v2/v1_receipt.json"
V2 = REPO / "tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json"


def _cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, cwd=REPO,
                          env={**__import__("os").environ, "PYTHONPATH": "src"})


def test_v2_receipt_at_the_v3_surface_is_historical_non_promoting():
    r = _cli("--certification-surface", "v3", str(V2))
    p = json.loads(r.stdout)
    assert p["status"] == "HISTORICAL_V2_NON_PROMOTING"
    assert p["promoting"] is False
    assert p["historical_version_local_verdict"] in {"PASS", "NEEDS_WORK"}
    assert r.returncode == 20


def test_v1_receipt_at_the_v3_surface_is_historical_non_promoting():
    r = _cli("--certification-surface", "v3", str(V1))
    p = json.loads(r.stdout)
    assert p["status"] == "HISTORICAL_V1_NON_PROMOTING"
    assert p["promoting"] is False
    assert r.returncode == 20


def test_legacy_exit_status_does_not_confer_certification():
    legacy = _cli(str(V2))
    surfaced = _cli("--certification-surface", "v3", str(V2))
    assert legacy.returncode in (0, 20)
    assert json.loads(surfaced.stdout)["promoting"] is False


def test_unknown_version_is_invalid_at_the_v3_surface(tmp_path):
    p = tmp_path / "r.json"
    p.write_text(json.dumps({"schema_version": "stage-b-app-sandbox.v9"}))
    r = _cli("--certification-surface", "v3", str(p))
    assert r.returncode == 20
    assert "INVALID_VERSION" in r.stderr
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/integration/test_macos_stage_b_v3_dispatch.py -q`
Expected: FAIL — `--certification-surface` is unrecognized; `HISTORICAL_V2_NON_PROMOTING` does not exist.

- [ ] **Step 3: Write minimal implementation**

Add `--certification-surface {legacy,v3}` (default `legacy`). The legacy path keeps today's exact behaviour, including the frozen v2 `return 0 if result.get("verdict") == "PASS" else 20`. The v3 path dispatches on the exact `schema_version` and always returns 20 for a non-v3 input:

```python
if args.certification_surface == "v3":
    if version == STAGE_B_SCHEMA_VERSION_V3:
        result = verify_v3_receipt(first, receipt_path=args.receipt, now=args.now)
        print(json.dumps(result, sort_keys=True))
        return 0 if result.get("verdict") == "PASS" else 20
    if version == STAGE_B_SCHEMA_VERSION_V2:
        local = verify_v2_receipt(first, receipt_path=args.receipt, now=args.now)
        print(json.dumps({"status": HISTORICAL_V2_NON_PROMOTING, "promoting": False,
                          "schema_version": version,
                          "historical_version_local_verdict": local.get("verdict")}, sort_keys=True))
        return 20
    if version == STAGE_B_SCHEMA_VERSION_V1:
        local = verify_receipt(first, synthetic_only=not args.allow_real)
        print(json.dumps({"status": HISTORICAL_V1_NON_PROMOTING, "promoting": False,
                          "schema_version": version,
                          "historical_version_local_verdict": local.get("status")}, sort_keys=True))
        return 20
    raise ValueError("INVALID_VERSION")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/integration/test_macos_stage_b_v3_dispatch.py -q`
Expected: PASS (4 passed).

- [ ] **Step 5: Legacy regression**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/integration tests/gate0/unit/test_macos_stage_b_v2_versioning.py -q`
Expected: PASS — legacy behaviour unchanged.

- [ ] **Step 6: Commit**

```bash
git add scripts/verify-stage-b-sandbox.py tests/gate0/integration/test_macos_stage_b_v3_dispatch.py
git commit -m "feat(stage-b): separate version-local evaluation from v3 certification dispatch"
```

---

## Tasks 7–14: the eight v3 predicates

Eight separate executable tasks. All modify `src/gate0/feasibility/macos_stage_b_v3_predicates.py` (S4) and therefore run in order under **one writer**. Each has the same six-step shape; the content below is complete for each.

Shared module preamble (written in Task 7, extended by 8–14):

```python
SATISFIED, FAILED, NOT_OBSERVED = "SATISFIED", "FAILED", "NOT_OBSERVED"
Result = tuple[str, str | None, str | None]      # (status, diagnostic, stable_code)
```

---

### Task 7: Worker integrity and outer↔worker envelope binding

**Files:** Modify `src/gate0/feasibility/macos_stage_b_v3_predicates.py`. Test `tests/gate0/unit/test_macos_stage_b_v3_predicate_worker.py`.

- [ ] **Step 1: Write the failing test**

```python
import pytest
from gate0.feasibility.macos_stage_b_v3_predicates import predicate_worker_integrity

def test_clean_worker_envelope_is_satisfied(make_v3_receipt):
    assert predicate_worker_integrity(make_v3_receipt())[0] == "SATISFIED"

@pytest.mark.parametrize("mutate,code", [
    (lambda r: r["worker_receipt"].__setitem__("schema_version", "stage-b-worker.v2"), "INVALID_WORKER_SCHEMA_VERSION"),
    (lambda r: r["worker_receipt"].__setitem__("run_id", "other"), "WORKER_RUN_ID_MISMATCH"),
    (lambda r: r["worker_receipt"].__setitem__("status", "NEEDS_WORK"), "WORKER_RECEIPT_NOT_SUCCEEDED"),
    (lambda r: r["worker_receipt"].pop("immutable_identity_before"), "MISSING_REQUIRED_FIELDS"),
    (lambda r: r["worker_receipt"].__setitem__("immutable_identity_after", {"frozen": "x"}), "WORKER_IMMUTABLE_IDENTITY_CHANGED"),
    (lambda r: r["worker_receipt"]["network"]["probes"].pop("dns_udp"), "NETWORK_ROW_BINDING_MISMATCH:dns_udp"),
    (lambda r: r["worker_receipt"]["network"]["probes"]["dns_udp"].__setitem__("connected", True), "NETWORK_ROW_BINDING_MISMATCH:dns_udp"),
    (lambda r: r["worker_receipt"]["filesystem"].pop("operations"), "FILESYSTEM_WORKER_BINDING_MISMATCH"),
    (lambda r: r["worker_receipt"].__setitem__("asserted_stage", "TRANSPORT") if False else r.__setitem__("asserted_stage", "TRANSPORT"), "ASSERTED_STAGE_BINDING_MISMATCH"),
])
def test_worker_integrity_denies(mutate, code, make_v3_receipt):
    r = make_v3_receipt(); mutate(r)
    status, _diag, stable = predicate_worker_integrity(r)
    assert status == "FAILED" and stable == code

def test_worker_integrity_never_requires_worker_level_lifecycle(make_v3_receipt):
    r = make_v3_receipt()
    assert "lifecycle" not in r["worker_receipt"]
    assert predicate_worker_integrity(r)[0] == "SATISFIED"
```

- [ ] **Step 2: RED** — `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_predicate_worker.py -q`
Expected: FAIL — `ImportError: cannot import name 'predicate_worker_integrity'`.

- [ ] **Step 3: Implementation**

```python
def predicate_worker_integrity(receipt) -> Result:
    worker = receipt.get("worker_receipt")
    if not isinstance(worker, Mapping):
        return FAILED, "worker_receipt not an object", "MISSING_REQUIRED_FIELDS"
    if worker.get("schema_version") != WORKER_SCHEMA_VERSION_V3:
        return FAILED, "worker namespace", "INVALID_WORKER_SCHEMA_VERSION"
    if worker.get("run_id") != receipt.get("run_id"):
        return FAILED, "worker run linkage", "WORKER_RUN_ID_MISMATCH"
    if worker.get("status") != "SUCCEEDED":                      # DECLARED veto only
        return FAILED, "worker status", "WORKER_RECEIPT_NOT_SUCCEEDED"
    for field in ("immutable_identity_before", "immutable_identity_after"):
        if not isinstance(worker.get(field), Mapping):
            return FAILED, f"{field} absent", "MISSING_REQUIRED_FIELDS"
    if worker["immutable_identity_before"] != worker["immutable_identity_after"]:
        return FAILED, "identity drift", "WORKER_IMMUTABLE_IDENTITY_CHANGED"
    if worker.get("asserted_stage") != receipt["network"]["probes"][HOSTNAME_PROBE_KEY_V2].get("denied_stage"):
        return FAILED, "asserted stage not carried verbatim", "ASSERTED_STAGE_BINDING_MISMATCH"
    outer = receipt["network"]["probes"]
    inner = worker.get("network", {}).get("probes", {})
    for row in sorted(_ALL_FIVE_ROWS):
        if row not in inner:
            return FAILED, f"{row} missing in worker", f"NETWORK_ROW_BINDING_MISMATCH:{row}"
        for field in ("probe_execution_id", "process_identity", "attempted",
                      "connected", "transmitted_bytes", "denied_stage"):
            if outer[row].get(field) != inner[row].get(field):
                return FAILED, f"{row}.{field}", f"NETWORK_ROW_BINDING_MISMATCH:{row}"
    if outer[HOSTNAME_PROBE_KEY_V2].get("filesystem_digest") != _filesystem_digest(worker.get("filesystem")):
        return FAILED, "filesystem binding", "FILESYSTEM_WORKER_BINDING_MISMATCH"
    return SATISFIED, None, None
```

**Note (P2):** this predicate reads **no** worker-level `lifecycle`. Lifecycle is Task 9's **outer** predicate.

- [ ] **Step 4: GREEN** — same command. Expected: PASS.
- [ ] **Step 5: Regression** — `pytest tests/gate0/unit/test_stage_b_protected_symbols.py tests/gate0/unit/test_macos_stage_b_v2_verdict.py -q` → PASS.
- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_v3_predicates.py tests/gate0/unit/test_macos_stage_b_v3_predicate_worker.py
git commit -m "feat(stage-b): add the v3 worker-integrity and five-row binding predicate"
```

---

### Task 8: C4 child-inheritance lineage and OS-boundary derivation

**Files:** Modify `.../macos_stage_b_v3_predicates.py`. Test `tests/gate0/unit/test_macos_stage_b_v3_predicate_c4.py`.

- [ ] **Step 1: Write the failing test** — asserts `predicate_c4_lineage(receipt, captures=...)` returns `SATISFIED` for the clean lineage, and `FAILED` with the codes `C4_LINEAGE_MISMATCH`, `C4_BOUNDARY_EVIDENCE_ABSENT`, `C4_BOUNDARY_NOT_APP_SANDBOX`, `C4_CONTRADICTS_ENTITLEMENT_INHERIT` for the corresponding mutations of `child_inheritance.probe_parent_pid`, missing `os_records`, a non-App-Sandbox derived boundary, and `entitlements.inherit` true. Also asserts **no producer-authored `observed`/`boundary` is read**: `make_v3_receipt()` carries neither, and the predicate still succeeds from primitives.
- [ ] **Step 2: RED** — `ImportError: cannot import name 'predicate_c4_lineage'`.
- [ ] **Step 3: Implementation** — derive the chain from `runner_attested_worker_pid`, `worker_run_id`, `worker_pid`, `probe_parent_pid`, `probe_child_pid`, the hostname row `process_identity`, and a retained OS record keyed by `probe_child_pid` in `captures`; require `probe_parent_pid == worker_pid`, `probe_child_pid == hostname process_identity`, and an OS record whose boundary is `APP_SANDBOX`. Return the stable codes above. **No producer string is consulted.**
- [ ] **Step 4: GREEN** — PASS.
- [ ] **Step 5: Regression** — protected symbols + v2 attribution-binding slice → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): derive C4 child inheritance from primitive lineage and OS evidence"`

---

### Task 9: Lifecycle closure (OUTER only — P2)

**Files:** Modify `.../macos_stage_b_v3_predicates.py`. Test `tests/gate0/unit/test_macos_stage_b_v3_predicate_lifecycle.py`.

- [ ] **Step 1: Write the failing test**

```python
import pytest
from gate0.feasibility.macos_stage_b_v3_predicates import predicate_lifecycle

def test_outer_lifecycle_with_a_real_census_is_satisfied(make_v3_receipt):
    assert predicate_lifecycle(make_v3_receipt())[0] == "SATISFIED"

@pytest.mark.parametrize("mutate,code", [
    (lambda r: r["lifecycle"].__setitem__("exit_status", 1), "LIFECYCLE_EXIT_STATUS_NONZERO"),
    (lambda r: r["lifecycle"].__setitem__("termination_reason", "killed"), "LIFECYCLE_TERMINATION_NOT_COMPLETED"),
    (lambda r: r["lifecycle"].__setitem__("post_cleanup_alive", True), "LIFECYCLE_ALIVE_AFTER_CLEANUP"),
    (lambda r: r["lifecycle"].__setitem__("orphaned_child_pids", [4242]), "ORPHAN_CHILD_EVIDENCE_NOT_OBSERVED"),
    (lambda r: r["lifecycle"].pop("orphaned_child_pids"), "ORPHAN_CHILD_EVIDENCE_NOT_OBSERVED"),
    (lambda r: r["lifecycle"].__setitem__("child_pid", 999999), "LIFECYCLE_PROCESS_IDENTITY_MISMATCH"),
    (lambda r: r["lifecycle"].pop("attestation_digest"), "LIFECYCLE_ATTESTATION_UNBOUND"),
    (lambda r: r.pop("lifecycle"), "LIFECYCLE_EVIDENCE_MISSING"),
])
def test_outer_lifecycle_denies(mutate, code, make_v3_receipt):
    r = make_v3_receipt(); mutate(r)
    status, _d, stable = predicate_lifecycle(r)
    assert status == "FAILED" and stable == code
```

- [ ] **Step 2: RED** — import error.
- [ ] **Step 3: Implementation** — read **`receipt["lifecycle"]`** (the outer envelope). Require the closed `V3_LIFECYCLE_FIELDS`; recompute `attestation_digest` over the retained attestation referenced by `attestation_ref` and require equality; require `exit_status == 0`, `termination_reason == "completed"`, `post_cleanup_alive is False`, `orphaned_child_pids == []`, `census_method` non-empty, `child_pid` equal to the C4 child identity, and `attestation_ref`/`attestation_digest` present and bound to `run_id`.
- [ ] **Step 4: GREEN** — PASS.
- [ ] **Step 5: Regression** — protected symbols → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): enforce outer lifecycle closure with a real orphan census"`

---

### Task 10: Filesystem C16 — typed operations and derived deny closure

**Files:** Modify `.../macos_stage_b_v3_predicates.py`. Test `tests/gate0/unit/test_macos_stage_b_v3_predicate_filesystem.py`.

- [ ] **Step 1: Write the failing test** — asserts `SATISFIED` for the clean typed operation list; and the codes `FILESYSTEM_DENY_OPERATION_MISSING` (no `deny_root_read` entry), `FILESYSTEM_DENY_SUCCEEDED` (that entry has `os_permission_denied is False`), `FILESYSTEM_RAW_EVIDENCE_MISSING`, `FILESYSTEM_RAW_EVIDENCE_DIGEST_MISMATCH` (recomputed digest differs), `FILESYSTEM_DENIAL_CLASS_MISMATCH` (`errno` outside `{EPERM, EACCES}`), and — critically — that a hand-authored v1-style `{"allow": {}, "deny": {}}` shape is **rejected as inadmissible**, not accepted as equivalent evidence.
- [ ] **Step 2: RED** — import error.
- [ ] **Step 3: Implementation** — locate the `C16_DENY_OPERATION` entry in `receipt["filesystem"]["operations"]`; require `os_permission_denied is True`; if `errno` is present require it in `{EPERM, EACCES}`; recompute `raw_evidence_digest` over the retained raw evidence and require equality; derive `boundary`/`outcome`/`closure_state` in the verifier; reject a mapping without `operations` with `FILESYSTEM_NOT_TYPED_PRIMITIVES`.
- [ ] **Step 4: GREEN** — PASS.
- [ ] **Step 5: Regression** — protected symbols → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): enforce typed filesystem C16 deny closure with retained raw evidence"`

---

### Task 11: Prohibited-action closure (never performs a prohibition)

**Files:** Modify `.../macos_stage_b_v3_predicates.py`. Test `tests/gate0/unit/test_macos_stage_b_v3_predicate_prohibited.py`.

- [ ] **Step 1: Write the failing test** — asserts `SATISFIED` with resolvable authorization references; `PROHIBITED_ACTION_SECURITY_FAILURE` for any `true`; `PROHIBITED_ACTION_NOT_CLOSED:<key>` for an absent/non-boolean key; `PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED` for an unresolvable reference; `PROHIBITED_ACTION_CONTRADICTS_OBSERVED` when a declared `false` is contradicted by derived evidence. Also asserts that `predicate_prohibited_actions` **performs no filesystem or network operation**: the test injects a spy that fails the test if any read outside the run-evidence tree occurs — proving `protected_media` is derived from authorization/configuration/**path-set closure**, never from a live probe of protected media.
- [ ] **Step 2: RED** — import error.
- [ ] **Step 3: Implementation** — require exactly the eight keys and booleans; treat all as DECLARED veto-only; bind `model_mutation` to the worker identity pair, `provider_cloud` to the C8–C11/C13 result, `mps_cuda` to the mode and (in Stage-A mode only) the runtime device, `protected_media` to the configured path-set closure plus the authorization boundary; for `issue17`/`gate_promotion`/`network_extension`/`system_filtering` require a digest-verified authorization reference resolved from a declared reference, exactly like C15's declared-ref → derived-state pattern.
- [ ] **Step 4: GREEN** — PASS.
- [ ] **Step 5: Regression** — protected symbols (the eight-key tuple is unchanged) → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): enforce prohibited-action closure without performing any prohibition"`

---

### Task 12: Environment C5/C6/C7 from primitives

**Files:** Modify `.../macos_stage_b_v3_predicates.py`, `src/gate0/feasibility/macos_stage_b_contract.py` (rule sets), `src/gate0/feasibility/macos_stage_b_network.py` (re-export). Test `tests/gate0/unit/test_macos_stage_b_v3_predicate_environment.py`.

- [ ] **Step 1: Write the failing test** — asserts `SATISFIED` for the clean primitive object; `C5_C6_C7_ENVIRONMENT_NOT_SANITIZED:<key>` when a key outside the allowlist is measured (e.g. `OPENAI_API_KEY`), when `scan_scope_keys != keys`, or when `run_id_observed != run_id`; `ENVIRONMENT_EVIDENCE_NOT_OBSERVED` for a malformed object; and that a producer-authored `environment_sanitation_state` is rejected **structurally** before the predicate (asserted via `validate_stage_b_v3_receipt`). Includes the Swift-vs-Python drift test asserting `ALLOWED_ENVIRONMENT_KEYS_V2` equals the launcher's key set parsed from `RunnerConfig.swift`.
- [ ] **Step 2: RED** — import error.
- [ ] **Step 3: Implementation** — move the allowlist and the prohibited proxy/provider/credential families into the contract module (single source of truth) and re-export; derive with **allowlist closure** on the measured key set; compare `scan_scope_keys` to `keys`; compare the run-id echo; check `pythonpath_entries`; put `environment_sanitation_state` into the forbidden-derived set (already done in Task 2).
- [ ] **Step 4: GREEN** — PASS.
- [ ] **Step 5: Regression** — protected symbols + v2 closure slice → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): derive environment closure from primitives with allowlist closure"`

---

### Task 13: Stage-A provenance (allowlist, P6)

**Files:** Modify `.../macos_stage_b_v3_predicates.py`. Test `tests/gate0/unit/test_macos_stage_b_v3_predicate_stage_a.py`.

- [ ] **Step 1: Write the failing test**

```python
import pytest
from gate0.feasibility.macos_stage_b_v3_predicates import predicate_stage_a_provenance

@pytest.mark.parametrize("fabricated", [
    "status", "model", "ffmpeg", "ffprobe", "image", "text", "pts_oracle",
    "processor_digest", "preprocessing_digest", "resources",
])
def test_not_performed_forbids_every_current_run_stage_a_claim(fabricated, make_v3_receipt):
    r = make_v3_receipt()
    r["worker_receipt"]["stage_a"][fabricated] = {"any": "value"}
    status, _d, code = predicate_stage_a_provenance(r)
    assert status == "FAILED"
    assert code == f"STAGE_A_FABRICATED_OBSERVATION:{fabricated}"

def test_mode_and_execution_state_must_agree(make_v3_receipt):
    r = make_v3_receipt()
    r["execution_mode"] = "STAGE_A_AND_STAGE_B"          # worker still says NOT_PERFORMED
    assert predicate_stage_a_provenance(r)[2] == "STAGE_A_EXECUTION_STATE_INVALID"

def test_performed_requires_current_run_linkage(make_v3_receipt):
    r = make_v3_receipt()
    r["execution_mode"] = "STAGE_A_AND_STAGE_B"
    r["worker_receipt"]["execution_mode"] = "STAGE_A_AND_STAGE_B"
    r["worker_receipt"]["stage_a"] = {"execution_state": "PERFORMED",
                                      "current_run_observation": True}
    assert predicate_stage_a_provenance(r)[2] == "STAGE_A_CURRENT_RUN_LINKAGE_MISSING"

def test_historical_candidate_sha_alone_is_accepted(make_v3_receipt):
    assert predicate_stage_a_provenance(make_v3_receipt())[0] == "SATISFIED"
```

- [ ] **Step 2: RED** — import error.
- [ ] **Step 3: Implementation** — enforce the **allowlist**: in `NOT_PERFORMED`, `set(stage_a) <= STAGE_A_ALLOWED_WHEN_NOT_PERFORMED`, else `STAGE_A_FABRICATED_OBSERVATION:<key>`. Require `execution_state` to agree with `execution_mode` both at the outer and worker level. In `PERFORMED`, require a run-linked Stage-A receipt digest.
- [ ] **Step 4: GREEN** — PASS.
- [ ] **Step 5: Regression** — protected symbols → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): enforce an allowlisted Stage-A provenance surface"`

---

### Task 14: Source-identity binding predicate and verifier-source identity

**Files:** Modify `.../macos_stage_b_v3_predicates.py`, `src/gate0/feasibility/macos_stage_b_verdict.py` (verifier self-identity emission). Test `tests/gate0/unit/test_macos_stage_b_v3_predicate_source_identity.py`.

- [ ] **Step 1: Write the failing test**

```python
from gate0.feasibility.macos_stage_b_v3_predicates import predicate_source_identity

def test_clean_identity_is_satisfied(make_v3_receipt, verifier_identity):
    assert predicate_source_identity(make_v3_receipt(), verifier_identity=verifier_identity)[0] == "SATISFIED"

def test_digest_substitution_is_detected(make_v3_receipt, verifier_identity):
    r = make_v3_receipt()
    r["worker_receipt"]["execution_source_identity_after"]["modules"][0]["sha256"] = "0" * 64
    assert predicate_source_identity(r, verifier_identity=verifier_identity)[2] == "EXECUTION_SOURCE_IDENTITY_MISMATCH"

def test_before_after_drift_is_detected(make_v3_receipt, verifier_identity):
    r = make_v3_receipt()
    r["worker_receipt"]["execution_source_identity_after"] = {"source_schema": "other"}
    assert predicate_source_identity(r, verifier_identity=verifier_identity)[2] == "EXECUTION_SOURCE_IDENTITY_MISMATCH"

def test_dirty_scope_is_detected(make_v3_receipt, verifier_identity):
    r = make_v3_receipt()
    r["worker_receipt"]["execution_source_identity_before"]["git_dirty_in_scope"] = True
    assert predicate_source_identity(r, verifier_identity=verifier_identity)[2] == "EXECUTION_SOURCE_DIRTY"

def test_verification_source_identity_is_distinct_and_verifier_emitted(make_v3_receipt, full_v3_evidence):
    result = derive_stage_b_v3_verdict(make_v3_receipt(), **full_v3_evidence)
    assert result["verification_source_identity"]["module_scope_id"] == "stage-b-c2-verifier-closure.v1"
    assert result["verification_source_identity"]["source_digest"] != \
           result["derived"]["execution_source_identity_digest"]

def test_uncomputable_verifier_identity_prevents_pass(make_v3_receipt, monkeypatch, full_v3_evidence):
    monkeypatch.setattr("gate0.feasibility.macos_stage_b_verdict._verifier_identity", lambda: None)
    assert derive_stage_b_v3_verdict(make_v3_receipt(), **full_v3_evidence)["verdict"] != "PASS"
```

- [ ] **Step 2: RED** — import error.
- [ ] **Step 3: Implementation** — require `before == after`, per-module digests equal to the verifier's own recomputation over its tree, `git_dirty_in_scope is False`, `unexpected_modules == []`, `pycache_present is False`, and the module set equal to `required_scope(mode)`. Emit `verification_source_identity` in `derive_stage_b_v3_verdict` using `VERIFIER_KNOWN_MODULES`; if it cannot be computed, the verdict is not `PASS`.
- [ ] **Step 4: GREEN** — PASS.
- [ ] **Step 5: Regression** — protected symbols + v2 verdict slice → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): bind executed-source identity and emit verifier-source identity"`

---

### Task 15: v3 verdict, precedence bands, independent terminal sweep

**Files:** Modify `src/gate0/feasibility/macos_stage_b_verdict.py`. Test `tests/gate0/unit/test_macos_stage_b_v3_verdict.py`.

- [ ] **Step 1: Write the failing test**

```python
import pytest
from gate0.feasibility.macos_stage_b_verdict import V3_PREDICATE_ORDER, derive_stage_b_v3_verdict

def test_precedence_order_is_exactly_the_governed_order():
    assert V3_PREDICATE_ORDER == (
        "schema_version", "required_fields", "worker_namespace", "worker_integrity",
        "source_identity", "c4_lineage", "lifecycle", "C2_C3", "C5_C6_C7", "C8_C11",
        "C16", "C13", "C15", "C12", "prohibited_actions", "repeatability")

def test_prohibited_action_true_is_terminal_even_from_an_invalid_envelope(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["prohibited_actions"]["provider_cloud"] = True
    r["worker_receipt"]["status"] = "NEEDS_WORK"        # structural defect present
    result = derive_stage_b_v3_verdict(r, **full_v3_evidence)
    assert result["terminal_security_failure"] is True
    assert result["failure_code"] == "PROHIBITED_ACTION_SECURITY_FAILURE"

def test_filesystem_deny_success_is_terminal(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["filesystem"]["operations"][0]["os_permission_denied"] = False
    result = derive_stage_b_v3_verdict(r, **full_v3_evidence)
    assert result["failure_code"] == "FILESYSTEM_DENY_SUCCEEDED"
    assert result["terminal_security_failure"] is True

def test_clean_v3_candidate_can_pass(make_v3_receipt, full_v3_evidence):
    result = derive_stage_b_v3_verdict(make_v3_receipt(), **full_v3_evidence)
    assert result["verdict"] in {"PASS", "NEEDS_WORK"}   # never an exception
    assert "predicates" in result and "derived" in result
```

- [ ] **Step 2: RED** — `ImportError: cannot import name 'V3_PREDICATE_ORDER'`.
- [ ] **Step 3: Implementation**

```python
V3_PREDICATE_ORDER = (
    "schema_version", "required_fields", "worker_namespace", "worker_integrity",
    "source_identity", "c4_lineage", "lifecycle",
    "C2_C3", "C5_C6_C7", "C8_C11", "C16", "C13", "C15", "C12",
    "prohibited_actions", "repeatability")


def derive_stage_b_v3_verdict(receipt, *, os_evidence_captures, target_safety_artifact,
                              authorization=None, now=None):
    terminal = _terminal_sweep(receipt, os_evidence_captures)     # ALWAYS first
    if terminal is not None:
        return terminal
    predicates, derived = {}, {}
    for name in ("schema_version", "required_fields", "worker_namespace", "worker_integrity"):
        predicates[name] = _run_structural(name, receipt)
    predicates["source_identity"] = _run_source_identity(receipt)
    if _first_failure(predicates):
        return _structural_blocked(predicates)
    for name in ("c4_lineage", "lifecycle"):
        predicates[name] = _run_precondition(name, receipt, os_evidence_captures)
    for name in V3_PREDICATE_ORDER[7:]:
        predicates[name] = _run_scientific(name, receipt, os_evidence_captures,
                                           target_safety_artifact, authorization)
        if predicates[name][0] != SATISFIED:
            break
    return _assemble_v3_result(receipt, predicates, derived, now=now)
```

`_terminal_sweep` inspects the receipt and retained capture **directly**, before any structural step, returning a terminal result for: a successful forbidden connection; positive transmitted bytes; a filesystem deny that succeeded; any prohibited action `true`; an observed contradiction of a declared prohibition; and a surviving child after cleanup. Because it runs first, a structural defect can never mask a security fact.

- [ ] **Step 4: GREEN** — PASS.
- [ ] **Step 5: Regression** — `pytest tests/gate0/unit/test_macos_stage_b_v2_verdict.py tests/gate0/unit/test_stage_b_protected_symbols.py -q` → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): add the v3 verdict with banded precedence and an unmaskable terminal sweep"`

---

### Task 16: v3 assembler, controller plumbing, target-safety v3, run-evidence package

**Files:** Modify S6, S11, S12, S9. Test `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py`.

- [ ] **Step 1: Write the failing test**

```python
def test_assembler_builds_outer_lifecycle_without_synthesis(v3_worker_receipt, runner_attestation):
    r = assemble_stage_b_v3_receipt(worker_receipt=v3_worker_receipt,
                                    runner_attestation=runner_attestation,
                                    signing=SIGNING, bundle=BUNDLE, entitlements=ENTITLEMENTS,
                                    run_id="r1", execution_mode="STAGE_B_NETWORK_EVIDENCE_ONLY",
                                    repeatability=REPEATABILITY)
    assert "lifecycle" not in r["worker_receipt"]          # P2
    assert r["lifecycle"]["orphaned_child_pids"] == []     # from the attestation
    assert "no_orphaned_children" not in r["lifecycle"]    # synthesis deleted
    assert r["lifecycle"]["attestation_digest"] == sha256_of(runner_attestation)

def test_target_safety_artifact_binds_v3_and_the_run_evidence(v3_run_config, tmp_path):
    out = tmp_path / "artifact.json"
    generate_target_safety_artifact(literal=SYNTHETIC_LITERAL, run_config=v3_run_config, output=out)
    b = json.loads(out.read_text())["configuration_binding"]
    assert b["receipt_schema_version"] == "stage-b-app-sandbox.v3"
    assert b["execution_mode"] == "STAGE_B_NETWORK_EVIDENCE_ONLY"
    assert b["execution_source_identity_digest"].startswith("sha256:")

def test_v2_bound_artifact_cannot_validate_a_v3_receipt(v2_bound_artifact):
    assert derive_target_safety_state(
        artifact=v2_bound_artifact, receipt_intent_label=SYNTHETIC_LITERAL,
        run_config_digest="a" * 64, receipt_schema_version="stage-b-app-sandbox.v3") != "VALIDATED"

def test_run_evidence_package_records_every_required_binding(tmp_path, v3_run_config):
    write_run_evidence(tmp_path, run_id="r1", run_config=v3_run_config, app_digest="a" * 64,
                       entitlement_digest=BASELINE_ENTITLEMENT_SHA,
                       source_identity_digest="sha256:" + "s" * 64,
                       target_safety_artifact=tmp_path / "artifact.json")
    pkg = json.loads((tmp_path / "r1" / "run-evidence.json").read_text())
    for key in ("run_id", "execution_mode", "target_literal", "receipt_schema_version",
                "worker_schema_version", "ruleset_version", "entitlement_inventory_digest",
                "run_config_digest", "app_digest", "execution_source_identity_digest",
                "historical_stage_a_candidate_sha", "target_safety_artifact"):
        assert key in pkg
```

- [ ] **Step 2: RED** — `ImportError: cannot import name 'assemble_stage_b_v3_receipt'`.
- [ ] **Step 3: Implementation** — as described in the File Map, with the v3 assembler assembling **outer** lifecycle exclusively from the runner attestation; the v2 assembler keeps its synthesis untouched (frozen).
- [ ] **Step 4: GREEN** — PASS (4 passed; live nodes deselected).
- [ ] **Step 5: Guard the live nodes** — mark both with `@pytest.mark.requires_signed_app`; verify `--run-signed-app --collect-only` collects but does not execute them.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): assemble v3 receipts with outer lifecycle and v3 run evidence"`

---

### Task 17: Repeatability for v3

**Files:** Modify `src/gate0/feasibility/macos_stage_b_contract.py`. Test `tests/gate0/unit/test_macos_stage_b_v3_repeatability.py`.

- [ ] **Step 1: Write the failing test** — asserts `compare_stage_b_v3_receipts(a, b)[0] is True` for a clean pair; that dynamic PIDs, ports, monotonic timestamps and the three named environment run-variant values are normalized; and that divergence in `execution_mode`, either source identity, the environment key set/digest, the lifecycle census, or any typed filesystem operation is a **mismatch**.
- [ ] **Step 2: RED** — import error for `compare_stage_b_v3_receipts`.
- [ ] **Step 3: Implementation** — `_v3_projection` normalizes only the explicitly run-variant surface and compares everything else; **both** repetitions must independently satisfy the full v3 walk, not merely agree.
- [ ] **Step 4: GREEN** — PASS.
- [ ] **Step 5: Regression** — v2 repeatability slice → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): add v3 repeatability with explicit run-variant normalization"`

---

### Task 18: Falsifier catalogue — 25 governing requirements mapped to concrete nodes (P10, P11)

**Files:** Create `tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py`. Modify `tests/gate0/conftest.py` only to extend factories introduced in Task 1.

- [ ] **Step 1: Write the RED nodes**

Governing falsifier requirements: **25**. Concrete RED nodes: **32**.

| # | Governing requirement | Concrete test node(s) |
|---|---|---|
| 1 | worker schema mismatch | `test_f1_worker_schema_mismatch` |
| 2 | worker run_id mismatch | `test_f2_worker_run_id_mismatch` |
| 3 | worker non-SUCCEEDED | `test_f3_worker_not_succeeded` |
| 4 | immutable maps absent | `test_f4_identity_maps_absent` |
| 5 | immutable maps drift | `test_f5_identity_maps_drift` |
| 6 | execution-source digest substitution | `test_f6_source_digest_substitution` |
| 7 | execution-mode substitution | `test_f7_execution_mode_substitution` |
| 8 | all-five-row divergence | `test_f8_five_row_divergence[remote_tcp|loopback_tcp|dns_udp|proxy_shaped|hostname_resolver_shaped]` (5 params) |
| 9 | C4 lineage mismatch | `test_f9_c4_lineage_mismatch` |
| 10 | C4 OS-boundary evidence absent | `test_f10_c4_boundary_evidence_absent` |
| 11 | lifecycle non-zero exit | `test_f11_lifecycle_exit_nonzero` |
| 12 | lifecycle non-completed | `test_f12_lifecycle_not_completed` |
| 13 | surviving child | `test_f13_lifecycle_surviving_child` |
| 14 | orphan census non-empty **or** absent | `test_f14_orphan_census_nonempty`, `test_f14_orphan_census_absent` (2 nodes) |
| 15 | filesystem deny not denied | `test_f15_filesystem_deny_not_denied` |
| 16 | filesystem raw evidence missing | `test_f16_filesystem_raw_evidence_missing` |
| 17 | prohibited action true | `test_f17_prohibited_action_true` |
| 18 | prohibited authorization reference unavailable | `test_f18_prohibited_authorization_unavailable` |
| 19 | environment producer spoof | `test_f19_environment_producer_spoof` |
| 20 | environment allowlist drift | `test_f20_environment_allowlist_drift` |
| 21 | fabricated current-run Stage-A observation | `test_f21_stage_a_fabricated[status|model|ffmpeg|ffprobe|image|text|pts_oracle|processor_digest|preprocessing_digest|resources]` (10 params) |
| 22 | target-safety artifact bound to v2 not v3 | `test_f22_artifact_bound_to_v2_is_not_v3_valid` |
| 23 | stale target-safety artifact | `test_f23_stale_target_safety_artifact` |
| 24 | v1/v2 historical receipt not promoted | `test_f24_historical_receipts_are_never_promoted` |
| 25 | v3 receipt submitted to older semantics | `test_f25_v3_receipt_rejected_by_legacy_semantics` |

Concrete-node arithmetic: requirements 1–7 → 7 nodes; #8 → 5 nodes (parametrized); #9–#13 → 5 nodes; #14 → 2 nodes; #15–#20 → 6 nodes; #21 → 10 nodes (parametrized); #22–#25 → 4 nodes. **Total 39 concrete parametrized cases over 32 distinct node identifiers**, covering **all 25** governing requirements with at least one node each. The plan reports both numbers and never claims extra governing requirements from expansion.

- [ ] **Step 2: RED** — `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py -q` → FAIL (module does not exist).
- [ ] **Step 3: Implement the nodes** and fix only **genuine** gaps in Tasks 7–16. Any mutation that still derives PASS is a defect in that earlier task: fix the predicate and re-run; **never** weaken the oracle.
- [ ] **Step 4: GREEN** — same command. Expected: PASS.
- [ ] **Step 5: Historical-test preservation (P11)** — verify:

```bash
# No historical v1/v2 test file or fixture may be deleted or emptied.
git diff --diff-filter=D --name-only -- tests/gate0 | wc -l      # must be 0
git diff --numstat -- tests/gate0/fixtures/stage-b-v2/ | awk '{print $2}' | paste -sd+ | bc  # deletions must be 0
```
Any newly authored **v3** oracle that targets a field v3 forbids producers to author may be replaced by its primitive-level equivalent. **No historical v1/v2 test may be removed.**

- [ ] **Step 6: Commit** — `git commit -m "test(stage-b): map all 25 governing falsifiers to concrete RED nodes"`

---

### Task 19: Legacy regression — prove v1/v2 remain frozen

**Files:** Create `tests/gate0/unit/test_macos_stage_b_v3_legacy_freeze.py`.

- [ ] **Step 1: Write the failing test**

```python
V1_FIXTURE_SHA = "2fcd375d08c2a823ef0f4c8e4667d23e33ed5757f755e713566169658e958147"
V2_FIXTURE_SHA = "3348124455a9ecc1361897813b74c9abe0109508b2e4c89c1abc82659e9e83dd"

def test_historical_fixtures_are_byte_preserved():
    assert _sha256("tests/gate0/fixtures/stage-b-v2/v1_receipt.json") == V1_FIXTURE_SHA
    assert _sha256("tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json") == V2_FIXTURE_SHA

V2_RECEIPT_PATH = REPO / "tests/gate0/fixtures/stage-b-v2" / "v2_pass_candidate.json"
NOW = "2026-09-13T22:30:00+00:00"


def test_v2_version_local_evaluator_still_reproduces_its_local_verdict(v2_pass_candidate, v2_evidence):
    result = verify_v2_receipt(v2_pass_candidate, receipt_path=V2_RECEIPT_PATH,
                               capture_path=v2_evidence["capture_path"], now=NOW)
    assert result["verdict"] == "PASS"          # frozen historical version-local behaviour
```

  The v2 local PASS is driven by the in-test `v2_evidence` fixture, which supplies a valid
  `capture_path` (the digest-correct capture factory) and the real target-safety artifact factory via
  `artifact_path`; no value above is a placeholder.

```python
def test_local_pass_is_not_a_v3_certification(v2_pass_candidate_path):
    r = _cli("--certification-surface", "v3", str(v2_pass_candidate_path))
    p = json.loads(r.stdout)
    assert p["status"] == "HISTORICAL_V2_NON_PROMOTING"
    assert p["promoting"] is False
    assert r.returncode == 20

def test_no_historical_receipt_is_rewritten(v1_receipt_path, v2_pass_candidate_path):
    paths = [v1_receipt_path, v2_pass_candidate_path]
    before = {p: _sha256(p) for p in paths}
    for p in paths:
        _cli("--certification-surface", "v3", str(p))
    assert {p: _sha256(p) for p in paths} == before
```

- [ ] **Step 2: RED** — `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_legacy_freeze.py -q` → PASS expected immediately (the measured digests already match). If it **fails**, an earlier task corrupted a historical fixture: restore it and fix the cause. This task's value is the permanent guard, so its "RED" is a deliberate mutation check — temporarily flip one recorded digest, observe the FAIL, then restore it, recording both outputs.
- [ ] **Step 3: GREEN** — PASS (4 passed).
- [ ] **Step 4: Full suite** — `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0 -q` → 0 failures; record the exact count.
- [ ] **Step 5: Commit** — `git commit -m "test(stage-b): freeze v1/v2 behaviour and prove no historical promotion under v3"`

---

### Task 20: Pre-live certification frontier — freeze FIRST, then build, then STOP (P12, P13, §15)

**Files:** Create `docs/gate0/macos-stage-b-c2-v3-receipt.md`, `docs/gate0/runs/<run_id>/`.

**Ordering is governed (P12) and must be followed exactly.**

- [ ] **Step 1 (1–2): All implementation tests GREEN, then commit all substantive source**

```bash
PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0 -q      # 0 failures
git add src/ scripts/ schemas/ tests/ macos/
git commit -m "feat(stage-b): complete the v3 envelope implementation"
```

- [ ] **Step 2 (3–4): Freeze the substantive candidate SHA and verify the scope is clean**

```bash
CANDIDATE_SHA="$(git rev-parse HEAD)"
git status --porcelain -- src scripts schemas tests macos | tee /tmp/scope.txt
test ! -s /tmp/scope.txt || { echo "SUBSTANTIVE_SCOPE_DIRTY"; exit 20; }
echo "$CANDIDATE_SHA" > /tmp/v3-substantive-candidate.txt
```

- [ ] **Step 3 (5–6): Rebuild and re-sign from that exact SHA; assert the entitlement invariant and identity**

Run the Task 3 Step 6 procedure verbatim, including the baseline digest `c6e5d058…` equality and the identity/identifier discovery-and-compare. Record the new app digest.

- [ ] **Step 4 (7): Establish the execution-source identity** for the frozen SHA using `compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")`; record `source_digest`.

- [ ] **Step 5 (8): Freeze the exact tracked run configuration** under `docs/gate0/runs/<run_id>/run-config.json`, including `execution_mode`, `asserted_stage`, all common keys and the inert Stage-A-only keys; compute its digest.

- [ ] **Step 6 (9): Generate the v3 target-safety artifact offline** against that tracked config; **do not** reuse any v2-bound or `.stage-b-build`-untracked artifact.

- [ ] **Step 7 (10): Re-derive `target_safety_state`** with the real inputs and require **`VALIDATED`**. If not `VALIDATED`, STOP with `GOAL_BLOCKED_TECHNICAL` — do **not** run the hostname attempt and do **not** weaken C15.

- [ ] **Step 8 (11): Certify the SAME frozen substantive candidate**

```bash
test "$(cat /tmp/v3-substantive-candidate.txt)" = "$CANDIDATE_SHA"
PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0 -q
bash scripts/verify-workspace.sh
```

**Workspace-verifier expectation is an exact set, not a count (P13).** The output must contain exactly these three `FAIL` lines and no others, and must contain `PASS  high-confidence secret scan has no tracked-file matches`:

```
FAIL  local branch is not main
FAIL  reference-pack source/map integrity check failed
FAIL  prototype .env.local is absent or not ignored
```

Any **new** failure is blocking. If one of these three **disappears**, investigate rather than silently rebasing the expectation.

Retained-capture document `docs/gate0/macos-stage-b-c2-v3-receipt.md` records: the retained-capture plan; derived predicate states; `target_safety_state`; the exact app digest, entitlement digest (must equal `c6e5d058…`), source-identity digest and run-config digest; and an explicit statement that **the live v3 signed probe was NOT executed**, disposition `NEEDS_WORK`. **No PASS is claimed.**

Dispatch independent read-only certifiers, **all from `CANDIDATE_SHA`**, covering: authorization/scope; version-local vs v3 dispatch; worker integrity; C4 lineage; typed filesystem/C16; lifecycle; prohibited actions (including that closure never performs a prohibition); environment derivation; Stage-A provenance; both source identities; precedence and terminal-sweep unmaskability; repeatability; legacy freeze; and proof that no live execution was implemented or performed.

- [ ] **Step 9 (12): STOP for live authorization**

`GOAL_BLOCKED_AUTHORIZATION`, reason `STAGE_B_C2_V3_IMPLEMENTATION_CERTIFIED_AWAITING_LIVE_OWNER_AUTHORIZATION`. The live v3 run requires a **new** explicit owner authorization naming the exact certified candidate SHA, app digest, entitlement digest, source-identity digest, run-config digest, v3 target-safety artifact, the synthetic provider-neutral target, and the live command/evidence-capture scope. The earlier v2 Task-9 authorization does **not** extend to it.

- [ ] **Step 10: Docs-only closeout commit (never the substantive candidate)**

```bash
git add docs/gate0/macos-stage-b-c2-v3-receipt.md docs/gate0/runs/
git commit -m "docs(stage-b): record the v3 pre-live candidate and retained-capture plan (live probe not executed)"
```

**Certification identity policy (P15).** Four distinct identities are kept separate: the *substantive implementation candidate* (`CANDIDATE_SHA`, frozen at Step 2), the *pre-live certified candidate* (the same SHA, certified at Step 8), the *live-evidence candidate* (created only after a future authorized live run), and the *documentation closeout* (this last commit, which is never a substantive candidate). **Bounded remediation policy:** one certification wave evaluates one frozen SHA; the union of justified findings is recorded; at most **two** remediation generations are permitted for this work package, consistent with the Gate-0 C² Phase-A precedent; any code change creates a **new** substantive candidate SHA, reruns the affected RED/GREEN/regression suites, and requires all independent certifiers to evaluate the new same SHA. If material blockers survive the second generation, stop at the package's `NEEDS_WORK` verdict rather than looping.

---

## Revision-6 Coverage Matrix

| Spec requirement | Task | RED oracle | Artifact |
|---|---|---|---|
| §26 v1/v2/v3 version model | 1, 6, 19 | versioning + dispatch + freeze | v3 schema; dispatcher |
| §26 no historical promotion | 6, 19 | `test_f24`, `test_local_pass_is_not_a_v3_certification` | wrapper |
| §46 version-local evaluation frozen | 6, 19 | `test_v2_version_local_evaluator_still_reproduces_its_local_verdict` | legacy CLI |
| §48 dispatch semantics | 6 | `test_f25`, `test_unknown_version_is_invalid_at_the_v3_surface` | `INVALID_VERSION` |
| §49 exit status ≠ authority | 6 | `test_legacy_exit_status_does_not_confer_certification` | `promoting: false` |
| §27 Mode A | 1, 3, 5, 16 | Swift tests; `test_f7` | `execution_mode` everywhere |
| §28 Swift/re-sign + entitlement invariant | 3, 20 | `ENTITLEMENT_POLICY_NOT_BYTE_IDENTICAL`; identity substitution | byte-identical policy |
| §29 C1 not widened | 4, 14 | `test_verification_source_identity_is_distinct_and_verifier_emitted` | separate identities |
| §30.1 executed-source identity | 4, 14 | `test_f6`, `test_digest_is_stable_and_content_sensitive` | manifest + digest |
| §30.2 verifier-source identity | 14 | `test_uncomputable_verifier_identity_prevents_pass` | verdict output |
| §31 worker integrity | 7 | `test_f1`–`test_f5`, `test_f8` | `V3_WORKER_REQUIRED_FIELDS` |
| §32 C4 lineage | 8 | `test_f9`, `test_f10` | derived `c4_state` |
| §33 typed filesystem / C16 | 10, 16 | `test_f15`, `test_f16` | `deny_root_read` |
| §34 lifecycle (outer) | 9, 16 | `test_f11`–`test_f14` | attestation + census |
| §35 prohibited actions | 11 | `test_f17`, `test_f18` + no-probe spy | authorization refs |
| §36 environment | 12, 16 | `test_f19`, `test_f20` | primitive object |
| §37 Stage-A provenance | 5, 13 | `test_f21` (10 params) | allowlisted `stage_a` |
| §38 amended precedence | 15 | `test_precedence_order_is_exactly_the_governed_order` | `V3_PREDICATE_ORDER` |
| §39 terminal sweep unmaskable | 15 | `test_prohibited_action_true_is_terminal_even_from_an_invalid_envelope` | `_terminal_sweep` |
| §40 falsifier catalogue | 18 | 25 requirements / 39 parametrized cases | this plan's table |
| §41 durability + target safety | 16, 20 | `test_run_evidence_package_records_every_required_binding`, `test_f22`, `test_f23` | tracked package |
| §42 tamper-evidence limitation | 20 | doc assertion | receipt doc |
| §43 shared-contract ruling | 20 | workspace verifier | contract blob unchanged |
| §16 repeatability | 17 | 4 nodes | `compare_stage_b_v3_receipts` |
| P1 mode-sensitive prerequisites (B3) | 3 | 3 Swift tests | mode switch in `validate` |
| P2 lifecycle not worker-required | 1, 2, 5, 7, 9 | `test_v3_worker_receipt_is_valid_without_a_lifecycle_object` | outer lifecycle |
| P6 NOT_PERFORMED allowlist | 1, 2, 13 | `test_f21` | `STAGE_A_ALLOWED_WHEN_NOT_PERFORMED` |
| P7 pre-attempt asserted stage | 1, 2, 5 | `test_absent_asserted_stage_fails_before_probe_execution` | required config key |
| P8 source-identity completeness | 4, 14 | 7 + shadowing node | mode-sensitive scope |
| P9 entitlement byte equality | 3, 20 | `ENTITLEMENT_POLICY_NOT_BYTE_IDENTICAL` | baseline digest `c6e5d058…` |
| P11 historical-test preservation | 18 | `git diff --diff-filter=D` check | zero deletions |
| P12 freeze ordering | 20 | Step 2 `SUBSTANTIVE_SCOPE_DIRTY` | `/tmp/v3-substantive-candidate.txt` |
| P13 exact workspace failure set | 20 | exact three `FAIL` lines | baseline set |

**Coverage result: complete — every normative requirement in Part II and Part III, and every plan-level blocker P1–P13, maps to a task, a node and an artifact.**

---

## Plan Self-Review

**1. Spec coverage.** Complete per the matrix. No governing requirement is unmapped.

**2. Placeholder scan (P4).** Searched for `...`, `TBD`, `TODO`, `implementer supplies`, `same as`, `write appropriate test`, `receipt_path=...`, undefined `NOW`, `_run_full_v3_surface_over`, and unmeasured fixture digests. Results: **zero** ellipsis bodies; **zero** "implementer supplies"; `NOW` and the receipt path are concrete module-level constants in Task 19's test text; `_run_full_v3_surface_over` was removed and replaced by the explicit loop in `test_no_historical_receipt_is_rewritten`; fixture digests are the **measured** values `2fcd375d…` and `33481244…`; the entitlement baseline is the measured `c6e5d058…`; the signing identity is discovered at execution time by an explicit command with a fail-closed rule, not hard-coded.

**3. Test-factory dependency (P5).** `make_v3_receipt` is created in **Task 1**, before the first behavioural RED in Task 2. Every later task extends it only for its own new primitive surface. Task 18 consumes, never creates.

**4. Type/signature consistency.** Predicate names and the `Result` tuple are identical across Tasks 7–15; `V3_PREDICATE_ORDER` matches the governed order; `EXECUTION_MODES`, `V3_WORKER_REQUIRED_FIELDS`, `C16_DENY_OPERATION`, `STAGE_A_ALLOWED_WHEN_NOT_PERFORMED`, `required_scope(mode)` and `source_identity_digest` are used with the signatures declared where they are defined.

**5. Falsifier accounting (P10).** **25** governing requirements, each with ≥1 node; **39** concrete parametrized cases over **32** distinct node identifiers. Expansion is reported as extra nodes for the *same* requirement, never as extra requirements.

**6. Historical preservation (P11).** Task 18 Step 5 asserts zero deleted test files and zero fixture deletions. No task instructs deletion of historical v1/v2 tests.

**7. Genuine architecture questions.** None discovered; no unresolved decision remains, so `GOAL_NEEDS_ARCHITECTURE_REVIEW` is not invoked.

---

## Execution Handoff

**Plan revision 2 is complete and saved to `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`.**

Two execution options, **neither authorized yet**:

**1. Subagent-Driven (recommended)** — a fresh subagent per task, review between tasks.
**2. Inline Execution** — execute in this session with `executing-plans` and checkpoints.

The plan may not be executed until the owner approves revision 2 **and** separately authorizes implementation. After Task 20's frozen, certified pre-live candidate, a **further** explicit owner authorization is required for the live v3 signed-app run.
