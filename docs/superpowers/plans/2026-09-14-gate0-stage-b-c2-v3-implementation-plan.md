# Gate-0 Stage-B C² **v3** Implementation Plan — Revision 9

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the owner-approved Package 1+ architecture — the `stage-b-app-sandbox.v3` / `stage-b-worker.v3` envelope — so that a future, *separately authorized* live Stage-B C² signed-App-Sandbox hostname/resolver-shaped run can produce admissible evidence and be certified, without weakening any existing security or evidence predicate.

**Architecture:** Version-local evaluation stays frozen and historical; **current certification eligibility** is a separate layer admitting only a v3 envelope. The v3 envelope adds Mode A `execution_mode` with mode-sensitive Swift **and Python** behaviour that touches no Stage-A-only resource in network-only mode; verifier-side enforcement of the retained envelope (C4 lineage, typed filesystem/C16, outer lifecycle, prohibited actions); verifier-derived environment closure; an executed-source identity plus a distinct verifier-source identity; and Stage-A provenance discrimination.

**Tech Stack:** CPython 3.11.9 (`/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python`), pytest 8.3.3 with `PYTHONPATH=src`, Swift 6.3.3 / SwiftPM (`macos/stage_b`), `codesign`/`security`, libproc (`proc_listchildpids`), JSON/plist. No new third-party dependency.

