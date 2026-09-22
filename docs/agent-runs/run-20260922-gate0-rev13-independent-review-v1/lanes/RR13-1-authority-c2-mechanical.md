# RR13-1 — Revision-13 Authority / C² / Mechanical Independent Review

**Lane:** `RR13-1`  
**Role:** `AUTHORITY_C2_MECHANICAL`  
**Review-only:** yes  
**Review subject:** `7360cfb98c619eb21850405c3da613906a595c0a`  
**Required subject spec blob:** `5c9749a591640bdbb7fe5966b1724621a25f883c`  
**Branch:** `review/gate0-rev13-r1-authority-c2-v1`  
**Revision:** `REVISION 13 — A2R SEED-AUTHORITY REMEDIATION SUCCESSOR`

## 1. Review boundary and method

This lane independently attempted to falsify Revision 13 in formal successor authority, canonical projection,
Option-A+A2R owner-decision binding, three-phase authority resolution, C² compatibility, graph/count/predicate/code/Tier-1
mechanics, P19/P20 reference-retention structure, and frozen-plan/static-reference integrity.

No author-derived count or closure statement was accepted as proof. Counts and finite-set closure results below were
re-derived from the normative tables in the frozen subject. Immutable owner/reviewer/moderator objects were resolved
at their pinned repository tuples. No implementation, remediation, specification/ruling/plan edit, host scan,
`otool`, `file`, Homebrew/pip activity, build/sign, Generation B, live Stage B, provider/model activity,
dependency download, protected/archive media activity, runtime-policy approval, or Gate promotion was performed.

The later freeze-record commit
`468d5bcbd1c96a2368cc74ce5a1a280a9c24023c` was treated only as later metadata and was not used as the review subject.

## 2. Frozen base and immutable-object verification

The review subject resolves exactly to
`7360cfb98c619eb21850405c3da613906a595c0a`.

At that commit:

- governed Revision-13 spec blob =
  `5c9749a591640bdbb7fe5966b1724621a25f883c`;
- Revision-13 ruling blob =
  `96889dd8a309e5056dd8cdea7ebae9a867eae6f8`;
- canonical contracts blob =
  `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`;
- C² rev-6 blob =
  `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`;
- frozen recovery plan blob =
  `827ad4e19f56812562dc93376a36f33204800a8d`;
- root ruling blob =
  `8259d48aac1bac40878a5288fc70e95f353431ac`;
- B+D1 ruling blob =
  `82f035fbe45f4af99a72174b7af7bdb54609789e`;
- Revision-8 ruling blob =
  `9570052f5b3af5a180f13bbdcd1dc246566e2c1d`;
- preserved Revision-12 ruling blob =
  `6d74229390e720945b31408ab80995a86168505a`;
- immediate predecessor `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d` resolves its spec to
  `2bb3813fbabbd2022d7cc174b276e608115af0e9`.

The predecessor-to-subject comparison is exactly five commits ahead, zero behind, with the predecessor as merge base.
The changed tracked path set through the review subject is exactly:

1. `docs/agent-runs/run-20260922-gate0-rev13-remediation-v1/author-final-verification.md`;
2. `docs/gates/gate0/rulings/2026-09-22-rr12-a2r-seed-authority-remediation-design-ruling.md`;
3. `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`.

The review-subject-to-freeze comparison is exactly one commit ahead, zero behind, changing only
`docs/agent-runs/run-20260922-gate0-rev13-remediation-v1/candidate-freeze.md`.

## 3. Target A — formal successor record and canonical projection

I parsed the normative formal table and the labelled canonical JSON projection in the Revision-13 ruling independently.

Derived result:

- formal field count: **39**;
- canonical JSON field count: **39**;
- formal-only keys: **0**;
- JSON-only keys: **0**;
- typed field/value differences: **0**.

The exact typed equality includes the requested load-bearing fields:

- `decision_record_id`;
- `record_class`;
- `decision_scope`;
- `decision_time`;
- `authority`;
- `authority_evidence_class`;
- `supersedes`;
- `supersession_scope`;
- governed spec path;
- immediate review-subject predecessor;
- preserved predecessor-successor record id/path/blob;
- complete Option-A owner-decision tuple;
- complete A2R owner-decision tuple;
- both architecture tokens;
- Python/lock/FFmpeg/FFprobe frozen-profile constants;
- supported `arm64` execution architecture;
- exact empty array `optional_tool_seed_registry_v1 = []`;
- `OD_1_B_ONLY`;
- historical-B1 future-pass boolean `false`;
- C²-amendment boolean `false`;
- separate-future runtime-policy decision;
- implementation-authorized boolean `false`;
- cryptographic-owner-attestation boolean `false`.

