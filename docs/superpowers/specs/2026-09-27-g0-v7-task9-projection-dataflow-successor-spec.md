# Gate-0 V7 Task-9 projection/dataflow successor specification

**Status:** proposed successor specification; owner approval required; not implementation authority  
**Supersedes on approval:** only the directly dependent Task-8/Task-9 interface clauses and Task-9 downstream inventories named in §10. The frozen predecessor remains immutable historical evidence.  
**Approved design input:** `planning/g0-v7-task9-interface-amendment-design-v1` at `51a9c94fed7a440f03315ca398316fe20bcdf153`, design content checkpoint `a8a0b49369d9bfaac3b1a41ce87211c3206ad1ba`.  
**Proposed future implementation base:** `4c1e39b4c069bdfc7df96f613a1b77d6d3a77df2`, subject to §11 and separate owner authorization.  
**Scope:** local/synthetic Task-8 additive handoff and Task-9 projection/seal contract; no product or test implementation is authorized here.

## 1. Purpose and authority

This specification closes the interface/dataflow defect recorded as `P-G0R-T9-PROJECTION-DATAFLOW` (`OPEN`, `LOAD_BEARING`, family `N4B_PROJECTION_INTERFACE_DATAFLOW`). Frozen `seal_n4b(s7, capability)` cannot receive the already measured N4A primitive and complete byte projection. The accepted Task-8 primitive-consumption behavior is preserved and shares one capability claim with N4B sealing.

This is a proposal for owner review. It does not activate implementation authority, pilot/live work, Gate promotion, canonical-main integration, protected/archive media, build/sign/codesign, profile measurement, provider/model/cloud activity, or dependency installation/download. No tests or product implementation are performed by this specification Goal.

## 2. Normative terms and evidence state

`MUST`, `MUST NOT`, and `SHALL` are normative. The only evidence classes remain `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is an availability/status condition. Missing or unavailable bytes are `NOT_OBSERVED` and cause refusal; they are never converted to empty or zero evidence.

The source of retained bytes is the exact registered transient application created by the same N4A invocation. The fixed measurement leaf remains the sole producer of the existing five-field primitive, is called exactly once, and its exact returned object is forwarded unchanged. No output equivalence or later recomputation claims a historical physical observation.

## 3. Exact fixed member set

S9/B contains exactly these eight regular files beneath the existing generation-scoped flat projection directory `S9/` (the root name is a logical path prefix; the implementation must use the repository’s already-frozen concrete generation prefix unchanged):

| Manifest member key | Fixed file name | Source / rule |
|---|---|---|
| `executable_code_region` | `executable-code-region.bin` | exact `[0, codeLimit)` bytes |
| `info_plist` | `Info.plist` | exact `Contents/Info.plist` bytes |
| `code_resources` | `CodeResources` | exact `Contents/_CodeSignature/CodeResources` bytes |
| `superblob_index` | `superblob-index.bin` | exact 12-byte superblob header plus all five 8-byte `(type, offset)` entries; 52 bytes for frozen supported schema |
| `code_directory` | `CodeDirectory` | exact complete blob bytes |
| `entitlements_blob` | `Entitlements.blob` | exact complete blob including 8-byte blob header |
| `der_entitlements_blob` | `DER-Entitlements.blob` | exact complete blob |
| `identity` | `identity.json` | canonical bytes defined in §8 |

The exact `source_member_mapping` values are: executable region `Contents/MacOS/StageBSandboxRunner@[0,codeLimit)`; Info.plist `Contents/Info.plist`; CodeResources `Contents/_CodeSignature/CodeResources`; superblob index `Contents/MacOS/StageBSandboxRunner@LC_CODE_SIGNATURE.dataoff[0,52)`; CodeDirectory `LC_CODE_SIGNATURE.superblob.type=CodeDirectory`; Entitlements `LC_CODE_SIGNATURE.superblob.type=Entitlements`; DER-Entitlements `LC_CODE_SIGNATURE.superblob.type=DER-Entitlements`; identity `S9/identity.json` (generated, not source-captured). These descriptors are verifier constants, never caller-selected paths.

The first seven values are source bytes and remain byte-identical from source capture through projection, staging, commit blob, and committed-tree reread. `Requirements` and `CMS-Signature` preimage bytes MUST NOT be retained. Only `requirements_blob_sha256` and `cms_signature_blob_sha256` are retained in `identity.json`, subject to the predecessor’s P12/P20 meaning. Missing, unreadable, ambiguous, symlinked, non-regular, malformed, truncated, overlapping, aliased, or out-of-range inputs refuse before B. No zero or empty fallback is permitted. There is no ambient/latest projection and no caller-supplied path, file/member list, provider, parser, callback, strategy, or source selector.

The superblob index has five entries, each containing only `(type, offset)`; no length is stored in the index. Blob length is validated using each blob’s own header and neighboring offsets / declared superblob length. The frozen supported CodeDirectory has seven special slots: −1 retained Info.plist; −2 elided Requirements digest; −3 retained CodeResources; −4 all-zero unbound structural state; −5 retained Entitlements; −6 all-zero unbound structural state; −7 retained DER-Entitlements. Slots −4/−6 are not evidence values and are outside P20.

## 4. Types and identity requirements

All public value types below are frozen dataclasses. `bytes` means immutable Python `bytes`; SHA-256 text is exactly 64 lowercase hexadecimal ASCII characters. Tuple order is fixed as stated. No field may contain a filesystem path except the static member-path constants in the manifest table; source paths and app paths are never values in these types.

```python
@dataclass(frozen=True)
class SignedImageProjection:
    executable_code_region_bytes: bytes
    info_plist_bytes: bytes
    code_resources_bytes: bytes
    superblob_index_bytes: bytes
    code_directory_bytes: bytes
    entitlements_blob_bytes: bytes
    der_entitlements_blob_bytes: bytes
    requirements_blob_sha256: str
    cms_signature_blob_sha256: str
    special_slot_state: tuple[tuple[int, bytes], ...]  # exactly slots -1 through -7 in that order
    signing_time_stable_code_directory_identity: "CodeDirectoryIdentity"
    canonical_identity_json_bytes: bytes

