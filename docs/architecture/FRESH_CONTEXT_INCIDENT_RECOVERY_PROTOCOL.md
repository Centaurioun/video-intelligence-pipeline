# Fresh-Context Incident Recovery Protocol (FCIR)

**Status:** Owner-approved documentation amendment; effective upon canonical adoption.  
**Read only when triggered:** The eight binding core rules are in [AGENTS.md](../../AGENTS.md). Sections 1–5 explain their application; appendices are optional reference, not additional mandatory reading or workflow steps.

FCIR supplements [Throughput-first development §§20–23](THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md), the [native-thread runbook](CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK.md), [subagent lanes](SUBAGENT_LANE_PROTOCOL.md), [main-agent sync](MAIN_AGENT_SYNC_PROTOCOL.md) and [resource policy v5](../portfolio/portfolio-v1/resource-policy-v5.yaml). It uses existing Goal/Problem/lane records and live tools, not a new product subsystem, ledger schema, scheduler, or authorization mechanism. Narrower task grants and safety rules control.

## 1. Recognize the trigger

Escalate when two consecutive substantive investigation/repair cycles at the same load-bearing Problem or blocked acceptance frontier yield no discriminating evidence, verified correction, or meaningful reduction of uncertainty. Escalate earlier when an actual execution contradicts readiness and a small deterministic check cannot establish why, or when conflicting evidence or integrity/authority risk makes continued same-context repair unproductive. Repeated distinct errors at one boundary can justify investigating that boundary.

The Controller proactively reports and holds affected work; unrelated authorized READY work continues. A clear first defect and routine prerequisites use existing procedures; a permission denial is not a defect to bypass.

A diagnostic cycle is not necessarily a behavior-changing remediation generation. Malformed commands and harness errors do not count as behavioral RED. Do not reset budgets by renaming a problem or changing agents. A genuinely new root-cause family requires new evidence in the existing Problem record; after three failed repair generations in a load-bearing family, reconsider architecture before another repair.

## 2. Launch an independent investigation

Architect → existing Lead Controller → fresh native Codex Investigator → scoped diagnostic workers → Investigator → Controller → Architect.

The Controller preserves the affected state and sole integration/writer ownership. The Investigator is read-only with isolated synthetic scratch, not a replacement Controller. Use a genuinely fresh native thread, not a fork or an in-process substitute for the native root. Follow the native-thread runbook for current tool discovery, verified project/base/worktree/thread identity, pending-client-key resolution, model binding (approved concrete Luna-family model, Medium reasoning) and lifecycle. Do not duplicate ambiguous creation.

Dispatch two or more independent READY questions concurrently when supported and useful, with separate scratch ownership. An indivisible question can remain one task. If nesting is unavailable, the verified fresh Investigator may investigate directly or the Controller may arrange independent native peers within policy; disclose the adaptation. If fresh native creation/binding is unavailable, record the blocker and use an explicitly requested manual fresh session if needed. No automatic external provider, competing writer or unattended execution. Actual Controller succession uses the separate continuity procedure.

## 3. Give a compact incident packet

Reuse the existing Problem and Goal state. Include:

- Stable Problem/Goal ID, blocked outcome, severity/dependencies, exact candidate SHA/tree and relevant contracts.
- Expected/observed behavior, error and effective commands, environment, prior attempts, accepted evidence, remaining budgets, confirmed facts versus hypotheses.
- Distinct falsifiable questions, permitted reads, scratch/write mode, resources, verification, data-handling limits, stop conditions and parent recipient.

Keep private records restricted and share only authorized necessary evidence. No new private-media access, actual model/provider operations, downloads, product writes, destructive actions or integration follow from this investigation. Do not paste the entire prior conversation or instruct investigators to confirm a favored diagnosis.

## 4. Investigate and return evidence

Use Superpowers by trigger: systematic-debugging for causality, dispatching-parallel-agents for independent questions, brainstorming for recovery alternatives, and relevant review/verification skills. Useful domains include execution forensics (actual arguments/state), production-path reproduction with synthetic fixtures, independent contract/counter-hypothesis analysis, and relevant Git/history evidence. Choose only distinct questions.

