# Revision-10 Successor — Six-Cycle Verification / Checkpoint C

**Run:** `run-20260922-gate0-rev10-successor-v1`  
**Checkpoint:** `C`  
**Role:** `G0_REV10_SUCCESSOR_AUTHOR`  
**Spec candidate blob:** `db5318cfae6675195e27493e95c7b54dc66b0986`  
**Successor ruling blob:** `92d16cfdcb3bf72eb701a51c09c7cbbc5104830b`

This is author-side static verification, **not independent certification**. No implementation, build/sign,
Generation B, live Stage B, provider/model activity, protected/archive-media processing, runtime policy
approval, Gate promotion, canonical-main write or controller write occurred.

## Cycle 1 — FACTUAL

Fresh repository facts used by the author:

- branch base is exactly `44efd6276193590f21ad17620ed8e33111ee579a`;
- failed Revision-9 spec blob at that subject remains
  `b241a73a80a51ab2bc477dae0730e62beaf8c65f`;
- certified Revision-7 subject/spec remain
  `9c9d1f7e63b7015cf628aadfd493210a430c02f7` /
  `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`;
- RR9-1/2/3 memo blobs remain respectively
  `6ff39a4883e0bc7a3a63152380bfab569b43492a`,
  `6a10d524a4a5173b2ff87e6e71bc37cd21904876`,
  `bd35a31e28cbafe7051a22edbe1b03ab330e6c6a`;
- moderator direction remains blob
  `ecef25c11ab0dd50fc2688626087b6588752ce9e`;
- historical B+D1 ruling remains
  `82f035fbe45f4af99a72174b7af7bdb54609789e`;
- Revision-8 convergence ruling remains
  `9570052f5b3af5a180f13bbdcd1dc246566e2c1d`;
- C² rev-6 remains `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`;
- frozen recovery implementation plan remains
  `827ad4e19f56812562dc93376a36f33204800a8d`;
- canonical `main` remained
  `12e3b199591511f46c9e885008ad69237f462fb7` at the latest checkpoint read;
- Gate-0 controller remained
  `246bc4abadbc74a7ff0690cd45b7b606c5354bbc` at the latest checkpoint read.

Fresh count derivation from the final candidate:

| Surface | Count |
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
| Tier-1 rows | 21 |
| verification checks | 21 |
| load-bearing table-directory rows | 8 |

The ten rank groups were re-derived from §4.3's complete prose rank-set
`0:S0; 1:S1,S3,S4; 2:S2; 3:S7; 4:S9; 5:S8; 6:S11; 7:S12; 8:S10; 9:S13`.
All 28 edge rows satisfy strict consumer-rank > consumed-rank; no self-edge or duplicate ordered pair was
found.

## Cycle 2 — CONSISTENCY

- `TABLE-PREDICATES` and `TABLE-CODES` remain 29↔29 with exact one-to-one mapping: no missing,
  orphan or many-to-one failure code.
- Every predicate id is named by the Tier-1 table; uncovered set = empty.
- P22/P23 remain phase-aware and non-recursive.
- Old live baseline failure-code tokens have zero occurrences:
  `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` and `BASELINE_ANCHOR_NOT_APPLIED`.
- Live phrases `B1 is unconditional`, `B1 remains mandatory` and `B1 retained and mandatory` have
  zero occurrences. Remaining B1/OD-1(a) text is explicitly historical, superseded, prohibited-selector
  or no-fallback context.
- P7 is the independent verifier-derived exact key/value policy-closure predicate; P9 is its S11
  application/result record. S11 is not primitive evidence.
- The stale Revision-9 P7→§10.3 reference defect is eliminated: §10.3 now actually defines
  `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`.
- All eleven canonical S1 role families are present: eight fixed read roles, output, tool dependency
  indexed roles and Python dependency indexed roles. Fixed roles are required; both dependency list
  fields are required and may be empty; each present list member has exactly the consumed-order indexed
  canonical role.
- P19 has exactly four reference classes; P20 remains exactly two modes.
- Placeholder scan outside V-20's own declaration found zero `TODO`, `TBD`, `FIXME` or `XXX`.
- Concrete personal username/home-prefix occurrences in the candidate are zero; the tracked memo uses only class/placeholder terminology and does not transcribe a concrete personal value.

## Cycle 3 — CONTRACT

- P3a truth remains: renderer consumed exact frozen S1 and nothing else.
- P3b truth remains and is made value-closed: effective write root is exactly the canonical
  `roots.output` role and agrees with S3 declaration/provenance.
- P4 truth remains: signer consumed exact S2 byte-for-byte and the required P3a binding holds.
- P14/P15 remain load-bearing deterministic renderer byte-reproducibility / non-vacuity checks.
- P8 still retains exact S8 bytes and requires semantic equality with the embedded signed entitlement
  payload.
