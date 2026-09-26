# Root-O RECERT-001 authority-boundary remediation design

**Prompt:** `ROOT_O_RECERT_001_AUTHORITY_BOUNDARY_DESIGN_SPEC_CORRECTION_V2`
**Status:** Corrected design ready for owner review; no implementation authority
**Design base:** canonical `main` at `72c71b7474968fa2dc88ecf9145489226a4cc986`
**Affected candidate:** `79770e70472b261b94dd53acaf0b13a4ba720a57`
**Finding evidence:** `19f96fe41852ef1856e608c86107992ae54111e1`
**Admin/bootstrap evidence commit:** `7099f3a4689c7c6e56ac4dd85cf78b5d76184003`
**Historical owner-envelope source commit:** canonical `main` at `72c71b7474968fa2dc88ecf9145489226a4cc986`
**Historical owner-envelope blob:** `6ebcf8109199db5e03f5d805fbc2441cd2d5d1dc`
**Digest-preimage blob:** `89a295cedc8d5bdb6aebc95662f7456d9395ce7e`

## 1. Problem and evidence anchors

Root-O final recertification confirmed `PROB-ROOT-O-RECERT-001` as a goal-blocking `authority_bypass` on the exact software candidate. Its finding names `src/vip_fvs/real_source_service.py`, `src/vip_fvs/pilot_authorization.py`, `src/vip_fvs/cli.py`, and `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`. The terminal review explicitly stopped without repair. The independently verified refs are recorded above; the owner-envelope and digest-preimage source artifacts are at the design base.

On candidate `79770e7`, the CLI loads the owner envelope and calls `require_prepare_authorization()` before `_real_runtime(args)`, then checks again after runtime setup. It subsequently projects values into a caller-created dictionary and passes that dictionary to `prepare_real_source()`. The exported service rejects only `None`, strings, bytes, and paths, then calls `_validate_prepare_authorization()`, which accepts mappings or arbitrary objects, checks a weaker set of selected values, allows missing expiry and record/policy/scope digests, accepts a stage superset, and permits an unbound `None` selected stream. The direct adversarial path described in the findings passed on the exact candidate.

The service later validates that caller-supplied object again immediately before publication, but this is the same weaker check. Bundle construction takes policy/scope references from that object and generates local digest fallbacks when values are absent. Thus CLI validation does not establish authority for alternate direct callers, and the publication check repeats rather than repairs the authority gap.