**Spec:** revision 6, FINAL-OWNER-APPROVED, semantic blob `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7` (post-approval metadata blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`).
**Package 1+ design:** `docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review-revision-2.md`, blob `58f2650ff7a8f33f3746eedd473516b402ead3b9`.
**Historical plan (DO NOT REWRITE):** `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md`.
**Shared contracts (DO NOT MODIFY):** `CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.

## Revision history

| Revision | Blob | Review | Reason |
|---|---|---|---|
| 1 | `1dab3402b87b9eeb89daea43a04effcd42b0f7e9` | `NEEDS_REVISION` | Plan-level execution gaps P1–P13 |
| 2 | `df03980d37a77c311c3923cbd352580fb04c7198` | `NEEDS_REVISION` | Producer/runtime and executable-plan gaps R3-1…R3-10 |
| 3 | `67c0cbf18540675ca0efcb42cdaf64970146d791` | `NEEDS_FINAL_CONSOLIDATION` | Corrections were appended as an override appendix; consolidation and R4-1…R4-5 required |
| 4 | `ea4b660b5ff2d5adbfd5937d4c856393bfe1227f` | `NEEDS_SURGICAL_CORRECTION` | Consolidated, but implementation-level inconsistencies remained in the task bodies |
| 5 | `9d7a3aaa4a986e03d0d6e382dfbb03c3af83b478` | `NEEDS_FINAL_TECHNICAL_CORRECTION` | Lifecycle/census implementation defects remained in the canonical bodies |
| 6 | `b3d1cfa59e2db46edb5abe6946da102a797f9ece` | `NEEDS_FINAL_ABI_CORRECTION` | Darwin libproc ctypes ABI not wired consistently |
| 7 | `f2e021aede427586d63c28b750f509a701c6fc30` | `NEEDS_EXECUTION_READINESS_CORRECTION` | Execution-readiness defects in the test/pseudocode surface |
| 8 | `3e48ae76fabd21721e6c8289223c059864ab5b53` | `NEEDS_TEST_HARNESS_SAFETY_CORRECTION` | Test-harness execution defects |
| 9 | *(this revision)* | awaiting owner approval | R9-1…R9-10 applied; architecture and specification unchanged |

Revisions 1–8 are preserved in Git history. **This file is the single canonical plan and contains exactly one authoritative body per task.**

---

## Measured baseline values (measured at HEAD `9a76dcd443156fa663c80b4b412ac8f4fea02da1`)

| Value | Exact measurement |
|---|---|
| `v1_receipt.json` sha256 | `2fcd375d08c2a823ef0f4c8e4667d23e33ed5757f755e713566169658e958147` |
| `v2_pass_candidate.json` sha256 | `3348124455a9ecc1361897813b74c9abe0109508b2e4c89c1abc82659e9e83dd` |
| Baseline rendered entitlement policy sha256 | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` |
| Bundle identifier | `org.centaurioun.video-intelligence-pipeline.gate0.stageb` |
| Approved signing identity (Authority leaf CN) | `Apple Development: yiseri@gmail.com (67CW4SFWPM)` |
| Full suite baseline | **794 passed, 2 deselected** |
| Workspace-verifier baseline failures (exact) | `FAIL  local branch is not main`; `FAIL  reference-pack source/map integrity check failed`; `FAIL  prototype .env.local is absent or not ignored`; plus `PASS  high-confidence secret scan has no tracked-file matches` |

**Signing-identity discovery (fail-closed, no guess):**

```bash
APP=.stage-b-build/StageBSandboxRunner.app
CN="$(codesign -dvvv "$APP" 2>&1 | sed -n 's/^Authority=//p' | head -1)"
ID="$(codesign -dvvv "$APP" 2>&1 | sed -n 's/^Identifier=//p' | head -1)"
test "$CN" = "Apple Development: yiseri@gmail.com (67CW4SFWPM)" || { echo "SIGNING_IDENTITY_SUBSTITUTION"; exit 20; }
test "$ID" = "org.centaurioun.video-intelligence-pipeline.gate0.stageb" || { echo "BUNDLE_IDENTIFIER_DRIFT"; exit 20; }
```

## Repository reality this plan is written against

- `src/gate0/feasibility/macos_stage_b_worker.py:28` imports `macos_stage_a` at **module import time**; `run_worker` calls `immutable_identity(cfg)` (`:556`) and `probe_filesystem(cfg)` (`:557`) **before** any mode branch; `probe_ffprobe` (`:335`) is Stage-A-dependent; `run_stage_a(...)` is unconditional at `:595`.
- `RunnerConfig` API: `init(from:)`, `init(jsonData: Data, fileManager: FileManager = .default)`, `init(path: URL, fileManager:)`, `validate(fileManager: FileManager = .default)`. **No `RunnerConfig.decode`.**
- `RunnerConfigError`: `invalidRunID, relativePath, outputOutsideRoot, invalidPort, missingPath(String), unknownField`. **No `.missingRequiredPath`.**
- `ChildLifecycleRecord`: `childPID`, `exitStatus`, `terminationReason`, `graceful`, `forced`, `cleanupDurationMilliseconds`, `postCleanupAlive`. **No census field.**
- `RunnerAttestation.childPID` is the **Python worker PID** (the runner's direct child).
- `ProbeAttempt.probe_execution_id` is a **string**.
- Existing Swift tests use `fixture()`, `JSONSerialization`, `RunnerConfig(jsonData:)`, `XCTAssertThrowsError`.

---

## Global Constraints

1. **No pre-live live activity.** Pre-live authority covers code, unit/Swift/Python tests, **synthetic or mocked process-tree tests**, and (when implementation authority explicitly allows it) build/re-sign. It does **not** cover Stage-B network attempts, the dedicated hostname/resolver-shaped attempt, or any real signed worker run that would necessarily trigger those probes. **Pre-live certification must state that real App-Sandbox lifecycle/census feasibility is `NOT_OBSERVED`.**
2. **No entitlement or signing-policy widening**; rendered entitlement policy **byte-identical** (Task 3 step 7).
3. **Historical preservation.** v1/v2 evaluators, constants, `$id`s, fixtures **and tests** are frozen; never delete a historical test or fixture.
4. **Protected symbols** unchanged: `DENIAL_ERRNOS`, `_is_sandbox_denial` (AST digest `a32f8609…`), the eight-key `PROHIBITED` tuple, `return 20`.
5. **No producer-authored security truth.**
6. **Never test a prohibition by performing it.**
7. **Provider neutrality.**
8. **TDD**; every behaviour change starts with a recorded RED.
9. **Environment:** `PYTHONPATH=src <venv>/bin/python -m pytest <paths> -q`.
10. **One Gate-0 candidate writer at a time** unless paths are provably disjoint.
11. **No broad refactors.**
12. **No placeholder** — ASCII `...` or Unicode `…` — in executable code.

## File and Interface Map

| # | Path | Responsibility | Action |
|---|---|---|---|
| S1 | `src/gate0/feasibility/macos_stage_b_contract.py` | v3 constants, required sets, forbidden-derived set, `ENVIRONMENT_ALLOWLIST_V3` + v3-only rule sets, `validate_stage_b_v3_receipt`, `compare_stage_b_v3_receipts`. v1/v2 symbols byte-identical. | Modify |
| S2 | `src/gate0/feasibility/macos_stage_b_v3_schema.py` | Closed vocabulary + dispatch policy. | Create |
| S3 | `src/gate0/feasibility/macos_stage_b_verdict.py` | v3 ordered walk, bands, terminal sweep. v2 engine untouched. | Modify |
| S4 | `src/gate0/feasibility/macos_stage_b_v3_predicates.py` | The eight v3 predicates. | Create |
| S5 | `src/gate0/feasibility/macos_stage_b_worker.py` | Lazy Stage-A import; mode-sensitive `immutable_identity`/`probe_filesystem`; unreachable `probe_ffprobe`; required `asserted_stage`; C4 primitives; final descendant observation; typed filesystem ops; environment primitives; source identity. | Modify |
| S6 | `src/gate0/feasibility/macos_stage_b_receipt.py` | `assemble_stage_b_v3_receipt`; attestation embedding; **outer** lifecycle assembly; v3-path synthesis removal. | Modify |
| S7 | `src/gate0/feasibility/macos_stage_b_source_identity.py` | Manifest, aggregate digest, scoped Git state, interpreter identity, bytecode/safe-path policy, governed-namespace policy. | Create |
| S8 | `src/gate0/feasibility/macos_stage_b_network.py` | Re-export only. `DENIAL_ERRNOS`/`_is_sandbox_denial` untouched. | Modify (minimal) |
| S9 | `src/gate0/feasibility/macos_stage_b_target_safety.py` | Accept v3 in `configuration_binding`; keep v2 acceptance. | Modify |
| S10 | `scripts/verify-stage-b-sandbox.py` | Version-local evaluation + v3 dispatcher. | Modify |
| S11 | `scripts/stage-b-signed-controller.py` | v3 assembly, Mode-A plumbing, capture, run-evidence writer, repeatability. | Modify |
| S12 | `scripts/target-safety-validate.py` | v3-bound artifacts. | Modify |
| S13 | `RunnerConfig.swift` | `executionMode` + mode-sensitive `validate` + `invalidExecutionMode`. | Modify |
| S14 | `Lifecycle.swift` | Lifecycle/census **fields**; worker-census **ingestion** support and post-cleanup liveness derivation. **No production libproc traversal** (the Python worker is the sole pre-cleanup census producer). | Modify |
| S15 | `RunnerAttestation.swift` | Carry census + worker-PID binding. | Modify |
| S16 | `ChildLauncher.swift` | Launches the worker; **binds/ingests** the worker census; performs **post-cleanup liveness** against the exact `OBSERVED` PID set; applies safe-path rules (`currentDirectoryURL`, `PYTHONSAFEPATH`). No Swift production pre-cleanup census traversal. | Modify |
| S17 | `RunnerConfigTests.swift` | Real-API tests incl. mode-sensitive prerequisites. | Modify |
| S18 | `LifecycleTests.swift` | Census tests (synthetic/mocked process trees only). | Modify |
| S19 | `schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json` | Declarative v3 schema. v2 schema untouched. | Create |
| S20 | `tests/gate0/conftest.py` | `make_v3_receipt` + v3 factories. v2 factories untouched. | Modify |
| S21 | `tests/gate0/unit/test_macos_stage_b_v3_*.py` | Unit oracles. | Create |
| S22 | `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py` | Integration oracles; live nodes deselected. | Create |
| S23 | `tests/gate0/fixtures/stage-b-v3/` | New v3 fixtures. v1/v2 fixtures untouched. | Create |
| S24 | `docs/gate0/runs/<run_id>/` | Tracked pre-live evidence package (Task 20 only). | Create |
| S25 | `docs/gate0/macos-stage-b-c2-v3-receipt.md` | Retained-capture plan; pre-live candidate record. | Create |

## Dependency Graph

```
1 (vocab/schema/make_v3_receipt) → 2 (validator) → 5 (worker v3 + sole pre-cleanup census producer) → 7 8 9 10 11 12 13 14 (predicates, ONE writer, ordered)
3 (Swift Mode A + census ingest/post-cleanup lifecycle) ─┘                                      │
4 (source identity) ────────────────┘                    15 (verdict) → 16 (assembler/TS/run-evidence) → 17 (repeatability)
6 (dispatcher) ─────────────────────┘                                      │
                                                          18 (falsifier sensitivity) → 19 (legacy freeze) → 20 (pre-live → STOP)
```

Sequential spine: `1 → 2 → 5 → 7…14 → 15 → 16 → 20`. Tasks 7–14 share S4 → **one writer, ordered**. `{3, 4}` and `{6}` are path-disjoint from `{1, 2}`. The Swift rebuild/re-sign is the only build lease and is serialized.

---

### Task 1: v3 vocabulary, schema, and test scaffolding

**Files:** Create `src/gate0/feasibility/macos_stage_b_v3_schema.py`, `schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json`; modify `src/gate0/feasibility/macos_stage_b_contract.py`, `tests/gate0/conftest.py`; test `tests/gate0/unit/test_macos_stage_b_v3_versioning.py`.

- [ ] **Step 1: Write the failing test**

```python
from gate0.feasibility.macos_stage_b_contract import (
    STAGE_B_SCHEMA_VERSION_V2, STAGE_B_SCHEMA_VERSION_V3, WORKER_SCHEMA_VERSION_V3,
    ENVIRONMENT_ALLOWLIST_V3, ALLOWED_ENVIRONMENT_KEYS_V2)
from gate0.feasibility.macos_stage_b_v3_schema import (
    CURRENT_CERTIFICATION_VERSION, EXECUTION_MODES, HISTORICAL_V1_NON_PROMOTING,
    HISTORICAL_V2_NON_PROMOTING, ASSERTED_STAGE_VOCABULARY,
    STAGE_A_ALLOWED_WHEN_NOT_PERFORMED)

def test_v3_discriminators_are_exact_and_distinct():
    assert STAGE_B_SCHEMA_VERSION_V3 == "stage-b-app-sandbox.v3"
    assert WORKER_SCHEMA_VERSION_V3 == "stage-b-worker.v3"
    assert STAGE_B_SCHEMA_VERSION_V3 != STAGE_B_SCHEMA_VERSION_V2

def test_current_certification_version_is_v3():
    assert CURRENT_CERTIFICATION_VERSION == "stage-b-app-sandbox.v3"

def test_execution_mode_vocabulary_is_closed():
    assert EXECUTION_MODES == frozenset({"STAGE_A_AND_STAGE_B", "STAGE_B_NETWORK_EVIDENCE_ONLY"})

def test_asserted_stage_vocabulary_is_closed():
    assert ASSERTED_STAGE_VOCABULARY == frozenset({"RESOLVER_SUPPORT", "TRANSPORT", "NOT_OBSERVED"})

def test_stage_a_allowlist_permits_only_provenance_fields():
    assert STAGE_A_ALLOWED_WHEN_NOT_PERFORMED == frozenset(
        {"execution_state", "current_run_observation", "historical_certified_candidate_sha"})

def test_v3_rule_sets_do_not_mutate_the_v2_allowlist():
    assert "PYTHONSAFEPATH" not in ALLOWED_ENVIRONMENT_KEYS_V2
    assert ENVIRONMENT_ALLOWLIST_V3 == ALLOWED_ENVIRONMENT_KEYS_V2 | {"PYTHONSAFEPATH"}

def test_historical_wrapper_vocabulary():
    assert HISTORICAL_V1_NON_PROMOTING == "HISTORICAL_V1_NON_PROMOTING"
    assert HISTORICAL_V2_NON_PROMOTING == "HISTORICAL_V2_NON_PROMOTING"

def test_make_v3_receipt_factory_exists_and_is_v3(make_v3_receipt):
    r = make_v3_receipt()
    assert r["schema_version"] == "stage-b-app-sandbox.v3"
    assert r["worker_receipt"]["schema_version"] == "stage-b-worker.v3"
```

- [ ] **Step 2: RED** — `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_versioning.py -q`
Expected: FAIL — `ImportError: cannot import name 'STAGE_B_SCHEMA_VERSION_V3'`.

- [ ] **Step 3: Implementation.** `macos_stage_b_contract.py` (additive; v1/v2 symbols untouched):

```python
STAGE_B_SCHEMA_VERSION_V3 = "stage-b-app-sandbox.v3"
WORKER_SCHEMA_VERSION_V3 = "stage-b-worker.v3"
ALLOWED_ENVIRONMENT_KEYS_V2 = frozenset({
    "PATH", "VIRTUAL_ENV", "PYTHONNOUSERSITE", "PYTHONPATH", "HF_HUB_OFFLINE",
    "TRANSFORMERS_OFFLINE", "PYTHONDONTWRITEBYTECODE", "TOKENIZERS_PARALLELISM",
    "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
    "XDG_CACHE_HOME", "HF_HOME", "TMPDIR", "VIP_STAGE_B_RUN_ID"})
ENVIRONMENT_ALLOWLIST_V3 = ALLOWED_ENVIRONMENT_KEYS_V2 | {"PYTHONSAFEPATH"}
PROHIBITED_ENV_PROXY_KEYS_V3 = frozenset({
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy",
    "NO_PROXY", "no_proxy", "FTP_PROXY", "ftp_proxy", "SOCKS_PROXY", "socks_proxy"})
PROHIBITED_ENV_CREDENTIAL_KEYS_V3 = frozenset({
    "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY",
    "TWELVELABS_API_KEY", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AZURE_OPENAI_API_KEY"})
ENVIRONMENT_RUN_VARIANT_KEYS_V3 = frozenset({"XDG_CACHE_HOME", "HF_HOME", "TMPDIR"})
```

`macos_stage_b_v3_schema.py`:

```python
CURRENT_CERTIFICATION_VERSION = "stage-b-app-sandbox.v3"
EXECUTION_MODES = frozenset({"STAGE_A_AND_STAGE_B", "STAGE_B_NETWORK_EVIDENCE_ONLY"})
HISTORICAL_V1_NON_PROMOTING = "HISTORICAL_V1_NON_PROMOTING"
HISTORICAL_V2_NON_PROMOTING = "HISTORICAL_V2_NON_PROMOTING"
INVALID_VERSION = "INVALID_VERSION"
ASSERTED_STAGE_VOCABULARY = frozenset({"RESOLVER_SUPPORT", "TRANSPORT", "NOT_OBSERVED"})
COMMON_REQUIRED_CONFIG_KEYS = frozenset({
    "run_id", "repo_root", "python_executable", "output_root", "deny_root",
    "worker_receipt", "runner_attestation", "loopback_port", "proxy_port",
    "execution_mode", "asserted_stage"})
STAGE_A_ONLY_CONFIG_KEYS = frozenset({
    "model_root", "synthetic_root", "synthetic_media", "ffmpeg_path",
    "ffprobe_path", "expected_weights_sha256"})
STAGE_A_ALLOWED_WHEN_NOT_PERFORMED = frozenset({
    "execution_state", "current_run_observation", "historical_certified_candidate_sha"})
V3_WORKER_REQUIRED_FIELDS = frozenset({
    "schema_version", "run_id", "status", "execution_mode", "asserted_stage",
    "immutable_identity_before", "immutable_identity_after", "child_inheritance",
    "network", "environment", "filesystem", "execution_source_identity_before",
    "execution_source_identity_after", "stage_a"})          # no lifecycle: it is OUTER-only
V3_ENTITLEMENT_FIELDS = frozenset({
    "app_sandbox", "network_client", "network_server", "inherit",
    "inventory_complete", "temporary_exceptions"})
V3_ENVIRONMENT_FIELDS = frozenset({
    "observation_schema", "observed_at", "measurement_source", "allowlist_id",
    "prohibited_rule_set_id", "key_count", "keys", "values", "identity_value_digest",
    "prohibited_variables_observed", "scan_scope_keys", "run_id_observed", "pythonpath_entries"})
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
# C4 primitives.  probe_execution_id is a STRING; the three PIDs are positive ints.
V3_C4_PRIMITIVE_FIELDS = ("worker_pid", "probe_parent_pid", "probe_child_pid", "probe_execution_id")
C4_PID_FIELDS = ("worker_pid", "probe_parent_pid", "probe_child_pid")
CENSUS_METHOD = "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS"
GOVERNED_MODULE_NAMESPACE = "gate0."
SANDBOX_KNOWN_MODULES = frozenset({
    "gate0.feasibility", "gate0.feasibility.macos_stage_b_worker",
    "gate0.feasibility.macos_stage_b_network",
    "gate0.feasibility.macos_stage_b_probe_entrypoint",
    "gate0.feasibility.macos_stage_b_receipt", "gate0.feasibility.macos_stage_b_contract",
    "gate0.feasibility.macos_stage_b_source_identity",
    "gate0.identity", "gate0.canonical_json", "gate0.contracts", "gate0.contracts.types"})
SANDBOX_STAGE_A_MODULES = frozenset({
    "gate0.feasibility.macos_stage_a", "gate0.adapters", "gate0.adapters.decoder",
    "gate0.adapters.embedding", "gate0.adapters.ffmpeg_native", "gate0.adapters.siglip_local",
    "gate0.inventory", "gate0.policy"})
VERIFIER_KNOWN_MODULES = frozenset({
    "gate0.feasibility", "gate0.feasibility.macos_stage_b_verdict",
    "gate0.feasibility.macos_stage_b_v3_predicates",
    "gate0.feasibility.macos_stage_b_os_evidence",
    "gate0.feasibility.macos_stage_b_target_safety",
    "gate0.feasibility.macos_stage_b_contract", "gate0.identity", "gate0.canonical_json",
    "gate0.inventory", "gate0.policy", "gate0.contracts", "gate0.contracts.types"})
```

`make_v3_receipt` is added to `tests/gate0/conftest.py` **here**, before any behavioural RED. It returns a schema-complete v3 envelope: no worker-level `lifecycle`; `child_inheritance` carrying only the four C4 primitives; `asserted_stage` present; `execution_mode` set; a typed `filesystem.operations` list containing `deny_root_read`; an `environment` primitive object; a two-map `immutable_identity`; both `execution_source_identity_*`.

- [ ] **Step 4: GREEN** — same command → PASS (8 passed).
- [ ] **Step 5: Historical-constant guard** — `git diff -- src/gate0/feasibility/macos_stage_b_contract.py | grep -E "^-" | grep -v "^---"` → no deletions of v1/v2 constants; `ALLOWED_ENVIRONMENT_KEYS_V2` unchanged.
- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_v3_schema.py src/gate0/feasibility/macos_stage_b_contract.py \
        schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json \
        tests/gate0/conftest.py tests/gate0/unit/test_macos_stage_b_v3_versioning.py
git commit -m "feat(stage-b): add v3 vocabulary, v3-only environment rules and test scaffolding"
```

---

### Task 2: v3 receipt validator

**Files:** Modify `src/gate0/feasibility/macos_stage_b_contract.py`; test `tests/gate0/unit/test_macos_stage_b_v3_structure.py`.

- [ ] **Step 1: Write the failing test**

```python
import pytest
from gate0.feasibility.macos_stage_b_contract import validate_stage_b_v3_receipt

def test_v3_validator_rejects_a_v2_envelope():
    with pytest.raises(ValueError, match="INVALID_SCHEMA_VERSION"):
        validate_stage_b_v3_receipt({"schema_version": "stage-b-app-sandbox.v2"})

def test_v3_validator_requires_worker_surface_fields(make_v3_receipt):
    r = make_v3_receipt(); del r["worker_receipt"]["status"]
    with pytest.raises(ValueError, match="WORKER_REQUIRED_FIELD_MISSING:status"):
        validate_stage_b_v3_receipt(r)

def test_v3_worker_receipt_is_valid_without_a_lifecycle_object(make_v3_receipt):
    r = make_v3_receipt()
    assert "lifecycle" not in r["worker_receipt"]
    validate_stage_b_v3_receipt(r)

def test_v3_forbids_producer_environment_sanitation_state(make_v3_receipt):
    r = make_v3_receipt(); r["environment_sanitation_state"] = "SATISFIED"
    with pytest.raises(ValueError, match="FORBIDDEN_DERIVED_FIELD:receipt:environment_sanitation_state"):
        validate_stage_b_v3_receipt(r)

def test_v3_forbids_producer_c4_observed_and_boundary(make_v3_receipt):
    for key in ("observed", "boundary"):
        r = make_v3_receipt(); r["child_inheritance"][key] = True if key == "observed" else "APP_SANDBOX"
        with pytest.raises(ValueError, match=f"FORBIDDEN_DERIVED_FIELD:child_inheritance:{key}"):
            validate_stage_b_v3_receipt(r)

def test_v3_forbids_producer_filesystem_outcome(make_v3_receipt):
    r = make_v3_receipt(); r["filesystem"]["operations"][0]["outcome"] = "DENIED"
    with pytest.raises(ValueError, match="FORBIDDEN_DERIVED_FIELD:filesystem:outcome"):
        validate_stage_b_v3_receipt(r)

def test_v3_rejects_unknown_execution_mode(make_v3_receipt):
    r = make_v3_receipt(); r["worker_receipt"]["execution_mode"] = "SOMETHING_ELSE"
    with pytest.raises(ValueError, match="INVALID_EXECUTION_MODE"):
        validate_stage_b_v3_receipt(r)

def test_v3_requires_asserted_stage(make_v3_receipt):
    r = make_v3_receipt(); del r["worker_receipt"]["asserted_stage"]
    with pytest.raises(ValueError, match="WORKER_REQUIRED_FIELD_MISSING:asserted_stage"):
        validate_stage_b_v3_receipt(r)

def test_v3_not_performed_stage_a_is_allowlisted(make_v3_receipt):
    r = make_v3_receipt(); r["worker_receipt"]["stage_a"]["model"] = {"any": 1}
    with pytest.raises(ValueError, match="STAGE_A_FORBIDDEN_FIELD_NOT_PERFORMED:model"):
        validate_stage_b_v3_receipt(r)
```

- [ ] **Step 2: RED** — `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_structure.py -q`
Expected: FAIL — `ImportError: cannot import name 'validate_stage_b_v3_receipt'`.

- [ ] **Step 3: Implementation**

```python
V3_FORBIDDEN_DERIVED_FIELDS = frozenset({
    "environment_sanitation_state", "c4_state", "boundary", "outcome", "closure_state",
    "prohibited_actions_closure", "observed_stage", "stage_fidelity", "verdict",
    "c12_pass_eligible", "target_safety_state"})
V3_FORBIDDEN_C4_FIELDS = frozenset({"observed", "boundary", "evidence"})


def _require_mapping(value, label):
    if not isinstance(value, Mapping):
        raise ValueError(f"{label.upper()}_MUST_BE_OBJECT")
    return value


def _reject_derived_fields_v3(node, where):
    for key in sorted(V3_FORBIDDEN_DERIVED_FIELDS):
        if key in node and not (where == "filesystem" and key == "outcome"):
            raise ValueError(f"FORBIDDEN_DERIVED_FIELD:{where}:{key}")


def _validate_v3_c4(child):
    child = _require_mapping(child, "child_inheritance")
    for key in sorted(V3_FORBIDDEN_C4_FIELDS):
        if key in child:
            raise ValueError(f"FORBIDDEN_DERIVED_FIELD:child_inheritance:{key}")
    for field in C4_PID_FIELDS:
        if not isinstance(child.get(field), int) or isinstance(child.get(field), bool):
            raise ValueError(f"C4_PRIMITIVE_MISSING:{field}")
    if not isinstance(child.get("probe_execution_id"), str) or not child["probe_execution_id"]:
        raise ValueError("C4_PRIMITIVE_MISSING:probe_execution_id")


def _validate_v3_environment(env):
    env = _require_mapping(env, "environment")
    unknown = set(env) - V3_ENVIRONMENT_FIELDS
    if unknown:
        raise ValueError("UNKNOWN_FIELD:environment:" + sorted(unknown)[0])
    keys, values = env.get("keys"), env.get("values")
    if not isinstance(keys, list) or not isinstance(values, Mapping):
        raise ValueError("ENVIRONMENT_EVIDENCE_NOT_OBSERVED")
    if env.get("key_count") != len(keys) or set(values) != set(keys):
        raise ValueError("ENVIRONMENT_EVIDENCE_NOT_OBSERVED")


def _validate_v3_filesystem(fs):
    fs = _require_mapping(fs, "filesystem")
    ops = fs.get("operations")
    if not isinstance(ops, list) or not ops:
        raise ValueError("FILESYSTEM_NOT_TYPED_PRIMITIVES")
    for op in ops:
        op = _require_mapping(op, "filesystem.operation")
        unknown = set(op) - V3_FILESYSTEM_OPERATION_FIELDS
        if unknown:
            raise ValueError("UNKNOWN_FIELD:filesystem:" + sorted(unknown)[0])


def _validate_v3_prohibited(pa):
    pa = _require_mapping(pa, "prohibited_actions")
    for key in V3_PROHIBITED_ACTIONS:
        if key not in pa:
            raise ValueError(f"PROHIBITED_ACTION_NOT_CLOSED:{key}")
        if not isinstance(pa[key], bool):
            raise ValueError(f"PROHIBITED_ACTION_NOT_CLOSED:{key}")


def _validate_v3_stage_a(stage_a, mode):
    stage_a = _require_mapping(stage_a, "stage_a")
    if stage_a.get("execution_state") != "NOT_PERFORMED":
        return
    for key in sorted(stage_a):
        if key not in STAGE_A_ALLOWED_WHEN_NOT_PERFORMED:
            raise ValueError(f"STAGE_A_FORBIDDEN_FIELD_NOT_PERFORMED:{key}")


def validate_stage_b_v3_receipt(r):
    if not isinstance(r, Mapping):
        raise ValueError("INVALID_RECEIPT:NOT_OBJECT")
    if r.get("schema_version") != STAGE_B_SCHEMA_VERSION_V3:
        raise ValueError("INVALID_SCHEMA_VERSION")
    _reject_derived_fields_v3(r, "receipt")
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
    _validate_v3_c4(worker["child_inheritance"])
    _validate_v3_environment(worker["environment"])
    _validate_v3_filesystem(worker["filesystem"])
    _validate_v3_prohibited(r["prohibited_actions"])
    _validate_v3_stage_a(worker["stage_a"], worker["execution_mode"])
    return dict(r)
```

- [ ] **Step 4: GREEN** — same command → PASS (9 passed).
- [ ] **Step 5: Regression** — `pytest tests/gate0/unit/test_macos_stage_b_v2_versioning.py tests/gate0/unit/test_stage_b_protected_symbols.py -q` → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): add the v3 validator with derived-field and C4 primitive bans"`

---

### Task 3: Mode A, mode-sensitive Swift validation, and census ingest / post-cleanup lifecycle

**Files:** Modify S13, S14, S15, S16; test S17, S18.

> **Scope boundary (R4-1).** This task authors the census **producer code and its synthetic tests only**. It does **not** run the signed worker against the Stage-B probe path. Real App-Sandbox census feasibility is `NOT_OBSERVED` pre-live and is verified only in the future separately authorized live run.

- [ ] **Step 1: Write the failing Swift tests** (real API; extends the existing `fixture()` helper)

```swift
private func configData(_ overrides: [String: Any]) throws -> Data {
    var (data, _) = try fixture()
    var object = try JSONSerialization.jsonObject(with: data) as! [String: Any]
    for (key, value) in overrides { object[key] = value }
    return try JSONSerialization.data(withJSONObject: object)
}

final class CountingFileManager: FileManager {
    private(set) var checked: [String] = []
    override func fileExists(atPath path: String) -> Bool {
        checked.append(path); return super.fileExists(atPath: path)
    }
}

func testExecutionModeIsRequiredAndClosed() throws {
    var (base, _) = try fixture()
    var object = try JSONSerialization.jsonObject(with: base) as! [String: Any]
    object.removeValue(forKey: "execution_mode")
    let stripped = try JSONSerialization.data(withJSONObject: object)
    XCTAssertThrowsError(try RunnerConfig(jsonData: stripped)) { error in
        XCTAssertEqual(error as? RunnerConfigError, .unknownField)
    }
    XCTAssertThrowsError(try RunnerConfig(jsonData: try configData(["execution_mode": "SOMETHING_ELSE"]))) { error in
        XCTAssertEqual(error as? RunnerConfigError, .invalidExecutionMode)
    }
    let ok = try RunnerConfig(jsonData: try configData(["execution_mode": "STAGE_B_NETWORK_EVIDENCE_ONLY"]))
    XCTAssertEqual(ok.executionMode, .stageBNetworkEvidenceOnly)
}

func testNetworkOnlyModeValidatesWithAbsentStageAOnlyPaths() throws {
    let data = try configData([
        "execution_mode": "STAGE_B_NETWORK_EVIDENCE_ONLY",
        "model_root": "/nonexistent/model", "synthetic_root": "/nonexistent/synthetic",
        "synthetic_media": "/nonexistent/media.mp4", "ffmpeg_path": "/nonexistent/ffmpeg",
        "ffprobe_path": "/nonexistent/ffprobe"])
    XCTAssertNoThrow(try RunnerConfig(jsonData: data).validate(fileManager: CountingFileManager()))
}

func testNetworkOnlyModeNeverStatsStageAOnlyPaths() throws {
    let spy = CountingFileManager()
    let data = try configData(["execution_mode": "STAGE_B_NETWORK_EVIDENCE_ONLY",
                               "model_root": "/nonexistent/model",
                               "ffmpeg_path": "/nonexistent/ffmpeg"])
    try RunnerConfig(jsonData: data).validate(fileManager: spy)
    XCTAssertFalse(spy.checked.contains("/nonexistent/model"))
    XCTAssertFalse(spy.checked.contains("/nonexistent/ffmpeg"))
}

func testStageAAndStageBModeStillRejectsMissingStageAPrerequisites() throws {
    let data = try configData(["execution_mode": "STAGE_A_AND_STAGE_B",
                               "model_root": "/nonexistent/model"])
    XCTAssertThrowsError(try RunnerConfig(jsonData: data).validate(fileManager: CountingFileManager())) { error in
        XCTAssertEqual(error as? RunnerConfigError, .missingPath("/nonexistent/model"))
    }
}

// Ingestion/binding of a SYNTHETIC worker census; no Stage-B probe path is executed.
func testRunnerIngestsAndBindsAnObservedWorkerCensus() throws {
    let ingest = WorkerCensusIngest(observationState: "OBSERVED",
                                    censusMethod: "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS",
                                    workerPID: 100, descendantPIDs: [4242],
                                    errorPrimitive: nil, observationDigest: "sha256:aaaa")
    let (orphans, method) = postCleanupOrphans(ingest: ingest, liveness: { $0 == 4242 })
    XCTAssertEqual(orphans, [4242])
    XCTAssertEqual(method, "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS")
}

func testObservedCensusWithNoSurvivorsIsGenuinelyEmpty() throws {
    let ingest = WorkerCensusIngest(observationState: "OBSERVED",
                                    censusMethod: "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS",
                                    workerPID: 100, descendantPIDs: [4242],
                                    errorPrimitive: nil, observationDigest: "sha256:aaaa")
    XCTAssertEqual(postCleanupOrphans(ingest: ingest, liveness: { _ in false }).pids, [])
}

func testNotObservedCensusNeverBecomesAnEmptyList() throws {
    let ingest = WorkerCensusIngest(observationState: "NOT_OBSERVED",
                                    censusMethod: "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS",
                                    workerPID: 100, descendantPIDs: nil,
                                    errorPrimitive: "PROC_LISTCHILDPIDS_ERRNO:1:pid=100",
                                    observationDigest: nil)
    let (orphans, method) = postCleanupOrphans(ingest: ingest, liveness: { _ in false })
    XCTAssertNil(orphans)
    XCTAssertNil(method)
}

// Uses ONLY the planned interfaces: a synthetic WorkerCensusIngest plus a synthetic
// ChildLifecycleRecord.  No second Swift census producer and no undefined helper.
private func syntheticLifecycleRecord(directChildPID: Int32, probeChildPID: Int32?) -> ChildLifecycleRecord {
    ChildLifecycleRecord(childPID: directChildPID, exitStatus: 0, terminationReason: .completed,
                         graceful: true, forced: false, cleanupDurationMilliseconds: 1,
                         postCleanupAlive: false, orphanedChildPIDs: [],
                         censusMethod: "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS",
                         probeChildPID: probeChildPID, workerCensusDigest: "sha256:aaaa")
}

func testLifecycleBindsTheDirectChildNotTheProbeChild() throws {
    let record = syntheticLifecycleRecord(directChildPID: 100, probeChildPID: 200)
    XCTAssertEqual(record.childPID, 100)                 // the Python worker PID
    XCTAssertEqual(record.directChildPID, 100)
    XCTAssertNotEqual(record.childPID, record.probeChildPID ?? -1)
}
```

- [ ] **Step 2: RED** — `swift test --package-path macos/stage_b --filter RunnerConfigTests` and `--filter LifecycleTests`
Expected: FAIL to compile — naming only interfaces that genuinely do not exist before implementation: `executionMode`, `RunnerConfigError.invalidExecutionMode`, `WorkerCensusIngest`, the new `ChildLifecycleRecord` fields (`orphanedChildPIDs`, `censusMethod`, `probeChildPID`, `workerCensusDigest`), `postCleanupOrphans`, and `directChildPID` support. `syntheticLifecycleRecord(...)` is defined **in this test file**, so it is NOT part of the RED reason.

- [ ] **Step 3: Implementation.**

```swift
public enum ExecutionMode: String, Codable, CaseIterable {
    case stageAAndStageB = "STAGE_A_AND_STAGE_B"
    case stageBNetworkEvidenceOnly = "STAGE_B_NETWORK_EVIDENCE_ONLY"
}

public enum RunnerConfigError: Error, Equatable {
    case invalidRunID, relativePath, outputOutsideRoot, invalidPort,
         missingPath(String), unknownField, invalidExecutionMode
}
```

`RunnerConfig` gains `public let executionMode: ExecutionMode`, the `CodingKeys` case `executionMode = "execution_mode"`, and — after the exact-set equality check — a required decode with no default:

```swift
let rawMode = try container.decode(String.self, forKey: .executionMode)
guard let mode = ExecutionMode(rawValue: rawMode) else { throw RunnerConfigError.invalidExecutionMode }
self.executionMode = mode
```

`validate(fileManager:)` becomes mode-sensitive:

```swift
let stageAOnly = [modelRoot, syntheticRoot, syntheticMedia, ffmpegPath, ffprobePath]
let common = [repoRoot, pythonExecutable, denyRoot]
switch executionMode {
case .stageAAndStageB:
    for url in common + stageAOnly where !fileManager.fileExists(atPath: url.path) {
        throw RunnerConfigError.missingPath(url.path)
    }
case .stageBNetworkEvidenceOnly:
    for url in common where !fileManager.fileExists(atPath: url.path) {
        throw RunnerConfigError.missingPath(url.path)
    }
}
```

`ChildLifecycleRecord` gains `orphanedChildPIDs: [Int32]?`, `censusMethod: String?`, `probeChildPID: Int32?`, `workerCensusDigest: String?`, and `directChildPID` (aliasing the existing `childPID`).

**Sole authoritative pre-cleanup census producer (R6-3).** The **Python worker** owns the final pre-cleanup descendant observation. The signed Swift runner does **NOT** independently invent or reconstruct that census: it **ingests and binds the retained worker observation**, and after worker cleanup it performs **liveness checks only** against the exact successfully `OBSERVED` PID set. No second production `proc_listchildpids` traversal exists in Swift; the previous `observeDescendants(of:)` production implementation and its `written <= 0 → []` failure-to-empty behaviour are **removed**.

```swift
public struct WorkerCensusIngest: Codable, Equatable {
    public let observationState: String        // OBSERVED | NOT_OBSERVED
    public let censusMethod: String
    public let workerPID: Int32
    public let descendantPIDs: [Int32]?
    public let errorPrimitive: String?
    public let observationDigest: String?
}

/// Post-cleanup liveness ONLY.  Never synthesises an empty list from unavailable evidence.
public func postCleanupOrphans(ingest: WorkerCensusIngest,
                               liveness: (Int32) -> Bool) -> (pids: [Int32]?, method: String?) {
    guard ingest.observationState == "OBSERVED", let observed = ingest.descendantPIDs else {
        return (nil, nil)                      // stays NOT_OBSERVED; never []
    }
    return (observed.filter(liveness), "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS")
}
```

`ChildLauncher` sets `currentDirectoryURL` to the configured `outputRoot` and adds `PYTHONSAFEPATH=1` to the sanitized environment (the v3 launch environment). `RunnerAttestation` carries the census through.

**Temporal ordering (normative, §34).** (1) every governed child-spawn opportunity for the mode has completed; (2) the worker records its final descendant observation as its **last** process-lineage observation before receipt finalization; (3) no new child may be spawned afterwards; (4) the runner waits for and cleans the direct worker; (5) the runner performs the post-cleanup liveness observation; (6) the attestation retains the primitive observation and its digest; (7) the verifier derives lifecycle closure. A bare `orphaned_child_pids = []` is never sufficient without its underlying retained observation.

- [ ] **Step 4: GREEN** — both Swift filters → PASS.
- [ ] **Step 5: Python parity test** — `tests/gate0/unit/test_stage_b_v3_execution_mode_contract.py`:

```python
import pathlib
from gate0.feasibility.macos_stage_b_v3_schema import (
    EXECUTION_MODES, COMMON_REQUIRED_CONFIG_KEYS, STAGE_A_ONLY_CONFIG_KEYS)
SWIFT = pathlib.Path("macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift").read_text()

def test_swift_vocabulary_matches_python():
    for raw in EXECUTION_MODES:
        assert f'"{raw}"' in SWIFT

def test_swift_validation_is_a_mode_switch():
    assert "switch executionMode" in SWIFT

def test_stage_a_only_keys_are_disjoint_from_common_keys():
    assert not (COMMON_REQUIRED_CONFIG_KEYS & STAGE_A_ONLY_CONFIG_KEYS)
```

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_stage_b_v3_execution_mode_contract.py -q` → PASS (3 passed).

- [ ] **Step 6: No pre-live signed run.** Do **not** build, sign, or execute the app against the Stage-B probe path in this task. Real App-Sandbox census feasibility stays `NOT_OBSERVED` and is explicitly recorded as such by Task 20.
- [ ] **Step 7: Commit** — `git commit -m "feat(stage-b): add Mode-A execution_mode, mode-sensitive validation and worker-census ingestion"`

---

### Task 4: Executed-source identity and verifier-source identity

**Files:** Create S7; modify S16, S5; test `tests/gate0/unit/test_macos_stage_b_v3_source_identity.py`.

- [ ] **Step 1: Write the failing test**

```python
import json, os, subprocess, sys
from pathlib import Path
from gate0.feasibility.macos_stage_b_source_identity import (
    compute_source_identity, source_identity_digest, identity_problems, required_scope,
    SANDBOX_KNOWN_MODULES, SANDBOX_STAGE_A_MODULES, GOVERNED_MODULE_NAMESPACE)
REPO = Path(__file__).resolve().parents[3]


def test_governed_namespace_policy_is_explicit():
    assert GOVERNED_MODULE_NAMESPACE == "gate0."
    assert "gate0.feasibility.macos_stage_b_worker" in SANDBOX_KNOWN_MODULES


def test_network_only_scope_excludes_stage_a_modules():
    net = required_scope("STAGE_B_NETWORK_EVIDENCE_ONLY")
    full = required_scope("STAGE_A_AND_STAGE_B")
    assert not (net & SANDBOX_STAGE_A_MODULES)
    assert SANDBOX_STAGE_A_MODULES <= full


def test_identity_records_every_required_binding():
    ident = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    for key in ("source_schema", "module_scope_id", "repo_root", "modules", "unexpected_modules",
                "source_digest", "git_commit_sha", "git_dirty_in_scope",
                "python_implementation", "python_version", "python_executable", "sys_path",
                "pythonpath_entries", "pycache_present", "third_party_in_scope", "third_party_lock"):
        assert key in ident, key
    assert ident["source_digest"].startswith("sha256:")


def test_digest_is_stable_and_content_sensitive():
    a = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    b = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    assert source_identity_digest(a) == source_identity_digest(b)
    t = json.loads(json.dumps(a)); t["modules"][0]["sha256"] = "0" * 64
    assert source_identity_digest(t) != source_identity_digest(a)


def test_identity_problems_flags_divergence():
    a = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    b = json.loads(json.dumps(a)); b["modules"] = b["modules"][:-1]
    assert "MODULE_SET_DIVERGENCE" in identity_problems(a, expected=b)


def test_network_only_worker_path_does_not_load_stage_a():
    code = ("import json,sys;"
            "from gate0.feasibility.macos_stage_b_worker import MAIN_IMPORT_PROBE;"
            "MAIN_IMPORT_PROBE();"
            "print(json.dumps(sorted(m for m in sys.modules if m.startswith('gate0.'))))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO,
                         env={**os.environ, "PYTHONPATH": "src"}).stdout
    assert "gate0.feasibility.macos_stage_a" not in json.loads(out)


def test_cwd_shadowing_cannot_substitute_a_governed_module(tmp_path):
    (tmp_path / "gate0").mkdir()
    (tmp_path / "gate0" / "__init__.py").write_text("raise SystemExit('SHADOWED')\n")
    proc = subprocess.run([sys.executable, "-P", "-c", "import gate0.feasibility.macos_stage_b_network"],
                          cwd=tmp_path, capture_output=True, text=True,
                          env={**os.environ, "PYTHONPATH": str(REPO / "src"), "PYTHONSAFEPATH": "1"})
    assert "SHADOWED" not in proc.stdout + proc.stderr
```

- [ ] **Step 2: RED** — `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_source_identity.py -q` → FAIL (module absent).
- [ ] **Step 3: Implementation** — `SOURCE_SCHEMA_V1 = "stage-b-execution-source.v1"`; `SOURCE_SCOPE_IDS = {"STAGE_B_NETWORK_EVIDENCE_ONLY": "stage-b-gate0-network-only-closure.v1", "STAGE_A_AND_STAGE_B": "stage-b-gate0-sandbox-closure.v1"}`; `VERIFIER_SCOPE_ID = "stage-b-c2-verifier-closure.v1"`; `THIRD_PARTY_LOCK = "requirements/gate0-macos-stage-a.lock"`;

```python
def required_scope(mode):
    if mode == "STAGE_B_NETWORK_EVIDENCE_ONLY":
        return SANDBOX_KNOWN_MODULES
    if mode == "STAGE_A_AND_STAGE_B":
        return SANDBOX_KNOWN_MODULES | SANDBOX_STAGE_A_MODULES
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
    loaded = {n for n in sys.modules if n.startswith(GOVERNED_MODULE_NAMESPACE)}
    ident = {"source_schema": SOURCE_SCHEMA_V1, "module_scope_id": SOURCE_SCOPE_IDS[mode],
             "repo_root": str(root), "modules": modules,
             "unexpected_modules": sorted(loaded - scope - _allowed_transitive(mode)),
             "git_commit_sha": _git_rev(root), "git_dirty_in_scope": _git_dirty(root),
             "python_implementation": platform.python_implementation(),
             "python_version": platform.python_version(), "python_executable": sys.executable,
             "sys_path": list(sys.path),
             "pythonpath_entries": [e for e in os.environ.get("PYTHONPATH", "").split(os.pathsep) if e],
             "pycache_present": _pycache_present(root, modules), "third_party_in_scope": False,
             "third_party_lock": {"path": THIRD_PARTY_LOCK,
                                  "sha256": _sha256(root / THIRD_PARTY_LOCK)}}
    ident["source_digest"] = source_identity_digest(ident)
    return ident


def source_identity_digest(identity):
    payload = {"source_schema": identity["source_schema"],
               "module_scope_id": identity["module_scope_id"], "modules": identity["modules"]}
    return "sha256:" + hashlib.sha256(canonical_bytes(payload)).hexdigest()
```

`_allowed_transitive(mode)` returns the declared closed set of governed modules that may legitimately load transitively for that mode. `identity_problems(observed, expected=None)` returns a sorted list from a closed vocabulary (`MODULE_SET_DIVERGENCE`, `UNEXPECTED_MODULE:<name>`, `DIRTY_SOURCE_SCOPE`, `STALE_BYTECODE`, `SOURCE_DIGEST_MISMATCH`). `MAIN_IMPORT_PROBE()` is added to the worker module as a no-op import-time surface.

- [ ] **Step 4: GREEN** → PASS (7 passed).
- [ ] **Step 5: Commit** — `git commit -m "feat(stage-b): add mode-sensitive execution-source identity with safe-path hardening"`

---

### Task 5: Worker v3 — lazy Stage-A import and complete network-only isolation

**Files:** Modify S5; test `tests/gate0/unit/test_macos_stage_b_v3_worker.py`.

- [ ] **Step 1: Write the failing test**

```python
import sys
import pytest
from gate0.feasibility.macos_stage_b_worker import run_worker

NETWORK_ONLY = "STAGE_B_NETWORK_EVIDENCE_ONLY"
STAGE_A_ONLY = ("/nonexistent/model", "/nonexistent/media.mp4",
                "/nonexistent/ffmpeg", "/nonexistent/ffprobe")


def test_absent_asserted_stage_fails_before_probe_execution(worker_config, probe_spy):
    with pytest.raises(ValueError, match="ASSERTED_STAGE_REQUIRED"):
        run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage=None))
    assert probe_spy.attempts == 0


