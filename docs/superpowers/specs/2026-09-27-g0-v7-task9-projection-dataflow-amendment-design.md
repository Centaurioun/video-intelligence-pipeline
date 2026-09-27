# Gate-0 V7 Task-9 projection/dataflow amendment design

**Status:** design proposal for owner review; not approved for implementation
**Terminal state sought:** `G0_T9_AMENDMENT_DESIGN_READY_FOR_OWNER_REVIEW`
**Planning branch base:** `4c1e39b4c069bdfc7df96f613a1b77d6d3a77df2`
**Scope:** successor amendment to the frozen Revision-18/V7 Task-9 projection and N4A-to-N4B interface only.

## 1. Design brief and evidence boundary

The requested outcome is the smallest lawful successor contract that lets a future, separately authorized Task-9 implementation transport the exact retained N4B projection members and the already measured N4A primitive through one verifier-owned handoff. The present Goal is design/planning only. It performs no product implementation, Task-9 implementation, remediation code, build/sign/codesign, profile measurement, provider/model/cloud activity, dependency installation, protected/archive-media access, pilot/live Stage-B execution, Gate promotion, or canonical-main integration.

Freshly observed repository state:

| Subject | Observed value | Evidence |
|---|---|---|
| canonical `main` and `origin/main` | equal at `72c71b7474968fa2dc88ecf9145489226a4cc986` | `git rev-parse` after `git fetch --prune origin` |
| current G0 recovery branch | `execution/execution-portfolio-20260924-v1/g0-rev18-recovery-v2` at `4c1e39b4c069bdfc7df96f613a1b77d6d3a77df2` | fetched ref |
| current frontier recompute | `planning/remaining-work-frontier-recompute-v1` at `7c2adacd85e1b4f74361b6be608c425a1d1e498b` | fetched ref |
| immutable execution package | `01b5d31584143eaefbc2fc9fec7e36ebce8d7b53` | fetched ref; files read at this ref |
| frozen V7 plan | blob `aad90adfedd616eee25b8302ce4f937130462bd6` | object type `blob`; path blob at G0 recovery ref resolves to same SHA |
| frozen Rev-18 spec | blob `21e651503bff6dc2b369ad45923d16a3af8adf1c` | object type `blob`; path blob at G0 recovery ref resolves to same SHA |
| durable Problem | `P-G0R-T9-PROJECTION-DATAFLOW`, `N4B_PROJECTION_INTERFACE_DATAFLOW`, `LOAD_BEARING`, `OPEN` | Problem JSON at current G0 ref |
| rejected Task-9 candidate | `5ac908cf46ce19076af66f2926fd32ceccc9d291` | commit object exists; Problem/ledger identify it as rejected |

The current G0 ledger records Tasks 1–8 as accepted, the Task-9 focused result as six failures/one pass, and Tasks 10–16 as parked. The six/one result is also recorded in the durable Problem. The candidate remains rejected evidence and is not a base, patch, or implementation template for this design.

The failure is an interface/dataflow contradiction, not a missing-file investigation. Frozen `seal_n4b(s7, capability)` receives neither `N4AProductionResult` nor a projection. Frozen `N4AProductionResult` has separate `primitive`, `seal_capability`, `transient_application`, and `renderer_output_s2` fields. Frozen `SignedImageProjection` does not carry all seven retained source-byte members and does not carry the canonical `identity.json` member. The required retained projection members are the executable code region, Info.plist, CodeResources, superblob index, CodeDirectory, Entitlements blob, DER-Entitlements blob, and identity.json. Requirements and CMS preimage bytes are elided under the frozen privacy rules and only their authorized digests are recorded. Empty or zero defaults cannot fill any missing source member.

The exact `N4ABoundaryPrimitive` remains the frozen five-field value: fixed format plus renderer input SHA/octet count and signer-entitlements SHA/octet count. N4B must serialize that already measured object. It must not recompute it from S1/S2, treat a derived checksum as a fresh measurement, or widen its closed schema.

