# ROOT L — BOUNDED OPERATIONAL-SUBSTRATE RELIABILITY REMEDIATION
## Resume the existing Root-L DeepSeek session

YOU ARE CONTINUING ROOT L — GATE-2 RELIABILITY SOFTWARE COMPLETION.

This is NOT a new Goal and NOT a broad redesign.

The owner explicitly authorizes a bounded continuation from the current durable Root-L head to close the remaining load-bearing operational-substrate reliability defects identified by owner/coordinator review.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

Assigned branch:
`execution/software-architecture-completion-20260925-v1/root-l-gate2-reliability-completion`

AUTHORIZED_CONTINUATION_START_SHA:
`076d3ee3a3d4fb5831bb0281e7cbf7e6fb36504d`

Canonical main must still be:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Binding master design blob:
`bd82a8a878ff28771ff57f98ad617655869c1df7`

Binding master execution-plan blob:
`54a882314f2abcb3e9dacb18c0fd478837591373`

Read-only owner/coordinator adjudication:
`docs/handoffs/software-architecture-completion-20260925-v1/reviews/ROOT_L_OWNER_COORDINATOR_REVIEW_BOUNDED_SUBSTRATE_REMEDIATION_REQUIRED.md`

Expected adjudication blob:
`ec6786235c23174b7227389c6374e9f9c96cb08d`

Read that adjudication in full before changing anything.

If the Root-L remote branch is not exactly at the authorized continuation SHA, or any binding blob differs, fail closed with:

`GOAL_BLOCKED_AUTHORIZATION`

Do not silently rebase, merge, or guess.

======================================================================
1. AUTHORITY
======================================================================

Existing Root-L Gate-2/durable-state authority remains in force.

For THIS continuation, the owner additionally grants writes ONLY as required for the explicitly enumerated L2-R0..L2-R6 defects to:

- `experiments/persistent_local_index/storage.py`
- `experiments/persistent_local_index/indexer.py`
- `experiments/persistent_local_index/model_space.py`
- `experiments/persistent_local_index/tests/test_storage.py`
- `experiments/persistent_local_index/tests/test_indexer.py`
- `experiments/persistent_local_index/tests/test_model_space.py`
- `tests/vip_fvs/adversarial/test_k_resume_determinism.py`
- directly relevant Root-L reliability tests under `tests/gate2/**`
- `.orchestration/software-architecture-completion-20260925-v1/goals/root-l/**`

This is NOT general Root-K ownership.

Do NOT modify:

- `experiments/persistent_local_index/search.py`
- K coordinator/source/retrieval/local-semantic adapters
- Root-G product
- Root-H verifier
- Root-I/J/M product
- canonical main
- sibling branches

No provider/model activity.
No model download.
No protected/archive media.
No real archive-scale workload.
No infrastructure adoption.
No Gate promotion.
No force push.
No destructive Git.

Normal non-force pushes to Root L are authorized.

======================================================================
2. PRESERVE ACCEPTED ROOT-L CLOSURES
======================================================================

Do not reopen or weaken without a regression:

- F Tasks 1–5 compatibility;
- the accepted DEF-4 generation-specific writer-lock-before-open repair;
- Task 6 fault/recovery contracts;
- Task 7 decision reducer;
- Task 8 evidence bundle;
- Task 9 independent verifier;
- Task 10 deterministic synthetic protocol;
- Root-G ReviewBundle fail-closed analysis;
- NOT_OBSERVED discipline;
- no infrastructure adoption.

The continuation exists to close defects in the K operational substrate that Root L itself discovered while completing reliability.

======================================================================
3. L2-R0 — REPAIR MACHINE-READABLE ROOT-L STATE
======================================================================

Current defect:

`.orchestration/software-architecture-completion-20260925-v1/goals/root-l/problems/produced_contract_deltas.json`

is invalid JSON because the DELTA-L-4 and DELTA-L-5 objects are not separated by a comma.

Required closure:

1. repair the syntax without losing any recorded content;
2. recursively identify every tracked `*.json` under Root-L's durable-state directory;
3. parse each with the Python stdlib JSON parser;
4. include that parse audit in final verification;
5. no silent deletion of historical findings.

This is a durable-state repair, not product semantics.

======================================================================
4. L2-R1 — REMOVE THE STALE DEF-4 STRICT-XFAIL MARKER
======================================================================

The owner now explicitly authorizes the exact K adversarial test file.

Current state:

`test_refused_second_writer_leaves_the_generation_untouched`

already asserts the correct post-DEF-4 behavior but is decorated with a strict xfail documenting the old defect.

Required closure:

- remove only the obsolete xfail expectation;
- preserve the test body and its safety assertions;
- prove it passes as a normal mandatory test;
- do not weaken it into a looser assertion.

The expected effect is removal of the one artificial whole-tree failure.

======================================================================
5. L2-R2 — SHORT VECTOR APPEND MUST NOT ADVANCE AUTHORITY
======================================================================

Reproduce the short-append defect first.

Current risk:

`append_source_segment` computes the future committed byte count from intended payload length, writes the payload, then advances SQLite authority without independently proving the actual physical file reached that exact byte length.

Required invariant:

```
DB_COMMITTED_VECTOR_BYTES
MAY_ADVANCE
IFF
PHYSICAL_VECTOR_FILE_SIZE == prior_committed_bytes + exact_payload_bytes
```

Required behavior:

- independently check achieved file size after write + flush/fsync and before DB authoritative counts/provenance commit;
- if physical size is shorter than intended, fail closed before DB commit;
- restore/truncate the file to the prior committed-byte boundary;
- do not zero-extend or fabricate missing vector bytes;
- preserve prior committed rows and samples;
- next writer can reopen/reconcile the prior committed generation successfully;
- a physical excess caused by a failed pre-commit attempt remains an uncommitted tail recoverable by existing truncation semantics.

Do not treat Python `write()` return value alone as measured authority.

TDD this with a real on-disk short-write simulation and positive controls.

======================================================================
6. L2-R3 — POST-COMMIT MIRROR FAILURE MUST NOT REPORT FAILED
======================================================================

Current risk:

Rows/vectors/SQLite can be durably COMPLETE and then the informational manifest-mirror refresh raises. The outer per-source exception path reports FAILED, contradicting durable state.

Required behavior:

- failures before authoritative DB/vector commit remain FAILED;
- failure of only the post-commit manifest mirror yields source disposition INDEXED;
- include a deterministic non-fatal detail naming the mirror-refresh defect;
- do not roll back or rewrite already committed rows merely to make the manifest mirror succeed;
- restart/reconcile must repair the stale-lower mirror;
- mirror failure must not hide subsequent data-integrity failure.

Prefer preserving public function signatures.

A private internal typed condition/exception or equivalent internal result is allowed if it is the smallest correct design.

======================================================================
7. L2-R4 — CROSS-GENERATION ROOT SERIALIZATION
======================================================================

Reproduce the existing race:

two writers with different generation IDs against one index root can both pass the sibling-generation compatibility check before either first manifest is visible.

This violates the v1 one-generation-per-index-root rule.

Required invariant:

```
AT_MOST_ONE_GENERATION_ID
MAY_WIN
THE_FIRST-PUBLICATION / ROOT-COMPATIBILITY DECISION
FOR_ONE_INDEX_ROOT
```

The exact locking/claim implementation is NOT preselected.

Because this may require a new internal synchronization design, invoke Superpowers brainstorming before freezing the implementation if more than one plausible mechanism exists.

Constraints:

- local-only mechanism;
- no Redis/Kafka/external lease/service;
- deterministic acquisition order;
- no deadlock with the accepted generation-specific WriterLock;
- preserve DEF-4: a writer refused by the generation-specific writer lock must not create generation state;
- do not silently switch the architecture to multi-generation-per-root;
- same-generation concurrent writers still fail closed as before;
- different-generation concurrent writers cannot both publish/initialize successfully;
- a losing new-generation writer must not leave a second usable generation identity behind.