The root ruling's §6 forward-only supersession protocol requires a later record to have its own
`decision_record_id`, name
`GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` in `supersedes`, carry authority at least equal
to the root design authority, and be repository-resolvable at a tracked path. Revision 13 satisfies the
record-id, exact-root-supersedes, repository-resolvability and explicit owner-delegation/design-authority conditions.
Its `supersession_scope` is bounded to Revision-13 A2R seed authority and directly dependent RR12 closure provisions;
it does not claim wholesale replacement of unrelated root authority.

**Disposition:** `FORMAL_SUPERSESSION_CLOSED=YES`; `CANONICAL_PROJECTION_CLOSED=YES`.

## 4. Target B — candidate, separately pinned, and future-controller phases

Revision 13 maintains three different resolution phases rather than collapsing them.

### Phase A — candidate-lineage objects

The exact candidate contains the new spec and Revision-13 ruling. The candidate does not hard-code its own
`7360cfb...` SHA or the later freeze SHA into the governed spec.

### Phase B — separately pinned immutable objects

The following were resolved at their explicit immutable tuples and are not candidate-lineage objects:

- Option-A owner decision:
  `164bec97f720683504bc740c6b4a0abccc85def9` /
  `docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md` /
  `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`;
- A2R owner decision:
  `3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd` /
  `docs/agent-runs/run-20260922-gate0-rev12-independent-review-v1/owner-approved-a2r-seed-authority-decision.md` /
  `591c525ce8d517d8d44e2fa9f8803a19167c2102`;
- RR12-1 memo blob `c16499972c402faa21b52734dc7457fc0a4e9688`;
- RR12-2 memo blob `ee49e08862b8efdb565079fe8b7a45cea88afa6e`;
- RR12-3 memo blob `5df4aaf4f73493642f89f140a6584cdc4610d14c`;
- RR12 moderator-convergence blob `96456c4c8ab708e80cd5a7b784c2a422d109a2ca`.

Repository comparison independently confirms each of these owner/reviewer/moderator histories diverges from the
Revision-13 candidate rather than being silently represented as candidate ancestry.

### Phase C — future integrated controller

P19(d) binds the Revision-13 ruling only after independent review, later owner approval and integration, using the
then-governing frozen `base_controller_commit`. Its `commit_id` may not be the candidate, reviewer, moderator,
sibling, mutable worktree head, symbolic "latest" reference, or a later unrelated ref.

The currently identified pre-integration Gate-0 controller does not contain the Revision-13 ruling path, consistent
with the spec's explicit statement that the current controller is not claimed to contain it.

No reviewer or moderator SHA becomes runtime authority; no candidate SHA is hard-coded as future authority; and no
future-self/circular identity is required.

**Disposition:** `AUTHORITY_PHASE_SEPARATION_CLOSED=YES`.

## 5. Target C — owner-decision fidelity

The exact Option-A owner decision preserves architecture token
`G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`, verifier-owned dependency authority, deterministic Mach-O
closure, no open-ended host-scan authority, no implementation/runtime authority, P19 four-class structure and P20
two-mode structure.

The exact A2R owner decision preserves
`G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1` and the following frozen profile:

- CPython `3.14.7`, native `arm64`, Homebrew `python@3.14`;
- Python executable SHA-256
  `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`;
- lock `requirements/gate0-macos-stage-a.lock`, SHA-256
  `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`;
- FFmpeg `9.0.1 / arm64`, SHA-256
  `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1`;
- FFprobe `9.0.1 / arm64`, SHA-256
  `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`;
- one coherent native FFmpeg/FFprobe toolchain pair;
- `OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`;
- S3/S4 as locator/echo/coherence surfaces only;
- future profile drift requiring a narrow owner-approved seed-profile revision rather than a runtime selector.

Revision 13 carries these constants and restrictions without broadening them. It also preserves the no-implementation,
no-runtime-selector and no-runtime-policy-approval boundaries.

The P3a, P3b and P4 predicate rows were compared directly against the frozen Revision-12 predecessor and are
byte-for-byte identical.

Detailed seed/graph semantic sufficiency remains the assigned scope of RR13-3/RR13-4; this lane found no obvious
authority-scope drift.

**Disposition:** `OWNER_DECISION_FIDELITY=YES`.

## 6. Target D — C² rev-6 compatibility

