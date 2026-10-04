# Revision-8 Author Final Verification

**Run:** `run-20260922-gate0-evidence-dag-spec-revision8`  
**Role:** Revision-8 specification author; **not** independent certifier  
**Branch:** `chatgpt/gate0-evidence-dag-spec-revision8-v1`

## 1. Starting subject and final author edit

- starting head: `d0ab50225db71d72774d6e0647c3b003dd362e43`
- starting Revision-8 draft spec blob: `c46d9f8db52282aae166efbe82bfd79a093dd5bb`
- Slice-3 / final spec-correction commit: `04716665ceadd75c802d0833027c60aeb5fd74f0`
- final author-verified spec blob: `db7436be7e538fb2d1dc401db900109567c45cd7`
- Gate-0 controller base: `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- certified Revision-7 predecessor: commit `9c9d1f7e63b7015cf628aadfd493210a430c02f7`, spec blob `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`
- successor design authority: `docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`
- approved amendment: `G0-N4A-OPTION-B-D1`
- implementation-plan blob before/after author work: `827ad4e19f56812562dc93376a36f33204800a8d`
- canonical `main` observed during verification: `12e3b199591511f46c9e885008ad69237f462fb7`

Revision 8 is **not independently certified** by this memo. No implementation, build/sign, live Stage B,
provider/model call, runtime policy, Gate promotion, or canonical-main mutation was authorized or executed.

## 2. Slice-3 semantic edit

`PASS`.

The final semantic edit changed only the coupled Revision-8 surfaces required by B+D1 plus directly
dependent consistency prose:

- `P3a`: truth remains “renderer consumed frozen S1 and nothing else”; N4a contemporaneous measurement,
  N4b retention, and later repository-only S9+S7 recomputation are explicit; later verification is not
  described as physical re-observation or inferred from output equality.
- `P3b`: truth remains unique effective write-root agreement with S3; later verification first establishes
  P3a's exact-S1 binding, then parses S1 and compares S3 from the same S7. No `S9 ⟸ S3` edge or duplicate
  root field was introduced.
- `P4`: truth remains exact signer-handoff bytes equal frozen S2 plus the frozen-S1 renderer binding;
  later verification compares the S9 signer digest/octet count against exact S2 in S7 and requires P3a.
- `P17`: current successor design-record id/blob is recorded through the §2.2/§7.2 chain while preserving
  the predecessor relation and avoiding a producer-selectable branch.
- `P22`: rows 1–18 remain the conjunction; rows 2/4 are phase-aware without weakening the aggregate.
- `P23`: byte-identical to the Slice-2 starting subject.

Mechanically changed predicate rows relative to the Slice-2 starting subject:
`P3a, P3b, P4, P17, P22` only.

## 3. Tier-1 phase semantics

`PASS`.

- row 2 now separates **PRE-ENTRY CAPABILITY** from **GENERATION / LATER REPOSITORY** evidence.
- row 4 has the same phase split for the signer-input measurement boundary.
- row 19 preserves the row-1-through-row-18 conjunction while applying the correct row-2/4 arm for the
  phase being evaluated.
- row 21 is byte-identical to the Slice-2 starting subject and remains the existing structural S9
  re-measurement row.
- table cardinality remains 21.
- pre-entry capability success is explicitly prohibited from being reported as observation of a future N4a
  event.
- missing, malformed, mismatching or cross-generation S9/S7 evidence fails closed.

Mechanically changed Tier-1 rows relative to the Slice-2 starting subject: `2, 4, 19` only.

## 4. Verification-check surface

`PASS`.

- `V-10` now checks capability/event phase honesty.
- `V-12` explicitly includes the closed §8.2 `identity.json` /
  `n4a_boundary_primitive` schema and requires all five primitive fields to have named obligations /
  consumers.
- `V-18` retains the selector/retention-mode semantic scan and removes the stale statement that V-12 was
  “deliberately left unedited”; the semantic separation between field consumption and selector semantics is
  unchanged.
- `V-19` resolves the current successor authority chain and preserves runtime-policy separation.
- `V-21` statically resolves the current successor plus predecessor relation while preserving the four
  immutable authority-blob checks.
- verification-check cardinality remains 21.

Mechanically changed verification rows relative to the Slice-2 starting subject:
`V-10, V-12, V-18, V-19, V-21` only.

## 5. Whole-spec static consistency

`PASS`.

### Revision / authority

- current revision: `REVISION 8`;
- immediate predecessor: certified Revision 7 at
  `9c9d1f7e63b7015cf628aadfd493210a430c02f7` /
  `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`;
- current narrow successor ruling resolves and declares the preserved 2026-09-20 predecessor;
- repository-recorded owner approval contains `G0-N4A-OPTION-B-D1`;
- no cryptographic owner-attestation claim;
- no implementation/runtime authorization;
- spec self-identity rule preserved.

### Graph

Mechanically re-derived:

| Quantity | Actual | Declared | Result |
|---|---:|---:|---|
| Nodes | 12 | 12 | PASS |
| Conditional nodes | 0 | 0 | PASS |
| Stages | 9 | 9 | PASS |
| Sub-stages | 5 | 5 | PASS |
| Rank groups | 10 | 10 | PASS |
| Dependency edges | 29 | 29 | PASS |
| Declared non-edges | 3 | 3 | PASS |
| Predicates | 29 | 29 | PASS |
| Failure codes | 29 | 29 | PASS |
| Verification checks | 21 | 21 | PASS |
| Tier-1 rows | 21 | 21 | PASS |
| Machine-readable tables | 8 | 8 | PASS |

All 29 dependency edges satisfy `consumed_rank < consumer_rank`; there are no self edges, no duplicate
ordered pairs and no cycle. The equal-rank pair set is exactly
`{S1~S3, S1~S4, S3~S4}` and matches all three declared non-edges. There is no `S9 ⟸ S3` edge.

### S9 primitive

The closed `n4a_boundary_primitive` declares exactly:

1. `format`
2. `renderer_input_sha256`
3. `renderer_input_octets`
4. `signer_entitlements_sha256`
5. `signer_entitlements_octets`

No sixth field is declared. The schema explicitly forbids paths, scratch references,
destination/capability tokens, raw discovery or its fingerprint, certificate identity, standalone team-id
convenience fields, runtime-policy selectors, predicate-result booleans, B commit/tree SHA, and
`identity.json` blob id. All five primitive fields are known before B exists.

### Predicate / retention / privacy

- P3a/P3b/P4 truth conditions are preserved; only durable evidence sourcing and later re-verification are
  clarified.
- S1/S2 exact preimages remain retained in S7.
- `renderer_input_sha256` and `signer_entitlements_sha256` are ordinary P20 Mode-A retained-object
  evidence.
- `MEASUREMENT_ONLY_DIGEST_KEYS` remains exactly
  `requirements_blob_sha256` and `cms_signature_blob_sha256`.
- §9.4 / P19 retains the same four reference classes; no fifth class was introduced.
- no new retention mode was introduced.
- complete signed-app retention remains prohibited.
- no certificate identity, standalone team-id convenience field, raw-discovery value/fingerprint, or
  local personal-path value is introduced by the primitive.

### Predicate ↔ code / gate coverage

All 29 predicate rows map one-to-one to the 29 unique `TABLE-CODES` rows. Every
`MACHINE_REQUIRES_TIER1` predicate is named by the Tier-1 table; the table still has 21 rows.

### Stale-claim scan

No current Revision-8 claim remains for:

- dependency-edge echo `28`;
- a 759-byte revised `identity.json`;
- a 265,101-byte revised projection total;
- Revision 7 as the current revision;
- Revision-7 spec-writing base `a7cbe6ab…` as the current Revision-8 base;
- an “unfrozen” self-description that would become false after a forward-only candidate freeze;
- the old writing-plans terminal disposition;
- the obsolete V-18 statement that V-12 was deliberately unedited.

## 6. GR-02 / experimental-validity boundary

`PASS`.

Revision 8 now states explicitly that this authoring turn is static specification work and does not execute
N4a, N5, build/sign, live Stage B or Generation B. No authorized exact B1 S8 preimage is claimed as a
current runtime subject; no B1-`SATISFIED` N5 event is claimed; Tier-1 row 21 remains `NO` /
`NOT_OBSERVED`. A future exact S8 runtime subject becomes admissible only after separately authorized N5
execution and lawful S13 retention.

## 7. Six-Cycle author check

| Cycle | Result | Author-side finding |
|---|---|---|
| 1. FACTUAL | PASS | revision identity, predecessor blob, authority blobs, graph/schema counts and current spec blob were freshly re-derived/resolved |
| 2. CONSISTENCY | PASS | graph, predicate/code closure, Tier-1 coverage, phase semantics, authority chain and stale-cross-reference scan are internally coherent |
| 3. CONTRACT | PASS | B+D1 remains narrow within A′; no new node, P19 class, P20 mode, failure code or gate row; implementation/runtime authority remains absent |
| 4. EXPERIMENTAL VALIDITY | PASS | static/capability evidence is not promoted to N4a/N5 runtime evidence; GR-02 remains NOT_OBSERVED |
| 5. PROVENANCE / SAFETY | PASS | owner approval is repository-recorded but not cryptographically attested; privacy/minimal-projection and no-self-reference rules remain fail-closed |
| 6. HANDOFF / CONVERGENCE | PASS | one final spec blob is ready to be frozen as a single immutable candidate for fresh independent review; this author memo is not certification |

## 8. Residual findings

`FINDINGS = NONE`

## 9. Author disposition

```
REV8_AUTHOR_VERIFICATION = PASS
AUTHOR_DISPOSITION        = READY_FOR_INDEPENDENT_REV8_REVIEW
INDEPENDENT_CERTIFIED     = NO
IMPLEMENTATION_AUTHORIZED = NO
LIVE_STAGE_B_AUTHORIZED   = NO
```

This memo is author-side verification only. Independent Revision-8 review has **not** occurred.