Prefer a discriminating positive and negative test of the actual failing boundary over more record checks. A hash establishes identity, not correctness; CLI help and mocked success do not establish operational readiness. Report exact commands/results, candidate, causal evidence and contradictions, smallest correction, rejected alternatives, acceptance checks, remaining blockers and limits. Distinguish executed observations from static inspection; use existing evidence classes and Problem root-cause states, with NOT_OBSERVED for missing evidence.

Investigator reconciles worker results; Controller verifies evidence, base, ownership and staleness, then sends one compact report to the current Architect conversation. Recover durable handoffs after messaging failures; never infer acknowledgement or completion. No routine Owner relay or separate mandatory report per child.

## 5. Decide, verify and resume

Prefer a configuration/argument correction, then an existing operational-preflight/test correction, then a narrow product repair with TDD if justified. Reconsider architecture only when evidence or exhausted repair budgets warrant it. Apply proportionate review and verification before claiming success. Preserve previous artifacts and receipts, retention limits, immutable sources and native temporal evidence.

For a future authorized operational launch, validate the actual effective arguments and production prerequisites, using one independently bound argument vector rather than two manually reconstructed commands. Prefer synthetic/model-free tests before consuming real execution authority. A real private-input preview still requires source authority; separately required execution release and genuine consent remain mandatory.

One investigation round is the default; further rounds require a concrete unresolved decision and new discriminating evidence. Close children after durable handoff, release ownership and resume only authorized work. If blocked, park the affected frontier rather than manufacture work. A verified correction is not proof of wider product, real-source or Gate readiness.

Existing pinned execution branches should read the adopted canonical policy when triggered without merging/rebasing product code merely to obtain this document. Record the policy ref; resolve conflicts with narrower current authority. Current task and Architect conversation are mutable bindings, not permanent protocol values.

---

# Optional reference — historical precedent and design rationale

The appendices explain why FCIR exists and illustrate its application. They are not prerequisites to routine debugging or additional certification gates.

## Appendix A — Worked precedent: R278 Personal Local (historical, not a new grant)

The following example motivates the protocol. It is not the current live project state and does not authorize a retry.