## 2. Approaches considered

Three approaches were compared across ownership, byte provenance, serialization, API impact, accepted Tasks 1–8, testability, stale/replay, capability consumption, Tasks 10–16, migration, attack surface, and recomputation/default risk. The machine-readable comparison is [APPROACH_MATRIX.json](../../handoffs/g0-v7-task9-interface-amendment-design-v1/APPROACH_MATRIX.json).

### A. Enrich `SignedImageProjection` only

Add the missing retained-byte and manifest representation to the immutable projection type, while leaving `seal_n4b(s7, capability)` unchanged. This makes the projection value complete in isolation and is straightforward to test byte-for-byte. It does not connect that value to the capability or N4A primitive. Any attempt to bridge the gap would still require a hidden map, ambient “latest projection,” caller-selected side input, or a second interface change. This is not sufficient on its own.

### B. Explicit immutable N4A→N4B handoff, with a complete projection value — recommended

Add a frozen `N4ASealHandoff` transport created by verifier-owned N4A boundary code. It carries the exact measured primitive, the exact fresh seal capability, the privacy-reduced projection including every retained byte member and canonical identity manifest, and a transient exact-instance link to the producing application/evidence lifecycle. Add the handoff as an additive field on `N4AProductionResult`, preserving all existing fields. Change N4B to consume `seal_n4b(s7, handoff)`.

The handoff is the only N4A-to-N4B data path. The capability registry may validate exact-instance registration, generation/context ownership, and one-shot consumption. It must not provide projection or primitive bytes that are absent from the handoff. The handoff’s projection bytes are explicit immutable fields. The transient source link is discarded before serialization and is never written to S9.

This approach changes one shared result shape plus the Task-9 seal API, projection representation, FV8/interface manifest, fixtures, and tests. That is more contract work than A, but it is the smallest approach that satisfies both transport and provenance without an alternate channel. Tasks 1–7 remain unchanged; Task 8 remains behaviorally accepted with one additive output and corresponding fixture/interface assertions.

### C. Pass the N4A result and projection as separate seal arguments

Use `seal_n4b(s7, n4a_result, projection)` or a positional tuple. This is explicit and avoids embedding both values in one type. It leaves each caller responsible for pairing the projection with the exact producing N4A result. A valid but stale or cross-generation projection can be substituted unless another binding contract is added; that extra binding effectively recreates approach B with a weaker public API. Reject this approach.

No approach may select a winner merely by line count. B is recommended because data ownership is local to one immutable object and mismatch conditions can be refused before B is created.

## 3. Recommended contract

### 3.1 Type responsibilities and API delta

The successor spec/plan should define these conceptual contracts precisely. Field names below are proposed and may be normalized during owner review, but ownership and field semantics are normative for the design:

```text
capture_signed_image_projection_source(
    application: N4ATransientApplication,
) -> VerifiedSignedImageProjectionSource

project_signed_image(
    source: VerifiedSignedImageProjectionSource,
    measured_primitive: N4ABoundaryPrimitive,
) -> SignedImageProjection

SignedImageProjection
  retained byte fields:
    executable_code_region_bytes
    info_plist_bytes
    code_resources_bytes
    superblob_index_bytes
    code_directory_bytes
    entitlements_blob_bytes
    der_entitlements_blob_bytes
  privacy/elision fields:
    requirements_blob_sha256
    cms_signature_blob_sha256
  structure/identity fields:
    special_slot_state
    signing_time_stable_code_directory_identity
    canonical_identity_json_bytes

N4ASealHandoff
  measured_primitive: N4ABoundaryPrimitive
  capability: N4ASealCapability
  projection: SignedImageProjection
  source_application: N4ATransientApplication  # transient exact-instance link; never serialized

N4AProductionResult
  existing fields retained unchanged:
    primitive, seal_capability, transient_application, renderer_output_s2
  additive field:
    n4b_handoff: N4ASealHandoff

seal_n4b(s7: S7AnchorCreateResult, handoff: N4ASealHandoff) -> SealResult
```