- Full signed-application tracked retention remains prohibited.
- P19 remains four classes; P20 remains two modes; P17 digest remains ordinary Mode-A evidence.
- Runtime policy remains a separate future pre-execution artifact.
- No source-media mutation or protected/archive execution is implied or authorized.
- No implementation-plan authority is widened; the frozen plan is byte-unchanged.

## Cycle 4 — EXPERIMENTAL VALIDITY

Production and test evidence are separated mechanically.

**Production:** exactly one verifier-owned N4a measure-and-handoff boundary owns both exact S1 and exact S2
handoffs in one invocation. For each handoff it binds the measurement operation's returned digest/octet
pair directly into invocation-private continuity state and passes the same immutable object onward. Only
after both governed handoffs does that same boundary construct the one opaque single-use continuity
capability, solely from those two already-bound return pairs.

**Tier-1 test-only capability evidence:** an internal measurement oracle returns deliberately
non-content-derived, per-invocation-unique sentinels while preserving the exact handoff-object control
path. The test requires those exact sentinels to reach N4b serialization and actual S1/S2 recomputation to
differ/fail. Replay, forged capability, alternate scalar API and producer/build/runtime-adapter sourcing
also fail. The oracle is not Generation-B configuration, runtime policy, retained evidence, a primitive
field/node/nonce/witness or evidence that a future N4a event occurred.

**Later audit:** retained S9 primitive + parent-S7 preimages permit arithmetic re-evaluation only. That is
not a physical re-observation of historical N4a/N5.

## Cycle 5 — PROVENANCE / SAFETY falsification

| Attack / ambiguity | Revision-10 disposition |
|---|---|
| same-value recomputation wrapped in fresh capability | **FAILS CLOSED** — Tier-1 sentinel oracle makes measurement-return origin distinguishable from content equality; production capability is constructed only from bound operation returns |
| fresh-wrapper / prior-invocation replay | **FAILS CLOSED** — single-use invocation-private capability; explicit replay test |
| forged handle | **FAILS CLOSED** — no public/production scalar constructor/API; explicit forged-capability test |
| alternate scalar-input API | **FAILS CLOSED** — production N4b accepts only opaque capability; Tier-1 asserts alternate API absence/refusal |
| producer/build/runtime-adapter value sourcing | **FAILS CLOSED** — prohibited by N4a/N4b contract and falsified in Tier-1 |
| arbitrary different path inside generation root | **FAILS CLOSED** — S1 role equality under P7/P25; root-descendancy alone is insufficient |
| broader ancestor / wildcard-equivalent widening | **FAILS CLOSED** — exact canonical role/value closure |
| producer alias / symlink escape | **FAILS CLOSED** — pre-S1 materialization and P25 exact role checks |
| raw discovery bytes/digest/fingerprint | **FAILS CLOSED** — P25/§12.3; no tracked raw-discovery form |
| silent historical-B1 resurrection | **FAILS CLOSED BY DESIGN** — no live B1 predicate/code/Tier-1 gate or baseline selector; current security token is repository-resolvable |
| runtime OD-1(a)/(b) selection | **UNREPRESENTABLE** — `OD_1_B_ONLY` is design-time fixed; no runtime selector/fallback |
| arm-(d) reviewer/sibling/later-ref substitution | **FAILS CLOSED** — `commit_id=base_controller_commit`, exact controller freeze plus deterministic `strict_ancestry`, exact commit:path/blob/P17 digest |

## Cycle 6 — HANDOFF / CONVERGENCE

| Finding | Author-side closure state | Candidate mechanism |
|---|---|---|
| RR9-2-F01 | `CLOSED_IN_CANDIDATE` | exact-one production boundary + direct measurement-return binding + test-only non-content sentinel origin oracle |
| RR9-2-F02 | `CLOSED_IN_CANDIDATE` | old B1 reference removed; current §10.3 is the actual policy-closure definition |
| RR9-3-AD-01 | `CLOSED_IN_CANDIDATE` | OD-1(b)-only + historical B1 preserved/superseded + generation-specific verifier-derived exact key/value closure |
| RR9-3-NB-01 | `CLOSED_IN_CANDIDATE` | deterministic arm-(d) `commit_id`, `strict_ancestry`, commit:path/blob and P17 Mode-A byte digest |

## C² compatibility result

`C2_AMENDMENT_REQUIRED = NO`.

C² rev-6 defines neither B1 nor the historical B1 literal. Its §28 requires the unchanged renderer,
generation-local byte-identical rendered policy where applicable, preserved signing/bundle/designated-
requirement form and no network-entitlement widening. Revision 10 preserves exact same-S1 rendering and
signer/payload binding plus independently derived exact generation-specific key/value closure. It does not
assert cross-generation equality to one historical S8 literal.

## Checkpoint-C conclusion

All four targeted-review successor items are `CLOSED_IN_CANDIDATE` on the author side. This author-side
result is **not certification** and does not approve implementation or runtime execution. The next durable
step is author-final verification followed by an independent review subject freeze.
