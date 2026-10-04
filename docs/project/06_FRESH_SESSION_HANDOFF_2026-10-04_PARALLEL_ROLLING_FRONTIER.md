# Video Intelligence Pipeline — Fresh Session Handoff — 2026-10-04 Parallel Rolling Frontier

> **Purpose:** Complete handoff for the next ChatGPT instance after the previous conversation hit the conversation-length limit.  
> **Repository:** `Centaurioun/video-intelligence-pipeline`  
> **Canonical main at handoff:** `0f5b2c22965870578a4f57bd5fdcf84569c07a89`  
> **Handoff branch:** `codex/fresh-session-handoff-parallel-frontier-20261004`  
> **Do not merge this handoff branch to canonical main merely because it exists.**

---

## 0. How to resume

The next ChatGPT instance should:

1. Read this handoff completely.
2. Read the repository bootstrap/handoff files on canonical `main`:
   - `docs/project/00_PROJECT_CHARTER.md`
   - `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
   - `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
   - `docs/project/STATE_MAINTENANCE_PROTOCOL.md`
3. Treat the GitHub repository as the mutable technical source of truth. Current repository evidence beats older project files or chat memory.
4. Fresh-verify mutable refs before making current-state claims.
5. The user will next paste receipts from **seven Codex tasks that are already running**. Do **not** duplicate or relaunch those seven tasks before seeing their receipts.
6. For every receipt:
   - independently verify branch/head/tree/path scope on GitHub where possible;
   - do not trust a Codex success narrative by itself;
   - classify the outcome as VERIFIED / PENDING / BLOCKED / NOT_OBSERVED / DIRTY_BY_CONTRACT_DELTA;
   - immediately refill any newly opened dependency-safe frontier with a **separate top-level Codex prompt per task**.

---

## 1. Project objective and scientific invariants

Long-term workflow:

```text
source/archive
→ deterministic inventory and provenance
→ semantic useful-moment retrieval
→ source-native temporal refinement
→ measured PTS/frame evidence
→ human editorial decision
→ versioned edit plan
→ render/export
→ technical and editorial QC
```

Critical invariants:

- Semantic/model/provider timestamps are candidate evidence only, never exact edit boundaries.
- Exact temporal work uses source-native PTS/timebase evidence.
- Never infer VFR frame positions by `seconds × nominal FPS`.
- Source media is immutable unless separately and explicitly authorized.
- Evidence classes:
  - `MEASURED`
  - `MATCHED`
  - `VISUALLY_OBSERVED`
  - `AUDIO_OBSERVED`
  - `EDITORIAL_INFERENCE`
- `NOT_OBSERVED` is an availability/state marker, not an evidence class.
- Never silently upgrade evidence strength.

Major gates:

- Gate 0 — diagnostic retrieval
- Gate 1 — representation/capability benchmark
- Gate 2 — reliability/scale
- Gate 3 — editing/QC

The current work is the local-first repository/product/orchestration finish line. It does **not** itself authorize protected archive execution, real-media production/export, provider/cloud calls, model downloads, Gate promotion, or destructive cleanup.

---

## 2. User operating preference — important

The user wants maximum useful wall-clock parallelism.

### Top-level Codex rule

**One task = one fresh top-level Codex session.**

Do not give one Codex several H3/product tasks if they can be isolated.

When several tasks are dependency-safe, prepare them as a parallel launch wave with a separate code block/prompt for each task.

### Sub-agent rule

Inside each top-level Codex task:

- the root should act primarily as `CONTROLLER -> SCHEDULER -> INTEGRATOR -> VERIFIER`;
- use as many genuinely useful sub-agents as the environment supports;
- dispatch independent H4/read-only/test/review lanes concurrently;
- preserve exclusive writer ownership;
- never manufacture duplicate work simply to fill agent slots;
- recycle finished sub-agent capacity when more dependency-safe work exists.

### Superpowers wording

When prompts refer to Superpowers, the user explicitly prefers the at-sign form, for example:

- `@Superpowers using-superpowers`
- `@Superpowers using-git-worktrees`
- `@Superpowers dispatching-parallel-agents`
- `@Superpowers test-driven-development`
- `@Superpowers systematic-debugging`
- `@Superpowers requesting-code-review`
- `@Superpowers receiving-code-review`
- `@Superpowers verification-before-completion`

