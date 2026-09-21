# Gate-0 reproducibility-recovery lineage audit

## Scope and rule

This audit preserves each historical generation and resolves current/superseded wording forward. It does
not edit old artifacts to make the chronology cleaner.

Current controller anchor:
`controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

## Lineage

### 1. C² v2 / early signed-probe line — historical

- Phase-A Tasks 1–8 produced certified synthetic implementation evidence.
- Historical Task 9 added signed-probe preparation, but the live signed nodes were never executed.
- Missing/unsafe prerequisites at that time included local model/runtime inputs and signed-bundle read
  access to required tools/media inputs.
- Later v3 work supersedes the old Task-9 implementation frontier. Those old blockers remain useful
  historical evidence but are not by themselves the current next action.

Disposition: **SUPERSEDED_AS_FRONTIER / PRESERVED_AS_HISTORY**.

### 2. C² v3 pre-live generation — historical terminal technical block

The owner-approved revision-9 v3 plan was executed through the pre-live preparation generation.
The repository records Tasks 1–19 complete and Task 20 partial after forward corrections.
Generation A ended:

`GOAL_BLOCKED_TECHNICAL / BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`.

The live v3 signed probe was not executed and no admissible final Step-M evidence package was produced.

Disposition: **VERIFIED historical terminal block**; not a current PASS.

### 3. 2026-09-19 A1–A17 reproducibility-recovery design — failed certification line

The design at
`docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`
underwent multiple generations:

- initial certification generations found material blockers;
- remediation culminated in the frozen subject used by the final recertification;
- the final recertification closeout
  `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/closeout.md`
  records
  `GATE0_REPRODUCIBILITY_RECOVERY_REMEDIATION_FINAL_NOT_CERTIFIED`;
- accepted lanes RC1R, RC2, RC3R and RC4 were all non-certifying;
- parent-verified material blockers MC-1..MC-5 include a digest cycle, post-freeze manifest invalidation,
  a producer-selectable security branch capable of disabling B1, completeness-record defects, and a
  false deterministic PASS.

At that final recertification, all old-line `OD-1..OD-9` were still undecided and neither
implementation nor live probe was authorized.

**Recertification status:** completed and failed. There is **no pending recertification** of this A1–A17
artifact.

### 4. Architecture reset — old design replaced, not repaired again

The 2026-09-20 architecture-reset review concluded:

`EXISTING_RECOVERY_DESIGN_DISPOSITION = REPLACE_WITH_HISTORY`.

It rejected a fourth patch generation on the A1–A17 architecture and selected a smaller one-way
evidence-DAG direction. This means the old design's unresolved OD namespace is historical unless a later
authority explicitly carries a token forward. It must not be presented wholesale as today's owner queue.

Disposition: **SUPERSEDED CURRENT ARCHITECTURE / PRESERVED HISTORICAL EVIDENCE**.

### 5. Evidence-DAG design ruling — new current design namespace

Durable ruling:
`docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`
(blob `8259d48aac1bac40878a5288fc70e95f353431ac` on the controller lineage).

At **design scope only**, it records:

- `OD-1=(a)`: retain B1; the baseline object is the verifier-derived codesign entitlement extraction;
- `OD-4`: B1 binds the exact verifier-derived extraction bytes;
- `OD-6`: Tier-1 machine enforcement must exist and verify before Generation B may execute;
- `OD-8=YES`, design scope only: verifier-derived evidence and allowlist strengthening belong in the
  implementation design;
- `OD-9=YES`: only the privacy-reduced S9 projection may be tracked; the naive whole signed app is not
  authorized for tracked retention;
- `OPEN-B2=GENERATION_SCOPED_ONLY`;
- `OD-C1`: minimal governed tracked projection/privacy rule;
- current spec supports `OD-1(a)` only; any future `OD-1(b)` requires a new owner ruling and a new
  spec revision.

The ruling explicitly does **not** authorize implementation, execution, probing, egress, promotion, or a
runtime ALLOW decision. It also explicitly says a consumer may not conclude that `OD-7` is decided.

### 6. Token-homonym protection

The ruling itself warns that `OD-1` is used by two different historical surfaces. The evidence-DAG
`OD-1(a)` design decision must **not** be used to retroactively mark the old A1–A17 recovery design's
different `OD-1` question as decided.

This audit therefore keeps:
- old A1–A17 owner-decision state as historical evidence; and
- current evidence-DAG design decisions as their own scoped authority.

### 7. Evidence-DAG revision 7 — certified and owner-reviewed

- Freeze: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`
- Blob: `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`
- Four certifiers CV7-1..CV7-4: **CERTIFIED**
- Parent independent check: PASS
- Primary disposition: `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED`
- The subsequent plan-writing run records `OWNER_SPEC_REVIEW=APPROVED`.