@dataclass(frozen=True)
class CodeDirectoryIdentity:
    sha256: str
    code_limit: int
    page_size: int
    code_slot_sha256: tuple[str, ...]       # index order; count equals nCodeSlots
    special_slot_sha256: tuple[tuple[int, str | None], ...]  # -1..-7; None only at -4/-6

@dataclass(frozen=True)
class VerifiedSignedImageProjectionSource:
    source_application: N4ATransientApplication
    generation_identity: str
    repository_context: VerifiedRepositoryContext
    executable_code_region_bytes: bytes
    info_plist_bytes: bytes
    code_resources_bytes: bytes
    superblob_index_bytes: bytes
    code_directory_bytes: bytes
    entitlements_blob_bytes: bytes
    der_entitlements_blob_bytes: bytes
    requirements_blob_sha256: str
    cms_signature_blob_sha256: str
    special_slot_state: tuple[tuple[int, bytes], ...]
    code_directory_identity: CodeDirectoryIdentity
    _capture_registration: object  # private exact-instance provenance token; never serialized

@dataclass(frozen=True)
class N4ASealHandoff:
    measured_primitive: N4ABoundaryPrimitive
    capability: N4ASealCapability
    projection: SignedImageProjection
    source_application: N4ATransientApplication  # transient exact-instance link; never serialized
