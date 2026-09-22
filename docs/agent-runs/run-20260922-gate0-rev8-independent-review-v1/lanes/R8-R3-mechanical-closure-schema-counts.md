# R8-R3 — Revision-8 Mechanical Closure / Schema / Counts Review

**Lane:** `R8-R3`  
**Role:** `MECHANICAL_CLOSURE_SCHEMA_COUNTS`  
**Review-only:** YES  
**Implementation authorized:** NO  
**Live Stage-B authorized:** NO

## 1. Frozen subject and branch verification

- Review subject commit: `e70b46aa3607d8719f06eecb0828f53b066ace0d`.
- Review subject specification:
  `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`.
- Specification blob resolved directly at the review subject:
  `db7436be7e538fb2d1dc401db900109567c45cd7`.
- Review branch:
  `review/gate0-rev8-r3-mechanical-closure-v1`.
- The branch was created from exactly the review-subject SHA.
- Before this memo write, comparing the review subject to the review branch returned
  `identical`, `ahead_by=0`, `behind_by=0`, `total_commits=0`.
- The specification identifies itself as **REVISION 8** and the immediate predecessor as certified
  Revision 7.
- The author's final-verification memo was not used as a source for the independent counts below.
  It was compared only after the independent derivation existed.

## 2. Review method

This lane mechanically re-derived the current specification's closure surfaces from the frozen
specification itself:

1. parsed the node, stage, sub-stage, dependency-edge, non-edge, predicate, failure-code,
   Tier-1, verification-check and stable-table-directory rows;
2. independently reconstructed node ranks and checked every edge against those ranks;
3. checked duplicate ordered pairs, self-edges, rank direction and graph acyclicity;
4. enumerated all equal-rank unordered pairs and compared them with `TABLE-NONEDGES`;
5. joined predicates to failure codes in both directions;
6. joined `MACHINE_REQUIRES_TIER1` predicates to `TABLE-TIER1-GATE` rows, including the
   special `P23` closure rule;
7. enumerated the closed `n4a_boundary_primitive` field set and traced its stated obligations
   and consumers;
8. enumerated P19 reference classes, P20 mode vocabulary, and
   `MEASUREMENT_ONLY_DIGEST_KEYS`;
9. scanned internal predicate/check/table references and stale Revision-7/current-revision echoes;
10. separately resolved the immutable authorities and successor/predecessor design-ruling paths needed
    by V-21.

No repository implementation, build/sign step, Stage-B execution, provider/model call or runtime
measurement was performed.

## 3. Independently derived counts

| Quantity | Independently derived | Declared echo | Mechanical result |
|---|---:|---:|---|
| Nodes | 12 | 12 | PASS |
| Conditional nodes | 0 | 0 | PASS |
| Stages | 9 | 9 | PASS |
| Sub-stages | 5 | 5 | PASS |
| Rank groups | 10 | 10 | PASS |
| Dependency edges | 29 | 29 | PASS |
| Declared non-edges | 3 | 3 | PASS |
| Predicates | 29 | 29 | PASS |
| Failure-code rows | 29 | 29 | PASS |
| Verification checks | 21 | 21 | PASS |
| Tier-1 rows | 21 | 21 | PASS |
| Stable load-bearing table ids | 8 | 8 | PASS |

The eight stable table ids independently enumerated from the §17 directory are:

`TABLE-NODES`, `TABLE-STAGES`, `TABLE-EDGES`, `TABLE-NONEDGES`,
`TABLE-PREDICATES`, `TABLE-CODES`, `TABLE-TIER1-GATE`,
`TABLE-VERIFICATION-CHECKS`.

After this derivation was complete, comparison with the author's reported totals showed agreement on all
of the numeric totals above. That agreement does not cure the independent blockers in §10.

## 4. Graph closure

### 4.1 Node/rank set

The twelve node ids are:

`S0, S1, S2, S3, S4, S7, S9, S8, S11, S12, S10, S13`.

The independently reconstructed rank set is exactly `{0,1,2,3,4,5,6,7,8,9}`.

### 4.2 Edge checks

- dependency-edge rows: **29**;
- duplicate ordered pairs: **0**;
- self-edges: **0**;
- edges whose declared rank cells disagree with `TABLE-NODES`: **0**;
- edges violating `consumed_rank < consumer_rank`: **0**;
- edges naming undeclared nodes: **0**;
- directed cycles: **0**.