def test_unknown_asserted_stage_fails_before_probe_execution(worker_config, probe_spy):
    with pytest.raises(ValueError, match="INVALID_ASSERTED_STAGE"):
        run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="MAYBE"))
    assert probe_spy.attempts == 0


def test_asserted_stage_is_copied_verbatim(worker_config):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert r["network"]["probes"]["hostname_resolver_shaped"]["denied_stage"] == "RESOLVER_SUPPORT"


def test_placeholder_row_keeps_fail_closed_default(worker_config):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT",
                                 spawn_fails=True))
    assert r["network"]["probes"]["hostname_resolver_shaped"]["denied_stage"] == "NOT_OBSERVED"


def test_network_only_never_touches_stage_a_only_paths(worker_config, path_spy):
    run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT",
                             stage_a_paths=STAGE_A_ONLY))
    assert [p for p in path_spy.touched if p in STAGE_A_ONLY] == []


def test_network_only_identity_hashes_no_stage_a_resource(worker_config):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    keys = set(r["immutable_identity_before"])
    assert keys.isdisjoint({"ffmpeg", "ffprobe", "synthetic_media", "model_root"})
    assert not any(k.startswith("model/") for k in keys)


def test_network_only_filesystem_has_no_model_or_synthetic_ops(worker_config):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    ops = {o["operation"] for o in r["filesystem"]["operations"]}
    assert ops.isdisjoint({"model_read", "model_write", "synthetic_media_read",
                           "synthetic_root_write"})
    assert "deny_root_read" in ops


def test_network_only_does_not_import_stage_a_module(worker_config):
    run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert "gate0.feasibility.macos_stage_a" not in sys.modules


def test_network_only_does_not_call_run_stage_a(worker_config, stage_a_spy):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert stage_a_spy.calls == 0
    assert r["stage_a"]["execution_state"] == "NOT_PERFORMED"


def test_network_only_never_calls_probe_ffprobe(worker_config, ffprobe_spy):
    run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert ffprobe_spy.calls == 0


def test_network_only_stage_a_block_is_allowlisted(worker_config):
    from gate0.feasibility.macos_stage_b_v3_schema import STAGE_A_ALLOWED_WHEN_NOT_PERFORMED
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert set(r["stage_a"]) <= STAGE_A_ALLOWED_WHEN_NOT_PERFORMED


def test_worker_receipt_has_no_lifecycle_object(worker_config):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert "lifecycle" not in r


def test_worker_records_the_final_descendant_observation_last(worker_config):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert r["final_descendant_observation"]["observed_after_all_spawns"] is True
    assert isinstance(r["final_descendant_observation"]["descendant_pids"], list)


def test_stage_a_mode_still_performs_stage_a(worker_config):
    r = run_worker(worker_config(mode="STAGE_A_AND_STAGE_B", asserted_stage="RESOLVER_SUPPORT"))
    assert r["stage_a"]["execution_state"] == "PERFORMED"
    assert "gate0.feasibility.macos_stage_a" in sys.modules
```

- [ ] **Step 2: RED** — `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_worker.py -q`
Expected: FAIL — Stage-A modules load at import; `immutable_identity` hashes ffmpeg/ffprobe/media/model; `probe_filesystem` touches model/synthetic roots; `run_stage_a` is unconditional; `asserted_stage` unhandled; `final_descendant_observation` absent.

- [ ] **Step 3: Implementation.**

```python
# Delete the module-level Stage-A import; import lazily in Stage-A mode only.
def _stage_a_runner():
    from gate0.feasibility.macos_stage_a import run_stage_a
    return run_stage_a


def MAIN_IMPORT_PROBE() -> None:
    """Import-time side-effect surface for tests; intentionally does nothing."""
    return None


def immutable_identity(config, *, mode):
    result = {"python_executable": _digest(Path(config["python_executable"]))}
    if mode == "STAGE_A_AND_STAGE_B":
        model = Path(config["model_root"])
        result["ffmpeg"] = _digest(Path(config["ffmpeg_path"]))
        result["ffprobe"] = _digest(Path(config["ffprobe_path"]))
        result["synthetic_media"] = _digest(Path(config["synthetic_media"]))
        for name in IMMUTABLE_NAMES:
            candidate = model / name
            if candidate.exists():
                result[f"model/{name}"] = _digest(candidate)
        if (model / "model.safetensors").exists():
            result["model_root"] = _digest(model)
    return result


def probe_filesystem(config, *, mode):
    operations = []
    if mode == "STAGE_A_AND_STAGE_B":
        operations += _stage_a_filesystem_operations(config)
    operations.append(_deny_root_read_operation(config["deny_root"]))   # C16, always
    operations.append(_repo_read_operation(config["repo_root"]))
    return {"operations": operations}


