# RR12-1 — Authority / Supersession / C² / Mechanical Independent Review

**Lane:** `RR12-1`  
**Role:** `AUTHORITY_SUPERSESSION_C2_MECHANICAL`  
**Review subject:** `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`  
**Review-subject spec blob:** `2bb3813fbabbd2022d7cc174b276e608115af0e9`  
**Revision identity:** `REVISION 12 — RR11 OWNER-DECISION REMEDIATION SUCCESSOR`  
**Branch:** `review/gate0-rev12-r1-authority-c2-v1`  
**Status:** `FINAL`  
**Lane verdict:** `PASS`

## 1. Scope and review discipline

This is an independent review of Revision 12 only. The reviewer did not author Revision 12.

No implementation, remediation, specification edit, ruling edit, implementation-plan edit, `otool`
execution, dependency scan, build/sign, Generation B, live Stage B, provider/model activity, dependency
download, protected/archive-media activity, runtime-policy approval or Gate promotion was performed or
authorized.

The review branch was created from exactly:

`c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`

A pre-write comparison of the branch against that SHA was `identical` with zero commits and zero changed
paths. The later freeze commit
`4385ee104efe47276dca81b70d6316ae52e300d4` was inspected only as metadata and was not used as the
review base.

The only tracked path written by this lane is this memo.

## 2. Frozen-subject and authority identity verification

Independent repository resolution established:

- review subject:
  `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`;
- governed specification:
  `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`;
- exact specification blob:
  `2bb3813fbabbd2022d7cc174b276e608115af0e9`;
- Revision-12 successor ruling:
  `docs/gates/gate0/rulings/2026-09-22-rr11-owner-approved-dependency-closure-design-ruling.md`;
- exact ruling blob:
  `6d74229390e720945b31408ab80995a86168505a`;
- governing C² rev-6 blob:
  `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`;
- frozen recovery implementation-plan blob:
  `827ad4e19f56812562dc93376a36f33204800a8d`;
- root design-ruling blob:
  `8259d48aac1bac40878a5288fc70e95f353431ac`;
- Revision-11 predecessor subject:
  `11f210a59175bc351aab766ba1a78a8035bdb72b`.

Revision 12 is four commits ahead of Revision 11 and has Revision 11 as its merge base. The changed paths
between those two subjects are limited to the Revision-12 specification, the new successor ruling and
Revision-12 author-run documentation. No implementation/code or implementation-plan path changed.

The frozen recovery implementation plan resolves to the same blob
`827ad4e19f56812562dc93376a36f33204800a8d` at both Revision 11 and Revision 12.

## 3. Target A — formal authority and supersession

### 3.1 Root protocol

The root ruling requires a later superseding record to:

1. declare its own `decision_record_id`;
2. name `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` in `supersedes`;
3. carry authority at least equal to the root design authority; and
4. be repository-resolvable at a tracked path.

Revision 12 satisfies all four conditions.

The successor's formal record includes the required authority/supersession fields, including:

- `decision_record_id`;
- `record_class`;
- `authority`;
- `authority_evidence_class`;
- `supersedes`;
- `supersession_scope`.

Its `supersedes` value is exactly the root decision id. Its
`supersession_scope = BOUNDED_FUTURE_OD1_B1_AND_DIRECTLY_DEPENDENT_SUCCESSOR_DESIGN_PROVISIONS_ONLY`
does not erase or globally supersede historical evidence.

The successor authority is bounded to repository-local architecture/specification convergence. The
record explicitly denies implementation authorization and states that runtime policy remains a separate
future pre-execution artifact. It also explicitly denies cryptographic owner attestation.

Failed/partial earlier revisions remain historical. Revision 11 is preserved rather than rewritten; failed
Revisions 8-10 remain historical; Revision 7 remains the certified semantic predecessor.

**Result:** `FORMAL_SUPERSESSION_CLOSED=YES`.

## 4. Target B — canonical machine-readable ruling projection

I parsed the normative formal-record table and the labelled JSON projection independently.

Derived result:

- formal-table keys: **23**;
- JSON keys: **23**;
- omitted formal keys: **0**;
- projection-only keys: **0**;
- typed value differences: **0**.

In particular, both representations carry exactly the same:

- `authority`;
- `authority_evidence_class`;
- `supersedes`;
- `supersession_scope`;
- owner-decision tuple;
- dependency-architecture token;
- runtime-policy separation;
- implementation-authorization false value; and
- cryptographic-attestation false value.

`RR11-1-NB01` is therefore closed.

**Result:** `CANONICAL_PROJECTION_CLOSED=YES`.

## 5. Target C — three authority-resolution phases

Revision 12 distinguishes three non-interchangeable phases.

### Phase A — candidate lineage

Candidate-lineage objects are resolved from the exact Revision-12 candidate tree. This includes the
Revision-12 specification and successor ruling.

### Phase B — separately pinned immutable objects

The owner decision resolves at exactly:

- commit:
  `164bec97f720683504bc740c6b4a0abccc85def9`;
- path:
  `docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md`;
- blob:
  `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`.