Therefore the declared graph is acyclic under its rank law.

### 4.3 Equal-rank pairs / non-edges

The complete mechanically enumerated equal-rank unordered pair set is exactly:

- `S1 ~ S3`
- `S1 ~ S4`
- `S3 ~ S4`

`TABLE-NONEDGES` contains exactly those three pairs once each. Set equality and cardinality both pass.

No `S9 ⟸ S3` dependency edge is present.

## 5. Predicate / failure-code closure

- predicate rows: **29**;
- failure-code rows: **29**;
- predicate rows missing a code: **0**;
- code rows not named by a predicate: **0**;
- duplicate/many-to-one predicate-to-code assignments: **0**.

The predicate/failure-code mapping is therefore one-to-one mechanically.

Every `TABLE-CODES` row has non-empty `Evaluated at`, `Reachable because`, and
`Resulting branch` cells.

## 6. Tier-1 coverage closure

All 29 predicate rows are `MACHINE_REQUIRES_TIER1`.

Mechanical predicate-to-row coverage produced:

- missing covered predicates other than `P23`: **0**;
- `P22`: named by aggregate row **19**;
- `P23`: named by closure row **20**;
- `P23` is excluded from its own coverage domain as declared;
- row **21** names no predicate id and is explicitly the separate §8.7/I-9 re-verification row.

Thus the predicate-to-Tier-1-row coverage set closes mechanically, including the special `P23`
treatment. This is a syntactic/structural result only; it does not certify runtime evidence semantics.

## 7. Closed S9 N4a primitive

The exact closed field set independently enumerated from §8.2 is:

1. `format`
2. `renderer_input_sha256`
3. `renderer_input_octets`
4. `signer_entitlements_sha256`
5. `signer_entitlements_octets`

No sixth primitive field is declared.

### 7.1 Declared obligations / consumers

| Primitive field | Declared production/retention obligation | Declared later consumer/check |
|---|---|---|
| `format` | fixed `N4A_BOUNDARY_PRIMITIVE_V1` discriminator serialized by N4b into S9 before B exists | retained S9 structural scalar; schema checked by V-12 |
| `renderer_input_sha256` | measured at N4a over the exact immutable S1 renderer handoff; serialized at N4b | P3a retained-event binding; §8.7 later recomputation against exact S1; P3b relies on the P3a binding before checking the root |
| `renderer_input_octets` | measured at N4a over the same exact S1 handoff; serialized at N4b | P3a later SHA-256 + octet-count comparison; §8.7 recomputation |
| `signer_entitlements_sha256` | measured at N4a over the exact immutable S2 signer handoff; serialized at N4b | P4 later comparison against exact S2; §8.7 recomputation |
| `signer_entitlements_octets` | measured at N4a over the same exact S2 handoff; serialized at N4b | P4 later SHA-256 + octet-count comparison; §8.7 recomputation |

The two SHA-256 commitment fields are declared as ordinary P20 Mode-A retained-object evidence because
their exact S1/S2 preimages remain in parent S7. The format and octet-count fields are declared as retained
S9 scalar metadata, not as new digest-reference classes.

The Revision-8-added primitive itself is therefore mechanically closed at five fields and does not
accidentally add a sixth primitive field.

## 8. P19 / P20 mechanical vocabulary

### 8.1 P19 reference classes

Exactly four P19 classes are declared:

1. `PATH_REFERENCE`
2. `FILE_BLOB_REFERENCE`
3. `COMMIT_OBJECT_REFERENCE`
4. `AUTHORITY_DESIGN_RECORD_REFERENCE`

The four resolution arms `(a)` through `(d)` are present, and Tier-1 row 15 plus V-17 both refer back
to the four-class model.

No fifth P19 reference class is declared.

### 8.2 P20 modes

Exactly two P20 assignment modes are declared:

- Mode A — `RETAINED_OBJECT`;
- Mode B — `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`.

The all-zero unbound special-slot state at −4 and −6 is explicitly outside P20's recorded-evidence-value
domain and explicitly described as neither Mode A nor Mode B; the document also explicitly states that
this does not create a third mode.