Use trigger-based routing, not every skill mechanically in every task.

### Rolling frontier rule

Do **not** wait for artificial batches.

As soon as a dependency-safe task becomes executable:

- create a separate Codex prompt for it;
- do not wait for unrelated VERIFY work;
- `HARD_BUILD` does not imply waiting for predecessor VERIFY unless the current contract explicitly requires it;
- `HARD_VERIFY` does.

Shared-state writers remain serialized where required.

---

## 3. Authority and safety

Authority order:

```text
explicit user authorization
> frozen/governing specifications
> approved design
> implementation plan
> task packet
> controller ruling
> child implementation choice
```

Never infer authority for:

- protected/archive execution;
- provider/cloud calls;
- model/checkpoint downloads;
- production/export;
- Gate promotion;
- destructive Git;
- canonical-main integration;
- source mutation.

Never use hard reset, git clean, force push, reflog expiration, destructive worktree/branch cleanup, or recovery-object pruning unless separately explicitly authorized and recovery-safe.

### Standing Git durability authorizations

The user has already granted narrow standing authorization for ordinary authenticated **non-force Git fetch/push to the configured origin** for:

- G01 Convergence Matrix v1 Tasks 4–10 execution/verification branches.
- Persistent Indexer Ordered Transition Ledger v1 Tasks 8–15 execution/verification branches.

These are repository-durability authorizations only. They do **not** authorize package install, web/provider/cloud/model egress, canonical-main integration, protected media, production/export, Gate promotion, or destructive Git.

The user also said “regard all as pre-approved,” but project safety instructions still require specific current authorization for the protected/production/destructive categories above. Do not over-interpret the user’s generic sentence beyond already-scoped durable authorities.

---

## 4. Working methodology requested by the user

The user explicitly asked the handoff and orchestration to use:

- @Superpowers brainstorming principles;
- feedback/review cycles;
- Six-Cycle Iterative Refinement;
- continuous rolling-frontier scheduling.

Use Six-Cycle Iterative Refinement as a bounded quality loop, not as six mandatory code rewrites:

1. exact authority/state/identity;
2. dependency/contract correctness;
3. TDD or focused verification;
4. adversarial/fail-closed behavior;
5. independent review/feedback;
6. final verification-before-completion.

If a cycle finds nothing, do not invent changes.

For unexpected failures, use @Superpowers systematic-debugging before proposing a fix.

---

## 5. Current durable repository facts

### Canonical main

`origin/main = 0f5b2c22965870578a4f57bd5fdcf84569c07a89`

This was freshly verified while creating this handoff.

### Controller consolidation baseline

`codex/controller-wave008-tooling-a04-v101-consolidation-20261004@12e9a14c02e024dd3b651d67aa6f091bfbbcf040`

This branch contains the current Wave-008 controller/tooling/A04-v1.0.1 consolidation used by Batch-008 verification packets.

### Source-authorization ordinal 4

Published bootstrap/admin ref:

`execution/execution-portfolio-20260924-v1/bootstrap@032ff5a01ba16fe73b76fec5ddda4c461c71d22c`

Cross-lineage validation:

`codex/source-authorization-ordinal4-validation-20261004@cb224b0dc4bffdde0a44c3a821ae0c7c80b99021`

Result previously reported: 74/74 source-authorization tests PASS; actual verifier reported `unauthorized-count=0`.

Do not reopen this audit unless new evidence changes it.

---

## 6. Persistent Indexer Ordered Transition Ledger v1 — current state

Approved planning head:

`planning/persistent-indexer-ordered-transition-ledger-v1-20261003@d0693c8906b28213e9adff6028dc3ec59791df28`

Approved implementation authority:

`codex/persistent-indexer-ledger-v1-authority-20261004@cb59ff4ecc4b6818a461b9d01792e5db31e70194`

### Completed durable milestones

Task 1 schema:
`711b407ee1c665bbf70ed5f91fad9cff8789dea1`

Task 2 fixtures:
`20b7feb1a6b7111d9203a0bdfba6a83bc19ee0e3`

Tasks 3–7 final library:
`implementation/persistent-indexer-ledger-v1-task03-07-20261004@6fc6650186e76c8730bd948cb34ae6a30abe92e6`

Frozen API closure repair:
`implementation/persistent-indexer-ledger-v1-task07-api-closure-20261004@f99ff94af067bee351ffda95adb6c3a15546453b`

