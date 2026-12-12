# Fresh-Context Incident Recovery Protocol (FCIR)

**Status:** Proposed project-wide governance amendment; operative after explicit Owner approval and canonical adoption.  
**Purpose:** Break non-progressing debugging loops without restarting accepted work, widening execution authority, or manufacturing additional engineering bureaucracy.  
**Scope:** Repository engineering, qualification, integration, tooling, and operational-readiness incidents.  
**Decision basis:** Owner direction following the R278 recovery investigation (2026-12-12/13).

This protocol supplements [Throughput-first development, sections 20–23](THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md), the [native-thread runbook](CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK.md), [subagent lanes](SUBAGENT_LANE_PROTOCOL.md), [main-agent sync](MAIN_AGENT_SYNC_PROTOCOL.md), [resource-policy v5](../portfolio/portfolio-v1/resource-policy-v5.yaml), and the current task/Goal grant. It introduces no new product/runtime subsystem, tool API, or scheduler. It adds no source access, model/provider, destructive, production, Gate, or main-integration authority. Explicit narrower authorization always wins. Preserve existing Problem budgets and ownership rules.

## 1. Activation: detect non-progress, not agent count

The Principal Architect SHALL initiate this procedure when evidence indicates any of the following:

- Two consecutive substantive investigation/repair cycles on a load-bearing Problem or the same blocked acceptance frontier produce no new discriminating evidence, no verified correction, and no meaningful reduction of uncertainty.
- A readiness/repair claim is contradicted by actual execution and the cause is not immediately established by a small deterministic check; repeated distinct symptoms at the same execution boundary are a reason to inspect the boundary rather than patch each symptom.
- Material contradictory evidence, repeated incorrect hypotheses, or significant integrity/authority risk makes further same-context repair unsafe or unproductive. Escalate earlier than two cycles when justified.

The Lead Controller SHALL flag these triggers proactively, report the Problem and evidence to the Architect, and hold the affected execution/repair lane rather than wait for repeated Owner intervention. The Architect issues the bounded fresh investigation directive as soon as a trigger is established. A first straightforward reproducible defect with a clear correction remains ordinary systematic debugging. A genuine permission denial or absent separately authorized capability is not a defect to bypass. A simple environmental prerequisite follows the existing authorized recovery ladder.

A cycle here is an evidence/diagnostic loop, not automatically a remediation generation. The existing definition and default maximum of three evidence-supported failed behavior-changing repair generations still apply. Malformed commands or harness failures may demonstrate non-progress but do not count as behavioral RED or automatically consume a repair generation. Fresh context, a new error string, a new agent, or a new branch never resets either budget or a consumed operational launch. A materially different root-cause family must be documented in the existing Problem record before any new repair budget is considered. After three failed generations in a load-bearing family, stop and reconsider architecture; no guessed fourth fix.

## 2. Chain of command and isolation

Normal routing:

```text
Principal Architect
  -> existing Lead Controller (retains ownership and integration authority)
     -> fresh native Codex Incident Investigation Lead (READ_ONLY)
        -> independent diagnostic subagents (READ_ONLY + isolated synthetic scratch)
        <- evidence / compact handoffs
     <- reconciled investigation and minimum recovery recommendation
  <- independently checked Controller report
  -> bounded correction / hold / further evidence decision
```

The original Controller remains the sole execution coordinator and canonical integrator. Suspend only affected writes, launches and dependent work; preserve their state. Other independently authorized READY work may continue. The Investigator is not a second Lead Controller, a competing writer, or an automatic successor. If actual Controller succession is necessary, the existing continuity and lease-release procedure applies separately; an idle thread alone is insufficient.

The Controller SHALL request a genuinely fresh native Codex thread with a self-contained first-turn packet, not fork the stuck conversation or substitute an in-process agent for the required native investigation root. Use the current supported native tools and exact project/immutable candidate/worktree binding, following the native-thread runbook. Resolve pending/native identity correctly, verify actual thread and worktree/base, and record observed lifecycle. Do not duplicate an ambiguously created thread. Freeze the currently approved concrete Codex Luna-family model and Medium reasoning in accordance with the repository executor policy; verify effective settings where supported. Do not invent tool arguments or assume the capability exists.

