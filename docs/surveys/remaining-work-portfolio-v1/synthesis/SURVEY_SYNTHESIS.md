# Remaining-Work Portfolio Survey Synthesis v1

**Status:** PLANNING SYNTHESIS — NOT EXECUTION AUTHORITY  
**Repository:** `Centaurioun/video-intelligence-pipeline`  
**Canonical survey base:** `main@72c71b7474968fa2dc88ecf9145489226a4cc986`

## 1. Purpose

This document preserves the joint interpretation of two deliberately independent remaining-work surveys:

- ChatGPT survey: `planning/remaining-work-survey-chatgpt-v1@441b2ca726bdc71b0493a806d8bb1c3655cebeba`
- Codex multi-agent survey: `planning/remaining-work-survey-codex-v1@25f8bc59d49ce9c793cdbfbb6fb837e8ddf1e945`

The surveys were intentionally isolated from one another. Their purpose was not to vote on a single answer, but to expose different failure modes:

- ChatGPT/Sol emphasized long-horizon capability structure, successor milestones, and convergence design.
- Codex emphasized current repository truth, live branch state, durable handoffs, branch drift, authority, and what is actually READY now.

The synthesis therefore treats agreement as useful corroboration, disagreement as a trigger for repository verification, and current verified Git evidence as authoritative.

## 2. Verified snapshot at synthesis time

Freshly re-fetched refs:

| Surface | Ref / SHA | Disposition |
| --- | --- | --- |
| canonical main | `72c71b7474968fa2dc88ecf9145489226a4cc986` | VERIFIED |
| execution-portfolio admin | `ec77cdc033b0917e9a214bb6cbb989f82868d592` | VERIFIED |
| Root-O planning / launcher V3 | `9458721452ad525d56626da69420e9ecfdf525a8` | VERIFIED |
| active Root-O RECERT-001 execution | `13e42a16aaae9ee117abd30059bf56079617695d` | VERIFIED, PENDING terminal candidate |
| Gate-0 recovery / V7 continuation | `84117b6892f9dfa8ec22cd16538c5cdb2f2971ca` | VERIFIED, state/content reconciliation required |
| ChatGPT survey | `441b2ca726bdc71b0493a806d8bb1c3655cebeba` | VERIFIED |
| Codex survey | `25f8bc59d49ce9c793cdbfbb6fb837e8ddf1e945` | VERIFIED |

This synthesis MUST be revalidated if any of the live refs above move before execution planning.

## 3. Core finding

The two surveys are complementary rather than mutually exclusive.

The ChatGPT survey correctly identified a useful long-range capability sequence:
software/readiness hardening -> shared operational integrity -> generated E2E -> empirical Gate outcomes.

However, several of its proposed immediate R1-R4 roots are not presently safe to launch merely because residual technical debt exists.

The Codex survey more accurately captured the current executable frontier:
1. continue the already-live Root-O RECERT-001 lineage;
2. reconcile and continue the already-live Gate-0 V7 recovery lineage;
3. run read-only convergence/current-branch analysis in parallel.

The recommended architecture is therefore a HYBRID ROLLING FRONTIER:

- use Codex-style current-repository truth to decide what is READY now;
- use ChatGPT-style long-horizon capability decomposition as the successor catalog;
- promote successor Goals into the active frontier only when their authority, dependencies, and current-state predicates become true.

## 4. Why the ChatGPT immediate four-root proposal is not adopted literally

The ChatGPT survey proposed four immediate independent hardening roots:
- Gate-0 evidence/verifier hardening;
- Gate-1 contract/benchmark-readiness hardening;
- Gate-2 evidence-binding/reliability hardening;
- Gate-3 receipt/evidence/schema hardening.

Those are technically meaningful residual areas, but current repository state changes their execution eligibility.

### Gate-0

A live continuation already exists:
`execution/execution-portfolio-20260924-v1/g0-rev18-recovery-v2@84117b68...`.

Its durable state says Tasks 1-2 are accepted and Task 3 is next. The branch content, however, already contains Task-3-looking implementation files. This means the immediate problem is not "start a new Gate-0 hardening root"; it is "reconcile the current live Goal's durable state with branch reality, adjudicate Task 3, then continue the first authorized READY task without repeating accepted work."

