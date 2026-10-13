# Fresh-thread Portfolio control-plane preparation receipt

**Grant:** `VIPV2-FRESH-NATIVE-DISPATCH-CONTROL-20261013-01`
**Portfolio:** `vip-v2-execution-portfolio-20261009-v1` (one existing H0)
**Base:** reviewed evidence branch `docs/vipv2-native-peer-dispatch-restoration-20261013@5f94e14d36898d056b85220c81b8a6170048f076`
**Current canonical observation:** `origin/main@58484ffeebe893aa3717bb2f73bd7e26d66ae481`
**Current source observation:** `origin/codex/vip-v2-synthetic-frontier-integration-20261011@1b55bea06dd580896cab3557ee3eaf47bec959b7`

## Preservation and state reconciliation

- Shared checkout remains on `integration/h3-a07-verified-adoption-20261005` at `98ce26c71cb0776027a3431d18df27bedcb3ffff` with pre-existing tracked/untracked changes preserved. No shared checkout file was changed.
- New candidate branch was verified absent locally/remotely and created only in `/tmp/vipv2-fresh-thread-control-plane-20261013` from the exact reviewed evidence SHA above. That branch is separate from canonical main and the dirty shared checkout.
- The preserved historical Root is `2026-10-11-vip-v2-product-execution-portfolio-root`; it is not resumed or rewritten. Its source-state checkpoint records Task 1 accepted, synthetic Tasks 2–5 accepted only, Task 0 and Gate B `NO_GO_BLOCKED`, Tasks 6+ parked, and `ready_authorized_work=[]`.
- Task 1 accepted profile candidate is `43193555b439e57f5d2a84cd126e24dfd302709a`; `model_profile.py` blob is `4c27550c417f7bdc85f3f87a62dee939ffd6d43b`, retained at the source checkpoint. Its acceptance is profile/identity plumbing only.
- Synthetic Tasks 2–5 accepted receipts/candidates remain historical. The documented T2/T3/T4/T5 synthetic candidates are not native Base interfaces. No current native execution authority or READY node is inferred.
- Atlas v0.4 is recorded by the exact accepted architecture, source ref/commit and DAG blob in `manifest.json`. The plan register says two plans are approved only as packet-planning bases and not dispatch approved; two remain drafts pending owner plan review. Plan presence does not grant execution.

## Native fresh-thread / worktree experiment

The current wrapper schema was inspected from `create_thread`; project binding requires the listed project ID and an `environment` selector. The ordinary `environment.type="worktree"` call created fresh thread `01a1333f-d1c5-7932-b0c3-695082ced6e7` (first turn `01a1333f-d70f-7a00-a41c-bf7fbf392e6e`). `list_threads` and `read_thread` independently showed project `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee`, a separate CWD `/Users/yusuf/.codex/worktrees/a8f3/video-intelligence-pipeline`, and idle/completed lifecycle. Its observed Git report: detached HEAD `58484ffeebe893aa3717bb2f73bd7e26d66ae481`, clean status. This verifies isolated worktree creation and project CWD for this diagnostic; it does not bind the candidate branch.

The second/final authorized diagnostic used `environment.type="worktree"` with the existing-branch selector naming `docs/vipv2-fresh-thread-control-plane-20261013`. It was accepted under client thread key `client-new-thread:b4caa4b5-2b5b-49d8-8af0-ae1b42e749a5`; an independently addressable thread ID and terminal identity are pending observation. No writes are permitted. Until its actual branch and HEAD are observed, exact branch/base binding remains `PENDING`.

The previous fresh local-thread diagnostic `01a13335-5344-70d2-b06b-6a0df6af6be9` proved fresh saved-turn history and local project CWD, but used the dirty shared checkout. The earlier two-fork test proves only native concurrency. Neither is promoted to write-lane proof.

## Control-plane implementation

Changes are limited to the grant's named files: narrow `FRESH_NATIVE_THREAD_REQUIRED` clauses in `AGENTS.md`, controller entrypoint and throughput protocol; one Goal template; an initially non-operative manifest; peer-state and event schemas plus append-only event contract; and run receipts. No product/test source or historical state is touched. The manifest has no active workers or READY authorized nodes and does not grant any work. No pytest, model, environment, media or provider operation was performed.

## Status at preparation

