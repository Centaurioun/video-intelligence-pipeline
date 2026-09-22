# RR14-1 — Revision-14 authority / C² / mechanical independent review

**Lane:** `RR14-1`  
**Role:** `AUTHORITY_C2_MECHANICAL`  
**Review subject:** `0d7e093d3651ed6d8ea1ac241291c5e964792d35`  
**Required spec blob:** `71f20ebc9a20992396cd508d1ae555d991096b55`  
**Review branch:** `review/gate0-rev14-r1-authority-c2-v1`

This is a review-only record. It authorizes no implementation, remediation, profile-freeze measurement,
host/runtime scan, `otool`, `file`, Homebrew/pip activity, build/sign, Generation B, live Stage B,
provider/model activity, dependency download, protected-media activity, runtime-policy approval or Gate
promotion.

## 1. Scope and evidence method

I reviewed only the frozen Revision-14 subject and immutable repository objects needed to falsify its
authority, C², mechanical-closure, retention and frozen-plan claims. I did not trust author-derived counts.

Repository-object checks used exact commit/path/blob resolution where a tuple was declared; graph/table
counts were freshly derived from the required Revision-14 spec blob itself. No host-specific evidence was
generated or inferred.

## 2. Frozen subject and immutable-object verification

The review subject exists at exactly
`0d7e093d3651ed6d8ea1ac241291c5e964792d35`. Its merge base against the declared Revision-13 author base
is exactly `7360cfb98c619eb21850405c3da613906a595c0a`; the subject is seven commits ahead and zero behind that
base. The subject resolves the governed specification to exactly
`71f20ebc9a20992396cd508d1ae555d991096b55`.

