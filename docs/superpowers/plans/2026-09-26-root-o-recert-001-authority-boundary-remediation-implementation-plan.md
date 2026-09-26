# Root-O RECERT-001 Authority-Boundary Remediation Implementation Plan

> **For agentic workers:** This plan is not execution authority. After separate current owner/admin authorization, use `superpowers:subagent-driven-development` for the later remediation. Do not start implementation without that authorization.

**Goal:** Close the confirmed Root-O real-source prepare authorization bypass and produce a remediation candidate ready for separate Root-O recertification.

**Architecture:** Keep legacy/base `PilotAuthorization` parsing and `require_pilot_authorization()` semantics separate. Add a media-side-effect-free extended prepare artifact record/parser and one canonical prepare validator that returns an immutable accepted projection; CLI preflight, the exported service boundary, and publication reload/revalidation all route through that validator. The request carries the artifact path and exact preflight record-digest pin, never a caller object or mapping as authority.

**Tech Stack:** Existing Python dataclasses, `pathlib`, canonical JSON/SHA-256, pytest, existing generated-media and monkeypatch seams. No dependency or output-schema changes are planned.

**Spec:** [`docs/superpowers/specs/2026-09-26-root-o-recert-001-authority-boundary-remediation-design.md`](../specs/2026-09-26-root-o-recert-001-authority-boundary-remediation-design.md), immutable design authority blob `6ef7854df6f232c5eae04ab8e120b393d6894cb8` at `d3e908c4379a806bc4d40dd4d6747bd7a6e9cbce`. Read it by immutable Git ref or URL; do not merge, rebase, or cherry-pick documentation commits into the future software branch.

## Global Constraints

- **SOFTWARE BASE:** exactly `79770e70472b261b94dd53acaf0b13a4ba720a57`; the first remediation mutation must be on a branch whose pre-mutation HEAD is exactly this SHA, and the final candidate must descend from it. Create the future remediation execution branch directly from this SHA. Do not merge, rebase, or cherry-pick design/plan documentation commits into it. A changed candidate ref, changed expected file inventory, or non-descendant execution branch is a stop-before-write condition.
- This remediation's only accepted purpose is exactly `REAL_SOURCE_FVS_PREPARE_ACCEPTANCE`; it is not a universal future product purpose.
- Exact ordered stages are `decode, embed, index, probe, retrieve, refine`.
- Artifact and request stream values are exact non-negative `int` values (`bool`, `None`, strings, coercion, negatives, and mismatches refuse); explicitly authorized matching nonzero values remain valid.
- `record_digest` is canonical SHA-256 of the complete flat artifact excluding only `record_digest`; policy and scope digests require canonical preimage recomputation.
- Scope recomputation uses the actual request `run_dir` and owner-bound invocation `device`; this is not runtime-device attestation.
- Freeze both policy refs to the validated `authorization_id`; no `policy_identity` or generated-string fallback is allowed.
- Preserve ReviewBundle and receipt schemas; do not add record digest or artifact path to outputs absent a proven blocker.
- Stage A must not inspect source media (`is_file`, `exists`, `stat`, `resolve`, open/read/hash/probe/decode); source identity is Stage B only after A succeeds.
- CLI Stage A precedes runtime construction. The service reloads and validates independently before service effects and reloads/revalidates before the first publication write.
- Keep `runtime_root` equality, signatures/MACs, locking, transactional publication, capability/identity systems, measured-first-stream selection, and broader authorization changes deferred.
- Use only synthetic/generated fixtures. No real/archive/protected media, provider/model/cloud activity, dependency installation, Gate promotion, admin authorization mutation, canonical-main mutation, or unrelated file changes.
- Every behavior change follows **write RED test → run and record behavioral RED on the exact unmodified candidate → minimal GREEN → run focused GREEN → commit**. Collection/environment failures are not RED.
- Commit only authorized task paths in the separately authorized implementation; frequent, independently reviewable commits are expected.
- Terminal outcome is `REMEDIATION_CANDIDATE_READY_FOR_SEPARATE_RECERTIFICATION`, never `SOFTWARE_ARCHITECTURE_COMPLETE_FOR_CURRENT_CHARTER`.
- **DESIGN AUTHORITY:** `d3e908c4379a806bc4d40dd4d6747bd7a6e9cbce`, blob `6ef7854df6f232c5eae04ab8e120b393d6894cb8`; immutable reference only. **PLAN AUTHORITY:** this corrected plan at its correction commit/blob, on the existing planning branch; it is not a software base. **ADMIN AUTHORITY:** separate current owner/admin grant is required; bootstrap commit `7099f3a4689c7c6e56ac4dd85cf78b5d76184003` is historical evidence only and does not authorize this remediation. **RECERT EVIDENCE:** `19f96fe41852ef1856e608c86107992ae54111e1`; evidence only. This plan creates no execution authority. Later execution requires a current grant naming exact base SHA, execution branch/root/goal, exact writable paths, and TDD/remediation authority.

## Review Focus