Shared caller base v2:
`integration/persistent-indexer-ledger-v1-caller-base-v2-20261004@23d7fc6d0879d09f39e05a92290723b39043483d`

Task 8 Atlas verifier:
`implementation/persistent-indexer-ledger-v1-task08-atlas-verifier-v2-20261004@1fd5233862b288f3396caf32fa3b2bbf09113fae`

Task 9 launch preflight:
`implementation/persistent-indexer-ledger-v1-task09-launch-preflight-v2-20261004@04efc90505fef065c3ca7bd2d5b7a8f3a20eda44`

Combined Task8/9 verification previously reported:
165 requested tests PASS, B04 regression PASS, E02 materialized-base regression PASS, ordinary V1/V2 stale refusal PASS, V3 consumer acceptance PASS.

Task 10 legacy compatibility / historical immutability:
`implementation/persistent-indexer-ledger-v1-task10-legacy-compatibility-20261004@afdced28b96844150d19bfb832f73f98ef09f0c0`

Task10 reported:
- Atlas verifier 62 PASS;
- launch preflight 57 PASS;
- combined five suites 183 PASS;
- B01/B02 historical V1 consumption snapshots preserved;
- C03 v1.0.0 hashes preserved;
- no real ledger, registry, or Atlas shared-state mutation.

One Task10 child used `uv run --with pytest --with jsonschema` despite the no-install constraint; final verification was rerun using existing local environments. Treat the unauthorized/uncertain uv use as a recorded process finding, not as authority for future package retrieval.

### B01 factual erratum — approved and durable

`codex/persistent-indexer-ledger-v1-b01-base-erratum-20261004@9137ca3e77277db24145f2e748d128816fd84a04`

Correct immutable B01 overlay base:

`ee376e50936be6859b4b08dbbf57dbd8642f36fd`

Incorrect documented literal:

`dbc9fd46c7a9711bbfbdf054f1ecffc990ed2ba7`

The latter remains valid only where it records `canonical_main_at_reconciliation`.

Original approved spec/plan remain historical and unchanged.

### Next strict ledger sequence after active Task11

Task 11 → Task 12 → Task 13 are **serialized shared-state writers**.

Task 11:
- create `.orchestration/remaining-work/atlas/contract-transition-ledger.json`;
- create `.orchestration/remaining-work/runs/contract-transition-ledger-v1/reconciliation.json`;
- exact V1→V2→V3 B01/B02 evidence;
- no registry/Atlas advancement yet.

Task 12:
- advance `contract-registry.json` current `persistent_index_indexer` tip to V3;
- add producer outputs to Atlas;
- preserve B01/B02 V1 consumed snapshots;
- mark stale C03 consumer dirty;
- one controller-owned combined snapshot.

Task 13:
- create H3-C03 v1.0.1 core consuming V3;
- preserve v1.0.0 byte-identically;
- update prompt index and only C03 core refs/hashes;
- keep C03 DIRTY, do not dispatch.

Task 14:
- adversarial transition-ledger suite.

Task 15:
- final read-only batch/repository/review/completion verification.

Do not parallelize Tasks 11–13 with each other.

---

## 7. G01 Convergence Matrix v1 — current state

Approved planning head:

`planning/g01-convergence-matrix-v1-20261003@5e8f70bdd0b0742b17d6e43d3d61a805e90cf7ad`

Durable authority:

`codex/g01-convergence-matrix-v1-authority-20261004@cbd29ad585e1a86804e74ac2cef322ba03d713e6`

Task 1 schema:
`33cc0ba2d0fb5cd008c9d1a4c381183d4fda848a`

Task 2 canonical digest:
`ae0ab1e2a2b9273018ece9b985369b4b6f6363fe`

Task 3 Git/evidence:
`2a7bd520c80cac32884067db9539c5effd00b685`

Task 4 semantic verifier:
`431d06479b4595788d58a8a13b12aa72e09d5088`

Task 5 pair/adjudication/order:
`21efa72094ff84405bef55833221b1c591154908`

Task 6 writer/verifier CLI candidate:
`implementation/g01-convergence-matrix-v1-task06-writer-cli-20261004@4ac727c345d1d715e3f6850e388d2a7058196b56`

Task 6 is **not yet VERIFIED**. Product behavior did not fail; its test suites currently collide because synthetic Git fixture state is reused across tests/processes, causing repeated `git commit` “nothing to commit” setup failures. Exact head remains unchanged.