Creating a sibling Gate-0 hardening root now would risk duplicate work and ambiguous authority.

### Gate-1

Gate-1 synthetic machinery is already recorded as `M3_SYNTHETIC_READY`. Real scored comparison is still upstream-dependent on an exact validity-bearing Gate-0 outcome/receipt plus protocol/data/reviewer/execution authority.

A new generic Gate-1 implementation root is not justified absent a concrete, owner-selected preparation outcome or a reproduced contract defect.

### Gate-2

Gate-2's core architectural rule is evidence-first: new reliability/scale mechanisms must be justified by an owner-authorized workload, explicit targets, and observed deficits.

A generic hardening root risks implementing mechanisms before the measurement question is frozen. Planning/workload-contract work may be independently useful; mechanism work is conditional.

### Gate-3

Current repository evidence records Gate-3 as parked/stopped at an owner functional finish line. Historical residuals exist, but they are not automatic execution backlog. Reopening them requires explicit owner direction and a bounded task definition.

Therefore residual debt is retained as evidence and successor input, not automatically converted into current writer Goals.

## 5. Why the Codex current-frontier proposal is not sufficient by itself

Codex correctly narrowed the live execution frontier, but its proposal is intentionally near-term.

It does not fully express the post-Root-O capability program.

The ChatGPT survey provides the stronger long-range successor structure:
- shared VIP-FVS/persistent-index operational integrity;
- generated real-source editorial/QC E2E;
- Gate-0 diagnostic outcome;
- Gate-1 capability/representation outcome;
- Gate-2 representative reliability/scale outcome;
- later Gate-3 protected/production activity only under separate authorization.

These successor capabilities should be retained as a CANDIDATE GOAL CATALOG, not discarded.

## 6. Recommended current frontier

### FRONTIER-O — Root-O RECERT-001 completion

**State:** ACTIVE / PENDING  
**Current execution head:** `13e42a16aaae9ee117abd30059bf56079617695d`

The false stale-input blob blocker has already been diagnosed separately: raw SHA-1 of bytes was confused with Git blob object identity. Canonical Git commit-tree object identity is the authority for pinned path checks.

The current Root-O continuation should proceed on the existing authorized lineage, not create a duplicate root.

Expected high-level continuation:
- migrate the newly authorized stale intentional-RED test to the current prepare-artifact authority API;
- rerun complete verification with the corrected Gate-0 axis separation;
- resolve any genuine in-scope defect through TDD/systematic debugging;
- run fresh independent review;
- freeze product/test candidate;
- write evidence separately;
- hand off to a fresh independent Root-O recertification.

This is the critical path for real-source authority closure.

### FRONTIER-G0 — Gate-0 V7 recovery continuation

**State:** READY FOR STATE RECONCILIATION  
**Current branch head:** `84117b6892f9dfa8ec22cd16538c5cdb2f2971ca`

The branch contains implementation beyond the last cleanly described accepted Task-2 checkpoint. Durable state/handoff still says Task 3 is next/not started while branch content includes Task-3-looking runtime/test material.

The first action must be reconciliation, not blind implementation.

Expected high-level continuation:
- mechanically compare Task-2 accepted checkpoint to current branch tip;
- classify later commits/files against the frozen V7 plan;
- reconstruct or reproduce Task-3 RED/GREEN/review evidence where possible;
- accept, remediate, or park Task 3 truthfully;
- continue only the next authorized READY task;
- preserve existing accepted Tasks 1-2;
- do not reinterpret synthetic readiness as real Pilot activation.

This Goal can run concurrently with Root-O because the live product write domains are disjoint, subject to shared resource serialization.

### FRONTIER-C — Current candidate convergence analysis

**State:** READY READ-ONLY

Purpose:
- identify which noncanonical historical candidate branches still matter;
- distinguish preservation/evidence branches from live execution inputs;
- map exact contract deltas among semantic-core, multi-source, editorial/QC, VIP-FVS, and Gate branches;
- reconcile Problem/deferred labels against later fixes;
- prepare the post-Root-O frontier without merging or implementing.

