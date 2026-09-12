# Issue #13 Residual Closure Planning Audit

**Status:** PLANNING EVIDENCE — no implementation authorization  
**Date:** 2026-09-12  
**Planning branch:** `planning/superpowers-orchestration-v2`  
**Canonical code/handoff anchor inspected:** `main@b8a05cc2fce21a4c7c48d68d54f1deff0c341c75`  
**Approved sequencing decision:** close Gate-0 residual synthetic-certification blockers before Pilot 1.

## 1. Scope

This audit supports the exact residual-closure implementation plan tentatively named:

**Issue #13 — Close Gate-0 Residual Synthetic Certification Blockers**

It does not authorize execution, real media/archive work, model downloads, provider/cloud calls, external network egress, dependency/package changes, Gate 1–3 work, Pilot 1, or production promotion.

The three authorized planning targets are:

- `G0-R1` — launcher/process-boundary attestation production, propagation, persistence, and `run_manifest.json` binding;
- `G0-R2` — durable CLI predecessor/state-order enforcement;
- `G0-R3` — verifier semantic cross-artifact/dependency closure rather than structural-only FK PASS.

The approved purpose is to obtain a fresh bounded synthetic `COMPLETE`/`NEEDS_WORK` certification without rerunning or reimplementing T00–T11 wholesale.

---

## 2. Repository-backed project memory

Canonical `main` now carries the living handoff under `docs/project/`.

The inspected handoff states:

- Issue #12 ended `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK` / `SYNCED`;
- the existing 143-test synthetic baseline is green in committed evidence;
- Gate 0 is not yet `M3_SYNTHETIC_READY`;
- R1/R2/R3 must close before the first multi-controller pilot;
- execution controllers own task-local evidence, while independent reconciliation owns global `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` refresh after terminal results;
- Pilot 1 remains blocked until fresh Gate-0 synthetic certification is COMPLETE.

No update to `docs/project/00_PROJECT_CHARTER.md` or `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` is required by this planning audit because the durable mission and preferred orchestration architecture have not changed.

---

## 3. Verified blocker code paths

### R1 — launcher / attestation / process-boundary evidence

Current launcher: `scripts/gate0-run.sh`.

Observed behavior:

- checks `/usr/bin/bwrap` and `/usr/bin/python3.11`;
- executes bwrap with `--die-with-parent --unshare-net --clearenv` and the declared mount split;
- sets `GATE0_CHILD_NETWORK_SENTINEL=1`;
- invokes `/usr/bin/python3.11 -m gate0.cli ...`;
- does **not** compute or propagate `argv_digest` / `mount_policy_digest`;
- does **not** propagate a complete launcher attestation object to the child;
- does **not** persist launcher-produced attestation into `run_manifest.json`;
- does **not** persist/join child-sentinel receipts into the runtime/failure evidence owner.

Existing primitives already present:

- `src/gate0/stages/preflight.py::SandboxAttestation` has the required paths, versions/digests, mounts, `clearenv`, `net_unshared`, `child_network_sentinel`, `argv_digest`, and `mount_policy_digest` fields;
- `observe_sandbox()` can observe binaries and compute digest fields when invoked;
- `preflight()` supports an injectable sandbox observer and egress guard;
- `src/gate0/egress.py::EgressGuard.child_network_sentinel()` emits deterministic denied DNS, proxy, provider, and loopback records with `transmitted_bytes=0` and no payload.

The missing piece is production/synthetic-static wiring and durable evidence binding, not invention of a new sandbox concept.

### R2 — legal stage names without durable predecessor enforcement

Current `src/gate0/cli.py`:

- recognizes the legal stage names;
- for non-repeat stages parses common arguments, prints `NOT_OBSERVED`, and exits 20;
- does not inspect `run_manifest.json` to prove the immediate predecessor succeeded;
- `repeat` does inspect a predecessor manifest and requires a reported run.

Current `src/gate0/stages/lifecycle.py` enforces only within-attempt `PLANNED -> RUNNING -> terminal` transitions. It contains no cross-stage predecessor table.