The Investigator starts read-only, verifies the candidate and authority, and uses nested subagents where positively supported. Dispatch two or more genuinely independent READY diagnostic tasks concurrently before waiting for peers; choose the number by distinct questions, capacity and resource policy. One coherent indivisible question may need only one investigator. Do not split work artificially or commission redundant consensus. Each worker gets exact scope, a falsifiable question and separate scratch/evidence ownership; shared immutable source is allowed for distinct questions. No tracked product writes, historical evidence mutations, or shared-environment changes are implied. Only the Controller may integrate a later authorized repair.

If native fresh creation/binding or compliant nested delegation is unavailable, report the exact blocker and preserve state. Where nested delegation alone is unavailable, the verified fresh Investigator may perform the focused work itself or the Controller may arrange independently scoped native diagnostic peers under existing policy and disclose the change. If no fresh native root can be established, the Architect may request a manually launched fresh Codex session with the same packet; do not silently substitute the stuck context, an external provider, or a competing writer. No unattended scheduler or continued work after the live host stops is implied. Google Antigravity or another external investigator is optional only under separate explicit authorization, not a required dependency or default fallback.

## 3. Mandatory incident packet

The Architect supplies, and the Controller binds, a compact packet using the existing Goal/Problem/lane state rather than creating a parallel tracking system:

- Goal and stable Problem ID, blocked acceptance outcome, severity and affected dependencies; current authority and stop conditions.
- Exact immutable base SHA/tree, repository, governing specifications, relevant receipts, current ownership and known environment/runtime; distinguish historical from current evidence.
- Expected versus observed behavior, reproduction/error, actual commands/arguments where authorized, what was already attempted, failed approaches, prior accepted results, and remaining budgets.
- Confirmed observations versus hypotheses, including previous diagnosis as a hypothesis if not established. Provide primary evidence, not the entire stuck conversation or a directive to prove a favored conclusion.
- Independent diagnostic questions, read scope, scratch/write mode, resource limits, required verification, allowed data handling, expected handoff and parent recipient.
- Explicit prohibitions: no new real/protected media access, model inference/downloads, provider/cloud processing, credentials disclosure, destructive operations, product-code mutation or integration unless separately authorized. Private records remain restricted; pass only locally necessary authorized evidence and publish redacted findings/digests, not raw paths, media, frames, vectors, secrets, or other private payloads.

Record the packet and incident state through existing durable Problem/lane surfaces. Do not add schema fields to established machine-readable ledgers without a separate justified change.

## 4. Diagnostic execution and return

Use Superpowers by trigger: systematic-debugging for causality; dispatching-parallel-agents for distinct questions; brainstorming for recovery alternatives or architecture reconsideration; using-git-worktrees for isolated execution; receiving-code-review for competing findings; TDD for any later behavior-changing fix; requesting-code-review and verification-before-completion at the applicable existing boundaries. Do not run every skill as a ritual.

Choose useful independent domains from the actual incident, for example:

| Domain | Distinct question | Expected evidence |
| --- | --- | --- |
| Execution forensics | What exact argument, state, environment or dependency actually failed? | Restricted existing records, exact call chain, filesystem/runtime metadata, contradictory facts. |
| Reproduction / operational boundary | Can the symptom be reproduced or falsified without the expensive or protected operation? | Actual production entrypoint/validator with synthetic fixtures; positive and relevant negative cases. |
| Independent contract / counter-hypothesis | Is the proposed cause sufficient, are accepted invariants intact, and is there a smaller correction? | Source references, counterexamples, test limitations, minimum alternatives. |
| Evidence / history (only when distinct) | What prior accepted result or historical Problem changes this diagnosis? | Exact candidate/receipt/blob references and missing evidence. |

Investigators SHOULD prefer actual discriminating observations over more documentation. Freeze successful/failed commands and observed exit codes, distinguish static inspection from executed tests, and separate a fixture demonstration from production-path evidence. Hash agreement is identity evidence, not semantic validity. Test a real application boundary with synthetic data when feasible; a help command, mock success, matching digests or a passing unrelated suite is insufficient for actual readiness. No synthetic result grants consent or proves real-media quality.

The Investigator reconciles its subagents' findings, checks causal claims against the source and observations, and reports compactly to the original Controller using verified native messaging or durable handoff pointers. The Controller independently verifies the material evidence, checks base/ownership/staleness, and forwards one consolidated report to the Architect in the current approved Architect conversation (using the In-App Browser when supported). Workers do not bypass the Controller or require the Owner as routine message relay. If delivery fails, recover the durable handoff with the current native tools, do not equate silence with completion, and never claim a message was acknowledged when it was not.