1. **Stage-A source-path isolation:** invalid prepare artifact refuses with zero source `stat`, `resolve`, open, read, hash, probe, or decode; tests in Tasks 1–2.
2. **Legacy/base contract separation:** legacy purpose/stages retain legacy semantics without prepare-only requirements; regression in Task 1.
3. **Policy/scope preimage integrity:** syntactically valid but wrong digests refuse after preimage recomputation through `gate0.canonical_json.canonical_bytes`; adversarial tests in Task 3.
4. **Temporal reload boundaries:** changed artifact/pin refuses at service entry and before publication writes; tests in Tasks 5 and 7.
5. **Explicit nonzero stream compatibility:** exact authorized nonzero index passes; bool, `None`, strings, negatives, and mismatches refuse; tests in Task 9.

## Exact File Map (pinned candidate inventory)

The exact SOFTWARE BASE is `79770e70472b261b94dd53acaf0b13a4ba720a57`; it is the candidate being remediated, not a planning branch or design head. Its current live production request construction and `prepare_real_source()` call are both in `src/vip_fvs/cli.py`; the exported function is defined in `src/vip_fvs/real_source_service.py`. The request type and weak service validator are in that same service file. `src/vip_fvs/pilot_authorization.py` currently supports two contracts: `_FIELDS` legacy/base and `_FIELDS | _PREPARE_FIELDS` extended prepare. The legacy dataclass constructor calls `source_path.is_file()`, so it cannot serve Stage A.

| File | Current responsibility | Planned responsibility/change |
|---|---|---|
| `src/vip_fvs/pilot_authorization.py` | Legacy and extended loader; base and prepare validators | Preserve `PilotAuthorization`, `_FIELDS`, `load_pilot_authorization()`, and `require_pilot_authorization()` legacy behavior. Add prepare-only side-effect-free record/parser, canonical digest/semantic validation, Stage-B source identity, and immutable accepted projection. |
| `src/vip_fvs/cli.py` | CLI authorization preflight, runtime creation, request construction | Use prepare artifact loader + Stage A before `_real_runtime`; then B/C; pass only artifact path and pinned `record_digest` plus operation context to request. |
| `src/vip_fvs/real_source_service.py` | `RealSourceRequest`, service boundary, publication, fallbacks | Replace `authorization: Any` with explicit path/pin/device contract; remove `_validate_prepare_authorization`; reload and call canonical validator before service effects and before first publication write; use accepted projection for output auth values. |
| `src/vip_fvs/local_semantic.py` | Checked local semantic runtime identity | Read-only validation target. Do not add runtime-device attestation or widen runtime identity solely for this plan. |
| `src/vip_fvs/review_bundle.py` | Existing output validation/schema | Read-only compatibility target; preserve schema. |
| `src/vip_fvs/real_receipt.py` | Existing receipt authorization schema | Read-only compatibility target; preserve schema. |
| `tests/vip_fvs/unit/test_pilot_authorization.py` | Legacy loader/base authorization tests | Add prepare parser isolation and explicit legacy-contract regression coverage; do not convert legacy fixture semantics. |
| `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py` | Direct service adversarial/positive fixtures | Primary bypass, raw mapping/object rejection, effect sentinels, pin and publication mutation tests. |
| `tests/vip_fvs/adversarial/test_v5_semantic_identity.py` | Semantic identity mismatch cases | Migrate to artifact-bound service request and retain identity mismatch assertions. |
| `tests/vip_fvs/integration/test_real_preview_cli.py` | CLI/service integration | Migrate direct request caller and assert pre-runtime artifact-only ordering. |
| `tests/vip_fvs/integration/test_real_source_prepare.py` | End-to-end generated prepare and refusal | Migrate request callers to artifact path/pin and keep synthetic operation tests. |
| `tests/vip_fvs/unit/test_real_source_service.py` | Service refusal and boundary behavior | Migrate all direct callers; add pre-effect side-effect assertions. |
| `tests/vip_fvs/unit/test_real_source_temporal_authority.py` | Stream/time authority | Migrate request helpers; own exact stream type and nonzero positive control. |
| `tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py` | Root-N direct integration bridge | Migrate request helper and retain bridge regression. |

Exact-candidate search found no additional live production request constructor or service call beyond `cli.py`; no broad test glob is authorized. Do not widen file scope unless re-inventory on the exact base reveals a newly live call site or a concrete test proves another listed surface cannot express the contract. No schema, fixture, or configuration edit is presumed.

## Chosen Types and Interfaces

Implement exactly this separation; do not substitute a capability token or use `PilotAuthorization` as the prepare artifact record:

```python
@dataclass(frozen=True)
class PrepareAuthorizationArtifact:
    values: Mapping[str, object]  # copied closed flat fields; allowed_stages stored as tuple
    record_digest: str

@dataclass(frozen=True)
class PrepareAuthorizationContext:
    source_path: Path
    source_revision_id: str
    source_sha256: str | None  # None only in Stage A before source inspection
    query: str
    model_root: Path
    model_identity: str
    model_revision: str
    weights_sha256: str
    semantic_space_id: str | None  # None in Stage A until checked runtime exists
    index_root: Path
    index_digest: str
    output_root: Path
    run_dir: Path
    device: str
    selected_stream_index: int

@dataclass(frozen=True)
class AcceptedPrepareAuthorization:
    values: Mapping[str, object]  # immutable copied projection; all accepted fields
    record_digest: str
    discovery_policy_ref: str
    refinement_policy_ref: str

def load_prepare_authorization_artifact(path: Path) -> PrepareAuthorizationArtifact: ...
def validate_prepare_authorization(
    artifact: PrepareAuthorizationArtifact,
    context: PrepareAuthorizationContext,
    *, phase: Literal["artifact", "source", "runtime"],
    now: datetime | None = None,
) -> AcceptedPrepareAuthorization: ...
def validate_prepare_source_identity(
    accepted: AcceptedPrepareAuthorization,
    context: PrepareAuthorizationContext,
) -> AcceptedPrepareAuthorization: ...

@dataclass(frozen=True)
class RealSourceRequest:
    source_path: Path
    query: str
    authorization_path: Path
    authorization_record_digest: str
    device: str
    runtime: CheckedLocalSemanticRuntime
    index_root: Path
    output_root: Path
    run_dir: Path
    source_revision_id: str
    attempt_id: str
    selected_stream_index: int
    # existing top_k/probe/refinement seams remain as currently typed
```

`load_prepare_authorization_artifact()` parses and snapshots a closed extended flat JSON object and verifies `record_digest`; it reads only the authorization artifact. It stores lexical `Path` values for declared paths and never resolves/opens/checks source media. Stage A calls `validate_prepare_authorization(..., phase="artifact")`, checking all artifact-only facts and recomputable policy scope facts. After A, `validate_prepare_source_identity()` performs regular-file/source path/hash/revision checks (Stage B). Once checked runtime is observable, `validate_prepare_authorization(..., phase="runtime")` compares runtime/model/semantic space and full operation context (Stage C). All phases call the same canonical semantic policy implementation and return a fresh immutable projection; service and publication reload artifact path and compare exact pin each time.

The `Mapping` fields are copied into a `MappingProxyType` with nested list fields converted to tuples before exposure; no external mutable mapping is retained. The projection is internal data, never accepted as a substitute for reloading the artifact. Keep the existing legacy parser/dataclass path unchanged unless the dedicated legacy regression RED proves a narrow factoring is required; if factoring is required, preserve both contracts through explicit separate entry points and tests.

## Task DAG

Order is strict: **1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10 → 11**. These tasks are dependency-bound through shared interfaces; do not dispatch concurrent writers or parallelize Tasks 1–7. Task 8 performs all direct-caller migration after the public request interface is fixed. Tasks 9–10 complete the adversarial matrix and false-green controls. Task 11 runs the partitioned regression matrix and records a candidate handoff for separate recertification. Later execution uses one NEW/FRESH main Codex as coordinator, adjudicator, integrator, ref-freezer, and final verifier; fresh implementation subagents per independently testable task and fresh reviewer subagents after completed tasks. Shared writable paths have one writer owner at a time. Rolling-frontier parallelism is limited to genuinely independent read-only analysis/review work; never create duplicate implementations to occupy agents. The final implementation launcher may narrow this model further.

### Task 1: Pin Stage-A and legacy/base contract RED tests

**Files:** Test `tests/vip_fvs/unit/test_pilot_authorization.py`; test `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`.

**Interfaces:** Existing legacy API stays `load_pilot_authorization(path) -> PilotAuthorization` and `require_pilot_authorization(authorization, *, source_path, model_contract, index_root, output_root) -> None`. New API names are fixed in “Chosen Types and Interfaces.”

- [ ] Add generated extended-artifact fixtures with canonical record digest. Add an invalid-artifact test that monkeypatches every source access operation (`Path.is_file`, `exists`, `stat`, `resolve`, `open`) for the source sentinel to fail if invoked; call Stage-A API and assert named artifact refusal with zero sentinel hits.
- [ ] Add a legacy regression using the existing legacy purpose `bounded developer-local semantic retrieval pilot` and stages `decode, thumbnail, embed, index, query`; assert load + `require_pilot_authorization()` retain their existing legacy/base meaning and do not require `REAL_SOURCE_FVS_PREPARE_ACCEPTANCE`, six prepare stages, prepare expiry, or prepare digests.
- [ ] Add controls proving a prepare-shaped record passed to legacy API is not silently reinterpreted as prepare authority, and a legacy-shaped record is rejected by the prepare-only parser.
- [ ] Run `PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/unit/test_pilot_authorization.py tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py -q -p no:cacheprovider`; on exact unmodified candidate the prepare API absence/assertions must produce behavioral RED (not collection/import failure). Record exact failing assertion and prove legacy tests still pass.
- [ ] Commit tests only: `git add tests/vip_fvs/unit/test_pilot_authorization.py tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py && git commit -m "test: pin prepare stage-a isolation and legacy authorization"`.