The §8.7 re-verifiability taxonomy is a separate classification surface. Mechanically it is not wired as
a third P20 assignment branch. Whether any such terminology creates a semantic retention-policy
equivalence is outside this lane and belongs to R8-R2/R8-R4.

### 8.3 Measurement-only digest set

The exact declared set is:

`MEASUREMENT_ONLY_DIGEST_KEYS = { requirements_blob_sha256, cms_signature_blob_sha256 }`.

No additional key is declared in that closed set. The N4a renderer/signer SHA-256 commitments are
explicitly excluded from it and assigned to ordinary retained-preimage treatment instead.

## 9. Verification rows after Revision-8 edits

### V-10

**Mechanical reference status: PASS.**

All predicate classes are in the declared vocabulary; no predicate row is
`MACHINE_AVAILABLE_NOW`; every `MACHINE_REQUIRES_TIER1` predicate is named by a Tier-1 row. Tier-1
rows 2 and 4 contain distinct pre-entry-capability and generation/later-repository arms, and their text
does not mechanically equate a capability result with a historical N4a observation.

### V-12

**Mechanical status: BLOCKED by R8R3-MC-02.**

The Revision-8-added five-field N4a primitive has named production/retention obligations and consumers.
However, V-12's broader declared-field closure does not close because the S3 schema/consumer surfaces are
internally inconsistent; see R8R3-MC-02.

### V-18

**Mechanical status: BLOCKED transitively by R8R3-MC-02; no separate selector finding.**

Within the fields actually declared by the specification, no N4a primitive field is a retention-mode
selector, `MEASUREMENT_ONLY_DIGEST_KEYS` remains a verifier constant rather than an artifact field, and
no third P20 mode is mechanically declared. But P24 requires an S3 field that is absent from the document's
declared S3 field census. Therefore a whole-declared-field scan cannot be considered mechanically closed
until that schema mismatch is corrected. The semantic question whether a field is a security or
retention selector remains R8-R2/R8-R4 territory.

### V-19

**Mechanical reference status: PASS.**

§7.2 resolves the current successor design-record path and predecessor chain; §10.1 separately defines a
future runtime policy decision and does not consume the architecture approval as runtime `ALLOW`.

### V-21

**Mechanical reference/status resolution: PASS.**

The four immutable authority paths resolve at the review subject and their blobs equal the values declared
in §1:

- `CANONICAL_CONTRACTS.md` → `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`;
- C² rev-6 → `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`;
- frozen rev-9 plan → `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`;
- historical recovery design → `1454b4649872905ef49d12191ddfaf6e96d0481d`.

The current successor ruling resolves to blob
`82f035fbe45f4af99a72174b7af7bdb54609789e` and declares the 2026-09-20 design ruling as both
`predecessor` and the limited `supersedes` target. The predecessor path also resolves, to blob
`8259d48aac1bac40878a5288fc70e95f353431ac`.

This is static repository resolution only, not runtime evidence.

## 10. Material findings

### R8R3-MC-01 — stale internal section references survive from Revision 7

**Class:** material mechanical blocker.  
**Architecture decision:** NO.

Two mechanically false navigational bindings remain:

1. The N1 stage row and P1 both say that the verifier-derived authority tuple is in **§7.3**.
   The current document's §7.2 heading is **The verifier-derived authority tuple**; §7.3 is the
   **S3 echo set**.
2. DR-6 points to **§4.2** for the `GENERATION_SCOPED_ONLY` / no-`STANDING` structural property.
   §4.2 is the sub-stage table; the actual structural vocabulary proof is in §12.4.

The same wrong references were present in the frozen Revision-7 predecessor, so these are stale
Revision-7 echoes rather than new Revision-8 mechanics.

Closure requires only correcting internal references; no node, predicate, failure code, reference class,
retention mode or truth condition needs to be invented.

### R8R3-MC-02 — V-12 / S3 schema-consumer closure is internally inconsistent

**Class:** material mechanical blocker.  
**Architecture decision:** NO on the current evidence.

Two independent textual joins fail:

1. P24, its failure code, and Tier-1 row 17 all require
   `S3.target_safety_validation_ref` to be present. But §7.3 says **S3 echoes exactly** a closed list and
   then enumerates the producer-authored S3 values; `target_safety_validation_ref` is absent from both
   that exact set and the §3.1 S3 node description. A field required by a predicate/gate therefore has no
   declaration in the S3 schema surface that V-12/V-18 say they inspect.