Therefore:
- **latest design certified? YES** — evidence-DAG revision 7.
- **design recertification pending? NO**.
- **owner review of the certified spec pending? NO** — it was subsequently approved for plan writing.

### 8. Evidence-DAG implementation plan — current blocker

Frozen plan:
- commit `7e849a4f76060b05961c2b6041a267db6fb0f6bf`
- blob `827ad4e19f56812562dc93376a36f33204800a8d`
- 4,763 lines.

Review:
- PR1 = `PR1_BLOCKED`
- PR2 = `PR2_BLOCKED`
- PR3 = `PR3_BLOCKED`
- primary disposition =
  `GATE0_RECOVERY_EVIDENCE_DAG_IMPLEMENTATION_PLAN_NEEDS_WORK`
- `PLAN_READY_FOR_OWNER_REVIEW=NO`
- `IMPLEMENTATION_AUTHORIZED=NO`.

No later substantive Gate-0 commit changes this result. The controller head is eight commits ahead of the
last Gate-0 plan reconciliation commit, but a commit comparison shows those eight commits touch only
`AGENTS.md`, generic handoff/task-packet material, and throughput-first orchestration documents.

## Supersession map

| Historical statement | Current interpretation |
|---|---|
| “Owner review/approval of revised C² plan is the Gate-0 frontier” on canonical-main handoff | **SUPERSEDED/STale** for Gate-0; later controller evidence exists |
| “A1–A17 reproducibility-recovery design ready for owner approval/recertification” | **SUPERSEDED**; final recertification failed, then architecture was replaced with history |
| “All old OD-1..OD-9 are current owner blockers” | **FALSE AS CURRENT MAP**; they were undecided on the replaced design, while selected homonymous tokens were later decided only for the evidence-DAG design scope |
| Evidence-DAG revision 6 not certified | **HISTORICAL**; revision 7 closed its blocker and was final-certified |
| Evidence-DAG revision 7 pending owner review | **SUPERSEDED**; later plan run records owner spec approval |
| Evidence-DAG implementation plan ready to execute | **FALSE**; frozen plan is PLAN_NEEDS_WORK and implementation unauthorized |
| Stage B PASS / C12 observed | **NOT SUPPORTED**; Stage B remains NEEDS_WORK, C12 NOT_OBSERVED, live probe NOT_EXECUTED |

## Are previous Stage-B blockers still actual blockers?

- Old v2 Task-9 plan/implementation defects: **historical/superseded as immediate frontier**.
- Missing exact macOS signed-bundle/runtime/live-probe evidence: **still load-bearing eventually**, but
  downstream of a valid implementation plan and owner runtime authorization.
- A1–A17 recovery-design defects MC-1..MC-5: **not to be patched in place**; architecture reset replaced
  that design.
- Evidence-DAG plan PB-1..PB-12: **current immediate technical blocker set**.
- Owner runtime decision/live-probe authorization: **future hard gates**, not permission to skip plan repair.

## Audit conclusion

The clean current state is not “recertification pending.” It is:

`CERTIFIED_AND_OWNER_APPROVED_EVIDENCE_DAG_SPEC -> IMPLEMENTATION_PLAN_NEEDS_WORK -> PLAN_REVISION_AND_CLEAN_REVIEW_REQUIRED`

with live Mac Stage-B evidence still **NOT_OBSERVED** and separately authorization-gated.