- Fresh native `create_thread`: observed working.
- Fresh isolated project worktree: observed; default selection landed detached on current `origin/main` SHA in a distinct worktree.
- Exact explicit candidate branch/base worktree binding: `PENDING` the second thread's independent identity report.
- Controller-driven concurrent dispatch/refill: not demonstrated by this bounded diagnostic; contract configured for live controller use only.
- Durable registry: schema/contract/template implemented, but no runtime worker records or event stream exist.
- Background autonomous scheduling: not authorized and not implemented.
- Independent review, final candidate SHA/tree, publication and PR: pending.

No Task 4/5 implementation is launched. Task 0/Gate B remain blocked. Canonical main is observational only.

## Pre-publication check evidence

- Static checks run: JSON parse for the three versioned JSON files, manifest invariants (single Portfolio ID, zero READY nodes/workers), Atlas node count (28), `git diff --check`; all passed.
- Scoped gitleaks scans of each changed-file group found no leaks. A preliminary whole-repository scan found two pre-existing generic-key rule matches in untouched historical files `docs/agent-runs/run-20260912-gate0-execution-review/lanes/policy-provenance.md` and `docs/agent-runs/run-20260912-issue11-remediation/lanes/envelope.md`; neither path is changed.
- `scripts/verify-workspace.sh` was run read-only with Python bytecode directed to `/tmp`. It exited 1 with five inherited/out-of-scope findings: execution branch is not `main`; reference-pack source/map integrity check failed; prototype `.env.local` absent/not ignored; high-confidence scan matched an untouched historical audit JSON; and the verifier's source-authorization allowlist reported pre-existing source files outside its expected paths (including 20 unauthorized-class entries). These are not repaired under this documentation grant and no source or test file was changed. All remaining reported verifier checks passed. The failure does not establish a regression in this candidate; the verifier is workspace/main-state oriented and retains current baseline failures.

## Independent review and bounded repair

The first immutable documentary candidate `51d42d73cb9188f865eb887a1a7438da4c4c05db` (tree `4de28eb7fd463748f15c54437bd2422a931676af`) received independent disposition `REVISE`, preserved in `independent-review.md`. The bounded repair pins the exact resource-policy-v5 content digest and Git blob, aligns READY and peer lifecycle vocabulary, and closes/types event evidence with event-specific required fields in the schema and matching contract prose. The revised candidate requires a fresh independent review; no execution authority follows from either review.

The second immutable candidate `44ae5ae8f4a022fef41d848e18cbd3d2b19d32ad` (tree `c5a4801104fdf4559945e3f86127053508d99609`) received independent disposition `REVISE`, preserved in `independent-review-r2.md`. The reviewer confirmed the first repair but found missing event-specific required evidence for classification, lane allocation, progress, dispatch failure and terminal retirement. The next bounded repair adds those conditions before a fresh review.

The third immutable candidate `22de601fb586fee15c34207b35a037f4ab5557a5` (tree `6dafb4fddc2e9dd94eee91d770331f52e69656f2`) received independent disposition `REVISE`, preserved in `independent-review-r3.md`. The reviewer confirmed r1 closure and the r2 event-specific requirements, then found missing Goal/classification identity and statuses not constrained to terminal event outcomes. The current bounded repair requires a Goal ID on every event, requires classification on classification/allocation events, non-null run/lane IDs on allocation, and constrains failure/retirement statuses. Fresh review is required before publication. These ledger controls remain documentary; no dispatch is enabled by them.

The fourth immutable candidate `ebe63b611d51ff5d79fae31ba736ae18cd221a84` (tree `b1fff63adf9e37d0c5d7a380c594cd188401df26`) received independent disposition `REVISE`, preserved in `independent-review-r4.md`. The reviewer found event-specific required fields still admitted null/empty values and dispatch failure lacked a non-empty idempotency key. The bounded repair tightens the Goal/node/classification/base and authorized lane bindings plus dispatch-failure idempotency; it requires a fresh review. No dispatch is enabled by this ledger contract.

The fifth immutable candidate `37de4a5f2cc052c5f85e161f9466b121a4714792` (tree `fe4daeb1e61675c79c0673f661f0a521c00413d6`) received independent disposition `REVISE`, preserved in `independent-review-r5.md`. The reviewer found `dispatch_failed` required an undeclared `evidence.idempotency_key` despite the non-empty envelope key already being enforced. The bounded repair removes the contradictory evidence requirement and clarifies that the required key is in the event envelope; fresh review is required.