This work should be read-only and can run concurrently with both writer Goals.

It is not an integration Goal.

## 7. Rolling-frontier rule

The project should not prelaunch a fixed number of roots.

At every meaningful milestone:
1. fetch current refs;
2. update dependency/authority predicates;
3. classify candidate Goals as READY, SOFT_WAIT, HARD_WAIT, PARKED, or SUPERSEDED;
4. fill available capacity only with genuine READY Goals;
5. preserve heavy-resource serialization;
6. recompute after every terminal milestone.

This avoids both extremes:
- unnecessary serialization ("wait for everything");
- fake parallelism ("create roots merely because residual work exists").

## 8. Candidate successor Goal catalog

The following catalog is retained from the stronger long-horizon parts of the ChatGPT survey, modified by Codex current-state evidence.

### S1 — VIP-FVS / Persistent-Index Operational Integrity

Entry condition:
- immutable Root-O terminal candidate exists;
- stale-base comparison performed;
- exact write packet frozen.

Likely topics:
- manifest-relative identity/path binding;
- strict-xfail persistence defects;
- DEF-8 negative controls;
- short-vector append;
- mirror-failure asymmetry;
- sibling-guard TOCTOU;
- late-refusal/generation recovery;
- non-hermetic generated-media test issues.

Do not start against the active Root-O writer surface.

### S2 — Generated Real-Source Editorial/QC E2E

Entry condition:
- Root-O terminal;
- relevant Gate-3/editorial contracts explicitly accepted for this bounded scope;
- generated-media-only authority.

Outcome:
source-native prepare -> refine -> human decision -> edit plan -> bounded non-production render/QC with attributable PTS/timebase and receipt binding.

Protected/archive media and production export remain separately authorized.

### S3 — Gate-0 Diagnostic Outcome

Entry condition:
- software baseline frozen;
- exact scored/held-out corpus authorized;
- required model execution/download/provider scope explicitly authorized;
- protocol/preregistration frozen.

Outcome:
answer Gate-0's actual scientific question against a transparent metadata baseline.

### S4 — Gate-1 Representation / Capability Outcome

Entry condition:
- exact validity-bearing Gate-0 evidence required by governing semantics;
- Gate-1 comparison protocol frozen;
- treatment/model/provider permissions explicit.

Outcome:
controlled-axis comparison with evidence-supported disposition, not preselected winner.

### S5 — Gate-2 Representative Reliability / Scale Outcome

Entry condition:
- accepted workflow selected;
- workload/targets/fault matrix frozen;
- operational substrate sufficiently stable;
- execution authority explicit.

Outcome:
measure deficits first, then make the smallest mechanism eligible only if evidence justifies it.

### S6 — Gate-3 protected/production work

Not an ordinary automatically scheduled successor.

Requires explicit owner authorization for:
- protected/archive media;
- real production export;
- Gate-3 maturity/promotion claim;
- production QC.

## 9. Parallelism model

### 9.1 Separate worktrees make overlapping file experimentation technically possible

Different top-level Goals may modify the same path in different isolated branches/worktrees.

That is not inherently unsafe.

The cost is deferred convergence.

The decision criterion is therefore:
**expected wall-clock gain from parallel exploration > expected convergence/reconciliation cost.**

### 9.2 Same-file overlap is not the same as hard dependency

Two branches may independently change the same file if:
- their capability outcomes are independently meaningful;
- neither consumes an unfrozen output contract from the other;
- both use isolated branches/worktrees;
- later convergence is explicitly planned.

By contrast, if B's acceptance requires A's yet-unfrozen API, B has a hard dependency even if Git paths do not overlap.

### 9.3 One active writer per branch/path ownership domain

Within one Goal/worktree, overlapping writers remain prohibited unless explicitly serialized under one owner.

### 9.4 Flat subagent orchestration

Nested delegation is not assumed.

Preferred runtime structure:

ROOT COORDINATOR
-> many flat subagents

The root is control plane:
- decomposes;
- assigns unique scopes;
- adjudicates findings;
- verifies outputs;
- closes terminal agents;
- recycles capacity.

Workers own bounded tasks/lane files.

