# B-AUX Manifest-v2 T4 Publication Protocol Reconciliation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace only the superseded Manifest-v2 T4 publication transaction authority with a reviewed, machine-readable amendment package that uses complete private verification followed by atomic no-replace rename as the commit point, while preserving historical evidence and leaving product code untouched.

**Architecture:** This is an authority/control-plane amendment, not product implementation. It preserves the approved Manifest-v2 design and original implementation plan as historical records, adds a narrowly scoped T4 reconciliation package, binds future execution to the exact verified F3 candidate, and emits a fresh T4 execution packet whose worker must later implement the amended contract from F3. T5 remains locked until that future T4 candidate is independently reviewed and exact-verified.

**Tech Stack:** Markdown, JSON, Git/GitHub, existing Manifest-v2 plan/test-matrix/task-DAG artifacts, Superpowers review/verification workflow.

**Spec:** `docs/superpowers/specs/2026-10-06-baux-manifest-v2-t4-publication-protocol-reconciliation-design.md`

## Global Constraints

- Do not edit product source, product tests, schemas, runtime loaders, SemanticSpace code, Atlas/controller state, canonical main, or any failed T4 candidate.
- Preserve the original approved Manifest-v2 design and implementation plan as historical records; supersede T4 semantics only through new amendment artifacts.
- Future implementation base is exactly verified F3 candidate `547bffd0bb819bf31ad23b592ac7dac985ef0525`.
- Exact T3 verification head is `a2830c0bf21207038c996b20cf314b21e1bdcf68`.
- Failed/unaccepted T4 candidates, including `c3c35bdf197524032963f12d18f13e58b5b92173`, remain diagnostic-only and must never become execution bases.
- Reconciled T4 write domain remains exactly four paths:
  - `experiments/persistent_local_index/protected_model_release.py`
  - `scripts/verify-protected-model_release.py` is **not** a valid path; the correct path is `scripts/verify-protected-model-release.py`
  - `experiments/persistent_local_index/tests/test_protected_model_release.py`
  - `experiments/persistent_local_index/tests/test_protected_model_release_cli.py`
- Private staging and final generation must share the same release-root/filesystem namespace required by the verified atomic no-replace primitive.
- Complete fallible content verification must finish before final publication visibility.
- Atomic no-replace rename is the publication transaction commit point.
- No automatic post-commit withdrawal/rollback is required or authorized.
- Post-commit diagnostics cannot retroactively make the committed rename “unpublished”; diagnostic failure blocks downstream admission/consumption by this workflow and emits explicit evidence.
- Every pre-commit failure leaves the final destination absent.
- Verify-only remains no-write.
- Successful CLI output must include `full_release_manifest_digest`, `source_file_set_digest`, and `release_file_set_digest`.
- No model execution/download, provider/cloud call, protected/archive media, benchmark, deployment, Gate promotion, shared Atlas/controller mutation, or canonical-main integration.
- T5 remains hard-locked until a newly implemented reconciled T4 candidate is reviewed and exact-verified.

## Review Focus

1. **Historical authority laundering:** a failed T4 repair candidate must never be treated as the new implementation base; amendment validation must reject any base other than exact F3.
2. **Commit-point ambiguity:** no amended oracle may still require a fallible content-verification step after atomic publication as part of transaction success.
3. **Race safety regression:** a pre-existing/winning destination must remain untouched; exactly one no-replace race winner is permitted.
4. **Visibility-as-admission confusion:** path existence after commit must not imply integrity/admission/selection/license authority.
5. **Silent write-domain expansion:** the amendment must fail review if any fifth product/test/schema path is added to future T4 write ownership.

---

### Task 1: Freeze the reconciliation authority map

**Files:**
- Create: `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/authority-map.json`
- Create: `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/historical-candidate-disposition.json`

**Interfaces:**
- Consumes: approved reconciliation spec, original Manifest-v2 design/plan, B-AUX terminal receipts.
- Produces: exact immutable inputs consumed by Tasks 2–4.

- [ ] **Step 1: Write `authority-map.json` with exact refs**

Require:
- reconciliation spec path + commit;
- original design commit `2cd4e7393c15b216ce155a7418c955963423d2f3`;
- original implementation plan ref/head `734d85b9bbb7e975af231240488907135fbd2856`;
- exact verified F3 candidate `547bffd0bb819bf31ad23b592ac7dac985ef0525`;
- exact T3 verification head `a2830c0bf21207038c996b20cf314b21e1bdcf68`;
- B-AUX terminal coordination head `ffef45cd083628e911e686af3d236bde16b3b537`;
- future T4 base = exact F3 only.

- [ ] **Step 2: Write historical candidate dispositions**

