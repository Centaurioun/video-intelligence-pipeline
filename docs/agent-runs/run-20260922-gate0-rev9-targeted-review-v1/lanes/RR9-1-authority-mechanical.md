# RR9-1 Independent Review — Authority / Scope / Mechanical Closure

**Lane:** `RR9-1`  
**Role:** `AUTHORITY_SCOPE_MECHANICAL`  
**State:** `CHECKPOINT_IN_PROGRESS`  
**Review subject:** `44efd6276193590f21ad17620ed8e33111ee579a`  
**Review subject spec blob:** `b241a73a80a51ab2bc477dae0730e62beaf8c65f`  
**Branch:** `review/gate0-rev9-r1-authority-scope-v1`  
**Writable path:** this memo only.

This is an independent, review-only falsification lane. It does not implement, remediate, edit the
specification, edit either ruling, edit any implementation plan, build/sign, run Generation B, run live
Stage B, call a provider/model, process protected/archive media, approve a runtime policy, promote a Gate,
or integrate canonical `main`.

## 1. Frozen subject and provenance checkpoint

The branch was created from exactly
`44efd6276193590f21ad17620ed8e33111ee579a`. Before this checkpoint commit the branch head was re-read
and was exactly that SHA.

Repository reads independently reproduced these identities:

| Object | Derived identity | Checkpoint result |
|---|---|---|
| Revision-9 review subject specification | `b241a73a80a51ab2bc477dae0730e62beaf8c65f` | MATCH |
| Certified Revision-7 predecessor specification | `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` at `9c9d1f7e63b7015cf628aadfd493210a430c02f7` | MATCH |
| Failed Revision-8 predecessor specification | `db7436be7e538fb2d1dc401db900109567c45cd7` at `e70b46aa3607d8719f06eecb0828f53b066ace0d` | MATCH |
| Historical B+D1 ruling | `82f035fbe45f4af99a72174b7af7bdb54609789e` | MATCH |
| Revision-8 review-convergence successor ruling | `9570052f5b3af5a180f13bbdcd1dc246566e2c1d` | MATCH |
| Owner-delegated architecture direction | `8f1120cca42e3391219b0f221f540823f2a90700` at `94809512f5ff9f4d34d0869a3e25ad6efe75786d` | MATCH |
| Moderator candidate intake | `793d779e3ae9247b30ae8a5bbcaf2291bd979e2c` | MATCH |
| Frozen recovery implementation plan | `827ad4e19f56812562dc93376a36f33204800a8d` | MATCH |

The supplied moderator-intake commit token `5e06aa5718269d66a96a30222acb2f141604db0`
resolves unambiguously to the full repository commit
`5e06aa5718269d66a96a30222acb2f141604db0a`; the required intake blob matches. This is an input-ref
abbreviation issue, not a candidate defect.

The later candidate-freeze commit
`d350f984abcdbb3c63e2d8175bf00b4612430586` is one commit after the review subject and adds only the
candidate-freeze record. It is not substituted for the review subject.

The four immutable authorities named by the candidate's V-21 also re-resolve to the candidate-stated
blobs: `CANONICAL_CONTRACTS.md` = `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`; governing C² rev-6 =
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0`; frozen v3 plan rev-9 =
`f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`; historical recovery design =
`1454b4649872905ef49d12191ddfaf6e96d0481d`.

## 2. Authority / successor-ruling falsification checkpoint

The Revision-7 certification closeout independently records
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED`, `SPEC_CERTIFIED = YES`, four accepted certifier
lanes and a parent independent PASS. The Revision-8 convergence register preserves the Revision-8 subject
as a failed review subject with seven material blockers and explicitly states that independent Revision-8
certification did not occur.

The historical B+D1 ruling remains byte-identical at the required blob and limits its supersession to the
N4a boundary primitive and directly dependent specification semantics. The convergence successor ruling
limits its own supersession scope to AD-R8-01..03 and directly dependent remediation semantics, expressly
preserves both predecessor records, and leaves the 2026-09-20 root ruling governing unaffected decisions.

The convergence ruling accurately represents the three owner-delegated decisions inspected at their
frozen source:
- AD-R8-01: transient verifier-owned N4a signed application is the lawful event-time N5 `codesign`
  subject; durable B remains the privacy-reduced projection/identity anchor; exact S8 is retained for later
  repository-only audit.
- AD-R8-02: one deterministic verifier-materialized non-personal canonical execution-root contract is
  selected; producer/caller aliases and outside-root indirections are inadmissible.
- AD-R8-03: P19 remains four classes, P20 remains two modes, and P17 authority-record bytes/digest use
  existing arm (d) as ordinary Mode-A `RETAINED_OBJECT` evidence.

Neither the owner-delegated direction nor either successor ruling claims cryptographic owner attestation.
The current specification likewise explicitly rejects such a claim.

No circular/self-authorizing chain has been observed. The current specification points to repository
design authority; the convergence ruling points to the recorded owner delegation and bounded predecessor
rulings; the future runtime-policy artifact remains separately governed under `CANONICAL_CONTRACTS.md`.
The candidate, ruling and owner records all explicitly deny implementation authorization, implementation-
plan approval/execution, build/sign authorization, Generation-B execution, live Stage-B execution,
provider/model activity, protected-media execution, runtime-policy `ALLOW`, Gate promotion and
canonical-main integration.