Required report: exact candidate; symptom and call chain; root-cause state; supporting and contradicting evidence; actual commands/results or NOT_OBSERVED; smallest correction and rejected alternatives; positive/negative acceptance checks; remaining blockers, downstream impact, and authority required. Use existing Problem root-cause states and severity/frontier fields; optional finding labels CONFIRMED_BLOCKER, CONFIRMED_DEFECT, POTENTIAL_RISK, NOT_ESTABLISHED, NON_BLOCKING are report labels, not new evidence classes. Preserve the canonical assertion-level evidence classes and NOT_OBSERVED status.

## 5. Architect disposition and exit

The Architect SHALL choose the smallest sufficient recovery based on the verified report, not majority vote or the number of agents:

1. Configuration/argument correction only, when sufficient.
2. Existing operational-preflight or test boundary correction.
3. Narrow product-code correction with TDD when a confirmed product defect warrants it.
4. Bounded further investigation only for a material unresolved distinction, or park affected work if evidence/authority is unavailable.
5. Architecture reconsideration when required by exhausted remediation or evidence of a wrong design; preserve accepted components.

Do not authorize a real/protected workload merely to prove readiness when a model-free synthetic/production-path check can first falsify it. After applicable source authority is granted, any actual preview of private derivatives counts as private input access even if model-free. Use one independently bound effective argument vector for validation and later dispatch, not two manually reconstructed commands. Revalidate operational prerequisites immediately before any separately authorized launch. An exact execution release and genuine app consent, if required, remain mandatory.

One incident investigation is sufficient by default; further fresh rounds require a concrete unresolved decision and new discriminating evidence. Do not create a review-of-review loop. A speculative/non-blocking improvement is not automatically a task. An exhausted or unauthorized operation stays closed/held. Preserve all prior artifacts, retention deadlines and accepted evidence; never rewrite historical receipts to erase mistakes. Close or mark incident children terminal after durable handoff, release their ownership, and resume the original Controller only for the Architect-authorized correction. No repeated approval is needed for ordinary already delegated technical decisions; Owner-only decisions remain Owner-only.

Completion means the identified defect/operational condition has been verified by proportionate tests on the exact relevant candidate, no material blocker remains for the declared next step, and remaining unobserved facts are explicit. It does not mean the broader product, Gate, real-source qualification or production operation is complete.

## 6. Worked precedent: R278 Personal Local (historical, not a new grant)

The following example motivates the protocol. It is not the current live project state and does not authorize a retry.