The required Revision-14 ruling resolves to exactly
`1d7ec387334edd8878aef887d75233bb7456586e`. The frozen recovery plan resolves to exactly
`827ad4e19f56812562dc93376a36f33204800a8d`. Governing C² rev-6 resolves to exactly
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0`.

The moderator intake independently resolves at its pinned tuple:
`8c1fb5fb80ec1799f58dd734824602ed4534d48c` /
`docs/agent-runs/run-20260922-gate0-rev14-independent-review-v1/moderator-intake.md` /
`2e22fb15b25fbb9acbfe36857a0a96c0ea2037bf`.

The later freeze-record commit
`bdcb7b944a051646fbb02df77c6255788a41061d` is one commit after the review subject, with merge base
exactly equal to the review subject and exactly one added path:
`docs/agent-runs/run-20260922-gate0-rev14-remediation-v1/candidate-freeze.md`. It is therefore not used
as the review subject.

## 3. Target A — formal successor authority and canonical projection

### 3.1 Formal projection equality

I independently parsed the normative formal field table and the labelled canonical JSON projection from
the required ruling blob.

Derived result:

- formal field count: **60**;
- canonical JSON field count: **60**;
- formal-only fields: **0**;
- JSON-only fields: **0**;
- typed/value mismatches: **0**.

The check includes the decision-record identity/class/scope, authority and authority-evidence wording,
root supersession, bounded supersession scope, predecessor ruling tuple, governed-spec identity, all three
owner-decision tuples, all three architecture tokens, M1R availability/eligibility state, the empty optional
registry, and every negative authorization boolean. In particular, `optional_tool_seed_registry_v1`
projects as the empty array, while the authorization and C² flags project as booleans rather than strings.

### 3.2 Supersession protocol

The root ruling blob
`8259d48aac1bac40878a5288fc70e95f353431ac` §6 requires a successor to have its own
`decision_record_id`, name
`GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` in `supersedes`, carry design authority at
least equal to the root, and be repository-resolvable. Revision 14 satisfies those record-level
requirements and limits its supersession scope to
`REVISION_14_M1R_RUNTIME_CLOSURE_AND_RR13_DIRECTLY_DEPENDENT_CLOSURE_PROVISIONS_ONLY`.

I also attempted to falsify the historical OD-1/B1 transition rather than assuming that a later spec could
silently overturn the root. The owner-delegated moderator record blob
`ecef25c11ab0dd50fc2688626087b6588752ce9e` records the owner's explicit delegation of the necessary
architecture-resolution path and selects AD-R9-02, the OD-1(b)-only successor. The later Revision-11
successor ruling at blob `699fa924bdd9a5a229b44e96e7c9d56aa5728958` supplies the formal root
`supersedes` field and explicitly states an owner/user-delegated design-authority class at least equal to
the root. Revision 14 does not reopen or widen that settled transition; it preserves historical B1 only as
historical evidence and keeps it non-live for future Generation-B passing.

**Result:** `FORMAL_SUPERSESSION_CLOSED=YES`.  
**Result:** `CANONICAL_PROJECTION_CLOSED=YES`.

## 4. Target B — authority phase separation

Revision 14 has three non-interchangeable resolution phases:

1. candidate-lineage objects are resolved from the exact Revision-14 candidate tree;
2. owner/reviewer/moderator authority and review objects are separately pinned at immutable tuples;
3. future P19(d) authority exists only after independent review, later owner approval and integration, when
   the then-governing Gate-0 controller commit is frozen as `base_controller_commit`.

This is not merely prose separation. Comparison against the review subject shows all three owner-decision
commits and all four RR13 reviewer heads plus the RR13 moderator head are **diverged** from the candidate;
none is an ancestor substituted into the candidate lineage. The four reviewer branches merge-base at the
Revision-13 review subject; the owner/moderator objects remain separate repository branches/objects.

P19(d) fixes `commit_id = base_controller_commit` at the future integrated-controller evaluation and
explicitly excludes candidate, reviewer, moderator, owner-decision, sibling, mutable-worktree and
symbolic-latest refs. The current pre-integration controller is expressly not claimed to contain the
Revision-14 ruling.

**Result:** `AUTHORITY_PHASE_SEPARATION_CLOSED=YES`.

## 5. Target C — owner-decision fidelity

All three governing owner decisions independently resolve at their required immutable tuples with exact
blob equality:

| Decision | Required token / semantic boundary | Tuple result |
|---|---|---|
| Option A | `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1` — verifier-owned seeds plus deterministic static Mach-O closure | exact commit/path/blob match |
| A2R | `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1` — frozen native Python/lock and FFmpeg/FFprobe seed authority, S3/S4 echo-only, empty optional registry | exact commit/path/blob match |
| M1R | `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1` — permission-shaping Python native closure plus canonical Python/FFmpeg keg-root coherence | exact commit/path/blob match |

Revision 14 preserves
`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED` and
`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`. It contains no fabricated
profile digest/member count. A future profile-freeze measurement remains separately owner-authorized and a
later narrow owner-approved seed-profile record is still required before the measured values become
Generation-B authority. `OPTIONAL_TOOL_SEED_REGISTRY_V1` remains exactly empty.

I found no widening from the three owner decisions.

**Result:** `OWNER_DECISION_FIDELITY=YES`.

## 6. Target D — C² compatibility

C² rev-6 blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` §28 requires preservation of the
signing-identity policy, bundle-identifier policy, designated-requirement form, byte-identical rendered
entitlement policy from the unchanged renderer, and no outgoing/incoming network-entitlement widening.

I compared the Revision-13 predecessor spec blob
`5c9749a591640bdbb7fe5966b1724621a25f883c` to the Revision-14 spec on the C²-sensitive surfaces.
The complete P3a, P3b, P4, P11, P14, P15 and P24 rows are byte-identical between the two revisions.
The permitted/prohibited entitlement-key constants are unchanged. Revision 14 continues to state that the
renderer is unchanged, P14 is same-S1 byte reproducibility, the designated-requirement binding is preserved
at the code-signing layer, and no network entitlement is widened.

The Revision-14 changes mechanize verifier-derived S1 seed/native-closure eligibility and parser closure;
they do not change C² renderer behavior or the signing/bundle/designated-requirement/network policies.

**Fresh determination:** `C2_AMENDMENT_REQUIRED=NO`.

## 7. Target E — fresh mechanical derivation

The following values are freshly derived from the required Revision-14 spec blob, not copied from the
author verification or moderator intake:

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
| Tier-1 adversarial-matrix data-row count | **157** |
| load-bearing table count | 12 |
| P19 class count | 4 |
| P20 mode count | 2 |
| Mode-B key count | 2 |

Additional independent checks:

- distinct ranks are exactly `0..9`;
- all 28 dependency edges use known nodes, have no self edge, have no duplicate edge, carry rank fields
  equal to the node table and satisfy `consumer_rank > consumed_rank`;
