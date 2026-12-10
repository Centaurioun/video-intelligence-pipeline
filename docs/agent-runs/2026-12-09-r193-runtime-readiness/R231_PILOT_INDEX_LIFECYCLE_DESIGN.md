# R231 Pilot Index Lifecycle Design

**Goal:** implement an isolated, model-free pilot first-index lifecycle that starts from pre-build authority, reuses the existing VIDEO_WINDOW persistence writer and immutable seal, publishes a distinct pilot-only admission commitment, authenticates the resulting snapshot, and retrieves through the shared ranker.

**Authority:** Principal Architect R231, task `VIP07-R231-PILOT-INDEX-LIFECYCLE-AND-EXECUTION-BOUNDARY`; base `21751b34c9fe9f4188f80b693f7184b33559441c`, tree `990e524457a101bf69330c0e3de3c6300396fab2`, existing R193 execution branch. This design and plan are within R231's explicit file/path grant.

## Intent and boundaries

R228/R230 established bounded model-free authority, runtime and retrieval composition, but did not implement pilot-only index admission or the first-index lifecycle. R231 accepts that milestone with limitations and authorizes synthetic fixtures and deterministic nonqualifying vectors. Real model loading/inference, real or protected media, provider activity/downloads, production operation and Gate promotion remain held.

Success is an end-to-end synthetic run that proves: the pre-build grant contains no digest for future artifacts; the model-free runtime cannot reach the real constructor; one isolated VIDEO_WINDOW index is written and sealed using existing persistence; a separate pilot receipt commits to the completed seal and actual inventory; only an authenticated pilot reader can produce the retrieval snapshot; and the shared ranker returns a clearly nonqualifying result retaining source-native PTS and rational timebase.

## Goals

- Use a versioned, closed build/retrieval authority contract with exact corpus, source/revision, sampling, representation, planned index and resource commitments.
- Verify pre-build authority and source/window commitments before opening a writer or model/runtime boundary.
- Construct and seal the first disposable index without an ordinary or provisional admission receipt.
- Bind post-build pilot admission to authority, seal, artifact inventory, coverage and representation identity.
- Authenticate pilot snapshots through the existing persistence verification machinery, with minimal additive factoring that preserves ordinary and provisional reader behavior.
- Enforce model-free mode, one-shot attempt consumption, timeout, restart refusal and partial-failure preservation.
- Prove refusal paths with call counters and the composed lifecycle, not only isolated validators.

## Non-goals and anti-goals

- No actual model construction, model load, inference, real/protected source access or production issuer/revocation authority.
- No new embedding/scoring algorithm, alternate ranker, ordinary-admission reuse, provisional-qualification reuse, full scheduler, persistent quota service, database schema or modification to protected loader/qualification sources.
- No pre-build authority dependency on an artifact digest that cannot exist until after construction.
- No claim that synthetic windows, injected vectors, process-local budget accounting or a model-free child timeout qualify MPS resources or real-video retrieval quality.

## Current system evidence

- `VideoBuildSpec`, `open_video_revision`, `append_video_window`, `begin_video_finalization` and `resume_video_finalization` already provide deterministic construction and sealing.
- `read_admitted_video_revision` authenticates an immutable file snapshot only when both a valid seal and an ordinary admission receipt exist. The provisional reader is separately restricted to qualification.
- `publish_video_admission` intentionally creates ordinary synthetic admission; R231 explicitly rejects using it as a pilot shortcut. A pilot-specific reader/receipt is therefore required.
- R230's run budget is process-local; restarting a process loses consumption state. Deadline checks are cooperative and cannot stop an in-flight operation.
- `pilot_runtime.py` currently defaults to the controlled real loader and accepts an injected preconstruction callback result, including arbitrary objects. These are R231 F01/F03 boundaries. Startup commitments also do not independently reconstruct full live runtime identity (F02).
- Canonical main remains `8b726fdb38835b808deddf6a654b22575abb3889`; execution remote at R231 start is `1342a2e35a382723be954bc98b06676544036a7b`, safely ancestral to the execution HEAD.

## Approaches adjudicated

1. **Repurpose ordinary REAL_EG2 admission:** rejected by R231. It would blur pilot permission with the ordinary representation gate and inherit a receipt whose authority meaning is wrong.
2. **Reuse provisional qualification admission:** rejected by R231. It is qualification-only and cannot represent a pilot corpus or source permission.
3. **Build separate persistence and retrieval engines:** rejected. It duplicates sealing/authentication/ranking and creates drift.
4. **Selected — distinct pilot admission over existing persistence/seal:** pre-build authority commits to intended work only; existing writer constructs and seals the index; a versioned pilot receipt then binds the exact completed artifacts and authority; a pilot-only reader delegates immutable payload capture and seal verification to shared persistence code; shared VIDEO_WINDOW ranking remains the sole scorer. This keeps the smallest trust-boundary change while avoiding the circular dependency.

The Architect also selected supervised child execution plus an exclusive durable run-consumption record for a future actual attempt. R231 implements and tests only the generic one-shot safety boundary with synthetic child processes; it does not release actual model execution.

## Lifecycle contract

