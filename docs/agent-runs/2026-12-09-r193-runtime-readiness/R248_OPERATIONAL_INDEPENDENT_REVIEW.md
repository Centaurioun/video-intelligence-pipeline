# R248 Operational Independent Review

**Task:** `VIP07-R248-OPERATIONAL-IMPLEMENTATION`  
**Candidate:** `239582e38f7344a917e23300d27c708bea2f4ec2`  
**Tree:** `304707ec8d76228f3bf70f2e56896fa5b384b3e3`  
**Disposition:** `MATERIAL_FINDING / SOURCE_REVIEW_ONLY`

## Findings

### P2 — BUILD and RETRIEVAL APIs are not composed by a production supervisor entrypoint

**Paths:** [pilot_index.py](/Users/yusuf/.codex/worktrees/78fc/video-intelligence-pipeline/src/vip_fvs/pilot_index.py:67), [pilot_retrieval.py](/Users/yusuf/.codex/worktrees/78fc/video-intelligence-pipeline/src/vip_fvs/pilot_retrieval.py:136), [test_r248_operational_runtime.py](/Users/yusuf/.codex/worktrees/78fc/video-intelligence-pipeline/tests/vip_fvs/integration/test_r248_operational_runtime.py:61)

**Impact:** R248 provides guarded BUILD and RETRIEVAL operations as separate callable APIs, but the reviewed tree contains no production call site that connects them through the existing supervised attempt. Consequently the intended same-session handoff, Record B creation before retrieval, independent admission/attestation boundary, and Record C reconciliation are not demonstrated as one supervised execution. The integration test named for R248 covers only a test-only BUILD-authority projection and budget identity; it does not exercise the composition. This leaves A01 and the central operational composition claim unverified in code despite sound-looking component boundaries.

**Evidence:** A repository search for `build_actual_pilot_index` and `retrieve_actual_pilot_video_windows`, excluding their definitions and narrow unit tests, found only the definitions/internal delegation and no caller. `PilotAttemptRunner` supervises its configured command and writes terminal Record C, while the BUILD and RETRIEVAL APIs are defined independently; the R248 integration test at lines 61–75 invokes neither. Existing nonqualifying fixtures exercise output artifact inspection/checkpoint validation and synthetic authority projection, but not the full BUILD-to-RETRIEVAL supervised lifecycle. This is an integration/coverage gap; no model execution or qualification claim follows from it.

## Reviewed controls

- **Independent trust provenance, role policy, and test-only classification:** the root-pinned loader checks a separately approved digest and helper identity; parsed v1 config is BUILD-only, while v2 requires an explicit closed role list and the separate role-enabled scope. The examined operational verifiers require the pinned role and reject test-only proofs.
- **Status freshness, revocation, and rollback:** release and output proofs revalidate current release-bound issuer status and configuration identity. The status commitment is derived without circularly signing its own digest; current status must be active and unexpired at verification. I found no material rollback bypass in the reviewed paths.
- **Startup binding and reservation:** actual startup validates the release/binding/runtime scope, installs telemetry limits, and enters the existing one-shot operational scope, which consumes the reservation before the controlled loader constructs the runtime.
- **Model/session and cumulative accounting:** the loader requires distinct point/video wrappers sharing the controlled encoder; the runtime retains the same phase budget. BUILD checkpoints require zero queries; retrieval checks telemetry and ceilings, reserves/finishes a query against the shared budget, and writes cumulative terminal phase evidence.
- **Records A/B/C and output attestation:** the existing attempt/reservation and consumed marker (A), immutable BUILD checkpoint plus independently reopened sealed artifacts (B), and supervisor-owned terminal attempt record (C) have separate responsibilities. Output attestation is a separate pinned-role signature over reopened evidence; BUILD does not directly publish actual-pilot admission. The missing end-to-end caller noted above prevents confirmation that these components are wired together in one supervised lifecycle.
- **Retrieval boundary:** retrieval requires separate pinned RETRIEVAL authority, exact actual-pilot admitted artifact commitments, the authorized query digest, a live matching runtime and shared budget, and telemetry checks around encoding/ranking.
- **Protected implementations and synthetic compatibility:** the candidate diff leaves the protected qualification/loader/runtime implementation paths named in the receipt unchanged. Existing synthetic-path tests and code remain present; the changed actual-admission verifier continues to reject pre-run releases in favor of a verifier-issued output attestation.

## Scope and evidence