Task 7 G02 consumer:
`implementation/g01-convergence-matrix-v1-task07-consumer-20261004@07cc551a8cfcb7b767ffe0d9d4e92ee6ecaea91b`

Task7 reported:
- focused 20 PASS;
- full G01-through-Task7 133 PASS;
- immutable `ValidatedMatrix`;
- 18 fail-before-mutation rejection cases PASS;
- no consumer source behavior repair needed;
- test-only closure committed.

### G01 future sequence

After Task6 is genuinely VERIFIED and Task7 remains VERIFIED:

- Task 8: launch-preflight wiring to the exact matrix consumer.
- Task 9: adversarial G01 suite.
- Task 10: final read-only verification/handoff.

No successful **real** G01 matrix may be generated until all six exact roots exist:
`H3-A07, H3-B05, H3-C05, H3-D05, H3-E05, H3-F03`.

Synthetic matrix fixtures are allowed; semantic timestamps never become exact edit boundaries.

---

## 8. Current H3 product frontier — latest known evidence

### H3-A03

Candidate:

`e37cdf509823add860fa2eb0d64b68a94ee1fba1`

Tree:

`01a17a500283c5f50f3545aba02ff3df49a064f2`

Batch-008 retry:
- authoritative packet preflight PASS from controller `12e9a14...`;
- workspace preflight PASS on exact detached candidate;
- A02 ancestry verified;
- prescribed tests did not start because that worker selected an environment without pytest;
- static oracle still measured canonical identity JSON 2110 bytes and expected SHA-256;
- promotion remains NO pending actual focused/regression tests.

Important: this is an environment-closure task, not a known product defect.

### H3-B05

Candidate:

`b9e81b72142754d253ea845201eab243fbea46a7`

Tree:

`9e4ae0bb9410c3c15d96a630adea25b2112c8dcd`

Current producer-transition blocker is CLOSED/reconciled.

Verification:
- packet/workspace preflights PASS;
- focused 18 PASS;
- VIP-FVS regression 345 PASS;
- broader CLI/coordinator/semantic-index/authorization slice 63 PASS;
- promotion still NO because review found three new code defects:

1. `index-local` accepts a revoked authorization record because `require_pilot_authorization` does not reject `revoked: true`.
2. `query-local` accepts caller-created authorization provenance with arbitrary syntactically-valid `policy_digest` and `scope_digest`.
3. malformed/non-mapping engine results are converted to a successful empty-hit response instead of failing closed.

No new formal contract delta was observed.

### H3-C02

Candidate:

`33cfc22825970c1839e118a6f5769b593587245c`

Tree:

`838bed612685bf6a3de0dd769ff0fe1025ad51ed`

Preflights PASS.

Focused 25 PASS; relevant regressions 29 PASS.

Promotion NO because review found two defects:

1. digest-integrity / TOCTOU problem: wrapper checks manifest digest before indexing but the engine may hash/persist changed bytes before the wrapper sees the post-index digest mismatch; refusing afterward cannot undo the write.
2. `build_generation_spec` occurs before per-source authorization, violating the frozen requirement that authorization precede source or engine access.

No formal contract delta observed.

### H3-E01

Historical repaired candidate:
`5a092cd27f7eebfa61c6e2736e537aa0f2899d24`

Independent verification found:
- persisted-artifact source locator could mismatch and still bind;
- malformed/null measured `time_base` could raise instead of fail closed.

Those two findings were repaired.

Current repair branch:

`repair/h3-e01-exact-verification-findings-20261004@98eb560b41c7c79fae7dc5b15e5cedb3072af6a0`

Tree reported:
`82028e54a1d681e90764f636262934f14846a021`

Changed:
- `src/gate3/refinement.py`
- `tests/vip_fvs/unit/test_real_source_temporal_authority.py`

Repair evidence:
- 4 focused new cases PASS;
- 131 full requested tests PASS;
- temporal authority subset 114 PASS;
- independent final-diff review: no remaining actionable issues;
- no contract delta;
- no semantic timestamp/VFR authority widening.

Needs a **separate exact repaired-candidate verification** before controller promotion.

### H3-A04

A04 v1.0.1 authority/core already exists.

The earlier A04 launch packet was stale because its base `d591464...` was a descendant of canonical main.