Use maximum useful dependency-safe concurrency, not a fixed target number.

## 10. Goal failure/deferred-problem semantics

Ordinary failure must not automatically end a Goal.

Default flow:
failure
-> preserve evidence
-> systematic debugging
-> specific root-cause hypothesis
-> bounded repair attempt
-> RED/fix/GREEN where applicable
-> review
-> RESOLVED or durable DEFERRED Problem
-> continue unaffected READY frontier.

Default same-root-cause repair budget:
three evidence-supported remediation generations.

Do NOT count:
- environment/bootstrap failures before intended path;
- stale-input refusal;
- harness failures unrelated to intended behavior.

A Goal may finish as `GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS` only if:
- declared capability works;
- no unresolved GOAL_BLOCKER remains;
- no critical integrity/security/source/evidence defect is hidden;
- deferred Problems include evidence and reconsideration triggers.

## 11. Convergence architecture

Parallel roots never auto-merge merely because tests are green.

Adaptive sequence:

### E — Convergence Analysis
Read-only comparison of branch heads, path overlap, API/schema/semantic deltas, Problems, tests, assumptions, and evidence.

### F — Resolution Design
Choose dominant/coexisting/reconciled semantics for material conflicts.

### G — Challenge / Adjudication
Optional but recommended when conflict is high-risk or ambiguous.
Fresh reviewers attempt to falsify F's proposed resolution.

### H — Remediation Execution
Fresh isolated worktree implements approved reconciliation using TDD and bounded remediation.

### I — Integration
Controlled integration branch, dependency-ordered, with combined regressions.
Canonical main remains separately owner-controlled.

Small convergence may collapse E+F or H+I.
Large/high-risk convergence should retain fresh contexts.

## 12. Resource policy

Logical Goal concurrency does not imply unlimited heavy runtime concurrency.

Retain:
- heavy local execution max 1 unless explicitly revised;
- model-heavy max 1;
- FFmpeg-heavy max 1;
- worktree/ref administration serialized;
- shared environment mutation serialized;
- canonical-main integration single-writer/owner controlled.

Lightweight code analysis, tests, static review, survey, and isolated synthetic work may use broader concurrency when resources allow.

## 13. Authority and safety invariants

No future Goal may infer authority for:
- protected/archive media;
- provider/cloud calls;
- model downloads;
- network egress;
- Gate promotion;
- canonical-main integration;
- destructive Git;
- production render/export.

Source media remains immutable absent explicit approved policy.

Exact temporal work remains source-native PTS/timebase based.

Semantic/provider timestamps remain candidate evidence only.

Canonical evidence classes remain:
- MEASURED
- MATCHED
- VISUALLY_OBSERVED
- AUDIO_OBSERVED
- EDITORIAL_INFERENCE

`NOT_OBSERVED` remains an availability/state marker, not an evidence class.

## 14. Alternatives considered

### Alternative A — Launch ChatGPT R1-R4 immediately
Advantage: high apparent parallelism.
Risk: duplicates live Gate-0 work, reopens parked Gate-3 without fresh owner direction, hardens Gate-2 before measurement question, and may recreate already-certified Gate-1 work.
Disposition: REJECT AS CURRENT FRONTIER, RETAIN AS SUCCESSOR IDEAS.

### Alternative B — Follow only Codex C1/C2/C3 forever
Advantage: strong current-state fidelity.
Risk: too short-horizon; does not preserve a coherent post-Root-O capability roadmap.
Disposition: REJECT AS COMPLETE LONG-RANGE DESIGN.

### Alternative C — Hybrid rolling frontier
Use Codex-style repository truth for READY-now selection and ChatGPT-style capability architecture for successor catalog.
Disposition: RECOMMENDED.

## 15. Six-Cycle iterative refinement

### Cycle 1 — Freshness
Re-fetched main, admin, Root-O planning, Root-O execution, Gate-0 recovery, and both survey branches.
Result: current-frontier design remains tied to exact observed refs.

### Cycle 2 — Coverage
Checked that the design covers:
- Root-O;
- Gate-0 live recovery;
- Gate-1;
- Gate-2;
- Gate-3;
- VIP-FVS;
- persistent index;
- editorial/QC;
- empirical Gate outcomes;
- Problem handling;
- convergence;
- resources;
- authority.
Result: no major program layer intentionally omitted.

