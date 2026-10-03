# Gate-0 Revision-16 Pre-Review Mechanical Correction — Author Final Verification

**Role:** `G0_REV16_PRE_REVIEW_MECHANICAL_CORRECTION_AUTHOR`  
**Branch:** `chatgpt/gate0-rev16-pre-review-mechanical-correction-v1`  
**Base:** `55b3375c841820f0b5f88d35f7c9a184d1cd7635`  
**Revision:** `REVISION 16 — REV15 PRE-REVIEW MECHANICAL-CORRECTION SUCCESSOR`  
**Status:** `READY_FOR_INDEPENDENT_REV16_REVIEW`  
**Certification boundary:** author-side mechanical verification only. This memo is not independent certification and does not authorize implementation, implementation-plan modification/execution, profile-freeze measurement, host/runtime scanning, build/sign, Generation B, live Stage B, provider/model activity, protected-media use, runtime-policy approval or Gate promotion.

The eventual commit containing this memo, the corrected specification and the new Revision-16 ruling is the proposed independent-review subject. Its commit SHA is deliberately not self-embedded here; the one later metadata-only freeze record binds that SHA and the final blob identities.

## 1. Checkpoints

| Checkpoint | Commit / state | Verified purpose |
|---|---|---|
| A | `a3a2910cee1c4d732f7e54973d85a77bcb91d054` | branch created from the exact Revision-15 review subject; binding pre-review blocker consumed; new Revision-16 ruling skeleton created |
| B | `a0a11c1d5ece23ddb250fee594c1f5b1871a864b` | corrected successor spec blob `3f5afcee6fd001d692367cf75c4949efabf6af3a` plus final new ruling blob `b0a749b03cda474783d820fcfa26261378728fbd` |
| C | fresh verification over Checkpoint-B finished spec/ruling | full recount, V-14 closure, 43↔43 set bijection, ruling projection, frozen-plan blob, canonical-main and Gate-0-controller non-mutation |

Base-to-Checkpoint-B comparison is two commits ahead / zero behind with merge base exactly
`55b3375c841820f0b5f88d35f7c9a184d1cd7635`. Before this memo is added, exactly two tracked paths differ:
the recovery Evidence-DAG specification and the new Revision-16 correction ruling.

## 2. Binding finding and forward-only correction

The independently verified blocker is:

- finding: `PR15-F01-ADVERSARIAL-ROW-COUNT-SELF-INCONSISTENCY`;
- commit: `9bda1d56d37f6596e6744dc85b50fdb17194e43a`;
- blob: `0678e5b3ca3bdf8203e187eafb0acf6fdac08be0`;
- class: `MATERIAL_PRE_REVIEW_MECHANICAL_BLOCKER`.

Revision 15 declared an adversarial-matrix echo of 243, while the frozen table contained 249 actual data
rows. Revision 16 changes the echo only after a fresh derivation from the finished successor. No legitimate
adversarial row was deleted, rewritten or excluded to recover the stale value.

The complete adversarial pipe-row content in Revision 16 is byte-identical to Revision 15. The numeric
load-command policy table and accepted-command structure table are also byte-identical to Revision 15.

## 3. Exact adversarial counter boundaries and falsifiers

The counter does not contain a hard-coded row total. Its selection rule is:

1. locate heading `### 14.2.1 Revision-16 Tier-1 adversarial matrix (...)`;
2. bound the scan at the following `### 14.3` heading;
3. within that bounded section, select every Markdown line beginning with `|`;
4. require the first selected row to be the exact table header;
5. require the second selected row to be the exact alignment/separator row;
6. exclude those two rows and count every remaining selected pipe row as data;
7. compare the freshly derived count with the §3.3 echo.

Exact finished-successor boundaries:

| Boundary | Line |
|---|---:|
| adversarial heading | 2016 |
| Markdown header | 2023 |
| Markdown separator | 2024 |
| first data row | 2025 |
| last data row | 2274 |
| next section heading (`§14.3`) | 2286 |

The selected pipe rows form two segments, `2023–2181` and `2183–2274`, separated by one blank line at
2182. Therefore the algorithm does **not** stop at the first blank line. It selects 251 pipe rows total,
excludes exactly one header and one separator, and derives **249 data rows**.

Count-specific falsifiers were explicitly checked:

- repeated category names do not terminate or de-duplicate rows; for example
  `Load-command structural grammar` contributes 51 real adversarial rows;
