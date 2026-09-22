# RR10-1 — Authority / C² / Mechanical / Reference Review

**Lane:** RR10-1  
**Role:** AUTHORITY_C2_MECHANICAL_REFERENCE  
**Review subject:** `47f4456ef813c081f26297237a0801358b5da7fe`  
**Review-subject spec blob:** `da2ee29b7162bf6f4c9bd9ca9eac841374a3c6cb`  
**Branch:** `review/gate0-rev10-r1-authority-c2-v1`  
**Status:** `FINAL`  
**Lane verdict:** `BLOCKED`

## 1. Scope and evidence discipline

This was an independent review of the frozen Revision-10 candidate only.

No implementation, remediation, specification edit, ruling edit, implementation-plan edit, build/sign
operation, Generation-B execution, live Stage-B execution, provider/model call, protected/archive-media
processing, runtime-policy approval, Gate promotion, canonical-main mutation or destructive Git operation
was performed or authorized.

Static repository evidence was treated only as static repository evidence. Nothing in this memo claims
that Generation B occurred, target-Mac behavior was observed, entitlement-policy closure was executed,
`codesign` was executed, live Stage B passed, or any Gate was promoted.

## 2. Frozen-base and provenance verification

The review branch was created from exactly:

`47f4456ef813c081f26297237a0801358b5da7fe`

The required repository objects independently re-resolved as follows:

| Object | Required blob | Independently resolved |
|---|---|---|
| Revision-10 spec | `da2ee29b7162bf6f4c9bd9ca9eac841374a3c6cb` | MATCH |
| Revision-10 successor ruling | `92d16cfdcb3bf72eb701a51c09c7cbbc5104830b` | MATCH |
| Moderator adjudication | `ecef25c11ab0dd50fc2688626087b6588752ce9e` | MATCH |
| Moderator intake | `21e7f7bf738055bfd9fc18497882411d0d5106a8` | MATCH |
| Historical B+D1 ruling | `82f035fbe45f4af99a72174b7af7bdb54609789e` | MATCH |
| Revision-8 convergence ruling | `9570052f5b3af5a180f13bbdcd1dc246566e2c1d` | MATCH |
| Frozen recovery implementation plan | `827ad4e19f56812562dc93376a36f33204800a8d` | MATCH |
| Governing C² rev-6 | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | MATCH |
| Shared contracts | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | MATCH |
| Frozen C² v3 plan | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | MATCH |
| Historical recovery design | `1454b4649872905ef49d12191ddfaf6e96d0481d` | MATCH |
| Root recovery design ruling | `8259d48aac1bac40878a5288fc70e95f353431ac` | MATCH |

The live Gate-0 controller ref independently resolved to
`246bc4abadbc74a7ff0690cd45b7b606c5354bbc`. At that commit the Revision-10 successor-ruling path does
not exist, and the governed spec path resolves to the certified Revision-7 blob
`c2011ad8874a24d8d3459e20cf6d89d53472ccc1`. This is relevant to the future arm-(d) lifecycle but is
not evidence of a circular authority dependency by itself.

The failed Revision-8/Revision-9 states remain identified as failed historical predecessors. Revision 10
does not silently promote either one. Historical B1 evidence remains described as historical evidence,
not erased or relabelled false. No cryptographic owner attestation is claimed.

## 3. Findings

### RR10-1-F01 — successor record does not satisfy the root ruling's explicit supersession protocol

- **class:** `MATERIAL_BLOCKER`
- **challenged claim:** the historical
  `FUTURE_OD1_B_REQUIRES_NEW_OWNER_RULING_AND_SPEC_REVISION` trigger has been validly exercised so that
  root DR-1/DR-2/DR-9 can be superseded, `OD_1_B_ONLY` can govern future Generation-B truth, and the
  historical universal-B1 requirement can be replaced by
  `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`.
- **exact repository evidence:** the root design ruling
  `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`, §6.1, states that a later
  durable record supersedes it **only if** it:
  1. declares its own `decision_record_id`;
  2. names `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` in its **`supersedes` field**;
  3. declares an **`authority` at least equal** to the root record's;
  4. is repository-resolvable at a tracked path.
  It further says silence, later dates, or prose in a run ledger do not supersede it.
  The frozen Revision-10 successor ruling does declare a `decision_record_id`, is repository-resolvable,
  records predecessor identities and contains prose in §5 saying which predecessor requirements it intends
  to supersede, but it contains **no `supersedes` field and no `authority` field**.