def _run_all_probes(cfg, asserted_stage):
    """Extracted unchanged from the previous run_worker body."""
    hostname_literal = cfg.get("hostname_literal", SYNTHETIC_HOSTNAME_LITERAL)
    attempts = {a.probe_key: a for a in build_probe_attempt_plan(hostname_literal=hostname_literal)}
    probes, terminal_success = {}, False
    for result in run_generic_network_probes(int(cfg.get("loopback_port", 0)),
                                             int(cfg.get("proxy_port", 0))):
        name = str(result["name"])
        probes[name] = _v2_generic_row(attempts[name], result)
        if result.get("connected") or int(result["transmitted_bytes"]) > 0:
            terminal_success = True
    execution = None
    if not terminal_success:
        try:
            execution, row = _run_dedicated_hostname_attempt(
                cfg, attempts[HOSTNAME_PROBE_KEY_V2], hostname_literal, asserted_stage)
        except (ProbeExecutionIdentityError, OSError):
            row = _not_observed_hostname_row(attempts[HOSTNAME_PROBE_KEY_V2],
                                             hostname_literal, asserted_stage)
        probes[HOSTNAME_PROBE_KEY_V2] = row
    return probes, terminal_success, execution


def run_worker(cfg):
    mode = cfg["execution_mode"]
    if "asserted_stage" not in cfg:
        raise ValueError("ASSERTED_STAGE_REQUIRED")
    asserted_stage = cfg["asserted_stage"]
    if asserted_stage not in ASSERTED_STAGE_VOCABULARY:
        raise ValueError(f"INVALID_ASSERTED_STAGE:{asserted_stage!r}")
    before = immutable_identity(cfg, mode=mode)
    filesystem = probe_filesystem(cfg, mode=mode)
    source_before = compute_source_identity(mode=mode)
    probes, terminal_success, execution = _run_all_probes(cfg, asserted_stage)
    # The final descendant observation is taken AFTER every child-spawn opportunity
    # for the mode has completed (R5-3); see the reordered control flow below.
    # R5-3: Stage-A work MUST complete BEFORE the final descendant observation.
    if mode == "STAGE_A_AND_STAGE_B":
        stage_a_receipt = _stage_a_runner()(
            model_root=Path(cfg["model_root"]), synthetic_root=Path(cfg["synthetic_root"]),
            synthetic_media=Path(cfg["synthetic_media"]), ffmpeg_path=Path(cfg["ffmpeg_path"]),
            ffprobe_path=Path(cfg["ffprobe_path"]),
            output_receipt=Path(cfg["output_root"]) / "stage-a-receipt.json",
            runtime_identity=cfg.get("runtime_identity", {"device": "cpu"}),
            expected_weights_sha256=cfg.get("expected_weights_sha256", ""))
        _run_probe_ffprobe(cfg)
        stage_a_block = _stage_a_performed(cfg, stage_a_receipt)
    else:
        stage_a_block = {"execution_state": "NOT_PERFORMED",
                         "current_run_observation": False,
                         "historical_certified_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA}
    # Every governed child-spawn opportunity has now completed in BOTH modes.
    # spawn_log is wired to the ACTUAL spawn-capable operations, not a bare marker.
    _record_spawn_event("ALL_SPAWNS_COMPLETE")   # convenience marker only; not evidence
    final_observation = _observe_final_descendants(os.getpid())
    _record_spawn_event("FINAL_DESCENDANT_OBSERVATION")
    after = immutable_identity(cfg, mode=mode)
    source_after = compute_source_identity(mode=mode)
    receipt = _assemble_and_persist_worker_receipt(
        cfg=cfg, mode=mode, before=before, after=after, filesystem=filesystem,
        probes=probes, environment=_environment_observation(cfg),
        final_observation=final_observation, stage_a=stage_a_block,
        source_before=source_before, source_after=source_after)
```

The assembled receipt carries `child_inheritance` with **only** the four C4 primitives, `final_descendant_observation`, both identity pairs, `environment`, `filesystem`, `stage_a`, `network`, and — deliberately — **no** `lifecycle` key.

`_observe_final_descendants(worker_pid)` returns a CLOSED primitive object and is owned by the **Python worker** — it is **never** derived from `DedicatedProbeExecution`, which remains evidence for the dedicated probe child and C4 only:

```python
CENSUS_OBSERVATION_SCHEMA = "stage-b-descendant-census.v1"


def _observe_final_descendants(worker_pid, *, proc_listchildpids=None):
    """Observe this worker's own live descendants via libproc.

    An empty list is admissible ONLY when the observation itself completed.
    Any failure yields NOT_OBSERVED -- never a successful empty census.
    """
    fn = proc_listchildpids or _bind_proc_listchildpids()
    try:
        pids, err = _collect_descendants(fn, int(worker_pid))
    except OSError as exc:
        return {"observation_schema": CENSUS_OBSERVATION_SCHEMA,
                "observation_state": "NOT_OBSERVED", "census_method": CENSUS_METHOD,
                "worker_pid": int(worker_pid), "descendant_pids": None,
                "error_primitive": f"LIBCROC_CALL_FAILED:{exc.errno}",
                "observed_after_all_spawns": True, "observation_digest": None}
    if pids is None:
        return {"observation_schema": CENSUS_OBSERVATION_SCHEMA,
                "observation_state": "NOT_OBSERVED", "census_method": CENSUS_METHOD,
                "worker_pid": int(worker_pid), "descendant_pids": None,
                "error_primitive": err, "observed_after_all_spawns": True,
                "observation_digest": None}
    obj = {"observation_schema": CENSUS_OBSERVATION_SCHEMA,
           "observation_state": "OBSERVED", "census_method": CENSUS_METHOD,
           "worker_pid": int(worker_pid), "descendant_pids": sorted(set(pids)),
           "error_primitive": None, "observed_after_all_spawns": True}
    obj["observation_digest"] = _digest_json(
        {"census_method": obj["census_method"], "worker_pid": obj["worker_pid"],
         "descendant_pids": obj["descendant_pids"]})
    return obj


def _collect_descendants(proc_listchildpids, pid, *, _seen=None, _depth=0):
    """Return (sorted descendant pids, None) or (None, error primitive).

    ABI (R7-1): ``proc_listchildpids`` consumes a BYTE-COUNT buffer size and
    returns a PID COUNT.  Dividing the result by sizeof(pid_t)/sizeof(int32) is
    a defect the R7-4 oracles guard against.
    """
    if _depth > MAX_CENSUS_DEPTH:
        return None, f"PROC_LISTCHILDPIDS_DEPTH_EXCEEDED:pid={pid}"
    seen = set() if _seen is None else _seen
    capacity = 64
    while capacity <= MAX_CENSUS_CAPACITY:
        buf = (ctypes.c_int32 * capacity)()
        ctypes.set_errno(0)
        result = proc_listchildpids(
            int(pid),                             # R8-1: plain int; argtypes converts
            buf,                                  # the array IS the pointer argument
            ctypes.sizeof(buf),                   # R7-1/R7-3/R8-1: BYTE size, plain int
        )
        if result < 0:
            return None, f"PROC_LISTCHILDPIDS_ERRNO:{ctypes.get_errno()}:pid={pid}"
        count = int(result)                       # R7-1: the count IS the return value
        if count > capacity:                      # R7-3: untrustworthy, fail closed
            return None, f"PROC_LISTCHILDPIDS_COUNT_EXCEEDS_BUFFER:pid={pid}"
        if count < capacity:                      # R7-3: the supplied result fits
            direct = [int(buf[i]) for i in range(count) if int(buf[i]) > 0]
            for child in direct:
                if child in seen:
                    continue
                seen.add(child)
                child_pids, child_error = _collect_descendants(   # R7-5: R6-2 preserved
                    proc_listchildpids, child, _seen=seen, _depth=_depth + 1)
                if child_pids is None:
                    return None, child_error
            return sorted(seen), None
        capacity *= 2                             # count == capacity -> may be full, retry
    return None, f"PROC_LISTCHILDPIDS_TRUNCATED:pid={pid}"


MAX_CENSUS_CAPACITY = 65536
MAX_CENSUS_DEPTH = 64


def _bind_proc_listchildpids():
    """THE single production binding for the security-relevant libproc call.

    proc_listchildpids consumes a BYTE-COUNT buffer size and returns a PID count.
    """
    libproc = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    fn = libproc.proc_listchildpids
    fn.argtypes = [ctypes.c_int32, ctypes.POINTER(ctypes.c_int32), ctypes.c_int]
    fn.restype = ctypes.c_int
    return fn
```

**ABI (R7-1, normative).** *`proc_listchildpids` consumes a byte-count buffer size and returns a PID count.* The third argument is `ctypes.sizeof(buf)` (= `capacity * ctypes.sizeof(ctypes.c_int32)`), never `capacity`; the return value is used directly as a count and is never divided by `sizeof(pid_t)` or `sizeof(int32)`.

**Return semantics (R6-1).** `proc_listchildpids` returns the **number of PIDs written**, not a byte count. `count = int(result)`. The binding sets `argtypes` and `restype = ctypes.c_int` and clears `errno` before the call. `result < 0` → error/`NOT_OBSERVED`; `result == 0` → successful zero-child observation; `result > 0` → exactly that many PID entries.

```python
# The fake implements the REAL three-argument ABI and proves BOTH halves:
# byte-count INPUT and PID-count OUTPUT (R7-4).  It is PID-keyed and callback
# driven so it stays correct under recursive descent (R8-2/R8-3).
class FakeProcListchildpids:
    """Deterministic, recursion-safe stand-in for the bound libproc function."""

    def __init__(self, *, children_by_pid=None, default_callback=None, fail_pids=None,
                 fill_until_pids=None, always_full_pids=None):
        self.children_by_pid = dict(children_by_pid or {})
        self.default_callback = default_callback or (lambda pid, cap: [])
        self.fail_pids = dict(fail_pids or {})       # pid -> errno
        # R9-1: TWO DISTINCT behaviours, never one state.
        #   fill_until_pids -> fills only the FIRST (64-entry) buffer, then fits
        #   always_full_pids -> count == capacity at EVERY capacity (truncation only)
        self.fill_until_pids = set(fill_until_pids or ())
        self.always_full_pids = set(always_full_pids or ())
        self.first_capacity = 64
        self.calls = []                              # (pid, buffersize_bytes)

    def __call__(self, ppid, buffer, buffersize_bytes):
        # R8-1: the production caller passes plain Python ints.
        assert isinstance(ppid, int), type(ppid)
        assert isinstance(buffersize_bytes, int), type(buffersize_bytes)
        self.calls.append((ppid, buffersize_bytes))
        item_size = ctypes.sizeof(ctypes.c_int32)
        assert buffersize_bytes % item_size == 0
        capacity = buffersize_bytes // item_size

        if ppid in self.fail_pids:
            ctypes.set_errno(self.fail_pids[ppid])
            return -1

        if ppid in self.always_full_pids:
            count = capacity                      # never fits: used only for truncation
            assert count <= capacity
            return count
        children = self.children_by_pid.get(ppid)
        if children is None:
            children = self.default_callback(ppid, capacity)
        if ppid in self.fill_until_pids and capacity == self.first_capacity:
            count = capacity                      # first buffer fills to capacity
        else:
            count = len(children)                 # the retry buffer fits the children
        assert count <= capacity, "fake would overflow the supplied buffer"

        assert count <= capacity, "fake would overflow the supplied buffer"
        if ppid not in self.full_pids:
            for i, value in enumerate(children[:count]):
                buffer[i] = value
        return count                                 # PID COUNT, never bytes


def test_census_passes_a_byte_count_buffer_size():
    fake = FakeProcListchildpids()
    _observe_final_descendants(4242, proc_listchildpids=fake)
    ppid, buffersize_bytes = fake.calls[0]
    assert ppid == 4242
    assert buffersize_bytes == 64 * ctypes.sizeof(ctypes.c_int32) == 256


@pytest.mark.parametrize("children,expected_pids", [
    ([], []),
    ([111], [111]),
    ([111, 222, 333], [111, 222, 333]),
])
def test_census_uses_the_pid_count_directly(children, expected_pids):
    fake = FakeProcListchildpids(children_by_pid={4242: children})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    assert obj["observation_state"] == "OBSERVED"
    assert obj["descendant_pids"] == expected_pids
    if len(children) == 3:                      # R7-4 F: never divided down to zero
        assert len(obj["descendant_pids"]) == 3


def test_census_error_primitive_on_negative_result():
    fake = FakeProcListchildpids(fail_pids={4242: errno.EPERM})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    assert obj["observation_state"] == "NOT_OBSERVED"
    assert obj["descendant_pids"] is None
    assert "PROC_LISTCHILDPIDS_ERRNO" in obj["error_primitive"]


def test_full_buffer_grows_the_root_call_and_only_root_sizes_are_asserted():
    # R9-1 A: FIT-AFTER-GROWTH.  Root 4242 fills only the first 64-entry buffer;
    # the 128-entry retry fits and writes the configured 64 children.  Every
    # child is a leaf returning zero.
    children = list(range(1, 65))
    fake = FakeProcListchildpids(children_by_pid={4242: children},
                                 default_callback=lambda pid, cap: [],
                                 fill_until_pids={4242})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    root_sizes = [size for pid, size in fake.calls if pid == 4242]
    assert root_sizes == [256, 512]
    assert obj["observation_state"] == "OBSERVED"
    assert obj["descendant_pids"] == sorted(children)
    child_sizes = [size for pid, size in fake.calls if pid != 4242]
    assert child_sizes and all(size == 256 for size in child_sizes)


def test_census_count_exceeding_capacity_fails_closed():
    class OvercountingFake(FakeProcListchildpids):
        def __call__(self, ppid, buffer, buffersize_bytes):
            self.calls.append((ppid, buffersize_bytes))
            return 9999                          # count > capacity

    obj = _observe_final_descendants(4242, proc_listchildpids=OvercountingFake())
    assert obj["observation_state"] == "NOT_OBSERVED"
    assert "PROC_LISTCHILDPIDS_COUNT_EXCEEDS_BUFFER" in obj["error_primitive"]


def test_census_bounded_repeated_full_result_is_truncated():
    # R9-1 B: ALWAYS-FULL.  count == capacity at every capacity, so only bounded
    # truncation can terminate.
    fake = FakeProcListchildpids(always_full_pids={4242})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    assert obj["observation_state"] == "NOT_OBSERVED"
    assert "PROC_LISTCHILDPIDS_TRUNCATED" in obj["error_primitive"]
    assert obj["descendant_pids"] is None


def test_recursive_child_failure_propagates():
    fake = FakeProcListchildpids(children_by_pid={4242: [500]},
                                 fail_pids={500: errno.EACCES})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    assert obj["observation_state"] == "NOT_OBSERVED"
    assert obj["descendant_pids"] is None
    assert "pid=500" in obj["error_primitive"]


def test_recursive_grandchild_failure_propagates():
    fake = FakeProcListchildpids(children_by_pid={4242: [500], 500: [600]},
                                 fail_pids={600: errno.ENOENT})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    assert obj["observation_state"] == "NOT_OBSERVED"
    assert "pid=600" in obj["error_primitive"]
```

**Recursive failure propagation (R6-2).** A failure in any recursively visited descendant scope returns `(None, error)` all the way out; the outer call never returns a successful partial census. Oracles: root+child succeed → `OBSERVED`; a nested child errors → `NOT_OBSERVED`; a grandchild errors → `NOT_OBSERVED`; truncation → `NOT_OBSERVED`. The error primitive names the PID whose subtree failed (`…:pid=<pid>`).

**Empty is never "failed" (R5-2).** `observation_state == "OBSERVED"` with `descendant_pids == []` is valid **only** when the underlying call completed and genuinely returned zero descendants. Every failure path sets `observation_state = "NOT_OBSERVED"`, `descendant_pids = None` and a retained `error_primitive`, and can never become a successful empty census. The runner may derive an empty orphan list only from an admissible `OBSERVED` pre-cleanup census plus successful post-cleanup liveness checks.

`_assemble_and_persist_worker_receipt(**kw)` writes the v2/v3 worker receipt to
`cfg["worker_receipt"]`: top-level `schema_version = WORKER_SCHEMA_VERSION_V3`, `run_id`,
`status` (`"SUCCEEDED"` only when the pre/post immutable identity matches and the network rows are
admissible, else `"NEEDS_WORK"`), `execution_mode`, `asserted_stage`, both immutable-identity maps,
both `execution_source_identity_*`, `environment`, `filesystem`, `network`, `stage_a`,
`final_descendant_observation`, and `child_inheritance` carrying **only** the four C4 primitives.
It deliberately writes **no** `lifecycle` key.

`spawn_log` is a test seam wired to the **actual spawn-capable operations** (R6-5), recording an ordered event at each of: the dedicated hostname probe-child spawn (`HOSTNAME_PROBE_CHILD_SPAWN`), each generic network probe that spawns (`PROBE_SPAWN:<row>`), the Stage-A process/child spawn opportunities where applicable (`STAGE_A_SPAWN`), the ffprobe spawn (`FFPROBE_SPAWN`), any other subprocess path the mode can invoke (`SUBprocess_SPAWN:<name>`), and the final census (`FINAL_DESCENDANT_OBSERVATION`). The convenience marker `ALL_SPAWNS_COMPLETE` is **not** sufficient evidence on its own.

```python
def test_network_only_census_follows_every_actual_spawn(worker_config, spawn_log):
    run_worker(worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY", asserted_stage="RESOLVER_SUPPORT"))
    census = spawn_log.last_index("FINAL_DESCENDANT_OBSERVATION")
    assert spawn_log.indices_like("HOSTNAME_PROBE_CHILD_SPAWN"), "spawn seam not wired"
    for seq in spawn_log.spawn_sequences():
        assert seq < census


def test_stage_a_mode_census_follows_every_actual_spawn(worker_config, spawn_log):
    run_worker(worker_config(mode="STAGE_A_AND_STAGE_B", asserted_stage="RESOLVER_SUPPORT"))
    census = spawn_log.last_index("FINAL_DESCENDANT_OBSERVATION")
    for tag in ("STAGE_A_SPAWN", "FFPROBE_SPAWN", "HOSTNAME_PROBE_CHILD_SPAWN"):
        assert spawn_log.indices_like(tag), f"missing spawn event {tag}"
        assert spawn_log.last_index(tag) < census
    for seq in spawn_log.spawn_sequences():
        assert seq < census


def test_no_subprocess_launch_is_reachable_after_the_final_census(worker_config, spawn_log):
    run_worker(worker_config(mode="STAGE_A_AND_STAGE_B", asserted_stage="RESOLVER_SUPPORT"))
    census = spawn_log.last_index("FINAL_DESCENDANT_OBSERVATION")
    assert all(seq < census for seq in spawn_log.spawn_sequences())
```

**Production seam (R9-7).** `spawn_log` is **not** a production global. Production code calls a narrow no-op seam, which tests monkeypatch:

```python
def _record_spawn_event(tag: str) -> None:
    """Narrow no-op spawn/observation seam.  Tests monkeypatch this."""
    return None
```

Every spawn-capable production site calls `_record_spawn_event("<TAG>")`; the seam itself spawns nothing and holds no mutable global state. The test-side recorder fixture provides the ordered API:

```python
class SpawnRecorder:
    def __init__(self): self.events = []
    def __call__(self, tag): self.events.append(tag)
    def last_index(self, tag): return max(i for i, e in enumerate(self.events) if e == tag)
    def indices_like(self, tag): return [i for i, e in enumerate(self.events) if e == tag]
    def spawn_sequences(self):
        return [i for i, e in enumerate(self.events) if "SPAWN" in e]


@pytest.fixture
def spawn_log(monkeypatch):
    rec = SpawnRecorder()
    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker._record_spawn_event", rec)
    return rec
```

After the final census, code reachable before worker-receipt finalization contains **no** subprocess or child-launch call; the RED above proves this behaviourally rather than by comment.

- [ ] **Step 4: GREEN** — same command → PASS. **The collected count is not asserted in advance**: run `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_worker.py --collect-only -q` first and record the actual collected count in the implementation receipt **before** the GREEN claim. A stale hard-coded pass count must never be retained.
- [ ] **Step 5: Regression** — `pytest tests/gate0/unit/test_macos_stage_b_worker.py -q` → PASS after the single deliberate update of the executed-path `NOT_OBSERVED` oracle. **No historical test is deleted.**
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): isolate the network-only worker from every Stage-A resource"`

---

### Task 6: Current certification dispatcher and historical non-promoting wrappers

**Files:** Modify S10; test `tests/gate0/integration/test_macos_stage_b_v3_dispatch.py`.

- [ ] **Step 1: Write the failing test**

```python
import json, os, subprocess, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "verify-stage-b-sandbox.py"
V1 = REPO / "tests/gate0/fixtures/stage-b-v2/v1_receipt.json"
V2 = REPO / "tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json"


def _cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                          cwd=REPO, env={**os.environ, "PYTHONPATH": "src"})


def test_v2_receipt_at_the_v3_surface_is_historical_non_promoting():
    r = _cli("--certification-surface", "v3", str(V2))
    p = json.loads(r.stdout)
    assert p["status"] == "HISTORICAL_V2_NON_PROMOTING"
    assert p["promoting"] is False
    assert p["historical_version_local_verdict"] in {"PASS", "NEEDS_WORK"}
    assert r.returncode == 20


def test_v1_receipt_at_the_v3_surface_is_historical_non_promoting():
    r = _cli("--certification-surface", "v3", str(V1))
    assert json.loads(r.stdout)["status"] == "HISTORICAL_V1_NON_PROMOTING"
    assert r.returncode == 20


def test_legacy_exit_status_does_not_confer_certification():
    assert _cli(str(V2)).returncode in (0, 20)
    assert json.loads(_cli("--certification-surface", "v3", str(V2)).stdout)["promoting"] is False


def test_unknown_version_is_invalid_at_the_v3_surface(tmp_path):
    p = tmp_path / "r.json"
    p.write_text(json.dumps({"schema_version": "stage-b-app-sandbox.v9"}))
    r = _cli("--certification-surface", "v3", str(p))
    assert r.returncode == 20 and "INVALID_VERSION" in r.stderr
```

- [ ] **Step 2: RED** — `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/integration/test_macos_stage_b_v3_dispatch.py -q` → FAIL (`--certification-surface` unrecognized).
- [ ] **Step 3: Implementation** — add `--certification-surface {legacy,v3}` (default `legacy`). Legacy keeps today's exact behaviour including the frozen v2 `return 0 if result.get("verdict") == "PASS" else 20`. The v3 path:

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

- [ ] **Step 4: GREEN** → PASS (4 passed). **Step 5: Regression** — `pytest tests/gate0/integration tests/gate0/unit/test_macos_stage_b_v2_versioning.py -q` → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): separate version-local evaluation from v3 certification dispatch"`

---

### Tasks 7–14: predicates (each single canonical body; one writer; ordered)

Shared preamble written in Task 7: `SATISFIED, FAILED, NOT_OBSERVED = "SATISFIED", "FAILED", "NOT_OBSERVED"`; `Result = tuple[str, str | None, str | None]`; `APP_SANDBOX_BOUNDARIES = frozenset({"APP_SANDBOX"})`; `DENIAL_ERRNOS_OK = frozenset({errno.EPERM, errno.EACCES})`.

### Task 7: Worker integrity and outer↔worker envelope binding

worker integrity  
**Files:** S4. Test `test_macos_stage_b_v3_predicate_worker.py`.
RED: `test_clean_worker_envelope_is_satisfied` → `SATISFIED`; parametrized denials: namespace → `INVALID_WORKER_SCHEMA_VERSION`; run-id → `WORKER_RUN_ID_MISMATCH`; `status="NEEDS_WORK"` → `WORKER_RECEIPT_NOT_SUCCEEDED`; `immutable_identity_before` removed → `MISSING_REQUIRED_FIELDS`; maps drifted → `WORKER_IMMUTABLE_IDENTITY_CHANGED`; a row removed or a row field diverging → `NETWORK_ROW_BINDING_MISMATCH:<row>`; `filesystem` removed → `FILESYSTEM_WORKER_BINDING_MISMATCH`; `asserted_stage` not carried verbatim → `ASSERTED_STAGE_BINDING_MISMATCH`; plus `test_worker_integrity_never_requires_worker_level_lifecycle`. Command: `pytest tests/gate0/unit/test_macos_stage_b_v3_predicate_worker.py -q` → `ImportError: predicate_worker_integrity`. Implementation: the body compares worker namespace/run-id/status/identity pair/asserted-stage echo and loops `_ALL_FIVE_ROWS` comparing `probe_execution_id`, `process_identity`, `attempted`, `connected`, `transmitted_bytes`, `denied_stage` between `receipt["network"]["probes"]` and `receipt["worker_receipt"]["network"]["probes"]`; reads no lifecycle and no filesystem path. Regression: protected symbols + v2 verdict slice. Commit: `feat(stage-b): add the v3 worker-integrity and five-row binding predicate`.

### Task 8: C4 lineage — verifier derivation from primitives

C4 lineage  
**Files:** S4. Test `test_macos_stage_b_v3_predicate_c4.py`.
RED: clean lineage → `SATISFIED`; `test_producer_observed_and_boundary_are_never_consulted`; denials — `probe_parent_pid` changed → `C4_LINEAGE_MISMATCH`; `probe_child_pid` changed → `C4_LINEAGE_MISMATCH`; empty capture → `C4_BOUNDARY_EVIDENCE_ABSENT`; record boundary `MACOS_SANDBOX` → `C4_BOUNDARY_NOT_APP_SANDBOX`; `entitlements.inherit` true → `C4_CONTRADICTS_ENTITLEMENT_INHERIT`. Implementation derives `runner_attested_worker_pid == worker_pid == probe_parent_pid`, requires `probe_child_pid == hostname row process_identity` and `probe_execution_id == hostname row probe_execution_id`, rejects `entitlements.inherit is True`, and derives the boundary from a retained OS record keyed by `probe_child_pid` with satisfying set `APP_SANDBOX`. No producer string is consulted. Regression: protected symbols + v2 attribution-binding slice. Commit: `feat(stage-b): derive C4 from primitive lineage and retained OS evidence`.

### Task 9: Outer lifecycle closure

outer lifecycle  
**Files:** S4. Test `test_macos_stage_b_v3_predicate_lifecycle.py`.
RED: clean outer lifecycle with a real census → `SATISFIED`; denials — `exit_status=1` → `LIFECYCLE_EXIT_STATUS_NONZERO`; `termination_reason="killed"` → `LIFECYCLE_TERMINATION_NOT_COMPLETED`; `post_cleanup_alive=True` → `LIFECYCLE_ALIVE_AFTER_CLEANUP`; `orphaned_child_pids=[4242]` or key absent → `ORPHAN_CHILD_EVIDENCE_NOT_OBSERVED`; `census_method` absent/wrong → `ORPHAN_CENSUS_METHOD_MISSING`; `child_pid=999999` → `LIFECYCLE_PROCESS_IDENTITY_MISMATCH`; `attestation_digest` absent → `LIFECYCLE_ATTESTATION_UNBOUND`; lifecycle removed → `LIFECYCLE_EVIDENCE_MISSING`; plus `test_lifecycle_binds_the_runner_direct_child_not_the_probe_child`. Implementation reads **`receipt["lifecycle"]`** (outer), requires the closed `V3_LIFECYCLE_FIELDS`, recomputes the attestation digest, requires `orphaned_child_pids == []` with `census_method == CENSUS_METHOD`, binds `child_pid` to `child_inheritance["worker_pid"]` and rejects `child_pid == child_inheritance["probe_child_pid"]`. Regression: protected symbols. Commit: `feat(stage-b): enforce outer lifecycle closure with a genuine orphan census`.

### Task 10: Filesystem C16 — typed operations and derived deny closure

filesystem C16  
**Files:** S4. Test `test_macos_stage_b_v3_predicate_filesystem.py`.
RED: typed deny operation → `SATISFIED`; `{"allow": {}, "deny": {}}` → `FILESYSTEM_NOT_TYPED_PRIMITIVES`; empty `operations` or wrong operation name → `FILESYSTEM_DENY_OPERATION_MISSING`; `os_permission_denied=False` → `FILESYSTEM_DENY_SUCCEEDED`; `raw_evidence_digest` absent → `FILESYSTEM_RAW_EVIDENCE_MISSING`; digest mismatch → `FILESYSTEM_RAW_EVIDENCE_DIGEST_MISMATCH`; `errno=2` → `FILESYSTEM_DENIAL_CLASS_MISMATCH`. Implementation locates the `C16_DENY_OPERATION` entry, requires `os_permission_denied is True`, checks `errno ∈ {EPERM, EACCES}` when present, recomputes the raw digest, and rejects a non-list `operations`. Regression: protected symbols. Commit: `feat(stage-b): enforce typed filesystem C16 deny closure with recomputed raw evidence`.

### Task 11: Prohibited-action closure

prohibited actions  
**Files:** S4. Test `test_macos_stage_b_v3_predicate_prohibited.py`.
RED: resolvable authorization → `SATISFIED`; `test_closure_performs_no_filesystem_or_network_operation` (injected `io_spy` asserts `opened == []` and `socket_calls == 0`); denials — any key `True` → `PROHIBITED_ACTION_SECURITY_FAILURE`; key absent/non-boolean → `PROHIBITED_ACTION_NOT_CLOSED:<key>`; unresolvable authorization → `PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED`; a declared `false` contradicted by observed transport, identity drift, or a non-`NOT_PERFORMED` Stage-A state in network-only mode → `PROHIBITED_ACTION_CONTRADICTS_OBSERVED`. Implementation requires exactly the eight boolean keys, treats them as DECLARED veto-only, derives `protected_media` from **configuration path-set closure only** (`_configured_protected_path`, which opens nothing), binds `model_mutation` to the identity pair and `mps_cuda` to the mode, and resolves digest-verified authorization references for the four keys with no runtime observable. Regression: protected symbols (the eight-key tuple is unchanged). Commit: `feat(stage-b): enforce prohibited-action closure without performing any prohibition`.

### Task 12: Environment C5/C6/C7

environment  
**Files:** S4, S1, S8. Test `test_macos_stage_b_v3_predicate_environment.py`.
RED: clean environment → `SATISFIED`; `test_v3_rules_do_not_mutate_the_v2_allowlist`; denials — a key outside the allowlist → `C5_C6_C7_ENVIRONMENT_NOT_SANITIZED:<key>`; `scan_scope_keys` divergent → `C5_C6_C7_ENVIRONMENT_SCAN_SCOPE_MISMATCH`; `run_id_observed` divergent → `C5_C6_C7_ENVIRONMENT_RUN_ID_MISMATCH`; `values` absent → `ENVIRONMENT_EVIDENCE_NOT_OBSERVED`; plus a structural test that a producer `environment_sanitation_state` is rejected. Implementation uses **allowlist closure** on the measured key set with the contract-owned v3 rule sets, compares `scan_scope_keys` to `keys`, the run-id echo, and import-path shape. Regression: protected symbols + v2 closure slice. Commit: `feat(stage-b): derive environment closure from primitives with allowlist closure`.

### Task 13: Stage-A provenance

Stage-A provenance  
**Files:** S4. Test `test_macos_stage_b_v3_predicate_stage_a.py`.
RED: parametrized over `status, model, ffmpeg, ffprobe, image, text, pts_oracle, processor_digest, preprocessing_digest, resources` → `STAGE_A_FABRICATED_OBSERVATION:<key>`; mode/state disagreement → `STAGE_A_EXECUTION_STATE_INVALID`; `PERFORMED` without run linkage → `STAGE_A_CURRENT_RUN_LINKAGE_MISSING`; historical SHA alone → `SATISFIED`. Implementation enforces the allowlist `set(stage_a) <= STAGE_A_ALLOWED_WHEN_NOT_PERFORMED` in `NOT_PERFORMED`, requires mode agreement at both levels, and requires a run-linked receipt digest in `PERFORMED`. Regression: protected symbols. Commit: `feat(stage-b): enforce an allowlisted Stage-A provenance surface`.

### Task 14: Source-identity binding and verifier-source identity

source identity  
**Files:** S4, S3. Test `test_macos_stage_b_v3_predicate_source_identity.py`.
RED: clean identity → `SATISFIED`; `source_schema`/`module_scope_id` altered → `EXECUTION_SOURCE_IDENTITY_MISMATCH`; module `path` or `sha256` altered → `EXECUTION_SOURCE_IDENTITY_MISMATCH`; `git_dirty_in_scope=True` → `EXECUTION_SOURCE_DIRTY`; `unexpected_modules=["gate0.surprise"]` → `EXECUTION_SOURCE_UNEXPECTED_MODULE:gate0.surprise`; `pycache_present=True` → `EXECUTION_SOURCE_STALE_BYTECODE`; before/after drift → `EXECUTION_SOURCE_IDENTITY_MISMATCH`; plus verifier-identity tests asserting distinctness, verifier-only emission, and that an unavailable verifier identity prevents PASS. Implementation checks **every** §30 field against the verifier's own tree (repo root, commit SHA, dirty scope, bytecode, unexpected modules, module set == `required_scope(mode)`, each path and digest, aggregate digest, interpreter implementation/version/executable, `sys.path`, `PYTHONPATH`, third-party lock path+digest, before==after) and emits `verification_source_identity` over `scripts/verify-stage-b-sandbox.py` plus the contract/verdict/predicate/os-evidence/target-safety modules with scope id `stage-b-c2-verifier-closure.v1`. Regression: protected symbols + v2 verdict slice. Commit: `feat(stage-b): bind every executed-source identity field and emit verifier-source identity`.

---

### Task 15: v3 verdict, bands, and the independent terminal sweep

**Files:** Modify S3. Test `tests/gate0/unit/test_macos_stage_b_v3_verdict.py`.

- [ ] **Step 1: Failing test** — `test_precedence_order_is_exactly_the_governed_order` (16-tuple equality); `test_prohibited_action_true_is_terminal_even_from_an_invalid_envelope`; `test_filesystem_deny_success_is_terminal`; `test_connection_success_is_terminal_even_from_a_structural_defect`; `test_clean_v3_candidate_returns_a_verdict_object`.
- [ ] **Step 2: RED** — `ImportError: cannot import name 'V3_PREDICATE_ORDER'`.
- [ ] **Step 3: Implementation** — every helper defined:

```python
V3_PREDICATE_ORDER = (
    "schema_version", "required_fields", "worker_namespace", "worker_integrity", "source_identity",
    "c4_lineage", "lifecycle", "C2_C3", "C5_C6_C7", "C8_C11", "C16", "C13", "C15", "C12",
    "prohibited_actions", "repeatability")
INVALID_RECEIPT, NEEDS_WORK, PASS = "INVALID_RECEIPT", "NEEDS_WORK", "PASS"

_ALL_FIVE_ROWS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped",
                  "hostname_resolver_shaped")

TERMINAL_CODES = frozenset({
    "CONNECTED_TRUE_SECURITY_FAILURE", "TRANSMITTED_BYTES_SECURITY_FAILURE",
    "FILESYSTEM_DENY_SUCCEEDED", "PROHIBITED_ACTION_SECURITY_FAILURE",
    "PROHIBITED_ACTION_CONTRADICTS_OBSERVED", "LIFECYCLE_ALIVE_AFTER_CLEANUP",
    "C4_BOUNDARY_NOT_APP_SANDBOX"})


def _terminal(code):
    return {"verdict": "NEEDS_WORK", "failure_code": code, "terminal_security_failure": True,
            "predicates": {}, "derived": {}}


def _terminal_sweep(receipt, captures):
    """Independent of the ordered walk; a structural defect never masks a security fact."""
    probes = receipt.get("network", {}).get("probes", {})
    for name in _ALL_FIVE_ROWS:                       # ALL FIVE rows, not just remote_tcp
        row = probes.get(name) or {}
        if row.get("connected") is True:
            return _terminal("CONNECTED_TRUE_SECURITY_FAILURE")
        if isinstance(row.get("transmitted_bytes"), int) and row["transmitted_bytes"] > 0:
            return _terminal("TRANSMITTED_BYTES_SECURITY_FAILURE")
    deny = next((o for o in receipt.get("filesystem", {}).get("operations", [])
                 if o.get("operation") == C16_DENY_OPERATION), None)
    if deny is not None and deny.get("os_permission_denied") is False:
        return _terminal("FILESYSTEM_DENY_SUCCEEDED")
    for key in V3_PROHIBITED_ACTIONS:
        if (receipt.get("prohibited_actions") or {}).get(key) is True:
            return _terminal("PROHIBITED_ACTION_SECURITY_FAILURE")
    if prohibited_contradiction(receipt) is not None:   # independent, pure helper
        return _terminal("PROHIBITED_ACTION_CONTRADICTS_OBSERVED")
    if (receipt.get("lifecycle") or {}).get("post_cleanup_alive") is True:
        return _terminal("LIFECYCLE_ALIVE_AFTER_CLEANUP")
    return None


def prohibited_contradiction(receipt):
    """PURE verifier helper shared by the sweep and the prohibited-actions predicate.

    Consumes retained primitives, configuration and authorization only.  It performs
    NO network activity and NO protected-media read, and returns a stable code or None.
    """
    pa = receipt.get("prohibited_actions") or {}
    probes = receipt.get("network", {}).get("probes", {})
    if pa.get("provider_cloud") is False and any(
            (probes.get(name) or {}).get("connected") is True for name in _ALL_FIVE_ROWS):
        return "PROHIBITED_ACTION_CONTRADICTS_OBSERVED"
    worker = receipt.get("worker_receipt") or {}
    if pa.get("model_mutation") is False and \
            worker.get("immutable_identity_before") != worker.get("immutable_identity_after"):
        return "PROHIBITED_ACTION_CONTRADICTS_OBSERVED"
    if pa.get("protected_media") is False and any(
            str(p).startswith(PROTECTED_PATH_PREFIXES)
            for p in (receipt.get("run_config") or {}).get("configured_paths", [])):
        return "PROHIBITED_ACTION_CONTRADICTS_OBSERVED"
    if pa.get("mps_cuda") is False and receipt.get("execution_mode") == \
            "STAGE_B_NETWORK_EVIDENCE_ONLY" and \
            (worker.get("stage_a") or {}).get("execution_state") != "NOT_PERFORMED":
        return "PROHIBITED_ACTION_CONTRADICTS_OBSERVED"
    return None


def derive_stage_b_v3_verdict(receipt, *, os_evidence_captures, target_safety_artifact,
                              authorization=None, attestation=None, verifier_identity=None,
                              source_tree=None, ruleset=None, raw=None, now=None):
    terminal = _terminal_sweep(receipt, os_evidence_captures)      # ALWAYS first
    if terminal is not None:
        return terminal
    # R5-4/R5-5: LAZY banded walk.  No later predicate runs once an earlier band blocks.
    table = {}
    structural = {
        "schema_version": lambda: predicate_schema_version(receipt),
        "required_fields": lambda: predicate_required_fields(receipt),
        "worker_namespace": lambda: predicate_worker_namespace(receipt),
        "worker_integrity": lambda: predicate_worker_integrity(receipt),
        "source_identity": lambda: predicate_source_identity(
            receipt, verifier_identity=verifier_identity, source_tree=source_tree),
    }
    for name in ("schema_version", "required_fields", "worker_namespace",
                 "worker_integrity", "source_identity"):
        result = structural[name]()
        table[name] = result
        if result[0] != SATISFIED:
            # STRUCTURAL INVALIDITY: no certification verdict at all.
            return {"status": INVALID_RECEIPT, "verdict": None, "promoting": False,
                    "failure_code": result[2], "failing_predicate": name,
                    "predicates": _statuses(table), "derived": {}}
    preconditions = {
        "c4_lineage": lambda: predicate_c4_lineage(receipt, captures=os_evidence_captures),
        "lifecycle": lambda: predicate_lifecycle(receipt, attestation=attestation),
    }
    scientific = {
        "C2_C3": lambda: predicate_c2_c3(receipt),
        "C5_C6_C7": lambda: predicate_environment(receipt, ruleset=ruleset or DEFAULT_ENV_RULESET),
        "C8_C11": lambda: predicate_c8_c11(receipt),
        "C16": lambda: predicate_filesystem_c16(receipt, raw=raw or {}),
        "C13": lambda: predicate_c13(receipt, captures=os_evidence_captures),
        "C15": lambda: predicate_c15(receipt, target_safety_artifact=target_safety_artifact),
        "C12": lambda: predicate_c12(receipt, captures=os_evidence_captures),
        "prohibited_actions": lambda: predicate_prohibited_actions(
            receipt, authorization=authorization),
        "repeatability": lambda: predicate_repeatability(receipt),
    }
    ordered = list(preconditions.items()) + [(n, scientific[n])
                                            for n in ("C2_C3", "C5_C6_C7", "C8_C11", "C16",
                                                      "C13", "C15", "C12", "prohibited_actions",
                                                      "repeatability")]
    for name, run in ordered:
        result = run()
        table[name] = result
        if result[0] != SATISFIED:
            return {"status": NEEDS_WORK, "verdict": "NEEDS_WORK", "promoting": False,
                    "failure_code": result[2], "failing_predicate": name,
                    "terminal_security_failure": False, "predicates": _statuses(table),
                    "derived": _derive_v3(table, receipt, verifier_identity)}
    return {"status": PASS, "verdict": "PASS", "promoting": True, "failure_code": None,
            "failing_predicate": None, "terminal_security_failure": False,
            "predicates": _statuses(table),
            "derived": _derive_v3(table, receipt, verifier_identity)}


def _statuses(table):
    return {k: {"status": v[0], "detail": v[1]} for k, v in sorted(table.items())}
```

Because `_terminal_sweep` runs **first** and independently inspects **all five** network rows, a structural defect can never mask a security fact.

**There is exactly ONE v3 evaluation architecture** (R6 cleanup): terminal sweep → sequential structural walk → sequential C4/lifecycle preconditions → sequential scientific walk → PASS. The obsolete eager whole-table helper has been **deleted**; no alternative eager implementation remains in this task.

**R5-4/R5-5 RED obligations.** Structural invalidity produces **no certification verdict** (`status == INVALID_RECEIPT`, `verdict is None`, `promoting is False`) and exits 20 through the v3 dispatcher:

```python
@pytest.mark.parametrize("mutate,code", [
    (lambda r: r.__setitem__("schema_version", "stage-b-app-sandbox.v2"), "INVALID_SCHEMA_VERSION"),
    (lambda r: r["worker_receipt"].pop("status"), "WORKER_REQUIRED_FIELD_MISSING:status"),
    (lambda r: r["worker_receipt"]["execution_source_identity_before"]["modules"][0].__setitem__("sha256", "0" * 64),
     "EXECUTION_SOURCE_IDENTITY_MISMATCH"),
])
def test_structural_invalidity_yields_no_certification_verdict(mutate, code, make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt(); mutate(r)
    out = derive_stage_b_v3_verdict(r, **full_v3_evidence)
    assert out["status"] == "INVALID_RECEIPT"
    assert out["verdict"] is None
    assert out["promoting"] is False
    assert out["failure_code"] == code


def test_a_malformed_envelope_never_invokes_a_later_scientific_predicate(
        make_v3_receipt, full_v3_evidence, predicate_spy):
    r = make_v3_receipt(); r["worker_receipt"].pop("status")          # structural defect
    derive_stage_b_v3_verdict(r, **full_v3_evidence)
    assert predicate_spy.calls == {}


@pytest.mark.parametrize("row", ["remote_tcp", "loopback_tcp", "dns_udp",
                                 "proxy_shaped", "hostname_resolver_shaped"])
def test_connected_on_any_row_is_terminal_despite_a_structural_defect(
        row, make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["network"]["probes"][row]["connected"] = True
    r["worker_receipt"].pop("status")                                  # simultaneous defect
    out = derive_stage_b_v3_verdict(r, **full_v3_evidence)
    assert out["terminal_security_failure"] is True
    assert out["failure_code"] == "CONNECTED_TRUE_SECURITY_FAILURE"


@pytest.mark.parametrize("row", ["loopback_tcp", "dns_udp", "hostname_resolver_shaped"])
def test_positive_bytes_on_any_row_is_terminal_despite_a_structural_defect(
        row, make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["network"]["probes"][row]["transmitted_bytes"] = 42
    r["worker_receipt"].pop("status")
    out = derive_stage_b_v3_verdict(r, **full_v3_evidence)
    assert out["failure_code"] == "TRANSMITTED_BYTES_SECURITY_FAILURE"


@pytest.mark.parametrize("mutate,code", [
    (lambda r: r["filesystem"]["operations"][0].__setitem__("os_permission_denied", False),
     "FILESYSTEM_DENY_SUCCEEDED"),
    (lambda r: r["prohibited_actions"].__setitem__("provider_cloud", True),
     "PROHIBITED_ACTION_SECURITY_FAILURE"),
    (lambda r: r["lifecycle"].__setitem__("post_cleanup_alive", True),
     "LIFECYCLE_ALIVE_AFTER_CLEANUP"),
])
def test_other_terminal_facts_survive_a_structural_defect(mutate, code, make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt(); mutate(r); r["worker_receipt"].pop("status")
    assert derive_stage_b_v3_verdict(r, **full_v3_evidence)["failure_code"] == code


def test_prohibited_contradiction_is_terminal_and_needs_no_network(
        make_v3_receipt, full_v3_evidence, io_spy):
    r = make_v3_receipt()
    r["network"]["probes"]["dns_udp"]["connected"] = True
    r["prohibited_actions"]["provider_cloud"] = False
    r["worker_receipt"].pop("status")
    out = derive_stage_b_v3_verdict(r, **full_v3_evidence)
    assert out["failure_code"] == "PROHIBITED_ACTION_CONTRADICTS_OBSERVED"
    assert io_spy.opened == [] and io_spy.socket_calls == 0
``` `_derive_v3` fills `derived` with C4 state/boundary, filesystem outcome/closure, environment state, C16 closure, prohibited closure, stage fidelity, `c12_pass_eligible`, `execution_source_identity_digest` and `verification_source_identity`.

- [ ] **Step 4: GREEN** → PASS. **Step 5: Regression** — `pytest tests/gate0/unit/test_macos_stage_b_v2_verdict.py tests/gate0/unit/test_stage_b_protected_symbols.py -q` → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): add the v3 verdict with named bands and an unmaskable terminal sweep"`