- the post-gap/appended segment is included and contains
  `Generation-bound venv`, `Exhaustive enumeration`, `Symlink / scope`,
  `S4 exact key set`, `FAT structural grammar`, and
  `Load-command structural grammar`;
- prose after the final table row is excluded: non-pipe prose at lines
  2276, 2277, 2278, 2280, 2281, 2282, 2283 and 2284 contributes zero rows;
- the counter's row-selection logic never tests for 249; 249 is the result that is subsequently compared
  with the specification echo.

## 4. Fresh mechanical recount

All values below were freshly derived from the finished Revision-16 specification:

| Quantity | Derived |
|---|---:|
| node count | 12 |
| conditional-node count | 0 |
| stage count | 9 |
| sub-stage count | 5 |
| rank-group count | 10 |
| dependency-edge count | 28 |
| equal-rank non-edge count | 3 |
| predicate count | 29 |
| distinct failure-code count | 29 |
| verification-check count | 21 |
| Tier-1 gate-row count | 21 |
| Tier-1 adversarial data-row count | **249** |
| load-bearing table count | 13 |
| P19 reference-class count | 4 |
| P20 retention-mode count | 2 |
| Mode-B key count | 2 |
| numeric load-command policy row count | 54 |
| accepted numeric load-command count | 43 |
| accepted-command structural-validator row count | 43 |

The three mechanically derived equal-rank pairs exactly equal the three `TABLE-NONEDGES` pairs.

## 5. Load-command and V-14 closure

Fresh set derivation produced:

- unique numeric policy values: 54;
- accepted numeric values (`DEPENDENCY_EDGE` + `SUPPORTED_NONEDGE`): 43;
- unique accepted values: 43;
- structural-validator rows: 43;
- unique structural values: 43;
- accepted values without structural row: empty set;
- structural values without accepted policy value: empty set.

Therefore:

`set(accepted numeric policy values) == set(structural-validator numeric values)`.

Adversarial fixture closure was independently re-derived:

- one known-value numeric-policy fixture for each of the 54 numeric policy rows;
- exactly three additional default-reject/parser-knowledge cases;
- policy values without a known-value fixture: empty set;
- known-value fixtures without a policy value: empty set;
- exactly 43 accepted-command structural fixture-family rows;
- accepted values without a structural fixture family: empty set;
- structural fixture-family values without an accepted value: empty set.

Revision-15 V-14 closure is therefore mechanically true in the corrected successor:

- derived Tier-1 gate rows = §3.3 Tier-1 gate echo = 21;
- derived adversarial data rows = §3.3 adversarial-row echo = 249;
- numeric policy fixture closure = true;
- accepted-policy ↔ structure-row ↔ structural-fixture closure = true.

## 6. Successor ruling projection

New ruling:

`docs/gates/gate0/rulings/2026-09-23-rev15-pre-review-mechanical-correction-design-ruling.md`

blob:

`b0a749b03cda474783d820fcfa26261378728fbd`.

The formal field table and canonical JSON projection were reparsed independently from the finished ruling.
They contain the same **76** unique fields with exact typed-value equality. The ruling pins corrected
governed-spec blob `3f5afcee6fd001d692367cf75c4949efabf6af3a`, preserves root
`supersedes = GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`, names the Revision-15 ruling as
its immediate predecessor successor-record, and preserves the Option-A/A2R/M1R owner-decision tuples.

Every authorization/attestation boolean that is required to remain negative is still false.

## 7. Evidence state and frozen lower-authority plan

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`.

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

No profile-freeze measurement was executed. No new measured native-closure digest or member count was
created.

The frozen recovery implementation plan remains byte-identical at blob:

`827ad4e19f56812562dc93376a36f33204800a8d`.

No implementation plan, implementation source, tests or schemas were modified.

## 8. Repository non-mutation boundary

Fresh reads during Checkpoint C resolved:

- canonical `main`: `12e3b199591511f46c9e885008ad69237f462fb7`;
- `controller/gate0/portfolio-v1`: `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

Neither ref was written by this authoring run. Final closeout rechecks them after the proposed review-subject
commit is created.

No `otool`, `/usr/bin/file`, host dependency/runtime scan, Homebrew query, pip operation, venv
provisioning, dependency installation/download, build/sign, Generation B, live Stage B, provider/model
activity or protected/archive-media operation was performed.

## 9. Author disposition

The mechanical correction is author-verified and ready to be frozen for a separate independent Revision-16
review. This statement is not independent certification of the preserved Revision-15 substantive closure
surfaces.