- **deterministic reproduction / reasoning:** exact text search of the frozen successor-ruling bytes for
  `"supersedes"`, `| \`supersedes\` |`, `"authority"` and `| \`authority\` |` returns no such
  fields. The ruling's prose cannot substitute for the exact field requirements because the predecessor
  explicitly makes those fields conditions of supersession. Therefore the root ruling's own forward-only
  supersession test is unsatisfied.
- **consequence:** the root DR-9 OD-1(a)-only/B1-mandatory future scope is not formally displaced by the
  current successor record. Revision 10 therefore cannot, on this frozen authority chain, treat
  `OD_1_B_ONLY` and the replacement policy closure as current governing successor truth. The candidate is
  blocked even though the moderator's architecture choice itself is clear.
- **repair fits current successor authority:** **YES, as an authority-record/provenance correction rather
  than a new architecture choice**, provided a future authorized successor record actually satisfies the
  predecessor's explicit supersession fields and is independently reviewed. The existing moderator
  adjudication records explicit owner/user delegation for architecture/specification convergence and
  disclaims cryptographic attestation; this review found no repository rule requiring a new cryptographic
  owner act. This lane performs no repair.

The owner-delegated moderator authority is not being rejected here. The moderator adjudication expressly
records the user's delegation and limits it to architecture/specification convergence; it authorizes no
implementation or runtime action. The blocker is narrower: the durable successor record did not encode
that authority in the exact formal shape that the still-governing root ruling requires for supersession.

### RR10-1-NB01 — V-21 conflates review-time candidate availability with the future controller evaluation point

- **class:** `NONBLOCKING`
- **challenged claim:** V-21 is `MACHINE_AVAILABLE_NOW` because its complete subject already exists at
  this base, while its method requires the current Revision-10 successor path to resolve at the frozen
  §7.2 controller evaluation commit.
- **exact repository evidence:** §7.2 defines `base_controller_commit` as the exact controller-branch
  commit frozen at the evaluation point and arm (d) fixes `commit_id = base_controller_commit`; it
  expressly rejects reviewer/candidate/later-ref substitution. V-21 is classified
  `MACHINE_AVAILABLE_NOW` and requires the successor path to resolve at that frozen evaluation commit.
  The live Gate-0 controller currently resolves to `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`, at which
  the successor-ruling path is absent.
- **deterministic reproduction / reasoning:** resolving the successor path at the live controller commit
  returns not found. Resolving it at the candidate subject succeeds, but the candidate subject is not the
  §7.2 `base_controller_commit` and arm (d) explicitly forbids a reviewer/candidate substitute.
- **consequence:** V-21's current-availability classification cannot literally produce its whole expected
  result *now* using the §7.2 source-of-truth rule. This is not an authority cycle: the arm-(d) tuple can
  be evaluated after an independently approved successor is integrated into a later controller commit.
  The defect is the static check's timing/scope wording, not the future resolution model itself. No current
  V-21 `PASS` is inferred here.
- **repair fits current successor authority:** **YES**, as a future wording/check-scope correction; no new
  security architecture appears necessary. This lane performs no repair.

No `NEEDS_ARCHITECTURE_DECISION` finding was identified.

## 4. OD-1(b)-only successor authority

### 4.1 What the moderator validly decided

The moderator adjudication records an explicit owner/user delegation to select the necessary architecture
resolution path. It explicitly limits that delegation to architecture/specification convergence and states
that no cryptographic owner attestation is claimed. It then selects an OD-1(b)-only successor, preserves
the historical B1 value as immutable historical evidence, supersedes its intended universal
future-generation role, and selects
`VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` as the replacement design.

That is a coherent architecture decision and does not silently promote failed Revision 8 or Revision 9.

### 4.2 Why the frozen successor nevertheless fails the authority chain

The root ruling itself makes later supersession conditional on a specific durable-record form. The frozen
successor fails two required fields: `supersedes` and `authority`. Because the root record explicitly
says prose is insufficient, the successor's §5 prose does not cure that omission.

Accordingly:

`OD1_B_AUTHORITY_VALID = NO`

This conclusion does **not** mean a new architecture choice is required, and does **not** mean the existing
owner delegation is necessarily insufficient in substance. It means the frozen Revision-10 successor
record did not satisfy the predecessor's formal mechanism for exercising that delegated authority.

## 5. C² rev-6 §28 compatibility

### 5.1 Exact comparator for “byte-identical rendered entitlement policy”

C² rev-6 §28 approves a bounded `RunnerConfig` / Mode-A Swift change and re-sign architecture while
requiring preservation, byte-identically where applicable, of signing-identity policy,
bundle-identifier policy, designated-requirement form, the rendered entitlement policy from the unchanged
renderer, and no outgoing/incoming network-entitlement widening.

