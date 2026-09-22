# Gate-0 Revision-15 — Pre-Review Mechanical Intake Blocker

Date: 2026-09-23

## 1. Candidate under intake

Proposed Revision-15 review subject:

- commit: `55b3375c841820f0b5f88d35f7c9a184d1cd7635`
- spec blob: `78dbd0d5bd72a3bd1430c7fc52dec289b12dfe8f`
- revision identity: `REVISION 15 — RR14 SPECIFICATION-CLOSURE SUCCESSOR`

Successor ruling:

- path: `docs/gates/gate0/rulings/2026-09-22-rr14-specification-closure-remediation-design-ruling.md`
- blob: `a4f6eec5e315a7b377dd2f76edd6127e03a3a57b`

Author verification:

- path: `docs/agent-runs/run-20260922-gate0-rev15-remediation-v1/author-final-verification.md`
- blob: `df403311263cfa5719124f480f6346930b486cf7`

Later freeze record:

- commit: `f01feb7335a79ed3814e8f210f658f19f1bdf50d`
- path: `docs/agent-runs/run-20260922-gate0-rev15-remediation-v1/candidate-freeze-record.md`
- blob: `5910d96166578f049d94aa6b46b3bd36454b5e26`

The freeze commit is one metadata-only commit after the proposed review subject.

## 2. Structural intake verification

The author branch resolves exactly to the freeze-record commit.

The proposed review subject is four commits ahead / zero behind Revision-14 subject
`0d7e093d3651ed6d8ea1ac241291c5e964792d35`, with exact merge base equal to that Revision-14 subject.

Changed tracked paths through the proposed review subject are exactly:

- `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
- `docs/gates/gate0/rulings/2026-09-22-rr14-specification-closure-remediation-design-ruling.md`
- `docs/agent-runs/run-20260922-gate0-rev15-remediation-v1/author-final-verification.md`

The subject-to-freeze delta adds only the freeze-record path.

Frozen implementation plan remains:

`827ad4e19f56812562dc93376a36f33204800a8d`.

Canonical main and Gate-0 controller remained unchanged at intake.

## 3. Verified positive mechanical facts

Independent parsing of the frozen specification established:

- `TABLE-MACHO-LOAD-COMMAND-POLICY`: 54 data rows;
- accepted numeric commands:
  - `DEPENDENCY_EDGE` + `SUPPORTED_NONEDGE` = 43;
- unique accepted numeric values = 43;
- `TABLE-MACHO-LOAD-COMMAND-STRUCTURE-V1`: 43 data rows;
- unique structure numeric values = 43;
- accepted-policy values missing a structural row = 0;
- structural rows without an accepted policy value = 0.

Therefore the author's claimed 43↔43 accepted-command/structural-validator set bijection is supported by intake evidence.

The candidate also visibly contains the requested Revision-15 forward repairs for generation-bound venv identity, exhaustive bounded traversal, cross-root symlink scope, exact closed S4 keys, mathematical-integer FAT validation and the project-owned accepted-command structure table. These surfaces have NOT yet been independently certified.

## 4. Material pre-review blocker — adversarial row-count self-inconsistency

The proposed specification declares in §3.3:

`Tier-1 adversarial-matrix data rows = 243`.

The author-final-verification memo repeats:

`Tier-1 adversarial data-row count = 243`.

However, direct mechanical parsing of the frozen Markdown table under:

`### 14.2.1 Revision-15 Tier-1 adversarial matrix (TABLE-TIER1-ADVERSARIAL-MATRIX)`

finds:

- 251 pipe-table rows total;
- 1 header row;
- 1 separator row;
- **249 actual data rows**;
- zero blank/suspicious pseudo-data rows in that table block.

Therefore:

`DERIVED_TIER1_ADVERSARIAL_ROW_COUNT = 249`.

Revision-15's own V-14 requires the mechanically counted data-row total to equal the §3.3 echo.

Thus the frozen candidate falsifies its own machine-readable/document-check closure:

`243 != 249`.

This is not equivalent to the historical RR13 author-memo-only bookkeeping discrepancy. Here the frozen specification itself contains the incorrect normative/self-check echo.

## 5. Adjudication

Finding id:

`PR15-F01-ADVERSARIAL-ROW-COUNT-SELF-INCONSISTENCY`

Class:

`MATERIAL_PRE_REVIEW_MECHANICAL_BLOCKER`

Architecture decision required:

`NO`

C² amendment required:

`NO`

Required repair authority:

existing Revision-15 specification-remediation authority is sufficient.

No independent RR15 certification lanes should be launched against the known-self-inconsistent subject; doing so would duplicate work on a candidate already mechanically falsified at intake.

## 6. Forward-only correction requirement

Do not rewrite the frozen Revision-15 subject, ruling, author memo or freeze record.

Produce one forward-only corrected successor from exact subject
`55b3375c841820f0b5f88d35f7c9a184d1cd7635`.

Because the governed spec blob changes, the corrected candidate requires a new successor ruling that pins the corrected governed-spec identity.

The correction must:

1. derive the adversarial matrix count mechanically from the finished corrected spec;
2. reconcile §3.3, V-14, the author-final-verification memo and terminal handoff to the same actual count;
3. not delete/rewrite legitimate adversarial rows merely to recover the old 243 count;
4. rederive every other mechanical count after correction;
5. preserve the verified 54-policy / 43-accepted / 43-structure set bijection unless a genuine separately discovered defect requires a declared repair;
6. preserve all existing non-authorization boundaries;
7. leave the implementation plan and implementation code untouched.

## 7. Current disposition

```
REV15_INDEPENDENT_REVIEW_LAUNCHED = NO
REV15_PRE_REVIEW_INTAKE            = BLOCKED
PR15_F01                            = VALID
DERIVED_ADVERSARIAL_DATA_ROWS       = 249
SPEC_ECHO_ADVERSARIAL_DATA_ROWS     = 243
AUTHOR_MEMO_ADVERSARIAL_DATA_ROWS   = 243
NUMERIC_POLICY_ROWS                 = 54
ACCEPTED_NUMERIC_COMMANDS           = 43
STRUCTURE_ROWS                      = 43
ACCEPTED_STRUCTURE_SET_BIJECTION    = CLOSED_AT_INTAKE
NEW_ARCHITECTURE_DECISION_REQUIRED  = NO
C2_AMENDMENT_REQUIRED               = NO
NEXT_ACTION                         = ONE_EXCLUSIVE_FORWARD_CORRECTION_AUTHOR
IMPLEMENTATION_AUTHORIZED           = NO
PROFILE_FREEZE_MEASUREMENT_AUTHORIZED = NO
GENERATION_B_AUTHORIZED             = NO
LIVE_STAGE_B_AUTHORIZED             = NO
```