### Task 2: Add isolated prepare artifact parser and immutable record

**Files:** Modify `src/vip_fvs/pilot_authorization.py`; tests from Task 1.

**Interfaces:** Implement `PrepareAuthorizationArtifact` and `load_prepare_authorization_artifact(path: Path) -> PrepareAuthorizationArtifact` exactly as specified above. Leave legacy APIs unchanged.

- [ ] Implement closed extended schema parsing, exact flat field set, canonical `record_digest`, lexical absolute-path parsing, exact primitive/container types, and immutable copied values. Stage A must not call source path filesystem APIs, including indirect `Path.resolve()`.
- [ ] Run Task 1 command; expected RED narrows to semantic validation not yet implemented while stage-A isolation/legacy behavior tests pass.
- [ ] Add parser tests for missing/unreadable/malformed JSON, extra/missing keys, malformed record digest, stale/tampered digest, invalid absolute lexical path, invalid allowed-stage container, and valid artifact. Assert stable refusal reason and no source access.
- [ ] Run `PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/unit/test_pilot_authorization.py -q -p no:cacheprovider`; expected PASS for parser and legacy assertions.
- [ ] Commit only `src/vip_fvs/pilot_authorization.py` and `tests/vip_fvs/unit/test_pilot_authorization.py` with `git commit -m "feat: parse prepare authorization without media access"`.

### Task 3: Implement one canonical prepare validator and policy/scope digest recomputation

**Files:** Modify `src/vip_fvs/pilot_authorization.py`; test `tests/vip_fvs/unit/test_pilot_authorization.py`.

**Interfaces:** Add `PrepareAuthorizationContext`, `AcceptedPrepareAuthorization`, `validate_prepare_authorization(artifact, context, *, phase, now=None)`, and `validate_prepare_source_identity(accepted, context)`. No second acceptance policy may exist in the service.

- [ ] Add failing parameterized cases for exact purpose; ordered stage list; exact stream type/value; future timezone-aware expiry; revoked/local-only; all required artifact fields; source/query/index/output scope; and stable refusal codes.
- [ ] Assemble the exact policy/scope projections and call the existing `gate0.canonical_json.canonical_bytes(projection)`; compute SHA-256 over those returned bytes. Do not implement or duplicate canonical JSON serialization rules in `pilot_authorization.py`. Recompute policy preimage exactly from spec; recompute scope preimage from its named fields with actual request `run_dir` and owner-bound invocation `device`. Reject digest format-valid but preimage-invalid values. The separate `record_digest` rule remains exactly the approved design/historical loader contract: SHA-256 of `gate0.canonical_json.canonical_bytes()` applied to the complete flat artifact after excluding only `record_digest`; do not alter that field-exclusion rule or introduce separate serialization semantics.
- [ ] Pin `discovery_policy_ref == refinement_policy_ref == authorization_id` in the returned projection. No `policy_identity`, local string, or digest fallback is allowed.
- [ ] Keep stream check `type(value) is int and value >= 0`; require exact artifact/request equality. Allow explicit nonzero values. Enforce stage list equality to `("decode", "embed", "index", "probe", "retrieve", "refine")`, including order and duplicate rejection.
- [ ] Run the focused unit command from Step 1 and verify behavioral RED first against current candidate, then minimal GREEN after implementation; expected PASS includes legacy regression and prepare unit matrix.
- [ ] Commit with `git commit -m "feat: validate canonical prepare authorization scope"` and only the module and owned tests.

### Task 4: Migrate RealSourceRequest to artifact path, pin, and invocation device

**Files:** Modify `src/vip_fvs/real_source_service.py`; test `tests/vip_fvs/unit/test_real_source_service.py`.

**Interfaces:** Replace `authorization: Any` with `authorization_path: Path`, `authorization_record_digest: str`, `device: str`, and exact integer `selected_stream_index`; preserve `prepare_real_source(request) -> RealSourcePreparationResult`.

- [ ] Add request-contract RED tests: raw mapping, manually constructed `PilotAuthorization`, arbitrary attribute object, absent artifact, and stale/malformed pin cannot grant service authority. Assert service effect spies remain empty.
- [ ] Run focused service test command before implementation; current arbitrary mapping acceptance must fail the new assertions behaviorally.
- [ ] Update dataclass and local test constructors in this file's owning test only. Remove `_validate_prepare_authorization()` after routing through the canonical validator is ready (Task 5); until then keep this task to interface and tests, with no duplicate new validator.
- [ ] Run the focused service test and assert failures now identify request interface migration, then implement minimal typed request fields while deferring acceptance to Task 5.
- [ ] Commit request interface and its test migration: `git commit -m "refactor: make prepare request artifact-bound"`.

### Task 5: Harden exported service entry before service-owned effects

**Files:** Modify `src/vip_fvs/real_source_service.py`; tests `tests/vip_fvs/unit/test_real_source_service.py` and `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`.

