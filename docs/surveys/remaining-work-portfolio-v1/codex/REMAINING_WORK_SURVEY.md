# Remaining-work portfolio survey (Codex)

Survey ref: `3de24d08780b6a7c84b4ff1f4184ca6486be6765`; execution base: `72c71b7474968fa2dc88ecf9145489226a4cc986` (`main` = `origin/main`). Survey branch: `planning/remaining-work-survey-codex-v1`.

## Executive result

The useful READY frontier is smaller than the historical portfolio suggests. Do not recreate completed roots. Two exact continuations are evidenced: Gate-0 Revision-18 V7 on its authorized recovery branch, currently Task 3 READY after Tasks 1–2 ACCEPTED; and Root-O RECERT-001 remediation on its separately owner-authorized branch, whose latest implementation head is an unadjudicated candidate with no current handoff. A read-only convergence/reconciliation task for completed branch candidates is useful and can proceed independently. These are continuation/reconciliation nodes, not authorization to start unrelated product work or integrate to canonical `main`.

The Gate-0 recovery and Root-O work have separate product paths but share scarce local/runtime capacity and repository coordination. Dispatch both only with explicit lane ownership, frozen authority, and resource serialization. A current Gate-0 task may consume local tests; do not run overlapping heavy suites. Root-O must reconstruct file-backed RED/verification evidence and a terminal candidate handoff at its existing authorized head; do not infer completion from code presence. Gate-0 must resume at Task 3, not repeat Tasks 1–2. A survey-only convergence task is read-only.

## Current-state findings

- Canonical `main` and `origin/main` remain `72c71b7474968fa2dc88ecf9145489226a4cc986`; they contain Root G/H integration. No canonical-main mutation is part of this survey.
- Gate-0 recovery branch `origin/execution/execution-portfolio-20260924-v1/g0-rev18-recovery-v2` is `84117b68`. Its branch `state.json` and `handoff.json` are stale relative to branch tip: they stop at Task 2 (`2aade5f5`), while `84117b68` adds `macos_stage_b_evidence_runtime.py` and its tests. Therefore Task 3 work exists, but current acceptance, test/review evidence, and next-task state are NOT_OBSERVED. Exact V7 authority/base remain `bd8ddce2eb024d927b2c8715d8545105479ae01c`; do not assume the new files are accepted.
- Root-O RECERT-001 has owner authorization V4, exact base `79770e70472b261b94dd53acaf0b13a4ba720a57`, and exact-path scope. The remediation branch tip is `13e42a16aaae9ee117abd30059bf56079617695d`; it contains code and tests across 17 changed paths and removes prior evidence/handoff files. No replacement terminal handoff or current RED/verification ledger is present at that tip. Status: authorized implementation candidate, acceptance/recertification NOT_OBSERVED. Do not redo its implementation scope or treat it as accepted.
- Root N is a prior software-completion candidate for Root O, not canonical-main integration. Its historical handoff is not sufficient for current acceptance after RECERT-001 changes.
- Semantic-core and multi-source branch work are completed with deferred problems on noncanonical branches. They share APIs/lifecycle and should be reconciled as one convergence surface; do not start duplicate roots. Their presence does not establish archive-wide indexing or operational readiness.
- Gate-1 framework is completed with deferred issues; no real benchmark winner or Gate-1 score is established. Gate-2 was stopped by authority after Task 1 acceptance and Task 2 candidate commit with review pending; workload/fault evidence and Tasks 3–11 are absent. Gate-3 remains parked pending owner direction.
- Historical assertions of “Gate-0 M3 complete” are superseded by the later V7 authority and recovery branch. Historical readiness/acceptance must be checked against current branch head and matching receipts.

## Candidate roots and sequencing

| ID | Candidate | State | Dependency / gate | Suggested treatment |
|---|---|---|---|---|
| C1 | Gate-0 V7 continuation, existing branch `execution/execution-portfolio-20260924-v1/g0-rev18-recovery-v2` | Task 3 implementation exists at `84117b68`; acceptance NOT_OBSERVED | Exact V7 plan/spec, authorized base and remaining task graph; verify its current state before coding | Reconcile current tip and receipts, then continue only the first READY task. Never replay accepted Tasks 1–2. |
| C2 | Root-O RECERT-001 candidate closure, existing branch `execution/software-architecture-completion-20260925-v1/root-o-recert-001-authority-boundary-remediation-v1` | Authorized code candidate at `13e42a16`; current handoff/evidence absent | Exact V4 owner authorization; reconstruct truthful test/RED/verification evidence and obtain separate recertification | Continue only on the authorized branch/path set. Candidate completion is not recertification or canonical integration. |
| C3 | Noncanonical branch convergence/reconciliation (semantic-core, multi-source, editorial, Gate-1/2, Root N/O) | Read-only survey/design | Fresh refs, exact handoffs, path and contract deltas | Record dispositions and unresolved Problems; no implementation until a bounded owner-authorized plan exists. |

C1 and C2 can be active concurrently only as isolated branch work with serialized heavy local execution and distinct write ownership. C3 can proceed read-only alongside either. Do not declare a numerical speedup: this survey observed no wall-clock/resource measurements. Do not inflate active capacity with parked Gate-1 real benchmarking, Gate-2 reliability study, Gate-3, archive census, or integration work lacking prerequisites/authority.

## Evidence limits and user decision boundary

The repository state establishes branch artifacts and recorded authority; it does not establish that latest candidate changes pass current tests, that a recertifier accepted them, or that any noncanonical candidate belongs on `main`. No real archive media, protected media, provider service, or cloud was accessed. No tests were run by the survey. Before any implementation continuation, refresh/fetch the branch, compare its exact owner authority and task ledger, and verify resource/environment restrictions. Canonical-main integration or Gate promotion requires separate authority.

## Six-cycle synthesis record

1. **Freshness:** refreshed origin refs; canonical main unchanged. Found Gate-0 Task-3 code after a stale Task-2 handoff and Root-O branch advancement after deleted evidence files.
2. **Coverage:** included Gate 0–3, inventory/archive, semantic/multisource, editorial, Root I–O lineage, resources/environment, tests, contracts, authority, and Git convergence. Identified completed/deferred and stopped roots rather than treating them as fresh work.
3. **Dependencies:** Root-O is a hard predecessor for real-source/software-complete closure, not all synthetic work. Semantic/multisource have shared API/lifecycle dependence. Gate-1 real scoring needs exact Gate-0 receipt/protocol/authority. Gate-2 evidence depends on selected workload and authorized study. Gate-3 awaits owner direction.
4. **Shared surfaces/safety:** keep contract-specific file ownership; serialize heavy local tests; preserve provider neutrality, source immutability, assertion-level evidence classes and typed time domains. No semantic time is a frame-accurate cut.
5. **Throughput/convergence:** two evidence-backed continuations plus one read-only convergence node; adaptive concurrency with no quota. Existing candidate branches must converge through explicit dispositions before any integration decision.
6. **Adversarial closeout:** challenge lanes found no basis for four simultaneous product roots or for calling either latest candidate accepted. Open state/receipt evidence has been represented as NOT_OBSERVED; no duplicate roots proposed.
