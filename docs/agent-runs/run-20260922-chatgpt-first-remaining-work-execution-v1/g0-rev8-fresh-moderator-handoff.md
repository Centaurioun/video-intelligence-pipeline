# Gate-0 Revision-8 — Fresh Moderator Handoff and Review Portfolio

Date: 2026-09-22

## Purpose

This is the durable handoff from the current long-running ChatGPT coordination session to a fresh
ChatGPT moderator/orchestrator. It is intentionally self-contained enough to bootstrap the next session
without relying on prior chat context.

The next moderator is not the spec author and not an independent reviewer. Its role is to verify
repository state, design the review portfolio, issue bounded worker prompts, independently verify worker
claims against GitHub, adjudicate findings, and drive convergence.

## Verified current repository state

- Repository: `Centaurioun/video-intelligence-pipeline`
- Canonical `main`: `12e3b199591511f46c9e885008ad69237f462fb7`
- Gate-0 controller: `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Revision-8 author branch current head:
  `chatgpt/gate0-evidence-dag-spec-revision8-v1@b45c9d9d388d417574faa81f5a0c48060d27d6ff`
- Frozen Revision-8 independent-review subject commit:
  `e70b46aa3607d8719f06eecb0828f53b066ace0d`
- Frozen Revision-8 spec blob:
  `db7436be7e538fb2d1dc401db900109567c45cd7`
- Final spec-correction commit:
  `04716665ceadd75c802d0833027c60aeb5fd74f0`
- Candidate freeze record commit:
  `b45c9d9d388d417574faa81f5a0c48060d27d6ff`
- Freeze record:
  `docs/agent-runs/run-20260922-gate0-evidence-dag-spec-revision8/candidate-freeze.md`
- Author verification:
  `docs/agent-runs/run-20260922-gate0-evidence-dag-spec-revision8/author-final-verification.md`

Certified predecessor:
- Revision-7 commit: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`
- Revision-7 spec blob: `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`

Successor authority:
- `docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`
- decision id: `GATE0-N4A-BOUNDARY-PRIMITIVE-DESIGN-RULING-2026-09-22`
- approved architecture amendment: `G0-N4A-OPTION-B-D1`

Owner approval provenance:
- `planning/chatgpt-first-remaining-work-v1@aca402721f94672d61e14cda04b4678795ba6a87`
- `docs/agent-runs/run-20260922-chatgpt-first-remaining-work-execution-v1/g0-n4a-option-b-d1-owner-approval.md`

## Current status

Author-side status:
`READY_FOR_INDEPENDENT_REV8_REVIEW`

Author-side checks report:
- Slice-3 semantics PASS
- Tier-1 phase semantics PASS
- verification checks PASS
- whole-spec static consistency PASS
- Six-Cycle PASS
- findings NONE

These are author claims only. Independent certification has not occurred.

No implementation-plan edit occurred during Revision-8 authoring.
Implementation remains unauthorized.
Actual build/sign remains unauthorized.
Live Stage-B remains unauthorized.
Generation-B remains unauthorized.
Runtime policy remains separate.
Gate promotion remains unauthorized.
Canonical-main integration remains unauthorized.

## Why the next step should be multi-ChatGPT

The candidate is now immutable. This is the ideal point for parallel read-only review because:

1. every reviewer can inspect the same exact commit/blob;
2. no reviewer needs write ownership of the specification;
3. authority/safety, semantic/evidence-DAG, mechanical-closure, and privacy/adversarial review are
   genuinely separable falsification domains;
4. independent lanes can run concurrently without merge conflicts;
5. findings can be reconciled afterward by one moderator.

Parallelism must be used for independent work only. Do not manufacture duplicate reviewer work merely
to occupy sessions.

## Recommended two-level operating model

### Level 1 — Fresh Moderator / Orchestrator

Use one fresh ChatGPT as the continuing moderator.

Responsibilities:
- bootstrap from current GitHub authority and this handoff;
- verify mutable state before every current-state claim;
- never accept a worker's PASS/FAIL message without repository verification;
- keep the frozen candidate immutable;
- design and issue worker prompts;
- adjudicate worker findings into one finding register;
- decide whether remediation can remain inside approved B+D1/Revision-8 authority;
- send only architecture-widening questions back to the owner;
- preserve one-writer ownership for any later remediation;
- coordinate targeted re-review;
- prepare the exact frozen candidate for owner approval only after independent closure.

The moderator should not edit the frozen specification.

### Level 2 — Worker ChatGPT sessions

Preferred immediate portfolio: four fresh, isolated, read-only independent reviewers over the same frozen
subject.

#### R8-R1 — Authority / Safety / Provenance

Falsify:
- successor-ruling authority chain;
- owner-approval provenance;
- Revision-7 predecessor preservation;
- non-authorization boundaries;
- implementation vs build/sign vs runtime-policy separation;
- hidden live Stage-B / Generation-B authorization;
- cryptographic-owner-attestation overclaim;
- authority self-reference / stale identity / history rewriting.

#### R8-R2 — Evidence-DAG / Predicates / Tier-1 Semantics

Falsify:
- N4a primitive evidence model;
- S9/S7 evidence rebinding;
- P3a/P3b/P4 unchanged truth conditions;
- row 2/4 capability-vs-event phase split;
- row 19 aggregation semantics;
- row 21 role separation;
- later repository-only re-verification;
- S11 result-as-own-evidence circularity;
- cross-generation mismatch handling.

#### R8-R3 — Mechanical Closure / Schema / Counts / References