**Interfaces:** `prepare_real_source(request)` reloads `request.authorization_path`, compares `record_digest` exactly to `request.authorization_record_digest`, builds `PrepareAuthorizationContext`, then calls Stage A, Stage B, and Stage C canonical entry points before `probe_real_source`, `mkdir`, retrieval/index, refinement, or publication.

- [ ] Write/run RED sentinels for missing/unreadable/legacy artifact, raw mapping/object legacy callers, pin mismatch, expired/revoked/non-local, alternate purpose, stage mismatch, invalid stream, source/query/model/index/output/run mismatch, invalid policy/scope preimage, and invocation-device mismatch. Assert no probe, mkdir, retrieve/index, refinement, or output write occurs.
- [ ] Migrate this task's tests to synthetic extended artifacts and exact pins; prove source path/hash/revision checks occur only after A succeeds.
- [ ] Implement minimal service entry reload + pin + canonical A/B/C validation. Delete the service's weaker `_validate_prepare_authorization()` acceptance logic; retain only error translation to `RealSourcePreparationRefusal`.
- [ ] Run `PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py -q -p no:cacheprovider`; expected GREEN all entry-boundary sentinels, with operation positive control reaching existing deterministic seams.
- [ ] Commit with `git commit -m "fix: enforce prepare artifact authority at service entry"`.

### Task 6: Migrate CLI while preserving pre-runtime order

**Files:** Modify `src/vip_fvs/cli.py`; test `tests/vip_fvs/integration/test_real_preview_cli.py`.

**Interfaces:** CLI uses prepare-specific loader/validator and passes `authorization_path`, exact preflight `authorization_record_digest`, `device`, and requested stream in `RealSourceRequest`. No dictionary projection is authority.

- [ ] Add CLI RED ordering test with runtime constructor sentinel: malformed/tampered/expired/revoked/non-local/alternate-purpose artifact and Stage-A-invalid policy/scope must reject before `_real_runtime`, source filesystem access, model construction, probe, index/output creation.
- [ ] Add success handoff assertion that request contains path + digest pin + invocation device and has no authorization mapping/object.
- [ ] Run `PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/integration/test_real_preview_cli.py -q -p no:cacheprovider`; verify current CLI's extended `load_pilot_authorization()` source `is_file()` makes the source-isolation RED observable before change.
- [ ] Implement CLI artifact-only Stage A before `_real_runtime`; after runtime, execute Stage B and Stage C, then create the request. Keep `_real_runtime` ordering and existing actionable `SystemExit` translation.
- [ ] Re-run the exact command; expected GREEN includes CLI early rejection and successful synthetic service handoff.
- [ ] Commit with `git commit -m "fix: validate prepare artifact before cli runtime"`.

### Task 7: Reload/revalidate at publication and remove all authority fallbacks

**Files:** Modify `src/vip_fvs/real_source_service.py`; tests `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`, `tests/vip_fvs/unit/test_real_source_service.py`.

**Interfaces:** Immediately before the first publication write, reload `authorization_path`, compare the pinned digest, and run the same canonical validator for current scope. The returned projection exclusively supplies both refs and policy/scope digests.

- [ ] Add publication mutation RED: mutate/replace artifact after operation/refinement begins and before write; instrument refinement directory creation, refinement bytes write, ReviewBundle save, receipt path caller if applicable. Assert refusal occurs before the first publication write. Also test unchanged artifact positive control.
- [ ] Run exact adversarial/service tests on pre-change candidate; demonstrate old weaker validator/fallback path fails the new mutation and projection assertions.
- [ ] Revalidate before `refinement_path.parent.mkdir()`, `write_bytes()`, and ReviewBundle publication. Compare exact pin and current context. Eliminate `_value(request.authorization, ...)` and `_sha(...)` fallback generation for auth values.
- [ ] Set output authorization fields from accepted projection only: both refs to `authorization_id`; policy/scope digests exactly validated artifact values.
- [ ] Assert ReviewBundle and receipt key sets remain unchanged and values match owner artifact. Run focused tests; expected GREEN.
- [ ] Commit with `git commit -m "fix: revalidate prepare authority before publication"`.

### Task 8: Migrate every current direct request/service test caller

**Files:** Modify the seven exact surfaces: `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`, `tests/vip_fvs/adversarial/test_v5_semantic_identity.py`, `tests/vip_fvs/integration/test_real_preview_cli.py`, `tests/vip_fvs/integration/test_real_source_prepare.py`, `tests/vip_fvs/unit/test_real_source_service.py`, `tests/vip_fvs/unit/test_real_source_temporal_authority.py`, and `tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py`.

**Interfaces:** All constructors use the new artifact path/pin/device request contract and generated flat artifacts whose record, policy, and scope digests are correctly computed from the request context.