- the independently derived equal-rank unordered pairs are exactly
  `S1/S3`, `S1/S4`, `S3/S4`, exactly matching `TABLE-NONEDGES`;
- all 29 predicate rows map one-to-one to 29 unique failure-code rows; both set differences are empty;
- every `MACHINE_REQUIRES_TIER1` predicate other than P23 is covered by at least one Tier-1 row;
- P22 aggregates rows 1–18 through row 19 without making itself a prerequisite of itself;
- P23 excludes itself from its coverage domain and is named once by the dedicated row-20 closure, so no
  recursive coverage obligation exists;
- all 12 stable load-bearing table IDs referenced by the spec are exactly the 12 directory entries in §17;
  no unknown or omitted `TABLE-*` id was found;
- the only numeric-section reference not matching a local section heading is `§28`, and both occurrences
  explicitly qualify it as **C² rev-6 §28**, so it is not a stale local reference;
- exact V-20 token scanning, excluding V-20's own declaring row as required by the spec, finds zero
  `TODO`, `TBD`, `FIXME` or `XXX` markers and zero empty headings;
- all S5/S6 occurrences are explicit historical/negative/removal statements; no live S5/S6 node exists;
- all OD-1(a) occurrences are negative/prohibited historical statements; no live OD-1(a) fallback exists;
- historical B1 is explicitly non-live as a future pass condition, and Tier-1 row 21 requires zero
  B1-as-gate claim;
- the closed Mach-O container table has 8 rows; the numeric load-command table has 54 rows and 54 unique
  numeric values.

No graph/predicate/table/reference mechanical contradiction was found.

## 8. Target F — P19 / P20

P19 declares exactly four classes:
`PATH_REFERENCE`, `FILE_BLOB_REFERENCE`, `COMMIT_OBJECT_REFERENCE`,
`AUTHORITY_DESIGN_RECORD_REFERENCE`.

P20 declares exactly two verifier-assigned modes:
`RETAINED_OBJECT` and `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`. No artifact field, label, flag or
narrative may select a retention mode. The all-zero unbound −4/−6 slot state is explicitly outside P20's
recorded-evidence-value domain and does not create a third mode.

The authority design record and its P17 digest use ordinary Mode A. The closed Mode-B key set contains
exactly `requirements_blob_sha256` and `cms_signature_blob_sha256`. Separately pinned
owner/reviewer/moderator objects are candidate-time authority/review inputs, not P19(d) future authority.
Future P19(d) authority resolves only through the future integrated controller.

## 9. Target G — frozen plan

The frozen recovery plan remains exactly
`827ad4e19f56812562dc93376a36f33204800a8d`. It is absent from the Revision-13-base-to-Revision-14
changed-path set. Both the spec and ruling classify it as stale lower-authority material and explicitly
withhold modification/execution authority.

Its obsolete lower-authority content is therefore not treated as a Revision-14 defect, and Revision 14
does not depend on it as authority.

## 10. Present-state / blocked-state authority semantics

At the formal level the candidate remains fail-closed:

- `PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`;
- `GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`;
- `profile_freeze_measurement_authorized = false`;
- `implementation_authorized = false`;
- `build_sign_authorized = false`;
- `generation_b_authorized = false`;
- `live_stage_b_authorized = false`;
- `provider_model_activity_authorized = false`;
- `dependency_download_authorized = false`;
- `protected_media_authorized = false`;
- `gate_promotion_authorized = false`;
- runtime policy remains a separate future pre-execution artifact.

No current host/profile evidence was created or upgraded by this review.

## 11. Findings

No `MATERIAL_BLOCKER`, `NONBLOCKING`, or `NEEDS_ARCHITECTURE_DECISION` finding survived
falsification.

## 12. Lane verdict

`LANE_VERDICT = PASS`

`FORMAL_SUPERSESSION_CLOSED = YES`  
`CANONICAL_PROJECTION_CLOSED = YES`  
`AUTHORITY_PHASE_SEPARATION_CLOSED = YES`  
`OWNER_DECISION_FIDELITY = YES`  
`C2_AMENDMENT_REQUIRED = NO`

This PASS is limited to the RR14-1 authority/C²/mechanical review surface. It is not independent
certification of the other RR14 lanes and creates no implementation, measurement, runtime or promotion
authority.