The sixth immutable candidate `7488cdfbc4036011b45eecea90f875564b53f679` (tree `a4188052a53c76f5ae9b95215e01bf99ba466e5f`) received independent disposition `ACCEPT`, preserved in `independent-review-r6.md`. The reviewer checked every event-specific evidence requirement against the closed evidence schema and confirmed the r1–r5 findings are resolved. This accepts the documentary control-plane candidate only; it does not authorize dispatch, Task 4/5 work, autonomous scheduling or canonical integration.

## PR #77 source and lifecycle reconciliation

- The source ref currently resolves to `docs/vipv2-dual-executor-portfolio-owner-intent-20261012@2ea14e17ca9795ab3dcf703d3652f20814afc98e`. At that immutable commit, `git rev-parse <commit>:<path>` returned DAG blob `f5695a779fa619bce7f6a53e52592fe32d4aa381` and plan-register blob `3b1360a9bf7e7d5715bb7772e34f9f577e1ee1d1`. Both files were read through `git show <commit>:<path>`; they are not assumed to exist on main and were not copied into canonical paths.
- The DAG JSON itself says `REVISED_CANDIDATE_AWAITING_INDEPENDENT_REVIEW`. No later independent acceptance of that exact DAG candidate was found in the pinned source tree. The separate architecture evidence at `docs/agent-runs/run-20261012-vipv2-full-atlas-v04-independent-acceptance/owner-relayed-review-and-plan-constraints.md` (blob `605e5463a4ae06c7edf69be9995b8bc4dbdef5b2`) records an owner-relayed independent `ACCEPT_WITH_LIMITS` review of the frozen architecture and expressly says it is not an owner architectural-approval act. The architecture review does not upgrade the DAG JSON's status.
- A read-only path history check found only the recorded DAG candidate updates; GitHub PR/issue searches for the exact DAG blob and pending-review status returned no acceptance record. This supports `NOT_OBSERVED`, not a claim that no unpublished/off-repository review exists.
- Supported thread inventory now contains the unique exact-branch diagnostic thread `01a13342-a12c-7d03-be5e-f36829881cbc`; its saved first turn `01a13342-a6d9-7b01-9c88-dece2a48a917` is completed and the thread is idle. The prompt/title correlate to the pending client-key request. Its isolated project worktree is `/Users/yusuf/.codex/worktrees/7caf/video-intelligence-pipeline`, project `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee`, but it is detached at base `5f94e14d36898d056b85220c81b8a6170048f076` (tree `75b31a0af5ddfeb1157ce2edca050a6a1404f756`), not on the requested PR branch. Thus setup completed and the native thread is correlated, while requested branch binding failed. It is a read-only diagnostic, not a Portfolio worker; active registered workers remain zero.

### Final launch-source review and candidate

- Replayed the Goal's immutable-input checks read-only against fetched source ref `docs/vipv2-dual-executor-portfolio-owner-intent-20261012`. The fetch resolved to pinned `2ea14e17ca9795ab3dcf703d3652f20814afc98e`; both it and architecture design commit `8b015cd7d9f958e57b6876a27c711cde6c20eb5e` are ancestors of the fetched ref. Exact commit:path blob checks passed for DAG `f5695a779fa619bce7f6a53e52592fe32d4aa381`, plan register `3b1360a9bf7e7d5715bb7772e34f9f577e1ee1d1`, architecture design `076e965494475605bf674d6e4f9424c36ee61986`, and review evidence `605e5463a4ae06c7edf69be9995b8bc4dbdef5b2`. The launch procedure reads those sources from their designated immutable commits and asserts the DAG's recorded status remains `REVISED_CANDIDATE_AWAITING_INDEPENDENT_REVIEW`.
- Candidate `c90b7791b0b3868b4327b7871b3c2988bb46989e` (tree `028a0fec1919fed4ca8a83cd5b3cf671fcdebe7d`) received independent `REVISE`; the review memo is `launch-source-independent-review.md`. Its only finding was that the Goal procedure omitted manifest-pinned architecture design and review-evidence blob checks.
- The bounded repair adds those checks and reads, plus verifies that the architecture design commit is reachable from the same fetched source ref. Candidate `db75628e48e80c862a2930c2cb04eb5c4afb0ee2` (tree `05bff147323aa284407734a495ef39936593f9ef`) received a fresh independent `ACCEPT`; see `launch-source-final-review.md`. The reviewer confirmed exact source bindings, preserved pending DAG status, correct client-thread exclusion from workers, and the non-operative Portfolio state. Acceptance is documentary only and does not grant dispatch or canonical integration.
