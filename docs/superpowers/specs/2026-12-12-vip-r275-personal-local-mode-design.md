# R275 Personal Local Mode Design

**Status:** Proposed implementation design; Owner approval required before planning or implementation.  
**Goal:** Enable the single trusted Owner to perform bounded local video indexing and retrieval without making Secure Enclave and signed operational grants a prerequisite, while preserving Strict Authority unchanged.  
**Decision basis:** R275 investigation and Architect directive R275-A01.  
**Design scope:** Minimum Personal Local vertical slice over existing prepared `VIDEO_WINDOW` inputs. No actual workload is authorized by this design.

## 1. Decision and alternatives

Use architecture **C first**: a distinct Personal Local entrypoint and orchestration path over shared technical processing components. Treat B—two explicit profiles over one engine—as the conceptual product architecture, but do not introduce a profile flag or optional authority parameter into existing strict entrypoints. Strict Authority remains independently callable and behaviorally unchanged. Any Strict failure is returned as a Strict failure; it never dispatches or retries through Personal Local.

| Alternative | Disposition | Reason |
| --- | --- | --- |
| A. Keep cryptographic authority mandatory for all work | Rejected for the personal workflow | Preserves one authorization chain but keeps Owner signing, R274’s incomplete cancellation qualification, and the separate C4 strict status gap on the critical path to ordinary local discovery. Retain this path as Strict Authority. |
| B. Put both profiles behind common profile-aware orchestration now | Deferred as an implementation shape | It could reduce duplication later, but the current BUILD, admission and SERVE control flow directly requires verifier-issued strict objects. A common mode switch would widen the risk of bypass or cross-profile acceptance before seams are proven. |
| C. Add a separate Personal Local entrypoint over verified shared seams | Accepted initial shape | Keeps strict contracts intact and limits new orchestration to the personal path while reusing technical work where dependencies permit. |

Reconsider consolidating C toward B only after the implementation demonstrates narrow shared technical interfaces, unchanged Strict behavior, and no cross-profile artifact acceptance. Reconsider making Strict mandatory for all work if the deployment becomes multi-user, shared/managed/protected, unattended, externally operated, or requires third-party-verifiable approval.

## 2. Repository-grounded current coupling

The existing ordinary V2 path is cryptographically composed end to end:

- `build_ordinary_v2_video_index()` in `src/vip_fvs/ordinary_v2_build.py` reconstructs source-rights and signed BUILD release authority, refuses TEST_ONLY, starts a supervised child, then reconciles parent-owned completion.
- `_build_prepared_video_revision()` verifies sealed BUILD release/reservation types and scope, enters `ordinary_v2_build_loader_scope()`, and calls `load_controlled_local_eg2_runtime()`. The private TEST_ONLY scope is fixture-only and is not a Personal Local route.
- `load_controlled_local_eg2_v2_runtime()` in `src/vip_fvs/eg2_model_loader.py` currently requires strict serving startup, technical identity, serving grant, pre-call binding and construction reservation. Calling the strict loader with fabricated objects or using raw unqualified model loading is prohibited.
- `ordinary_v2_admission.py` verifies signed source-rights and output-attestation proofs and only then issues an authenticated-snapshot admission capability. `read_admitted_ordinary_v2_video_revision()` independently rechecks those proofs and the authenticated persisted snapshot.
- `local_v2_session.py` reconstructs admission and trust, verifies and revalidates the signed `LOCAL_V2_SERVING` grant, enforces signed budgets and reserves construction before calling the controlled loader. `video_serving.py::search_admitted_ordinary_v2_video()` requires the admitted snapshot capability and a controlled real EG2 VIDEO_WINDOW runtime.
- C4, recorded in `R270_OWNER_KEY_AND_LOCAL_TRUST_QUALIFICATION_RECEIPT.md`, concerns ordinary strict trust-status provenance, freshness and anti-rollback. The current caller-supplied config/status digest match is not an independent status authority. C4 remains a Strict Authority operational hold; it is not a Personal Local prerequisite because that path has no trust-status or signed-grant dependency.

This coupling means a wrapper around the current strict BUILD function is insufficient. The implementation must extract only the lowest practical **technical** seams; it must not tunnel through strict authority validation.

## 3. Proposed public entrypoints and contracts

The following names are design proposals, not existing APIs:

```python
preview_personal_local_video_workload(
    *, workload_path: Path, expected_workload_sha256: str,
) -> PersonalLocalWorkloadPreview

run_personal_local_video_workflow(
    *, selection: PersonalLocalSelection,
    startup_config: PersonalLocalStartupConfig,
) -> PersonalLocalCompletionReceipt

open_personal_local_video_session(
    *, selection: PersonalLocalSessionSelection,
    startup_config: PersonalLocalSessionConfig,
) -> PersonalLocalSession
```