Record every known T4 repair/checkpoint candidate surfaced by B-AUX evidence as:
- `DIAGNOSTIC_ONLY`;
- `NOT_ACCEPTED`;
- `NOT_EXECUTION_BASE`.

At minimum include final candidate `c3c35bdf197524032963f12d18f13e58b5b92173`.

- [ ] **Step 3: Validate the authority files**

Run JSON parse plus assertions that:
- future base equals exact F3;
- no diagnostic candidate equals future base;
- no historical record is rewritten.

Expected: PASS.

- [ ] **Step 4: Commit authority freeze artifacts**

Commit message:
`docs: freeze B-AUX T4 reconciliation authority map`

---

### Task 2: Create the T4 test-oracle amendment

**Files:**
- Create: `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/test-matrix-amendment.json`
- Create: `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/publication-state-machine.md`

**Interfaces:**
- Consumes: Task 1 authority map and approved reconciliation spec.
- Produces: exact future T4 behavioral oracle consumed by Task 3 execution packet.

- [ ] **Step 1: Encode the publication state machine**

Define exact states:

`PRIVATE_STAGING -> PRIVATE_VERIFIED -> COMMIT_ATTEMPT -> PUBLISHED`

Refusal states:
- `PRECOMMIT_REFUSED`
- `PUBLICATION_RACE_REFUSED`
- `UNSUPPORTED_PUBLICATION_PRIMITIVE`

Post-commit diagnostic state:
- `PUBLISHED_DIAGNOSTIC_FAILURE`

Rules:
- only atomic no-replace rename transitions `PRIVATE_VERIFIED -> PUBLISHED`;
- no transaction rollback transition exists after `PUBLISHED`;
- no content transformation/write occurs after commit.

- [ ] **Step 2: Amend `PUBLICATION_RACE_OR_PARTIAL_COMMIT`**

Preserve the old oracle verbatim as historical input in the amendment file, then add the exact superseding oracle:

> Every pre-commit failure leaves the final destination absent. Publication occurs only after complete private staged verification and uses atomic no-replace rename as the commit point. If rename succeeds, publication is committed and is not automatically rolled back. Any later diagnostic failure is reported distinctly and leaves the generation ineligible for admission without unsafe namespace mutation.

- [ ] **Step 3: Define exact future T4 test ownership**

Map these required tests to future T4:

1. `test_precommit_stage_verification_failure_leaves_destination_absent`
2. `test_tampered_or_extra_stage_refuses_before_publication`
3. `test_existing_generation_refuses_without_mutating_occupant`
4. `test_two_writer_atomic_no_replace_race_has_exactly_one_winner`
5. `test_atomic_publish_preserves_verified_staged_object_identity`
6. `test_no_content_write_occurs_after_publication_commit`
7. `test_postcommit_diagnostic_failure_does_not_withdraw_and_never_admits`
8. `test_source_identity_and_bytes_remain_unchanged`
9. `test_unsupported_atomic_primitive_refuses_before_publication`

- [ ] **Step 4: Define CLI output assertions**

Future CLI tests require successful machine-readable output to include:
- operation status;
- `full_release_manifest_digest`;
- `source_file_set_digest`;
- `release_file_set_digest`;
- published path when applicable;
- deterministic refusal/diagnostic stage and reason otherwise.

Verify-only must assert zero publication writes.

- [ ] **Step 5: Validate amendment coverage**

Programmatically assert:
- all nine required future tests are present;
- old and new publication oracles are both present;
- `PUBLISHED_DIAGNOSTIC_FAILURE` is distinct from pre-commit refusal;
- no rollback-after-publish requirement remains.

Expected: PASS.

- [ ] **Step 6: Commit test-oracle amendment**

Commit message:
`docs: amend Manifest-v2 T4 publication oracles`

---

### Task 3: Create the reconciled T4 task-DAG amendment and execution packet

**Files:**
- Create: `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/task-dag-amendment.json`
- Create: `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/t4-execution-packet.json`

**Interfaces:**
- Consumes: Tasks 1–2.
- Produces: exact future peer-worker authority and downstream unlock rules.

- [ ] **Step 1: Add reconciled T4 node**

Create logical node `T4R`:

- depends on exact F3;
- supersedes only old T4 publication transaction semantics;
- preserves the existing four-path T4 write domain;
- produces candidate freeze `F4R`;
- requires TDD, independent peer review, and exact-candidate peer verification.

Do not delete historical T4 from the original DAG.

- [ ] **Step 2: Rebind downstream dependency**

Amend future execution semantics so:
- T5 consumes `F4R`, not failed/historical T4 candidates;
- T5 remains locked until exact review + verification PASS for the new T4R candidate.