2. §7.4 states that `argv` and the declared root are checked by P3a/P3b. P3a checks the exact frozen S1
   renderer handoff; P3b checks the effective write root against S3. Neither predicate names or specifies
   a check over `argv`. The claimed consumer binding for `argv` is therefore not present in those
   predicate definitions.

The N4a primitive's five new fields themselves are mechanically bound, but V-12 is a whole-schema
closure check and cannot truthfully return zero unbound/inconsistent fields while these S3 joins disagree.

These defects can be repaired by reconciling already-declared S3/P24/consumer text without introducing a
new node, reference class, retention mode or new predicate truth condition. This lane therefore does not
escalate them to architecture decision.

### R8R3-MC-03 — V-20 does not declare its deterministic token set

**Class:** material mechanical blocker.  
**Architecture decision:** NO.

V-20 says to run a deterministic placeholder scanner over **the unfilled-work marker tokens**, each passed
as a separate pattern, but the specification never enumerates that token set. The phrase
`unfilled-work` occurs only in V-20 itself. Therefore two independent reviewers cannot derive the same
scanner solely from the specification.

A supplementary scan found no literal `TODO`, `TBD`, `FIXME`, or `XXX` marker and no empty
heading, but that cannot satisfy V-20 because those tokens are reviewer-chosen guesses, not the
specification's declared pattern data.

The same under-specified V-20 wording existed in the frozen Revision-7 predecessor, so this too is a stale
mechanical echo. Enumerating the intended pattern set would close the instrument without architecture
widening.

## 11. Stale-current-claim scan

The frozen Revision-8 specification contains:

- no stale **28-edge** count claim;
- no current **759-byte revised identity.json** assertion;
- no current **265,101-byte revised projection total** assertion;
- no Revision-7-as-current-revision claim;
- no current use of the old Revision-7 writing base `a7cbe6ab…`;
- no obsolete `READY_FOR_WRITING_PLANS` terminal disposition;
- no obsolete statement that V-12 was deliberately left unedited;
- no self-description that depends on the candidate still being unfrozen.

The current projection table makes revised `identity.json` size and the total including it
`NOT_OBSERVED`, while retaining only the separately measured member-1-through-7 subtotal. That avoids
promoting the historical Revision-7 manifest-size projection as a current Revision-8 measurement.

Mentions of Revision 7 that remain are predecessor/history references, not current-revision claims.

The stale Revision-7 mechanical echoes that **do** remain are the internal-reference/instrument defects
recorded as R8R3-MC-01 and R8R3-MC-03, plus the inherited S3 closure mismatch in R8R3-MC-02.

## 12. Placeholder / incomplete-surface scan

- literal `TODO`: 0;
- literal `TBD`: 0;
- literal `FIXME`: 0;
- literal `XXX`: 0;
- empty headings under the document's stated heading-body rule: 0.

Occurrences of the English word “placeholder” are explanatory/declared examples, including approved
`<repo-root>` / `<user-home>` placeholders; they are not by themselves unfinished work.

Nevertheless V-20 remains mechanically incomplete because its own pattern list is unspecified
(R8R3-MC-03).

## 13. Lane boundary / semantic deferral

This lane does **not** conclude that syntactic closure proves evidence semantics.

No separate semantic finding is duplicated here. In particular:

- whether the two-class §8.7 re-verifiability taxonomy is semantically equivalent to, or improperly
  overlaps, P20 retention semantics;
- whether the retained N4a commitments are sufficient evidence of the historical event rather than merely
  retained commitments;
- whether the successor/predecessor authority semantics are substantively correct;

belong to R8-R2/R8-R4. The present lane records only the mechanical structures and the concrete
cross-reference/schema/instrument defects above.

## 14. Independent verdict

```
LANE_VERDICT = BLOCKED
MATERIAL_FINDINGS = R8R3-MC-01,R8R3-MC-02,R8R3-MC-03
NONBLOCKING_FINDINGS = NONE
ARCHITECTURE_DECISION_FINDINGS = NONE
```

The blockers are mechanically repairable on their face without widening the B+D1 architecture.
No remediation is performed by this lane.