The initial CLI should expose the same explicit flow: inspect a workload preview, display its exact source and workload identity, operations (BUILD then bounded query), index destination, model/runtime identity, resource limits and retention policy, then ask the Owner in the active local interactive session to confirm once for the bounded workflow. The application may record that UI confirmation event and session metadata, but this is not authentication or proof of human identity. No repeated prompts are needed for internal steps already covered by this consent. Cancellation creates no authorization and no constructor entry.

`PersonalLocalStartupConfig` is a closed, canonical, digest-checked local configuration. It selects the approved workload manifest and its independent expected digest, application/runtime identity commitments, exact output root, attempt namespace, fixed resource/deadline ceilings and retention rules. The digest pin is provided independently of the bytes. It contains no grant, trust snapshot, key, verifier callback, caller factory, TEST_ONLY marker or opaque strict proof.

`PersonalLocalConsentRecord` is a separate closed local execution record, bound to the preview’s source identity/revision/hash, workload-manifest digest, exact prepared-frame/window coverage and PTS/timebase digest, operation set, destination, model/runtime commitments, ceilings and retention policy. It records the local UI confirmation event and time as an application observation. It is not signed, is not a verifier-issued capability, and does not assert cryptographic identity or non-repudiation. The UI obtains consent at execution time; a stale consent whose workload or any bound commitment changed is refused.

`PersonalLocalCompletionReceipt` uses a separate closed schema and personal-local namespace. It records consent/workload identity, source and artifact digests, implementation/runtime/model/profile identity, attempt and terminal disposition, exact encoded-input accounting, native temporal evidence, and resource observations with their measurement classification. It is not an ordinary V2 output attestation, admission receipt, signed grant, or Strict Authority capability.

## 4. Shared technical seams and profile-specific orchestration

**Keep Strict-only and unchanged:** `build_ordinary_v2_video_index()`, `ordinary_v2_build_authority.py`, signed-proof verification and admission in `ordinary_v2_admission.py`, strict output-attestation/completion contracts, `local_v2_authority.py`, strict `local_v2_session.py` startup/grant checks, and strict serving/admission entrypoints. Preserve all helper/key/custody-pin/recovery artifacts and existing strict tests with their current meaning.

**Extract or expose narrowly, after verifying dependencies during implementation:**

1. Pure closed-manifest and prepared-input validation, safe descriptor-based reads, artifact digest checks, `VideoBuildSpec`/`VideoIdentity` validation, ordered frame/window reconstruction and native PTS/timebase evidence from `ordinary_v2_build.py`.
2. The controlled runtime/model qualification and direct-modality profile construction underneath `eg2_model_loader.py`, with distinct profile-specific authorization gates before a shared constructor. Personal Local must still pin and validate the exact existing model, weights, processor, runtime, package set and modality profile. The strict wrapper must retain every existing authority check; no caller-selectable generic “authorized” boolean is allowed.
3. The encoding debit, deadline/resource sampling, ordered persistence/finalization and stable output inspection primitives from `_build_prepared_video_revision()` and `ordinary_v2_output_evidence.py`, separated from strict grant/seal construction and classification.
4. Authenticated byte/snapshot integrity, canonical persistence validation, query encoding, ranking and result/source-temporal projection beneath `read_admitted_ordinary_v2_video_revision()` and `search_admitted_ordinary_v2_video()`; add a personal reader that accepts only the personal completion record plus independently verified local artifacts, never a strict capability or vice versa.

Share technical validators and engine operations, not authority-bearing objects. Keep profile-specific top-level orchestration, startup, consent, attempt reservation and completion contracts. Do not introduce a second database/index format or processing engine. Preserve generation/revision identity semantics; use only the smallest distinct personal-local evidence namespace/receipt discriminator required to prevent cross-acceptance.

The shared core must not accept policy claims from either profile as the sole source of its technical expectations. Each profile performs its own authorization check before calling the common operation; the core independently checks technical identities, inputs, temporal evidence, budgets and persisted outputs.

## 5. Persistence, retrieval and execution boundaries

The vertical slice is: workload preview → explicit Owner consent → validate already-prepared `VIDEO_WINDOW` inputs → one bounded controlled model construction → persistent index creation → independent output integrity inspection → open the verified Personal Local snapshot → one bounded natural-language query → attributable hits with original source and native PTS/timebase evidence.

Use the existing persistence engine, safe local output path checks, canonical index records and generation/revision identity. Keep sources immutable. Bind the consent and completion receipt to content and configuration digests, not paths alone. Record one durable attempt identity before construction, refuse duplicate/replayed attempts, and preserve interrupted or partial artifacts as ineligible. Publish successful completion only after the existing stable-output checks have reconciled all expected artifacts and execution accounting. No index becomes queryable merely because a process returned success.

