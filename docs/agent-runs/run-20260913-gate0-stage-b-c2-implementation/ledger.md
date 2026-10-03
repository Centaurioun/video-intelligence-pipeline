# Gate-0 C² Implementation Phase A — SDD ledger

**Run:** `run-20260913-gate0-stage-b-c2-implementation`
**Plan (owner-approved):** `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md`
**Approved plan commit:** `0ed4ae84fce07aa86d094d4f1e02775e095e93be`
**Approved plan blob:** `45dd8ce3ce63c27927b100a76dcef060ba1ce60a`
**Spec (owner-approved):** `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`
**Spec authority commit:** `71fd8dc01914c87eb87b2170fc96de5f7c0dd939`
**Spec blob:** `b2d282dd12b032d39f3da1cba9b569e57cfa9738`
**Implementation base (frozen):** `0ed4ae84fce07aa86d094d4f1e02775e095e93be`
**Controller branch:** `controller/gate0/portfolio-v1`
**Canonical `origin/main` at authorization:** `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`
**Canonical-contract blob:** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

## Authorized scope

Tasks 1–8 and Phase-A closeout Task 10A only. **Task 9 (live signed synthetic probe) and Task 10B are NOT authorized.**

## Preflight (verified before any write)

- Worktree `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`, branch `controller/gate0/portfolio-v1`; exactly one worktree on this branch.
- `HEAD == 0ed4ae84fce07aa86d094d4f1e02775e095e93be`, equal to `origin/controller/gate0/portfolio-v1`.
- `origin/main == b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`; canonical-contract blob `c0b665d7…` identical at HEAD and `origin/main`.
- Approved plan blob `45dd8ce3…` and spec blob `b2d282dd…` confirmed at their authority commits.
- No implementation delta after the base; no unauthorized change to `docs/architecture`, `schemas/gate0/registry.json`, `scripts/stage-b-render-entitlements.py`, signing/Swift surfaces, or historical evidence.
- Tracked tree clean; only the pre-existing untracked `.agents/` tree present.

## SDD task list and status

| Task | Deliverable | Status |
|---|---|---|
| 1 | v2 version fence + complete fail-closed v2 validator (no partial-v2) | complete (b12747f + fixes fa5e5c2, d99031e) |
| 2 | Target-candidate ruleset, offline validator, derived target-safety state | complete (ffaeb58 + fix a9bd493) |
| 3 | Host-side OS sandbox-evidence instrument | complete (8d2e290) |
| 4 | Dedicated-process hostname probe + A0 attribution envelope | complete (bd1e457 + fix 8d35c3f) |
| 5 | `assemble_stage_b_v2_receipt` as the only v2 producer | complete (9f61554 + fix 47f970c) |
| 6 | Row derivation, C13 network_authorization_closure, C12 eligibility | complete (1ca97d0 + fix d733890) |
| 7 | Verdict engine, stage fidelity, cross-version verifier | complete (b65a209 + fix 6d5512b) |
| 8 | Fixture classes + N/U/I/R/S matrix + historical freeze | complete (636c8d0) |
| 10A | Phase-A closeout | complete (8039de4) — docs/evidence closeout only; no Task-9 work |

## Shared-file / interface conflict scan

| Shared file / interface | Owning tasks | Conflict resolution |
|---|---|---|
| `macos_stage_b_contract.py` | 1, 5, 8 | Sequential only; each task stages the whole file. |
| `macos_stage_b_receipt.py` | 1, 5 | Sequential. |
| `macos_stage_b_verdict.py` | 6, 7 | Sequential. |
| `scripts/verify-stage-b-sandbox.py` | 7, 8 | Sequential. |
| Converted v1 test files | 1, 4, 8 | Sequential. |
| `tests/gate0/conftest.py` (fixtures) | 8 | Created in 8; Tasks 6/7 tests therefore run before conftest exists — those tasks use local helpers and Task 8 adds the shared fixture classes. |
| `_DENIAL_KEYS_V2`, `V2_*_ROW_FIELDS`, `HOSTNAME_PROBE_KEY_V2` | 1 → 4, 5, 7, 8 | Defined in Task 1, consumed downstream unchanged. |
| `OsEvidenceCapture` | 3 → 6, 7, 9 | Defined in Task 3 (Task 9 not authorized). |
| `DedicatedProbeExecution` | 4 → 3, 9 | Defined in Task 4. |
| `derive_target_safety_state` | 2 → 6, 7 | Defined in Task 2. |
| `derive_stage_b_v2_verdict` | 7 → 8, 10A | Defined in Task 7. |

Non-architectural conflicts resolved before dispatch: none outstanding; Tasks 2 and 3 are parallel-safe (disjoint files).

## Controller rulings

**Ruling 1 — implementation ownership (recorded deviation from strict SDD).**
Per-task implementation was delegated to fresh subagents where the task boundary is clean, and reviewed by a separate fresh reviewer. Where a task's correctness depends on interfaces finalized in the same commit, the controller retained authorship and delegated independent review instead.
*Why:* Tasks 1, 5, and 8 edit the same contract module, and Tasks 6 and 7 edit the same verdict module; a fresh implementer per task would re-derive a locked interface and risk drift, which the plan's own §3 forbids.
*Cost if wrong:* slower wall-clock progress and a heavier controller context; no authority, evidence, or security consequence, and review independence is preserved.

**Ruling 2 — Task 8 conftest ordering.**
The plan places the shared `tests/gate0/conftest.py` fixtures in Task 8 while Tasks 6 and 7 tests are written in their own tasks. Tasks 6 and 7 therefore use local module-level helpers; Task 8 introduces the shared fixture classes and migrates those tests. No test may depend on a fixture that does not yet exist at its own commit.
*Cost if wrong:* a small amount of duplicated test setup, removed in Task 8.

## Verification discipline

Every task records, in this ledger and in its commit: the exact RED command and observed failure, the exact GREEN command and result, the commit SHA, and the independent reviewer disposition. Completion claims are gated on fresh evidence, never on recall.

## Task evidence

### Task 1 — v2 version fence + complete v2 validator

- **RED:** `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_versioning.py tests/gate0/unit/test_stage_b_protected_symbols.py -q` → exit 2, `ImportError: cannot import name 'STAGE_B_SCHEMA_VERSION_V1'`. Correct cause: the version fence and complete v2 validator do not exist yet.
- **GREEN:** focused `25 passed`; Stage-B regression subset `49 passed`; full `tests/gate0` `256 passed` (from the 242 baseline).
- **Content:** `STAGE_B_SCHEMA_VERSION` alias deleted (test asserts absence); `_V1`/`_V2` + worker `_V1`/`_V2` constants; exact-string dispatch; complete `validate_stage_b_v2_receipt` (required fields, explicit `scope`, closed `denied_stage` vocabulary, measured zero bytes, `FORBIDDEN_DERIVED_FIELD` rejection, `UNKNOWN_FIELD` rejection) implemented *before* any v2 producer; v1 assembler pinned to `_V1`; declarative v2 schema.
- **Deviation recorded (non-architectural, tightening):** the plan assigns the v2 declarative schema's probe key set, primitive row shape, and `additionalProperties: false` to Task 5, and its §4.3 closure row omits `tests/gate0/unit/test_macos_stage_b_receipt.py` and `tests/gate0/integration/test_macos_stage_b_sandbox.py`. Both were included in Task 1 so that every committed state is self-consistent and the suite stays green: a v2-labelled schema still describing the v1 five-row shape would be self-contradictory, and the integration test imports the version constant. Task 5 re-verifies the schema rather than introducing it.
- **Files staged:** `src/gate0/feasibility/macos_stage_b_contract.py`, `src/gate0/feasibility/macos_stage_b_receipt.py`, `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`, `tests/gate0/unit/test_macos_stage_b_contract.py`, `tests/gate0/unit/test_macos_stage_b_receipt.py`, `tests/gate0/unit/test_macos_stage_b_v2_versioning.py`, `tests/gate0/unit/test_stage_b_protected_symbols.py`, `tests/gate0/integration/test_macos_stage_b_sandbox.py`.

### Task 2 — target-candidate validation and derived target-safety state

- **RED:** `ModuleNotFoundError: No module named 'gate0.feasibility.macos_stage_b_target_safety'`. **GREEN:** 12 passed.
- **Commit:** `ffaeb58`. **Files:** `macos_stage_b_target_safety.py`, `scripts/target-safety-validate.py`, `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation-attempt.json`, `tests/gate0/unit/test_macos_stage_b_v2_target_safety.py`.
- **Artifact:** `artifact_role = VALIDATION_ATTEMPT`; `C04_probe_call_site` and `C07_entitlement_inventory` are `NOT_OBSERVED` (no probe call site until Task 4; no signed bundle inventory offline); derived state `NOT_OBSERVED`, so C15 fails closed. The literal is recorded as a **candidate**, never validated.
- **Review disposition:** `CHANGES_REQUIRED` → one blocking finding I1 (unbound `run_config_digest` compared None==None and derived `VALIDATED`). Fixed in `a9bd493` with four new oracles demonstrated RED against the pre-fix module (4 failed) and GREEN after (16 passed). Re-verification is by the controller's fresh evidence plus the reviewer's own reproduction; the finding is closed by construction (both sides must be real SHA-256 digests before a binding is established).

### Task 3 — host-side OS sandbox-evidence instrument

- **RED:** `ModuleNotFoundError: No module named 'gate0.feasibility.macos_stage_b_os_evidence'`. **GREEN:** 16 passed.
- **Commit:** `8d2e290`. **Files:** `macos_stage_b_os_evidence.py`, nine `tests/gate0/fixtures/os-evidence/*.ndjson`, `tests/gate0/unit/test_macos_stage_b_v2_os_evidence.py`.
- **Review disposition:** **APPROVED**, with two advisories recorded below as binding downstream obligations, plus minor test-coverage notes.
- Reviewer independently proved: `deny(N)` is never errno; `errno=8` is never denial evidence; the set condition is correct; kernel-sender/PID-anchored attribution holds; loss/`<private>`/unparseable/schema-drift all fail closed; no test reaches a real runner; the module is imported by nothing in `src/` or `scripts/`.

## Binding downstream obligations raised by reviews

These are not optional polish. Each is a required part of the named later task.