Confirmed checkout `HEAD` equals the requested candidate SHA and its tree equals the requested tree SHA. The worktree was clean at review start; checkout was detached (`git branch --show-current` returned empty), so no branch switch was made. The commit identifies the requested branch name `codex/vip07-r193-runtime-readiness-20261209`.

Inspected `AGENTS.md`, `R248_OPERATIONAL_IMPLEMENTATION_RECEIPT.md`, the candidate change list/diff, the changed authority, runtime, execution, output evidence, retrieval, trust configuration, persistence, and test paths. Targeted source searches and reads traced role checks, status refresh, reservation consumption, runtime startup, model/session identity, budget snapshots, output inspection/attestation, admission, retrieval, terminal evidence, and supervisor finalization.

Commands used: `pwd`, `git status --short --branch`, `git rev-parse HEAD`, `git rev-parse HEAD^{tree}`, `git branch --show-current`, `git show --stat`, `git diff-tree --name-status`, targeted `git show --unified=5`, targeted `rg -n` call-site/control searches, and `sed`/`nl` reads of relevant functions and tests. No tests or runtime execution were performed.

This is an independent source review, not certification or operational approval. No model was loaded, no inference ran, no real or protected media was inspected, no provider was called, and no trust configuration was activated. Static inspection cannot establish deployment state, issuer custody/status, rights clearance, Stage 2 authorization, or actual-pilot qualification. The implementation receipt's test results were not rerun. The proposed output/lifecycle test modules are absent; no finding is based on filename parity. Equivalent component-level fixture coverage exists, but it does not close the supervised composition gap above.

## Focused R248-R1 P2 successor confirmation

**Successor candidate:** `b8b669f7a4346d1b4d128169a2e19994040d3810`  
**Tree:** `c431bb09e4a06e4ae44f56443350f6f1fe54b4ce`  
**Live branch check:** `git fetch origin codex/vip07-r193-runtime-readiness-20261209` resolved this commit; `git ls-remote` reported the same SHA for `refs/heads/codex/vip07-r193-runtime-readiness-20261209`. The existing review worktree remains on the original immutable candidate with only this memo untracked; the successor was inspected by object-qualified `git show`, without checkout or source modification.

### 1. Executable connection — partially resolved; exact command-to-entrypoint dispatch remains unproven

The successor adds a concrete callable production lifecycle at `src/vip_fvs/pilot_execution.py:244-394`. It composes runtime startup, actual BUILD, independent output verification, admission, retrieval authorization, exact snapshot authentication, and same-session retrieval through `_sequence_pilot_lifecycle` (`:209-241`). Thus the previous absence of any production lifecycle composition function is resolved.

The existing supervisor at `src/vip_fvs/pilot_execution.py:408-437, 489-497` enforces that the command it runs equals the command recorded in the operational reservation, and launches that exact command as a child process. However, the successor contains no CLI/module dispatcher, command factory, or other code connecting the signed `execution_command` to `run_actual_pilot_lifecycle`. The lifecycle docstring (`:248-255`) states that the caller invokes it from that command, but the supervisor itself treats the command as opaque. Therefore exact command identity and supervision are enforced, while command-to-entrypoint reachability is not demonstrated. The real final command need not be known now to add or test a fixed invocation mechanism.

**Disposition:** The original P2 is narrowed but remains open on dispatch integration. Evidence: targeted search of the successor `pilot_execution.py` found `run_actual_pilot_lifecycle` only as a definition; the supervisor's `subprocess.Popen(list(command), ...)` executes the supplied list without checking what entrypoint it reaches.

### 2. Authority handoff — no separate material finding

`read_attempt_operational_handoff` returns envelope bytes as candidates and documents that pinned signature, status, role, and independent-commitment verification must follow (`pilot_execution.py:117-131`). The lifecycle derives a canonical payload digest from each envelope (`:186-206`, `:323-360`) and passes both to the existing pinned output/retrieval verifiers. Those verifiers do not accept these derived values as sufficient authority: they enforce closed payload schemas, signature/digest validity, pinned issuer identity and role, current status, and critical claim equality against the release, BUILD authority, and observed output (`pilot_authority.py:1268-1319, 1347-1505`). The envelope-provided `expected_payload` is an equality check against its own parsed payload, not an independent source; critical security claims are separately derived and compared in those verifier contracts. I found no evidence that the lifecycle treats the incoming envelope or its calculated digest as an independently approved commitment.