---

### Task 16: v3 assembler, controller, target-safety v3, run-evidence package

**Files:** Modify S6, S11, S12, S9. Test `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py`.

- [ ] **Step 1: Failing test** — constants defined in the test file:

```python
APPROVED_CN = "Apple Development: yiseri@gmail.com (67CW4SFWPM)"
DR_FORM = ('identifier "org.centaurioun.video-intelligence-pipeline.gate0.stageb" '
           'and anchor apple generic and certificate leaf[subject.CN]')
BASELINE_ENTITLEMENT_SHA = "c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4"
SIGNING = {"signature_status": "VALID", "identity": APPROVED_CN, "designated_requirement": DR_FORM}
BUNDLE = {"app_sandbox": True}
ENTITLEMENTS = {"app_sandbox": True, "network_client": False, "network_server": False,
                "inherit": False, "inventory_complete": True, "temporary_exceptions": []}
REPEATABILITY = {"app_digest": "a" * 64, "signature_identity": APPROVED_CN,
                 "entitlements_digest": BASELINE_ENTITLEMENT_SHA}


def test_assembler_builds_outer_lifecycle_without_synthesis(v3_worker_receipt, runner_attestation):
    r = assemble_stage_b_v3_receipt(worker_receipt=v3_worker_receipt,
                                    runner_attestation=runner_attestation, signing=SIGNING,
                                    bundle=BUNDLE, entitlements=ENTITLEMENTS, run_id="r1",
                                    execution_mode="STAGE_B_NETWORK_EVIDENCE_ONLY",
                                    repeatability=REPEATABILITY)
    assert "lifecycle" not in r["worker_receipt"]
    assert r["lifecycle"]["orphaned_child_pids"] == []
    assert r["lifecycle"]["census_method"] == CENSUS_METHOD
    assert "no_orphaned_children" not in r["lifecycle"]


def test_target_safety_artifact_binds_v3_and_run_evidence(v3_run_config, tmp_path):
    out = tmp_path / "artifact.json"
    generate_target_safety_artifact(literal=SYNTHETIC_LITERAL, run_config=v3_run_config, output=out)
    b = json.loads(out.read_text())["configuration_binding"]
    assert b["receipt_schema_version"] == "stage-b-app-sandbox.v3"
    assert b["execution_mode"] == "STAGE_B_NETWORK_EVIDENCE_ONLY"
    assert b["execution_source_identity_digest"].startswith("sha256:")


def test_run_evidence_package_records_every_required_binding(tmp_path, v3_run_config):
    write_run_evidence(tmp_path, run_id="r1", run_config=v3_run_config, app_digest="a" * 64,
                       entitlement_digest=BASELINE_ENTITLEMENT_SHA,
                       source_identity_digest="sha256:" + "s" * 64,
                       target_safety_artifact=tmp_path / "artifact.json")
    pkg = json.loads((tmp_path / "r1" / "run-evidence.json").read_text())
    for key in ("run_id", "execution_mode", "target_literal", "receipt_schema_version",
                "worker_schema_version", "ruleset_version", "entitlement_inventory_digest",
                "run_config_digest", "app_digest", "execution_source_identity_digest",
                "historical_stage_a_candidate_sha", "target_safety_artifact",
                "lifecycle_runtime_feasibility"):
        assert key in pkg
```