- [ ] **Step 3: Freeze the future execution packet**

Require:
- task ID `B-AUX-MANIFEST-V2-T4R`;
- base SHA/tree bound to exact verified F3;
- write domain = the exact four paths from the spec;
- allowed synthetic-only local filesystem work;
- required publication state-machine/test-matrix refs;
- requested worker = peer/top-level Luna Medium;
- no native-subagent writer fallback;
- exact candidate branch naming convention;
- exact unique worker terminal-receipt path under `.orchestration/worker-receipts/B-AUX/B-AUX-MANIFEST-V2-T4R/<WORKER_GENERATION>.json`;
- required commit + non-force push of terminal candidate/evidence;
- forbidden actions copied from spec.

- [ ] **Step 4: Add explicit failed-candidate guard**

Execution packet must state:

`c3c35bdf197524032963f12d18f13e58b5b92173` and every repair-generation candidate are read-only diagnostic references and MUST NOT be cherry-picked wholesale or used as the task base.

Studying individual tests/diffs is allowed; new implementation must satisfy TDD from exact F3.

- [ ] **Step 5: Validate task-DAG and packet**

Assert:
- only T4 semantics are superseded;
- F3 is the only implementation base;
- T5 depends on F4R;
- no fifth write path exists;
- worker mode is peer thread / Luna Medium;
- protected/provider/Gate/Atlas/main actions remain forbidden.

Expected: PASS.

- [ ] **Step 6: Commit task-DAG amendment and packet**

Commit message:
`docs: define reconciled Manifest-v2 T4R execution packet`

---

### Task 4: Produce reconciliation receipt and B-AUX resume handoff

**Files:**
- Create: `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/reconciliation-receipt.json`
- Create: `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/baux-resume-handoff.md`

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces: reviewed authority package and one future steer/handoff for the already-claimed B-AUX Main Controller.

- [ ] **Step 1: Write reconciliation receipt**

Record:
- spec SHA;
- plan SHA;
- authority-map SHA;
- test-matrix amendment SHA;
- task-DAG amendment SHA;
- T4R execution packet SHA;
- future base = F3;
- historical candidates = diagnostic-only;
- product files changed = false;
- Atlas/controller changed = false;
- Gate promotion = false;
- T5 = LOCKED_PENDING_F4R.

- [ ] **Step 2: Write B-AUX resume handoff**

The handoff instructs existing B-AUX Main Controller to:
- keep its current claimed coordination ref;
- fresh-fetch this reconciliation package;
- change terminal area state from blocked only after recording the newly approved T4R authority;
- dispatch exactly one T4R peer Luna Medium writer from exact F3;
- use Peer Worker Lifecycle v2;
- require independent peer review and exact verification;
- never reuse the failed `c3c35...` candidate as base;
- stop again on any new authority/write-domain contradiction.

Do not yet send the steer during this plan task.

- [ ] **Step 3: Run whole-package consistency validation**

Verify:
- all JSON parses;
- all referenced SHAs/paths are present;
- historical old plan/design remain unchanged;
- branch diff contains only new reconciliation docs/artifacts;
- no product/shared-authority mutation.

Expected: PASS.

- [ ] **Step 4: Run fresh review**

Use `requesting-code-review` in the execution environment against:
- approved reconciliation spec;
- this plan;
- authority map;
- oracle amendment;
- task-DAG amendment;
- execution packet;
- resume handoff.

Critical/Important findings block handoff.

- [ ] **Step 5: Apply verification-before-completion**

Before any `READY_FOR_T4R_EXECUTION` claim, fresh-verify exact branch head/tree and artifact set.

- [ ] **Step 6: Commit final reconciliation package**

Commit message:
`docs: finalize B-AUX T4 publication reconciliation package`

## Six-Cycle Plan Refinement

### Cycle 1 — Root-cause fidelity
The plan changes the publication contract, not another local rollback implementation.

### Cycle 2 — Historical preservation
Original design/plan/oracle and failed candidates remain immutable historical evidence; new artifacts explicitly supersede only T4 transaction semantics.

### Cycle 3 — Exact-base discipline
Future implementation restarts from verified F3 and cannot launder failed repair candidates into accepted lineage.

### Cycle 4 — Transaction clarity
All fallible content verification is pre-commit; atomic no-replace rename is the sole publication commit point.

### Cycle 5 — Downstream safety
T5 remains locked until a new F4R candidate passes independent review and exact verification.

### Cycle 6 — Scope economy
No product code, schema, runtime reader, Atlas/controller, protected media, provider, Gate, or canonical-main action occurs during reconciliation.
