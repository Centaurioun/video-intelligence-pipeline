# Gate-0 Revision-16 Independent Review — RR16-1 Authority / C² / Mechanical Evidence

**Lane:** `RR16-1`  
**Role:** `AUTHORITY_C2_MECHANICAL_EVIDENCE`  
**Review mode:** independent, review-only; no remediation  
**Review subject:** `948f726f144dc591eb7629ff417a199870b3bcbf`  
**Review subject spec blob:** `3f5afcee6fd001d692367cf75c4949efabf6af3a`  
**Owned branch:** `review/gate0-rev16-r1-authority-c2-v1`  
**Base condition:** branch created from the exact review subject before this memo was written

## 1. Disposition

`LANE_VERDICT = PASS`.

I found no `MATERIAL_BLOCKER`, no `NONBLOCKING` finding requiring a review finding id, and no `NEEDS_ARCHITECTURE_DECISION` finding in the assigned RR16-1 scope.

This result is based on fresh resolution and fresh mechanical derivation from the frozen Revision-16 subject. Author and moderator counts were not used as count authority.

## 2. Frozen identities independently resolved

At `948f726f144dc591eb7629ff417a199870b3bcbf`:

- governed spec path: `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
- governed spec blob: `3f5afcee6fd001d692367cf75c4949efabf6af3a`
- Revision-16 ruling path: `docs/gates/gate0/rulings/2026-09-23-rev15-pre-review-mechanical-correction-design-ruling.md`
- Revision-16 ruling blob: `b0a749b03cda474783d820fcfa26261378728fbd`
- governing C² rev-6 blob: `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`
- frozen recovery plan blob: `827ad4e19f56812562dc93376a36f33204800a8d`

The later freeze commit `ff74daa9902553a569e93fc6b4274876ce5a823f` has the review subject as its parent. It was treated only as later metadata and not as the review subject.

The moderator intake independently resolves at its supplied immutable tuple:

- commit `76ddb187e1822d43d2777e4cca15bb6612641d89`
- path `docs/agent-runs/run-20260923-gate0-rev16-independent-review-v1/moderator-intake.md`
- blob `eb393a525f4649af63e9d45dc2206c6328324ef3`

The Revision-15 pre-review blocker independently resolves at:

- commit `9bda1d56d37f6596e6744dc85b50fdb17194e43a`
- path `docs/agent-runs/run-20260922-gate0-rev15-independent-review-v1/pre-review-mechanical-intake-blocker.md`
- blob `0678e5b3ca3bdf8203e187eafb0acf6fdac08be0`
- finding `PR15-F01-ADVERSARIAL-ROW-COUNT-SELF-INCONSISTENCY`

## 3. Formal successor authority and canonical projection

The root design ruling's forward-only supersession protocol requires a later durable design-authority record to name `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` in `supersedes`, carry authority at least equal to that record, and be repository-resolvable at a tracked path.

Revision 16 satisfies that protocol:

- `record_class = DESIGN_AUTHORITY_RECORD`
- `authority = EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY`
- `supersedes = GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`
- `supersession_scope = REVISION_16_REV15_PRE_REVIEW_MECHANICAL_COUNT_SELF_CONSISTENCY_AND_DIRECTLY_DEPENDENT_PROVISIONS_ONLY`
- the immediate predecessor is separately identified as Revision 15, rather than being substituted for the root `supersedes` field
- the governed spec blob is the exact frozen Revision-16 blob

I independently parsed the ruling's normative field table and labelled canonical JSON projection.

Result:

- normative fields: **76**
- JSON fields: **76**
- formal-only fields: **0**
- JSON-only fields: **0**
- typed/value mismatches: **0**

The array field `optional_tool_seed_registry_v1` is an array in both projections; boolean authorization fields are booleans in the JSON and semantically typed booleans in the normative table. No string/boolean or string/array mismatch was found.

All negative authorization fields remain false. No implementation, implementation-plan modification, profile-freeze measurement, venv provisioning, dependency installation/download, build/sign, Generation B, live Stage B, provider/model activity, protected media, Gate promotion, or cryptographic owner attestation is granted.

Therefore:

- `FORMAL_SUPERSESSION_CLOSED = YES`
- `CANONICAL_PROJECTION_CLOSED = YES`

## 4. Owner-decision fidelity

The three owner decisions resolve only at their explicit immutable tuples and their blobs match the ruling/spec references:

### Option A

- commit `164bec97f720683504bc740c6b4a0abccc85def9`
- blob `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`
- token `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`

The owner record selects verifier-owned seed + deterministic Mach-O closure and denies implementation/runtime execution authority.

### A2R

- commit `3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd`
- blob `591c525ce8d517d8d44e2fa9f8803a19167c2102`
- token `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`

The frozen facts in the owner record match Revision 16: CPython 3.14.7 arm64 `python@3.14`, the exact interpreter digest, exact dependency-lock path/digest, FFmpeg 9.0.1 arm64 digest, FFprobe 9.0.1 arm64 digest, and S3/S4 as locator/echo rather than authority.

### M1R

- commit `e7c3bb00fe6133d709506ab441ea1489bc20eaa8`
- blob `ccd39d7f31241514e50156a8a68a4d7765d079d2`
- token `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`

The owner record requires `PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`, keeps Generation B blocked until a future separately authorized measurement and later owner pinning, and does not authorize profile-freeze measurement or execution.

Revision 16 preserves all three tokens and does not select M2/M3, auto-drifting A2, A3/A4, Option B/C, runtime tracing as dependency authority, open-ended host scanning, full runtime-tree attestation, or wheel/RECORD reconstruction.

`OWNER_DECISION_FIDELITY = YES`.

## 5. Candidate-lineage / pinned-object / future-controller separation

The Revision-16 review subject is three commits ahead and zero behind the frozen Revision-15 review subject `55b3375c841820f0b5f88d35f7c9a184d1cd7635`. The intervening commits are the Revision-16 author checkpoints/final review-subject commit. The separately pinned owner/reviewer/moderator objects are not merged into candidate ancestry as authority substitutions.

The spec defines three distinct phases:

1. candidate-lineage objects actually present in the Revision-16 candidate tree;
2. separately pinned immutable owner/review/moderator objects resolved only from immutable commit/path/blob tuples;
3. future integrated-controller authority, available only after independent review, later owner approval and integration.

For future P19(d), `commit_id = base_controller_commit`. Candidate, reviewer, moderator, owner-decision, sibling, mutable worktree, or symbolic latest refs cannot substitute. The spec expressly states that the current pre-integration controller is not claimed to contain the Revision-16 ruling.

No circular future-self bootstrap or mutable branch-name authority was found.

`AUTHORITY_PHASE_SEPARATION_CLOSED = YES`.

## 6. C² compatibility

The governing C² rev-6 blob independently resolves exactly as `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`.

Its bounded re-sign architecture requires preservation of:

- the signing-identity policy;
- bundle-identifier policy;
- designated-requirement form;
- byte-identical rendered entitlement policy from the unchanged renderer;
- no outgoing/incoming network-entitlement widening.

The Revision-16 spec still derives the expected entitlement plist from exact frozen S1 under unchanged renderer semantics, preserves exact S1→S2→signer→payload→S8 binding, retains the bundle identifier for P11, preserves the designated-requirement binding at the signing layer while not retaining its human-readable expression, and does not add network entitlements.

I also compared Revision 15 to Revision 16. No added/deleted Revision-16 line changes the signing-identity policy, bundle-identifier policy, designated-requirement form, renderer behavior, or network-entitlement policy. C²-sensitive changed lines are authority/revision references and the explicit statement that no C² amendment is required.

Fresh determination:

`C2_AMENDMENT_REQUIRED = NO`.

## 7. Fresh mechanical counts

All values below were re-derived from the frozen Revision-16 text:

| Quantity | Derived |
|---|---:|
| Nodes | 12 |
| Conditional nodes | 0 |
| Stages | 9 |
| Sub-stages | 5 |
| Rank groups | 10 |
| Dependency edges | 28 |
| Equal-rank non-edges | 3 |
| Predicates | 29 |
| Failure codes | 29 |
| Verification checks | 21 |
| Tier-1 gate rows | 21 |
| Tier-1 adversarial-matrix data rows | **249** |
| Load-bearing tables | 13 |
| P19 reference classes | 4 |
| P20 retention modes | 2 |
| Mode-B keys | 2 |
| Numeric load-command policy rows | 54 |
| Accepted numeric load commands | 43 |
| Structural-validator rows | 43 |

The ten distinct graph ranks are 0 through 9.

## 8. PR15-F01 repair and V-14 closure

The complete `TABLE-TIER1-ADVERSARIAL-MATRIX` was bounded by:

- section heading: line 2016
- table header: line 2023
- separator: line 2024
- first data row: line 2025
- last data row: line 2274
- following `§14.3` heading: line 2286

Within that bounded section there are **251 pipe rows**. Excluding exactly the header and separator yields **249 data rows**.

The selection continues across the internal blank line and therefore does not stop at repeated/appended categories. The final pipe row is line 2274; prose beginning below it is not counted.

This independently reproduces the corrected §3.3 echo:

`249 == 249`.

### Numeric policy fixtures

Independent set derivation found:

- numeric policy rows: 54
- `Load-command numeric policy` adversarial rows: 57
- known-value fixture rows: 54
- default-reject/parser-knowledge rows: 3
- policy values missing a known-value fixture: empty set
- known-value fixtures without a policy row: empty set
- duplicate known-value fixtures: empty set

### Accepted-policy / structure / structural-fixture closure

Independent set derivation found:

- accepted numeric values: 43
- structural-validator values: 43
- structural fixture-family values: 43
- accepted minus structural: empty set
- structural minus accepted: empty set
- accepted minus structural fixture-family: empty set
- structural fixture-family minus accepted: empty set
- duplicate structural fixture-family values: empty set

Therefore:

`ACCEPTED_STRUCTURE_SET_BIJECTION = CLOSED`.

The Revision-15 `243 != 249` contradiction is not present in Revision 16.

## 9. Graph, predicate, code, gate and historical-branch closure

### Graph

Fresh validation over `TABLE-EDGES` found:

- 28 edges
- rank violations: 0
- self edges: 0
- duplicate ordered pairs: 0
- undeclared-rank edges: 0

The only equal-rank unordered node pairs are:

- S1 / S3 at rank 1
- S1 / S4 at rank 1
- S3 / S4 at rank 1

Those three pairs exactly equal `TABLE-NONEDGES`; there are no missing or extra non-edge declarations.

### Predicate ↔ failure-code

Fresh set validation found:

- predicates: 29
- code rows: 29
- predicate code references missing from `TABLE-CODES`: 0
- orphan code rows: 0
- duplicate predicate-to-code mappings: 0
- duplicate code rows: 0

### Tier-1 coverage and P22/P23

All 29 predicates are `MACHINE_REQUIRES_TIER1` in the frozen design. Every predicate other than P23 is named by at least one Tier-1 gate row. P22 is the aggregate over rows 1–18 and is named by row 19. P23 expressly excludes itself from its coverage domain and is named by the dedicated row 20. No recursive self-coverage obligation exists.

### S5/S6, OD-1(a), B1

S5 and S6 do not appear in `TABLE-NODES` and are only mentioned as historical/not-defined nodes. There is no live OD-1(a) branch/fallback or runtime selector. Historical B1 is preserved only as historical evidence and is expressly prohibited as the universal future Generation-B pass condition.

## 10. P19 / P20

P19 has exactly four classes:

1. `PATH_REFERENCE`
2. `FILE_BLOB_REFERENCE`
3. `COMMIT_OBJECT_REFERENCE`
4. `AUTHORITY_DESIGN_RECORD_REFERENCE`

P20 has exactly two modes:

- Mode A `RETAINED_OBJECT`
- Mode B `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`

No artifact field, runtime field, label, flag or narrative may select a retention mode. The current Revision-16 design-authority record and its P17 digest are ordinary Mode-A evidence. Future P19(d) authority binding uses only the future integrated `base_controller_commit`.

Mode B's exhaustive digest-key set has exactly two members:

- `requirements_blob_sha256`
- `cms_signature_blob_sha256`

No third P19 class, third P20 mode, or runtime retention selector was found.

## 11. Evidence / profile-freeze lifecycle

The current state remains:

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

Revision 16 explicitly states:

- no authoritative native-closure profile digest/member count exists;
- a lock digest does not imply installed-file/native-closure integrity;
- historical Stage-A prose/receipts and an old venv path cannot supply the baseline;
- synthetic Tier-1 fixture profiles are capability-test data only;
- no synthetic profile becomes runtime authority;
- a future local profile-freeze measurement requires separate explicit owner authorization;
- genuine measurement yields `MEASURED` evidence only if actually performed;
- a later narrow owner-approved seed-profile record must separately pin the measured digest/count before it becomes seed authority.

No evidence-strength upgrade was found.

Therefore:

- `NOT_OBSERVED_DISCIPLINE_CLOSED = YES`
- `PROFILE_FREEZE_AUTHORITY_SEPARATE = YES`
- `LATER_OWNER_PINNING_REQUIRED = YES`
- `GENERATION_B_BLOCKED_STATE_CLOSED = YES`

## 12. Authority non-leakage

The Revision-16 ruling's negative authorization fields remain false, and the spec states that it authorizes no implementation or implementation-plan change/execution.

The future narrow profile-freeze operation is scoped to local measurement of already-authorized roots. It does not imply implementation, runtime provisioning, dependency installation/download, build/sign, Generation B, live Stage B, provider/model calls, network egress, protected/archive media, runtime-policy approval, or Gate promotion.

No authority leakage was found.

## 13. Privacy and later-audit honesty

The design does not require durable retention of the raw Python native-closure manifest, absolute/personal venv roots, native source bytes, raw parser output, raw dependency graph bytes, raw host-discovery bytes, or the complete signed application.

Relevant closure is structural:

- raw manifest / absolute roots / personal paths / native bytes are transient derivation material;
- S1 stores canonical generation-root role paths, not host/Cellar/personal paths, raw parser output, manifest rows or raw graph bytes;
- transient immutable dependency byte images are discarded after lawful materialization;
- the complete signed application is expressly not a retained evidence claim;
- later audit may recompute from retained evidence but may not claim physical rediscovery/re-observation of the historical host dependency graph, historical native closure or historical N4a event.

`PRIVACY_LATER_AUDIT_CLOSED = YES`.

## 14. Frozen plan

The frozen plan resolves at exact blob:

`827ad4e19f56812562dc93376a36f33204800a8d`.

Revision 16 labels it byte-unchanged, stale lower-authority material, not approved/executable; the ruling neither modifies nor executes it.

`PLAN_MUTATED = NO`.

## 15. Findings

No finding satisfied the requested finding classes.

- `MATERIAL_FINDINGS = NONE`
- `NONBLOCKING_FINDINGS = NONE`
- `ARCHITECTURE_DECISION_FINDINGS = NONE`

## 16. Review-scope execution record

This lane performed repository/static review only.

- specification mutation: NO
- ruling mutation: NO
- plan mutation: NO
- implementation authorized/executed: NO
- profile-freeze measurement authorized/executed: NO
- host/runtime `otool`/`file` scan: NO
- Homebrew/pip/venv/dependency operation: NO
- build/sign: NO
- Generation B: NO
- live Stage B: NO
- provider/model activity: NO
- protected-media activity: NO
- runtime-policy approval: NO
- Gate promotion: NO

The only tracked lane write is this memo path.