### Cycle 3 — Dependency falsification
Attempted to falsify the proposed three-frontier structure.
Result:
- Root-O and Gate-0 writer paths are presently separable;
- current convergence analysis is read-only;
- Gate-1/2/3 do not have equivalent current writer eligibility.
Three-frontier structure retained.

### Cycle 4 — Shared-contract / safety audit
Checked temporal authority, evidence taxonomy, source authorization, shared CLI/API surfaces, resource leases, source immutability, provider/model/protected-media boundaries.
Result: successor catalog needs explicit entry predicates; no automatic promotion.

### Cycle 5 — Throughput vs convergence cost
Compared immediate four-root hardening with live-goal continuation.
Result:
continuing existing live Goals gives better throughput because it avoids duplicate bootstrap and stale ownership; read-only convergence prepares the next wave without blocking writers.

### Cycle 6 — Adversarial planning review
Looked for:
- duplicate roots;
- historical evidence presented as current;
- parked work reopened accidentally;
- owner intervention at every ordinary failure;
- hidden resource collisions;
- over-serialization.
Result:
hybrid rolling-frontier retained; implementation Goal prompts should be macro-Goals with bounded autonomous remediation and durable deferred Problems.

## 16. Proposed rollout / epoch plan

This section is a planning-level sequence, NOT an executable task packet.

### Epoch 0 — Owner review
Owner reviews this written design.
No Goal prompt is generated from this spec until approval.

### Epoch 1 — Current frontier
Once approved, prepare three execution packages:

1. **Goal O — Root-O RECERT-001 Completion**
   - writer Goal;
   - continue existing branch;
   - macro execution until candidate-ready or genuine hard blocker.

2. **Goal G0-R — Gate-0 V7 State Reconciliation + Continuation**
   - writer Goal;
   - continue existing branch;
   - first reconcile Task-3 reality;
   - then continue READY V7 frontier.

3. **Goal C — Current Candidate Convergence Survey**
   - read-only Goal;
   - map exact noncanonical candidate deltas and prepare next frontier.

Goals O and G0-R may run concurrently.
Goal C may run concurrently with both.
Heavy execution remains globally serialized.

### Epoch 2 — Frontier recomputation
When any Epoch-1 Goal reaches a milestone:
- fetch all refs;
- update dependency predicates;
- ingest Goal C findings;
- decide which successor Goals are now READY;
- launch approximately 3-6 only if genuinely independent/useful.

Do not target a fixed count.

### Epoch 3 — Parallel capability wave
Use isolated worktrees, flat subagent swarms, durable Problems, bounded remediation, and explicit shared-contract deltas.

Overlap is allowed when intentional and worth the convergence cost.

### Epoch 4 — Convergence
Run E/F/G/H/I adaptively according to actual branch count and semantic conflict.

### Epoch 5 — Empirical evidence programs
After software/integration prerequisites and explicit authorities:
- Gate-0 diagnostic outcome;
- Gate-1 capability comparison;
- Gate-2 representative reliability/scale;
- Gate-3 protected/production work only by separate owner decision.

## 17. Next planning artifact after owner approval

If the owner approves this spec, the next artifact should be a formal execution plan produced with the Superpowers `writing-plans` workflow.

That plan should:
- freeze current refs again;
- define exact Goal O / G0-R / C task packets;
- define branch/worktree ownership;
- define subagent orchestration;
- define macro-Goal terminal states;
- define resource serialization;
- define durable Problem recording;
- define evidence and review requirements;
- define stale-base checks;
- define rolling-frontier recomputation triggers.

Only after that plan is reviewed should final Goal prompts/launchers be generated.

## 18. Non-claims

This synthesis does NOT claim:
- Root-O is complete;
- Gate-0 V7 Task 3 is accepted;
- any new Gate-1/2/3 work is authorized;
- any Gate outcome exists;
- canonical main integration is authorized;
- protected/archive media use is authorized;
- provider/model/cloud execution is authorized;
- production readiness.