The single verifier-owned source-capture operation accepts only the exact registered `N4ATransientApplication` object returned by this N4A invocation. It obtains the application subject only from that registered handle, enumerates the frozen member paths internally, requires regular no-follow reads from the expected bundle/signature layout, parses the signed-image/superblob structures deterministically, and returns an immutable `VerifiedSignedImageProjectionSource` containing the explicit byte observations plus the exact transient application object. It accepts no caller path, file list, provider, parser callback, strategy, or source selector. `project_signed_image` accepts only this source object, returns all retained bytes/digests, and does not retain the app handle in the durable projection. Missing, ambiguous, symlinked, malformed, or unreadable source state is a pre-B refusal.

The exact N4A boundary performs this source capture after the existing fixed measurement leaf returns, then calls `project_signed_image(source, measured_primitive)` with the exact object returned by that leaf. The projection operation emits `identity.json` from that exact value; it does not recalculate any primitive field. The boundary constructs the handoff once from the unchanged primitive, exact capability, projection, and exact transient application. No second primitive measurement, primitive constructor, test-mode branch, or alternate N4A-to-N4B constructor is introduced. Task-9 synthetic fixtures may construct a registered transient handle to a temporary synthetic bundle and exercise the same no-follow source-capture/parser code without build/sign/codesign or protected media. They must not create a production selector or enable a real build/sign path.

The N4A boundary is the sole constructor of a successful `N4ASealHandoff`. It creates the handoff only after the existing N4A measurement leaf returns and the exact transient application/source observation is associated with the same registered generation and repository context. The existing primitive leaf, call site, and four measured values do not change. The handoff carries the primitive object returned by that leaf; it may not call the leaf again or reconstruct the primitive from S1/S2. The `N4AProductionResult` legacy fields and new handoff must refer to the same primitive, capability, and exact transient application instances. Task 9 validates those equalities before sealing.

`SignedImageProjection` owns projection bytes and projection-derived values. `N4ASealHandoff` owns transport and transient provenance continuity. The lifecycle registry owns only exact-instance authorization and single-use state. S9 owns only the frozen durable projection files and approved manifest. No complete application, source directory tree, registry contents, application path, or capability token is durable.

### 3.2 Projection completeness, provenance, and serialization

The projection member map is closed and fixed to the eight existing semantic members. The seven source-byte members listed in §3.1 are retained byte-for-byte; the eighth is `identity.json`, serialized before B from the approved manifest schema and the same handoff’s already measured primitive. Requirements and CMS source bytes are absent from the projection and S9; only `requirements_blob_sha256` and `cms_signature_blob_sha256` are retained under the existing P12/P20 rules. The special-slot −4 and −6 all-zero values remain structural state, outside the recorded evidence-value domain and outside P20.

The successor schema must state one canonical serialization algorithm for `identity.json`: UTF-8 without BOM; fixed schema version and closed field set; fixed member-name/path mapping; object keys sorted lexicographically by their UTF-8 byte sequences; arrays emitted in the field-specific order frozen by the schema; JSON strings escape quotation mark, reverse solidus, and control characters using the shortest valid JSON escapes, while other Unicode scalar values are emitted directly as UTF-8 without normalization; integers use base-10 with no leading zero except zero; booleans/null use lowercase JSON tokens; no insignificant whitespace and no final LF. The successor spec must enumerate every key and exact type, including the eight-member mapping, existing CodeDirectory identity fields, two elided digest fields, and closed five-field primitive. Pin a literal byte-vector fixture and SHA-256. Do not silently assume Python dictionary insertion order or import a serialization convention from unrelated plan sections. The five primitive fields are emitted exactly once with their existing names/types. The manifest contains no B commit SHA, B tree SHA, post-B blob id, capability token, transient path, personal value, or extra primitive field.

