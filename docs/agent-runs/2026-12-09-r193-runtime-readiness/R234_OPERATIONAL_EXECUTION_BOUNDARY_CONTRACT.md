# R234 Operational Execution Boundary Contract

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`  
**Task:** `VIP07-R234-OPERATIONAL-LOADER-AUTHORITY-AND-PILOT-EXECUTION-BOUNDARY`  
**Predecessor R233 baseline commit/tree:** `12ba111079893e661727c8aa763ba76b05805ac0` / `90c9d0ab7e01f1ccb207aa77c4a694ff04f5c6dc`
**R234 frozen implementation base/tree:** `3fa841ee255a7507dda49c23644f228ae5b2d681` / `c19614eb344988947691d390d98190bdacdbc064`
**Architect disposition:** `R233_MODEL_FREE_INTEGRATION_ACCEPTED / LIVE_IDENTITY_RECONCILIATION_ACCEPTED / OPERATIONAL_LOADER_INTERFACE_BLOCKER_CONFIRMED / R234_BOUNDARY_IMPLEMENTATION_AUTHORIZED / ACTUAL_EXECUTION_HELD`  
**Status:** implementation contract frozen for R234; no current operational release is issued.

## R235 scoped-release amendment

Architect disposition: `CONTEXT_LOCAL_VERIFIED_RELEASE_SCOPE_APPROVED / FROZEN_ENCODER_PRESERVED / R234_IMPLEMENTATION_CONTINUES`. This clarification amends R234 without changing its task identity, writable scope, acceptance gates, or lane ownership. It authorizes no actual model load, inference, or real-media access.

The frozen `eg2_model_loader.py` calls `validate_trusted_precall_binding()` without operational-release arguments. `pilot_runtime` may establish a narrow `contextvars.ContextVar` scope only after independently verifying the signed operational release. The validator call inside the unchanged loader must obtain and revalidate that scope, including current issuer status, expiry, revocation, exact binding digest, run/attempt/workload/reservation/evidence namespace, and the current BUILD/source identity. Outside the scope, validation fails closed. Context transports verified authority; it cannot mint authority or act as a production trust root.

The scope is synchronous and covers one loader invocation. A shared atomic consumption state is bound to the existing durable run reservation and remains shared across copied contexts. Consume the single-load allowance at the delegated validation boundary before constructor invocation; never refund it after constructor failure. Reject nested conflicting scopes and any repeated/copy-context invocation. Reset the ContextVar token in `finally` on every exit path. Do not use module-global release state, environment authorization, caller Booleans, or fallback behavior. The operational binding/context must carry and independently verify the current operational authorization-validator implementation commitment, separate from historical qualification implementation digests.

## R236 proof-object amendment

Architect disposition: `SECURITY_FINDING_ACCEPTED / ROOT_VERIFIED_PROOF_OBJECT_REQUIRED / R234_BOUNDED_REMEDIATION_AUTHORIZED`. A status projection must be derived only from the exact sealed `VerifiedPilotOperationalRelease` returned by the root signed-envelope verifier. Plain claims dictionaries, arbitrary callbacks, and callable `__module__`/`__name__` values do not establish trust. The root verifier supplies a recursively immutable claims projection. `test_only` is derived from verifier/trust-root classification, is monotonic through refresh and serialization, and can never be changed by a caller, binding adapter, ContextVar, or status refresh. A test-only proof may reach one fake constructor and return nonqualifying wrappers; it cannot authorize real model construction or actual-pilot admission. A private Python seal and exact type are software-contract mechanisms, not cryptographic isolation against arbitrary code execution in the trusted interpreter.

## R237 non-circular digest amendment

Architect disposition: `CIRCULAR_DIGEST_DEPENDENCY_CONFIRMED / DOMAIN_SEPARATED_OPERATIONAL_SCOPE_APPROVED / R234_IMPLEMENTATION_CONTINUES`. The signed release commits to a distinct `operational_scope_sha256`; the final operational binding separately retains its full canonical `binding_sha256`. The scope digest is:

```python
OPERATIONAL_SCOPE_DOMAIN = b"VIP07:EG2-OPERATIONAL-SCOPE:v1\x00"
operational_scope_sha256 = hashlib.sha256(
    OPERATIONAL_SCOPE_DOMAIN + canonical_bytes(operational_scope_projection)
).hexdigest()
```

The v1 scope projection includes every field of the operational binding, including historical qualification receipt/technical-identity evidence, source and expected-coverage commitments, model/runtime/profile identities, resource ceilings, BUILD/source identity, workload/attempt/reservation/evidence namespace, command, and operational-validator commitment. The projection is a closed, versioned allowlist; fields are never excluded by name prefix or dynamic rule. Within `operational_execution.release`, retain exactly `issuer_id` and `status_snapshot_sha256` in the scope projection. Exclude exactly `release_sha256`, `operational_scope_sha256`, `valid_from`, `expires_at`, `revoked`, and `test_only`; each is release-derived and must match the root-verifier-issued proof at validation. The signed proof's `operational_scope_sha256` must match the recomputed projection, and the complete canonical binding SHA must independently match the verifier-established ContextVar commitment. A correct scope digest cannot authorize a different complete binding.

Required regression evidence includes complete test-owned signed-envelope construction without circularity; immutable-scope and release-derived-field tampering; release substitution; wrong full-binding digest with correct scope digest; unknown binding/scope fields; test-only refusal for actual execution/admission; and historical R223 digest preservation. Check command, filenames, and reservation records for indirect self-reference before release construction.

## R238 operational trust-root and fake-constructor ruling

Architect disposition: `CALLER_SUPPLIED_TRUST_CLASSIFIED_TEST_ONLY / OPERATIONAL_TRUST_ROOT_NOT_ESTABLISHED / R234_MODEL_FREE_IMPLEMENTATION_CONTINUES`. The current `PilotTrustSnapshot` and `TrustStore` accept caller-supplied anchors; neither provides an independently established operational issuer registry. A cryptographic signature proves signing-key possession, not the key holder's operational authority. Therefore every proof issued through the current caller-supplied interface is permanently `test_only=True`, including a signature checked with the platform verifier. R234 must not add or fabricate an operational trust root.

The frozen loader does not expose its fake-constructor injection state to the delegated validator. A generic ContextVar scope for a test-only proof would therefore be unsafe. The scope rejects test-only proofs unless reached through the root-owned `run_test_only_operational_fake_constructor()` harness, which accepts no constructor/model/loader callback and invokes one fixed fake constructor. The result is explicitly nonqualifying. Omission of the harness capability fails closed before construction. This software contract does not claim isolation against arbitrary code execution in the trusted interpreter.

R234 can reach `READY_FOR_R234_OPERATIONAL_BOUNDARY_REVIEW` only with the disposition `MODEL_FREE_OPERATIONAL_CONTRACT_VERIFIED / OPERATIONAL_TRUST_ROOT_NOT_ESTABLISHED / ACTUAL_EXECUTION_HELD`. Actual model loading, inference, real-media access and operational admission remain unauthorized.

## R239 complete signed-claim reconciliation

Architect disposition: `PROOF_PROJECTION_INTEGRITY_FINDING_ACCEPTED / COMPLETE_SIGNED_CLAIM_RECONCILIATION_REQUIRED / R234_IMPLEMENTATION_CONTINUES`. The immutable proof projection preserves all signed claims, including `build_authority_sha256`, `execution_identity_sha256`, `runtime_representation_identity_sha256`, `source_window_authorization_sha256`, and the six `resource_ceilings`. The delegated validator compares or recomputes each claim from the exact binding before consuming the reservation. A correct scope digest does not make contradictory duplicate claims acceptable.

Freeze these v1 identities using `canonical_bytes` and the listed domains:

```python
execution_identity_sha256 = sha256(
    b"VIP07:EG2-EXECUTION-IDENTITY:v1\x00"
    + canonical_bytes({
        "command": execution.command,
        "configuration_sha256": execution.configuration_sha256,
        "operational_validator_sha256": execution.operational_validator_sha256,
    })
)