The existing test named `test_cli_rejects_unknown_or_out_of_order_stage` checks only an unknown `bogus` command; it does not test legal-but-out-of-order invocation.

### R3 — structural verifier vs semantic closure

Current `scripts/verify-gate0.py`:

- checks exact registry/schema ownership;
- prints `foreign_keys=PASS (structural gate)` for `--foreign-keys`;
- does not load a complete candidate artifact set;
- does not invoke semantic `validate_artifact_set()`;
- therefore cannot establish the named plan-required semantic closure.

Current `src/gate0/contracts/validator.py` already provides a useful base:

- exact 13-file closure;
- typed envelope collection;
- typed `input_artifact_refs` resolution by artifact id/type/digest;
- discovery-policy FK/cardinality/scope checks.

The residual work is to make the verifier consume real candidate evidence and extend semantic checks only to the governing R3 closure requirements.

---

## 4. Shared-contract defects directly inside the residual dependency cone

These are not independent feature requests. They currently prevent an exact R1/R2/R3 implementation from being contract-valid and therefore must be frozen before parallel writers.

### 4.1 `run_manifest.json` unresolved sandbox reference

`schemas/gate0/run_manifest.json` declares:

`"sandbox": {"$ref":"#/$defs/sandbox"}`

but the actual schema blob has no `$defs.sandbox` definition.

The governing field-complete handoff requires `SandboxAttestation` with:

- bwrap path/version/digest;
- interpreter path/version/digest;
- read-only/writable mounts;
- `clearenv`;
- `net_unshared`;
- `argv_digest`;
- `mount_policy_digest`;
- `child_network_sentinel`.

### 4.2 top-level run status vs stage status

`src/gate0/cli.py::repeat` requires the predecessor manifest status `REPORTED`.

The current `run_manifest.json` schema points top-level `status` at the stage-status enum, which does not include `REPORTED`.

The fix should separate top-level **run status** from **stage transition status** rather than adding `REPORTED` to every stage transition.

### 4.3 run-manifest required-field drift

The governing field-complete handoff treats runtime, sandbox, invocations, blinding, stage transitions, attempts, representations, repeat comparisons, and other named fields as part of the closed run-manifest contract. The current schema's top-level `required` list is materially narrower.

Issue #13 should align only the already-declared run-manifest surface needed to make R1/R2/R3 executable; it must not introduce a new persisted artifact or new Gate capability.

### 4.4 runtime/failure ledger cannot currently serialize the existing egress evidence model

`src/gate0/egress.py::EgressDecision` carries:

- policy decision id;
- tool identity;
- redacted destination;
- protocol;
- attempted bytes;
- transmitted bytes;
- payload fixed to `None`.

`schemas/gate0/runtime_and_failure_ledger.json` currently exposes only `transmitted_bytes` from that set.

The governing plan explicitly requires attempted-vs-transmitted semantics and child-process deny-boundary sentinel evidence. The residual contract freeze therefore must make the existing event owner capable of representing those fields without creating a fourteenth artifact or a second event hierarchy.

### 4.5 invalidation/rollback membership representation

The governing plan defines invalidation/rollback membership as a bytewise-sorted closed **artifact-ID set** with `membership_digest = SHA-256(LF-joined IDs)`.

`src/gate0/failure.py::membership_digest()` and invalidation/rollback producers follow that artifact-ID model. The current runtime-ledger schema models `affected_refs` as full `ArtifactRef` objects.

For R3 semantic membership verification to be meaningful, the schema should align with the already-governing artifact-ID membership model.

---

## 5. R1 launcher digest semantics — concrete planning decision

The repository requires config-bound `argv_digest` and `mount_policy_digest` equality but does not define the digest preimage precisely enough to make a run-specific shell command and immutable config compare deterministically.

The executable plan therefore proposes one narrow normalization rule, subject to user approval before an execution Goal is issued:

### `argv_digest`

SHA-256 via the repository `digest_json()` canonicalization over the ordered **logical launcher argv template**, not host/run-specific literal values.

Run-varying values are normalized to these exact tokens:

- `REPO_ROOT`
- `INPUT_ROOT`
- `OUTPUT_ROOT`
- `RUN_DIR`
- `RUN_ID`
- `STAGE`
- attestation transport value -> `ATTESTATION_JSON`

The template includes the actual bwrap flags, declared mounts, PATH, `PYTHONNOUSERSITE=1`, an explicit `PYTHONPATH=REPO_ROOT/src` needed by the repository's `src/` layout, the child sentinel env, the attestation env, and the Python CLI argument names.

Under the proposed template the expected digest is:

`5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e`

### `mount_policy_digest`

SHA-256 via `digest_json()` over this ordered logical policy:

1. read-only `REPO_ROOT -> REPO_ROOT`;
2. read-only `INPUT_ROOT -> INPUT_ROOT`;
3. writable `OUTPUT_ROOT -> OUTPUT_ROOT`;
4. `/dev` device mount;
5. `/proc` proc mount;
6. read-only `/usr`;
7. read-only `/lib`;
8. read-only `/lib64`;
9. read-only `/etc/ld.so.cache`.

The proposed expected digest is:

`63640c6d0ca8685a3ddbcb059e493db50f90fa4da1f686756f98008b28bbd739`

This normalization avoids circular hashing of an attestation that itself contains `argv_digest`, while still binding the exact launcher policy shape. Runtime-specific binary version/digests remain distinct attestation fields and may remain `NOT_OBSERVED` until an eligible Linux host is available and explicitly authorized.

If this normalization rule is not approved, Issue #13 execution should not guess a replacement preimage.

---

## 6. Direct launchability observation

The repository uses a `src/` layout and has no root `pyproject.toml` or `setup.py` packaging surface. Existing test commands explicitly use `PYTHONPATH=src`.

The current bwrap child command runs `/usr/bin/python3.11 -m gate0.cli` but does not set `PYTHONPATH` inside the `--clearenv` sandbox.

Because R1 is explicitly about the launcher/process boundary, the residual plan should add the already-local read-only source path via:

`--setenv PYTHONPATH "$REPO_ROOT/src"`

This is not a package install or dependency change; it is the minimal wiring needed for the declared module invocation to be importable under the current repository layout.

Actual Linux execution may still remain `NOT_OBSERVED` if the required host binaries are unavailable.

---

## 7. Parallelism conclusion

A shared-contract freeze is required first. After it lands, three disjoint implementation primitives can run in parallel:

- **R1 lane:** launcher/attestation/egress persistence primitives;
- **R2 lane:** durable predecessor-state checker and stage-order table, without editing the CLI yet;
- **R3 lane:** semantic validator + verifier candidate-loading/closure checks.

The final CLI wiring must be serialized after R1 and R2 because `src/gate0/cli.py` is the integration point for both attestation ingress and predecessor-state enforcement.

R3 does not need to write the CLI and can remain independent until whole-branch integration.

---

## 8. Scope guard for newly discovered defects

The repository contains other potential schema/implementation drift outside the three named residuals. Issue #13 must not silently become a wholesale T00–T11 normalization pass.

Rule:

1. if a new failure is an immediate consequence of R1/R2/R3 and the governing contract already determines the correct behavior, use `systematic-debugging`, add a RED regression, and fix only that dependency cone;
2. if it requires a new architecture decision, new artifact, provider/network behavior, package change, real-media behavior, Gate 1–3 capability, or unrelated broad schema normalization, stop and record the blocker;
3. do not weaken tests or verifier semantics merely to preserve the historical count of 143 passing tests.

The 143-test Issue #12 state is the regression floor: all still-applicable baseline behaviors must remain green, with tightly documented updates only where the approved residual contract correction intentionally supersedes an old assertion.

---

## 9. Planning verdict

`ISSUE13_RESIDUAL_CLOSURE_IS_BOUNDED_AND_PLAN_READY_WITH_ONE_EXPLICIT_CONTRACT_INTERPRETATION_TO_APPROVE`

The topology and long-term orchestration north star are unchanged. Pilot 1 remains blocked until a fresh whole-branch Gate-0 synthetic certification returns COMPLETE.