Projection byte provenance is the exact signed image observation captured from the handoff’s exact transient N4A application and generation. Each retained member is copied from that observation and bound into the `SignedImageProjection`; N4B stages those exact bytes. N4B rereads the committed B blobs and compares them byte-for-byte with the explicit handoff members. Digests are derived only where the frozen contract calls for a digest, and never substitute for retained source bytes. Later Task 13/16 checks may re-read the committed objects under their governing rules; no physical historical observation is claimed from later recomputation.

The handoff’s source link and any registration token are in-memory continuity only. They are never serialized. A private registry can reject a forged, stale, copied, cross-context, cross-generation, mismatched, or consumed capability and record successful one-time consumption. It cannot be queried as the source of the projection or primitive. A registry record missing required handoff data is a refusal, not a prompt to recover it from a global, object-id map, application path, S7, or test fixture.

### 3.3 Lifetime, refusal behavior, and B creation

The handoff is immutable, generation-scoped, repository-context-scoped, and valid only for the exact N4A result that produced it. `seal_n4b` first validates that the supplied exact capability instance and handoff registration are fresh and belong to the same generation/context, then atomically marks that capability consumed before validating projection contents or writing B. Thus a malformed/mismatched attempt against a valid fresh capability is refused without B and cannot be retried with substituted data; any later use fails as consumed. Forged, stale, copied, duplicate, or already-consumed capability/handoff pairs fail before claiming consumption and before B. After the one-shot claim, N4B checks all type, identity, provenance, freshness, member-completeness, projection-structure, privacy, primitive-equality, and parent-S7 conditions before making B. Altered member bytes, omitted member, invalid canonical manifest, malformed superblob/index, invalid elision digests, or invalid special-slot state fail closed before B and leave no partial tree/commit. On a valid seal, parent(B)=S7 and B adds exactly the eight fixed projection paths.

Durable S9 remains additive over S7. No path inside B contains B’s commit/tree identity or a value knowable only after B exists. S10 remains the forward home for B commit/tree/member identities. Identity.json continues to contain the stable CodeDirectory identity and the five-field N4A primitive, not B’s identity. The result does not upgrade evidence classes: the N4A fields remain `MEASURED` event commitments, byte observations retain their source evidence state, and unavailable inputs remain `NOT_OBSERVED`/refused rather than empty/defaulted.

### 3.4 Task and compatibility effects

- **Tasks 1–7:** no type, schema, or behavior change is proposed.
- **Task 8:** retain the four existing `N4AProductionResult` fields and their meanings; add the handoff field and exact alias/identity invariants. Update its frozen interface manifest and tests only for this additive output. Do not change the measured primitive, its fixed leaf, leaf count, or N4A authority boundary.
- **Task 9:** consume the handoff; expand `SignedImageProjection` and `SyntheticSignedImage`/fixture schema where needed; serialize all eight S9 paths; bind exact bytes, primitive, application, and capability; add fail-closed tests. Replace the frozen API/call examples and inventory only in the successor plan/spec.
- **Task 10:** continues consuming the exact transient application for N5. It must not use the new handoff to retarget the codesign subject or read the S9 copy instead of the app.
- **Tasks 11–13:** consume the exact S9 retained members, elision values, identity manifest, and parent/additivity properties. Update schemas and tests only for changed manifest/projection fields; preserve P19/P20 closure and Task-13 retained re-verification semantics.
- **Tasks 14–16:** remain transitively dependent on amended Task 9 and its successor contracts. Update their frozen inventory/node references only where they mechanically enumerate changed Task-9/Task-8 interface contracts. No redesign of orchestration, shell, or verification architecture is proposed.