Fresh real-process concurrency tests are required; do not prove this only with sequential mocks.

======================================================================
8. L2-R5 — LATE REFUSAL MUST PRESERVE RECOVERABLE STATE
======================================================================

Reproduce the current late-refusal/bricking case.

The key failure class is:

- existing persisted generation state exists;
- manifest is missing/stale/inconsistent;
- requested spec is incompatible or textually colliding;
- current open path writes/replaces identity-bearing state before the persisted DB identity check refuses.

Required behavior:

- inspect existing authoritative identity state before rewriting identity-bearing manifest content when such state exists;
- refuse incompatible persisted state before any identity rewrite;
- preserve the last recoverable committed generation;
- no automatic migration;
- no normalization such as `g1` -> `g1/` may rewrite authority before compatibility is established;
- incidental SQLite WAL/SHM behavior must not be counted as a successful identity transition;
- restart with the original valid identity must remain possible after the refused incompatible attempt.

Use read-only/preflight access where needed.

If truly impossible to inspect without unavoidable mutation in SQLite, document and test the narrow unavoidable filesystem side effects while still proving no identity/data authority is rewritten. Do not use that as an excuse for manifest or generation-state mutation.

======================================================================
9. L2-R6 — GENERATION-ID PATH CONFINEMENT
======================================================================

A caller may construct `GenerationSpec` directly; `GenerationSpec` and `index_inputs` are part of K's public interface.

Do not rely on the CLI being the only caller.

Required validation:

- generation_id is a string;
- non-empty;
- one relative path component only;
- not `.` or `..`;
- no `/`;
- no `\`;
- no NUL;
- not absolute;
- after joining, the generation root remains exactly one child of `index_root/generations`.

Do not unnecessarily require all callers to use a new scientific/identity format if path confinement alone closes the defect.

Normal derived 64-hex IDs must continue to pass.

Required negative tests include:

- `../escape`;
- `a/b`;
- `a\\b`;
- absolute POSIX path;
- absolute/drive-shaped Windows-like path where relevant to the portable validator;
- empty;
- `.`;
- `..`;
- NUL-bearing value.

Every rejected case must create no out-of-root artifact.

Place the validation at the earliest authoritative boundary so all direct `open_or_create_generation` / `index_inputs` callers are protected.

======================================================================
10. K PUBLIC-INTERFACE DIGEST
======================================================================

Before implementation run the frozen K digest tool and record:

`K_PUBLIC_INTERFACE_DIGEST_BEFORE`

After the exact repaired product state run it again and record:

`K_PUBLIC_INTERFACE_DIGEST_AFTER`

Preferred:

```
BEFORE == AFTER ==
ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18
```

Do not alter public signatures/dataclass fields/wire identifiers merely for convenience.

If a load-bearing repair truly requires a digest change:

- preserve the exact old/new digest;
- identify the symbol/schema descriptor responsible;
- treat it as a produced contract delta;
- rerun all relevant K/L consumers;
- do not hide it.

======================================================================
11. ITEMS THAT REMAIN OUT OF THIS CONTINUATION
======================================================================

Do NOT edit:

### DELTA-L-3 / shared workspace resolver

Route to Root N convergence.

The five new `src/gate2/**` modules are inside explicit owner authority even though the historical observed-path resolver does not admit them.

### DELTA-L-4 / Root-G real-source service

Keep the orphan-refinement / bare-ValueError residual explicit.

It is fail-closed and not part of this continuation.

### DEF-8 G→K bridge

Route to Root N.

### Empirical work

Archive-scale workload, real torch/model runtime, failure-rate/SLA evidence, infrastructure adoption remain NOT_OBSERVED.

======================================================================
12. EXECUTION METHOD
======================================================================

Use Superpowers by trigger.

Mandatory:

- behavior change -> TDD;
- unexpected failure -> systematic-debugging;
- completion -> verification-before-completion;
- new internal synchronization architecture for L2-R4 -> brainstorming before implementation if design is not already mechanically determined;
- multiple genuinely independent READY read-only/test lanes -> dispatching-parallel-agents.

Keep the parent/root context as control plane.

Suggested independent fronts:

- short-append reproduction/test design;
- mirror-failure semantics;
- cross-generation concurrency architecture/reproduction;
- late-refusal persistence reproduction;
- generation-id path confinement;
- stale-xfail + machine-readable-state cleanup;
- final fresh falsification.

Serialize overlapping writers to `storage.py` / `indexer.py`.

Do not manufacture concurrency.

======================================================================
13. REQUIRED FRESH FALSIFICATION
======================================================================

Fresh lanes that did not author fixes must attack at least:

SHORT APPEND
- short physical write;
- partial write then exception;
- correct full write;
- DB failure after full physical append;
- reopening after refused short append.

MIRROR
- mirror refresh exception after commit;
- mirror stale-lower restart repair;
- pre-commit failure remains FAILED;
- thumbnail-failure semantics remain unchanged.

CONCURRENCY
- same generation / two writers;
- different generation IDs / same index root;
- incompatible semantic spaces;
- synchronized race window repeated multiple times;
- no deadlock;
- loser leaves no second usable generation.

LATE REFUSAL
- manifest missing + existing matching DB state;
- manifest missing + incompatible DB generation_id;
- text collision / normalization form;
- original valid spec can reopen after incompatible refusal;
- no authority rewrite before refusal.

PATH CONFINEMENT
- traversal;
- absolute;
- slash/backslash;
- dot forms;
- NUL;
- honest derived ID.

REGRESSION
- original DEF-4 test now mandatory and green;
- persistent local index suites;
- K adversarial resume/determinism;
- Gate-2 Tasks 6–10;
- Root-K interface digest.

======================================================================
14. VERIFICATION
======================================================================

At the exact final product state run at minimum:

- complete `tests/gate2`;
- complete `experiments/persistent_local_index/tests` excluding only the already-authorized torch embedding test if torch remains absent;
- complete `tests/vip_fvs`;
- canonical whole repository test command used by Root L;
- original DEF-4 test without xfail;
- new short-append/mirror/concurrency/late-refusal/path-confinement tests;
- K public-interface digest at least three times for determinism;
- Root-L recursive JSON parse audit;
- workspace verifier for applicability observation only;
- scope audit;
- secret audit;
- verification-before-completion.

Expected whole-tree result:

```
NO UNEXPLAINED FAILED TEST
```

Existing skips/xfails unrelated to this continuation may remain only when their reasons still describe real unresolved behavior.

A fixed-defect xfail may not remain stale.

Then:

1. fetch origin;
2. non-force push Root L;
3. fetch/read back;
4. prove local Root-L HEAD == remote Root-L HEAD;
5. prove canonical main unchanged.

======================================================================
15. SHA SEMANTICS
======================================================================

Report separately:

- `PRODUCT_TERMINAL_SHA` = last source/schema/test-changing commit;
- `FINAL_REMOTE_ROOT_L_SHA` = final durable branch head.

Do not call a docs/state-only commit the product terminal.

======================================================================
16. SUCCESS CONDITIONS
======================================================================

Do NOT claim completion unless:

```
ROOT_L_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE

DEF4_SINGLE_WRITER_INIT=PASS
SHORT_VECTOR_APPEND_FAIL_CLOSED=PASS
POST_COMMIT_MIRROR_DISPOSITION=PASS
CROSS_GENERATION_ROOT_SERIALIZATION=PASS
LATE_REFUSAL_PRESERVES_RECOVERABLE_STATE=PASS
GENERATION_ID_PATH_CONFINEMENT=PASS

STALE_DEF4_XFAIL_REMOVED=PASS
ROOT_L_MACHINE_READABLE_STATE=PASS

TASK_6_FAULT_RECOVERY=PASS
TASK_7_DECISION_REDUCER=PASS
TASK_8_EVIDENCE_BUNDLE=PASS
TASK_9_INDEPENDENT_VERIFIER=PASS
TASK_10_SYNTHETIC_PROTOCOL=PASS
TASK_11_FINAL_PROOF=PASS

K_PUBLIC_INTERFACE_DIGEST_REPORTED=PASS
WHOLE_REPOSITORY_NO_UNEXPLAINED_FAILURE=PASS

INFRASTRUCTURE_ADOPTION=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
REAL_WORKLOAD_RUN=NO
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
```

======================================================================
17. DURABLE HANDOFF
======================================================================

Update:

`.orchestration/software-architecture-completion-20260925-v1/goals/root-l/handoff.json`

Preserve prior evidence and add/update:

- CONTINUATION_START_SHA
- PRODUCT_TERMINAL_SHA
- FINAL_REMOTE_ROOT_L_SHA
- L2_R0_MACHINE_READABLE_STATE
- L2_R1_STALE_XFAIL
- L2_R2_SHORT_VECTOR_APPEND
- L2_R3_POST_COMMIT_MIRROR
- L2_R4_CROSS_GENERATION_SERIALIZATION
- L2_R5_LATE_REFUSAL
- L2_R6_GENERATION_ID_CONFINEMENT
- K_PUBLIC_INTERFACE_DIGEST_BEFORE
- K_PUBLIC_INTERFACE_DIGEST_AFTER
- FRESH_FALSIFICATION_RESULT
- OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS
- REMAINING_N_O_RESIDUALS

Also repair/update `problems/produced_contract_deltas.json` so it remains valid machine-readable JSON and accurately marks fixed versus still-routed deltas.

======================================================================
18. TERMINAL RESPONSE
======================================================================

Return compactly:

```
STATUS=
PROGRAM_ID=software-architecture-completion-20260925-v1
ROOT_ID=root-l-gate2-reliability-software-completion

CONTINUATION_START_SHA=076d3ee3a3d4fb5831bb0281e7cbf7e6fb36504d
PRODUCT_TERMINAL_SHA=
FINAL_REMOTE_ROOT_L_SHA=
REMOTE_DURABILITY=

L2_R0_MACHINE_READABLE_STATE=
L2_R1_STALE_XFAIL=
L2_R2_SHORT_VECTOR_APPEND=
L2_R3_POST_COMMIT_MIRROR=
L2_R4_CROSS_GENERATION_SERIALIZATION=
L2_R5_LATE_REFUSAL=
L2_R6_GENERATION_ID_CONFINEMENT=

DEF4_SINGLE_WRITER_INIT=
TASK_6_FAULT_RECOVERY=
TASK_7_DECISION_REDUCER=
TASK_8_EVIDENCE_BUNDLE=
TASK_9_INDEPENDENT_VERIFIER=
TASK_10_SYNTHETIC_PROTOCOL=
TASK_11_FINAL_PROOF=

K_PUBLIC_INTERFACE_DIGEST_BEFORE=
K_PUBLIC_INTERFACE_DIGEST_AFTER=

TEST_SUMMARY=
WORKSPACE_VERIFIER=
FRESH_FALSIFICATION_RESULT=

OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS=
REMAINING_N_O_RESIDUALS=

INFRASTRUCTURE_ADOPTION=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
REAL_WORKLOAD_RUN=NO
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO

HANDOFF_PATH=.orchestration/software-architecture-completion-20260925-v1/goals/root-l/handoff.json

NEXT_SAFE_ACTION=
```

For a clean terminal:

`NEXT_SAFE_ACTION=OWNER_COORDINATOR_REVIEW_REMEDIATED_ROOT_L; DO NOT_MERGE_MAIN`

STOP.