**Disposition:** No material finding for this point within the focused source review. The operational provenance/custody and actual deployment of the pinned configuration remain outside scope and unverified.

### 3. Lifecycle evidence — useful nonqualifying fixture; supervisor-success reconciliation remains untested

The shared sequencer enforces identity continuity for the runtime and budget across BUILD, retrieval authorization, and retrieval result (`pilot_execution.py:219-240`). The new fixture module exercises ordered startup/build/output/admission/authorization/retrieval callbacks with one fake runtime and one budget identity, then writes terminal phase evidence and calls `PilotAttemptRunner._finish` directly (`tests/vip_fvs/integration/test_r248_operational_lifecycle.py:84-171`). This is meaningful nonqualifying evidence for the sequencer and Record B/Record C linkage. It does **not** run that successful lifecycle through `PilotAttemptRunner.run`; the only direct runner test in that module exercises missing-handoff failure and confirms refusal/no retry (`:43-81`). The reconciliation fixture manually marks the supervisor record successful and invokes its finalizer, so it does not prove the runner's actual child-exit, terminal telemetry, and final Record C behavior after a completed composed lifecycle.

**Disposition:** Partial evidence for sequencing, same-object runtime/budget handoff, and Record B/C digest reconciliation; full supervised success-path evidence remains open. The fixture invokes the production sequencer, but substitutes all stage operations and is not a qualification or actual pilot. No issue is raised for absent proposed test-module filenames.

### Focused conclusion and limits

R1 provides the production lifecycle callable and retains the pinned authority contracts. It does not yet demonstrate the exact supervisor command reaching that callable, nor a successful composed child lifecycle finalized through `PilotAttemptRunner.run`. The original P2 therefore remains open, narrowed to command-dispatch reachability and successful supervisor integration evidence. This confirmation used read-only object inspection (`git show`, `git diff --stat/name-status`, targeted `rg`, and line-numbered `git show` excerpts); no tests or runtime execution were performed. No model was loaded, real/protected media inspected, trust activated, or actual admission/retrieval performed. This is not certification.

## Focused R248-R1-C final checks

**Candidate:** `3bc9a8798e65b5600b99a7d8c32be73ace5b2a9c`  
**Tree:** `ab8ae2fefdf23f444f2dec7991eace1fe52a7395`  
**Live branch verification:** fetched `origin/codex/vip07-r193-runtime-readiness-20261209`; `FETCH_HEAD` and `git ls-remote` both matched the requested SHA, and its tree matched the requested tree. Inspected candidate blobs by `git show`; did not switch the worktree. The model setting for this review is GPT-6 Luna / Medium.

1. **PASS — supervised child reaches `run_actual_pilot_lifecycle` and test-only authority is refused.** The child command explicitly imports and calls the production entrypoint with a fixture-issued test-only release, then asserts the supervisor result is failed, stderr contains `ACTUAL_PILOT_VERIFIED_RELEASE_REQUIRED`, Record C reports failure, no BUILD checkpoint is recorded, and no index path was created. Evidence: `tests/vip_fvs/integration/test_r248_operational_lifecycle.py:28-53`; entrypoint test-only gate is `src/vip_fvs/pilot_execution.py:244-281`. This demonstrates exact command dispatch through `PilotAttemptRunner` for the refusal path (`pilot_execution.py:408-437, 489-497`).

2. **PASS — successful nonqualifying child runs under `PilotAttemptRunner.run` and A/B/C reconcile through its finalizer.** The test starts `PilotAttemptRunner.run` on a child command, the child consumes the reservation (A), writes BUILD checkpoint B and terminal phase evidence using a fixture lifecycle, and exits successfully. The runner itself performs terminal finalization; assertions then reopen B and compare its attempt/checkpoint identity to consumed A and supervisor-owned C, including the final retrieval budget/result evidence. Evidence: `tests/vip_fvs/integration/test_r248_operational_lifecycle.py:187-257, 260-303`; supervisor launch/finalization paths are `src/vip_fvs/pilot_execution.py:489-559, 619-683`.

**Limitations:** The successful child is deliberately nonqualifying and uses fake stage callbacks, a test runtime, and fixture evidence; it verifies subprocess supervision and real supervisor finalization, not execution of the production `run_actual_pilot_lifecycle` success path. The production entrypoint is exercised only through the test-only early refusal. No tests were run during this review; evidence is the checked-in fixture source only. No model, media, trust activation, or actual admission/retrieval operation was performed. These two focused checks pass; this does not establish runtime qualification or certification.