Evidence documents: [Root-O FINDINGS.json](https://github.com/Centaurioun/video-intelligence-pipeline/blob/19f96fe41852ef1856e608c86107992ae54111e1/.orchestration/software-architecture-completion-20260925-v1/goals/root-o-final-recertification-v1/FINDINGS.json), [terminal REVIEW.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/19f96fe41852ef1856e608c86107992ae54111e1/.orchestration/software-architecture-completion-20260925-v1/goals/root-o-final-recertification-v1/REVIEW.md), [owner envelope](https://github.com/Centaurioun/video-intelligence-pipeline/blob/72c71b7474968fa2dc88ecf9145489226a4cc986/docs/agent-runs/run-20260921-real-source-fvs-acceptance/owner-authorization-envelope.json), [digest preimages](https://github.com/Centaurioun/video-intelligence-pipeline/blob/72c71b7474968fa2dc88ecf9145489226a4cc986/docs/agent-runs/run-20260921-real-source-fvs-acceptance/authorization-digest-preimages.md), and [owner request](https://github.com/Centaurioun/video-intelligence-pipeline/blob/72c71b7474968fa2dc88ecf9145489226a4cc986/docs/agent-runs/run-20260921-real-source-fvs-acceptance/OWNER_AUTHORIZATION_REQUEST.md).

## 2. Trust and threat model

The trusted input is the exact local owner-created authorization artifact selected for the invocation. Trust means that the application reads that artifact and confirms its closed structure, canonical `record_digest`, required owner-supplied policy/scope digests, validity window, revocation/local-only fields, and exact binding to the requested operation. A constructed `PilotAuthorization`, arbitrary Python object, or caller-created mapping is data only; its type or fields confer no authority.

`record_digest` is SHA-256 over the established canonical JSON representation of the complete flat artifact with only `record_digest` omitted. It binds record contents and allows the CLI/service to detect that the same record is being used. It is a content/consistency and TOCTOU binding only. It is not a digital signature, proof of owner identity, tamper-resistant storage, or cryptographic authentication.

Required adversarial resistance covers accidental alternate call paths, a direct service caller bypassing CLI preflight, missing or malformed fields, stale/changed artifact contents between phases, and caller-created objects or mappings. An attacker with unrestricted ability to create arbitrary owner-looking files, choose the artifact path, and control every invocation input is outside this non-cryptographic trust model unless higher repository authority is later changed. This design does not claim protection from that attacker.

## 3. Approved architecture

Use artifact-bound real-source service authorization with one canonical validator:

1. CLI preflight loads the exact local authorization artifact and runs the canonical prepare-authorization semantic validator before opening/constructing the runtime.
2. Successful preflight returns an accepted projection containing the validated artifact values plus its exact `record_digest`. The CLI pins that digest for the service handoff.
3. The service request carries the authorization artifact path and pinned digest as authority references. It does not carry a mapping or manually constructed authorization object as authorization truth.
4. Before service operational side effects, the service reloads that path, verifies that its `record_digest` equals the CLI pin, and invokes the same canonical semantic validator against the service request and actual runtime semantic identity.
5. Immediately before publishing any output artifact, the service repeats reload, digest comparison, and semantic validation against the now-current operation context. If any predicate fails, publication stops.
6. Only the validated projection supplies ReviewBundle policy references and `policy_digest`/`scope_digest` values.

`pilot_authorization.py` owns the only canonical prepare-authorization semantic policy. The existing exported `require_prepare_authorization()` may be refactored into the canonical entry point or replaced by a clearly named canonical validator. The service must not retain an independent weaker `_validate_prepare_authorization()` policy. A shared internal pure validation helper is acceptable only if CLI and service both route through the same public semantic entry point and there is one source of authorization truth.

The artifact loader remains responsible for closed JSON shape and record-digest integrity. The canonical semantic validator is responsible for required fields and all operation-specific validity/scope checks. Error translation at CLI/service boundaries may differ, but semantic acceptance may not.

## 4. Authorization lifecycle and ordering

The lifecycle is explicitly staged so artifact authorization cannot touch source media before approval:

**A. Artifact-only validation.** Read only the selected authorization artifact. Validate closed JSON/schema shape, canonical `record_digest`, required field types, expiry/revocation/local-only state, operation purpose/stage semantics, and policy/scope digest preimages insofar as inputs exist in the artifact and invocation facts. Treat declared source/model/index/output/run roots and source path only as lexical/path values; do not call source-path `is_file()`, `exists()`, `stat()`, or `resolve()` in A. No source-media `open`, read, hash, probe, or decode occurs in A.

**B. Source-identity validation.** Only after A succeeds, verify the source is the authorized regular file, access/hash its bytes, and compare exact authorized source path, digest, and revision.

**C. Runtime/operation validation.** After A and B, compare actual semantic-space/runtime facts where observable. Only after C succeeds may probe/index/retrieve/refine proceed.

The CLI performs A before runtime construction; after runtime construction it performs B and C before service handoff. The service reloads the artifact and independently repeats A, then B and C before its own operation. It pins the same `record_digest` across phases. Publication reload/revalidation repeats the applicable stages and compares the exact pin before the first publication write. The existing `PilotAuthorization.__post_init__()` calls `source_path.is_file()`, so artifact representation/construction must be refactored to keep parsing and stage A media-side-effect-free. This is a design requirement only.

CLI validation must happen before runtime construction, decoder/model work, index creation/mutation, probe/output writes, or other operational effects initiated by the CLI. The service independently repeats validation before its own operational effects because it is an exported direct-call boundary. Runtime construction is already done by the caller for direct service use; the service must refuse before its own probe, directory creation, retrieval/index operation, or publication if authorization validation fails.

At publication, revalidation must occur before the first publication write (including refinement artifact creation), not merely before ReviewBundle save. Preparation work may already have produced probe/index artifacts by then; the late check prevents newly publishing a refinement/bundle under stale authority but cannot roll back prior operation effects.

## 5. Design-level request/interface contract

The future `RealSourceRequest` contract must make authority explicit without treating values as authority:

- `authorization_path`: path to the one local owner artifact to reload;
- `authorization_record_digest`: exact digest pinned by CLI preflight; direct service clients must obtain this through the canonical artifact load/validation flow, not invent an object;
- operation inputs already required by the service: source path/revision, query, checked runtime, index/output/run roots, attempt ID, requested stream, and probe/refinement seams;
- `device`: the exact owner-bound invocation value used in scope-digest recomputation. This is not actual runtime-device attestation. The current `CheckedLocalSemanticRuntime` in `local_semantic.py` has no independently observable device field; unless governing authority requires widening that runtime contract, do not claim or imply runtime-device verification;
- enough immutable/current context for the canonical validator to compare the loaded record with source bytes and revision, query digest, actual model/runtime identity, index and output roots/digests, run scope, device, local-only/revocation/expiry state, purpose, stages, and stream.

The accepted validation result is an immutable internal projection of the loaded artifact plus the `record_digest`. It is created only by successful canonical validation and is passed internally to bundle construction. Callers cannot pass it in place of the artifact reload. Do not expose a new public capability-token abstraction.

The exact service function remains `prepare_real_source(request)`. Its contract is fail-closed for absent/unreadable artifact, unsupported artifact shape, digest mismatch, semantic scope mismatch, or expired/revoked authorization. The CLI retains early checks and passes artifact path plus pinned digest to the service. CLI error presentation can preserve actionable `SystemExit` formatting; service failures remain `RealSourcePreparationRefusal`-compatible.

## 6. Exact owner scope semantics

For this Root-O current-charter remediation, purpose must match the historical accepted value `REAL_SOURCE_FVS_PREPARE_ACCEPTANCE` exactly. This is a narrow current-charter closure condition, not a universal product purpose for every future real-source prepare operation. No generic purpose matching, prefix matching, or caller-selectable broader purpose is introduced. Any future purpose change requires explicit owner/governing authority and is outside this remediation; no broader purpose literal is invented.

The owner artifact must contain one explicit exact non-negative integer `selected_stream_index`; booleans, `None`, strings, and coerced values are invalid. The request stream must also be an exact non-negative integer and exactly equal the artifact value. The historical accepted fixture value is `0`; product validation does not hard-code stream zero, and an explicitly authorized nonzero index remains valid. Do not introduce measured-first-video-stream selection as part of this repair.

The exact required stage set is `{decode, embed, index, probe, retrieve, refine}`. Validation uses exact-set semantics: duplicates, missing stages, unknown extra stages, wrong container/value types, or reordered representations where ordering is part of the artifact's canonical list contract are rejected. The JSON artifact stores a list; its list must equal the canonical ordered list shown above. A set/superset check is insufficient.

## 7. Canonical validation and bound fields

The validator must fail closed for absent, invalid, malformed, expired, or revoked artifact state, invalid/mismatched record digest, missing or invalid policy/scope digest, non-local authorization, purpose mismatch, stage mismatch, and any operation-scope mismatch. Relevant exact bindings include:

- source path, source SHA-256, source revision ID, and query digest;
- model root/identity/revision, weights digest, and semantic-space identity derived from the checked runtime;
- exact index root and index digest;
- exact output root and the accepted attempt/run scope represented by the established digest preimage;
- `local_only=true`, `revoked=false`, and a parseable timezone-aware future expiry at each validation point;
- exact purpose and stream index;
- exact stage list.

The existing owner artifact is flat and closed. Do not add fields to it just to carry current request values unless authoritative evidence proves existing digest preimages cannot be validated otherwise. Derive/check the existing policy and scope digests from the canonical accepted projection and established digest-preimage rules. The documented policy preimage uses the artifact's `allowed_stages`, `authorization_id`, `local_only`, `purpose`, and `revoked`; `excluded_operations` exactly `human_decision`, `real_plan`, `preview`, `render`, `export`, `production`, `gate_promotion`, and `sibling_directory_traversal`; `model_download_allowed=false`; `provider_network_allowed=false`; and `terminal_state=AWAITING_EDITORIAL_DECISION`. The documented scope preimage uses `device`, `index_root`, `model_identity`, `model_revision`, `output_root`, `query_digest`, `run_dir`, `selected_stream_index`, `semantic_space_id`, `source_revision_id`, `source_sha256`, and `weights_sha256`. Recompute the exact scope preimage using the actual request `run_dir` plus the owner-bound invocation `device`; a run-dir mismatch refuses before probe/write effects. Device in that preimage is not actual runtime-device attestation: current `local_semantic.py` exposes no independent device identity, and must not be widened solely to manufacture such a claim absent governing authority. Hash each exact preimage with the established canonical JSON rule in `authorization-digest-preimages.md` (sorted keys, compact separators, UTF-8, non-ASCII preserved, finite values only, no trailing LF). Digest-format validation alone cannot establish preimage agreement.

The historical owner artifact contains no independent `discovery_policy_ref` or `refinement_policy_ref`. Freeze the projection as `discovery_policy_ref = validated authorization_id` and `refinement_policy_ref = validated authorization_id`. Do not fall back to `policy_identity` or locally manufactured strings. Preserve existing ReviewBundle and receipt schemas.

## 8. Digest semantics and limits

- `record_digest`: canonical SHA-256 of all owner artifact fields except itself; pins exact record identity/consistency across CLI and service reloads.
- `policy_digest`: owner-authorized digest of the exact policy projection enumerated in section 7, including authorization ID, purpose, local/network/model-download restrictions, revocation state, exact allowed stages, exclusions, and terminal disposition.
- `scope_digest`: owner-authorized digest of the exact scope projection enumerated in section 7, including source identity/revision, query, model and semantic-space identity, index/output/run roots, selected stream, device, and weights.
- `query_digest` and `index_digest`: retain the repository's documented computation exactly; do not substitute semantically similar encodings.

Every digest comparison is exact and case-sensitive after structural validation. SHA-256 does not authenticate a human or protect an artifact writable by an attacker who can replace both content and digest. No digital signature, MAC, key management, identity provider, or capability token is implied.

## 9. Side effects, TOCTOU, and residual limits

Authorization refusal must precede service-owned probe execution, source-derived operation, index/output directory creation, retrieval/index mutation, refinement persistence, and bundle persistence. The CLI preflight precedes runtime creation. Preserve existing source immutability and local-only constraints.

The digest pin and reload checks close the observed gap where a different or edited artifact can be silently used between CLI validation and service authorization, and the publication recheck narrows the window before output. There remains a filesystem race after a successful read/revalidation and before the next side effect or publication. This design does not add file locking, open-file-descriptor identity guarantees, atomic multi-artifact transactions, or protection against a fully privileged local attacker. Those are explicit residual limits, not claims of complete race elimination.

## 10. Output and provenance contract

Preserve the existing ReviewBundle and real receipt schemas. Their authorization sections continue to contain the current policy references and policy/scope digests only. Do not add `record_digest`, artifact path, owner identity, or internal validation data to output artifacts solely because the service now has those values. `record_digest` may remain an internal service binding.

The bundle's policy references and `policy_digest`/`scope_digest` must come only from the validated owner artifact/accepted projection. Remove all local fallback generation. Missing values refuse before publication. Existing record sealing, dependency digests, receipt behavior, and schema closure remain unchanged unless a concrete, load-bearing incompatibility with this defect is proven.

## 11. Error and refusal semantics

All invalid authorization states fail closed and produce stable, machine-readable refusal reasons suitable for adversarial tests. At minimum distinguish artifact missing/unreadable/schema-invalid, record digest missing/invalid/mismatch, pin mismatch, expiry invalid/expired, revoked, non-local, purpose mismatch, stage mismatch, policy/scope digest invalid or mismatch, and source/query/model/index/output/run/stream scope mismatch. Do not echo sensitive artifact contents. No warning-only or fallback behavior is allowed.

## 12. Compatibility and migration impact

The CLI remains the preferred path and keeps pre-runtime validation. Direct callers that previously passed hand-built mappings or `PilotAuthorization` instances to `prepare_real_source()` must migrate to supplying the owner artifact path and validated digest pin. This is an intentional tightening of an exported security-sensitive API. Existing valid artifact JSON shape, owner digest preimages, ReviewBundle schema, receipt schema, and successful CLI-visible output shape remain stable.

The historical artifact expired on 2026-09-21. It is evidence of the accepted contract only; it is not current authorization and must not be used for a future real-source run.

## 13. Proposed implementation file scope

The later implementation task, if separately authorized, is limited to:

- `src/vip_fvs/pilot_authorization.py`: media-side-effect-free artifact representation/loader stage A, post-A source identity stage B, canonical prepare validator and accepted projection, with exact artifact/digest/scope semantics;
- `src/vip_fvs/cli.py`: pre-runtime validation retained; carry authorization artifact path and record-digest pin instead of constructing service authority mapping;
- `src/vip_fvs/real_source_service.py`: artifact reload, pin check, canonical validation before service effects and immediately before publication; remove independent weaker validator and fallback digest generation;
- exact candidate test migration surfaces: `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`, `tests/vip_fvs/adversarial/test_v5_semantic_identity.py`, `tests/vip_fvs/integration/test_real_preview_cli.py`, `tests/vip_fvs/integration/test_real_source_prepare.py`, `tests/vip_fvs/unit/test_real_source_service.py`, `tests/vip_fvs/unit/test_real_source_temporal_authority.py`, and `tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py`; loader-specific tests belong in the exact existing `tests/vip_fvs/unit/test_pilot_authorization.py`;
- schemas/fixtures only if focused evidence proves an existing contract cannot express the required behavior. No output-schema expansion is presumed.

No unrelated refactor or third-party source edit is included.

This proposed compatibility surface is based on the exact-name inventory at candidate `79770e70472b261b94dd53acaf0b13a4ba720a57`: the production request construction and service call are in `src/vip_fvs/cli.py`; the exported function definition is in `src/vip_fvs/real_source_service.py`; direct test construction/calls occur in the seven test files listed above. `src/vip_fvs/pilot_authorization.py` constructs `PilotAuthorization` inside its loader, and the CLI supplies the service a caller-created authorization dictionary. The service helper accepts mapping/object-shaped authorization data. `test_pilot_authorization.py` is a loader migration/coverage surface, not a direct request-construction caller. Future implementation planning must verify these paths against its pinned base before editing. There is no broad `tests/vip_fvs/**` wildcard.

This specification creates no current implementation authority. A future implementation plan also creates no execution authority. Actual remediation execution requires separate current owner/admin authorization naming the exact base SHA and exact writable paths.

## 14. Proposed RED test matrix

Each row is a future behavior test that must be observed failing against the unmodified exact candidate for the stated reason before its corresponding implementation behavior is added. Environment/collection failures do not count as behavioral RED.

| Case | Adversarial setup | Required refusal/effect assertion |
|---|---|---|
| Direct mapping | Call exported service with caller-built mapping and valid-looking fields | Refuse; no probe, mkdir, retrieval/index mutation, refinement, or bundle write |
| Direct object | Pass manually constructed `PilotAuthorization` or arbitrary attribute object | Refuse unless service reloads the artifact named by contract; object itself grants nothing |
| Artifact required | Missing, unreadable, malformed JSON, extra/missing key, legacy non-prepare shape | Refuse before service side effects |
| Record integrity | Missing, malformed, or tampered `record_digest` | Refuse; do not accept field-by-field equivalence |
| CLI/service pin | Mutate/replace artifact between CLI validation and service reload | Pin mismatch refusal before service operation |
| Publication recheck | Change artifact after operation begins but before publication | Refuse before first publication write; no refinement/bundle publication |
| Expiry/revocation/locality | Missing/naive/past expiry, revoked true, or local_only false | Refuse on preflight and service validation |
| Purpose | Any purpose other than exact accepted purpose | Refuse |
| Stages | Each missing stage, duplicate, unknown extra, wrong order/type | Refuse exact-set/list mismatch |
| Stream | Missing/`None`, bool, string/coercible, negative, or request/artifact mismatch | Refuse; exact equal non-negative integers accepted, including explicitly authorized nonzero values |
| Source/query | Source path/hash/revision or query differs from artifact | Refuse before operation |
| Model | Model root/identity/revision, weights, or semantic-space ID differs | Refuse before operation |
| Index/output/run | Any bound index/output/run scope differs; especially request `run_dir` differs from scope preimage | Refuse before probe/write; no derived replacement scope digest |
| Device scope | Invocation device differs from owner-bound scope preimage | Refuse; describe as invocation binding, not runtime attestation |
| Policy/scope digests | Missing, malformed, or fails canonical preimage recomputation using artifact plus exact invocation `run_dir` and owner-bound invocation `device` | Refuse; no local fallback |
| Policy-reference projection | Validated artifact has `authorization_id` and no policy-ref fields | Both ReviewBundle refs equal the validated `authorization_id`; no `policy_identity` or generated-string fallback |
| Stage-A source isolation | Source media path sentinel forbids `stat`/`open`/read/hash while artifact-only validation runs | Stage A performs no media access; invalid artifact refuses before any source access |
| Stage-B authorization gate | Valid authority artifact followed by invalid, non-regular, or mismatched source | Source stat/read/hash occurs only after A; refusal precedes probe/index/output effects |
| Positive control | Unmodified valid synthetic artifact, exact pin, exact scope | Operation reaches the existing deterministic seam and output digests equal validated artifact values |

## 15. False-green and mutation tests

Future verification must include:

- parameterized mutation of every load-bearing owner-artifact field with a stale `record_digest`; all mutations refuse;
- recomputed `record_digest` after mutating purpose, stages, stream, locality, revocation, expiry, policy/scope digest, or any source/query/model/index/output field; semantic validation still refuses where scope/policy is invalid;
- mutation of artifact bytes between CLI preflight, service reload, and publication revalidation to prove each boundary actually reloads rather than reuses cached state;
- a test that makes the old `_validate_prepare_authorization` path or a weak substitute accept while asserting production call paths use only canonical semantics;
- monkeypatched probe/retrieval/write sentinels to prove refusal precedes each relevant side effect;
- a positive control asserting ReviewBundle and receipt schemas remain unchanged and output authorization digests exactly equal owner-artifact values;
- a positive/negative projection pair proving both policy references equal the validated `authorization_id` and no caller/local fallback is used;
- stream coverage proving an exact explicit nonzero artifact/request index can pass while missing, boolean, string, negative, or mismatched values refuse;
- a current-charter purpose acceptance case and alternate-purpose refusal case, with an explicit test/documentation assertion that no universal future product purpose is declared;
- tests proving digest-format checks alone cannot pass when canonical preimage comparison should fail.

## 16. Deferred hardening, exclusions, and non-claims

**Deferred:** `runtime_root` equality is not established as necessary to close the exact confirmed blocker. The accepted artifact contains it, but the current service/runtime interface does not expose a clean verified runtime-root identity. Unless a governing authority artifact explicitly makes it load-bearing, defer runtime-root equality to a separately authorized hardening change. Also deferred: signatures, MACs, file locking, race-free filesystem transactions, owner identity service, capability tokens, artifact ACL design, and broader authorization framework.

**Explicitly outside scope:** schema expansion without demonstrated necessity; new measured-stream-selection abstraction; fallback policy/scope digest generation; model/provider/cloud activity; real-source or archive execution; protected media; dependency installation; Gate promotion; canonical-main merge; product implementation in this design-only task; implementation plan creation.

This design does not claim cryptographic authorship, resistance to a fully privileged local attacker, elimination of every filesystem race, current validity of the expired historical authorization artifact, or Gate/production readiness.

## 17. Implementation-plan acceptance criteria

A future implementation plan is acceptable only if it:

1. preserves the lifecycle and one-canonical-validator ownership defined here;
2. specifies canonical digest preimages and how every required preimage input reaches validation, including run/device inputs where applicable, without weakening validation to format checks;
3. includes a load-bearing RED test for every requirement in sections 5–10 and every applicable refusal in section 11;
4. includes the side-effect sentinel, stale-artifact, stale-pin, and publication-time mutation tests;
5. preserves current ReviewBundle/receipt schemas unless a demonstrated blocker requires a narrowly reviewed contract change;
6. removes caller-object authorization and local fallback digest paths;
7. retains CLI pre-runtime validation and service independent validation;
8. reports `runtime_root` equality as deferred unless governing evidence proves it is required for this blocker;
9. includes deterministic focused verification and confirms tests use synthetic fixtures only;
10. contains no permission for real/archive media, model/provider/cloud activity, Gate promotion, canonical-main merge, or unrelated hardening.

This document is a design artifact only. It does not authorize implementation, an implementation plan, tests, fixtures, schemas, configuration changes, execution, or gate/policy promotion.