- [ ] Re-run exact candidate name inventory: `git grep -n -E 'RealSourceRequest\(|prepare_real_source\(' 79770e70472b261b94dd53acaf0b13a4ba720a57 -- src tests/vip_fvs`; compare to inventory recorded in this plan and include any newly live caller only if the exact base proves it.
- [ ] Migrate fixture builders to write synthetic prepare artifacts and return `(authorization_path, record_digest)`; share only test helpers local to an already-listed test file unless common code already exists.
- [ ] First run each affected file separately with the pinned non-Gate Python 3.14/importlib environment and record whether failures are the intentional request-contract RED or unrelated fixture issues. Run exactly these commands in order:

```bash
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py -q -p no:cacheprovider
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/adversarial/test_v5_semantic_identity.py -q -p no:cacheprovider
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/integration/test_real_preview_cli.py -q -p no:cacheprovider
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/integration/test_real_source_prepare.py -q -p no:cacheprovider
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/unit/test_real_source_service.py -q -p no:cacheprovider
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/unit/test_real_source_temporal_authority.py -q -p no:cacheprovider
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py -q -p no:cacheprovider
```

Do not count collection/environment failures as behavioral RED.
- [ ] Update direct callers and assert existing successful/negative behavior remains. Run all seven files together; expected GREEN.
- [ ] Commit test migrations together only if they form one independently reviewable API migration: `git commit -m "test: migrate prepare callers to artifact authority"`.

### Task 9: Complete purpose/stage/stream/run/device/policy adversarial matrix

**Files:** Tests `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`, `tests/vip_fvs/adversarial/test_v5_semantic_identity.py`, `tests/vip_fvs/unit/test_real_source_temporal_authority.py`, `tests/vip_fvs/unit/test_pilot_authorization.py`.

- [ ] Parameterize one-field changes with stale record digest; all must refuse record integrity. Recompute record digest for semantic mutations and verify purpose, locality, revocation, expiry, stage, stream, source/query/model/index/output/run/device, policy, and scope semantics still reject as appropriate.
- [ ] Cover missing, duplicate, extra, reordered, wrong-container, and wrong-type stage values; all fail exact ordered list contract.
- [ ] Cover artifact/request stream `None`, bool, string, coercible string, negative, mismatch, and exact authorized nonzero pass.
- [ ] Cover source/query/model/index/output/run mismatch at appropriate phase and prove run mismatch rejects before probe/write. Device mismatch tests name it only as owner-bound invocation scope, not runtime-device attestation.
- [ ] Add wrong-preimage tests where policy/scope are syntactically valid 64-hex SHA-256 strings; recomputation must fail. Assert no fallback fields are generated.
- [ ] Run four exact test files with `PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py tests/vip_fvs/adversarial/test_v5_semantic_identity.py tests/vip_fvs/unit/test_real_source_temporal_authority.py tests/vip_fvs/unit/test_pilot_authorization.py -q -p no:cacheprovider`; behavioral RED is established per new case before corresponding behavior is implemented, then all GREEN.
- [ ] Commit adversarial matrix with `git commit -m "test: cover prepare authorization scope matrix"`.

### Task 10: Add false-green mutation and output-compatibility controls

**Files:** Tests `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`, `tests/vip_fvs/integration/test_real_source_prepare.py`, `tests/vip_fvs/unit/test_real_source_service.py`.

- [ ] Add reload counter/byte mutation tests proving CLI preflight, service entry, and publication each reload rather than reuse cached artifact state; each changed-byte boundary must fail its exact pin.
- [ ] Add sentinels for old weak `_validate_prepare_authorization` acceptance behavior and assert the production path cannot call/use it.
- [ ] Positive/negative projection pair proves both policy refs always equal validated `authorization_id`, and absence of `policy_identity`/generated digest fallback refuses.
- [ ] Assert exact ReviewBundle and receipt authorization schema key sets remain as before and digest values equal artifact-provided validated values.
- [ ] Run exact affected files; expected GREEN for mutation, positive control, and output compatibility.
- [ ] Commit controls with `git commit -m "test: guard prepare reloads against false greens"`.

### Task 11: Focused and broad remediation-candidate verification

**Files:** No source/test edits unless a failing verification exposes a separately authorized plan-scoped defect; then return to the owning task's RED/GREEN cycle. Preserve verification output in the later implementation run's authorized durable state, not by modifying this plan ad hoc.