The governing C² rev-6 blob resolves exactly to
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0`.

C² §28 requires a bounded re-sign to preserve the same signing-identity policy, same bundle-identifier policy,
same designated-requirement form, byte-identical rendered entitlement policy from the unchanged renderer, and no
outgoing/incoming network entitlement widening.

Revision 13 does not rewrite those rules:

- S4/P11 preserves pre-build bundle-identifier and signing-identity policy and fails on drift;
- the governed spec explicitly binds the unchanged renderer to the byte-identical entitlement policy;
- P10 preserves the prohibited network-key closure and does not allow network-entitlement widening;
- the retained CodeDirectory/Requirements binding preserves designated-requirement form while intentionally not
  retaining the human-readable designated-requirement expression.

A2R narrows lawful S1 seed generation; it does not alter the C² signing/bundle/DR/network contract.

**Fresh decision:** `C2_AMENDMENT_REQUIRED=NO`.

## 7. Target E — independent mechanical derivation

The following values were independently derived from the normative tables/finite sets rather than copied from the
author verification:

| Quantity | Independently derived |
|---|---:|
| nodes | 12 |
| conditional nodes | 0 |
| stages | 9 |
| sub-stages | 5 |
| rank groups | 10 |
| dependency edges | 28 |
| equal-rank non-edges | 3 |
| predicates | 29 |
| distinct failure codes | 29 |
| verification checks | 21 |
| Tier-1 gate rows | 21 |
| Tier-1 adversarial rows | 73 |
| load-bearing stable table identities | 9 |
| P19 reference classes | 4 |
| P20 retention modes | 2 |
| Mode-B keys | 2 |

Graph derivation produced rank groups exactly `0..9`. All 28 dependency edges have
`consumed_rank < consumer_rank`; there are zero self-edges, zero non-increasing/future edges and zero duplicate
ordered pairs.

The complete mechanically enumerated equal-rank pair set is exactly:

- `S1/S3 @ rank 1`;
- `S1/S4 @ rank 1`;
- `S3/S4 @ rank 1`.

`TABLE-NONEDGES` contains exactly those three pairs and no others.

The 29 predicate rows and 29 failure-code rows form a one-to-one mapping: no duplicate code, predicate orphan,
code orphan or many-to-one predicate-to-code mapping was found.

Tier-1 closure is non-recursive:

- all 29 predicates are `MACHINE_REQUIRES_TIER1`;
- every predicate other than P23 is named by at least one Tier-1 row;
- P22 appears as the aggregate only in row 19;
- P23 appears as the closure only in row 20;
- neither P22 nor P23 appears in capability rows 1–18;
- row 21 is the explicit re-verification row and names no predicate.

The adversarial matrix contains exactly 73 data rows. The verification table contains exactly V-1 through V-21.
The §17 stable-table directory contains exactly nine stable table identities.

Static scans also found:

- no live S5 node;
- no live S6 node;
- no live `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` failure code;
- no live `BASELINE_ANCHOR_NOT_APPLIED` failure code;
- no current-revision OD-1(a) fallback;
- no historical-B1 future-pass condition;
- zero `TODO`, `TBD`, `FIXME` or `XXX` placeholder tokens outside V-20's self-declaring row;
- zero empty headings;
- no stale "Current revision = Revision 12" statement.

No mechanical blocker was found.

## 8. Targets F/G — P19/P20 and lower-authority plan

P19 has exactly four reference classes:

1. `PATH_REFERENCE`;
2. `FILE_BLOB_REFERENCE`;
3. `COMMIT_OBJECT_REFERENCE`;
4. `AUTHORITY_DESIGN_RECORD_REFERENCE`.

P20 has exactly two retention modes:

- Mode A `RETAINED_OBJECT`;
- Mode B `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`.

Mode B has exactly two closed keys:

- `requirements_blob_sha256`;
- `cms_signature_blob_sha256`.

The Revision-13 authority design record remains ordinary Mode A. No artifact/producer/runtime retention selector is
introduced. Owner/reviewer/moderator pinned objects are not reclassified as P19(d). P19(d) remains the future
integrated-controller authority-record arm only.

The frozen recovery implementation plan remains byte-identical at
`827ad4e19f56812562dc93376a36f33204800a8d`. Its own text still targets the older Revision-7 /
OD-1(a) / CPython-3.11.9 architecture, confirming why Revision 13 correctly treats it as stale lower-authority
material. Revision 13 neither modifies it nor authorizes it for execution, and this review does not treat its stale
contents as a Revision-13 defect.

## 9. Findings register

No challenged claim in this lane produced a finding.

- `MATERIAL_FINDINGS = NONE`
- `NONBLOCKING_FINDINGS = NONE`
- `ARCHITECTURE_DECISION_FINDINGS = NONE`

Because the finding set is empty, there is no repair-authority assessment to make and no remediation is proposed.

## 10. Lane verdict and non-authorizations

`LANE_VERDICT = PASS`

This is an independent review verdict over the frozen Revision-13 subject only. It is not owner approval,
implementation authorization, runtime policy, implementation-plan approval, build/sign authorization, Generation-B
authorization, live Stage-B authorization, provider/model authorization, protected/archive-media authorization,
or Gate promotion.

Terminal state:

- `FORMAL_SUPERSESSION_CLOSED = YES`
- `CANONICAL_PROJECTION_CLOSED = YES`
- `AUTHORITY_PHASE_SEPARATION_CLOSED = YES`
- `OWNER_DECISION_FIDELITY = YES`
- `C2_AMENDMENT_REQUIRED = NO`
- `SPEC_MUTATED = NO`
- `RULING_MUTATED = NO`
- `PLAN_MUTATED = NO`
- `IMPLEMENTATION_AUTHORIZED = NO`
- `LIVE_STAGE_B_AUTHORIZED = NO`