Resource caps, deadlines, model-load/encoded-input counts and safe paths are enforced in application control flow; RSS/MPS/temp readings remain sampled measurements, not hard OS containment. Use existing offline/local mechanisms. Do not claim network isolation unless directly enforced and observed; Personal Local must not perform provider calls, downloads or cloud fallback.

## 6. Threat model and non-guarantees

Personal Local is for one trusted Owner on his own Mac and archive. It is designed to prevent mistaken or expanded workloads within the application, detect changed/missing input and output bytes, preserve source identity and native temporal coordinates, bound expected work, avoid accidental source mutation, and refuse incomplete or inconsistent publication.

It does **not** prove who approved a workload to a third party; provide non-repudiation; protect consent records or attempt journals from a malicious process running as the same user; resist host-root compromise, hostile kernel/runtime, privileged disk rollback or replacement of the application; or provide the strict path’s cryptographic issuer/revocation semantics. Ordinary local user confirmation is a UX/operational boundary, not equivalent to Secure Enclave signing. C4’s status guarantees are neither claimed nor reproduced.

No TEST_ONLY authority is used for Personal Local. No fake grants, trusted objects, capabilities, seals or signatures are created. Personal records are positively identified as Personal Local, and strict readers reject them by schema/profile validation.

## 7. Minimal anticipated implementation paths

Exact paths will be finalized only after the approved plan and source-level seam verification. Expected narrow change set:

- New `src/vip_fvs/personal_local_video.py` for the personal public workflow, closed startup/consent/completion contracts and orchestration.
- Narrow extraction in `src/vip_fvs/ordinary_v2_build.py` and `src/vip_fvs/eg2_model_loader.py` for shared technical validation/constructor access; preserve strict wrappers and their checks.
- Narrow personal snapshot open/query seam in `src/vip_fvs/ordinary_v2_output_evidence.py`, `experiments/persistent_local_index/video_persistence.py`, and `src/vip_fvs/video_serving.py` only where current APIs conflate strict authorization with reusable integrity/retrieval.
- One explicit CLI entrypoint in the existing CLI module, with no change to strict defaults.
- Dedicated Personal Local unit/integration tests; existing Strict Authority tests remain unchanged, with only additional cross-profile regression cases.

No source edits are authorized by this design directive. The listed paths are proposals for the later approved implementation plan, not a present writable grant.

## 8. Synthetic acceptance and shortest credible path

Before any real media/model run, model-free synthetic qualification must exercise the entire Personal Local vertical slice and prove:

- Missing, cancelled, stale or altered consent refuses before constructor entry; changing source/workload/temporal/config/output/resource/retention commitments invalidates consent.
- Unsafe/traversal/symlink paths, missing/extra/reordered/changed frames, artifact tampering and mismatched source/model/runtime identities fail closed.
- Source bytes remain unchanged; ordered frame/window identities and source-native PTS/timebase survive build, persistence, result projection and playback-link construction.
- Construction, per-window encode debit, deadlines, resource ceilings, duplicate attempts and interrupted recovery obey their declared bounds; no refund or successful receipt follows attempted failed work.
- A child failure, late result, incomplete seal, inconsistent inventory or failed stable read cannot publish completion or enable retrieval.
- The personal reader opens only a valid Personal Local completion and independently verified artifacts; strict admission rejects all personal records/artifacts.
- Fault injection into Strict Authority produces only a strict refusal and cannot dispatch Personal Local. Personal Local completes without importing, resolving or invoking the helper, owner key, signed-grant verifier or strict trust-status loader. Existing strict security regression suites remain semantically unchanged and pass.
- Qualification is marked synthetic/model-free and is never represented as actual model, media, retrieval-quality or operational-authority evidence.

The shortest later route is therefore a dedicated explicit CLI preview/consent/build/query command, one prepared-workload fixture exercising the shared technical seams, and the cross-profile/strict regressions above. Desktop UI can follow; no new GUI design, sampling method, model, database, provider or sandbox is in this slice. A later real S07 workload still requires separate explicit Owner authorization covering that exact workload and any required model/media operation. R275-A01 grants no such authorization.

## 9. Reconsideration triggers and approval gate

Reopen the design only if source inspection during implementation shows that the proposed technical seams cannot be extracted without weakening strict checks; if current controlled runtime qualification cannot safely support both profile-specific gates; or if the product becomes multi-user, remotely/unattended operated, externally connected, subject to third-party approval evidence, or exposed to a hostile same-user/root threat. Any such finding returns to Architect adjudication rather than triggering silent scope expansion.

This specification is the only authorized R275 deliverable. Product implementation, Superpowers writing-plans, model/media operations and actual workload execution remain unauthorized until Yusuf approves this completed design and receives the applicable later directives.