Canonical launch-base reconciliation is now durable:

`codex/controller-wave008-tooling-a04-v101-canonical-base-reconciliation-20261004@c5b9cf3fe410e66309a14a7b26b279da61c0700c`

New base:
`0f5b2c22965870578a4f57bd5fdcf84569c07a89`

Exact A03 dependency:
`e37cdf509823add860fa2eb0d64b68a94ee1fba1`

New packet preflight PASS.

A03 dependency materialization PASS.

Workspace preflight PASS.

Prepared local task worktree reported by worker:
`/Users/yusuf/.codex/worktrees/h3-a04-canonical-main-launch/video-intelligence-pipeline`

Prepared branch:
`codex/h3-a04-v101-canonical-main-launch-20261004`

Prepared worktree HEAD:
`761fbb1b3bbc1eefc13221dd0935a83c93c7654d`

That prepared HEAD is local/user-reported; verify it locally if available before relying on it. Product implementation had not begun when the reconciliation receipt was returned.

### H3-E02

Previous attempt:

`execution/h3-e02-batch-006-20261003@708a2922f07ecf5d1a8b0c91fb7fe711466e4333`

This is a blocker receipt only, not a feature candidate.

Old dependency merge of E01 candidate `5a092...` conflicted in Atlas/registry/E01-E03 launch-control files and was correctly aborted.

Do **not** simply retry the stale E02 packet.

E01 now has newer repair generation `98eb560...`.

After the active E01 exact verification receipt arrives, controller reconciliation should bind the current exact E01 generation before E02 is relaunched.

### H3-E03

Still downstream of E02 and must not be prematurely launched.

It needs an exact future E02 candidate before meaningful reconciliation/build.

---

## 9. Seven Codex tasks currently running — USER-REPORTED ACTIVE

The user states that the following **seven prompts were already started immediately before this handoff**.

Treat all seven as `RUNNING / RECEIPT_PENDING`.

Do not duplicate them.

The exact full prompt bodies do not need to be recopied into the next chat; the task identity and intent below are sufficient to route the incoming receipts.

### Active 1 — H3-A03 verification environment closure

Purpose:
- reuse an already-existing compatible pytest environment;
- no package installation;
- rerun exact candidate focused/regression verification for `e37cdf...`;
- close `P-H3-A03-VERIFY-ENV-001` only with actual test evidence;
- no product edits unless a genuine new defect is discovered;
- independent exact-candidate review;
- determine controller-promotion admissibility.

### Active 2 — H3-B05 bounded repair

Purpose:
repair ONLY the three review findings on candidate `b9e81b...`:

1. revoked authorization accepted by `index-local`;
2. caller-manufacturable policy/scope provenance accepted by `query-local`;
3. malformed engine result masked as successful empty hits.

Expected process:
- @Superpowers receiving-code-review;
- TDD RED for each defect;
- smallest authorized repair;
- full focused/regression rerun;
- independent review;
- push exact repair branch;
- do not silently convert this repair into final VERIFY.

### Active 3 — H3-C02 bounded repair

Purpose:
repair ONLY the two current review blockers on `33cfc...`:

1. prevent digest/TOCTOU integrity failure where changed bytes can be persisted before post-index refusal;
2. guarantee per-source authorization occurs before generation-spec/source/engine access.

Expected:
- TDD;
- preserve duplicate-byte reuse and per-source isolation;
- no source mutation;
- no provider/cloud;
- push repair candidate;
- separate exact verification later.

### Active 4 — H3-E01 exact repaired-candidate verification

Exact repair candidate:
`98eb560b41c7c79fae7dc5b15e5cedb3072af6a0`

Purpose:
- verify the repaired locator/timebase behavior independently;
- rerun authoritative focused/regression tests;
- review exact candidate;
- determine controller-promotion admissibility;
- no E02/E03 implementation.

### Active 5 — H3-A04 BUILD

Purpose:
- continue from the canonical-main reconciled A04 launch packet;
- use exact A03 materialization;
- implement ONLY H3-A04 v1.0.1 Frozen Core;
- exploit parallel H4/sub-agent lanes with exclusive writer ownership;
- TDD, review, verification;
- freeze/push exact A04 candidate;
- do not implement A05+.

If the prepared local worktree/branch above is unavailable, reconstruct only from the durable reconciliation branch and exact authority; do not invent a new topology.