The recovery implementation plan blob is byte-identical between failed Revision 8 and this review subject;
Revision-9 remediation did not modify or silently approve it.

## 3. CR-02 — stale-reference falsification checkpoint

- `N1` points to the verifier-derived authority tuple at §7.2.
- `P1` independently points to that same §7.2 tuple.
- DR-6 / `GENERATION_SCOPED_ONLY` points to §12.4 for its structural proof.
- §12.4 actually contains the declared schema/domain, predicate and branch inspection proof for absence of
  a `STANDING` execution vocabulary.
- A mechanical local-section-reference scan found no unresolved candidate-local section reference. The
  apparent `§6.3` occurrence is explicitly qualified as “predecessor design record §6.3” and is not a
  local reference.

Checkpoint result: no CR-02 defect reproduced.

## 4. CR-03 — S3 schema / consumer falsification checkpoint

The independently derived S3 census is coherent across the node row and §7 surfaces.

Verifier-derived/echo fields:
`base_controller_commit`, `applicable_spec_blob`, `applicable_plan_blob`, `design_record_blob`,
`decision_record_id`, `generation_identity`, `generation_ordinal`.

Producer-authored fields:
`argv`, declared output root, its closed-vocabulary provenance token, `execution_mode`,
`target_safety_validation_ref`.

Consumer closure reproduced:
- verifier-derived authority echoes → P1, with generation identity/separation additionally governed by P2;
- declared output root + provenance token → P3b;
- `execution_mode` + `target_safety_validation_ref` → P24 and Tier-1 row 17;
- `argv` → N2 exact recording plus S7 anchoring and P18a/P18b immutability;
- the specification explicitly states that P3a/P3b do **not** inspect `argv`;
- V-12 names the same `target_safety_validation_ref` and `argv` obligations rather than a fictitious
  P3a/P3b consumer.

Checkpoint result: no CR-03 field-census or consumer-closure defect reproduced.

## 5. CR-04 — V-20 falsification checkpoint

V-20 freezes exactly:

`UNFILLED_WORK_MARKER_TOKENS = {TODO, TBD, FIXME, XXX}`.

A literal scan over the exact candidate text, excluding the entire V-20 row, independently produced:

- `TODO`: 0
- `TBD`: 0
- `FIXME`: 0
- `XXX`: 0

A deterministic heading-body scan using V-20's own rule produced zero empty headings. No second
normative “unfilled-work marker token” vocabulary was found. Ordinary prose uses of “placeholder” for
privacy/example placeholders do not define a competing unfilled-work marker vocabulary.

Checkpoint result: no CR-04 defect reproduced.

## 6. Mechanical closure — independently derived

| Quantity | Derived |
|---|---:|
| Nodes | 12 |
| Conditional nodes | 0 |
| Stages | 9 |
| Sub-stages | 5 |
| Rank groups | 10 |
| Dependency edges | 28 |
| Declared non-edges | 3 |
| Predicates | 29 |
| Distinct failure codes | 29 |
| Verification checks | 21 |
| Tier-1 rows | 21 |
| Load-bearing tables | 8 |

Additional deterministic results:
- dependency graph: zero self edges, zero future/non-increasing-rank edges, zero rank-cell mismatches,
  zero duplicate ordered pairs;
- equal-rank unordered pairs are exactly `S1/S3`, `S1/S4`, `S3/S4`, all at rank 1, and
  `TABLE-NONEDGES` contains exactly those three;
- predicate IDs are unique; code rows are unique; 29 predicate rows map one-to-one to 29 code rows;
  zero unmapped predicates, zero orphan codes, zero many-to-one code mappings;
- all 29 predicates are named by the Tier-1 table's predicate-bearing rows; row 21 is intentionally the
  predicate-free retained-evidence re-measurement row;
- the §17 directory contains exactly the eight stable load-bearing table identities declared above.

The author's reported 28-edge value was not used as an expected answer; it was independently re-derived
from `TABLE-EDGES`.

## 7. Findings at checkpoint

No finding is recorded at this checkpoint.

- proposed `MATERIAL_BLOCKER`: NONE
- proposed `NONBLOCKING`: NONE
- proposed `NEEDS_ARCHITECTURE_DECISION`: NONE

Because there is no finding, the per-finding record schema is not instantiated.

## 8. Evidence discipline and checkpoint limit

All results above are static repository/document checks or Git object-identity checks. They are **not**
runtime evidence and are not promoted to `MEASURED` runtime facts. This lane does not claim that
Generation B, N5, a Mac runtime property, a live probe, a provider/model call, or protected-media
processing occurred.

This checkpoint is intentionally not the terminal lane verdict. A fresh final verification pass must
re-read branch ancestry, the frozen spec/ruling/plan blobs, the mechanical closure surfaces, V-20,
changed paths and canonical-main non-mutation before a terminal handoff is emitted.