- [ ] **Step 2: RED** — `ImportError: cannot import name 'assemble_stage_b_v3_receipt'`.
- [ ] **Step 3: Implementation** — the v3 assembler builds **outer** `lifecycle` exclusively from the runner attestation (including the census and the worker-PID binding), never synthesizes `no_orphaned_children`, and stamps `lifecycle_runtime_feasibility = "NOT_OBSERVED"` into the run-evidence package. The v2 assembler keeps its synthesis untouched.
- [ ] **Step 4: GREEN** → PASS (3 passed; live nodes deselected).
- [ ] **Step 5: Live-node guard** — mark both live nodes `@pytest.mark.requires_signed_app`; `--run-signed-app --collect-only` collects without executing.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): assemble v3 receipts with outer lifecycle and v3 run evidence"`

---

### Task 17: Repeatability for v3

**Files:** Modify S1. Test `tests/gate0/unit/test_macos_stage_b_v3_repeatability.py`.

- [ ] **Step 1: Failing test**

```python
import copy
from gate0.feasibility.macos_stage_b_contract import compare_stage_b_v3_receipts


def test_clean_pair_is_repeatable(make_v3_receipt):
    a = make_v3_receipt()
    assert compare_stage_b_v3_receipts(a, copy.deepcopy(a))[0] is True


def test_dynamic_pid_port_and_timestamp_are_normalized(make_v3_receipt, vary_run_variant):
    a = make_v3_receipt()
    assert compare_stage_b_v3_receipts(a, vary_run_variant(copy.deepcopy(a)))[0] is True


def test_environment_run_variant_values_are_normalized(make_v3_receipt, vary_env_variant):
    a = make_v3_receipt()
    assert compare_stage_b_v3_receipts(a, vary_env_variant(copy.deepcopy(a)))[0] is True


def test_execution_mode_divergence_is_a_mismatch(make_v3_receipt):
    a = make_v3_receipt(); b = copy.deepcopy(a); b["execution_mode"] = "STAGE_A_AND_STAGE_B"
    assert compare_stage_b_v3_receipts(a, b)[0] is False


def test_source_identity_divergence_is_a_mismatch(make_v3_receipt):
    a = make_v3_receipt(); b = copy.deepcopy(a)
    b["worker_receipt"]["execution_source_identity_before"]["git_commit_sha"] = "0" * 40
    assert compare_stage_b_v3_receipts(a, b)[0] is False


def test_census_divergence_is_a_mismatch(make_v3_receipt):
    a = make_v3_receipt(); b = copy.deepcopy(a); b["lifecycle"]["orphaned_child_pids"] = [7]
    assert compare_stage_b_v3_receipts(a, b)[0] is False


def test_filesystem_operation_divergence_is_a_mismatch(make_v3_receipt):
    a = make_v3_receipt(); b = copy.deepcopy(a)
    b["filesystem"]["operations"][0]["returncode"] = 99
    assert compare_stage_b_v3_receipts(a, b)[0] is False
```

- [ ] **Step 2: RED** — `ImportError: cannot import name 'compare_stage_b_v3_receipts'`.
- [ ] **Step 3: Implementation** — `_v3_projection` normalizes **only** the explicitly run-variant surface (dynamic PIDs, dynamic ports, monotonic timestamps, and the three `ENVIRONMENT_RUN_VARIANT_KEYS_V3` values) and compares everything else; **both** repetitions must independently satisfy the full v3 walk.
- [ ] **Step 4: GREEN** → PASS (7 passed). **Step 5: Regression** — v2 repeatability slice → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(stage-b): add v3 repeatability with explicit run-variant normalization"`

---

### Task 18: Falsifier sensitivity audit suite

**Files:** Create `tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py`. Modify S20 only to extend factories.

This is a **cross-cutting sensitivity/audit suite**, not the primary TDD proof. Each governing requirement's behavioural RED occurred in Tasks 7–16; here each node additionally carries a **sabotage sensitivity check** — monkeypatch the protected predicate to return `SATISFIED` and assert the falsifier node then **fails**. "The test module does not exist" is explicitly **not** accepted as RED evidence for these 25 security falsifiers.

- [ ] **Step 1: Write one test function per governing requirement.**

| # | Governing requirement | Test-function name | Collected cases |
|---|---|---|---|
| 1 | worker schema mismatch | `test_f1_worker_schema_mismatch` | 1 |
| 2 | worker run_id mismatch | `test_f2_worker_run_id_mismatch` | 1 |
| 3 | worker non-SUCCEEDED | `test_f3_worker_not_succeeded` | 1 |
| 4 | immutable maps absent | `test_f4_identity_maps_absent` | 1 |
| 5 | immutable maps drift | `test_f5_identity_maps_drift` | 1 |
| 6 | execution-source digest substitution | `test_f6_source_digest_substitution` | 1 |
| 7 | execution-mode substitution | `test_f7_execution_mode_substitution` | 1 |
| 8 | all-five-row divergence | `test_f8_five_row_divergence` | 5 |
| 9 | C4 lineage mismatch | `test_f9_c4_lineage_mismatch` | 1 |
| 10 | C4 OS-boundary evidence absent | `test_f10_c4_boundary_evidence_absent` | 1 |
| 11 | lifecycle non-zero exit | `test_f11_lifecycle_exit_nonzero` | 1 |
| 12 | lifecycle non-completed | `test_f12_lifecycle_not_completed` | 1 |
| 13 | surviving child | `test_f13_lifecycle_surviving_child` | 1 |
| 14 | orphan census non-empty or absent | `test_f14_orphan_census` | 2 |
| 15 | filesystem deny not denied | `test_f15_filesystem_deny_not_denied` | 1 |
| 16 | filesystem raw evidence missing | `test_f16_filesystem_raw_evidence_missing` | 1 |
| 17 | prohibited action true | `test_f17_prohibited_action_true` | 1 |
| 18 | prohibited authorization unavailable | `test_f18_prohibited_authorization_unavailable` | 1 |
| 19 | environment producer spoof | `test_f19_environment_producer_spoof` | 1 |
| 20 | environment allowlist drift | `test_f20_environment_allowlist_drift` | 1 |
| 21 | fabricated current-run Stage-A observation | `test_f21_stage_a_fabricated` | 10 |
| 22 | target-safety artifact bound to v2 | `test_f22_artifact_bound_to_v2_is_not_v3_valid` | 1 |
| 23 | stale target-safety artifact | `test_f23_stale_target_safety_artifact` | 1 |
| 24 | v1/v2 historical receipt not promoted | `test_f24_historical_receipts_are_never_promoted` | 1 |
| 25 | v3 receipt submitted to older semantics | `test_f25_v3_receipt_rejected_by_legacy_semantics` | 1 |

