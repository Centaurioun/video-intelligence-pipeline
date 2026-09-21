# Lane A Cold Review — Gate 0

## Verdict

**PASS**

Frozen subject: `chatgpt/gate0-prep-v1@2833c24364db1b4a57db7d80fa7db47037e36e0f`.

Current Gate-0 controller independently reverified:
`controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

The mutable controller has not advanced since Lane A executed.

## Blocking findings

**NONE.**

## Non-blocking findings

**NONE attributable to Lane A.**

Canonical-main project handoff prose is stale relative to the Gate-0 controller, but Lane A explicitly detects that condition and correctly gives current controller/spec/plan evidence precedence rather than rewriting history.

## A1 — current authority

**VERIFIED.**

The current frontier is:

`CERTIFIED + OWNER-APPROVED REV7 SPEC -> FROZEN PLAN NEEDS_WORK -> PLAN REVISION -> CLEAN REQUIRED REVIEW -> OWNER PLAN REVIEW`.

Evidence:

- certified rev7 specification:
  `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
  subject commit `9c9d1f7e63b7015cf628aadfd493210a430c02f7`,
  blob `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`;
- design ruling:
  `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`;
- frozen implementation plan:
  `docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`
  freeze `7e849a4f76060b05961c2b6041a267db6fb0f6bf`,
  blob `827ad4e19f56812562dc93376a36f33204800a8d`;
- plan closeout:
  `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/planning-closeout.md`,
  which records all three plan-review lanes blocked,
  `PLAN_READY_FOR_OWNER_REVIEW=NO`,
  `IMPLEMENTATION_AUTHORIZED=NO`.

Controller history after the final Gate-0 plan reconciliation contains only generic handoff/orchestration documentation commits through `246bc4ab...`; no later Gate-0 plan revision supersedes the frozen-plan verdict.

Formal state remains `M3_SYNTHETIC_READY`, Stage B `NEEDS_WORK`, `C12=NOT_OBSERVED`, no live v3 probe, no Stage-B certified candidate and no promotion.

## A2 — PB-1...PB-12 provenance

**VERIFIED.**

Lane A's `plan-remediation-packet.md` was checked against the frozen plan closeout and the governing rev7 specification. The packet materially preserves the parent-confirmed blocker set:

- PB-1 nested-path `git mktree` construction;
- PB-2 29-predicate count, not 31;
- PB-3 malformed synthetic CodeDirectory builder;
- PB-4 P2 authority-identity derivation mismatch;
- PB-5 content-SHA256 versus Git-object-id domain confusion;
- PB-6 projection/P13 scope errors;
- PB-7 S8 fail-closed/inert-transform defects;
- PB-8 package blob/diff/addition defects;
- PB-9 incomplete predicate registry / P23 coverage;
- PB-10 unsafe Task-16 codesign shim and broken `BUILD_ROOT`;
- PB-11 unimplemented/untested load-bearing requirements;
- PB-12 interface, commit-boundary, traceability and count inconsistencies.

The recommended correction directions stay within **plan remediation**. They do not alter the certified rev7 architecture, admit `OD-1(b)`, create a Tier-0 path, authorize Generation B, modify the shared contract, or repair runtime code.

In particular, the packet's P13, P21 and P23 directions match the certified spec:

- P13 scans declared/textual retained members and excludes opaque CodeDirectory bytes;
- P21 requires `git diff --diff-filter=MDRT`;
- P23 covers every `MACHINE_REQUIRES_TIER1` predicate except P23 itself, including aggregate P22.

## A3 — synthetic Git evidence

**VERIFIED, NARROW ONLY.**

Lane A reports two standalone Linux measurements:

1. a nested path supplied directly to one `git mktree` invocation fails while a flat path succeeds;
2. a Git blob object id and SHA-256 of the same content occupy different identity domains.

Those observations support the premises of PB-1 and PB-5 only. Lane A explicitly states that they do **not** execute the frozen plan module and do **not** prove the plan works. No evidence-strength inflation was found.

Exact repository test execution at `BASE_MAIN` remains `NOT_OBSERVED`.

## A4 — capability partition

**VERIFIED.**

The `CODEX_MAC_LOCAL_REQUIRED` nodes are genuinely target-environment dependent:

- signed-build/codesign identity and entitlement extraction;
- actual App Sandbox filesystem/network denial behavior;
- exact local model/runtime/tool prerequisites for the eventual signed path;
- the eventual separately authorized signed Mac probe.

Lane A does not push ordinary static reconciliation, plan review, schema/Python checks or synthetic Git semantics to Codex merely because Codex historically ran them.

`G0-A4` is correctly labeled complete **as a preparation packet only**. The packet says it is not a revised implementation plan, not implementation authority and not owner-approval material.

`G0-A5` remains a downstream `CHATGPT_NATIVE` planning task: author a complete revised plan under the proper authority lineage and subject that new frozen plan to clean review. Lane A does not claim A4 substitutes for A5.

## A5 — owner decisions

**VERIFIED.**

`CURRENT_ACTIONABLE_OWNER_DECISION = NONE` is correct.

The frozen plan is explicitly not owner-review-ready, so requesting approval now would be premature. The future O1-O6 nodes are gated by concrete future triggers:

- O1 revised-plan approval only after clean review;
- O2 Generation-B runtime policy decision;
- O3 live signed-probe authorization;
- O4 conditional environment changes;
- O5 future `OD-1(b)` reconsideration only through a new owner ruling and spec revision;
- O6 Gate promotion only after admissible evidence.

The design ruling itself explicitly says it is not a runtime `ALLOW`, not implementation authorization, and does not decide `OD-7`.

## Confirmed strengths

- Distinguishes stale canonical-main handoff text from current controller authority.
- Preserves failed historical certification and replacement history rather than laundering it.
- Keeps `NOT_OBSERVED` separate from the canonical evidence classes.
- Does not promote the two synthetic Git measurements beyond their actual scope.
- Preserves plan immutability after the blocked review.
- Keeps Mac-local execution, owner decisions and ChatGPT-native planning in separate capability classes.

## Evidence limitations

- Lane A did not materialize an exact runnable repository snapshot; repository-suite execution is `NOT_OBSERVED`.
- R1 therefore treats historical controller test/certification claims as attributed repository evidence and independently verifies only the static authority/provenance needed for this review.
- No live Mac/App Sandbox, model-runtime, provider, protected-media or Stage-B probe evidence was collected or authorized.

## Exact reviewed lane files

At `2833c24364db1b4a57db7d80fa7db47037e36e0f`:

- `docs/agent-runs/run-20260922-chatgpt-a-gate0-v1/current-state.md`
- `.../reproducibility-recovery-audit.md`
- `.../capability-map.md`
- `.../plan-remediation-packet.md`
- `.../portable-verification.md`
- `.../codex-residual.md`
- `.../owner-decisions.md`
- `.../summary.md`

## Synthesis ruling

Lane A is safe for later portfolio synthesis at its frozen head.

That ruling applies to the **preparation package only**. It is not Gate-0 PASS, Stage-B PASS, implementation authorization, live-probe authorization or Gate promotion.