```mermaid
flowchart LR
  A[Signed pre-build authority] --> B[Verify exact source and coverage commitments]
  B --> C[MODEL_FREE runtime + verified preconstruction]
  C --> D[Isolated existing VIDEO_WINDOW writer]
  D --> E[Finalize and immutable seal]
  E --> F[Pilot-only admission receipt]
  F --> G[Authenticated pilot snapshot reader]
  G --> H[Shared VIDEO_WINDOW ranker]
  H --> I[Explicitly nonqualifying result]
```

Authority phases are separately versioned and closed:

- `BUILD`: independent trusted root/digest/status plus exact corpus and source/revision identities, source digests, rights/lineage references (synthetic values only in tests), sampling policy, ordered expected coverage, representation/runtime plan, generation/revision/space, query commitments and signed limits. It cannot contain actual seal, artifact, or admission hashes.
- `RETRIEVAL`: independently verifies the same build authority digest and adds the pilot receipt digest, sealed artifact inventory digest and exact completed generation/revision. It cannot widen corpus, query, runtime, policy or ceilings.

The pilot receipt domain and schema are distinct from ordinary admission. It includes build authority digest, generation/revision, immutable-manifest digest, seal digest, actual artifact inventory hashes, expected-versus-observed window coverage, source/revision membership, representation/profile and schema compatibility identity. Its own canonical digest is checked out-of-band for retrieval authorization. Any missing/mismatched coverage or altered artifact refuses before ranking.

The model-free runtime is an explicit mode that requires a sealed `VerifiedPilotPreconstruction` object bound to the same authority digest, source/window commitments and live implementation identity. It accepts only an explicitly supplied nonqualifying factory. Actual mode refuses without an unforgeable future operational-release capability; R231 does not create such a release. The qualified encoder modules and fingerprints remain byte-for-byte unchanged.

`pilot_execution.py` provides a one-shot attempt reservation file created exclusively beneath an explicit run root. The reservation binds attempt/run/authority identity and remains consumed after restart, timeout, crash or failure. A supervised child receives a bounded wait; timeout terminates then kills if needed, records the terminal outcome, and preserves partial artifacts. Reconstructing an adapter cannot reuse the same attempt. This is local engineering verification, not a persistent production service or actual resource qualification.

## Constraints and failure semantics

- Preserve source media, source-native integer PTS, stream index and rational timebase. Synthetic fixtures are not source evidence.
- Keep all temporary build artifacts within test-owned `tmp_path`; do not create user model/media/index outputs.
- Pilot admission is incapable of satisfying ordinary or provisional trust expectations.
- Unknown, malformed, expired, revoked, substituted, incomplete or mismatched authority/snapshot/runtime refuses closed before the first affected boundary.
- Existing ordinary `read_admitted_video_revision`, provisional read behavior, ordinary admission, shared ranker and all five protected encoder/qualification files remain unchanged in behavior/bytes.
- No archive work or model/network operation is authorized. Attempt-007 authorization must not be reused.

## Six-Cycle Iterative Refinement

1. **Live evidence and scope:** verified exact R231 base and clean worktree; read R228 contract/authority packet, runtime/retrieval implementation and persistence APIs. R231 grants only the listed files and model-free synthetic lifecycle.
2. **Gap, authority and dependency audit:** closed the future-artifact circularity by separating build authority from retrieval admission. Identified persistence's ordinary-receipt requirement and three startup findings F01–F03. Task B precedes C/D; A and E can be developed on their disjoint paths, while integrated composition waits for all.
3. **Alternatives and smallest solution:** rejected ordinary/provisional receipt reuse and a second persistence engine. Chosen minimal pilot-specific receipt/reader adapter over existing writer/seal and ranker, plus explicit model-free runtime and one-shot execution adapter.
4. **Executable plan:** test-first sequence with RED evidence for refusal boundaries, then authority/runtime, receipt/authentication, lifecycle, and child execution tests; integrate only after exact-base and path checks.
5. **Adversarial review and tests:** exercise forged authorities/preconstruction, future-digest circularity, incorrect coverage, source/revision substitution, altered seal/artifacts, replay/restart, timeout and partial failure. No model or media execution. Independent source review after exact candidate; tests on the controller's pinned environment.
6. **Integration and next frontier:** final signed execution branch commit and evidence receipt; verify main observation separately from execution branch; report runtime boundaries still not operationally qualified. Reconsider only if shared-reader factoring changes ordinary/provisional semantics or the unmodified controlled loader cannot be safely placed behind the model-free boundary.

## Reconsideration triggers

Stop and report `BLOCKED_R231_QUALIFIED_RUNTIME_AUTHORITY_BOUNDARY` if a safe explicit model-free mode requires changing a protected encoder/loader identity. Stop and report `BLOCKED_R231_PILOT_INDEX_ADMISSION` if a distinct pilot receipt cannot be authenticated without permitting pilot evidence to satisfy ordinary/provisional trust. Report `BLOCKED_R231_MODEL_FREE_LIFECYCLE_VERIFICATION` if a complete synthetic fixture cannot be admitted through the isolated pilot path without real-source/model authority.

## Remaining builder decisions

Exact field names and strict canonical encodings may be selected in the implementation plan. No decision may weaken the phase split, artifact binding, ordinary/provisional isolation, mode refusal, source-native timing, or execution holds.