Re-derive:
- node/edge/rank/acyclicity;
- exact S9 primitive closed schema;
- table/count echoes;
- P19 reference classes;
- P20 Mode-A / Mode-B closure;
- field-consumer closure;
- V-check coverage;
- cross-reference integrity;
- stale Revision-7 / 28-edge / old-size claims.

#### R8-R4 — Adversarial Privacy / Retention / Falsification

Attempt to falsify:
- producer-selected measurement subject exclusion;
- mutable-path / TOCTOU closure;
- no scratch-as-evidence;
- no complete-app retention;
- no personal certificate identity / local-user-path leakage;
- no raw-discovery retention/fingerprint;
- no new retention selector;
- no Mode-B widening;
- N4a commitments really have retained S1/S2 preimages;
- privacy-minimal S9 expansion.

All four reviewers must remain read-only with respect to the candidate spec.

## Branch policy for reviewers

Each reviewer should use an isolated branch created from the exact frozen subject
`e70b46aa3607d8719f06eecb0828f53b066ace0d`.

Suggested branches:

- `review/gate0-rev8-r1-authority-safety-v1`
- `review/gate0-rev8-r2-evidence-tier1-v1`
- `review/gate0-rev8-r3-mechanical-closure-v1`
- `review/gate0-rev8-r4-privacy-adversarial-v1`

Each lane writes only its own review memo under a unique run directory.
No lane edits the spec, implementation plan, controller state, or canonical main.

The candidate-freeze record itself is forward metadata at author-branch head
`b45c9d9d388d417574faa81f5a0c48060d27d6ff`; the exact review subject remains
`e70b46aa3607d8719f06eecb0828f53b066ace0d` / blob
`db7436be7e538fb2d1dc401db900109567c45cd7`.

## Moderator prompt-generation discipline

The user explicitly prefers longer, useful work packets rather than many tiny prompts, provided they
remain recoverable after timeout.

Before issuing any substantial worker prompt, the moderator should perform two design passes:

### A. Superpowers brainstorming pass

Use brainstorming principles to ask:
- What is the actual decision/review problem?
- What is already frozen authority?
- What alternatives or failure modes matter?
- Which parts are genuinely independent?
- What must not be combined because of ownership or certification separation?
- What would make this task unnecessarily large?
- What is the smallest useful durable output that advances convergence?

Do not use brainstorming as ritual. Use it to shape the work packet.

### B. Six-Cycle iterative-refinement pass

Refine the proposed task packet across:

1. **FACTUAL**
   - Are all SHAs/blobs/paths/current states verified?
   - Are assumptions labelled?

2. **CONSISTENCY**
   - Do task clauses conflict?
   - Are producer/consumer and review surfaces coherent?

3. **CONTRACT**
   - Does the prompt stay inside owner/spec authority?
   - Are implementation/runtime/build/sign/live-provider boundaries explicit?

4. **EXPERIMENTAL VALIDITY**
   - Does the task accidentally upgrade static evidence to runtime evidence?
   - Does portable evidence claim Mac-specific or future-runtime facts?

5. **PROVENANCE / SAFETY**
   - Is the subject immutable and attributable?
   - Are privacy, scratch, network, protected-media and destructive-Git boundaries preserved?

6. **HANDOFF / CONVERGENCE**
   - Is the terminal contract sufficient for moderator verification?
   - Are durable files/commits/checkpoints required?
   - Can the task resume cleanly after timeout?

A substantial prompt should be issued only after this refinement.

## Preferred task size / timeout policy

Default to **medium-long bounded goals**, not micro-slices.

A good worker goal may contain 2–5 tightly coupled internal milestones if:
- one role owns all of them;
- the authority surface is stable;
- intermediate commits/checkpoints are required;
- a timeout can resume from the last durable commit;
- independent certification is not mixed with authoring.

For long tasks, require internal checkpoint commits after meaningful milestones.
A timeout is not a failure if durable state exists. Continue the same worker chat from the latest verified
checkpoint when practical.

Do not combine:
- authoring + independent certification;
- architecture decision + implementation;
- plan approval + implementation authorization;
- build/sign authorization + implementation authorization;
- parallel modifying writers on the same canonical artifact.

## Review convergence

After all independent reviewer lanes finish:

1. moderator independently verifies every branch head and memo;
2. create one consolidated finding register;
3. deduplicate multiple reports of the same root cause;
4. classify each finding:
   - CLOSED_BY_REVIEW
   - MATERIAL_BLOCKER
   - NONBLOCKING
   - FALSE_POSITIVE
   - NEEDS_ARCHITECTURE_DECISION
5. do not let author/self-review mark an independent finding CLOSED;
6. if material blockers exist:
   - use exactly one spec-remediation writer branch;
   - preserve the frozen failed candidate;
   - produce a new candidate commit/blob;
   - run targeted re-review for affected findings;
7. if all material findings close:
   - run final coordinator Six-Cycle synthesis;
   - prepare exact candidate SHA/blob for explicit owner approval.

Only after owner approval of an independently reviewed Revision-8 candidate may the implementation-plan
revision begin.

Implementation itself remains a separate future authorization.

## Expected next moderator action

On bootstrap:
1. verify this handoff against GitHub;
2. verify the frozen subject still resolves exactly;
3. brainstorm the independent-review portfolio;
4. Six-Cycle refine the reviewer task packets;
5. issue the four reviewer prompts, ideally in one moderator response so the user can launch them in
   parallel;
6. wait for reviewer results and independently verify them.

Do not ask the user to repeat project history already present here unless repository verification exposes a
real ambiguity.