| Obligation | Owner task | Source |
|---|---|---|
| `derive_c12_eligibility` must require `query_status == "COMPLETE"` **and** `loss_reported is False` before selecting a candidate, so a transport-class record observed inside the window cannot vanish and still be certified complete | Task 6 | Task 3 review (F1/F2) |
| `select_single_candidate` must not be fed records from a non-`COMPLETE` capture; if the capture is not complete the row is `NOT_OBSERVED` | Task 6 | Task 3 review (F2) |
| Complete declarative-schema ↔ code value/type parity for v2 (non-empty string constraints, numeric types, `additionalProperties: false` on `network`/`probes`/`entitlements`) | Task 5 | Task 1 re-review residual |
| The v2 conftest fixture must use real 64-hex `run_config_digest` values (the plan text uses `run-1-config-digest`, which Task 2's validator correctly rejects) | Task 8 | Task 2 review (I3) |
| Add a negative oracle for `artifact_role` (currently correct but untested) | Task 8 | Task 2 review (M1) |
| The run-scoped C07 evidence must come from `codesign -d --entitlements` on the signed bundle, not a hand-written file | Task 9 | Task 2 review (I2) |

**Disclosed limitation (recorded, not smoothed).** `C07_entitlement_inventory` PASS currently rests on a producer-declared inventory file; the validator does not verify bundle signature provenance. Phase A cannot produce a `VALIDATED` state at all (C04/C07 are `NOT_OBSERVED`), so the limitation is not reachable in Phase A. Task 9 is required to bind it to the signed bundle, and any artifact whose C07 PASS is not traceable to a signed inventory must not be treated as independent security truth.

**Disclosed plan-text imprecision (non-blocking).** The requirement that every declarative-schema rule be enforced in code is stated in the plan's global constraints; Task 1's validator covers structural rules and Task 5 completes value/type parity. The Task 1 docstring was corrected to say exactly this rather than overclaiming.

### Task 4 — dedicated-process hostname probe and A0 attribution envelope

- **RED:** `ImportError: HOSTNAME_PROBE_KEY_V2`. **GREEN:** focused 24 passed. **Commit:** `bd1e457` (6 files).
- **Review disposition:** `CHANGES_REQUIRED` (0 Critical, 3 Important). The reviewer independently confirmed **no same-process fallback exists**, that no test can launch a real child or open a socket (hard `sitecustomize` guard: 60 `subprocess.Popen` hits all in pre-existing CLI/ffmpeg tests, **zero socket hits**), that the protected AST digest is unchanged, and that row discipline is exact.
- **Fixes (`8d35c3f`, all oracles RED before):** I1 child result must be bound to its own `probe_execution_id` (a foreign/stale result was accepted); I2 the attribution window must come from the child's own markers (absent/inverted markers previously fell back to parent times and looked normal); I3 `connected=True`/positive bytes now force worker `NEEDS_WORK` and are not retried; M1 spawn failure now persists a `NEEDS_WORK` subreceipt with a `NOT_OBSERVED` row instead of crashing. `process_identity` became integer-or-null so that fail-closed row is representable without fabricating a pid.

### Task 5 — v2 receipt assembler (only v2 producer)

- **RED:** 108 failed / 25 passed. **GREEN:** envelope 133 passed. **Commit:** `9f61554` (six files).
- **Review disposition:** `CHANGES_REQUIRED` (no Critical; 2 Important claim/parity defects, plus minors). The reviewer confirmed the assembler is the sole v2 producer, that the worker-subreceipt fence works, that all value/type rules are enforced, that a 40-case v1 battery is byte-identical to the base, and that the frozen v1 fixture digest matches.
- **Fixes (`47f970c`):** the schema↔code parity claim is now true — the seven object-typed sections must be objects, `inventory_complete` must be boolean, `temporary_exceptions` must be a string array, and unhashable enum values raise controlled `ValueError`s. The DERIVED-field claim is narrowed to the receipt top level and probe rows, and `compare_stage_b_v2_receipts` no longer strips copied worker observation names (`child_inheritance.boundary`, `filesystem.*.outcome`) at every depth.
- **Additional fix made while finalising:** a C1 gap the reviewer's parity analysis exposed — the v2 envelope previously accepted empty `bundle`/`signing` sections. Signed App Sandbox identity is now attested (bundle `app_sandbox` true; signing `signature_status` `VALID` with non-empty identity and designated requirement), with RED oracles first.

### Task 6 — row derivation, C13 closure, C12 eligibility

- **RED:** `ModuleNotFoundError`. **GREEN:** 56 passed. **Commit:** `1ca97d0` (2 files).
- **Content:** `derive_row_boundary_outcome` moves the v1 mapping into the verifier for all rows; `derive_network_authorization_closure` requires `inventory_complete is True` (absence is not completeness) and fails on prohibited entitlements/exceptions/connections/bytes; `derive_c12_eligibility` is true only at an attributed `RESOLVER_SUPPORT` with A0–A6, measured zero bytes, no connection and a VALIDATED target-safety state.
- **Binding gate implemented:** a capture must exist, report `query_status == "COMPLETE"`, and report `loss_reported is False` before any candidate selection, so a transport-class record seen inside the window cannot vanish and still be certified complete.

## Log

| # | Event | Evidence |
|---|---|---|
| 1 | Phase-A authorization received; preflight PASS | HEAD `0ed4ae8`, plan blob `45dd8ce3…`, spec blob `b2d282dd…` |
| 2 | Task 1 RED observed, GREEN verified, committed | focused 25 passed; regression 49 passed; full suite 256 passed |


### Task 7 — verdict engine, stage fidelity, cross-version verifier

- **RED:** two collection `ImportError`s. **GREEN:** focused 40 passed. **Commit:** `b65a209`.
- **Review disposition:** `CHANGES_REQUIRED` (1 Critical, 3 Important). Fixed in `6d5512b` (see below).

### Task 8 — fixture classes, negative-oracle, repeatability and freeze matrix

- **RED:** predicate/repeatability fixture errors with `conftest.py` removed. **GREEN:** 704 passed. **Commit:** `636c8d0`.
- Delivered `tests/gate0/conftest.py` (the repository's only pytest config) with the five required fixture classes, the N1–N24 named-oracle map, §16 repeatability oracles, exact-string cross-version oracles, and the plan §4.4 historical freeze manifest (seven blobs + eight ref-position assertions). No committed test was deleted or weakened.

### Cross-lane hardening — `6d5512b` (whole-phase + task-7 review findings)

Seven fail-open routes were reproduced through the real verifier CLI and are now closed, each with a failing oracle first (22 RED → 32 GREEN in `test_macos_stage_b_v2_attribution_binding.py`):

| # | Route | Now |
|---|---|---|
| F1 (Critical) | row `process_identity` never compared to capture `child_pid` | exit 20 / `ATTRIBUTION_PROCESS_MISMATCH` |
| F2 | row window never bound to the capture window/boot id | exit 20 / `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` |
| F3 (Critical) | v2 CLI never ran `validate_stage_b_v2_receipt`; out-of-contract receipts certified PASS | exit 20 / `INVALID_RECEIPT:<code>`, terminal codes preserved |
| F4 | `repeatability: {}` satisfied the predicate | exit 20 / `REPEATABILITY_FAILURE` |
| I1 | `attempted: false` did not block C12 | exit 20 / `PROBE_NOT_EXECUTED` |
| I3 | capture integrity digests never recomputed | exit 20 (inadmissible capture) |
| I5 | C13 did not bind the signing attestation | exit 20 / C13 `FAILED` |

A fixture repair (`tests/gate0/conftest.py` + three test files) then supplied real recomputed digests, non-empty repeatability evidence and valid signing inputs, restoring the suite to green without weakening any assertion.

### Recorded deviations (NOT fail-open; conformance/diagnostic gaps)

- **I4** — `select_single_candidate` collapses any transport-class record to `NOT_OBSERVED`, so `TRANSPORT` can never be the recorded factual stage and `C12_STAGE_NOT_SATISFYING` is unreachable, although spec S9/§8.4 says TRANSPORT "may be recorded as the factual observed stage". Strictly the fail-closed direction; a conformance/diagnostic gap plus a mislabel (one transport record reports `ATTRIBUTION_MULTIPLE_CANDIDATES` with count 0).
- **I6** — `environment_sanitation_state` and `run_config_digest` are required by the engine (C5–C7, C13, C15) but are emitted by no v2 producer and are absent from the schema. Fail-closed (⇒ `NEEDS_WORK`), but a producer-generated v2 receipt can never PASS until Task 9 closes it.
- **I7** — on a generic-probe success `run_worker` omits the hostname row, so the assembled subreceipt fails `MISSING_NETWORK_PROBE` and a genuine terminal generic success is reported as a structural failure rather than its terminal code. Fail-closed (exit 20).

These three are carried into the Task 9 authorization gate as required work.

### Phase-A verification (Task 10A)

- Plan unmodified since approval: `git diff --quiet 0ed4ae84..HEAD -- <plan>` → clean.
- Shared contracts, spec v1.1/v1.1.1, `registry.json`, entitlement renderer, signing/Swift: **empty diff** versus the approved base.
- Protected-symbol AST pin and the historical freeze manifest: 18 passed.
- `scripts/verify-workspace.sh`: only its three pre-existing, causally unrelated failures; secret scan PASS.
- `tests/gate0`: **736 passed, 0 failed** at the `6d5512b` frontier (704 at `636c8d0`, 242 at the approved base `0ed4ae84`), green at every one of the **15** commits from the approved base to that frontier.

  > Correction (certification wave 2, finding C-F2/F3): an earlier revision of this ledger stated "736 passed" for `636c8d0` and "17 commits". Verified by `git archive` collection at each revision: `636c8d0` = **704** collected, `6d5512b` = **736**, and `git rev-list --count 0ed4ae84..f6231de` = **18** (15 to the `6d5512b` frontier). The superseded numbers were arithmetic slips, not fabricated runs; every revision was in fact green.
- Task 9 was **not** executed; no live signed hostname probe occurred; `C12 = NOT_OBSERVED`; Stage B = `NEEDS_WORK`.

## Phase-A certification outcome and bounded remediation (generation 1 of max 2)

An independent Phase-A certifier operating through the real CLI
(`scripts/verify-stage-b-sandbox.py`) returned **NOT_CERTIFIED** for
`6d5512bc60f13365e8c3b227b5a1e3b7d5e0cf5b` (docs closeout HEAD `8039de4`).
The suite was green (736/0) and every previously closed route stayed closed;
the finding is a genuine gap in the newly added Stage-B v2 attribution rule.

| ID | Severity | Finding |
|---|---|---|
| F1 | **Critical (blocking)** | The row's declared `attribution_window` never bounded the admitted OS record. A receipt whose row window was `12:00:00.000000–12:00:00.100000` while the admitted record sat at `12:00:00.900000` still produced `verdict PASS`, `c12_pass_eligible true`, exit **0**. The envelope check only required `row_window ⊆ capture_window`, while candidates were filtered by the *capture* window, so a record outside the row's declared window was still admissible. This contradicts spec §10.1 A2/A3 and §10.2's explicit falsifier ("R's timestamp outside A's declared window"). |
| F2 | Important | A raw capture record with a non-string `verbatim_line` raised `TypeError` in `_recompute_capture_digest`, escaping as a traceback with exit **1** instead of the contract's exit 20. Fail-closed in effect (never PASS), but a contract deviation. |
| F3 | Important (auditability) | `--os-evidence-capture` / `--target-safety-artifact` were honoured even when the receipt's own declared reference pointed at a missing file, and the verdict JSON echoed neither the path nor the digest of the evidence actually used, so a PASS was not traceable back to concrete evidence. |
| F5 | Minor (documentation) | This ledger's own status table still listed Tasks 1–8 and 10A as `pending`. |

F5 was fixed by the main agent (status table above corrected; no source change).

F1/F2/F3 were assigned to one bounded remediation generation (TDD, failing
oracles first) after which the resulting SHA is re-certified from frozen.

Certification items that **PASSED** and must not regress: `tests/gate0` 736/0;
green at every revision from the approved base; protected-symbol AST pin
(`a32f8609…`) and the eight-key `PROHIBITED` tuple; the 7 frozen blobs and 8
refs; empty frozen-surface diff versus the approved base; no vendor hostname;
the plan unedited since approval; all seven named false-PASS routes denied;
no real socket or probe-entrypoint execution; `C12 = NOT_OBSERVED`; Stage B
`NEEDS_WORK`; no promotion.

### Remediation generation 1 — disposition INTEGRATED (`f6231de`)

One bounded remediation lane (TDD, failing oracle first) closed F1/F2/F3 in
`f6231de337ff8dd99fff53efdacd1899f958d649`, touching exactly three files:
`src/gate0/feasibility/macos_stage_b_verdict.py`,
`scripts/verify-stage-b-sandbox.py`,
`tests/gate0/unit/test_macos_stage_b_v2_attribution_binding.py` (+19 oracles).

Main-agent verification (independent of the lane's own report), through the real
CLI with the repo's own fixtures:

| Case | Observed |
|---|---|
| F1 certifier case (row window `12:00:00.000000–12:00:00.100000`, record `12:00:00.900000`) | exit **20**, `NEEDS_WORK`, `failure_code=ATTRIBUTION_RECORD_OUTSIDE_WINDOW`, `failing_predicate=C12`, `c12_pass_eligible=false`, no traceback |
| F1 control (record inside **both** windows) | exit **0**, `PASS`, `c12_pass_eligible=true` |
| F2 (non-string `verbatim_line`) | exit **20**, no traceback (was exit 1 + `TypeError`) |
| F3(a) missing declared capture ref + good `--os-evidence-capture` | exit **20**, `BLOCKED:EVIDENCE_REFERENCE_BINDING_VIOLATION:OS_EVIDENCE_REFERENCE_MISMATCH:declared=…|supplied=…` |
| F3(b) flag pointing at other evidence | exit **20**, no PASS |
| F3(c) PASS control | exit **0**; evidence block echoes resolved `path`, `capture_digest`/`artifact_digest`, `status=USED` and `reference_binding=MATCHED` |

Also re-verified by the main agent: changed paths are exactly the three owned
files; the approved plan blob is unmodified; the shared-contract / registry /
entitlement-renderer / signing-Swift surfaces diff empty against
`0ed4ae84`; the protected-symbol AST pin passes; `tests/gate0` = **755 passed**;
no pre-existing oracle was deleted (the only deletions are in-place rewrites of
`_write_case`, `_run_cli` and `_load_v2_evidence`).

Carried to the certifier as an explicit question: the F1 case keeps C13 closure
`SATISFIED` (its §7.1 item 6 component is the capture-admissible OS denial) so
the §10.2 row-window falsifier is named at C12 — required by the frozen
C13→C12 precedence in order to surface `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` as
the top-level code rather than collapsing it into `STAGE_FIDELITY_VIOLATION`.
Raw OS records carry only a wall-clock `timestamp`, so the admitted record is
bounded on that axis; the declared window's monotonic bounds remain required to
be contained by the capture window. F5 (this ledger's status table) was fixed
separately in `9f860b4`.

## Disclosed orchestration deviation — subagent model policy (AGENTS.md §21)

`AGENTS.md` rule 21 requires every subagent spawned for this repository to have a
**VERIFIED EFFECTIVE** model of `gpt-5.6-luna` with reasoning effort `medium`
("Luna Medium"), and directs that a child not be spawned when the effective
model/reasoning cannot be verified.

This run was executed under the DeepSeek Harness (DSH) Web session. The harness's
delegation tools (`subagent`, `subagent_fork`) expose **no** `model` or
`reasoning_effort` override field, and no repository-local default, runtime
config, or inheritance metadata surface was available to verify an effective
child model. The controller session model is `deepseek-v4-flash`. Every
implementer, reviewer, and certifier lane in this run was therefore spawned
**without** a verified effective Luna Medium model.

- **Status:** the rule-21 precondition was **not** satisfiable in this harness; it
  is disclosed here rather than silently asserted as met.
- **Mitigation actually applied:** independent lanes were given disjoint
  read/write scopes, every child was required to reproduce findings from a frozen
  SHA with raw command output, and every child's claims were re-verified by the
  main agent through the real CLI before acceptance (see the remediation
  disposition above). No child's report was accepted on narrative alone.
- **Action required from the owner:** this deviation is a policy matter that only
  direct owner authority can waive or remedy (for example by re-running the
  certification lanes in a harness that exposes a verifiable Luna Medium child).
  It does **not** itself change any Gate-0 security or evidence property, and no
  Phase-A or Task-9 authorization is implied by it.

## Phase-A certification wave 2 — three independent lanes from frozen `f6231de`

Per the repository convergence policy, three independent certifier lanes ran in
parallel from the same frozen source SHA `f6231de337ff8dd99fff53efdacd1899f958d649`
(docs HEAD `1aa8518`). Lane memos:
`lanes/certifier-a-f1-adversarial.md`, `lanes/certifier-b-regression.md`,
`lanes/certifier-c-phase-a.md`. Dispositions: **INTEGRATED** (evidence retained;
findings carried into remediation generation 2).

| Lane | Verdict | Substance |
|---|---|---|
| A — adversarial falsifier (F1/attribution window) | **NOT_CERTIFIED** | Re-opened F1 by deleting two keys: a schema-legal **monotonic-only** `attribution_window` (monotonic pair + `boot_id`, no `started_at`/`finished_at`) still yields exit 0 / `PASS` / `c12_pass_eligible true` with the record at `12:00:00.900000`. Medium findings: worker-receipt namespace not cross-checked (A5); repeatability comparison ignores wall-clock presence. Judged the C13-`SATISFIED`-while-C12-`NOT_OBSERVED` reporting **defensible, not a mis-report**, subject to owner ratification of the capture-level reading of §7.1 item 6. |
| B — regression + closure integrity | **CERTIFIED** | Pre/post `git archive` comparison of `9f860b4` vs `f6231de` with identical fixtures: all seven previously closed false-PASS routes byte-identical and still denied; the only behavioural change is the intended F1 flip. Protected AST digest independently recomputed = `a32f8609…`. Suite green under a socket/probe-entrypoint audit hook. Independently reported the **same** monotonic-only hole as residual **R1 (Important)** — two lanes converged on it. Test-quality defect: two F1 oracles are duplicates (effective new coverage 18, not 19). |
| C — whole-Phase-A | **NOT_CERTIFIED** | Every security/evidence property PASSED (authorization boundary, plan integrity, task scope, verdict truthfulness, frozen surfaces, no live execution — suite green under an out-of-repo socket/DNS/`os.exec`/probe-entrypoint guard). One **disclosure** blocker: the plan's Task-7/10A oracle `test_phase_a_outcome_is_needs_work_because_c15_is_not_observed` was renamed to `..._because_c13_is_not_observed` in `d733890` and the substitution was not disclosed. Also found ledger accuracy defects (see D4 below) and a stale `COORDINATOR_STATE.md` frontier. |

Main-agent adjudication (independently reproduced, not accepted on narrative):

- **Blocker 1 (code, blocking).** Reproduced by the main agent through the real
  CLI: monotonic-only window + record at `12:00:00.900000` → `exit 0`, `PASS`,
  `c12_pass_eligible True`. Root cause: `_window_binding_holds` returns `True`
  when both wall-clock fields are `None`, and `_row_bounded_selection_window`
  then returns `None`, which `_select_candidate` reads as "not bound" and falls
  back to the capture-window selection. Because `RawOsRecord` carries only a
  wall-clock `timestamp`, a wall-clock-less declared window is structurally
  incapable of bounding the admitted record and must fail closed. Assigned to
  remediation generation 2.
- **Blocker 2 (disclosure, blocking).** Verified by direct inspection: the plan
  (Task 7 Step 1, plan line ~1186) names the oracle
  `test_phase_a_outcome_is_needs_work_because_c15_is_not_observed` and asserts
  `failing_predicate == "C15"`; `git log -S` shows `b65a209` added it and
  `d733890` replaced it with the C13 variant. The implementation is
  **spec-correct** — spec §15.1 and plan §4.1 both fix C13 before C15, and once
  C13 binds C8–C12 (§7.1 item 6) the honest first failure without a live capture
  is C13 — and coverage was preserved by a new oracle,
  `test_c15_is_the_first_failure_when_the_c12_capture_is_admissible`. The defect
  is that plan-conformance substitution and ledger-accuracy corrections were not
  disclosed, and this ledger had claimed "no committed test was deleted or
  weakened". Remediated by documentation only.
- **Findings F-C (Medium, A5 worker-namespace cross-check), F-D (Medium,
  repeatability wall-clock presence parity), F-B (Low, unmemoized double read)
  and the duplicate-oracle test defect** were assigned to the same generation as
  the union pass, per the repository's one-remediation-pass convergence rule.

This is remediation generation 2 of the policy maximum of 2. If material
blockers survive it, the phase stops at its `NEEDS_WORK` verdict rather than
entering an unbounded loop.

### Remediation generation 2 — disposition INTEGRATED (`b3a177b`)

The final authorized generation (2 of the policy maximum of 2) closed the union
of blockers from certification wave 2 in
`b3a177b` (three source files; +14 oracles, −1 duplicate; `tests/gate0`
755 → **769 passed**).

Main-agent verification, again independently through the real CLI:

| Case | Observed |
|---|---|
| Blocker 1: monotonic-only `attribution_window` + record at `12:00:00.900000` | exit **20**, `NEEDS_WORK`, `failure_code=ATTRIBUTION_WINDOW_MISSING`, `failing_predicate=C12`, `c12_pass_eligible=false` (was exit 0 / PASS) |
| Control: wall-clock-bounded, record inside both windows | exit **0**, `PASS`, `c12_pass_eligible=true` |
| Control: row window equal to the capture window | exit **0**, `PASS`, `c12_pass_eligible=true` |
| F-C: declared embedded worker row disagreeing with the outer row | exit **20**, `ATTRIBUTION_LINKAGE_BROKEN`, C12 |
| F-C control: declared embedded worker row agreeing (helper and exact post-write copy) | exit **0**, `PASS` |
| F-B: stateful `attribution_window` Mapping | fails closed (`ATTRIBUTION_RECORD_OUTSIDE_WINDOW`) |
| F-D: `--repeat-receipt` bounded vs monotonic-only | exit **20**, `REPEATABILITY_MISMATCH:…wall_clock_presence`; value-only difference still repeatable |

Also re-verified: changed paths are exactly the three owned files; plan blob
unmodified; shared-contract / registry / entitlement-renderer / signing-Swift
surfaces diff empty versus `0ed4ae84`; protected-symbol AST pin passes;
`macos_stage_b_network.py` untouched; the 65-test attribution-binding file green
(seven previously closed routes still denied); the duplicate oracle is gone.

### D4 — disclosed plan-conformance deviation (was certifier C's blocking item)

The frozen plan's Task 7 Step 1 defines the Phase-A outcome oracle
`test_phase_a_outcome_is_needs_work_because_c15_is_not_observed` asserting
`failing_predicate == "C15"`, and Task 10A Step 2 runs that exact node id.
`b65a209` added it; `d733890` replaced it with
`test_phase_a_outcome_is_needs_work_because_c13_is_not_observed` asserting
`failing_predicate == "C13"` and `failure_code == "C13_NOT_OBSERVED"`. The
substitution was **not disclosed** in this ledger, which had claimed no committed
test was deleted or weakened. Verified directly by the main agent
(`git log -S` plus inspection of both bodies).

The substitution is **spec-correct**: spec §15.1 and plan §4.1 both fix C13
before C15, and once C13 binds C8–C12 (§7.1 item 6) the honest first failure
without a live capture is C13, not C15. Coverage was preserved by the added
oracle `test_c15_is_the_first_failure_when_the_c12_capture_is_admissible`. The
residual defect was disclosure and ledger accuracy, both now corrected — no code
change is required, but the plan text and the implementation remain textually
divergent and the owner may prefer to record the plan step as superseded.

### Accuracy corrections to this ledger

- Task 8 `GREEN` was recorded as "736 passed" for `636c8d0`; verified by
  `git archive` collection, the true figure is **704** at `636c8d0` (736 belongs
  to the later `6d5512b` frontier).
- "all 17 commits from the approved base are green" — the true count is **18**
  commits to `f6231de` (15 to the `6d5512b` frontier); every one is green.
  Corrected at the Task 10A section above.

### Residuals carried forward (not blockers, all fail-closed)

- **R-worker (from F-C).** A `worker_receipt` that declares *no* hostname
  namespace at all is not treated as a disagreement, because the v2 validator
  does not require the worker subreceipt to carry a `network.probes` hostname
  row. A *declared but contradictory* worker row can no longer pass; an *absent*
  one is simply not cross-checked. This is a weaker binding, not a fail-open
  regression (it is strictly stronger than the pre-`b3a177b` behaviour), and
  closing it needs a contract/schema decision outside this phase's ownership.
- **F-B.** The double-read is fixed by snapshotting, but the underlying
  engine-API exposure to a stateful `Mapping` was only reachable programmatically
  and never through JSON.
- **F-D.** Enforced at the certification surface
  (`scripts/verify-stage-b-sandbox.py --repeat-receipt`), not inside
  `compare_stage_b_v2_receipts`; a caller of the contract function directly
  still sees the old comparison semantics.
- **Ledger/CLI path.** The v1 CLI path returns exit 0 regardless of status
  (pre-existing; `--repeat-receipt` and the v2 path return 0 only on PASS).
- **Top-level v2 closure.** The receipt object has no `additionalProperties:
  false` at its top level, so a producer-authored `derived` block is accepted
  and ignored; it cannot produce a PASS.
- The previously recorded I4, I6, I7 and the T8 residual disclosure stand
  unchanged.

## Phase-A certification wave 3 — closing certification of `b3a177b` (all lanes CERTIFIED)

Three independent lanes re-certified the frozen source SHA
`b3a177b` (docs frontier `55775fb`). Memos:
`lanes/certifier-a-wave3-f1-adversarial.md`,
`lanes/certifier-b-wave3-regression.md`,
`lanes/certifier-c-wave3-phase-a.md`. Dispositions: all three **INTEGRATED**.

| Lane | Verdict | Substance |
|---|---|---|
| A — adversarial falsifier | **CERTIFIED** | No fail-open and no over-blocking. The monotonic-only re-opening is closed (exit 20 / `ATTRIBUTION_WINDOW_MISSING` / C12). A 23-shape window matrix (CLI + engine), a 3 000-iteration engine fuzz (39 PASSes, 0 invariant violations), a 200-iteration CLI fuzz, stateful-`Mapping` attacks on the row and the `probes` level, and direct engine/CLI entrypoints all produced **zero** PASSes with an unattributable record. 13/13 legitimate windows still PASS. The F-C absent-namespace residual was judged an acceptable weaker cross-check, **not** a fail-open. The C13-`SATISFIED`-while-C12-`NOT_OBSERVED` reporting was judged **defensible**, subject to owner ratification of the capture-level reading of §7.1 item 6. |
| B — regression + closure integrity | **CERTIFIED** | All seven previously closed routes still denied (raw exit codes). A `git archive` pre/post comparison of `f6231de` vs `b3a177b` over a 74-mutation single-field sweep found **73/74 byte-identical**, every difference being an intended fix except one minor precedence deviation (R-B1). Pinned AST digest independently recomputed; `macos_stage_b_network.py` blob unchanged; test integrity honest (`32→51→65`); **769 passed**; frozen surfaces empty; suite green under an audit guard with 11/11 positive controls blocked and an empty violation log. |
| C — whole-Phase-A | **CERTIFIED** | All nine items PASS: authorization boundary (suite green under an out-of-repo socket/DNS/`os.exec`/probe-entrypoint guard with zero events), plan integrity (blob `45dd8ce3…`, empty diff), task scope, verdict truthfulness, full suite (769/0, and **all 22 revisions green**: 242 → 704 → 736 → 755 → 769), workspace verifier (only the three pre-existing failures, secret scan passing), evidence discipline, deviations (I4/I6/I7 real and fail-closed, T8 and all four new residuals disclosed, **no undisclosed deviation**), and durability. |

Main-agent verification of the closing corrections: `git rev-list --count`
independently confirmed 15 commits to `6d5512b`, 18 to `f6231de` and **21** to
`b3a177b`; the three documentation corrections C requested have been applied.

### Residuals recorded at Phase-A close (all fail-closed, none blocking)

- **R-B1 (Minor, regression-class but fail-closed).** When a bound declared window
  with the record outside it coincides with a duplicated execution id, the
  reported code changes from `EXECUTION_IDENTITY_NOT_DISTINCT` to
  `ATTRIBUTION_RECORD_OUTSIDE_WINDOW`. Exit code, verdict and eligibility are
  identical (exit 20, `NEEDS_WORK`, `c12_pass_eligible false`) at both revisions;
  only the named diagnostic differs, and the in-code "behaviour-preserving"
  comment is inaccurate for this multi-falsifier case.
- **R1 (Low, pre-existing).** `--repeat-receipt` never certifies the *second* v2
  receipt (unlike the v1 branch), so §16's "divergent derived states" and plan
  Task 8 Step 4 are not enforced at the CLI for v2.
- **R2 (Low, reporting tension, pre-existing).** Disjoint-window and
  PID-mismatch cases report `derived.observed_stage = RESOLVER_SUPPORT`,
  `stage_fidelity = "OK"` and `rows.hostname = APP_SANDBOX/DENIED` while
  `predicates.C12 = NOT_OBSERVED`. The verdict is correct; only the intermediate
  reporting is in tension with §10.6/§15.4.
- **R3 / F-C (Informational).** The worker-hostname cross-check only fires when
  the worker subreceipt *declares* a hostname row; `assemble_stage_b_v2_receipt`
  cannot emit one without it, and on the official producer path the outer and
  worker `probes` objects are the same object, so the check is vacuous on that
  path and bypassable by post-assembly deletion. It is weak tamper-evidence, not
  a strong control; attribution still rests on the digest-verified capture plus
  the declared window.
- **R-B2 (Low).** `--repeat-receipt` wall-clock presence parity does not catch a
  present-but-inverted pair.
- **R-B4 / F-B (Low).** The row snapshot is not applied at the CLI
  `_load_v2_evidence` boundary; the stateful-`Mapping` exposure is
  engine-API-only and unreachable from JSON.
- Previously recorded I4, I6, I7 and the T8 residual disclosure stand unchanged.

### Phase-A close

Certified subject: **`b3a177b`** (docs closeout frontier `55775fb`). Phase A
(Tasks 1–8 plus closeout 10A) is implemented, reviewed over three certification
waves and two remediation generations, and now **CERTIFIED** by three
independent lanes with no blocking findings. **Task 9 remains NOT executed and
NOT authorized**; 10B not performed; no live signed probe, no `CERTIFIED_CANDIDATE_SHA`,
no Gate promotion, `C12 = NOT_OBSERVED`, Stage B `NEEDS_WORK`, maturity
`M3_SYNTHETIC_READY`.

---

# TASK 9 — OWNER-AUTHORIZED LIVE-SYNTHETIC EXECUTION

## Owner authorization received

Direct owner authorization for Gate-0 C² **Task 9** (live-synthetic signed App-Sandbox
hostname/resolver probe) and Task 10B was received, addressed to the existing active Gate-0
writer. It explicitly authorizes both the remaining Task-9 implementation work and the
bounded live-synthetic run, within stated safety boundaries that exclude any real
provider/vendor hostname, provider credentials or transport, cloud inference, protected or
scored media, model download/change, MPS/CUDA, entitlement or signing widening, Network
Extension/system filtering, Issue #17, shared-contract changes, canonical-main writes, Gate
promotion, and archive/editing work. A successful forbidden connection and any
`transmitted_bytes > 0` are stated security failures, not retryable conditions.

Gate-0 state on receipt: `controller/gate0/portfolio-v1` @
`3ce77b41a4ebb935975b4a6bbbdc4e90fde012d7` (local == remote). Certified Phase-A substantive
candidate `b3a177be68bfc328f2fa2ce77e95d860715f2775`, confirmed an ancestor of HEAD.

## Owner Ruling A — Phase-A acceptance

The owner accepted the Phase-A certification of frozen substantive candidate `b3a177b` for
the limited meaning actually certified: Tasks 1–8 implementation, Phase-A decision logic and
fail-closed behaviour, **no** Stage-B PASS, **no** live C12 observation, **no** Gate
promotion, maturity `M3_SYNTHETIC_READY`. The documentation closeout SHA `3ce77b41` is
recorded as **not** a new substantive certification candidate.

## Owner Ruling B — D4 ratified as a spec-correct execution deviation

The owner ratified **D4** (recorded earlier in this ledger) as a **spec-correct execution
deviation** and ruled the implementation behaviour authoritative, because the governing C²
specification precedence controls, plan §4.1 itself orders C13 before C15, and the
implementation preserves a separate oracle proving C15 is first once the C13 prerequisites
are actually satisfied.

Consequences recorded durably:

- The frozen historical implementation plan is **not** rewritten. D4 stands as a disclosed
  and now owner-ratified supersession of the plan's Task-7/10A oracle *text*, not of the
  plan's normative precedence, which the implementation follows.
- No Phase-A source recertification is required by this ruling.

## Owner Ruling C — AGENTS.md rule 21 interpretation

The owner ruled that **no waiver is required** for the completed DeepSeek Harness
certification lanes solely because their reported child model was `deepseek-v4-flash`:

- AGENTS.md rule 21 applies literally to "every **Codex** subagent" and does not impose the
  Luna-Medium requirement on separate-context children spawned by DeepSeek Harness.
- The approved DeepSeek Harness Four-Gate Executor Amendment makes DeepSeek Harness the
  preferred active Gate executor and defines its own child-delegation policy
  (amendment §6) without imposing Codex's Luna-Medium model rule; amendment §10 also keeps
  evidence and authorization invariants unchanged.
- Therefore genuine DeepSeek Harness children are not rejected under rule 21, and no
  Luna-Medium re-certification is required solely for that reason.
- **Condition retained:** if evidence later shows that any purported Harness lane was in fact
  spawned through the Codex subagent facility, that individual lane must be treated as
  non-compliant and cannot be counted without separate resolution.

The earlier "disclosed orchestration deviation — subagent model policy" section of this
ledger is superseded in its *conclusion* by this ruling; its factual observation (that the
Harness delegation tools exposed no model override and the controller session model was
`deepseek-v4-flash`) remains accurate and is retained.

## Canonical-main reconciliation (pre-Task-9)

`git fetch --prune origin` performed. Result:

- `origin/main` = `d7ad5a66dec14524de330384fba981b90d62e069` — identical to the SHA the owner
  stated. The known `b7ded2ee → d7ad5a66` delta is **documentation-only**: 3 files
  (`docs/audits/2026-09-13-portfolio-state-reconciliation-after-gate2-m3.md`,
  `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`,
  `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`).
- Authority documents read directly from `origin/main`: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
  (blob `204386547bf15f2ee17c45f3419f76f0daf9bab1`),
  `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` (blob `30e9a1f62fbe28238e60852c48634cd799be26a0`),
  `docs/project/STATE_MAINTENANCE_PROTOCOL.md` (blob `9272730e89109fb2588b610b4b229b972de35b6c`),
  `docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md`
  (blob `24b7e1cf3f75bae8428b420e01bd620a3c353686`),
  `docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md`
  (blob `b5228f3a324c30c18e3d47f4e0296a1fb194ec54`),
  `docs/portfolio/portfolio-v1/resource-policy-v2.yaml`
  (blob `7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c`).
- **Canonical-contract blob verified identical on both sides:**
  `docs/architecture/CANONICAL_CONTRACTS.md` = `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` on
  `origin/main` and on the Gate-0 branch. `git diff --name-only HEAD origin/main -- docs/architecture
  schemas/gate0/registry.json` is empty: **no divergent shared-contract or Gate-0 security
  change**.
- The portfolio handoff is a **dated snapshot** and is stale for Gate 0: it still records Gate 0
  at `0ed4ae84` with `STAGE_B_C2_IMPLEMENTATION_PLAN_REVISION_AWAITING_OWNER_APPROVAL` and
  describes Phase A and Task 9 as unauthorized. The Gate-0 branch has since completed and
  certified Phase A. Per the owner's instruction, explicit current owner authorization plus
  freshly verified Gate-0 branch evidence controls where the mutable handoff is stale.
- **Reconciliation disposition: PROCEED.** No shared contract, Gate-0 security architecture,
  resource authority, or execution authority changed incompatibly. Canonical main was read
  only; it was not merged, rebased, or written.

## Spec clarification applied before Task 9

Owner-authorized, documentation-only §7.1 item-6 clarification:

- **Clarification commit SHA:** `f82e8b5a849aa1f20e6183bb5f5115419bc422f1`
- **Resulting spec revision:** 4
- **Resulting spec blob SHA:** `0cafa7428378589f332334af06a74ff076d6a7b2`
- Previous revision-3 blob `b2d282dd12b032d39f3da1cba9b569e57cfa9738` @ `71fd8dc0…` preserved
  in the revision history.
- Diff is documentation-only (one file, +49/−2); Phase-A source is byte-identical to the
  certified candidate `b3a177b`; no architecture review or Phase-A source recertification is
  required by the owner's terms.

## Task-9 live-run feasibility — decisive technical prerequisite (main-agent verified)

Before any live activity the main agent established, from source and from the
host, whether the authorized live attempt can physically execute. It cannot,
within the authorized boundaries.

**The worker cannot persist a receipt without the Stage-A arm.** The dedicated
child's host process unconditionally calls `run_stage_a(...)` at
`src/gate0/feasibility/macos_stage_b_worker.py:595-600`, *after* the hostname
attempt, and only then writes `worker.json` (`:610-611`). Any failure raises, the
worker process exits non-zero, and the signed app converts that into
`SIGNED_APP_FAILED` (`ChildLauncher.swift:44`,
`scripts/stage-b-signed-controller.py:157-158`). There is no path that reaches a
persisted receipt while Stage-A fails.

**The Stage-A prerequisites are absent, and obtaining them is outside the
authorization.** Verified directly on the host:

| Prerequisite | Observed state |
|---|---|
| ML stack (`torch`, `transformers`, `PIL`, `safetensors`, `numpy`) | **MISSING from both** `.venv-gate0` (3.11.9) and `.venv` (3.14.7) |
| Model weights (`model.safetensors` + processor files) | **absent**; `config/gate0/default.json` records `model_identity: "NOT_OBSERVED"`, `weights_digest: null` |
| Synthetic media inside `synthetic_root` | **absent** from the worktree |
| `ffmpeg` / `ffprobe` readable *inside* the sandbox | present on the host, but `/opt/homebrew/bin` and the ffmpeg Cellar dylib closure lie **outside** the signed bundle's read-only entitlements, and the bundle grants read-only only to the repo root, `src/`, and the mpg123/zstd lib dirs |
| `expected_weights_sha256` | defaults to `""`, which cannot match a real digest |

Acquiring the model would require a **model download** and the ML stack would
require a **dependency install**; making ffmpeg usable would require
re-rendering and re-signing the bundle, i.e. **entitlement/signing widening**.
All three are expressly excluded by the Task-9 authorization. The main agent did
**not** perform any of them.

**Positive result recorded.** The signed bundle itself was built and signed
successfully with the existing authorized runner and the host's valid Apple
Development identity, and its entitlement inventory now satisfies the previously
`NOT_OBSERVED` C07 check (`com.apple.security.app-sandbox` true, no network
client/server entitlement). That is a genuine new Gate-0 observation and is
recorded with the generated target-safety artifact. It does not, by itself,
enable the live attempt.

**Consequence.** Per the owner's instruction, because a required technical
prerequisite prevents the live attempt, the hostname attempt was **NOT run** and
the correct disposition is `GOAL_BLOCKED_TECHNICAL`. Target safety was not
weakened and no PASS was manufactured. The authorized Task-9 *implementation*
work (plan Steps 1–3) remains genuine READY work and is completed separately.

## Task-9 implementation — completed and reviewed

| Item | Value |
|---|---|
| Task-9 implementation candidate SHA (pre-review) | `237face40b977cd92e455c2de25d779f3999a3b7` |
| Task-9 implementation candidate SHA (post-review fixes) | `2b9be1cffb33a23b2b4987f0af4195f04bd9700e` |
| Independent review disposition | **APPROVED_WITH_CONCERNS** (scope, v2 assembly, gating, target-safety artifact and no-overclaim all PASS) |
| Review findings closed | D1 (inadmissible wall-clock window now yields the explicit NOT_OBSERVED document instead of crashing) and the producer half of D2 (the controller refuses a non-`SUCCEEDED` worker status or drifted immutable identity) |
| Tests | `tests/gate0`: **794 passed, 2 deselected**; the two `requires_signed_app` live nodes are deselected and selectable only by `--run-signed-app` |
| Files touched | `scripts/stage-b-signed-controller.py`, `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py`, `tests/gate0/conftest.py` (additive selection hooks only), `tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json`, the target-safety artifact, `docs/gate0/macos-stage-b-c2-v2-receipt.md` |

`tests/gate0/conftest.py` received only additive `pytest_addoption` / marker /
deselect hooks. This deviates from the lane's declared write scope and is
dispositioned **INTEGRATED**: the repository has no `__init__.py`, so a second
`conftest.py` resolves to the same module name and displaced the shared fixture
module (three unit tests failed collection with `AttributeError: module
'conftest' has no attribute 'LITERAL'`); the hooks were therefore correctly
placed in the single existing conftest, the diff is additive only, and the main
agent independently verified the full suite green and the two live nodes still
deselected.

## Target safety — a genuine advance

The signed App-Sandbox bundle was built and signed with the existing authorized
runner (`scripts/stage-b-build-app.sh`) and the host's valid Apple Development
identity, after first building the Swift product explicitly — the frozen build
script's `swift build --show-bin-path` prints the path without building, so a
prior explicit `swift build -c release --package-path macos/stage_b` is
required. The bundle is `valid on disk` and `satisfies its Designated
Requirement`.

Two checks that were `NOT_OBSERVED` in the Phase-A artifact are now `PASS`:

- **C07_entitlement_inventory** — the signed bundle's entitlement inventory is
  now inspectable (`codesign -d --entitlements :-`): `com.apple.security.app-sandbox`
  true, and **no** `network.client` / `network.server` entitlement. This is the
  observation Phase A recorded as `SIGNED_BUNDLE_NOT_PRESENT`.
- **C04_probe_call_site** — the dedicated call site
  (`src/gate0/feasibility/macos_stage_b_network.py`) contains the synthetic
  literal exactly once.

All eight pinned checks are therefore `PASS` and `derive_target_safety_state(...)`
returns **VALIDATED** for the declared literal, ruleset version, run
configuration digest, receipt schema version, current bindings and the signed
entitlement inventory. The artifact remains `artifact_role = VALIDATION_ATTEMPT`
and its digest recomputes; the independent reviewer confirmed the entitlement
inventory is byte-identical to the live `codesign` output and that the state
degrades correctly to `STALE`/`NOT_OBSERVED` when any input is wrong. **This is
target safety only — it is not a Stage-B PASS and does not enable one.**

## Task 9 live probe — NOT EXECUTED

The live synthetic signed App-Sandbox hostname/resolver probe was **not run**.
The reason is a required technical prerequisite, established before any live
activity and recorded above under "Task-9 live-run feasibility": the worker's
unconditional `run_stage_a` call cannot succeed because the model weights, the
ML stack (`torch`, `transformers`, `PIL`, `safetensors`, `numpy` — absent from
both venvs) and the synthetic media are all missing, and `ffmpeg`/`ffprobe` lie
outside the signed bundle's read entitlements. Acquiring the model would require
a **model download**, the ML stack a **dependency install**, and ffmpeg
availability an **entitlement/signing widening** — each expressly excluded by
the Task-9 authorization. None was performed.

No hostname attempt, no probe entrypoint execution, no provider transport, no
entitlement or signing widening, and no model or dependency acquisition
occurred. No `PASS` is claimed anywhere.

## Disclosed forward blockers requiring separate owner authorization

Both live in `src/gate0/**`, which the Task-9 authorization does not open. They
are recorded, not worked around.

- **B1 — verifier-side D2 (false-PASS route).** The v2 verdict engine never reads
  the embedded `worker_receipt.status` or its immutable identity, so a
  schema-valid hand-built receipt with `worker_receipt.status = "NEEDS_WORK"` and
  `immutable_identity_before != immutable_identity_after` can still derive
  `PASS`. The producer-side half is closed in `2b9be1c`; the authoritative half
  needs a predicate in `derive_stage_b_v2_verdict` immediately after
  `required_fields`, reading the **embedded** subreceipt, with the two new codes
  added to `FAILURE_CODES`. Currently unreachable end to end only because of B2.
- **B2 — the worker cannot declare a satisfying stage.** The production worker
  hardcodes `denied_stage = "NOT_OBSERVED"` on the hostname row
  (`src/gate0/feasibility/macos_stage_b_worker.py:466,514`), while spec §14/S2
  requires the declared stage to equal the verifier-derived observed stage. A
  live run would therefore derive `STAGE_FIDELITY_VIOLATION` and C12 could never
  be eligible even with perfect OS evidence. Fixing it needs an owner ruling on
  which component may declare `denied_stage`, plus a change in `src/gate0/**`.
- **B3 — Stage-A prerequisites** (for any future live attempt): model weights,
  ML dependencies and synthetic media must exist and be authorized, and
  `ffmpeg`/`ffprobe` must be reachable inside the sandbox, which today would
  require an entitlement re-render and re-sign.

## Task 10B — Stage-B run closeout

No Stage-B run occurred, so Task 10B records the absence of a run rather than a
run outcome.

- **Stage-B disposition: `NEEDS_WORK`** — unchanged from the Phase-A close.
- **`C12 = NOT_OBSERVED`** — no live observation exists.
- **`C15 = VALIDATED`** for the declared configuration (new, offline).
- **No Stage-B `CERTIFIED_CANDIDATE_SHA`.** The substantive freezer for this
  phase is the Task-9 implementation candidate `2b9be1c`; it is an
  *implementation* candidate, not a Stage-B evidence candidate, and must not be
  read as a Stage-B certification.
- **No Gate promotion**, maturity remains `M3_SYNTHETIC_READY`, canonical main
  was not written or merged, and no historical receipt was modified.
- **Terminal disposition: `GOAL_BLOCKED_TECHNICAL`** — a required technical
  prerequisite (B3, with B1/B2 recorded) prevents the live attempt, and the
  owner's instruction is to stop rather than widen anything to obtain a run.

---

# B1/B2/B3 ARCHITECTURE REVIEW (design-only)

Direct owner authorization was received for an **architecture/design review only** of three
newly observed Stage-B blockers. No implementation, live probe, model download, dependency
install, or entitlement/signing widening was authorized or performed, and `src/`, `scripts/`,
`schemas/`, `tests/`, `macos/` and runtime configuration were **not modified**.

Frozen review SHA: `bf71a677486c80a4332c1a0d86d399e6efa6fc8b`.

**Reproductions (controller-run, from the frozen source):**

- **B1** — a schema-valid v2 receipt whose embedded `worker_receipt.status = "NEEDS_WORK"`, or
  whose `immutable_identity_before != immutable_identity_after`, still derives **PASS**. The
  engine reads `worker_receipt["status"]` zero times. The producer-side guard exists; the
  authoritative verifier has no matching obligation.
- **B2** — the worker hardcodes `denied_stage = "NOT_OBSERVED"`
  (`macos_stage_b_worker.py:466,514`) while S2 requires the declared value to equal the
  verifier-DERIVED `observed_stage`; a real `RESOLVER_SUPPORT` capture therefore yields
  `STAGE_FIDELITY_VIOLATION` and **C12 is unreachable from any production worker receipt**.
  Decisive new evidence: the OS-evidence instrument is host-side only and forbidden from the
  worker, so the worker *cannot* honestly measure the stage; every v2 fixture already declares
  `RESOLVER_SUPPORT`; and §16 already treats the field as a stored constant.
- **B3** — the worker unconditionally calls `run_stage_a(...)` before persisting `worker.json`,
  so the live Stage-B evidence experiment depends on absent ML/model/media/ffmpeg prerequisites
  that the verdict engine never reads.

**Classification:** B1 and B3 are **implementation/interface defects**; B2 is a **specification
ambiguity** requiring a v2 semantic clarification, not a new schema version. **No C²
reconsideration trigger fires and the C² architecture is not reopened.**

**Deliverable:** `docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review.md` — three
coherent packages, with **PACKAGE 1** recommended: verifier worker-integrity fold-in at the
existing structural precedence positions; declared pre-attempt stage semantics with a bounded
producer conformance fix; a Python-only Stage-B network-evidence mode that needs no Swift change
and no re-sign; and a durable run-config snapshot. Shared-contract ruling:
`SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` (neither canonical contract names any affected field).

Also recorded in that document, as the same class of defect and newly observed during this
review: the v2 path does not verify `child_inheritance` at all, and it dropped the v1 filesystem,
lifecycle and `prohibited_actions` security closure.

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` —
`STAGE_B_C2_B1_B2_B3_ARCHITECTURE_DESIGN_AWAITING_OWNER_APPROVAL`. No implementation plan may be
written until the owner approves the design.


---

# PACKAGE 1+ ARCHITECTURE REVIEW - REVISION 2 (design-only)

Owner/coordinator accepted the core direction of Package 1 in principle and required a design
revision incorporating the v2 evidence-coverage gaps as **mandatory** closure. Design-only: no
implementation, no spec edit, no live probe, no model/dependency acquisition, no signing or
entitlement widening, and no change to `src/`, `scripts/`, `schemas/`, `tests/` or `macos/`.

Deliverable: `docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review-revision-2.md`.

**Three material conclusions that change the design:**

1. **The v2 verifier's omissions are worse than reported.** Independently reproduced: the engine
   reads `child_inheritance`, `filesystem`, `lifecycle` and `prohibited_actions` zero times each,
   and a receipt with **all eight prohibited actions set `true`** is structurally valid and derives
   **PASS** (CLI exit 0). Spec 17 R5 is therefore empirically violated on the v2 path, and the
   shipped v2 PASS fixture carries `lifecycle {}`, `prohibited_actions {}` and an empty
   `filesystem.deny`. These are already-normative obligations the v2 verifier fails to enforce -
   the verifier is buggy, not the semantics insufficient.
2. **Execution Mode B (digest-bound sidecar) is not honestly implementable.** The runner config is
   closed by exact-set equality, the launcher passes only `--config`, and the environment is not
   merged - so a non-config mode can only be found by convention, i.e. a forbidden hidden selector;
   and nothing prevents in-sandbox substitution. **Mode A (explicit `RunnerConfig.execution_mode`)**
   is adopted. This **withdraws revision 1's "Python-only, no `macos/` change" recommendation** as
   under-specified. Mode A requires a bounded Swift change, a rebuild and a **re-sign with an
   unchanged entitlement policy and unchanged signing identity** - not widening - and therefore a
   plan revision and explicit owner authorization.
3. **v3 is required.** Applying the project's own version discipline (5.3), the cumulative package
   changes required worker surface, Stage-A execution-state provenance, execution-mode provenance
   and executed-Python-source identity - the last of which **widens C1's claim** beyond the signed
   identity. A receipt satisfying every v2 requirement would be rejected under the same `.v2`
   string, so the string would no longer fix semantics. Ruling: `stage-b-app-sandbox.v3` and
   `stage-b-worker.v3`, with the v2 surfaces frozen and preserved. Revision 1's "no schema-version
   change" is withdrawn.

Also newly specified: verifier-derived environment sanitation replacing the controller's
`SATISFIED` string (allowlist closure, not a 10-name denylist); `execution_source_identity` and a
separate `verification_source_identity`; deletion of the assembler's `no_orphaned_children`
synthesis; the filesystem shape mismatch that makes the current requirement unsatisfiable; and the
target-safety validator's hard v2 lock, which forces offline regeneration.

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` -
`STAGE_B_C2_PACKAGE1_PLUS_DESIGN_AWAITING_OWNER_APPROVAL`. No implementation plan may be written
until the owner approves.


---

# OWNER RULING - PACKAGE 1+ APPROVED; GOVERNING SPECIFICATION REVISION 5 WRITTEN

Direct owner ruling approved **PACKAGE 1+** as the governing architecture direction, subject to
normative owner amendments, and authorized **governing C2 specification revision 5 only**. The
write was documentation-only: `src/`, `scripts/`, `schemas/`, `tests/`, `macos/`, entitlements,
signing configuration, target-safety artifacts and the implementation plan were not modified, and
`writing-plans` was not invoked.

**Approved architecture decisions:** `stage-b-app-sandbox.v3` / `stage-b-worker.v3` with v1 and v2
preserved historically; explicit **Mode A** (`RunnerConfig.execution_mode`, closed vocabulary, no
default, no heuristic); a bounded Swift `RunnerConfig` change with rebuild and **re-sign** that
preserves signing-identity, bundle-identifier and designated-requirement policy plus a
byte-identical rendered entitlement policy (**not** entitlement widening); **restoration of the
retained security envelope** (C4, filesystem deny closure, lifecycle closure, all eight
prohibited-action controls); **verifier-derived environment closure** replacing the producer
`SATISFIED` state; **verifier-side worker integrity** including run-id binding, status veto, positive
identity-map presence, identity stability and the all-five-row outer/worker binding; **Stage-A
provenance discrimination**; an **executed-source identity** plus a distinct verifier-source
identity; the expanded structural / precondition / scientific / terminal precedence model; and
offline regeneration of a v3-bound target-safety artifact and tracked run-evidence package before
any future live run.

**Owner amendments incorporated.** (a) **C1 is NOT widened**: C1 remains strictly the valid and
attested signed App-Sandbox identity; `execution_source_identity` is a separate required structural
provenance/binding condition and never part of C1; Package 1+ wording describing source identity as
"widening C1's claim" is superseded. (b) **The filesystem v3 shape is frozen** to the worker's typed
operation primitives with C16 deny closure (deny-root read operation, primitive
`os_permission_denied`/`errno`, retained raw evidence and bound digest, verifier-derived
boundary/outcome/closure, producer-authored boundary/outcome forbidden, no hand-authored
`{allow, deny}` composite accepted); a successful deny is a terminal security failure and a missing
observation is `NOT_OBSERVED`, never a fabricated denial. (c) **C4 is redesigned** as
verifier-derived from a primitive process-lineage and OS-boundary chain distinguishing runner→worker
from worker→dedicated-probe-child, with no producer-written `APP_SANDBOX` string granting C4.
(d) **Prohibited-action closure never requires performing the prohibited action**: `protected_media`
is derived from authorization/configuration/path-set closure and evidence, never a live read against
protected media; `issue17` and `gate_promotion` are governance conditions; `model_mutation` is
bounded by immutable identity; `mps_cuda` is mode-sensitive. (e) The disclosed
**tamper-evidence limitation is accepted** for this Gate-0 diagnostic architecture, with no new
entitlement or signing mechanism added.

**Deliverables:** the governing specification revision 5
(`docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`, Part II
sections 25-44, with the complete revision-4 record preserved in Part I) and the minimum
coordinator-state correction.

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` -
`STAGE_B_C2_SPEC_REVISION_5_WRITTEN_AWAITING_OWNER_SPEC_APPROVAL`. Stage B remains `NEEDS_WORK`,
`C12 = NOT_OBSERVED`, no Stage-B `CERTIFIED_CANDIDATE_SHA`, maturity `M3_SYNTHETIC_READY`, no Gate
promotion. No implementation plan may be written.


---

# OWNER SPEC REVIEW - REVISION 5 APPROVE_WITH_REQUIRED_CHANGES; REVISION 6 WRITTEN

The owner spec review of governing C2 specification revision 5 returned
**`APPROVE_WITH_REQUIRED_CHANGES`**. Package 1+ remains owner-approved and no architecture redesign
was required; the substantive revision-5 architecture is accepted except for **one
version-compatibility ambiguity** that had to be resolved normatively before implementation
planning, plus one purely editorial revision-history ordering defect. Only governing specification
revision 6 was authorized. Documentation-only: `src/`, `scripts/`, `schemas/`, `tests/`, `macos/`,
signing, entitlements, the target-safety artifacts and the implementation plan were not modified,
and `writing-plans` was not invoked.

**The ambiguity, reproduced from the implementation.** Revision 5 section 26 simultaneously required
that the historical v1/v2 validators and version-local outcomes remain frozen and unchanged, **and**
that a v1/v2 receipt presented to a v3-capable verifier be historical and non-promoting. Verified
against the code, these could not both hold under one interface convention: `HISTORICAL_V1_NON_PROMOTING`
exists but **no `HISTORICAL_V2_NON_PROMOTING` exists**; the v1 branch returns exit status **0
unconditionally**, including for a non-promoting historical result; and the v2 branch returns
**exit 0 when and only when its version-local verdict is `PASS`** - the same exit status a promoting
v3 PASS would carry. A frozen v2 evaluator reproducing its historical PASS could therefore read as a
current Stage-B certification.

**Resolution (specification revision 6, Part III, sections 45-52).** Two layers are now separated
normatively. **Layer 1 - version-local evaluation** stays frozen and historical: the v2 evaluator may
continue to reproduce its historical PASS as version-local behaviour, and it is forbidden to rewrite
it to behave like v3 or to relabel v2 evidence as v3. **Layer 2 - v3 certification eligibility** is
separate: once v3 is the active certification semantics, only `stage-b-app-sandbox.v3` with
`stage-b-worker.v3` may produce a current Stage-B certification PASS, while v1/v2 input at the v3
certification surface returns an explicit `HISTORICAL_V1_NON_PROMOTING` / `HISTORICAL_V2_NON_PROMOTING`
disposition from a closed vocabulary. The wrapper may carry `historical_version_local_verdict` as
subordinate diagnostic information, which is never a v3 PASS, never promoting, never creates a
`CERTIFIED_CANDIDATE_SHA`, never advances maturity, and satisfies no v3 predicate. This is explicitly
**not** a retroactive reinterpretation: historical receipts remain immutable and their version-local
results remain reproducible, while their current promotion eligibility under v3 is separately false.

Also frozen: the current certification version is explicitly selected, with **no "highest known
version" heuristic, no field-presence inference, and no automatic upgrade in any direction**; an
unknown version is an invalid version/protocol failure; and **legacy version-local exit status is not,
by itself, current v3 certification authority**, so the v3 surface must not promote a historical v2
receipt merely because the frozen v2 evaluator returned exit 0. A normative cross-version matrix
covers all seven input/evaluator combinations. The editorial correction restores the revision-history
order to `1, 2, 3, 4, 5, 6`; the substantive historical text of revisions 1-5 is unchanged.

**Current Gate-0 consequence, restated in the specification.** No Stage-B v1 or v2 receipt currently
constitutes a v3 certification candidate; no historical fixture PASS constitutes a current Stage-B
PASS; no existing receipt is retroactively upgraded; no Stage-B `CERTIFIED_CANDIDATE_SHA` exists.
Stage B remains `NEEDS_WORK` and `C12 = NOT_OBSERVED`, maturity `M3_SYNTHETIC_READY`, no Gate
promotion. The correction does not authorize a live run.

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` -
`STAGE_B_C2_SPEC_REVISION_6_WRITTEN_AWAITING_FINAL_OWNER_APPROVAL`. No implementation plan may be
written.


---

# OWNER FINAL APPROVAL - GOVERNING C2 SPECIFICATION REVISION 6

The owner **FINAL-APPROVED** governing C2 specification **revision 6** and froze it as architecture/
specification authority. The approved semantic content is exactly blob
`2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7`. Revision 6 correctly resolves the final version-compatibility
ambiguity by separating historical **version-local evaluation** from current **v3 certification
eligibility**. No further architecture review is required before implementation planning.

**Now frozen authority (per the owner ruling):** Package 1+; `stage-b-app-sandbox.v3`;
`stage-b-worker.v3`; v1/v2 historical preservation; historical v2 PASS reproducibility under the
frozen v2 evaluator; v1/v2 non-promoting handling at the current v3 certification surface; explicit
Mode A (`RunnerConfig.execution_mode`); the bounded Swift `RunnerConfig` change; rebuild and re-sign
with unchanged signing/entitlement policy; C1 remaining strictly the signed App-Sandbox identity;
`execution_source_identity` as a separate structural binding; `verification_source_identity` as
separate verifier provenance; verifier-side worker integrity; C4 primitive lineage / OS-boundary
derivation; typed filesystem primitives and C16; lifecycle/orphan closure; all eight
prohibited-action controls; verifier-derived C5/C6/C7 environment closure; Stage-A
PERFORMED / NOT_PERFORMED provenance; the amended structural/precondition/scientific/terminal
precedence; the independent terminal-security sweep; v3 target-safety regeneration; the tracked
run-evidence package; the accepted and disclosed non-cryptographic child-attestation limitation; and
`SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`.

**Authorization boundary for this turn.** Authorized: minimal documentation-only recording of final
owner approval; invocation of `superpowers:writing-plans`; and creation and review of ONE new
detailed v3 implementation plan. Not authorized: implementation of any kind, source/schema/Swift
changes, build or re-sign, target-safety regeneration, live signed probe execution, provider or
cloud transport, provider credentials, model download or dependency installation, protected/archive/
scored/held-out media, Issue #17, MPS/CUDA, entitlement or signing-policy widening, Gate promotion,
canonical-main writes, or destructive Git operations.

**Metadata-only approval record.** The specification's blob changed only because its STATUS and
authority metadata were updated; the approved semantic content remains `2869bae5...`. This is **not**
a revision 7 and no revision-6 semantic was altered.

**Planning frontier.** A v3 implementation plan is authorized to be written: it must cover the whole
approved Package 1+ architecture, preserve historical v1/v2 and all existing receipts, prescribe TDD
and the execution/review workflows for the future implementation, keep live execution behind a
**separate** owner gate, and not execute anything. Task 9 live v3 probe remains NOT EXECUTED; Stage B
= `NEEDS_WORK`; `C12 = NOT_OBSERVED`; no Stage-B `CERTIFIED_CANDIDATE_SHA`; maturity
`M3_SYNTHETIC_READY`; no Gate promotion.


## v3 IMPLEMENTATION PLAN AUTHORIZED AND WRITTEN

Under the final-approval ruling, `superpowers:writing-plans` was invoked and ONE new prospective plan
was written: `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`. The
historical plan `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md` was **not**
rewritten; its revision-2 history remains authoritative for the work it governed.

The new plan names revision 6 as its governing specification (semantic blob `2869bae5...`) and covers
the whole approved Package 1+ architecture in **20 tasks** across the eighteen required capability
areas (versioning/compatibility foundation; Mode-A signed runner config; worker v3 network-only
execution; executed-source identity; environment C5/C6/C7; C4 process lineage; typed filesystem/C16;
lifecycle; prohibited-action closure; worker/outer envelope integrity; v3 verdict/precedence/terminal
sweep; verification-source identity; target-safety v3 and run evidence; repeatability; the full
falsifier catalogue; legacy regression; the pre-live certification frontier; and the live-v3 owner
gate). Every behaviour-changing task prescribes failing oracle, RED, minimal implementation, focused
GREEN, regression slice, review and commit. The plan includes a file/interface map, a dependency
graph, parallelizable writer groups with exclusive path ownership, a 25-falsifier catalogue, and a
revision-6 coverage matrix mapping every normative requirement to a task, a RED oracle and an
artifact.

**Planning-only.** No implementation, no source/schema/Swift change, no build or re-sign, no
target-safety regeneration, no live probe, no model or dependency acquisition, no entitlement or
signing change. The plan explicitly ends at a frozen, certified **pre-live** candidate and a STOP: the
live v3 hostname/resolver-shaped run requires a **new** explicit owner authorization, and the earlier
v2 Task-9 authorization does not automatically extend to the materially changed v3 signed-app run.

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` -
`STAGE_B_C2_V3_IMPLEMENTATION_PLAN_WRITTEN_AWAITING_OWNER_APPROVAL`. Stage B remains `NEEDS_WORK`,
`C12 = NOT_OBSERVED`, no Stage-B `CERTIFIED_CANDIDATE_SHA`, maturity `M3_SYNTHETIC_READY`, no Gate
promotion.


## v3 IMPLEMENTATION PLAN - OWNER REVIEW NEEDS_REVISION; REVISION 2 WRITTEN

The owner reviewed v3 implementation plan revision 1 (blob `1dab3402b87b9eeb89daea43a04effcd42b0f7e9`) and returned
**`STAGE_B_C2_V3_IMPLEMENTATION_PLAN_NEEDS_REVISION`** - a plan-quality/executability correction only. The governing
specification and Package 1+ architecture remain FINAL-APPROVED and no architecture redesign was required. Thirteen
plan-level blockers (P1-P13) were raised; revision 2 corrects all of them. Planning-only: no implementation, no source/
schema/Swift change, no build or re-sign, no target-safety generation, no live probe, no model or dependency acquisition,
and no implementation skill was invoked.

**Corrections in revision 2.** (P1) RunnerConfig validation is now explicitly **mode-sensitive**: Stage-A-only resources
(`model_root`, `synthetic_root`, `synthetic_media`, `ffmpeg_path`, `ffprobe_path`, weights) are required only in
`STAGE_A_AND_STAGE_B`; in `STAGE_B_NETWORK_EVIDENCE_ONLY` they may remain inert and must never be stat'ed, read or
opened - this is the mandatory closure of the original B3 blocker, since merely skipping `run_stage_a` in Python did not
help while the signed runner could still reject the configuration. (P2) `lifecycle` is **removed from the worker-required
surface**: the worker cannot observe its own exit, post-cleanup state or descendant census, so lifecycle evidence is
located exclusively at the signed-runner/outer-attestation layer. (P3) Tasks 7-14 are now **eight fully expanded,
independently executable tasks** with exact files, interfaces, failing test code, RED/GREEN commands and commits - no
"implementer supplies" text remains. (P4) Every ellipsis, undefined helper and pseudo-placeholder was removed, and all
stable repository measurements were **taken during planning**: historical fixture digests `2fcd375d...` and `33481244...`,
the baseline rendered-entitlement digest `c6e5d058...`, the bundle identifier, the approved signing-identity discovery
procedure and the exact workspace-verifier baseline failure set. (P5) `make_v3_receipt` is created in Task 1, before the
first behavioural RED, so Task 2 fails for the right reason. (P6) the NOT_PERFORMED anti-fabrication rule is now an
**allowlist** (`STAGE_A_ALLOWED_WHEN_NOT_PERFORMED`) rather than an incomplete denylist. (P7) `asserted_stage` is a
required execution-configuration value with a closed vocabulary and **no default**; absence or an unknown value fails
before probe execution. (P8) the source-identity plan now covers all §30 requirements, is mode-sensitive, uses an
explicit governed-namespace policy instead of the unsound "anything outside a tiny set is unexpected" rule, and adds
safe import-path hardening with a cwd-shadowing RED. (P9) the entitlement invariant is a genuine **before/after
byte-for-byte** comparison against the recorded baseline, with identity discovered and bound rather than hard-coded.
(P10) falsifier accounting is exact: **25 governing requirements**, each with at least one node, expanded into
**39 parametrized cases over 32 distinct node identifiers**. (P11) no historical v1/v2 test may be deleted; only newly
authored v3 oracles may be replaced. (P12) the pre-live order now freezes the substantive candidate SHA **first**, then
builds, signs, derives the app/source/run-config identities, generates the v3 target-safety artifact, re-derives
VALIDATED, and certifies that same SHA. (P13) the workspace-verifier expectation is the exact historical failure set,
not a count. A bounded remediation policy (max two generations) and a plan revision history were added.

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` -
`STAGE_B_C2_V3_IMPLEMENTATION_PLAN_REVISION_2_AWAITING_OWNER_APPROVAL`. Stage B remains `NEEDS_WORK`,
`C12 = NOT_OBSERVED`, no Stage-B `CERTIFIED_CANDIDATE_SHA`, maturity `M3_SYNTHETIC_READY`, no Gate promotion.


## v3 IMPLEMENTATION PLAN - REVISION 2 REVIEWED NEEDS_REVISION; REVISION 3 WRITTEN

Plan revision 2 (blob `df03980d37a77c311c3923cbd352580fb04c7198`) was reviewed and returned
**NEEDS_REVISION**: ten remaining producer/runtime and executable-plan gaps (R3-1...R3-10), with the
governing architecture and specification revision 6 unchanged. Revision 3 corrects all ten in the
same plan file. Planning-only: no implementation, no source/schema/Swift change, no build or re-sign,
no target-safety generation, no live probe, no model or dependency acquisition, and no implementation
skill was invoked.

**R3-1 - complete network-only resource isolation.** Revision 2 fixed only the signed runner. The
worker still imported `macos_stage_a` at module import time and called `immutable_identity(cfg)` and
`probe_filesystem(cfg)` before any mode branch, hashing ffmpeg/ffprobe/media/model and touching
model/synthetic roots. Revision 3 makes the Python path mode-sensitive: the Stage-A import becomes
lazy and confined to the Stage-A branch; `immutable_identity` and `probe_filesystem` take a mode and
read no Stage-A-only resource in network-only mode; `probe_ffprobe` is unreachable there; C16's
`deny_root_read` remains mandatory. A module-load RED proves `gate0.feasibility.macos_stage_a` is
absent from `sys.modules` after a network-only run, and a path-spy RED proves no Stage-A-only path is
stat'ed, opened or executed.

**R3-2 - C4 has a producer.** The verifier predicate existed but no producer emitted its primitives.
The v3 worker now emits only `worker_pid`, `probe_parent_pid`, `probe_child_pid` and
`probe_execution_id`, with no producer `observed`/`boundary`; the runner attestation supplies
`runner_attested_worker_pid`; the verifier derives the chain and separately binds the probe child to
the hostname row identity.

**R3-3 - lifecycle has a producer, with a feasibility gate.** `ChildLifecycleRecord` carries no
census, so revision 3 adds `orphanedChildPIDs`, `censusMethod`, `probeChildPID` and `directChildPID`,
backed by a two-sided genuine observation: the worker enumerates its own live descendants via
`proc_listchildpids`, and the runner re-checks each for liveness after cleanup. `orphaned_child_pids`
is never invented. The corrected PID semantics are explicit: the lifecycle direct child is the
Python worker PID and must never be equated with the dedicated probe-child PID. A mandatory sandbox
feasibility gate precedes the lifecycle predicate and carries an explicit
`GOAL_NEEDS_ARCHITECTURE_REVIEW` STOP if the census cannot work under App Sandbox.

**R3-4/R3-8 - Tasks 7-18 made executable.** Tasks 8, 10, 11 and 12 now carry real RED test code and
complete implementation bodies; Task 15's previously undefined helpers are all defined; Tasks 16-18
carry their fixtures, tests and explicit control flow. Task 18 is redefined as a sensitivity/audit
suite whose RED evidence is a sabotage check, explicitly not "the module does not exist".

**R3-5 - Swift reality.** Tests now use the real `RunnerConfig(jsonData:fileManager:)` API and the
real error vocabulary (plus exactly one planned case, `invalidExecutionMode`), with one narrow
injectable seam (`CountingFileManager`). The `RunnerConfig.decode`/`jsonWithout`/`.missingRequiredPath`
assumptions and the `/* ... */` placeholders are gone.

**R3-6 - v3-only environment rules.** `ALLOWED_ENVIRONMENT_KEYS_V2` is asserted unchanged;
`ENVIRONMENT_ALLOWLIST_V3` is a separate v3 constant including `PYTHONSAFEPATH`, so v1/v2
version-local semantics are not mutated.

**R3-7 - complete source-identity binding.** The verifier now checks every section 30 field against
its own tree rather than storing it, and `verification_source_identity` covers the host-side
certification implementation including the actual entrypoint script.

**R3-9 - exact falsifier accounting.** Three separate quantities: 25 governing requirements, 26
distinct test-function names, 39 expected collected cases, with `pytest --collect-only` as final
authority.

**R3-10 - identity model.** Four distinct identities (substantive implementation candidate,
pre-live evidence package, pre-live certified candidate, documentation closeout); the evidence
package is committed and may never replace the substantive candidate.

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` -
`STAGE_B_C2_V3_IMPLEMENTATION_PLAN_REVISION_3_AWAITING_OWNER_APPROVAL`. Stage B remains
`NEEDS_WORK`, `C12 = NOT_OBSERVED`, no Stage-B `CERTIFIED_CANDIDATE_SHA`, maturity
`M3_SYNTHETIC_READY`, no Gate promotion.


## v3 IMPLEMENTATION PLAN - REVISION 3 REVIEWED NEEDS_FINAL_CONSOLIDATION; REVISION 4 WRITTEN

Plan revision 3 (blob `67c0cbf18540675ca0efcb42cdaf64970146d791`) was reviewed and returned
**NEEDS_FINAL_CONSOLIDATION**. Revision 3's corrections were appended as a "PART R3 authoritative
overrides" appendix rather than integrated into the task bodies, and it also placed a mandatory real
App-Sandbox feasibility run inside the lifecycle task. Revision 4 is a single canonical plan:
**physically consolidated, one authoritative body per task, no override appendix, no stale handoff.**
Planning-only: no implementation, no source/schema/Swift change, no build or re-sign, no target-safety
generation, no signed-app execution, no network probe, no hostname/resolver attempt, no model or
dependency acquisition, and no implementation skill invoked. Revisions 1-3 remain preserved in Git
history; the current file is the single canonical plan.

**R4-1 - no pre-live signed probe.** The real-App-Sandbox lifecycle/census feasibility run is
**removed** from the pre-live tasks. Task 3 authors the census producer and synthetic process-tree
tests only; it explicitly forbids building, signing or executing the app against the Stage-B probe
path. Pre-live authority covers code, unit/Swift/Python tests, synthetic or mocked process-tree tests,
and - when implementation authority later allows it - build/re-sign; it does **not** cover Stage-B
network attempts or the dedicated hostname/resolver-shaped attempt. **Real App-Sandbox
lifecycle/census runtime feasibility is `NOT_OBSERVED` until the future separately authorized live
run**, and is recorded as such in the run-evidence package and the pre-live record. If the live run
shows the census cannot work under App Sandbox, the disposition is `GOAL_NEEDS_ARCHITECTURE_REVIEW`
with no weakening and no fabricated empty census. The normatively ordered census sequence (final
descendant observation as the last lineage observation, no spawns afterwards, runner post-cleanup
liveness check, retained primitive plus digest, verifier-derived closure) is stated in Task 3.

**R4-2 - C4 primitive types.** The producer RED previously asserted every primitive was an integer.
Corrected: `worker_pid`, `probe_parent_pid` and `probe_child_pid` are positive integers while
`probe_execution_id` is a non-empty **string**. `probe_parent_pid == worker_pid` and
`probe_child_pid != worker_pid`; `probe_execution_id == hostname-row probe_execution_id`.
Fail-closed absence uses `C4_PRIMITIVE_MISSING:<field>`; no positive PID is fabricated, and C4 derives
`NOT_OBSERVED`/`NEEDS_WORK` unless an independent terminal condition already governs.

**R4-3 - evidence-package Git binding.** The previous guard required branch HEAD to equal the
substantive SHA, which cannot hold once an evidence commit exists. Replaced with a mechanically
correct binding: the evidence-package commit is docs/run-evidence only, its **direct parent** must be
the substantive candidate, the diff between them must touch no implementation path, and the package
records the substantive SHA and every artifact digest. Guards: `EVIDENCE_PACKAGE_IS_THE_CANDIDATE`,
`EVIDENCE_PACKAGE_PARENT_MISMATCH`, `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION`. The certification claim
stays attached to the substantive candidate; the evidence commit is supporting evidence only.

**R4-4 - falsifier arithmetic.** Corrected to three separate quantities: **25** governing
requirements, **25** distinct test-function names (one function per requirement; requirement 14 is a
single parametrized function with two cases), **39** expected collected cases. `pytest --collect-only`
remains the final authority.

**R4-5 - single current authority.** The title, revision-history table, current-state content,
dependency graph, all twenty task bodies, the coverage matrix, the self-review and the execution
handoff all state revision 4. There is exactly **one** execution handoff and no reference to a
superseding appendix anywhere in the current file.

**Consolidation verification.** Exactly **20** `### Task N:` headings, one per task 1-20; zero
occurrences of "PART R3" or "authoritative overrides"; exactly one execution handoff; no ASCII or
Unicode ellipsis inside any fenced code block; every helper referenced is defined at or before first
use (`_run_all_probes`, `_final_descendant_observation`, `_assemble_and_persist_worker_receipt`).

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` -
`STAGE_B_C2_V3_IMPLEMENTATION_PLAN_REVISION_4_AWAITING_OWNER_APPROVAL`. Stage B remains
`NEEDS_WORK`, `C12 = NOT_OBSERVED`, no Stage-B `CERTIFIED_CANDIDATE_SHA`, maturity
`M3_SYNTHETIC_READY`, no Gate promotion.


## v3 IMPLEMENTATION PLAN - REVISION 4 REVIEWED NEEDS_SURGICAL_CORRECTION; REVISION 5 WRITTEN

Plan revision 4 (blob `ea4b660b5ff2d5adbfd5937d4c856393bfe1227f`) was reviewed and returned
**NEEDS_SURGICAL_CORRECTION**: the consolidation was accepted and preserved, but eight
implementation-level inconsistencies remained inside the canonical task bodies. Revision 5 corrects
all eight in the same single canonical file. Planning-only: no implementation, no source/schema/Swift
change, no build or re-sign, no target-safety generation, no signed-app execution, no network probe,
no hostname/resolver attempt, no model or dependency acquisition, and no implementation skill
invoked. Revisions 1-4 remain preserved in Git history.

**R5-1 - census producer made internally real.** `_final_descendant_observation(execution)` read
`execution.descendant_pids`, which does not exist on `DedicatedProbeExecution`, and called
`_digest_json(descendant_pids)` with an undefined name. Replaced by `_observe_final_descendants(
worker_pid)`, owned by the **Python worker** and never derived from `DedicatedProbeExecution`, which
remains evidence for the dedicated probe child and C4 only. It returns a closed primitive object
(`observation_schema`, `observation_state`, `census_method`, `worker_pid`, `descendant_pids`,
`error_primitive`, `observed_after_all_spawns`, `observation_digest`) via an explicit libproc
`proc_listchildpids` recursion helper.

**R5-2 - empty census can never mean "observation failed".** Any libproc failure or truncation now
yields `observation_state = NOT_OBSERVED`, `descendant_pids = None` and a retained
`error_primitive`; `OBSERVED` with an empty list is admissible only when the call completed and
genuinely observed zero descendants. The runner may derive an empty orphan list only from an
admissible OBSERVED census plus successful post-cleanup liveness checks. Four RED cases distinguish
successful-zero, unavailable, non-empty, and still-alive-after-cleanup; the unavailable case can
never become lifecycle SATISFIED.

**R5-3 - the final observation is genuinely final.** The worker control flow was reordered so that in
`STAGE_A_AND_STAGE_B` the Stage-A run, ffprobe and every other governed child-spawn opportunity
complete **before** `_observe_final_descendants`, with no child-spawning operation afterwards; the
network-only path takes it after all probe work. A `spawn_log` test seam records ordered spawn and
census events, and RED asserts `max(child-spawn sequence) < final-census sequence` in both modes,
plus a `CENSUS_NOT_FINAL` runtime assertion.

**R5-4 - structural invalidity is not a certification verdict.** Structural failures now return
`status = INVALID_RECEIPT` with `verdict is None`, `promoting is False` and a stable structural code,
exiting 20 through the v3 dispatcher, instead of being reported as `NEEDS_WORK`. RED covers schema
failure, a missing worker required field, and a source-identity binding failure.

**R5-5 - lazy banded evaluation.** The eager `_predicate_table(...)` construction was replaced by
lazy per-band dictionaries: the independent terminal sweep, then structural predicates
(sequentially, first failure returns INVALID_RECEIPT and stops), then C4, then lifecycle, then the
scientific predicates in the exact governed order, and only then PASS. A predicate-spy RED proves a
malformed structural envelope never invokes a later scientific predicate.

**R5-6 - terminal sweep covers the whole security surface.** Connection success and positive bytes
are now checked on **all five** network rows (previously `remote_tcp` only), alongside filesystem
deny success, any prohibited action declared true, an OBSERVED contradiction of a declared
prohibition, and a surviving child after cleanup. The contradiction logic was factored into a pure
verifier helper, `prohibited_contradiction(receipt)`, shared with the prohibited-actions predicate,
which performs no network activity and no protected-media read. Ten terminal REDs assert each code
surfaces despite a simultaneous structural defect.

**R5-7 - Task 20 evidence ordering corrected.** Target-safety generation and derivation previously
followed the evidence-package commit, which made the package's own bindings impossible. The task now
follows the dependency-safe sequence A-P: tests GREEN, substantive commit, freeze the candidate SHA,
rebuild/re-sign, app digest, source identity, create and hash the exact run-config bytes, generate the
v3 artifact offline from those exact bytes, derive and require VALIDATED, re-verify the run-config
bytes are unchanged, write the complete package, and commit it **once** as
`PRELIVE_EVIDENCE_PACKAGE_SHA` with direct-parent and path-limited-diff guards.

**R5-8 - distinct closeout identity.** The pre-live record committed in the package is never
rewritten; the post-certification record is a different file,
`docs/gate0/macos-stage-b-c2-v3-closeout.md`, committed as `DOCUMENTATION_CLOSEOUT_SHA`, which is
never the substantive candidate, the evidence-package identity, or the pre-live certified candidate.

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` -
`STAGE_B_C2_V3_IMPLEMENTATION_PLAN_REVISION_5_AWAITING_OWNER_APPROVAL`. Stage B remains
`NEEDS_WORK`, `C12 = NOT_OBSERVED`, no Stage-B `CERTIFIED_CANDIDATE_SHA`, maturity
`M3_SYNTHETIC_READY`, and real App-Sandbox lifecycle/census feasibility remains `NOT_OBSERVED`.


## v3 IMPLEMENTATION PLAN - REVISION 5 REVIEWED NEEDS_FINAL_TECHNICAL_CORRECTION; REVISION 6 WRITTEN

Plan revision 5 (blob `9d7a3aaa4a986e03d0d6e382dfbb03c3af83b478`) was reviewed and returned
**NEEDS_FINAL_TECHNICAL_CORRECTION**: five lifecycle/census implementation defects plus two cleanup
items remained in the canonical task bodies. Revision 6 corrects them in the same single canonical
file. Planning-only: no implementation, no source/schema/Swift change, no build or re-sign, no
target-safety generation, no signed-app execution, no network probe, no hostname/resolver attempt, no
model or dependency acquisition, and no implementation skill invoked. Revisions 1-5 remain preserved
in Git history.

**R6-1 - proc_listchildpids return semantics.** The helper treated the return value as a byte count and
divided by `sizeof(int32)`. Corrected: `proc_listchildpids` returns the **number of PIDs written**;
`count = int(result)`. The ctypes binding is explicit (`argtypes` for `(c_int32, POINTER(c_int32),
c_int32)`, `restype = c_int`, `errno` cleared before the call). `result < 0` is an error /
`NOT_OBSERVED`; `result == 0` is a successful zero-child observation; `result > 0` is exactly that
many entries. A parametrized oracle covers mocked returns 0, 1, 3 and -1-with-errno, and specifically
catches a future accidental second division.

**R6-2 - recursive failure propagation.** `_collect_descendants` now checks every recursive
`(child_pids, child_error)` result and returns `(None, child_error)` on any failure, so a failing
descendant subtree can never yield a successful partial census. The error primitive names the PID
whose subtree failed. Oracles cover root+child success, a nested child error, a grandchild error, and
truncation.

**R6-3 - one census producer only.** Task 3's production Swift `observeDescendants(of:)` implementation
(and its `written <= 0` failure-to-empty behaviour) was **removed**. Responsibility split frozen: the
**Python worker** owns the authoritative final pre-cleanup observation (OBSERVED vs NOT_OBSERVED,
descendant PID set, observation digest, error primitive, taken after every governed spawn); the
**signed Swift runner** does not reconstruct it, ingests and binds the retained worker observation, and
performs post-cleanup liveness checks only against the exact OBSERVED set, retaining the worker digest.
A `NOT_OBSERVED` worker census is never converted into `orphaned_child_pids = []`. Swift oracles now
test ingestion/binding, liveness derivation, preservation of NOT_OBSERVED, and absence of empty-list
synthesis.

**R6-4 - capacity and truncation.** Buffer-full handling uses the returned count directly: `count <
capacity` fits; `count == capacity` grows the buffer and retries, bounded by `MAX_CENSUS_CAPACITY` and
`MAX_CENSUS_DEPTH`; reaching the bound while still full returns `NOT_OBSERVED` with
`PROC_LISTCHILDPIDS_TRUNCATED`. A partial set is never returned as OBSERVED.

**R6-5 - real spawn-order instrumentation.** The ordering test is no longer satisfied by two adjacent
markers. The `spawn_log` seam is wired to the actual spawn-capable operations (hostname probe child,
generic probe spawns, Stage-A spawn opportunities, ffprobe, any other subprocess path the mode can
invoke), and RED asserts every recorded spawn sequence precedes the final census in **both** modes,
plus a behavioural check that no subprocess launch is reachable after the final census.

**Cleanup.** The obsolete eager `_predicate_table(...)` helper was deleted, leaving exactly one
described v3 evaluation architecture (terminal sweep, sequential structural walk, sequential
C4/lifecycle preconditions, sequential scientific walk, PASS). All current authority markers now read
Revision 6: title, revision table, coverage/self-review language, and the single execution handoff.

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` -
`STAGE_B_C2_V3_IMPLEMENTATION_PLAN_REVISION_6_AWAITING_OWNER_APPROVAL`. Stage B remains
`NEEDS_WORK`, `C12 = NOT_OBSERVED`, real App-Sandbox lifecycle/census feasibility `NOT_OBSERVED`,
no Stage-B `CERTIFIED_CANDIDATE_SHA`, maturity `M3_SYNTHETIC_READY`, no Gate promotion.


## v3 IMPLEMENTATION PLAN - REVISION 6 REVIEWED NEEDS_FINAL_ABI_CORRECTION; REVISION 7 WRITTEN

Plan revision 6 (blob `b3d1cfa59e2db46edb5abe6946da102a797f9ece`) was reviewed and returned
**NEEDS_FINAL_ABI_CORRECTION**: the Darwin libproc ctypes ABI was not wired consistently. The
lifecycle/census semantics accepted in revision 6 are not reopened. Revision 7 corrects the ABI in
the same single canonical plan. Planning-only: no implementation, no source/schema/Swift change, no
build or re-sign, no target-safety generation, no signed-app execution, no network probe, no
hostname/resolver attempt, no model or dependency acquisition, and no implementation skill invoked.
Revisions 1-6 remain preserved in Git history.

**R7-1 - frozen ABI.** Normative sentence added: *`proc_listchildpids` consumes a byte-count buffer
size and returns a PID count.* The third argument is `ctypes.sizeof(buf)` (= `capacity *
ctypes.sizeof(ctypes.c_int32)`), never `capacity`, and the return value is used directly as a count,
never divided by `sizeof(pid_t)`/`sizeof(int32)`.

**R7-2 - one bound function.** `_bind_proc_listchildpids()` is the single production binding, with
explicit `argtypes = [c_int32, POINTER(c_int32), c_int]` and `restype = c_int`. The previous
`_bind_libproc()` plus an untyped CDLL handle inside `_observe_final_descendants` is gone; the
production entrypoint is `_observe_final_descendants(worker_pid, *, proc_listchildpids=None)` and the
recursive helper takes the bound function as its first argument.

**R7-3 - correct call shape.** The call passes the array as the pointer argument and
`ctypes.c_int(ctypes.sizeof(buf))` as the size; `ctypes.set_errno(0)` precedes it; `count =
int(result)`. New defensive invariant `count > capacity -> NOT_OBSERVED` with
`PROC_LISTCHILDPIDS_COUNT_EXCEEDS_BUFFER`. Capacity semantics are explicit: `< capacity` fits,
`== capacity` grows and retries, repeated full at the bound yields
`PROC_LISTCHILDPIDS_TRUNCATED`, `> capacity` is untrustworthy and fails closed.

**R7-4 - fake tests exercise the real contract.** The previous `libproc=` keyword mismatch is
eliminated; the injectable interface is the bound function itself. `FakeProcListchildpids` implements
the three-argument ABI, asserts the supplied size is a byte count (256 bytes at capacity 64),
writes synthetic PIDs into the supplied buffer, and returns a PID count. Ten oracles cover the
byte-count input (exact 256/512/512 growth), returns 0/1/3, the count-3-never-divided guard, errno
failure, count-equals-capacity retry, count-greater-than-capacity fail-closed, bounded
repeated-full truncation, and recursive child failure propagation.

**R7-5 - recursive failure preserved.** R6-2 is unchanged: every recursively visited child's
`(child_pids, child_error)` is checked and any failure returns `(None, child_error)`; a complete
OBSERVED census requires every traversed subtree to have succeeded, and the error primitive names the
failing PID.

**R7-6 - undefined Swift helper removed.** `ChildLifecycleController().observeSyntheticTreeForTests`
did not exist and is no longer defined after the production Swift census traversal was removed in
R6-3. The test now uses only planned interfaces: a synthetic `ChildLifecycleRecord` built by an
explicitly defined private test fixture, asserting the direct child binds to the Python worker PID and
is not the probe child. No second Swift census producer was reintroduced.

**R7-7 - authority markers.** All current markers now read Revision 7: title, revision-history
current row, execution handoff text, self-review current-revision language, coordinator state and
ledger.

**R7-8 - coverage matrix.** Explicit rows added for R6-1, R6-2, R6-3, R6-4, R6-5, R7-1/R7-3/R7-4 and
R7-6.

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` -
`STAGE_B_C2_V3_IMPLEMENTATION_PLAN_REVISION_7_AWAITING_OWNER_APPROVAL`. Stage B remains
`NEEDS_WORK`, `C12 = NOT_OBSERVED`, real App-Sandbox lifecycle/census feasibility `NOT_OBSERVED`, no
Stage-B `CERTIFIED_CANDIDATE_SHA`, maturity `M3_SYNTHETIC_READY`, no Gate promotion.


## v3 IMPLEMENTATION PLAN - REVISION 7 REVIEWED NEEDS_EXECUTION_READINESS_CORRECTION; REVISION 8 WRITTEN

Plan revision 7 (blob `f2e021aede427586d63c28b750f509a701c6fc30`) was reviewed and returned
**NEEDS_EXECUTION_READINESS_CORRECTION**: the substantive design was accepted, but execution-readiness
defects remained in the canonical plan's test/pseudocode surface. Revision 8 corrects them in the same
single canonical file. Planning-only: no implementation, no source/schema/Swift change, no build or
re-sign, no target-safety generation, no signed or network/hostname execution, no dependency
acquisition, and no implementation skill invoked. Revisions 1-7 remain preserved in Git history. The
accepted Package 1+ architecture, governing specification revision 6, the libproc
byte-count-input/PID-count-output semantics, the single bound production function, recursive failure
propagation, Python-worker sole-producer ownership, Swift post-cleanup-liveness-only responsibility,
structural INVALID_RECEIPT semantics, lazy predicate evaluation, the all-five-row terminal sweep and
the Task-20 evidence ordering are all **not reopened**.

**R8-1 - shared high-level call shape.** Production now calls the bound function with ordinary Python
ints: `proc_listchildpids(int(pid), buf, ctypes.sizeof(buf))`, letting the real function's `argtypes`
perform conversion. The injected fake therefore sees the same high-level surface and asserts
`isinstance(ppid, int)` and `isinstance(buffersize_bytes, int)`; no `int(ctypes_scalar)` assumption
remains. The invariant is unchanged: byte-count input, PID-count output.

**R8-2/R8-3 - recursion-safe fake and a correct full-buffer oracle.** The previous FIFO-answer fake
could not survive recursive descent and the full-buffer test was not executable as written.
`FakeProcListchildpids` is now PID-keyed and callback driven: it records `(pid, buffersize_bytes)`,
selects behaviour from `children_by_pid`, a per-PID `fail_pids` errno map, a `full_pids` set, or a
default callback; it asserts it never writes more entries than the supplied byte-size buffer holds;
and it returns a PID count. The full-buffer oracle asserts **only the root call sizes**
(`root_sizes == [256, 512]`) while allowing child recursive calls to use 256-byte initial buffers.
Required ABI coverage is retained: 0/1/3 PIDs, byte-count size, full-buffer growth, negative
result/errno, `count > capacity`, bounded truncation, and both nested-child and grandchild recursive
failure propagation.

**R8-4 - File/Interface Map ownership.** S14 `Lifecycle.swift` no longer claims a libproc census
implementation; it is now lifecycle/census **fields** plus worker-census **ingestion** support and
post-cleanup liveness derivation, explicitly with **no production libproc traversal**. S16
`ChildLauncher.swift` is reconciled to launch the worker, bind/ingest the worker census, perform
post-cleanup liveness against the exact OBSERVED set, and apply safe-path rules.

**R8-5 - graph/heading/commit wording.** The dependency graph now labels Task 3 "Swift Mode A +
census ingest/post-cleanup lifecycle" and Task 5 "worker v3 + sole pre-cleanup census producer"; the
Task-3 heading and its commit message no longer claim that Task 3 creates the authoritative census
producer.

**R8-6 - truthful Task-3 RED reason.** The RED sentence no longer lists `syntheticLifecycleRecord`,
which the test file itself defines. It now names only interfaces that genuinely do not exist before
implementation.

**R8-7 - Task-5 count authority.** The stale hard-coded `PASS (14 passed)` claim was removed. The
canonical Task 5 now requires running `pytest tests/gate0/unit/test_macos_stage_b_v3_worker.py
--collect-only -q` and recording the actual collected count in the implementation receipt before the
GREEN claim. (A mis-targeted first pass also overwrote Task 1's GREEN line; it was restored to its
correct short form, and the count-authority text was applied to Task 5.)

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` -
`STAGE_B_C2_V3_IMPLEMENTATION_PLAN_REVISION_8_AWAITING_OWNER_APPROVAL`. Stage B remains
`NEEDS_WORK`, `C12 = NOT_OBSERVED`, real App-Sandbox lifecycle/census feasibility `NOT_OBSERVED`, no
Stage-B `CERTIFIED_CANDIDATE_SHA`, maturity `M3_SYNTHETIC_READY`, no Gate promotion.


## v3 IMPLEMENTATION PLAN - REVISION 8 REVIEWED NEEDS_TEST_HARNESS_SAFETY_CORRECTION; REVISION 9 WRITTEN

Plan revision 8 (blob `3e48ae76fabd21721e6c8289223c059864ab5b53`) was reviewed and returned
**NEEDS_TEST_HARNESS_SAFETY_CORRECTION**: the substantive architecture and implementation design
remain accepted, but test-harness execution defects remained. Revision 9 corrects them in the same
single canonical file. Planning-only: no implementation, no source/schema/Swift change, no build or
re-sign, no target-safety generation, no signed or network/hostname execution, no provider/cloud
access, no dependency or model acquisition, and no implementation skill invoked. Revisions 1-8
remain preserved in Git history; no accepted decision is reopened.

**R9-1 - full-buffer fake state model.** The single `full_pids` state returned `count == capacity` at
every capacity, so it could never transition to `count < capacity` and the growth oracle was
unreachable. Split into TWO distinct behaviours: `fill_until_pids` (fills only the first 64-entry
buffer, then the 128-entry retry fits and writes the configured 64 children) for the successful-growth
oracle, and `always_full_pids` (`count == capacity` at every capacity) used only for the
bounded-truncation oracle. No single state represents both.

**R9-2/R9-3/R9-10 - fixture and seam closure.** Added a durable `Test Fixture / Seam Inventory` table
covering every custom pytest parameter across Tasks 1-20, each classified as a pytest built-in, an
existing repository fixture, or a newly planned fixture with its defining task and path. Removed the
obsolete `fake_libproc`. Provided concrete bodies for `make_v3_receipt` (a full schema-complete v3
synthetic envelope: v3 outer and worker schemas, no worker-level lifecycle, five network rows, four
C4 primitives only, valid `asserted_stage` and `execution_mode`, typed `filesystem.operations`
including `deny_root_read`, primitive `environment`, both identity pairs, Stage-A provenance, outer
lifecycle, all eight prohibited-action booleans, repeatability, no forbidden producer-derived
security fields) and for `full_v3_evidence`, so security-relevant fixture content is normative rather
than left to implementation-time invention.

**R9-4/R9-5 - zero-live-I/O by construction, with traps.** The Task-5 harness replaces the worker
module's `run_generic_network_probes`, `_run_dedicated_hostname_attempt`, `_stage_a_runner` and
`_run_probe_ffprobe` with synthetic doubles, and an autouse `_forbid_live_network` fixture traps the
low-level `_tcp`/`_dns_udp`, `subprocess.Popen`, `socket.create_connection` and `socket.getaddrinfo`
so an accidental escape raises `LIVE_NETWORK_FORBIDDEN_IN_UNIT_TEST` and fails the test. A RED/GREEN
test proves the trap is active. Census/ABI tests are isolated into
`test_macos_stage_b_v3_census.py` and use only the injected fake bound function.

**R9-6 - `worker_config` semantics.** Concrete factory provided: ordinary paths under `tmp_path`;
Stage-A-only paths inert and never stat'ed by construction; `asserted_stage=None` **omits the key**
because the absent-field test is specifically about absence; `spawn_fails=True` drives the synthetic
dedicated-attempt double to fail; constructing the fixture executes no real work.

**R9-7 - spawn seam.** The undefined production `spawn_log` global is replaced by a narrow no-op
production seam `_record_spawn_event(tag)` that spawns nothing and holds no mutable global state, with
a `spawn_log` recorder fixture providing `last_index`, `indices_like` and `spawn_sequences`. The
production-side assertion was removed from `run_worker` and lives in the tests.

**R9-8 - Stage-A testing without real Stage-A.** The Stage-A branch is proven with a synthetic runner
double and an ffprobe double; the network-only lazy-import property is proven by the `sys.modules`
assertion and the `MAIN_IMPORT_PROBE` subprocess test. No model download, model read, ffmpeg execution
or MPS/CUDA use is authorized.

**R9-9 - collect-only before RED.** Every newly planned test module must first pass
`pytest <module> --collect-only -q` with no fixture-not-found, undefined-helper, syntax, collection or
accidental import/setup failure; only then may a behavioural assertion or expected product-symbol
`ImportError` count as RED. For Task 5 specifically, RED must arise from intended missing or incorrect
behaviour, and the listed setup-error classes are explicitly not acceptable RED evidence.

**Disclosed deviation.** The fixture/seam inventory and the concrete `make_v3_receipt` /
`full_v3_evidence` bodies are presented as one consolidated `Test Harness Closure` section rather than
inlined into every consuming task body. It is not an override appendix: it defines the doubles, seams
and fixtures the task bodies reference, and every definition appears before first use in execution
order. The single canonical body per Task 1-20 is preserved.

**Terminal disposition:** `GOAL_BLOCKED_AUTHORIZATION` -
`STAGE_B_C2_V3_IMPLEMENTATION_PLAN_REVISION_9_AWAITING_OWNER_APPROVAL`. Stage B remains
`NEEDS_WORK`, `C12 = NOT_OBSERVED`, real App-Sandbox lifecycle/census feasibility `NOT_OBSERVED`, no
Stage-B `CERTIFIED_CANDIDATE_SHA`, maturity `M3_SYNTHETIC_READY`, no Gate promotion.