The narrow v1.1.1 erratum does not authorize this change. The frozen plan and spec remain immutable historical objects. A successor spec and successor plan must explicitly supersede the relevant prior clauses and V7 plan subject, with owner approval and new blob identities. The exact source list of successor documents is: (1) the Gate-0 evidence-DAG design spec, with §8.1, §8.2, §8.3, §8.6/§8.7 references and affected type/API/interface-manifest tables revised; (2) the Revision-18/V7 implementation plan, with Task 8/9 contracts, FV8/type manifest, Task 9 file inventory/tests, Task 9 acceptance nodes, and Tasks 10–16 dependent inventories/cross-references revised; and (3) the successor ruling/approval record that binds the spec and plan blobs and states their supersession. Existing approval/ruling evidence is referenced, not edited.

## 4. Future implementation surfaces and acceptance contract

Expected future write surfaces are listed in [CONTRACT_DELTA.json](../../handoffs/g0-v7-task9-interface-amendment-design-v1/CONTRACT_DELTA.json). The amendment is expected to add Task-9 ownership for the handoff type/constructor and narrowly scoped N4A output wiring because otherwise the accepted Task-8 result cannot expose the new data path. The exact accepted Task-8 behavior and all unrelated Task 1–8 paths remain protected. Candidate code must first be rebased/recreated from a fresh owner-authorized implementation base after spec/plan approval; candidate `5ac908c` is never integrated.

The future acceptance/test contract is in [ACCEPTANCE_TEST_MATRIX.json](../../handoffs/g0-v7-task9-interface-amendment-design-v1/ACCEPTANCE_TEST_MATRIX.json). Minimum categories are:

1. exact interface/schema inventory and legacy Task-8 compatibility;
2. byte-exact positive projection for every retained member and exact canonical manifest bytes;
3. measured primitive identity/provenance and exactly one measurement-leaf execution;
4. exact association among N4A result, transient application, handoff, projection, capability, and S7 generation/context;
5. one-shot lifecycle behavior, including copied/current/stale/second-use refusal;
6. no B creation for each malformed/missing/mismatched/privacy-invalid input;
7. positive additive B tree with exact parent, exact path set, exact staged/committed bytes, and no self-reference;
8. no complete-app retention, no hidden projection/primitive byte registry, no caller/provider/config selector, and no task-9 live process activity;
9. deterministic repeatability of canonical `identity.json` and clear behavior under unavailable (`NOT_OBSERVED`) source bytes.

Focused future RED must fail because the frozen APIs/types cannot transport the required members and same-invocation measured primitive. Future GREEN must prove the complete explicit handoff end-to-end on synthetic fixtures while preserving all accepted prior task behavior. These are required future test outcomes, not tests run in this design Goal.

## 5. Rollback, implementation authority, and unchanged boundaries

Rollback boundary is before any future Task-9 implementation commit. If owner review rejects the design or a new contradiction is found, leave this planning proposal as review evidence, keep the Problem open, and do not alter frozen spec/plan/Problem or rejected candidate. If an approved successor amendment is later found internally inconsistent, revert only successor planning/implementation commits on their authorized branch using a new non-destructive corrective commit; never rewrite historical artifacts or force-push.

This design does not grant implementation authority. The next phase requires explicit owner approval of the written design, then explicit approval/freezing of successor spec and plan blobs, followed by a separate implementation authorization binding exact implementation base SHA and approved plan blob and exact write paths. The authorized later phase must re-fetch the current G0 branch, verify it is compatible with approved successor refs, and remain local/synthetic within its explicit task scope. This design grants no real-archive, build/sign/codesign, profile measurement, provider/model/cloud, dependency download/install, protected media, pilot/live Stage-B, Gate-promotion, canonical-main, or unrelated architecture authority.

`docs/implementation-spec-v1.1.1-erratum.md`, the original Revision-18/V7 spec and plan blobs, their approval/ruling lineage, the open Problem record, all G0 execution ledgers/reviews, and rejected candidate `5ac908cf46ce19076af66f2926fd32ceccc9d291` remain immutable historical evidence. The owner may decide to supersede only the relevant current Gate-0 spec/plan interfaces through new versioned artifacts.