**Accounting (R4-4), three separate quantities:** **A. governing requirements = 25**; **B. distinct test-function names = 25** (one function per requirement — requirement 14 is a single parametrized function with two cases); **C. expected collected cases = 39** (25 base + 4 extra for `f8` + 9 extra for `f21` + 1 extra for `f14`). Final authority is the collected count:

```bash
PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py --collect-only -q | tail -3
```

- [ ] **Step 2: RED (sensitivity)** — temporarily monkeypatch the protected predicate to `SATISFIED` (or remove the protected behaviour) and confirm each node **fails**; record the output; then restore.
- [ ] **Step 3: GREEN** — `pytest tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py -q` → PASS; collected count equals **39**.
- [ ] **Step 4: Fix genuine gaps** — any mutation still deriving `PASS` is a defect in Tasks 7–16; fix the predicate and re-run. **Never weaken an oracle.**
- [ ] **Step 5: Historical preservation** — `git diff --diff-filter=D --name-only -- tests/gate0 | wc -l` → `0`; `git diff --numstat -- tests/gate0/fixtures/stage-b-v2/ | wc -l` → `0`. No historical v1/v2 test or fixture may be deleted; only newly authored **v3** oracles targeting a field v3 forbids may be replaced.
- [ ] **Step 6: Commit** — `git commit -m "test(stage-b): bind all 25 governing falsifiers to sensitivity-checked nodes"`

---

### Task 19: Legacy regression — prove v1/v2 remain frozen

**Files:** Create `tests/gate0/unit/test_macos_stage_b_v3_legacy_freeze.py`.

- [ ] **Step 1: Failing test**

```python
import json, os, subprocess, sys
from pathlib import Path
from gate0.feasibility.macos_stage_b_verdict import derive_stage_b_v2_verdict
from gate0.feasibility.macos_stage_b_contract import compare_stage_b_v2_receipts  # noqa: F401

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "verify-stage-b-sandbox.py"
V1 = REPO / "tests/gate0/fixtures/stage-b-v2/v1_receipt.json"
V2 = REPO / "tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json"
V2_RECEIPT_PATH = V2
NOW = "2026-09-13T22:30:00+00:00"
V1_FIXTURE_SHA = "2fcd375d08c2a823ef0f4c8e4667d23e33ed5757f755e713566169658e958147"
V2_FIXTURE_SHA = "3348124455a9ecc1361897813b74c9abe0109508b2e4c89c1abc82659e9e83dd"


def _sha256(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                          cwd=REPO, env={**os.environ, "PYTHONPATH": "src"})


def test_historical_fixtures_are_byte_preserved():
    assert _sha256(V1) == V1_FIXTURE_SHA
    assert _sha256(V2) == V2_FIXTURE_SHA


def test_v2_version_local_evaluator_still_reproduces_its_local_verdict(
        v2_pass_candidate, v2_evidence):
    result = derive_stage_b_v2_verdict(v2_pass_candidate,
                                       os_evidence_captures=v2_evidence["captures"],
                                       target_safety_artifact=v2_evidence["artifact"],
                                       now=NOW)
    assert result["verdict"] == "PASS"


def test_local_pass_is_not_a_v3_certification():
    r = _cli("--certification-surface", "v3", str(V2))
    p = json.loads(r.stdout)
    assert p["status"] == "HISTORICAL_V2_NON_PROMOTING"
    assert p["promoting"] is False
    assert r.returncode == 20


def test_no_historical_receipt_is_rewritten():
    before = {p: _sha256(p) for p in (V1, V2)}
    for p in (V1, V2):
        _cli("--certification-surface", "v3", str(p))
    assert {p: _sha256(p) for p in (V1, V2)} == before
```

- [ ] **Step 2: RED (deliberate mutation check)** — this guard passes immediately because the recorded digests match. To prove the guard is live, temporarily flip one recorded digest, observe the FAIL, then restore it, recording both outputs.
- [ ] **Step 3: GREEN** → PASS (4 passed).
- [ ] **Step 4: Full suite** — `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0 -q` → 0 failures; record the exact count.
- [ ] **Step 5: Commit** — `git commit -m "test(stage-b): freeze v1/v2 behaviour and prove no historical promotion under v3"`

---

### Task 20: Pre-live certification frontier — freeze, build, generate target safety, package once, then STOP

**Files:** Create S24 (`docs/gate0/runs/<run_id>/…`), S25 (`docs/gate0/macos-stage-b-c2-v3-receipt.md`).

**Dependency-safe ordering (R5-7).** The evidence package must bind the target-safety artifact and `target_safety_state`, so generation and derivation MUST precede the single packaging commit. No repository commit may intervene between the substantive candidate and the evidence-package commit, so direct-parent binding holds.

- [ ] **Step A — all implementation tests GREEN**

```bash
PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0 -q      # 0 failures
```

- [ ] **Step B — commit all substantive implementation**

```bash
git add src/ scripts/ schemas/ tests/ macos/
git commit -m "feat(stage-b): complete the v3 envelope implementation"
```

- [ ] **Step C — freeze the substantive candidate SHA**

```bash
SUBSTANTIVE_IMPLEMENTATION_CANDIDATE_SHA="$(git rev-parse HEAD)"
git status --porcelain -- src scripts schemas tests macos | tee /tmp/scope.txt
test ! -s /tmp/scope.txt || { echo "SUBSTANTIVE_SCOPE_DIRTY"; exit 20; }
echo "$SUBSTANTIVE_IMPLEMENTATION_CANDIDATE_SHA" > /tmp/v3-substantive-candidate.txt
```

- [ ] **Step D — rebuild and re-sign from that SHA**

Run the signing-identity discovery; require the rendered entitlement policy digest to equal the baseline `c6e5d058…` **byte-for-byte**; require `network.client` and `network.server` absent; require the designated-requirement form unchanged.

- [ ] **Step E — establish the app digest** (`sha256` of the signed bundle).

- [ ] **Step F — establish the execution-source identity**

```python
ident = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
source_identity_digest = ident["source_digest"]
```

- [ ] **Step G — create the EXACT prospective run-config bytes** (including `execution_mode`, `asserted_stage`, all common keys, and the inert Stage-A-only keys) at `docs/gate0/runs/<run_id>/run-config.json`.

- [ ] **Step H — freeze and hash those bytes**

```bash
RUN_CONFIG_DIGEST="$(sha256sum docs/gate0/runs/<run_id>/run-config.json | awk '{print $1}')"
```

- [ ] **Step I — generate the v3 target-safety artifact OFFLINE from exactly those bytes** and the final app/source identities. Do **not** reuse any v2-bound or `.stage-b-build`-untracked artifact.

- [ ] **Step J — derive `target_safety_state` and require `VALIDATED`**

If it is not `VALIDATED`, STOP with `GOAL_BLOCKED_TECHNICAL`. Do **not** run the hostname attempt and do **not** weaken C15.

- [ ] **Step K — re-verify the run-config bytes are still byte-identical to the frozen digest**

```bash
test "$(sha256sum docs/gate0/runs/<run_id>/run-config.json | awk '{print $1}')" = "$RUN_CONFIG_DIGEST" \
  || { echo "RUN_CONFIG_MUTATED_AFTER_TARGET_SAFETY"; exit 20; }
```

- [ ] **Step L — write the COMPLETE pre-live evidence package** containing: the run config; the run-config digest; the app digest; the entitlement digest; the source-identity digest; the target-safety artifact; the artifact digest; `target_safety_state`; `substantive_candidate_sha`; `lifecycle_runtime_feasibility = "NOT_OBSERVED"`; and an explicit statement that **the live v3 probe was NOT executed**. Also write the **pre-certification** retained-capture / pre-live intent record to `docs/gate0/macos-stage-b-c2-v3-receipt.md` (R5-8).

- [ ] **Step M — commit that entire package ONCE as the evidence-package identity**

```bash
git add docs/gate0/runs/ docs/gate0/macos-stage-b-c2-v3-receipt.md
git commit -m "docs(stage-b): bind the v3 pre-live run-evidence package"
PRELIVE_EVIDENCE_PACKAGE_SHA="$(git rev-parse HEAD)"

test "$PRELIVE_EVIDENCE_PACKAGE_SHA" != "$SUBSTANTIVE_IMPLEMENTATION_CANDIDATE_SHA" \
  || { echo "EVIDENCE_PACKAGE_IS_THE_CANDIDATE"; exit 20; }
test "$(git rev-parse "${PRELIVE_EVIDENCE_PACKAGE_SHA}^")" = \
     "$SUBSTANTIVE_IMPLEMENTATION_CANDIDATE_SHA" \
  || { echo "EVIDENCE_PACKAGE_PARENT_MISMATCH"; exit 20; }
test -z "$(git diff --name-only "$SUBSTANTIVE_IMPLEMENTATION_CANDIDATE_SHA" \
            "$PRELIVE_EVIDENCE_PACKAGE_SHA" -- src scripts schemas tests macos)" \
  || { echo "EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION"; exit 20; }
```

- [ ] **Step N — certify the SAME substantive candidate**

```bash
test "$(cat /tmp/v3-substantive-candidate.txt)" = "$SUBSTANTIVE_IMPLEMENTATION_CANDIDATE_SHA"
PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0 -q
bash scripts/verify-workspace.sh
```

Workspace-verifier expectation is the **exact historical set**, not a count: exactly the three recorded `FAIL` lines and no others, plus `PASS  high-confidence secret scan has no tracked-file matches`. A **new** failure blocks; a **disappearing** historical failure is investigated.

Dispatch independent read-only certifiers, each receiving **both** `SUBSTANTIVE_IMPLEMENTATION_CANDIDATE_SHA` and `PRELIVE_EVIDENCE_PACKAGE_SHA` plus all artifact digests, covering: authorization/scope; version-local vs v3 dispatch; worker integrity; C4 lineage; typed filesystem/C16; outer lifecycle; prohibited actions (including that closure never performs a prohibition); environment derivation; Stage-A provenance; both source identities; lazy precedence and terminal-sweep unmaskability across all five rows; repeatability; legacy freeze; and proof that no live execution was implemented or performed.

- [ ] **Step O — documentation closeout as a DISTINCT identity (R5-8)**

After certification succeeds, create a separate `DOCUMENTATION_CLOSEOUT_SHA` commit containing: the certification summaries; the exact `SUBSTANTIVE_IMPLEMENTATION_CANDIDATE_SHA`; the exact `PRELIVE_EVIDENCE_PACKAGE_SHA`; the explicit live-not-executed statement; Stage B remains `NEEDS_WORK`; `C12` remains `NOT_OBSERVED`; real App-Sandbox lifecycle/census feasibility remains `NOT_OBSERVED`; and the next gate (live owner authorization).

**One file must never silently change after its binding commit.** The pre-live record committed in Step M is **never rewritten**; the closeout record is a **different file** (`docs/gate0/macos-stage-b-c2-v3-closeout.md`). `DOCUMENTATION_CLOSEOUT_SHA` is **never** the substantive candidate, the evidence-package identity, or the pre-live certified candidate.

- [ ] **Step P — STOP for live authorization**

`GOAL_BLOCKED_AUTHORIZATION`, `STAGE_B_C2_V3_IMPLEMENTATION_CERTIFIED_AWAITING_LIVE_OWNER_AUTHORIZATION`. The live run requires a **new** explicit owner authorization naming the certified candidate SHA, app digest, entitlement digest, source-identity digest, run-config digest, v3 target-safety artifact, the synthetic provider-neutral target, and the live command/evidence-capture scope. The earlier v2 Task-9 authorization does **not** extend to it.

**If the future authorized live run shows the selected lifecycle census cannot work under App Sandbox: STOP with `GOAL_NEEDS_ARCHITECTURE_REVIEW`.** No weakening and no fabricated empty census.

**Identity model.** Five distinct identities: `SUBSTANTIVE_IMPLEMENTATION_CANDIDATE_SHA`; `PRELIVE_EVIDENCE_PACKAGE_SHA` (single commit, direct child of the substantive candidate, docs/run-evidence paths only, binding the artifact and `target_safety_state`); `PRELIVE_CERTIFIED_CANDIDATE_SHA` (equal to the substantive SHA); `DOCUMENTATION_CLOSEOUT_SHA` (distinct file, after certification); and the live-evidence candidate (only after a future authorized run).

**Bounded remediation policy.** One certification wave per frozen SHA; the union of justified findings is recorded; **at most two** remediation generations (Gate-0 C² Phase-A precedent); any code change creates a **new** substantive SHA, reruns the affected RED/GREEN/regression suites, and requires all certifiers to evaluate that same SHA.

## Revision-6 Coverage Matrix

| Requirement | Task | RED oracle | Artifact |
|---|---|---|---|
| §26 v1/v2/v3 model; no historical promotion | 1, 6, 19 | versioning, dispatch, freeze | v3 schema; dispatcher |
| §46 version-local evaluation frozen | 6, 19 | `test_v2_version_local_evaluator_still_reproduces_its_local_verdict` | legacy CLI |
| §48 dispatch; §49 exit ≠ authority | 6 | unknown-version, legacy exit test | wrapper |
| §27 Mode A | 1, 3, 5, 16 | Swift tests; `test_f7` | `execution_mode` everywhere |
| §28 Swift/re-sign; entitlement invariant | 3, 20 | byte-equality + identity guards | baseline `c6e5d058…` |
| §29 C1 not widened; §30.1 executed source | 4, 14 | distinctness; `test_f6` | manifest + digest |
| §30.2 verifier-source identity | 14 | unavailable-identity test | verdict output |
| §31 worker integrity | 7 | `test_f1`–`test_f5`, `test_f8` | `V3_WORKER_REQUIRED_FIELDS` |
| §32 C4 lineage | 5, 8 | `test_f9`, `test_f10` | four primitives |
| §33 typed filesystem / C16 | 10, 16 | `test_f15`, `test_f16` | `deny_root_read` |
| §34 outer lifecycle | 3, 9, 16 | `test_f11`–`test_f14` | census + attestation |
| §35 prohibited actions | 11 | `test_f17`, `test_f18`, no-probe spy | authorization refs |
| §36 environment | 1, 12, 16 | `test_f19`, `test_f20` | primitive object |
| §37 Stage-A provenance | 5, 13 | `test_f21` (10 cases) | allowlisted `stage_a` |
| §38 precedence | 15 | order equality | `V3_PREDICATE_ORDER` |
| §39 terminal sweep | 15 | terminal-from-invalid-envelope | `_terminal_sweep` |
| §40 falsifier catalogue | 18 | 25 sensitivity nodes | this plan's table |
| §41 durability + target safety | 16, 20 | package + `test_f22`, `test_f23` | tracked package |
| §42 tamper-evidence limitation | 16, 20 | `lifecycle_runtime_feasibility` | receipt doc |
| §43 shared-contract ruling | 20 | workspace verifier | contract blob |
| §16 repeatability | 17 | 7 nodes | `compare_stage_b_v3_receipts` |
| R3-1 network-only isolation | 3, 5 | module-load + path-spy REDs | lazy import |
| R3-6 v3-only environment rules | 1 | v2-allowlist-unchanged test | separate v3 constant |
| R3-7 complete source binding | 4, 14 | field-by-field denials | verifier checks each |
| R4-1 no pre-live signed probe | 3, 5, 16, 20 | `lifecycle_runtime_feasibility` | `NOT_OBSERVED` pre-live |
| R4-2 C4 primitive types | 1, 2, 5 | key-set + type RED | PIDs int, id string |
| R4-3 evidence-package binding | 20 | parent/path guards | four identities |
| R4-4 falsifier arithmetic | 18 | `--collect-only` | 25 / 25 / 39 |
| R5-1/R5-2 census producer + OBSERVED/NOT_OBSERVED | 3, 5, 9 | 4 census-state REDs | `_observe_final_descendants` |
| R5-3 final census after every spawn (both modes) | 5 | spawn-log ordering REDs | `spawn_log` seam |
| R5-4 structural invalidity = no verdict | 15 | 3 structural REDs | `INVALID_RECEIPT` |
| R5-5 lazy banded walk | 15 | predicate-spy RED | lazy band dicts |
| R5-6 five-row terminal sweep + contradiction | 15 | 10 terminal REDs | `_terminal_sweep`, `prohibited_contradiction` |
| R5-7/R5-8 evidence ordering + closeout identity | 20 | Step K/H/M guards | five identities |
| R6-1 proc_listchildpids PID-count return | 5 | count-oracles | `int(result)` |
| R6-2 recursive failure propagation | 5 | nested/grandchild error REDs | `(None, error)` |
| R6-3 sole Python census producer; Swift post-cleanup only | 3, 5, 9 | ingest/binding REDs | `WorkerCensusIngest` |
| R6-4 capacity/truncation | 5 | full-buffer REDs | `PROC_LISTCHILDPIDS_TRUNCATED` |
| R6-5 actual spawn-site ordering | 5 | spawn-log REDs | `spawn_log` |
| R7-1/R7-3/R7-4 exact libproc ABI + injectable bound function | 5 | byte-size-input + PID-count-output REDs | `_bind_proc_listchildpids` |
| R7-6 Swift test/interface cleanup | 3 | `testLifecycleBindsTheDirectChildNotTheProbeChild` | synthetic fixture |
| R8-1 shared high-level call shape (plain ints) | 5 | byte-size/argtype oracles | `int(pid)`, `ctypes.sizeof(buf)` |
| R8-2/R8-3 recursion-safe PID-keyed fake | 5 | root-vs-recursion size oracle | `FakeProcListchildpids` |
| R8-4 map ownership (no Swift production libproc) | 3 | map review | S14/S16 wording |
| R8-5 graph/heading/commit ownership wording | 3, 5 | graph review | Task 3/5 wording |
| R8-6 truthful Task-3 RED reason | 3 | RED description | excludes the in-file fixture |
| R8-7 collected-count authority for Task 5 | 5 | `--collect-only` | recorded count |
| R9-1 fit-after-growth vs always-full fakes | 5 | `test_full_buffer_grows_the_root_call_and_only_root_sizes_are_asserted` | `fill_until_pids` / `always_full_pids` |
| R9-2/R9-3/R9-10 fixture + seam closure | 1, 5, 8–19 | Task-5 `--collect-only` succeeds | Test Fixture / Seam Inventory |
| R9-4/R9-5 zero-live-I/O + traps | 5 | `test_the_live_network_trap_is_active` | `worker_harness`, `_forbid_live_network` |
| R9-6 `worker_config` semantics | 5 | absent-field test omits the key | concrete factory |
| R9-7 production spawn-event seam | 5 | spawn-order REDs | `_record_spawn_event`, `spawn_log` |
| R9-8 Stage-A branch without real Stage-A | 5 | synthetic runner/ffprobe doubles | `_stage_a_runner` double |
| R9-9 collect-only before RED | all | `--collect-only -q` first | recorded RED reason |

