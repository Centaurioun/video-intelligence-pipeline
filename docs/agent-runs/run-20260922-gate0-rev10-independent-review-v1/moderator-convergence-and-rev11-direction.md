# Gate-0 Revision-10 Independent Review — Moderator Convergence and Revision-11 Direction

Date: 2026-09-22

## 1. Frozen subject

Revision-10 review subject:

- commit: `47f4456ef813c081f26297237a0801358b5da7fe`
- spec blob: `da2ee29b7162bf6f4c9bd9ca9eac841374a3c6cb`
- revision identity: `REVISION 10 — REVISION-9 TARGETED-REVIEW SUCCESSOR`

The later freeze-record commit `5cda2aba7cf8db09815d0f7f978ee235dabcef2b` is metadata only and is not the review subject.

## 2. Independently verified review lanes

### RR10-1 — authority / C² / mechanical-reference

- branch: `review/gate0-rev10-r1-authority-c2-v1`
- head: `cc66cd664354d97b5e74515e03536570f0e3fa51`
- memo path: `docs/agent-runs/run-20260922-gate0-rev10-independent-review-v1/lanes/RR10-1-authority-c2-mechanical.md`
- memo blob: `1ff8e932f5a68270c6256304c4620dce862dd2e4`
- branch delta: two commits, exactly one changed tracked path — its own memo
- verdict: `BLOCKED`

### RR10-2 — measurement-origin continuity

- branch/head: `review/gate0-rev10-r2-measurement-origin-v1@566576b04b168e66ee7df89d5a056420d3f3ca0b`
- memo path: `docs/agent-runs/run-20260922-gate0-rev10-independent-review-v1/lanes/RR10-2-measurement-origin.md`
- memo blob: `88f85a9ee96e64b1f610bd3f4e44e20a0422abec`
- branch delta: one commit, exactly one changed tracked path — its own memo
- verdict: `BLOCKED`

### RR10-3 — policy closure / canonical roles / privacy

- branch/head: `review/gate0-rev10-r3-policy-privacy-v1@414f45ec9b616f4cad0a7e5ab1cf4bcd69cfd752`
- memo path: `docs/agent-runs/run-20260922-gate0-rev10-independent-review-v1/lanes/RR10-3-policy-privacy.md`
- memo blob: `e359352fa5bd45c514d16d523f45e0cb54ffc1b8`
- branch delta: one commit, exactly one changed tracked path — its own memo
- verdict: `BLOCKED`

All three reviewed the exact same subject/blob. None mutated the candidate specification, successor ruling, implementation plan or implementation code.

## 3. Finding adjudication

### RR10-1-F01 — VALID MATERIAL BLOCKER

The root ruling's §6 supersession protocol is explicit. A later durable record supersedes the root only if it:

1. declares its own `decision_record_id`;
2. names `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` in a `supersedes` field;
3. declares an `authority` at least equal to the root record's;
4. is repository-resolvable.

The Revision-10 successor ruling has a decision-record id and tracked path, but no formal `supersedes` field and no formal `authority` field. Its prose describing supersession does not satisfy the predecessor's explicit record schema.

Disposition: `MATERIAL_BLOCKER / REPAIR_WITHIN_EXISTING_OWNER-DELEGATED DESIGN AUTHORITY`.

No new architecture choice is required.

### RR10-1-NB01 — VALID NONBLOCKING TIMING/SCOPE DEFECT

The future arm-(d) model is not intrinsically circular. A later approved/integrated controller commit can become the future `base_controller_commit`.

However, V-21 cannot simultaneously be `MACHINE_AVAILABLE_NOW` and require the not-yet-integrated Revision-10 successor ruling to resolve at the current live controller commit.

Disposition: `NONBLOCKING_FIX_IN_SUCCESSOR`.

Candidate-time static authority verification and future post-integration controller/pre-entry authority resolution must be distinguished.

### C² adjudication

RR10-1 independently finds:

`C2_AMENDMENT_REQUIRED = NO`.

Moderator accepts that conclusion for this convergence.

C² rev-6 §28 is an unchanged-renderer / bounded-change, same-effective-input invariance requirement. It does not itself require every later generation with different lawful absolute-path inputs to equal the historical `c6e5d058...` S8 literal.

No C² amendment is authorized or required by this convergence.

### RR10-2-F01 — VALID MATERIAL BLOCKER

The sentinel value is discriminating, but the candidate does not mechanically bind the oracle-exercised post-measurement path to the exact production post-measurement path.

A test/production split can forward sentinels under test while production discards real measurement returns and recomputes equal content-derived values.

Disposition: `MATERIAL_BLOCKER / REPAIR_WITHIN_AD-R9-01`.