- [ ] Run focused prepare matrix: `PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py tests/vip_fvs/adversarial/test_v5_semantic_identity.py tests/vip_fvs/integration/test_real_preview_cli.py tests/vip_fvs/integration/test_real_source_prepare.py tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/unit/test_real_source_temporal_authority.py tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py tests/vip_fvs/unit/test_pilot_authorization.py -q -p no:cacheprovider`.
- [ ] Run all relevant VIP-FVS tests: `PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/vip_fvs -q -p no:cacheprovider`.
- [ ] Run Root-G/Root-N regression targets identified at execution from exact imports/call graph and existing suites: `PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/gate3 tests/vip_fvs -q -p no:cacheprovider` (if a named directory does not exist on the authorized base, list actual existing Root-G/Root-N tests with `rg --files tests | rg 'gate3|root_[gn]|real_source'` and run those exact paths; do not silently omit them).
- [ ] Before any Partition A verification, perform a sanctioned Gate-0 environment preflight using only an existing environment; do not install or download anything. Resolve and record the actual interpreter path, verify it reports exactly Python `3.11.9`, verify the applicable `requirements/gate0.lock` pytest/dependency conformance already required by repository authority, and verify `PYTHONPATH` is unset for every Gate-0 command. If the sanctioned existing environment cannot be located or fails any part of this contract, stop with an explicit environment blocker. Do not substitute Python 3.14 or another Python 3.11 version; do not install Python or packages, use Homebrew, pip, or network; and do not infer that a runtime/launcher host literal is the required local test interpreter.

  After successful preflight, set `GATE0_PYTHON` to the concrete verified interpreter path recorded in the later execution evidence, then run the complete suite and verifier axes below. The placeholder is resolved only during that future authorized execution; this plan does not prescribe or infer its filesystem path:

  ```bash
  GATE0_PYTHON="<verified existing sanctioned Python 3.11.9 interpreter>"
  env -u PYTHONPATH "$GATE0_PYTHON" -m pytest tests/gate0 -q
  env -u PYTHONPATH "$GATE0_PYTHON" scripts/verify-gate0.py --config --digests
  env -u PYTHONPATH "$GATE0_PYTHON" scripts/verify-gate0.py --schemas --manifest-closure --candidate-root tests/gate0/fixtures/semantic-closure
  ```

  Record each axis; require zero failures and zero mandatory-axis omissions. Do not substitute the non-Gate interpreter. A runtime-feasibility/launcher host literal such as `/usr/bin/python3.11`, where required by frozen runtime architecture, is a separate host-boundary observation and may remain `NOT_OBSERVED`; its absence does not invalidate a sanctioned local Gate-0 test interpreter unless governing authority explicitly says otherwise.
- [ ] Run Partition B with Python 3.14/importlib exactly as follows; do not combine with Partition A or replace it with a mixed-interpreter whole-tree command:

```bash
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  --import-mode=importlib \
  tests/ experiments/persistent_local_index/tests \
  --ignore=tests/gate0 \
  --ignore=experiments/persistent_local_index/tests/test_embedding.py \
  -q -p no:cacheprovider
```

Require zero failures/errors and reconcile skips/xfails. Also run the exact Root-G protected 132-node and Root-N regression surfaces, named Gate-1/2/3, VIP-FVS, persistent-index, temporal authority, CFR, DEF-8, A-prime, SOURCE-AUTH, compile/import, and secret/prohibited checks selected by the future authorization; record exact commands and results.
- [ ] Run static contract checks: `git diff --check`; inventory `git grep -n -E 'request\.authorization|_validate_prepare_authorization|policy_identity.*authorization|_sha\(\{"(policy|source)"' -- src/vip_fvs`; inspect exact output for removed authority/fallback paths; inspect `git diff -- schemas tests` for no output-schema expansion unless a separately evidenced blocker exists.
- [ ] Confirm all tests use generated/synthetic media; no provider/model/cloud/network/media retrieval occurred; no dependency installation or Gate promotion occurred; exact writable-path inventory contains only the authorized files.
- [ ] Commit any final verification-only durable state only when a separately authorized evidence path exists; do not alter canonical `main`.
- [ ] Terminal record: `REMEDIATION_CANDIDATE_READY_FOR_SEPARATE_RECERTIFICATION`; issue a separate Root-O recertification request. Never claim architecture completion or gate promotion.

## Future Execution Authority and Verification Boundaries

The later execution invariant is: pre-write execution HEAD equals exactly `79770e70472b261b94dd53acaf0b13a4ba720a57`; modified product/test paths are subsets of their exact separately authorized writable sets below; planning/spec files are not implementation writes; evidence writes require exact `.orchestration/` paths separately enumerated in the later authorization; canonical `main` remains unchanged; admin remains unchanged during product implementation; no Gate promotion, real/protected/archive media, provider/model/cloud activity, dependency installation, destructive Git, or force push. Final separate recertification compares `base=79770e70472b261b94dd53acaf0b13a4ba720a57` to `head` is the immutable commit SHA of the future remediation candidate; the candidate remains a descendant of the exact base.

Exact proposed product writable paths:

- `src/vip_fvs/pilot_authorization.py`
- `src/vip_fvs/cli.py`
- `src/vip_fvs/real_source_service.py`

Exact proposed test writable paths:

- `tests/vip_fvs/unit/test_pilot_authorization.py`
- `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`
- `tests/vip_fvs/adversarial/test_v5_semantic_identity.py`
- `tests/vip_fvs/integration/test_real_preview_cli.py`
- `tests/vip_fvs/integration/test_real_source_prepare.py`
- `tests/vip_fvs/unit/test_real_source_service.py`
- `tests/vip_fvs/unit/test_real_source_temporal_authority.py`
- `tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py`