runtime_representation_identity_sha256 = sha256(
    b"VIP07:EG2-RUNTIME-REPRESENTATION-IDENTITY:v1\x00"
    + canonical_bytes(runtime_representation_projection)
)

source_window_authorization_sha256 = sha256(
    b"VIP07:EG2-SOURCE-WINDOW-AUTHORIZATION:v1\x00"
    + canonical_bytes({
        "source_id": source_workload.source_id,
        "corpus_id": source_workload.corpus_id,
        "authorization_refs": source_workload.authorization_refs,
        "workload_sha256": source_workload.workload_sha256,
    })
)
```

The runtime/representation projection is exactly: `model_revision`, `model_inventory_sha256`, `weights_sha256`, `processor_digest`, `tokenizer_inventory_sha256`, `runtime_lock_sha256`, `package_set_sha256`, `lexical_interpreter`, `lexical_interpreter_sha256`, `runtime_identity`, `environment_prefix`, `model_root`, `python_version`, `platform`, `device`, `weight_dtype`, `effective_modality_config_sha256`, `point_profile_id`, `point_profile_fingerprint`, `video_profile_id`, `video_profile_fingerprint`, `point_space_id`, `point_generation_id`, `point_revision_id`, `point_config_sha256`, `video_space_id`, `video_generation_id`, `video_revision_id`, and `video_config_sha256`. Resource ceilings are excluded from that identity and compared separately with exact structural/type equality. `build_authority_sha256` must equal the binding's BUILD envelope digest. The source workload digest commits to its frozen ordered-window manifest; no PTS or window detail is inferred by this projection.

The signed `resource_ceilings` mapping has exactly the six frozen names, each a positive integer with booleans rejected, and must equal the binding ceilings exactly. Never select the smaller of contradictory limits. Signed-envelope regressions must mutate each claim, correctly re-sign the envelope, preserve the scope digest where appropriate, and prove refusal before durable reservation consumption or fake construction. The status projection's nested ceiling mapping must remain immutable.

Required model-free control tests cover direct loader invocation outside scope, release expiry/revocation/status change after scope establishment, mismatched binding, repeated validation/construction, copied-context replay, conflicting nesting, constructor exception with no refund, and context cleanup on normal and exceptional exits. All invalid or consumed paths must make zero additional fake-constructor calls.

## Purpose and selected approach

R233 joins accepted historical R223 technical identity to the R232 pilot lifecycle in model-free synthetic execution. The remaining software boundary is the R223 loader's delegated pre-call validator: it currently recognizes only historical qualification bindings, and the shared pilot admission writer currently permits only `SYNTHETIC` mode.

R234 extends the existing `EG2CandidatePrecallBinding` and delegated validator with a closed, versioned operational-pilot binding. The current release, BUILD authority, technical identity, application source identity, exact run/workload, and resource/source scope must independently verify before the existing loader can call its one physical-model constructor. The loader and representation-defining encoder remain byte-identical. A separate pilot-only `REAL_EG2` admission contract will reuse the existing VIDEO_WINDOW writer, seal, authentication, and ranker. This task implements and tests those boundaries with test-owned trust/status and fake construction only; it issues no real operational release.

The R223 attempt-007 binding remains parseable and its historical receipt remains verifiable, but the consumed binding is ineligible for execution by the current application. A parsed or digest-matched binding alone is never executable.

## Identity boundaries

These independent identities must not be conflated:

1. **Representation identity** — pinned model, weights, processor/tokenizer, modality configuration, prompt, runtime, profile pair and qualified implementation bytes that determine embeddings.
2. **Qualification identity** — historical R223 attempt-007 source/campaign/receipt evidence that established bounded synthetic capability.
3. **Operational execution identity** — a separately verified current release permitting one specific run, BUILD workload, source scope, command/configuration, attempt/reservation, evidence namespace, source commit/tree and runtime ceilings.

If `eg2_model_loader.py` and the representation-defining contracts stay byte-identical, the accepted POINT and VIDEO_WINDOW fingerprints must stay unchanged. R234 authorization-validator and operational execution changes have separate source commitments and are not qualified merely by preserving those fingerprints.

## R234 boundaries

In scope:

- Closed operational-pilot binding parsing, trusted validation and retirement of consumed historical execution authority.
- Current release and issuer/status revalidation before loader construction; exact type and existing loader test seams remain in use.
- Minimal pilot-only actual-output admission distinct from synthetic, provisional, and ordinary admission.
- Nonqualifying fake encoder-to-persistence lifecycle tests using existing runtime and persistence code.
- A two-stage source-specific preparation/actual-run authorization packet made only from existing permissible repository records; missing rights, assets or source identities stay `NOT_OBSERVED`.
- Exact-candidate independent review, focused affected regression checks and durable report/receipt.

Held or excluded:

- Physical model load, actual inference, archive/protected media inspection, real source preparation, provider calls/downloads, or any actual pilot run.
- Issuing/activating a production trust root, real operational release, source-specific rights, or executable actual workload.
- Reusing R223 attempt-007 authorization, changing qualification evidence, altering representation fingerprints, modifying `eg2_model_loader.py`, introducing another loader/index/ranker, ordinary production CLI or dependency/runtime changes.
- Canonical-main integration, Gate promotion, production activation and destructive Git operations.

## Operational binding contract

The versioned binding must be closed and domain-separated from historical qualification. It must bind:

- The accepted R223 native receipt raw/canonical identities and historical binding digest, as evidence only.
- The exact verified R223 technical-identity projection, including artifact/runtime/profile and qualified implementation digests.
- Current signed phase BUILD envelope and independently supplied digest, permitted operation, current application commit/tree and operational source digests.
- Independently trusted operational-release digest, issuer/status snapshot, validity interval and revocation state.
- Exact source/corpus identity and authorization references, planned windows/workload, attempt identity, command/configuration, reservation and evidence namespace.
- Exact model/runtime/profile commitments and the six signed resource ceilings.

The existing exact-type loader boundary must remain legitimate: `EG2CandidatePrecallBinding` is the only accepted binding type. The delegated validator must validate the operational variant's full identity and current release before returning success to the existing load boundary. Validation failure must precede the fake/real constructor. Current trust/status unavailability, expiry, revocation, changed source/application/runtime, consumed attempt or workload and any mismatch fail closed. Test-only issuers remain test-only; tests cannot mint or publish a valid actual-pilot operational admission.

Historical attempt-007 parsing, canonical digest, receipt verification and qualification evidence are preserved. Current execution eligibility is a separate predicate: historical bindings always fail this predicate after consumption, even when their bytes and receipt are valid.

## Pilot-only actual-output persistence contract

The current `publish_pilot_video_admission()` accepts only synthetic seals. R234 adds the narrowest versioned actual-pilot receipt and verified reader contract needed for future authority-cleared EG2 output, reusing the existing VIDEO_WINDOW persistence writer, immutable seal, artifact reader and shared ranker.

The actual-pilot receipt must bind verified operational execution identity, current BUILD authority, source/window authorization, runtime/representation identity, real-output evidence provenance and exact sealed artifact inventory. The writer and reader require verifier-issued current operational authorization, not a free-form authorization reference. The operational admission schema and verifier must be distinct from:

- deterministic synthetic fixture admission;
- historical R223 actual-model synthetic qualification evidence;
- provisional REAL_EG2 qualification;
- ordinary `ADMITTED` production admission.

Test doubles exercise the production encoder-to-writer shape but can only produce a separate nonqualifying test record. They must not create a valid actual-pilot receipt or make actual-pilot retrieval/admission appear successful. Ordinary, provisional and synthetic behavior remains unchanged.

## Source-specific authorization sequence

R234 prepares the protocol and packet only; it authorizes neither stage:

1. A separate source-preparation authorization identifies the exact permitted assets and allows only the named local inspection, hashing and source-native sampling needed to establish identities, ordered windows, coverage and resource estimates. The output is a frozen workload manifest. It must not presuppose decoded frame identities that can only be observed after this authorized preparation.
2. A separate actual-pilot release binds the frozen manifest, exact operational identity and one bounded run using the already verified model/runtime. This release remains `NOT_ISSUED` in R234.

If existing repository records cannot establish permission, asset identity or corpus custody, record each missing field as `NOT_OBSERVED`. Do not infer rights or inspect media to fill the gap.

## Six-cycle contract refinement

These six passes refine the already selected delegated-validator design; they do not reopen the accepted model or representation decision.

1. **Separate identities:** keep representation, qualification and operational execution identities independent.
2. **Close the validator schema:** preserve exact `EG2CandidatePrecallBinding` type and add only an explicit operational variant.
3. **Separate historical readability from execution:** keep attempt-007 parse/receipt semantics while permanently refusing it as a current operational release.
4. **Bind current authority:** require independent release digest, active issuer/status, BUILD/run/source/runtime/command/resource commitments before construction.
5. **Keep persistence orthogonal:** add only pilot-specific actual-output admission over the existing writer/seal/reader/ranker; leave ordinary, provisional and synthetic schemas unchanged.
6. **Prove a safe preflight path:** exercise rejection zero-constructor cases and one successful fake-constructor path, then follow the encoder-to-persistence shape with nonqualifying doubles; retain the explicit hold on model/media execution.

## Frozen implementation interfaces and ownership

After this contract is committed at an immutable R234 base, use exclusive lanes:

| Lane | Exclusive writable files | Contract produced |
|---|---|---|
| A — operational binding and history retirement | `src/vip_fvs/eg2_candidate_identity.py`; `tests/vip_fvs/unit/test_eg2_candidate_identity.py` | Versioned operational binding parse/validation; consumed R223 readable but non-executable. |
| B — pilot actual-output persistence/admission | `experiments/persistent_local_index/video_persistence.py`; `tests/vip_fvs/unit/test_pilot_index.py` | Distinct verified actual-pilot admission/reader over existing shared persistence. |
| C — source-specific authority packet | `docs/agent-runs/2026-12-09-r193-runtime-readiness/R234_OPERATIONAL_AUTHORITY_PACKET.md` | Two-stage request packet; existing evidence only; missing rights/assets marked `NOT_OBSERVED`. |
| Root integration | `src/vip_fvs/pilot_authority.py`, `pilot_runtime.py`, `pilot_index.py`, `pilot_retrieval.py`, `pilot_execution.py`; listed R234 integration tests, report and receipt | Compose lanes A/B with one existing loader/runtime lifecycle; own candidate integration and final verification. |

Each native worker starts read-only and must verify its exact isolated worktree, branch, base, tree, cleanliness, task grant, Luna/Medium model, and exclusive paths before receiving write authority. No shared production or test path has multiple writers. If the native runtime cannot bind the requested worktree/base, record the exact failure and hold that lane; do not replace it with a serial worker or shared checkout.

## Verification gates and task sequence

1. **A — RED/GREEN:** preserve historical binding parse/digest/receipt behavior; reject attempt-007 at current execution validation; operational variant requires independent active release and exact binding.
2. **B — RED/GREEN:** valid current pilot authority admits only the exact verified REAL_EG2 output receipt; missing, fake/test-only or mismatched authority cannot produce actual admission; synthetic, provisional and ordinary controls retain existing behavior.
3. **C — evidence packet:** record source permission and rights evidence only when present; otherwise mark the specific missing elements `NOT_OBSERVED`; prepare distinct stage-one and stage-two release templates without issuing either.
4. **Root integration — RED/GREEN:** through the existing loader seam, missing release, consumed historical binding, invalid/expired/revoked release, technical mismatch, model/runtime substitution and consumed workload call the fake constructor zero times; one valid test-only operational binding calls one fake constructor and yields explicitly nonqualifying wrappers.
5. **Persistence composition:** fake runtime video-window outputs traverse the existing output/writer contract; the resulting fixture cannot pass actual operational receipt verification or actual admission.
6. **Review and verify:** exact-candidate independent review; affected R223/R228/R231/R233/R234 regressions; workspace verifier; secret audit; protected-file digest/fingerprint comparison; clean tree, signed checkpoint and fast-forward-only execution-branch publication. Actual model loads/inference, media, providers/downloads remain zero.

## Durable R234 outputs

- `R234_OPERATIONAL_EXECUTION_BOUNDARY_CONTRACT.md` — this frozen interface, design and plan.
- `R234_OPERATIONAL_AUTHORITY_PACKET.md` — source-preparation and separate actual-run release packet; no authority issued.
- `R234_OPERATIONAL_BOUNDARY_IMPLEMENTATION_REPORT.md` — decisions, implementation, tests, review and limitations.
- `R234_OPERATIONAL_BOUNDARY_IMPLEMENTATION_RECEIPT.md` — exact base/candidate/published SHA/tree, changed paths, verification, signatures and remote readback.

## Completion dispositions

- `READY_FOR_R234_OPERATIONAL_BOUNDARY_REVIEW`
- `BLOCKED_R234_FROZEN_LOADER_AUTHORITY_INTERFACE`
- `BLOCKED_R234_PILOT_ADMISSION_CONTRACT`
- `BLOCKED_R234_OPERATIONAL_BOUNDARY_VERIFICATION`

None of these outcomes means that actual source preparation, model execution, source rights, operational release, pilot admission, Gate promotion or production use occurred.