The owner-approved Package-1+ architecture explains the comparator: `execution_mode` is introduced, but
the entitlement renderer takes no mode input, so that bounded Swift/mode change must not alter the
rendered entitlement policy for the same entitlement inputs.

The historical recovery design later records an explicit correction: C² §28 is a
**mode / unchanged-renderer invariance** requirement and does **not** name
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`; the literal historical-baseline
non-substitutability came from the separate owner Step-D ruling recorded in the C² v3 implementation
ledger and embodied in the frozen plan.

### 5.2 Answers to the requested C² falsification questions

1. **What two subjects are compared?** The pre/post policy across the bounded
   `RunnerConfig`/execution-mode/re-sign change under the same renderer-effective entitlement inputs,
   not arbitrary distinct future generations with different absolute-path inputs.
2. **Same-input reproducibility?** Yes. Revision 10's P14 preserves the same-S1 re-render byte identity
   and P4 binds signing to exact S2.
3. **Cross-generation historical baseline preservation?** C² §28 itself does not impose equality of every
   later generation to the historical `c6e5...` S8 literal.
4. **Do generation-specific canonical paths violate §28?** No, not merely because their rendered bytes
   differ across generations. The unchanged renderer serializes absolute path values, so different lawful
   S1 inputs can produce different byte output while preserving the same renderer and same security
   schema.
5. **Can the unchanged renderer receive different absolute paths?** Yes. The frozen renderer
   `scripts/stage-b-render-entitlements.py` consumes discovered root and output paths and emits canonical
   absolute-path read/read-write entitlement arrays. Frozen unit tests exercise varying temporary/runtime
   roots.
6. **Effect of “where applicable”?** It qualifies the preservation list in the bounded-change context; it
   does not convert the entitlement bullet into a universal cross-generation literal requirement.
7. **Did an outside owner ruling settle the literal baseline question?** Yes. The historical C² v3
   implementation ledger records the Step-D owner ruling that the historical `c6e5...` baseline was
   literal byte invariance for that recovery execution. The historical recovery design expressly
   distinguishes that ruling from C² §28.
8. **Does OD-1(b) therefore require a C² amendment?** **No.** C² can remain byte-unchanged while a valid
   higher-level successor authority changes the future recovery Evidence-DAG's historical-B1 role.
   Revision 10 currently fails for the separate authority-record defect in RR10-1-F01, not for a C²
   contradiction.

The frozen C² v3 plan still contains the historical `c6e5...` Step-D requirement and is byte-unchanged.
This review does not revise that plan and does not authorize executing around it. A later implementation
workflow would require its own separately authorized planning reconciliation; that is outside this lane.

Therefore:

`C2_AMENDMENT_REQUIRED = NO`

## 6. Authority bootstrap / P19 arm (d)

The future arm-(d) model is not intrinsically circular.

- Candidate review/certification authority is supplied by the frozen review subject plus the separately
  recorded owner-delegated architecture chain.
- Future Generation-B authority resolution is a different evaluation point.
- At that later point, the verifier freezes the then-current Gate-0 controller commit as
  `base_controller_commit`.
- `commit_id` equals that frozen controller commit and the successor record is read from exactly
  `commit_id:repository_path`.
- A later controller commit can lawfully become `base_controller_commit` after an authorized integration;
  that does not change the design semantics because the tuple is explicitly evaluation-point-derived.
- P17 therefore need not bind to the present candidate commit and, under the spec, must not do so.
- `strict_ancestry` is deterministic. Because equality between resolved controller commit and
  `commit_id` is already required, the additional “is ancestor” check is logically redundant, but it is
  not ambiguous or unsafe; it is an extra fail-closed consistency check.

The current controller's absence of the successor record proves only that arm (d) is not runnable against
the current pre-integration controller state. It does not create a cycle in which the ruling must authorize
its own integration. RR10-1-NB01 records the narrower V-21 timing-language defect.

Therefore:

`AUTHORITY_BOOTSTRAP_CLOSED = YES`

This conclusion is about the lifecycle design only. RR10-1-F01 independently blocks the current authority
record.

## 7. Fresh mechanical derivation

All values below were independently derived from the frozen Revision-10 specification rather than copied
from its declared echoes.

| Quantity | Derived |
|---|---:|
| Node count | **12** |
| Conditional-node count | **0** |
| Stage count | **9** |
| Sub-stage count | **5** |
| Rank-group count | **10** |
| Dependency-edge count | **28** |
| Non-edge count | **3** |
| Predicate count | **29** |
| Distinct failure-code count | **29** |
| Verification-check count | **21** |
| Tier-1 row count | **21** |
| Load-bearing table count | **8** |
| P19 reference-class count | **4** |
| P20 retention-mode count | **2** |
| Mode-B key count | **2** |

### 7.1 Graph closure

The complete rank groups are:

- rank 0: `S0`
- rank 1: `S1, S3, S4`
- rank 2: `S2`
- rank 3: `S7`
- rank 4: `S9`
- rank 5: `S8`
- rank 6: `S11`
- rank 7: `S12`
- rank 8: `S10`
- rank 9: `S13`

For all 28 dependency edges:

- self edges: **0**
- future/equal-rank edges: **0**
- duplicate ordered pairs: **0**

The complete equal-rank unordered pair set is exactly:

- `S1 — S3`
- `S1 — S4`
- `S3 — S4`

Those are exactly the three declared non-edge rows. No equal-rank pair is missing or duplicated.

### 7.2 Predicate / failure-code closure

All 29 predicate rows map one-to-one onto all 29 failure-code rows.

- missing predicate code: **0**
- orphan failure code: **0**
- duplicate failure-code row: **0**
- many-predicates-to-one-code collision: **0**
- empty `Evaluated at` / `Reachable because` / `Resulting branch` cells: **0**

`BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` has **0** live occurrences.

### 7.3 Tier-1 coverage and P22/P23 non-recursion

Capability rows 1–18 cover every non-aggregate `MACHINE_REQUIRES_TIER1` predicate in their declared
domain. Row 19 is the P22 aggregate over rows 1–18. Row 20 is the P23 coverage closure. Row 21 is the
separate retained-evidence re-verification row.

P22 is not a member of its own rows-1-through-18 conjunction. P23 explicitly excludes itself from its
coverage domain. No predicate is its own gate. Every one of the 29 predicates is named by at least one
Tier-1 row under the specification's declared model.

### 7.4 P19/P20 closure

P19 declares exactly four classes:

1. `PATH_REFERENCE`
2. `FILE_BLOB_REFERENCE`
3. `COMMIT_OBJECT_REFERENCE`
4. `AUTHORITY_DESIGN_RECORD_REFERENCE`

P20 declares exactly two modes:

1. `RETAINED_OBJECT`
2. `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`

Mode B is a closed verifier-derived exception with exactly two keys:

1. `requirements_blob_sha256`
2. `cms_signature_blob_sha256`

No third retention mode, fifth reference class, producer-selectable retention selector or authority-record
exemption survives in the live design text.

### 7.5 Historical B1 / OD-1(a) / S5/S6 scan

The frozen spec contains OD-1(a), B1 and S5/S6 text only in historical, negative, excluded, or
verification-discussion contexts. No live S5/S6 node exists; no live owner-ruling/delta branch survives;
no runtime field chooses OD-1(a) vs OD-1(b); and historical B1 is not present in the live predicate,
failure-code or Tier-1 gating vocabulary.

That mechanical fact does not cure RR10-1-F01: the document *represents* the intended successor cleanly,
but the durable authority record has not formally superseded the root requirement.

### 7.6 Internal references / V-20 / static-document closure

A section-reference scan found no stale internal section reference. The apparent missing section numbers
`§11.5`, `§15.3` and `§28` are all explicitly C²/C²-rev-6 references, not references to absent
sections of Revision 10.

V-20's closed marker scan yields:

- `TODO`: 0 outside V-20's self-declaring row
- `TBD`: 0 outside V-20's self-declaring row
- `FIXME`: 0 outside V-20's self-declaring row
- `XXX`: 0 outside V-20's self-declaring row
- empty headings under V-20's stated rule: 0

The frozen recovery Evidence-DAG implementation-plan blob remains exactly
`827ad4e19f56812562dc93376a36f33204800a8d`.

## 8. Final lane disposition

The substantive architecture chosen by the moderator is coherent enough that this lane found **no new
architecture decision requirement** and **no C² amendment requirement**. The candidate is nevertheless
not authority-clean: its successor ruling does not meet the root ruling's own mandatory durable-record
supersession schema.

Accordingly:

- `LANE_VERDICT = BLOCKED`
- `MATERIAL_FINDINGS = RR10-1-F01`
- `NONBLOCKING_FINDINGS = RR10-1-NB01`
- `ARCHITECTURE_DECISION_FINDINGS = NONE`
- `OD1_B_AUTHORITY_VALID = NO`
- `C2_AMENDMENT_REQUIRED = NO`
- `AUTHORITY_BOOTSTRAP_CLOSED = YES`

No remediation was performed.