### Active 6 — G01 Task6 synthetic-fixture isolation + verification closure

Existing candidate:
`4ac727c345d1d715e3f6850e388d2a7058196b56`

Known blocker:
session-scoped synthetic Git fixture is reused, so repeated commits fail with “nothing to commit.”

Purpose:
- fix/isolate the **test fixture**, not production behavior, unless a real behavior bug is proved;
- use existing jsonschema environment:
  `/tmp/vip-ledger-task01-jsonschema-venv`
  with jsonschema 4.26.0;
- run Task6 focused suites and full G01-through-Task6 regression;
- no real matrix generation;
- verify exact resulting Task6 candidate.

### Active 7 — Persistent Ledger Task11 concrete ledger materialization

Prerequisite Task10:
`afdced28b96844150d19bfb832f73f98ef09f0c0`

Purpose:
- strictly serialized controller-owned evidence write;
- create concrete B01/B02 V1→V2→V3 ledger artifact;
- create compact reconciliation receipt;
- validate exact genesis, candidate SHAs/trees, ancestry, dependency evidence, digest;
- preserve historical evidence;
- **do not** advance registry/Atlas yet;
- **do not** execute Task12.

Task11 expected files:

- create `.orchestration/remaining-work/atlas/contract-transition-ledger.json`
- create `.orchestration/remaining-work/runs/contract-transition-ledger-v1/reconciliation.json`
- modify `tests/scripts/test_remaining_work_contracts.py` only as needed for concrete-history assertion.

---

## 10. What to do when the seven receipts arrive

Do not wait for all seven if an earlier receipt opens a genuine independent frontier.

### If A03 verification closes green

- independently verify exact receipt;
- controller may reconcile/adopt A03 VERIFIED;
- A04 BUILD does not need to be restarted merely because A03 VERIFY finishes;
- avoid duplicate verification.

### If B05 repair returns BUILD_GREEN

- do not mark VERIFIED from repair alone;
- launch a separate top-level Codex exact-candidate verification task;
- use one task per Codex;
- only after exact verification and current contract reconciliation may B05 become VERIFIED.

### If C02 repair returns BUILD_GREEN

- same: launch separate exact-candidate verification.
- Even after C02 verifies, H3-C03 remains gated by the Persistent Ledger V3/Task12→13 sequence.

### If E01 exact repaired verification passes

- reconcile/promote the exact repaired E01 generation;
- then create a **separate controller reconciliation Codex** for E02 against the new exact E01 head;
- do not reuse the stale old E02 dependency topology;
- after E02 packet/workspace preflight pass, launch a separate E02 BUILD Codex.

### If A04 BUILD_GREEN

- verify branch/head/tree and review evidence;
- then A05 becomes the next H1-A build frontier;
- launch A05 as a separate top-level Codex, not bundled with A06/A07.

A-chain dependency:
`A04 → A05 → A06 → A07`

### If G01 Task6 verifies

Task7 is already VERIFIED at `07cc551...`.

Then G01 Task8 becomes eligible as a separate Codex:
launch-preflight wiring consuming the exact verified matrix consumer.

After:
Task8 → Task9 adversarial → Task10 final.

### If Ledger Task11 succeeds

Launch **only Ledger Task12** next.

Task11 → Task12 → Task13 are strict serial shared-state writers.

After Task13:
Task14 adversarial, then Task15 final verification.

---

## 11. Current broad dependency graph

```text
H3-A04
  ↓
H3-A05
  ↓
H3-A06
  ↓
H3-A07

B05 repair → B05 exact VERIFY → B05 VERIFIED

C02 repair → C02 exact VERIFY
                     ↓
Ledger 11 → Ledger 12 → Ledger 13 / C03 v1.0.1 preparation
                               ↓
                             C03
                               ↓
                             C04
                               ↓
                             C05

E01 repair (98eb...)
  ↓ exact VERIFY
E02 controller reconciliation
  ↓
E02 BUILD
  ↓
E03 reconciliation/repair/build
  ↓
E04
  ↓
E05

C04 + E05 + verified F01
  ↓
F02
  ↓
F03

C05
  ↓
D02
  ↓
D05

A07 + B05 + C05 + D05 + E05 + F03
  ↓
real H3-G01 convergence matrix
  ↓
H3-G02 exact-matrix-bound integration
  ↓
H3-G03 final convergence / HARD_VERIFY gate
```