- [Attempt 001 receipt, immutable execution evidence](https://github.com/Centaurioun/video-intelligence-pipeline/blob/1e2ca00bd3c93893a63c37e823260cd54115d6fe/docs/agent-runs/2026-12-09-r193-runtime-readiness/R278_PERSONAL_LOCAL_ATTEMPT_001_EXECUTION_RECEIPT.md): actual local model BUILD/query encoding and sealed persistence succeeded, but public projection rejected a legitimate digest-qualified source revision. Ranked public output was NOT_OBSERVED. [Accepted model-free repair](https://github.com/Centaurioun/video-intelligence-pipeline/commit/7a7115e12cb5f1c339e9c760d724e24d2a896ad5) addressed projection and success-publication order; this was a different defect from the next launch failure.
- [Attempt 002 readiness](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8340aefdb9e78de628ca8caf2c3cf8dc5b4aea0b/docs/agent-runs/2026-12-09-r193-runtime-readiness/R278_A09_ATTEMPT_002_EXACT_READINESS_RECEIPT.md) passed record comparisons and CLI help. [Terminal receipt](https://github.com/Centaurioun/video-intelligence-pipeline/blob/4c1b52cf5c625ea0247261700bd04195124f2eaa/docs/agent-runs/2026-12-09-r193-runtime-readiness/R278_A10_ATTEMPT_002_TERMINAL_RECEIPT.md) recorded exit 1 / BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID before app consent, with no model construction/inference or new output. Its claim that the missing output root caused the failure was incomplete: the actual input argument was the relevant variable.
- The Owner requested a scoped external Antigravity investigation instead of more same-context retries. [Draft PR #344](https://github.com/Centaurioun/video-intelligence-pipeline/pull/344) contains an [immutable report](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d8c5ea57d74917b26e7773574093f41998ab6217/docs/agent-runs/2026-12-09-r193-runtime-readiness/R278_ANTIGRAVITY_INDEPENDENT_ROOT_CAUSE_REVIEW.md). The Architect verified its single-document delta, source trace, and published evidence; Antigravity reported 26 tests passing and four synthetic CLI subprocess cases. Valid existing input plus absent output reached synthetic cancellation; missing, relative and symlinked input paths reproduced the same error. Identical error bytes did not distinguish these hypotheses. The report found the preflight field set omitted artifact_root and help did not exercise production preview.
- A fresh local Codex Controller used independent scoped agents. Its consolidated report to the Architect verified the frozen historical dry-launch record locally and found that the effective --artifact-root was bound to the absent new output destination. The reported path was absolute, with existing components readable/traversable and no observed symlink. The Architect accepted this local evidence in conjunction with source and independent synthetic findings; the restricted record itself was not available to the Architect. The earlier attempt's literal input-root argv was NOT_ESTABLISHED. This is a reported local investigation, not a claim of independent Architect access or rerun.
- Accepted minimum recovery decision: independently bind existing prepared-input root separately from the unused output root, use the same effective arguments with the existing production preview mechanism, and reject a regenerated-preview digest mismatch. Preserve the no-follow validator. No product-code correction was needed for the confirmed launch binding issue. The operational correction and any next real-source result must be independently qualified; this policy does not claim they have already succeeded.

**Transferable rule:** distinguish identity/record verification, operational validation, and actual product acceptance. Do not rearchitect a functioning model/index pipeline to fix a mistaken CLI argument. Do not weaken safety to make a bad argument pass. Do not require an external model or a new Owner-mediated session to obtain a fresh perspective in future incidents.

## 7. Six-cycle refinement and decision rationale

| Cycle | Decision and improvement |
| --- | --- |
| 1. Evidence and intent | Non-progress and misleading readiness are the target, not replacing Codex indiscriminately. R278 exposed a missing operational predicate despite extensive record checks. |
| 2. Alternatives | Same-context debugging remains cheapest for simple defects but risks fixation when stuck. Replacing the Controller on every incident loses context and writer continuity. External investigations can help but depend on another provider and approval. Select a fresh native read-only investigation root under the existing Controller. |
| 3. Authority and invariants | Hold affected actions; maintain sole writer, immutable source/evidence, native PTS/timebase, resource ceilings, separate real-source permissions and existing repair/launch budgets. No automatic escalation of authority. |
| 4. Decomposition | Independent causal forensics, actual reproduction and contract challenge run concurrently only if separable; preserve one verified return path. Use existing native-thread, lane and Problem mechanisms. |
| 5. Adversarial cases | Identical error strings can mask distinct causes; compare actual effective arguments and positive/negative execution. Pending creation is not a thread; stale results, message timeout, incompatible models, missing records and unsupported nesting must be disclosed without duplication or fabricated success. |
| 6. Convergence | Architect selects the least invasive evidence-supported correction; require actual boundary verification and one durable closeout. Park if still blocked; reconsider architecture at budget exhaustion. No repetitive certification or separate automation subsystem. |

Rejected alternatives remain reconsiderable: use full Controller succession when continuity/ownership is itself the blocker; seek an external authorized independent review when native capabilities cannot answer a genuinely material question; reopen design only when evidence warrants it. Do not adopt a persistent automated scheduler without a separate design and approval.

## 8. Scenario review (normative examples, not claims of executed tests)

| Scenario | Required decision |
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

## 9. Adoption and operational use

After Owner-approved canonical adoption, fresh sessions MUST read the protocol through AGENTS.md and docs/INDEX.md. Existing pinned execution branches should read the adopted canonical policy without rebasing or merging product code merely to obtain the document; record the policy ref and reconcile any conflict with narrower current task authority. The current Architect conversation and current branch/task are mutable bindings, not hard-coded into this durable protocol.

This is a documentation/process rule implemented through live Architect and Controller decisions, not a new product service or a claim that native thread creation is always available. No existing branch or protected ref is modified by adoption except through its separately approved integration route.
