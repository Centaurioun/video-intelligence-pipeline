# Revision-8 Spec Edit Slice 2 — Verification Memo

**Run:** `run-20260922-gate0-evidence-dag-spec-revision8`  
**Slice:** `REV8 SPEC EDIT SLICE 2 — GRAPH + N4A/N4B BOUNDARY + S9 SCHEMA + RETENTION MECHANICS`  
**Branch:** `chatgpt/gate0-evidence-dag-spec-revision8-v1`  
**Starting head:** `ab865f292e41d88da7f779c36e0e90a7b5eb2516`  
**Final spec-correction head:** `b3afb20c7cebd48b2dab9eab7211b614ce11eaf0`

## 1. Spec identity

- old Revision-8 draft spec blob: `1b486ec36bb443a4ecbdd505179d6526bd14c752`
- new Revision-8 draft spec blob: `c46d9f8db52282aae166efbe82bfd79a093dd5bb`
- implementation-plan blob before/after: `827ad4e19f56812562dc93376a36f33204800a8d`
- canonical `main` observed during verification: `12e3b199591511f46c9e885008ad69237f462fb7`

Revision 8 remains **unfrozen** and **uncertified**.

## 2. Slice-local verification

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | no node added | `PASS` | node ID sequence remains `S0,S1,S2,S3,S4,S7,S9,S8,S11,S12,S10,S13` |
| 2 | node count remains 12 | `PASS` | mechanically counted 12 rows in `TABLE-NODES` |
| 3 | exactly one edge added | `PASS` | rows 1–28 are byte-identical to the starting spec; only row 29 is new |
| 4 | edge count is 29 | `PASS` | mechanically counted 29 rows in `TABLE-EDGES`; §3.3 echo is 29 |
| 5 | existing edge rows 1–28 retain identities/contents | `PASS` | byte-for-byte comparison passed |
| 6 | rank validity passes | `PASS` | every edge satisfies recorded ranks and `consumed_rank < consumer_rank`; new edge is `1 < 4` |
| 7 | no cycle introduced | `PASS` | graph traversal over all 12 nodes / 29 edges found no cycle |
| 8 | S9 primitive schema has exactly five approved fields | `PASS` | `format`, `renderer_input_sha256`, `renderer_input_octets`, `signer_entitlements_sha256`, `signer_entitlements_octets` |
| 9 | no unauthorized sixth primitive field | `PASS` | closed schema row count is exactly five and text explicitly forbids a sixth field |
| 10 | no B self-reference introduced | `PASS` | primitive forbids `B` commit SHA, `B` tree SHA, and `identity.json` blob id; all five fields are known pre-`B` |
| 11 | stale manifest-size claims not retained as current Revision-8 measurements | `PASS` | §8.3 retains members 1–7 total `264,342`; revised `identity.json` and aggregate total are `NOT_OBSERVED`; stale 759 / 265,101 claims are absent |
| 12 | N4a/N4b wording respects event timing | `PASS` | N4a contemporaneously measures/passes the same immutable S1/S2 objects; N4b serializes already-measured values before `B` and does not re-measure to fabricate event evidence |
| 13 | two N4a digests are Mode A | `PASS` | `renderer_input_sha256` resolves to exact S1 in S7; `signer_entitlements_sha256` resolves to exact S2 in S7 |
| 14 | Mode B membership remains exactly two | `PASS` | only `requirements_blob_sha256` and `cms_signature_blob_sha256` |
| 15 | P19 classes remain unchanged | `PASS` | §9.4 byte-identical to starting spec; no new reference class |
| 16 | privacy rules are not widened | `PASS` | §12 byte-identical; §8.3 retains explicit **No personal value** guard; primitive excludes certificate identity and team-id convenience field |
| 17 | §5 predicates unchanged | `PASS` | entire §5 byte-identical |
| 18 | §13 failure-code table unchanged | `PASS` | entire §13 byte-identical; N4 only references existing failure codes |
| 19 | §14 Tier-1 unchanged | `PASS` | entire §14 byte-identical |
| 20 | §15 verification-check table unchanged | `PASS` | entire §15 byte-identical |
| 21 | implementation plan unchanged | `PASS` | blob remains `827ad4e19f56812562dc93376a36f33204800a8d` |

## 3. Additional bounded checks

- `S1` now names `S9` as the N4a renderer-handoff commitment consumer.
- `S9` remains verifier-owned, created at N4b, rank 4, commit B; `S10` remains forward-only home for B commit/tree/member identities.
- `TABLE-EDGES` row 29 is exactly `S9 ⟸ S1 / RECORDS_IDENTITY`, consumer rank 4, consumed rank 1, PASS.
- No `S9 ⟸ S3` edge exists.
- N4a rejects producer/build-script/runtime-adapter/caller-path/scratch/ledger/predicate-result sourcing and fails closed on an uncontrolled mutable-path / TOCTOU window using existing failure semantics.
- N5 is not described as retrospective proof of the historical N4a handoff.
- Later re-verification is explicitly limited to recomputation against durable contemporaneous verifier commitments plus exact S1/S2 preimages retained in S7; it is not physical re-observation of N4a.
- `MEASUREMENT_ONLY_DIGEST_KEYS` remains the same closed two-member set.
- §17 table directory remains byte-identical.

## 4. Slice disposition

```
REV8_SPEC_EDIT_SLICE_2                         = PASS
GRAPH_NODE_COUNT                               = PASS
GRAPH_EDGE_COUNT_29                            = PASS
RANK_ACYCLICITY                                = PASS
N4A_N4B_BOUNDARY_LAW                           = PASS
S9_PRIMITIVE_SCHEMA                            = PASS
SELF_REFERENCE_GUARD                           = PASS
RETENTION_MODE_A_BINDING                       = PASS
MODE_B_MEMBERSHIP_UNCHANGED                    = PASS
P19_CLASSES_UNCHANGED                          = PASS
SIZE_CLAIM_HONESTY                             = PASS
NO_PREDICATE_TIER1_VERIFICATION_TABLE_CHANGE   = PASS
REVISION8_FROZEN                               = NO
IMPLEMENTATION_PLAN_EDITED                     = NO
```

This memo verifies only the bounded Slice-2 edit. It is not independent Revision-8 certification, does not
freeze the specification, and authorizes no implementation, build/sign, Generation-B, live Stage-B,
runtime-policy, provider/model, or Gate-promotion action.