Do not fake parallelism across the arrows.

---

## 12. Prompt-writing rules for the new ChatGPT

When preparing Codex prompts:

1. one task per top-level Codex;
2. plain fenced code blocks;
3. include exact Git SHA/tree/branch/overlay/core where known;
4. always instruct fresh repo verification;
5. use `@Superpowers ...` spelling;
6. root Codex should use useful parallel sub-agents aggressively;
7. preserve exclusive writer ownership;
8. TDD for behavior changes;
9. systematic debugging before fixes;
10. independent code review at candidate boundary;
11. verification-before-completion;
12. ordinary Git non-force durability where already authorized;
13. no canonical-main integration unless separately explicitly authorized;
14. no protected/archive/provider/cloud/model/production/Gate-promotion authority;
15. no destructive Git.

The user prefers launch waves: when several tasks are independently executable, provide all their prompts together, each in its own code block, rather than serially asking for one receipt at a time.

---

## 13. State interpretation cautions

- A Codex worker may run from the wrong checkout. Always distinguish:
  - controller/control-plane worktree containing Atlas/packet/overlay;
  - exact detached candidate worktree containing product candidate.
- Batch-008 packet files need not exist inside the historical product candidate tree.
- Do not treat a missing packet in the candidate worktree as proof that the controller packet is absent.
- Environment/collection failure is not behavioral RED.
- A repair task reaching green is not automatically terminal VERIFY.
- `BUILD_GREEN != VERIFIED`.
- A clean Git merge is not proof of semantic compatibility.
- A textual merge conflict is not automatically an architecture conflict.
- Do not trust malformed receipt SHAs. One B05 receipt contained a confused/garbled main-SHA sentence; the independently verified canonical main is:
  `0f5b2c22965870578a4f57bd5fdcf84569c07a89`.
- The local prepared A04 worktree head `761fbb...` is user-reported local state, not independently visible on GitHub; verify before reuse.
- G01 real matrix generation remains unauthorized until all six roots exist.
- E03 must not launch before exact E02 candidate/reconciliation exists.

---

## 14. Existing useful local test environment evidence

Known reusable environment:

`/tmp/vip-ledger-task01-jsonschema-venv`

Previously observed:
- Python 3.14.7
- jsonschema 4.26.0

Do not recreate/install if absent unless new explicit package authority exists.

Existing repository pytest was observed in some sessions as pytest 8.3.3.

Workers should use existing compatible environments rather than declaring a missing dependency merely because their first checkout lacks a task-local venv.

No environment failure counts as TDD RED.

---

## 15. Current completion estimate — orientation only

Prior estimate for the current local-first repository finish line was roughly:

- about 50–55% complete;
- about 45–50% remaining.

This is only orientation, not a measured Gate state.

Real protected archive / production-scientific completion is a later, separately authorized phase and should not be conflated with the local-first repository finish line.

---

## 16. Handoff quality / refinement record

This handoff was deliberately refined in six bounded passes:

1. **Repository truth:** current durable branch/head facts were rechecked against GitHub.
2. **Dependency graph:** runnable vs serial/shared-state work was separated.
3. **Authority:** standing Git publication scope was separated from protected/production authority.
4. **Active-work deduplication:** the seven user-reported running tasks were explicitly marked so the next ChatGPT will wait for receipts rather than duplicate them.
5. **User workflow:** one task per top-level Codex, aggressive useful sub-agents, `@Superpowers` prompt notation, rolling frontier.
6. **Fresh-session usability:** receipt handling, next-unlock rules, and exact blocker distinctions were written so the next ChatGPT can continue without reconstructing this long conversation.

The handoff uses @Superpowers brainstorming/parallelism/verification principles, feedback-cycle discipline, and Six-Cycle Iterative Refinement. It does not create new product architecture or widen authority.

---

## 17. Immediate instruction to the next ChatGPT

The user's next messages should be receipts from the seven active Codex tasks in Section 9.

For each incoming receipt:

1. verify it independently against GitHub/current repo evidence;
2. compare it with this handoff;
3. update the dependency frontier;
4. immediately prepare separate prompts for every newly dependency-safe task;
5. maximize useful parallelism;
6. never duplicate still-running work;
7. never infer protected/production/destructive authority.

The first response in the new chat should acknowledge the handoff and wait for the receipts unless the user has already included one.