```

`N4ASealHandoff` is defined in `src/gate0/feasibility/macos_stage_b_evidence_constants.py` as a frozen dataclass declared without `slots=True` (or with an explicit `__weakref__` slot if slots are introduced later), so instances are weak-referenceable. `src/gate0/feasibility/macos_stage_b_evidence_boundary.py` imports `weakref` and stores `weakref.ref[N4ASealHandoff]`; this is a non-owning reference to the exact registered handoff instance.

The `generation_identity` field and parameters have exact existing runtime type `str`; `VerifiedRepositoryContext` is the exact existing registered context type. No generation/context alias is introduced.

`CodeDirectoryIdentity.sha256` is SHA-256 of the exact CodeDirectory bytes. `code_limit`, `page_size`, ordered code-slot SHA-256 values, and ordered special-slot digest state are parsed from and validated against that same CodeDirectory. `special_slot_sha256` has exactly seven entries in order −1…−7; the −4 and −6 values are `None`, while their all-zero bytes are represented only in `SignedImageProjection.special_slot_state` as structural state. Requirements’ digest equals slot −2. No standalone team-identifier field is permitted. The team identifier remains structurally embedded in retained CodeDirectory bytes; do not claim it is absent. No declared/textual team identifier, certificate common name, email, personal name, designated-requirement expression, or CMS preimage is retained.

`N4AProductionResult` retains its existing fields and meanings, and adds one field:

```python
@dataclass(frozen=True)
class N4AProductionResult:
    primitive: N4ABoundaryPrimitive
    seal_capability: N4ASealCapability
    transient_application: N4ATransientApplication
    renderer_output_s2: FrozenArtifact
    n4b_handoff: N4ASealHandoff
```

This five-field shape is the final additive runtime contract. The required `n4b_handoff` field is introduced atomically with the N4A boundary constructor update that supplies the complete registered handoff. No intermediate task may make this field required before updating every existing constructor in the same task; no optional/default placeholder, fabricated handoff, or compatibility shim is permitted.

The following are exact `is` identity invariants at construction and before sealing:

```python
result.primitive is handoff.measured_primitive
result.seal_capability is handoff.capability
result.transient_application is handoff.source_application
registry_compatibility_primitive is handoff.measured_primitive  # while live, before either claim
```

The handoff projection and source belong to that exact application, generation, repository context, and invocation. `N4ASealHandoff` is constructed only by the verifier-owned N4A boundary after the one fixed measurement leaf returns and source capture/projection validation succeeds.

## 5. Exact APIs

```python
def capture_signed_image_projection_source(
    application: N4ATransientApplication,
) -> VerifiedSignedImageProjectionSource: ...

def project_signed_image(
    source: VerifiedSignedImageProjectionSource,
    measured_primitive: N4ABoundaryPrimitive,
) -> SignedImageProjection: ...

The implementation plan decomposes parsing from final projection assembly with this private helper in `src/gate0/feasibility/macos_stage_b_evidence_projection.py`:

```python
def _parse_signed_image_projection_source(
    source: VerifiedSignedImageProjectionSource,
    measured_primitive: N4ABoundaryPrimitive,
) -> _ParsedSignedImageProjection: ...
```

`_ParsedSignedImageProjection` is private to that module and contains only validated parsed values and references to the exact retained source bytes needed to construct `SignedImageProjection`. Task 4 owns this parser/helper; Task 5 owns `project_signed_image`, closed canonical serialization, and the public complete projection.

def seal_n4b(
    s7: S7AnchorCreateResult,
    handoff: N4ASealHandoff,
) -> SealResult: ...