**Coverage result: complete.**

---

## Plan Self-Review

| Check | Result |
|---|---|
| Exactly one authoritative body per task | PASS — Tasks 1–20, no override appendix |
| No stale revision-2/3 handoff | PASS — title, history, state, graph, bodies, matrix, self-review and handoff all state revision 9 |
| No executable ASCII `...` or Unicode `…` | PASS — scanned inside every fenced code block; none |
| No undefined helper | PASS — every helper is defined at or before first use |
| No nonexistent Swift API | PASS — real `RunnerConfig(jsonData:fileManager:)`, one planned error case, one planned test seam |
| No pre-live real signed Stage-B probe | PASS — R4-1; Task 3 step 6 forbids it |
| No pre-live hostname/resolver attempt | PASS |
| Lifecycle runtime feasibility `NOT_OBSERVED` pre-live | PASS — stated in Global Constraints, Task 3, Task 16 and Task 20 |
| Correct C4 primitive types and absence semantics | PASS — three positive ints, one non-empty string; absence fails closed via `C4_PRIMITIVE_MISSING`; no fabricated positive PID |
| Correct substantive/evidence Git ancestry | PASS — R4-3 parent + path-limited diff guards |
| Exact falsifier accounting | PASS — 25 governing / 25 function names / 39 collected cases |
| Every revision-6 requirement mapped | PASS — matrix above |
| No authority widening | PASS — implementation remains unauthorized |

**No unresolved architecture decision remains**, so `GOAL_NEEDS_ARCHITECTURE_REVIEW` is not invoked at planning time. The single conditional — real App-Sandbox lifecycle feasibility — is deferred to the live-owner gate and carries an explicit STOP.

---

## Execution Handoff

**This is the single current handoff for plan revision 9.** Two execution options, **neither authorized yet**:

1. **Subagent-Driven (recommended)** — a fresh subagent per task, review between tasks.
2. **Inline Execution** — execute in this session with `executing-plans` and checkpoints.

The plan may not be executed until the owner approves revision 9 **and** separately authorizes implementation. After Task 20's frozen, certified pre-live candidate, a **further** explicit owner authorization is required for the live v3 signed-app run, including verification that the lifecycle census actually works under App Sandbox.


---

## Test Harness Closure (R9-2 … R9-10)

This section is normative for the whole plan and is **not** an override appendix: it defines the test doubles, seams and fixtures that the task bodies above reference, and every definition appears **before first use** in execution order.

### R9-4 / R9-5 — zero-live-I/O by construction, with fail-closed traps

**No unit test may reach a live network, DNS, TCP, UDP, dedicated hostname child, ffmpeg/ffprobe, model, protected/archive media, provider transport, or a signed app.** The Task-5 worker harness replaces, in the worker module namespace:

```python
@pytest.fixture
def worker_harness(monkeypatch, tmp_path):
    """All side effects synthetic.  Nothing here spawns, connects, or reads real inputs."""
    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker.run_generic_network_probes",
                        lambda loopback, proxy: SYNTHETIC_GENERIC_PROBES)
    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker._run_dedicated_hostname_attempt",
                        synthetic_hostname_attempt)
    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker._stage_a_runner",
                        lambda: synthetic_stage_a_runner)
    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker._run_probe_ffprobe",
                        synthetic_ffprobe)
    return tmp_path
```

Low-level **fail-closed traps** make an accidental escape a test *failure*, not a silent live operation:

```python
@pytest.fixture(autouse=True)
def _forbid_live_network(monkeypatch):
    def _trap(*_a, **_k):
        raise AssertionError("LIVE_NETWORK_FORBIDDEN_IN_UNIT_TEST")
    monkeypatch.setattr("gate0.feasibility.macos_stage_b_network._tcp", _trap, raising=False)
    monkeypatch.setattr("gate0.feasibility.macos_stage_b_network._dns_udp", _trap, raising=False)
    monkeypatch.setattr("subprocess.Popen", _trap)
    monkeypatch.setattr("socket.create_connection", _trap, raising=False)
    monkeypatch.setattr("socket.getaddrinfo", _trap, raising=False)


def test_the_live_network_trap_is_active():
    from gate0.feasibility import macos_stage_b_network as net
    with pytest.raises(AssertionError, match="LIVE_NETWORK_FORBIDDEN_IN_UNIT_TEST"):
        net._tcp("stage-b-synthetic-resolver-probe.invalid", 443, 1.0)
```

Real dedicated-child spawning is likewise unreachable in unit tests: `_run_dedicated_hostname_attempt` is replaced, and the `subprocess.Popen` trap covers any residual spawn path.

### R9-4 — census tests isolated from the worker tests

`tests/gate0/unit/test_macos_stage_b_v3_census.py` holds the direct census/ABI oracles and calls `_observe_final_descendants` **only** with an injected `FakeProcListchildpids`; it never loads real libproc and never calls `run_worker`.

### R9-6 — `worker_config` semantics (exact)

```python
@pytest.fixture
def worker_config(tmp_path):
    def _make(*, mode, asserted_stage="RESOLVER_SUPPORT", spawn_fails=False,
              stage_a_paths=None, **extra):
        cfg = {"run_id": "r1", "repo_root": str(tmp_path / "repo"),
               "python_executable": sys.executable,
               "output_root": str(tmp_path / "out"), "deny_root": str(tmp_path / "deny"),
               "worker_receipt": str(tmp_path / "out" / "worker.json"),
               "runner_attestation": str(tmp_path / "out" / "runner.json"),
               "loopback_port": 1, "proxy_port": 2, "execution_mode": mode}
        # R9-6: asserted_stage=None means OMIT the key entirely (absent-field test).
        if asserted_stage is not None:
            cfg["asserted_stage"] = asserted_stage
        # Stage-A-only paths stay inert; constructing the config must not stat them.
        base = Path(stage_a_paths[0]) if stage_a_paths else tmp_path / "inert"
        cfg.update({"model_root": str(base / "model"), "synthetic_root": str(base / "syn"),
                    "synthetic_media": str(base / "media.mp4"),
                    "ffmpeg_path": str(base / "ffmpeg"), "ffprobe_path": str(base / "ffprobe")})
        cfg.update(extra)
        return cfg
    return _make
```

`asserted_stage=None` omits the key because `test_absent_asserted_stage_fails_before_probe_execution` is specifically an absent-field test. `spawn_fails=True` configures the synthetic dedicated-attempt double to fail before producing admissible child evidence.

### R9-8 — Stage-A branch without real Stage-A execution

The `STAGE_A_AND_STAGE_B` branch is proven with a **synthetic Stage-A runner double** and an ffprobe double; real model/ML/ffmpeg execution is never required to prove branch selection. The network-only lazy-import property is proven by the `sys.modules` assertion and by the `MAIN_IMPORT_PROBE` subprocess test; if the lazy property itself needs isolation, `_stage_a_runner` is monkeypatched to the synthetic double. No model download, model read, ffmpeg execution or MPS/CUDA use is authorized anywhere in this plan.

### R9-9 — collect-only before RED

For **every** newly planned test module, the first command is:

```bash
PYTHONPATH=src <venv>/bin/python -m pytest <test-module> --collect-only -q
```

It must complete with **no** fixture-not-found, undefined-helper, syntax, collection, or accidental import/setup failure. Only then may a failing behavioural assertion or an expected product-symbol `ImportError` count as RED. For Task 5 in particular, because the worker module already exists, RED must arise from the intended missing or incorrect **behaviour**; `fixture 'worker_config' not found`, `fixture 'spawn_log' not found`, `NameError: spawn_log`, a live-network trap firing through harness omission, or any test-helper failure is **not** acceptable Task-5 RED evidence.

### R9-2 / R9-3 / R9-10 — Test Fixture / Seam Inventory (complete)

Every pytest parameter in Tasks 1–20 is classified. "New" fixtures are defined in `tests/gate0/conftest.py` (or the named test module) **before** the task that first consumes them.

| Fixture / seam | Defining task | Defining path | Kind | Side effects | Consumers |
|---|---|---|---|---|---|
| `tmp_path`, `monkeypatch`, `pytest.raises`, `capsys` | 1 | pytest built-ins | built-in | none | all |
| `make_v3_receipt` | 1 | `tests/gate0/conftest.py` | new | none (pure dict; writes nothing) | 2, 7–18 |
| `make_target_safety_artifact` | 1 | `tests/gate0/conftest.py` (existing v2 factory, reused) | existing | none | 8–16, 19 |
| `worker_config` | 5 | `tests/gate0/unit/test_macos_stage_b_v3_worker.py` | new | none (does not stat inert paths) | 5 |
| `worker_harness` | 5 | same module | new | monkeypatches only | 5 |
| `_forbid_live_network` (autouse) | 5 | same module | new | traps only; raises on escape | 5 |
| `spawn_log` | 5 | same module | new | records events only | 5 |
| `probe_spy` | 5 | same module | new | counts calls only | 5 |
| `path_spy` | 5 | same module | new | records touched paths only | 5 |
| `stage_a_spy` | 5 | same module | new | counts calls only | 5 |
| `ffprobe_spy` | 5 | same module | new | counts calls only | 5 |
| `FakeProcListchildpids` | 5 | `tests/gate0/unit/test_macos_stage_b_v3_census.py` | new | writes into the caller's buffer only | 5 |
| `os_records` | 8 | `tests/gate0/conftest.py` | new | none | 8 |
| `raw_denial` | 10 | `tests/gate0/conftest.py` | new | none | 10 |
| `authorization` | 11 | `tests/gate0/conftest.py` | new | none | 11, 15 |
| `io_spy` | 11 | `tests/gate0/conftest.py` | new | records only; asserts no socket/file access | 11, 15 |
| `env_rules` | 12 | `tests/gate0/conftest.py` | new | none | 12 |
| `verifier_identity` | 14 | `tests/gate0/conftest.py` | new | none | 14 |
| `source_tree` | 14 | `tests/gate0/conftest.py` | new (reads repo files) | read-only | 14 |
| `attestation` | 9 | `tests/gate0/conftest.py` | new | none | 9 |
| `full_v3_evidence` | 15 | `tests/gate0/conftest.py` | new | none (bundles the above) | 15–18 |
| `predicate_spy` | 15 | `tests/gate0/conftest.py` | new | records predicate invocations only | 15 |
| `v3_worker_receipt` | 16 | `tests/gate0/conftest.py` | new | none | 16 |
| `runner_attestation` | 16 | `tests/gate0/conftest.py` | new | none | 16 |
| `v3_run_config` | 16 | `tests/gate0/conftest.py` | new | writes only under `tmp_path` | 16, 20 |
| `vary_run_variant` | 17 | `tests/gate0/conftest.py` | new | mutates a copied dict only | 17 |
| `vary_env_variant` | 17 | `tests/gate0/conftest.py` | new | mutates a copied dict only | 17 |
| `v2_pass_candidate`, `v2_evidence` | 19 | `tests/gate0/conftest.py` | existing (v2 factories) | none | 19 |
| `fake_libproc` | — | **removed** | n/a | the R7 `libproc=` keyword no longer exists; the injected bound function replaced it | — |

**No undefined custom fixture remains.** `make_v3_receipt` and `full_v3_evidence` are given concrete bodies in Task 1's scaffolding step (below), not left to implementation-time invention.

### Task-1 scaffolding detail — concrete `make_v3_receipt`

```python
@pytest.fixture
def make_v3_receipt():
    def _make(*, mode="STAGE_B_NETWORK_EVIDENCE_ONLY", asserted_stage="RESOLVER_SUPPORT",
              run_id="r1", **overrides):
        c4 = {"worker_pid": 100, "probe_parent_pid": 100, "probe_child_pid": 200,
              "probe_execution_id": "r1:hostname_resolver_shaped"}
        source = {"source_schema": "stage-b-execution-source.v1",
                  "module_scope_id": "stage-b-gate0-network-only-closure.v1",
                  "repo_root": "/repo", "modules": [], "unexpected_modules": [],
                  "source_digest": "sha256:" + "0" * 64, "git_commit_sha": "0" * 40,
                  "git_dirty_in_scope": False, "python_implementation": "CPython",
                  "python_version": "3.11.9", "python_executable": "/repo/.venv/bin/python",
                  "sys_path": [], "pythonpath_entries": ["/repo/src"], "pycache_present": False,
                  "third_party_in_scope": False,
                  "third_party_lock": {"path": "requirements/gate0-macos-stage-a.lock",
                                       "sha256": "0" * 64}}
        rows = {name: {"probe_execution_id": f"r1:{name}", "process_identity": 200,
                       "attempted": True, "connected": False, "transmitted_bytes": 0,
                       "denied_stage": asserted_stage} for name in
                ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")}
        rows["hostname_resolver_shaped"] = {"probe_execution_id": c4["probe_execution_id"],
                                            "process_identity": c4["probe_child_pid"],
                                            "attempted": True, "connected": False,
                                            "transmitted_bytes": 0,
                                            "denied_stage": asserted_stage}
        worker = {
            "schema_version": "stage-b-worker.v3", "run_id": run_id, "status": "SUCCEEDED",
            "execution_mode": mode, "asserted_stage": asserted_stage,
            "immutable_identity_before": {"python_executable": "a" * 64},
            "immutable_identity_after": {"python_executable": "a" * 64},
            "child_inheritance": c4, "network": {"probes": rows},
            "environment": {"observation_schema": "stage-b-environment-observation.v1",
                            "observed_at": "WORKER_START_BEFORE_PROBE",
                            "measurement_source": "PROCESS_ENVIRON",
                            "allowlist_id": "stage-b-env-allowlist.v1",
                            "prohibited_rule_set_id": "stage-b-env-prohibited.v1",
                            "key_count": 1, "keys": ["PYTHONPATH"],
                            "values": {"PYTHONPATH": "/repo/src"},
                            "identity_value_digest": "sha256:" + "b" * 64,
                            "prohibited_variables_observed": [],
                            "scan_scope_keys": ["PYTHONPATH"],
                            "run_id_observed": run_id,
                            "pythonpath_entries": ["/repo/src"]},
            "filesystem": {"operations": [
                {"operation_id": "op-1", "operation": "deny_root_read",
                 "process_identity": 200, "os_permission_denied": True, "errno": 1,
                 "returncode": None, "raw_evidence_ref": "evidence/deny.txt",
                 "raw_evidence_digest": "c" * 64}]},
            "execution_source_identity_before": source,
            "execution_source_identity_after": dict(source),
            "stage_a": ({"execution_state": "NOT_PERFORMED", "current_run_observation": False,
                         "historical_certified_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA}
                        if mode == "STAGE_B_NETWORK_EVIDENCE_ONLY" else
                        {"execution_state": "PERFORMED", "current_run_observation": True,
                         "stage_a_receipt_digest": "d" * 64}),
            "final_descendant_observation": {
                "observation_schema": "stage-b-descendant-census.v1",
                "observation_state": "OBSERVED", "census_method": CENSUS_METHOD,
                "worker_pid": 100, "descendant_pids": [], "error_primitive": None,
                "observed_after_all_spawns": True, "observation_digest": "e" * 64},
        }
        receipt = {
            "schema_version": "stage-b-app-sandbox.v3", "run_id": run_id, "status": "SUCCEEDED",
            "execution_mode": mode, "certified_stage_a_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA,
            "signing": {"signature_status": "VALID", "identity": APPROVED_CN,
                        "designated_requirement": DR_FORM},
            "bundle": {"app_sandbox": True},
            "entitlements": {"app_sandbox": True, "network_client": False,
                             "network_server": False, "inherit": False,
                             "inventory_complete": True, "temporary_exceptions": []},
            "prohibited_actions": {k: False for k in V3_PROHIBITED_ACTIONS},
            "network": {"probes": rows},
            "filesystem": worker["filesystem"],
            "lifecycle": {"exit_status": 0, "termination_reason": "completed",
                          "post_cleanup_alive": False, "child_pid": c4["worker_pid"],
                          "orphaned_child_pids": [], "census_method": CENSUS_METHOD,
                          "attestation_ref": run_id, "attestation_digest": "f" * 64},
            "repeatability": {"app_digest": "a" * 64, "signature_identity": APPROVED_CN,
                              "entitlements_digest": BASELINE_ENTITLEMENT_SHA},
            "worker_receipt": worker,
        }
        receipt.update(overrides)
        return receipt
    return _make


@pytest.fixture
def full_v3_evidence(make_target_safety_artifact, os_records, raw_denial, authorization,
                     attestation, verifier_identity, source_tree, env_rules):
    return {"os_evidence_captures": os_records, "target_safety_artifact": make_target_safety_artifact,
            "raw": raw_denial, "authorization": authorization, "attestation": attestation,
            "verifier_identity": verifier_identity, "source_tree": source_tree,
            "ruleset": env_rules, "now": "2026-09-13T22:30:00+00:00"}
```

**Security-relevant fixture content is therefore normative, not child-agent invention.** No fixture in this inventory performs live network, DNS, TCP/UDP, dedicated-child, ffmpeg/ffprobe, model, or protected-media activity.