### RR10-2-F02 — VALID MATERIAL BLOCKER

The oracle is normatively test-only but the Tier-1 mechanical obligation does not close production activation surfaces such as CLI, environment, artifact/schema, runtime-policy, build/runtime-adapter or production feature/config switches.

Disposition: `MATERIAL_BLOCKER / REPAIR_WITHIN_AD-R9-01`.

### RR10-2-NB01 — VALID NONBLOCKING TEST-MATRIX GAP

Explicitly test:

- duplicate/copy of a current-invocation capability;
- second consumption after successful consumption;
- stale duplicate after original consumption.

Disposition: `NONBLOCKING_FIX_IN_SUCCESSOR`.

### RR10-3-F01 — VALID MATERIAL BLOCKER

Revision 10 correctly closes the spelling of each dependency role, but not the population of the indexed dependency-role family.

Because S1 is producer-owned and §10.3 takes dependency-list cardinality/order from S1, a producer can add arbitrarily many correctly spelled canonical dependency roles and thereby enlarge the expected entitlement policy itself.

This violates the already-approved AD-R9-03 requirement that the future policy closure be **producer-nonselectable** and verifier-derived.

Disposition: `MATERIAL_BLOCKER / REPAIR_WITHIN_AD-R9-03`.

No new architecture decision is required: AD-R9-03 already requires producer-nonselectable expected policy and verifier-derived canonical role values. Revision 10 failed to finish that requirement for indexed-role membership/cardinality.

### RR10-3-NB01 — VALID NONBLOCKING TYPE-STRICTNESS GAP

The policy comparator must be type-strict over plist semantic values.

A Boolean true must not compare equal to numeric 1; collection/scalar substitutions must fail.

Disposition: `NONBLOCKING_FIX_IN_SUCCESSOR`.

### RR10-3-NB02 — VALID NONBLOCKING LOWER-AUTHORITY STALENESS

The frozen implementation plan remains Revision-7/B1-oriented. It is unchanged and unauthorized for execution, so it is not a live Revision-10 gate.

Disposition: `PRESERVE_FROZEN_PLAN_UNCHANGED`.

A new implementation-plan revision remains forbidden until the successor specification passes independent review and later owner approval.

## 4. Revision-11 remediation direction

One exclusive writer shall produce a corrected successor candidate.

### RD11-01 — formal supersession record

Create a **new** durable successor ruling rather than rewriting the failed Revision-10 candidate ruling in history.

The new ruling must include formal fields at minimum:

- `decision_record_id` — new unique id;
- `record_class`;
- `authority`;
- `authority_evidence_class`;
- `supersedes`;
- repository-resolvable predecessor/current-record references.

The `supersedes` field must explicitly name:

`GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`.

The `authority` field shall state the explicit owner/user delegation for architecture/specification convergence already durably recorded by the moderator, scoped to design/specification only and at least equal to the root ruling's design authority.

No cryptographic owner attestation is claimed.

The ruling must preserve failed Revision-10 as historical review evidence.

### RD11-02 — distinguish review-time authority checks from future controller resolution

Revision-11 must not claim that the current pre-integration controller already resolves the new successor ruling.

Split the concepts:

1. **candidate/review-time static authority verification:** candidate ruling/spec/predecessor blobs and formal supersession record are repository-resolvable on the candidate lineage;
2. **future post-approval/post-integration Generation-B authority resolution:** N1/P17/P19 resolve the then-governing successor ruling at the frozen future `base_controller_commit`.

V-21 or its successor must express only the check actually available at its phase.

No candidate/reviewer branch may substitute for the future controller evaluation point.

### RD11-03 — exact same production post-measurement core under the sentinel test

Retain one production `measure-and-handoff` boundary.

The Tier-1 oracle test must invoke the **same production boundary entry point and the same post-measurement code path/code identity** used in production.

Only the leaf measurement primitive at the exact governed measurement call site may be substituted by the test harness.

Required mechanical obligations:

- one governed measurement call site per S1/S2 handoff inside the production boundary;
- no branch between measurement return and continuity-state/capability construction based on oracle identity, test mode, environment, build feature, provider type or alternate helper;
- no alternate post-measurement scalar source;
- structural/code-identity inspection proving that the oracle test exercises the same return→continuity-state→capability core as production;
- a mutation/falsifier demonstrating that introducing a production/test split, post-return recomputation or alternate scalar source causes Tier-1 failure.

No new retained field, DAG node, runtime nonce or cryptographic attestation.

### RD11-04 — oracle implementation exists only in test surface; production activation surfaces are closed

The sentinel provider/oracle implementation must live only in the test surface.

Production `src/` / `scripts/` code exposes no:

- CLI oracle selector;
- environment selector;
- artifact/schema field;
- runtime-policy selector;
- producer field;
- build/runtime-adapter selector;
- production feature/config switch capable of selecting the oracle.

The test harness may instrument/monkeypatch the exact internal measurement primitive for the test process, but production configuration cannot select a substitute measurer.

Tier-1 must mechanically inspect/enumerate these activation surfaces and fail if any production-reachable oracle selector exists.

Also add explicit one-shot falsifiers for duplicate/current capability consumption and stale duplicates.

### RD11-05 — make indexed dependency-role membership/cardinality verifier-derived

The expected entitlement policy must not take dependency-role population/cardinality/order as producer truth.

Revision-11 shall make the effective S1 dependency-list membership a verifier-derived canonical projection.

The verifier must independently derive the ordered dependency inventory from the exact verifier-governed tool/runtime subjects used for the generation, using one closed deterministic dependency-discovery/materialization contract, **before S1 is frozen**.

Then:

1. the verifier assigns the derived inventory to the indexed canonical roles;
2. S1 records exactly those canonical indexed role paths;
3. producer/caller input cannot add, remove, reorder or duplicate indexed dependency roles;
4. P7 validates the complete S1 dependency-list membership/cardinality/order against the verifier-derived inventory before deriving expected entitlement policy;
5. Tier-1 includes extra-index, missing-index, reordered-index, duplicate and large-cardinality injection falsifiers;
6. the policy comparator remains exact key/value closure.

To keep later audit coherent, Revision-11 must make the provenance of the retained exact S1 unambiguous: the canonical dependency-list projection is verifier-derived at N2 and exact S1 is anchored/retained in the existing S7 lineage. Later audit may re-evaluate expected policy from retained exact S1, but must not claim to physically re-observe historical host dependency discovery.

No raw host-discovery bytes/digest/fingerprint are newly retained. No new DAG node is introduced.

The verifier-derived dependency inventory is an ephemeral generation-time derivation, not a runtime-policy artifact and not authority to download/copy protected media.

If a dependency cannot be lawfully materialized under the canonical role contract, the generation is ineligible.

The successor author must reconcile S1's ownership/provenance wording consistently across TABLE-NODES, N2, P7, P25, Tier-1, later-audit and evidence-state sections. The minimum coherent model is preferred; do not leave S1 nominally producer-authoritative for fields whose membership is verifier-derived.

### RD11-06 — type-strict policy equality

Define exact plist semantic equality as type-strict:

- Boolean is Boolean, not integer;
- array is array;
- strings compare as exact canonical strings after the governed path normalization;
- no scalar/collection coercion;
- key and value sets both exact.

Tier-1 must include wrong-type fixtures.

### RD11-07 — frozen implementation plan remains untouched

Do not modify:

`docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`

Required blob remains:

`827ad4e19f56812562dc93376a36f33204800a8d`.

The plan is stale lower-authority material and will be revised only after a successor spec passes independent review and receives the later required owner approval.

## 5. Current disposition

```
REV10_REVIEW_SUBJECT               = FAILED_INDEPENDENT_REVIEW
RR10_1_F01                         = MATERIAL_BLOCKER
RR10_1_NB01                        = NONBLOCKING_FIX_IN_SUCCESSOR
C2_AMENDMENT_REQUIRED              = NO
AUTHORITY_BOOTSTRAP_ARCHITECTURE   = CLOSED
RR10_2_F01                         = MATERIAL_BLOCKER
RR10_2_F02                         = MATERIAL_BLOCKER
RR10_2_NB01                        = NONBLOCKING_FIX_IN_SUCCESSOR
RR10_3_F01                         = MATERIAL_BLOCKER
RR10_3_NB01                        = NONBLOCKING_FIX_IN_SUCCESSOR
RR10_3_NB02                        = FROZEN_PLAN_STALENESS_PRESERVED
NEW_ARCHITECTURE_DECISION_REQUIRED = NO
NEXT_ACTION                        = ONE_EXCLUSIVE_REV11_REMEDIATION_AUTHOR
IMPLEMENTATION_AUTHORIZED          = NO
IMPLEMENTATION_PLAN_MODIFICATION   = NO
BUILD_SIGN_AUTHORIZED              = NO
GENERATION_B_AUTHORIZED            = NO
LIVE_STAGE_B_AUTHORIZED            = NO
RUNTIME_POLICY_APPROVED            = NO
```

## 6. Next review frontier

After the Revision-11 author freezes a new review subject, launch independent reviewers in parallel.

At minimum:

- authority / supersession / C² / mechanical lane;
- measurement-origin / test-isolation lane;
- policy-closure / dependency-cardinality / privacy lane.

No implementation-plan revision begins before that re-review converges.
