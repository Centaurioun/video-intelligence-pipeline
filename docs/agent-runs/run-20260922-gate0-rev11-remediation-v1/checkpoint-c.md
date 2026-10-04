# Gate-0 Revision-11 Remediation — Checkpoint C / Six-Cycle Verification

**Run:** `run-20260922-gate0-rev11-remediation-v1`  
**Role:** `G0_REV11_REMEDIATION_AUTHOR`  
**Verified specification blob:** `5808c520de1dbdd7a8823381abe1ce98b1cb7752`  
**Verified successor-ruling blob:** `699fa924bdd9a5a229b44e96e7c9d56aa5728958`  
**Parent checkpoint:** `be2b1f46c0e5b4fdf13f00ab42ad8daf7c6debbc`

This is author-side verification evidence, not independent certification.

## 1. FACTUAL cycle

Fresh repository resolution at Checkpoint C:

| Object | Required blob/ref | Fresh result |
|---|---|---|
| canonical contracts | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | MATCH |
| C² rev-6 | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | MATCH |
| frozen C²-v3 plan | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | MATCH |
| frozen recovery Evidence-DAG plan | `827ad4e19f56812562dc93376a36f33204800a8d` | MATCH |
| historical recovery design | `1454b4649872905ef49d12191ddfaf6e96d0481d` | MATCH |
| root ruling | `8259d48aac1bac40878a5288fc70e95f353431ac` | MATCH |
| B+D1 ruling | `82f035fbe45f4af99a72174b7af7bdb54609789e` | MATCH |
| Revision-8 convergence ruling | `9570052f5b3af5a180f13bbdcd1dc246566e2c1d` | MATCH |
| failed Revision-10 ruling | `92d16cfdcb3bf72eb701a51c09c7cbbc5104830b` | MATCH |
| RR10-1 memo | `1ff8e932f5a68270c6256304c4620dce862dd2e4` | MATCH |
| RR10-2 memo | `88f85a9ee96e64b1f610bd3f4e44e20a0422abec` | MATCH |
| RR10-3 memo | `e359352fa5bd45c514d16d523f45e0cb54ffc1b8` | MATCH |
| moderator convergence | `8003799e84682e11945b48dd6c2ad7d350c4d59c` | MATCH |
| current Rev-11 spec | `5808c520de1dbdd7a8823381abe1ce98b1cb7752` | MATCH |
| current Rev-11 ruling | `699fa924bdd9a5a229b44e96e7c9d56aa5728958` | MATCH |

Mutable refs remained outside this branch:

- canonical `main`: `12e3b199591511f46c9e885008ad69237f462fb7`;
- Gate-0 controller: `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

The candidate branch is based exactly on failed Revision-10 subject
`47f4456ef813c081f26297237a0801358b5da7fe`. Its diff through Checkpoint B contains only:

- the recovery Evidence-DAG specification;
- the new Revision-11 successor ruling;
- this run's checkpoint evidence.

No `src/`, `scripts/`, `tests/`, `schemas/`, implementation plan, historical ruling, reviewer memo,
moderator record, canonical handoff, `main`, or Gate-0 controller path/ref was mutated.

## 2. CONSISTENCY cycle

### 2.1 Formal authority

The new ruling mechanically contains:

- its own `decision_record_id`;
- `record_class=DESIGN_AUTHORITY_RECORD`;
- explicit owner/user-delegated design/specification `authority`;
- `authority_evidence_class=DURABLY_RECORDED_DESIGN_DECISION+REPOSITORY_RESOLVABLE`;
- `supersedes=GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`;
- `cryptographic_owner_attestation_claimed=false`.

The root ruling's authority is direct owner delegation for repository-local design decisions. The
Revision-11 record explicitly states the same repository-local design authority class, scoped more
narrowly to architecture/specification convergence; it is therefore not a lower authority class.

The failed Revision-10 ruling remains byte-unchanged historical evidence.

### 2.2 Review-time versus future authority

The specification separates:

1. candidate/review-time resolution of candidate-lineage ruling/predecessor blobs; from
2. future post-approval/post-integration derivation of `base_controller_commit` and
   `commit_id:repository_path`.

V-21 is `DOCUMENT_CHECK`, not `MACHINE_AVAILABLE_NOW`. The current pre-integration controller is
explicitly not claimed to contain the Revision-11 ruling.

### 2.3 S1 / P7 / P25 coherence

- S1 owner is `verifier`.
- N2 derives dependency membership/cardinality/order before S1 freeze under
  `VERIFIER_DERIVED_DEPENDENCY_INVENTORY_V1`.
- P25 binds S1 population/order to that derivation and preserves raw-discovery/personal-path prohibition.
- P7 consumes exact verifier-produced S1 and uses type-strict semantic policy equality.
- Later audit reconstructs from retained S1/S8 and explicitly refuses a historical host-reobservation
  claim.

### 2.4 Internal-reference / placeholder closure

The unresolved local-section-reference set is exactly
`{11.5, 15.3, 28}`, byte-for-byte the same set derived from failed Revision 10. These are existing
explicit external C² references; Revision 11 introduced no new unresolved local reference.

After excluding V-20's own token-declaration cells:

- `TODO=0`;
- `TBD=0`;
- `FIXME=0`;
- `XXX=0`;
- empty headings = 0.

The strings `od_1_reading` and `retention_mode` occur only in explicit anti-selector/absence prose, not
as artifact/schema fields.

## 3. CONTRACT cycle

Base-vs-Revision-11 comparison showed the complete predicate rows for:

- P3a;
- P3b;
- P4;
- P19;
- P20

are byte-identical.

Therefore their truth conditions were not silently weakened or rewritten.

The complete signed application remains transient through N5 and prohibited from tracked retention.
The artifact-node model still contains no complete-signed-application evidence node.

Mechanically re-derived structural counts:

| Quantity | Derived |
|---|---:|
| nodes | 12 |
| conditional nodes | 0 |
| stages | 9 |
| sub-stages | 5 |
| rank groups | 10 |
| dependency edges | 28 |
| declared non-edges | 3 |
| predicates | 29 |
| failure codes | 29 |
| verification checks | 21 |
| Tier-1 rows | 21 |
| load-bearing tables | 8 |
| P19 reference classes | 4 |
| P20 retention modes | 2 |
| Mode-B keys | 2 |

These match every declared §3.3 count applicable to that table/set.

Graph mechanics:

- invalid rank-order edges = 0;
- self edges = 0;
- future/equal-rank dependency edges = 0;
- duplicate ordered edges = 0;
- equal-rank unordered pairs = exactly
  `{S1—S3, S1—S4, S3—S4}`;
- declared non-edge set equals that set exactly;
- missing/extra/duplicate non-edges = 0.

Predicate ↔ code closure:

- missing failure code = 0;
- orphan failure code = 0;
- duplicate code row = 0;
- multiple predicates sharing one code = 0.

Tier-1 closure:

- uncovered predicate ids = 0;
- P22 names rows 1–18 and excludes aggregate/closure rows from its domain;
- P23 explicitly excludes P23 from its own coverage domain;
- Tier-1 row 19 names P22;
- Tier-1 row 20 names P23;
- recursion defect = 0.

P19 remains four reference classes. P20 remains exactly Mode A / Mode B. Mode B remains exactly:
`requirements_blob_sha256` and `cms_signature_blob_sha256`.

## 4. EXPERIMENTAL VALIDITY cycle

Three evidence phases remain separate:

1. **test-oracle capability evidence** — same production boundary/call site/post-return code with only leaf
   measurement substitution; proves implementation capability only;
2. **generation event evidence** — future actual N4a/N4b/N5 evidence, not created by this authoring turn;
3. **later retained audit** — re-evaluates only retained S1/S8/S9/etc. and never claims to re-observe the
   historical host-discovery or N5 event.

A sentinel PASS cannot be promoted to Generation-B event evidence.

## 5. PROVENANCE / SAFETY cycle

Required adversarial cases are explicit and fail closed at the future Tier-1 contract:

| Attack / falsifier | Candidate closure |
|---|---|
| production/test path split | row 5 mutation must fail |
| post-measurement recomputation | row 5 mutation must fail |
| alternate scalar helper/source | row 5 mutation must fail |
| hidden oracle CLI selector | production activation-surface scan |
| hidden oracle environment selector | production activation-surface scan |
| build/runtime-adapter selector | production activation-surface scan |
| production feature/config selector | production activation-surface scan |
| duplicate/current capability copy | one-shot falsifier |
| second consumption after success | one-shot falsifier |
| stale duplicate after original consumption | one-shot falsifier |
| producer-added valid dependency index | row 18 fail |
| missing dependency index | row 18 fail |
| reordered dependency entries | row 18 fail |
| duplicate dependency entry | row 18 fail |
| 1,000-entry producer expansion | row 18 fail |
| producer dependency proposal differs from verifier derivation | row 18 fail |
| Boolean true replaced by numeric 1 | row 7 type-strict fail |
| array/scalar or other wrong plist type | row 7 type-strict fail |
| historical B1 resurrected as live gate | absent from predicate/code/Tier-1 literal gate surfaces |
| candidate/reviewer ref substituted for future controller | §§7.2/7.3, V-19/V-21 fail |

Historical B1 literal does not occur in `TABLE-PREDICATES`, `TABLE-CODES`, or
`TABLE-TIER1-GATE`. The historical codes
`BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` and `BASELINE_ANCHOR_NOT_APPLIED` are absent.
S5/S6 node rows are absent.

No raw host-discovery bytes/digest/fingerprint are newly retained. No new DAG node or witness was created.

## 6. C² / authority conflict check

C² rev-6 blob
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0` §28 requires, where applicable, byte-identical rendered
entitlement policy from the unchanged renderer with no mode input and no network-entitlement widening.
Revision 11 preserves same-S1 / unchanged-renderer reproducibility and does not reinterpret §28 as a
historical-B1 cross-generation literal requirement.

A direct C² scan found no historical B1 literal in the governing C² blob.

`C2_AMENDMENT_REQUIRED=NO`.

No new authority/C² contradiction was found.

## 7. HANDOFF / CONVERGENCE cycle

| Review finding | Author disposition |
|---|---|
| `RR10-1-F01` | `CLOSED_IN_CANDIDATE` |
| `RR10-1-NB01` | `CLOSED_IN_CANDIDATE` |
| `RR10-2-F01` | `CLOSED_IN_CANDIDATE` |
| `RR10-2-F02` | `CLOSED_IN_CANDIDATE` |
| `RR10-2-NB01` | `CLOSED_IN_CANDIDATE` |
| `RR10-3-F01` | `CLOSED_IN_CANDIDATE` |
| `RR10-3-NB-01` | `CLOSED_IN_CANDIDATE` |
| `RR10-3-NB-02` | `CLOSED_IN_CANDIDATE` — by explicit frozen-plan non-mutation |

No finding requires `NEEDS_NEW_OWNER_DECISION` on author-side evidence.

## 8. Checkpoint disposition

`CHECKPOINT_C_READY_FOR_COMMIT=YES`

`C2_AMENDMENT_REQUIRED=NO`  
`OD1_SUCCESSOR=OD_1_B_ONLY`  
`HISTORICAL_B1_FUTURE_PASS_CONDITION=NO`

No success claim beyond author-side candidate consistency is made. Independent Revision-11 review remains
required.