Read-only compatibility targets stay read-only unless exact candidate re-inventory proves a blocker that requires a separately reviewed scope amendment.

### Verification partitions

Focused VIP-FVS TDD/regression commands use the exact sanctioned non-Gate Python 3.14 environment and import mode. Every focused task command below names its concrete paths and appends `--import-mode=importlib -p no:cacheprovider`; set `PYTHONPATH=src:experiments` for those focused commands. This focused loop is separate from Partition A and Partition B below. Static/diff/SOURCE-AUTH checks belong to later separately authorized execution verification, not this plan-correction turn.

Future execution terminates only at `REMEDIATION_CANDIDATE_READY_FOR_SEPARATE_RECERTIFICATION`, never architecture completion or Gate promotion.

## Behavior RED, Intentional Migration, and Regression Classification

- **Behavioral RED expected on candidate `79770e70472b261b94dd53acaf0b13a4ba720a57`:** Stage-A source sentinel currently trips because `PilotAuthorization.__post_init__()` uses `source_path.is_file()`; the exported service currently accepts mapping/object authority and weaker scopes; exact stage/purpose/stream/digest preimage, artifact pin/reload, run/device preimage, fallback prohibition, and publication-time replacement assertions fail against candidate behavior.
- **Intentional public-contract migration:** old direct service test callers passing mappings/objects and old `RealSourceRequest(authorization=...)` fixtures must be updated to artifact file + record pin. Their current success can no longer be the expected behavior. Keep a specific negative test that proves they are refused.
- **Existing regressions that must remain green:** every unrelated legacy `load_pilot_authorization()` and `require_pilot_authorization()` test with base purpose/stages; all existing real-source temporal authority tests after request fixture migration; checked semantic identity behavior; CLI early validation and success response shape; Root-N binding bridge; ReviewBundle and receipt schema tests.
- For every RED, run on exact unmodified candidate behavior (before its implementation), capture failing assertion, then implement minimal code and rerun. If the failure is import/collection/environment, repair only under later authorization and do not report it as behavioral RED.

## Plan Self-Review

- **Spec coverage:** Lifecycle A/B/C, canonical validator, exact pin, service independent reload, publication reload before first write, digest preimages, purpose, ordered stages, exact stream including nonzero, source/query/model/index/output/run/device scope, policy refs, fallback removal, output schema preservation, side-effect refusal, residual limits, and non-authority terminal state map to Tasks 1–11.
- **Step granularity:** each task owns a test surface and a reviewable implementation/interface boundary; request migration and caller migration are separated from validation and publication so each can be rejected independently.
- **Type consistency:** all prepare flow stages consume `PrepareAuthorizationArtifact` + `PrepareAuthorizationContext`; successful validation returns `AcceptedPrepareAuthorization`; service request carries artifact path and pin. Legacy `PilotAuthorization` remains a separate type/API.
- **Review gaps checked:** exact candidate has one production constructor/call site; required listed tests cover remaining callers. `local_semantic.py`, `review_bundle.py`, and `real_receipt.py` are explicit read-only compatibility targets. No broad wildcard scope is used.
- **Review Focus linkage:** source isolation and legacy separation Task 1–2; policy/scope preimage integrity Task 3/9; reload timing Task 5/7/10; exact nonzero stream Task 9.
- **No software-lineage ambiguity:** exact implementation base is candidate `79770e70472b261b94dd53acaf0b13a4ba720a57`; approved design and corrected plan are immutable authority refs only. First write and final descendant conditions are explicit.
- **Environment partitioning:** Gate-0 uses a preflight-verified existing sanctioned Python 3.11.9 interpreter with `PYTHONPATH` unset; its concrete path is recorded only at future execution. Runtime-feasibility/launcher host literals such as `/usr/bin/python3.11` remain a separate host-boundary observation and may be `NOT_OBSERVED`. Non-Gate-0 retains the frozen Python 3.14/importlib command; no mixed-interpreter whole-tree certification command remains.
- **Canonical JSON authority:** policy/scope projections use existing `gate0.canonical_json.canonical_bytes`; no duplicate serializer semantics are assigned to VIP-FVS. Record digest exclusion semantics remain unchanged.
- **Orchestration:** later authorized execution prefers fresh-main subagent-driven development, with serial dependency-bound writers and independent read-only analysis only; no task-DAG change.
- **Authority boundary and proportion:** this is a plan correction only; no implementation, execution, admin authority, execution branch, media/provider/cloud use, dependency installation, Gate promotion, or canonical-main mutation is authorized. The remediation ends at `REMEDIATION_CANDIDATE_READY_FOR_SEPARATE_RECERTIFICATION`.
- **Proportion:** eleven tasks retain the requested independently reviewable dependencies without splitting routine fixture edits into artificial microtasks; no schema/config/fixture additions are presumed.
- **Authority:** the plan does not authorize implementation. Implementation requires the separate owner/admin grant and exact path/base/branch binding stated in Global Constraints.