Repository comparison shows that owner-decision commit and Revision-12 candidate are **diverged**; the
candidate therefore cannot truthfully treat that owner record as a candidate-ancestry object. Revision 12
does not do so.

The RR11 review memos also resolve at their own immutable tuples:

- RR11-1:
  `4d3aed7138825f335c1949ed27eb9f270f9178af` /
  `07b9b291d310e60e88dc9b6b51f0ea730e1ff33d`;
- RR11-2:
  `0ed0cb421debac4626c8748d072833edd80cffd9` /
  `60652d7889ae3cdb63452b05b0bc843f2c637f47`;
- RR11-3:
  `377678169d1ae26c6dfe2741fc656fea81caa0e4` /
  `cbece883cb897ec2209c280aa63e4bb9308832b5`.

### Phase C — future integrated controller

The current pre-integration Gate-0 controller commit
`246bc4abadbc74a7ff0690cd45b7b606c5354bbc` does **not** contain the Revision-12 ruling. A direct fetch
of that ruling at that controller commit returns repository `NOT_FOUND`.

Revision 12 therefore correctly defers `base_controller_commit` derivation until a future
post-review/post-approval integrated-controller evaluation. P19(d) fixes
`commit_id = base_controller_commit` and prohibits candidate/reviewer/moderator/sibling/mutable-latest
substitution.

There is no future-self bootstrap: the current candidate is reviewed as a candidate; the future controller
tuple is derived only after later integration.

`RR11-1-NB02` is closed.

**Result:** `AUTHORITY_PHASE_SEPARATION_CLOSED=YES`.

## 6. Target D — owner-decision fidelity

The exact owner-approved record selects:

`G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`.

At authority level, Revision 12 preserves the selected direction:

- verifier-owned exact event-time FFmpeg/FFprobe subjects;
- verifier-owned exact governing Python executable/runtime subject;
- deterministic static Mach-O fixed-point closure;
- deterministic handling of absolute paths, `@loader_path`, `@executable_path` and `@rpath`;
- closed macOS system-domain exclusion;
- no open-ended host/tree scan as entitlement authority;
- closed design-authority optional-seed registry;
- canonical-source-identity de-duplication;
- deterministic family assignment/precedence;
- deterministic UTF-8 bytewise ordering and indexed role assignment;
- fail-closed ambiguity/error handling;
- no raw host-discovery retention expansion;
- no new runtime authorization.

The owner record allows the successor to include only optional components specifically justified by
repository evidence; it does not require a non-empty production registry. Revision 12's empty registry is
therefore not, at the authority level reviewed by this lane, a silent widening or substitution of the
owner-selected architecture. Detailed optional-seed algorithm sufficiency remains RR12-3's primary scope.

**Result:** `OWNER_DECISION_FIDELITY=YES`.

## 7. Target E — C² compatibility

Governing C² rev-6 resolves to the required unchanged blob:

`f0d070f6e34ca107c03c8cfd35b79b246110f4a0`.

The renderer also remains byte-identical from Revision 11 to Revision 12:

`scripts/stage-b-render-entitlements.py` =
`77451d264f37d0290175bedacfe7c090371760a8`.

Revision 12 changes how lawful dependency membership enters verifier-produced S1 before freeze; it does not
change renderer code or the C² contract.

The successor retains:

- same-S1 byte reproducibility:
  `bytes(re-render(S1)) == S2`;
- unchanged frozen renderer/schema semantics for expected-policy derivation;
- signing-identity policy continuity;
- bundle-identifier policy continuity;
- designated-requirement binding through the unchanged Requirements binding / CodeDirectory special slot
  model without retaining the human-readable expression;
- closed entitlement-key policy;
- explicit prohibition on outgoing/incoming network-entitlement widening.

Revision 12 also correctly rejects reading C² §28 as a universal cross-generation historical-B1 byte
identity. The C² same-policy requirement is preserved for the same governed S1/signing contract, while
lawful generation-scoped canonical paths may differ between generations.

No higher-authority C² invariant was found that requires an amendment.

**Result:** `C2_AMENDMENT_REQUIRED=NO`.

## 8. Target F — independent mechanical derivation

The following values were independently counted from the frozen specification's declared tables/sets rather
than copied from §3.3's author echoes.

| Quantity | Independent result |
|---|---:|
| nodes | **12** |
| conditional nodes | **0** |
| stages | **9** |
| sub-stages | **5** |
| rank groups | **10** |
| dependency edges | **28** |
| equal-rank non-edges | **3** |
| predicates | **29** |
| distinct failure codes | **29** |
| verification checks | **21** |
| Tier-1 gate rows | **21** |
| load-bearing table identities | **9** |
| P19 reference classes | **4** |
| P20 retention modes | **2** |
| Mode-B keys | **2** |

Derived rank map:

- rank 0: `S0`;
- rank 1: `S1`, `S3`, `S4`;
- rank 2: `S2`;
- rank 3: `S7`;
- rank 4: `S9`;
- rank 5: `S8`;
- rank 6: `S11`;
- rank 7: `S12`;
- rank 8: `S10`;
- rank 9: `S13`.

For all 28 dependency-edge rows:

- `CONSUMER_RANK > CONSUMED_RANK`: **28/28**;
- self edges: **0**;
- future/equal-rank edges: **0**;
- duplicate ordered pairs: **0**;
- rank-cell mismatches against the declared rank map: **0**.

The complete mechanically enumerated equal-rank pair set is exactly:

- `S1/S3`;
- `S1/S4`;
- `S3/S4`.

`TABLE-NONEDGES` contains exactly those three pairs and no extras.

Predicate/failure-code closure:

- predicates: **29**;
- failure-code rows: **29**;
- undefined predicate code references: **0**;
- orphan codes: **0**;
- many-to-one code mappings: **0**;
- duplicate code tokens: **0**;
- code rows with empty evaluation/reachability/branch cells: **0**.

Tier-1 closure:

- all 29 predicates are `MACHINE_REQUIRES_TIER1`;
- rows 1-18 collectively cover every predicate except aggregate `P22` and closure `P23`;
- row 19 designates `P22`;
- row 20 designates `P23`;
- `P22` is not present in rows 1-18;
- `P23` is not present in rows 1-18;
- P23's coverage domain explicitly excludes P23 itself;
- P22's conjunction domain is explicitly rows 1-18, excluding rows 19-21.

Therefore P22/P23 are non-recursive.

### Rejected wording challenge — not a finding

The §14.2 introduction says row 21's requirement is §8.7/I-9 rather than a §5.2 predicate and therefore
the row "names no predicate id". Row 21's **machine-check text** later cross-references `P7`/`P8` as
checks to re-run.

I attempted to treat that as a closure defect. It does not survive because the table's designated
`Prerequisite` cell for row 21 is the §8.7 re-verification requirement and contains no predicate id;
P7/P8 are explanatory cross-references inside the check procedure. More importantly, the normative P22
domain is fixed by row number to 1-18 and P23's coverage result is unchanged whether those explanatory
cross-references are lexically counted or not. It creates no missing coverage, recursion or execution
authority.

No finding recorded.

### Stale-structure / placeholder / reference checks

- live `S5` nodes: **0**;
- live `S6` nodes: **0**;
- live OD-1(a) selector/fallback: **0**;
- live historical-B1 predicate/gate: **0**;
- `TODO` outside V-20's own token-declaration row: **0**;
- `TBD` outside V-20's own token-declaration row: **0**;
- `FIXME` outside V-20's own token-declaration row: **0**;
- `XXX` outside V-20's own token-declaration row: **0**;
- empty headings: **0**;
- undeclared `TABLE-*` references: **0**;
- undefined `P*` references: **0**;
- undefined `V-*` references: **0**.

The only numeric section references that do not name a local Revision-12 heading are explicitly qualified
C² cross-references: C² §28, §11.5 and §15.3. They are not stale local references.

All candidate-lineage repository paths explicitly cited by the Revision-12 specification and extracted as
`docs/`, `src/` or `scripts/` references resolved at the frozen candidate. The owner-decision path
was intentionally excluded from candidate-lineage resolution and resolved at its separately pinned commit.

## 9. Target G — P19 / P20

### P19

Exactly four reference classes are declared:

1. `PATH_REFERENCE`;
2. `FILE_BLOB_REFERENCE`;
3. `COMMIT_OBJECT_REFERENCE`;
4. `AUTHORITY_DESIGN_RECORD_REFERENCE`.

Arm (d) resolves the successor design record only through the future verifier-derived six-element authority
tuple. The separately pinned owner/reviewer objects used for candidate review are not reclassified as
future P19(d) controller authority.

### P20

Exactly two retention modes are declared:

- Mode A: `RETAINED_OBJECT`;
- Mode B: `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`.

The authority design record is explicitly ordinary Mode A. There is no producer/runtime retention-mode
selector.

The complete Mode-B key set contains exactly:

1. `requirements_blob_sha256`;
2. `cms_signature_blob_sha256`.

The all-zero unbound special-slot states are explicitly outside the recorded-evidence-value domain and do
not create a third mode.

**Result:** `P19_CLASS_COUNT=4`; `P20_MODE_COUNT=2`.

## 10. Findings

No challenged claim produced a material, nonblocking or architecture-decision finding.

- `MATERIAL_FINDINGS = NONE`
- `NONBLOCKING_FINDINGS = NONE`
- `ARCHITECTURE_DECISION_FINDINGS = NONE`

## 11. Lane conclusion

Revision 12 survives this lane's attempts to falsify formal successor authority/supersession, owner-decision
incorporation, canonical ruling projection, phase-correct authority resolution, C² compatibility,
P19/P20 structure, graph/count/predicate/code/Tier-1 closure and static internal-reference integrity.

This is a **review verdict only**. It does not approve implementation, runtime policy, build/sign,
Generation B, live Stage B, provider/model activity, protected/archive-media execution or Gate promotion.

`LANE_VERDICT = PASS`
`FORMAL_SUPERSESSION_CLOSED = YES`
`CANONICAL_PROJECTION_CLOSED = YES`
`AUTHORITY_PHASE_SEPARATION_CLOSED = YES`
`OWNER_DECISION_FIDELITY = YES`
`C2_AMENDMENT_REQUIRED = NO`