def _consume_n4a_primitive(
    capability: N4ASealCapability,
    repository_context: VerifiedRepositoryContext,
) -> N4ABoundaryPrimitive: ...
```

The source-capture operation derives all paths, member names, parser choice, and expected context from the exact verifier-registered application. It accepts no additional selector argument. `project_signed_image` accepts the already verified source and exact measured primitive, creates the closed manifest bytes, and never computes a new primitive. `seal_n4b` has no projection parameter and no registry primitive read. The legacy consumer signature and observable behavior remain unchanged.

## 6. One shared atomic capability claim

`src/gate0/feasibility/macos_stage_b_evidence_boundary.py` owns the registry and exactly one module-level `_REGISTRY_LOCK = threading.Lock()`. The lock is created once when that module is imported, is non-reentrant, and lives for the module/process lifetime. It is non-reentrant because each registry operation is designed to acquire once and inner helpers are explicitly lock-free; a reentrant lock would conceal accidental nested acquisitions and blur the critical-section boundary. It protects every read and write of `_REGISTRY` for every registered handle kind; all such operations use short `with _REGISTRY_LOCK` sections. No file I/O, parser work, Git operation, callback, or other external/helper operation occurs while the lock is held. Helpers called inside a critical section are lock-free “already locked” operations; no code reacquires this non-reentrant lock.

An N4A seal-capability registry record is exactly the existing eight-tuple shape repurposed as `(handle, context, generation_identity: str, kind, used: bool, compatibility_primitive: N4ABoundaryPrimitive | None, handoff_registration: tuple[weakref.ReferenceType[N4ASealHandoff], object] | None, lifecycle_token: object | None)`. The boundary module imports `weakref`. Slot 6 contains `(weakref.ref(handoff), capability_lifecycle_token)`; the token is the exact object in slot 7. The weak reference is non-owning. No handoff/projection object, bytes, app path, or primitive copy is stored. `used` at slot 4 is the sole N4A shared claim bit; there is no second consumed boolean or second claim map. Other handle kinds retain their exact current tuple layout and state transitions, including their unused/default slot behavior; this change does not impose the N4A tuple interpretation on them.

Both consumers call this exact private helper, owned by the boundary module:

```python
def _claim_n4a_lifecycle(
    capability: N4ASealCapability,
    repository_context: VerifiedRepositoryContext,
    *,
    claimant: str,
    handoff: N4ASealHandoff | None = None,
) -> N4ABoundaryPrimitive | None: ...
```

The same module owns this registration helper, called once by the verifier-owned N4A boundary after it constructs the complete handoff:

```python
def _bind_n4a_handoff(
    capability: N4ASealCapability,
    handoff: N4ASealHandoff,
) -> None: ...
```

It stores `weakref.ref(handoff)` with the exact lifecycle token from registry slot 7 in slot 6. It does not retain the handoff or dereference/copy its projection.

Only `claimant == "legacy_consume"` with `handoff is None`, or `claimant == "n4b_seal"` with the exact registered handoff, is valid. Under one uninterrupted `_REGISTRY_LOCK` critical section the helper checks exact capability identity, exact context identity, generation string equality, kind, lifecycle registration, expected handoff identity where applicable, and `used is False`. N4B validation loads the referent once and requires `registered_handoff_ref() is handoff`; it MUST NOT use dataclass value equality, weak-reference equality, `id(handoff)`, or a numeric identity fallback. A dead referent refuses closed. A live copied or independently reconstructed value-equal handoff refuses because the registered referent is not that object. Any forged/copied/stale/cross-context/cross-generation/mismatched input refuses without changing the live record or slot. For legacy consumption only, it validates and retrieves the compatibility primitive through `_take_compatibility_primitive(record)`, then sets `used=True` and clears slot 5 before releasing the lock; it returns that exact object. For N4B, the helper never reads slot 5: after all exact ownership checks it sets `used=True`, clears slot 5 by constructing the replacement record from slots 0–4 and 6 only, and returns `None`. `seal_n4b` serializes `handoff.measured_primitive` only. The legacy wrapper returns the helper’s exact primitive.

The claim lock ends immediately after this state transition. N4B then validates primitive/projection content outside the lock. Thus valid ownership followed by malformed content remains consumed and creates no B; invalid impostors leave the original usable. Legacy-first blocks N4B, N4B-first blocks legacy consumption, and simultaneous valid claims permit at most one success. `_take_compatibility_primitive` is called only for the legacy claimant and is the instrumented no-registry-source proof seam; the N4B tests replace it with a function that raises and prove successful sealing never calls it. Reading `result.primitive` as ordinary result data is not a claim.

Forged/copied/stale capabilities, reconstructed/copied/stale handoffs, and cross-context/generation combinations refuse before changing the live original. Exact handoff cases include copied handoff while original is live, a reconstructed value-equal handoff, a dead registered weak referent, a stale prior-generation handoff, and an unrelated handoff with the same field values. Tests prove acceptance structurally through `registered_handoff_ref() is handoff`, without attempting probabilistic object-ID reuse. Registry/source instrumentation also proves there is no fallback to projection or primitive bytes. Once exact live ownership is established, N4B claims before validating content. Malformed content after that claim remains consumed and creates no B; retry with altered content refuses. There is no recovery lookup, fallback registry read, side map, or ambient state.

## 7. Projection parser, seal tree, and privacy invariants

The parser validates Mach-O/superblob boundaries, all index offsets and blob headers, CodeDirectory relationships and special slots, retained/elided disjointness, member digest rules, and canonical manifest shape. Any invalidity refuses before creating B. No partial tree or commit is left behind.

On success, `parent(B) == S7`; B’s tree is exactly S7’s tree plus the eight fixed S9 files. Every inherited entry is unchanged. Every new blob is reread from B and compared byte-for-byte with the corresponding explicit handoff projection member. No complete app, source tree, source/application path, registry content, capability token, handoff source link, or personal value is durable. Requirements/CMS bytes are absent. Evidence classes remain unchanged and unavailable observations remain `NOT_OBSERVED`/refusal.

There is no B commit SHA, B tree SHA, post-B blob identity, or other post-B-only identity in `identity.json`; S10 remains the forward-only identity home. Parent/additivity, P12/P13/P20, special-slot semantics, and the predecessor’s S8/N5 subject rules remain in force.

## 8. Closed `identity.json` schema and canonical byte vector

Top-level object keys are exactly, in schema-defined inventory (serialization order is UTF-8 bytewise key order):

| Key | Type / closure |
|---|---|
| `schema_version` | string, exact value `G0_S9_IDENTITY_V1` |
| `members` | object of exactly eight string keys from §3; each value is its exact fixed file name from §3 |
| `source_member_mapping` | object with exactly the same eight keys, each value the exact fixed bundle-relative source descriptor in §3; descriptors contain no absolute or temporary app path |
| `code_directory_identity` | object with exactly `sha256` string, `code_limit` integer, `page_size` integer, `code_slot_sha256` array of lowercase SHA-256 strings in slot order, `special_slot_sha256` array of exactly seven objects `{slot: integer, sha256: string|null}` in slot order −1…−7; null only for −4 and −6 |
| `requirements_blob_sha256` | lowercase SHA-256 string equal to special slot −2 |
| `cms_signature_blob_sha256` | lowercase SHA-256 string |
| `n4a_boundary_primitive` | object with exactly `format`, `renderer_input_sha256`, `renderer_input_octets`, `signer_entitlements_sha256`, `signer_entitlements_octets`; exact original types and values, fixed format `N4A_BOUNDARY_PRIMITIVE_V1` |

No unknown, missing, extra, renamed, wrong-type, duplicate, or null field is accepted. Prohibited values/keys include any standalone team identifier; personal name, email, certificate common name, designated-requirement text or digest proxy; Requirements or CMS bytes; application/source paths; capability, registry, capture-registration or handoff tokens; B commit/tree/blob identity; post-B-only identity; extra primitive fields; provider/parser selectors.

Canonical serialization is: UTF-8 without BOM; object keys sorted lexicographically by their UTF-8 byte sequences; arrays preserve only the explicit orders defined above; quote, reverse solidus and control characters use shortest valid JSON escapes; all other Unicode scalar values emit directly in UTF-8 without normalization; integers use base-10 without leading zeros except zero; booleans and null use lowercase JSON tokens; no insignificant whitespace; no final LF. There are no floating-point values. The implementation plan’s Task 5 carries a synthetic literal fixture and exact byte hex/SHA-256 assertion generated solely from values included in the plan; it is not derived from protected or archive media. (See `canonical_identity_fixture` in the acceptance matrix, which binds the complete literal vector.)

## 9. Direct downstream contract delta only

Tasks 1–7 remain unchanged. Task 8 changes only add the handoff result field, exact alias identity checks, its interface manifest, and shared claim interaction while preserving the primitive leaf/schema and legacy consume behavior. Task 9 changes the handoff seal input, full projection representation, canonical identity member, and the direct tests/inventory. Task 10 continues using the exact transient app as N5 subject and cannot retarget through handoff/S9. Task 11 consumes the approved manifest and preserves P19/P20 plus the existing two-member measurement-only digest key set. Tasks 12–14 and 16 update only direct S9 member/interface inventory references. Task 15 has no behavior or authority change. No unrelated behavior is redesigned.

## 10. Frozen predecessor and supersession boundary

The immutable predecessor spec blob is `21e651503bff6dc2b369ad45923d16a3af8adf1c`; frozen predecessor plan blob is `aad90adfedd616eee25b8302ce4f937130462bd6`. The narrow v1.1.1 erratum is not authority for this change. On owner approval, this successor is proposed to supersede only affected §8 N4A/N4B/projection/manifest clauses, the shared type/interface manifest, Task 8/9 implementation contracts, and dependent Task 10–16 inventory references stated in §9. All other predecessor decisions and artifacts remain unchanged and immutable.

Rejected candidate `5ac908cf46ce19076af66f2926fd32ceccc9d291` is evidence only and MUST NOT be an implementation base, patch source, or implementation template. Its reported focused result remains six failures/one pass. The current Problem stays OPEN until separately resolved by authorized implementation and disposition.

## 11. Future base and implementation boundaries

At Goal preflight the expected current G0 head is `4c1e39b4c069bdfc7df96f613a1b77d6d3a77df2`; design approval states the lawful future base is that exact head if it remains current/compatible when separate implementation authorization is issued. It is not a new SHA or permission to implement. Any advancement, divergence, or incompatible subject before execution requires a fresh base decision and candidate recreation/rebase only under separate owner authority; never use the rejected candidate.

Proposed product write paths are exactly:
- `src/gate0/feasibility/macos_stage_b_evidence_constants.py`
- `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`
- `src/gate0/feasibility/macos_stage_b_evidence_projection.py`
- `src/gate0/feasibility/macos_stage_b_evidence_seal.py`

Proposed test write paths are exactly:
- `tests/gate0/unit/evidence_dag_fixtures.py`
- `tests/gate0/unit/evidence_dag_interface_manifest.py`
- `tests/gate0/unit/test_evidence_boundary.py`
- `tests/gate0/unit/test_evidence_projection.py`
- `tests/gate0/unit/test_evidence_seal.py`

No additional product or test paths are proposed. Planning artifacts in this proposal do not authorize implementation-time evidence writes beyond the exact evidence inventory to be named in the separate owner-approved authority packet. If execution proves another path unavoidable, stop and request scope expansion before editing it.

## 12. Six fresh V3 refinement cycles

1. **Exact-instance/lifetime falsification:** challenge copied, reconstructed value-equal, dead-referent, stale-generation, and unrelated value-equal handoffs; require `registered_handoff_ref() is handoff`; prohibit numeric-ID reuse tests and projection/primitive fallback.
2. **Dependency graph:** enumerate every task output and input; confirm no task consumes an API created by a later task and identify base-provided interfaces explicitly.
3. **TDD executability:** check every task's intended RED failure and GREEN pass against only that task plus predecessors; reject collection/import failures as RED evidence.
4. **Path/commit ownership:** count each Files block and compare its RED, implementation, GREEN, and commit path sets; keep the exact product/test/evidence inventories.
5. **Candidate/evidence separation:** attempt to place a product/test path in any post-freeze commit; require candidate freeze first and evidence-path-only commits afterward, with candidate invalidation on later source/test byte changes.
6. **Authority/freeze durability:** verify `allowed_globs: []`, refreshed content blob bindings, placeholder-free durable handoff, no self-referential SHA requirement, proposed-only authority, and open Problem state.

The resulting acceptance matrix and durable handoff record these six V3 checks and the final Git blob bindings.

## 13. Acceptance and verification boundary

Future separately authorized implementation must pass every category in `TRACEABILITY_MATRIX.json`, use test-driven-development RED evidence before each behavior change, use `systematic-debugging` after unexpected failures, and finish with `verification-before-completion`. The existing manifest support module is data-only, not a pytest module. The existing interface-manifest test entrypoint is `tests/gate0/unit/test_evidence_constants.py::test_plan_owned_interface_manifest_is_unique_and_complete`; the successor exact-shape assertion is planned in the already authorized `tests/gate0/unit/test_evidence_boundary.py::test_successor_interface_manifest_matches_frozen_spec`.

The established broad local/synthetic regression is `PYTHONPATH=.:src .venv-gate0/bin/pytest -q -ra tests/gate0/unit`. At the exact current G0 execution subject the accepted history records `1341 passed` for `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit`; that is historical baseline evidence, not a predicted future count. Future success means all collected Gate-0 unit cases pass with zero failures/errors/unexpected xpasses. The `-ra` summary must be retained: every skip/xfail is enumerated by node id and reconciled to its existing reason/accepted inventory; no skip/xfail may be introduced to hide a regression. The unit suite is restricted to local/synthetic tests; no provider/model/cloud, protected/archive media, build/sign/codesign, profile measurement, live Stage-B, or dependency installation is authorized. Focused Task-8/9 tests alone do not satisfy broad regression.

These are future commands, not commands run now. No runtime, media, network, build, or test execution is asserted by this proposal.


### Canonical fixture vector

The following single-line UTF-8 JSON is the exact 2,110-byte fixture (no BOM, no LF). Its SHA-256 is `44391c8f9e0bde48dd2a5738526428f993056e7bf1a3a211f2f9def8b78ec310`. Synthetic values are illustrative only and are not measured media evidence.

```json
{"cms_signature_blob_sha256":"8888888888888888888888888888888888888888888888888888888888888888","code_directory_identity":{"code_limit":3,"code_slot_sha256":["2222222222222222222222222222222222222222222222222222222222222222"],"page_size":4096,"sha256":"1111111111111111111111111111111111111111111111111111111111111111","special_slot_sha256":[{"sha256":"3333333333333333333333333333333333333333333333333333333333333333","slot":-1},{"sha256":"4444444444444444444444444444444444444444444444444444444444444444","slot":-2},{"sha256":"5555555555555555555555555555555555555555555555555555555555555555","slot":-3},{"sha256":null,"slot":-4},{"sha256":"6666666666666666666666666666666666666666666666666666666666666666","slot":-5},{"sha256":null,"slot":-6},{"sha256":"7777777777777777777777777777777777777777777777777777777777777777","slot":-7}]},"members":{"code_directory":"CodeDirectory","code_resources":"CodeResources","der_entitlements_blob":"DER-Entitlements.blob","entitlements_blob":"Entitlements.blob","executable_code_region":"executable-code-region.bin","identity":"identity.json","info_plist":"Info.plist","superblob_index":"superblob-index.bin"},"n4a_boundary_primitive":{"format":"N4A_BOUNDARY_PRIMITIVE_V1","renderer_input_octets":12,"renderer_input_sha256":"9999999999999999999999999999999999999999999999999999999999999999","signer_entitlements_octets":5,"signer_entitlements_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"requirements_blob_sha256":"4444444444444444444444444444444444444444444444444444444444444444","schema_version":"G0_S9_IDENTITY_V1","source_member_mapping":{"code_directory":"LC_CODE_SIGNATURE.superblob.type=CodeDirectory","code_resources":"Contents/_CodeSignature/CodeResources","der_entitlements_blob":"LC_CODE_SIGNATURE.superblob.type=DER-Entitlements","entitlements_blob":"LC_CODE_SIGNATURE.superblob.type=Entitlements","executable_code_region":"Contents/MacOS/StageBSandboxRunner@[0,codeLimit)","identity":"S9/identity.json","info_plist":"Contents/Info.plist","superblob_index":"Contents/MacOS/StageBSandboxRunner@LC_CODE_SIGNATURE.dataoff[0,52)"}}
```