- [Attempt 001 receipt, immutable execution evidence](https://github.com/Centaurioun/video-intelligence-pipeline/blob/1e2ca00bd3c93893a63c37e823260cd54115d6fe/docs/agent-runs/2026-12-09-r193-runtime-readiness/R278_PERSONAL_LOCAL_ATTEMPT_001_EXECUTION_RECEIPT.md): actual local model BUILD/query encoding and sealed persistence succeeded, but public projection rejected a legitimate digest-qualified source revision. Ranked public output was NOT_OBSERVED. [Accepted model-free repair](https://github.com/Centaurioun/video-intelligence-pipeline/commit/7a7115e12cb5f1c339e9c760d724e24d2a896ad5) addressed projection and success-publication order; this was a different defect from the next launch failure.
- [Attempt 002 readiness](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8340aefdb9e78de628ca8caf2c3cf8dc5b4aea0b/docs/agent-runs/2026-12-09-r193-runtime-readiness/R278_A09_ATTEMPT_002_EXACT_READINESS_RECEIPT.md) passed record comparisons and CLI help. [Terminal receipt](https://github.com/Centaurioun/video-intelligence-pipeline/blob/4c1b52cf5c625ea0247261700bd04195124f2eaa/docs/agent-runs/2026-12-09-r193-runtime-readiness/R278_A10_ATTEMPT_002_TERMINAL_RECEIPT.md) recorded exit 1 / BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID before app consent, with no model construction/inference or new output. Its claim that the missing output root caused the failure was incomplete: the actual input argument was the relevant variable.
- The Owner requested a scoped external Antigravity investigation instead of more same-context retries. [Draft PR #344](https://github.com/Centaurioun/video-intelligence-pipeline/pull/344) contains an [immutable report](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d8c5ea57d74917b26e7773574093f41998ab6217/docs/agent-runs/2026-12-09-r193-runtime-readiness/R278_ANTIGRAVITY_INDEPENDENT_ROOT_CAUSE_REVIEW.md). The Architect verified its single-document delta, source trace, and published evidence; Antigravity reported 26 tests passing and four synthetic CLI subprocess cases. Valid existing input plus absent output reached synthetic cancellation; missing, relative and symlinked input paths reproduced the same error. Identical error bytes did not distinguish these hypotheses. The report found the preflight field set omitted artifact_root and help did not exercise production preview.
- A fresh local Codex Controller used independent scoped agents. Its consolidated report to the Architect verified the frozen historical dry-launch record locally and found that the effective --artifact-root was bound to the absent new output destination. The reported path was absolute, with existing components readable/traversable and no observed symlink. The Architect accepted this local evidence in conjunction with source and independent synthetic findings; the restricted record itself was not available to the Architect. The earlier attempt's literal input-root argv was NOT_ESTABLISHED. This is a reported local investigation, not a claim of independent Architect access or rerun.
- Accepted minimum recovery decision: independently bind existing prepared-input root separately from the unused output root, use the same effective arguments with the existing production preview mechanism, and reject a regenerated-preview digest mismatch. Preserve the no-follow validator. No product-code correction was needed for the confirmed launch binding issue. The operational correction and any next real-source result must be independently qualified; this policy does not claim they have already succeeded.

**Transferable rule:** distinguish identity/record verification, operational validation, and actual product acceptance. Do not rearchitect a functioning model/index pipeline to fix a mistaken CLI argument. Do not weaken safety to make a bad argument pass. Do not require an external model or a new Owner-mediated session to obtain a fresh perspective in future incidents.

## Appendix B — Six-cycle refinement and decision rationale

| Cycle | Decision and improvement |
| --- | --- |
| 1. Evidence and intent | Non-progress and misleading readiness are the target, not replacing Codex indiscriminately. R278 exposed a missing operational predicate despite extensive record checks. |
| 2. Alternatives | Same-context debugging remains cheapest for simple defects but risks fixation when stuck. Replacing the Controller on every incident loses context and writer continuity. External investigations can help but depend on another provider and approval. Select a fresh native read-only investigation root under the existing Controller. |
| 3. Authority and invariants | Hold affected actions; maintain sole writer, immutable source/evidence, native PTS/timebase, resource ceilings, separate real-source permissions and existing repair/launch budgets. No automatic escalation of authority. |
| 4. Decomposition | Independent causal forensics, actual reproduction and contract challenge run concurrently only if separable; preserve one verified return path. Use existing native-thread, lane and Problem mechanisms. |
| 5. Adversarial cases | Identical error strings can mask distinct causes; compare actual effective arguments and positive/negative execution. Pending creation is not a thread; stale results, message timeout, incompatible models, missing records and unsupported nesting must be disclosed without duplication or fabricated success. |
| 6. Convergence | Architect selects the least invasive evidence-supported correction; require actual boundary verification and one durable closeout. Park if still blocked; reconsider architecture at budget exhaustion. No repetitive certification or separate automation subsystem. |

Rejected alternatives remain reconsiderable: use full Controller succession when continuity/ownership is itself the blocker; seek an external authorized independent review when native capabilities cannot answer a genuinely material question; reopen design only when evidence warrants it. Do not adopt a persistent automated scheduler without a separate design and approval.

## Appendix C — Scenario examples (illustrative, not executed tests)

| Scenario | Example application |
| --- | --- |
| First clear missing local input path | Ordinary systematic debugging; correct only with scope and verified intended path. |
| Two non-progress cycles on one blocked user outcome, including differing error strings | Trigger one fresh incident root; hold affected actions, continue independent READY work. |
| A claimed readiness gate passes but actual launch refuses before consent | Investigate the actual prerequisite; don't consume another real launch or broaden authority. |
| Fresh thread creation returns an unresolved client key | Record blocker; resolve through supported tool only; no duplicate creation. |
| Three useful independent domains but only two permitted concurrent workers | Dispatch two, then refill with the third when eligible; do not exceed resources. |
| A fresh Investigator finds a plausible product defect with no RED evidence | Report hypothesis; require minimal discriminating test before authorized repair. |
| Original Controller still owns a dirty active worktree | Keep investigator isolated/read-only; no competing writer, cleanup, reset, or takeover. |
| Three failed repairs in the same root-cause family | Hold/park and reconsider architecture; fresh thread does not reset budget. |
| Missing source authority or consumed one-shot grant | Diagnosis only within existing read scope; obtain separate applicable authorization before any new real operation. |
| Results from old base or lost return message | Reconcile exact base and durable handoff, report stale/unknown status; no automatic acceptance. |