## 6. Six-cycle refinement record

### Cycle 1 — Freshness and subject binding

Fetched origin and verified `main == origin/main` at `72c71b7`; verified the exact G0, frontier, and execution-package refs and the two frozen blob identities. Verified the durable Problem identity/severity/status, accepted Task 1–8 state, rejected candidate SHA, and focused six-failure/one-pass result from current G0 artifacts. Kept all source SHAs/objects immutable. The requested G0 continuation file expected a different older head; current fetched branch reality and current V2 frontier take precedence. Design base is the exact current G0 head `4c1e39b`.

### Cycle 2 — Coverage

Mapped each required retained byte member, both elided digest members, the five-field primitive, S7 parent relation, B self-reference prohibition, capability ownership, privacy boundary, and transient-app lifetime. This falsified “projection type only”: it can represent more bytes but still does not deliver them or the primitive to N4B. Added the eighth `identity.json` member explicitly and bound its contents to the already measured primitive without adding primitive fields or post-B identity.

### Cycle 3 — Dependency and type consistency

Traced `N4A boundary → N4AProductionResult → N4ASealHandoff → SignedImageProjection/identity.json → seal_n4b → S9/B → Tasks 10–16`. The frozen Task-8 result shape is a shared boundary, so the proposal adds one result field and exact alias/identity invariants rather than changing the four existing fields. Task 9’s seal consumes one object containing the required data, removing caller-selected pairing. Later consumers remain downstream of S9; N5 still uses the transient app.

### Cycle 4 — Authority, evidence, and safety

Required one existing N4A measurement leaf and forbade a second measurement or recomputation path. Limited registry use to exact-instance/lifecycle/single-use validation; all transported bytes and primitive remain explicit handoff fields. Prohibited zero/empty fallback, app-path source selection, ambient registries as data stores, oracle awareness, durable complete-app data, provider/runtime selectors, and evidence-class upgrades. Any absent source byte blocks before B.

### Cycle 5 — Minimality and compatibility

Compared A/B/C on the same trade-off axes. Selected B because A is incomplete and C has a cross-pairing hole unless it grows another binding object. Preserved Tasks 1–7 and Task-8's current fields/semantics, changing only the additive Task-8 output contract and dependent Task-9 interfaces/tests; enumerated where Tasks 10–16 need mechanical reference updates. Kept spec, plan, and ruling as separate successor artifacts and left all originals untouched.

### Cycle 6 — Adversarial independent challenge

Tried to falsify B with stale/copy capabilities, second use, cross-generation primitive/projection, application mismatch, omitted retained member, malformed index/manifest, privacy-invalid bytes, serialized capability/source path, malformed canonical bytes, partial B, and post-B self-reference. The design now requires exact alias checks, a registry that cannot source data, a no-follow source capture rooted only in the exact registered application handle, full validation before B, byte comparison after staging, and refusal tests for every case. The successor spec must enumerate the closed identity-manifest field table and pin the specified canonical byte grammar with a literal vector; it may not weaken or reinterpret the closed five-field primitive or member/privacy rules.

## 7. Self-review and disposition

- No implementation or test execution is claimed.
- All names and future SHAs are either explicitly marked proposed/not yet created or omitted; no successor blob/commit SHA is fabricated.
- Frozen subjects, Problem, and rejected candidate are distinguished from the recommended design.
- Missing data fails closed; no default bytes or hidden transport are permitted.
- The source observer/handoff constructor is fully specified as one verifier-owned, exact-handle-only, no-follow operation; it is a proposed future interface surface, not current Task-8 acceptance.
- The canonical `identity.json` byte grammar is specified here; the successor spec must enumerate the exact field table and pin the byte vector before implementation.
- No unfilled work markers remain in this artifact.

**Disposition:** design proposal ready for owner review. No implementation plan is included or authorized here.
