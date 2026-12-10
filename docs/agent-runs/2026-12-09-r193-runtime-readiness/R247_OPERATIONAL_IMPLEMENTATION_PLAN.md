# R247 — Operational Trust and Runtime Implementation Plan

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R247-OPERATIONAL-IMPLEMENTATION-PLAN`
**Plan status:** `PROPOSED_FOR_ARCHITECT_REVIEW`
**Implementation authority:** `NOT_GRANTED`
**Execution:** `MODEL_FREE_PLANNING_AND_READ_ONLY_INSPECTION_ONLY`

## 1. Outcome and boundaries

This plan advances the accepted R240 model-free composition toward a bounded real-world video retrieval pilot. It is grounded in the adopted R240 closeout and R246 trust-design direction, with the binding R247 refinements below. It does not authorize implementation, actual model/runtime loading, inference, indexing, media inspection, operational trust activation, key generation, provider activity, external media transfer, actual-pilot admission, canonical-main integration, or Gate promotion.

The present state is not executable operational authority. R240's caller-supplied `PilotTrustSnapshot` remains permanently test-only; `verify_actual_pilot_operational_authority()` correctly refuses because independent post-run output proof is unavailable; and `load_receipt_first_pilot_runtime()` rejects `ACTUAL_PILOT` with `PILOT_OPERATIONAL_RELEASE_NOT_SUPPORTED`. Passing future software tests would establish software behavior only, not issuer authority, source rights, or permission to run a pilot.

Preserve R240's closed BUILD/release contracts, signed proof type, scope and output digest domains, one-shot reservation semantics, qualified local EG2 loader, shared retrieval/index lifecycle, and pilot-only admission distinction. Do not introduce a second cryptographic subsystem, loader, encoder, index, ranker, execution supervisor, general PKI, issuer registry, provider, or scheduler.

## 2. Current repository and preparation evidence

The Architect accepted R246's signed documentation publication at `e84d694ad9639c28dca9ae0a7161212e2b06cffe` (tree `4ade9d625a8f0c4248334fbc438e3106fc2e5f72`). At this plan's preparation checkpoint, the execution branch is `codex/vip07-r193-runtime-readiness-20261209`, clean and equal to its live remote ref; canonical `main` is `8b726fdb38835b808deddf6a654b22575abb3889`.

R246 Stage 1 preparation (Architect-adopted as Controller-reported measurements) covers eight allowlisted sources, 24 bounded samples, a private source-native PTS/timebase ledger and corrected bounded image derivatives. Exact locators, raw source digests, frames and private ledgers remain outside Git and Architect messages. Stage 1 preparation cost is measured only for that preparation; future EG2 inference, encoding, indexing and retrieval cost is `NOT_ESTIMATED`. Semantic relevance of any source to “Sahnenin ortasında piruet yapan balerini bul” is `NOT_OBSERVED`. The eight-source set and 24 samples are not an approved execution workload.

The permitted R247 attribution audit compared retained `showinfo` evidence with bounded FFprobe frame evidence at the same source-stream integer PTS and timebase: 24/24 selected frames matched by stream index, exact PTS and `best_effort_timestamp`, with decimal display values agreeing to microsecond precision. `pkt_duration` was unavailable for all selected frames; the selected duration ticks are therefore showinfo evidence only. A diagnostic `-seek2any` attempt returned no frames and HEVC missing-reference diagnostics at non-keyframe seek positions; that seek-mode result is excluded from the accepted attribution comparison and does not establish source corruption. No extraction or semantic inspection was repeated.

The transformation ledger reconciles the apparent resize discrepancy: all 24 samples have first-pass and final derivative records; only the 21 samples whose long edge exceeded 960 px required a second bounded resize. The remaining three final derivatives were retained/re-encoded without a dimension reduction. First-pass artifacts remain preserved in restricted local evidence. Do not place locators, image data, source digests, private evidence paths or machine-specific trust/runtime records in this repository.

Read-only local inspection found the repository's ECDSA P-256/SHA-256 verifier adapter and a separately deployed macOS helper identity boundary. No production construction of `HelperRuntime` or `MacOSSignatureVerifier`, actual deployed helper identity, independently approved trust-config digest, operational issuer provenance/custody, or protected operational status/high-water service was observed. `/Users/yusuf/VIP-Workspace/runtime/registry/resources.json` is local resource discovery/integrity metadata, not an authority root. Historical R223/R207 synthetic/runtime measurements may inform how to estimate, but they are not actual-workload ceilings and do not establish a deployed verifier.

## 3. Binding design refinements

1. **Independently rooted config (R247-D01).** A fixed path and restrictive permissions are necessary but insufficient. The verifier must obtain the independently approved configuration digest through a trusted deployment/root-owned verifier input that the caller cannot select, replace, override through environment/CLI, or pass as a parameter. The precise deployment mechanism must be chosen from evidenced local capabilities before implementation. If no such independent root can be verified, remain fail-closed. Reuse the existing ECDSA P-256/SHA-256 adapter only after deployment qualification. No alternate crypto system. The current caller-supplied trust interface and all proofs it produces remain test-only permanently.
2. **Status without circularity (R247-D02).** Keep three distinct records: (a) the immutable initial status snapshot digest committed by the signed release; (b) each later independently signed issuer status snapshot used for current freshness/revocation checks; and (c) persisted local high-water state used to detect rollback. Revalidation never rewrites the release's original `status_snapshot_sha256`. Equal sequence is accepted only for identical authenticated content and while valid; same-sequence contradiction or a lower sequence refuses. Planning defaults are maximum age five minutes, future skew sixty seconds, and maximum signed status validity fifteen minutes, subject to activation-policy approval. Assess the present protected local-state capabilities and a fresh independently authenticated status alternative; do not assume tamper-proof hardware exists or is required. Retain the limits against privileged-host rollback and stale offline revocation.
3. **Actual startup composition (R247-D03).** Remove the `ACTUAL_PILOT` refusal only through a narrow branch that verifies operational proof/status and then reuses the already qualified receipt-first EG2 loader, runtime identity checks, and `PilotAttemptRunner` supervised one-shot lifecycle. No separate model loading, encoding, indexing, ranking, or execution stack.
4. **Independent output evidence (R247-D04).** Keep pre-run release, supervised observations, sealed output, independent output verification, and pilot-only admission as separate proof steps. The process that produced output cannot authorize it by self-reporting a digest. Recompute and reconcile the existing R240 canonical output commitment (including observed index representation, inventory coverage and domain-separated execution output evidence) against the exact signed workload and artifacts. Pilot admission requires both verified run authority and independently verified output evidence; it is not ordinary or production admission.

## 4. Prospective workload and resource-estimation method

1. First obtain exact source-rights, provenance, custody, privacy, lineage, and permitted-derivative evidence for the candidate set. None is inferred from R246 preparation or an Owner attestation alone.
2. An authorized workload curator—not model inference—selects motion-suitable **ordered multi-frame VIDEO_WINDOWs** from an approved source allowlist using source-native PTS/timebase and deterministic window construction. Preserve source and window ordering, exclusion/coverage reasons, immutable source revisions, authorization references, query bytes/normalization, a deterministic query-to-primary-source crosswalk and a frozen workload-manifest commitment. Do not infer that any prepared video contains a pirouette. Query-to-source relevance and coverage remain `NOT_OBSERVED` until independently judged under an approved protocol.
3. Keep the existing R246 24 isolated frames as source-preparation samples only. They do not qualify a motion benchmark or automatically determine Stage 2 coverage. If the authorized workload cannot support motion-relevant ordered windows without additional source access, stop for a separately scoped decision; do not inspect or sample more media under this plan.
4. Estimate six ceilings only after a specific ordered workload and execution identity are frozen. Separate measured non-model preparation/metadata costs from model inference cost. Use historical R223 synthetic observations only as explicitly labeled prior evidence for test design or conservative planning, never as direct ceilings. Any actual-run ceiling must be positive, workload-specific, evidence-backed and signed in its own one-run release. `max_model_loads` stays exactly one. No model load, dry-run inference, or indexing is part of this planning method.

## 5. Work packages and dependency order

Implementation below is a future proposal pending Architect review and a separate exact path/scope implementation grant. Work package names do not create writers or grants. Keep one exclusive owner per path. Because W1/W2 touch the same authority boundary, serialize their shared-file integration. W3 and W4 can be implemented concurrently only after proof/runtime interfaces are frozen and their paths remain disjoint. W5 follows both.

### W1 — Independently rooted configuration and proof classification

**Interfaces to reuse:** `pilot_authority.PilotTrustSnapshot`, `VerifiedPilotOperationalRelease`, `verify_pilot_operational_release()`, `verify_operational_release_snapshot()`, `_trust_is_test_only()`; `source_authority.macos.MacOSSignatureVerifier`; `source_authority.macos_runtime.HelperRuntime` and `resolve_helper()`; R240 closed release payload and proof seal.

**Proposed exclusive paths:** new `src/vip_fvs/pilot_trust_config.py`; `src/vip_fvs/pilot_authority.py`; existing `tests/vip_fvs/unit/test_pilot_authority.py`; new `tests/vip_fvs/unit/test_pilot_trust_config.py`. Any new integration fixture path must be named in the later grant.

**TDD sequence / RED-GREEN:** add failing tests for caller-selected config path/digest, environment/CLI override, symlink/owner/mode/closed-schema violations, unapproved digest, unknown issuer/fingerprint/algorithm, malformed or invalid signature/domain, test-trust promotion, and operational proof minting outside the single configured issuer; then implement one fixed verifier entrypoint whose independently rooted approved digest is not caller-controlled; rerun the focused tests and existing R240 authority tests.

**Acceptance:** only the exact configured issuer and exact independently committed config digest can produce a non-test operational proof; trust source and deployed verifier identity are explicit and fail closed; caller-supplied trust remains test-only; existing ECDSA P-256/SHA-256 only; no private key or secret enters Git; R240 digest domains/payload closure stay compatible.

**Stop if:** no non-caller-controlled approved digest root or qualified deployed verifier can be evidenced; issuer provenance/approval/key custody is absent; the exact helper identity is not independently qualified; or the design requires a new crypto framework, general PKI, key generation or trust activation.

### W2 — Signed status, freshness, revocation and rollback

**Interfaces to reuse:** `IssuerStatus`; `revalidate_pilot_operational_release()`; `revalidate_operational_release_status()`; `verify_operational_release_snapshot()`; `consume_operational_reservation()` and durable one-shot reservation in `pilot_execution.py`; immutable release `status_snapshot_sha256`.

**Proposed exclusive paths:** new `src/vip_fvs/pilot_operational_status.py`; `src/vip_fvs/pilot_authority.py` (serialized with W1); `src/vip_fvs/pilot_execution.py` only if a separately protected high-water persistence adapter is required; focused new or existing authority/status unit tests, with exact test file ownership fixed in the later grant.

**TDD sequence / RED-GREEN:** fail on unsigned, stale, future-dated, expired, revoked, wrong-issuer/config/release, malformed, sequence rollback, contradictory same-sequence content, and status-service unavailability; prove equal sequence plus identical authenticated bytes is permitted only inside validity; prove refresh does not mutate the release's initial snapshot digest; exercise reservation consume at existing revalidation boundaries and ensure consume failures are never refunded; implement closed status parsing/authentication and high-water compare/update only after a persistence mechanism is evidenced; rerun R240 operational composition tests.

**Acceptance:** original signed release commitment remains immutable; later status is separately authenticated; high-water is separate durable rollback evidence; proposed freshness/skew/window defaults are enforced and configurable only by later approved activation policy, not caller input; fail-closed behavior precedes loader/reservation side effects; privileged-host rollback and offline revocation limits are explicit.

**Stop if:** no trustworthy durable high-water mechanism or fresh independently authenticated status path is available; status issuer/config linkage cannot be proven; persistent state can silently reset; or an implementation would claim protection from a privileged administrator without evidence.

### W3 — Actual startup via qualified loader and supervisor

**Interfaces to reuse:** `load_receipt_first_pilot_runtime()`; existing signed `EG2CandidatePrecallBinding` and R223 technical identity checks; `PilotRunBudget`; `VerifiedPilotOperationalRelease`; `verify_operational_release_snapshot()`; `PilotAttemptRunner` and `consume_operational_reservation()`; existing shared profile/runtime/index lifecycle.

**Proposed exclusive paths:** `src/vip_fvs/pilot_runtime.py`; any narrow startup adapter only if existing loader composition cannot host the branch; `tests/vip_fvs/unit/test_pilot_runtime.py`; focused actual-mode lifecycle integration tests in a separately named R247 test module.

**TDD sequence / RED-GREEN:** with constructor spies, prove missing/test-only/stale/revoked/mismatched release, binding, runtime, command/config, source/workload, or ceilings refuses before model construction and reservation consumption as specified; prove valid proof executes the existing loader once, uses one shared budget, consumes exact one-shot reservation at the final approved boundary, and delegates only to existing shared retrieval/index components; prove interruption and partial failure persist evidence and do not refund reservation; implement the smallest `ACTUAL_PILOT` composition branch; rerun existing model-free and R223 synthetic safeguards unchanged.

**Acceptance:** exactly one authorized qualified runtime load; no alternate loader/encoder/index/ranker/supervisor; all exact release/source/runtime/workload/attempt bindings are revalidated; six signed ceilings enforced; all R223 synthetic identity/refusal behavior remains intact; no real execution occurs in tests.

**Stop if:** actual qualified-loader identity does not match the approved signed build; R223/R240 source identity changes unexpectedly; proof revalidation cannot be placed before construction/consumption; any ceiling cannot be enforced/observed; or shared lifecycle requires a new execution subsystem.

### W4 — Independent output verification and pilot-only admission

**Interfaces to reuse:** R240 canonical output projection/reconciliation and `execution_output_evidence_sha256`; `verify_actual_pilot_operational_authority()`; `publish_pilot_video_admission()`; sealed video revision reader (`read_pilot_video_revision()` / `authenticate_pilot_index()`); `PilotAttemptResult` and durable evidence namespace.

**Proposed exclusive paths:** new `src/vip_fvs/pilot_output_evidence.py`; `src/vip_fvs/pilot_authority.py` only as serialized interface integration after W1/W2; `src/vip_fvs/pilot_index.py` and `src/vip_fvs/pilot_retrieval.py` only for narrow pilot admission/read changes; new focused output-verifier unit tests and R240-compatible integration tests.

**TDD sequence / RED-GREEN:** fail if missing/extra/changed index artifacts, vectors, receipts, source-window coverage, attempt/release/reservation identity, resource/terminal evidence, or an execution-process-authored digest is treated as authority; fail if ordinary/production readers accept pilot-only output; prove the verifier independently reopens and hashes sealed output, recomputes existing canonical commitments, and binds its sealed output proof to exact release/workload/attempt; prove admission rejects absent, test-only, substituted or mismatched output proof; implement a separate sealed verifier-issued output proof and pilot-only admission gate without changing canonical digest domains.

**Acceptance:** output evidence is independently recomputed and reconciled, then separately attested; pre-run release cannot attest future output; pilot admission requires both verified authorization and output; normal/production admission remains unchanged and rejects pilot-only proof; R240 output commitments remain byte/domain compatible.

**Stop if:** verifier cannot inspect artifacts independently; required evidence is not durable/attributable; canonical output digest changes would be required without a separately approved contract; or pilot-only admission cannot be kept isolated from normal admission.

### W5 — Integrated model-free verification, preservation and review

**Interfaces to reuse:** complete W1–W4 APIs; current focused unit/integration tests; `scripts/verify-workspace.sh`; `scripts/audit-secrets.sh` or the repository's current required secret audit; protected R223 blobs and R240/R246 receipts.

**Proposed paths:** integration tests in one specifically assigned file; a concise R247 implementation receipt/evidence record only if included in the later writable grant; no edits to protected qualification code, R240/R246 records, global handoff, or canonical main unless separately granted.

**TDD/verification sequence:** establish failing integrated boundary tests first; verify test-only proof cannot reach actual startup/admission; verify missing trust/status/output fails closed with zero model loads and no accidental reservation refund; verify immutable source/workload and all six limits stay consistent across released commands and receipts; run targeted regressions, static/schema/contract checks, workspace verifier and secret audit on exact candidate bytes; compare protected R223 file digests before/after; request one independent feature review on frozen candidate SHA and disposition findings before any integration.

**Acceptance:** focused tests and applicable verifier checks pass at a recorded immutable candidate SHA; prior known baseline failures are classified, not relabeled; protected source digests unchanged; no actual model, media, trust activation, provider or admission action used for verification; reviewer disposition recorded separately; execution branch only becomes remote durable after later push authority and clean synchronization checks.

**Stop if:** protected blobs change, evidence indicates a real model/media/provider operation, a source/workload/trust boundary is unverifiable, any material test regression remains unexplained, review finds a security/authority defect, or a check cannot run and its absence would make a pass claim misleading.

## 6. Dependency and ownership schedule

```text
W1 trust root and proof classification
  └── W2 signed status and rollback state
       ├── W3 actual startup composition ─┐
       └── W4 output verification/admission ├── W5 integrated model-free verification/review
                                             ┘
```

W1 and W2 share `pilot_authority.py`, so their modifications are serialized under one declared writer owner. After their exact proof/status interfaces are frozen, W3 and W4 can proceed independently on disjoint exclusive paths; any shared admission or authority file is integrated serially by the main Controller. W5 consumes immutable candidate outputs and does not write implementation paths. No five-agent fan-out is implied; dispatch only when the active orchestration contract, supported isolated worktrees, verified model/reasoning configuration and genuine independent ownership permit it. Until then this plan is a plan, not a dispatch.

## 7. Prerequisite classification and smallest decision surface

### Engineering prerequisites

- Independently rooted configuration loading and non-test proof classification.
- Authenticated status freshness/revocation/anti-rollback without rewriting the initial release commitment.
- Actual-mode use of the already qualified loader and supervisor.
- Independent output reconciliation and sealed pilot-only admission.
- Exact tested runtime/build/configuration identity and workload-bound six-ceiling enforcement.

These are dormant software gaps and require a later exact implementation grant. They do not authorize activation.

### External/owner/independent-authority prerequisites

- **Rights and source decision:** exact Stage 2 source set, rights-holder evidence, permission/consent/provenance/lineage for the specific local model/index/retrieval operation, and allowed disclosure/retention/reviewers/output destination. R246 preparation and attestation do not substitute for third-party rights evidence.
- **Workload decision:** freeze ordered motion-relevant source-native windows, query text/normalization, query-to-source crosswalk and coverage/judgment protocol; confirm whether the eight prepared assets are candidates or excluded. Semantic relevance is currently `NOT_OBSERVED`.
- **Issuer governance:** identify independent issuer/approver and anchor owner; establish identity, authority, P-256 public-key provenance/fingerprint, private-key custody and revocation authority out of band; approve one exact trust-config digest and its trusted verifier delivery mechanism.
- **Host/status boundary:** select the operational host and independently demonstrate the deployed signature-helper identity plus protected state capability, or choose a fresh independently authenticated status path and explicitly accept its availability/freshness conditions. No such deployment/status service is currently observed.
- **Run grant:** after the above evidence and software implementation are reviewed, issue a separate exact one-run BUILD release with attempt, reservation, evidence namespace, command/config/build/workload identities, retention/disclosure and all six signed resource ceilings.
- **Activation decision:** independent approver/Architect must later confirm that source rights, verifier root, issuer/status, workload, host and output evidence controls meet policy before any operational trust activation. This plan grants none of these approvals.

The smallest later owner-decision package should be one source/workload rights schedule and one explicit acceptance of the bounded trust/status/host residual-risk statement. The independent issuer separately supplies its governance/custody evidence and exact config approval; the software implementation and candidate review do not impersonate that issuer. The one-run execution release remains a separate authorization boundary, not bundled into a standing technical approval.

## 8. Global stop conditions and protected boundaries

Stop the affected package and report evidence if any of these occurs: missing or conflicting authority; source-rights uncertainty; identity/digest mismatch; unavailable independent verifier root/status; replay/rollback/high-water inconsistency; model/runtime/processor mismatch; source-native PTS/timebase conflict; workload/query crosswalk ambiguity; unbounded resource or output behavior; unverifiable output; protected-source digest drift; or any need to broaden scope beyond one bounded pilot.

Until a subsequent Architect directive and all applicable explicit operational decisions: no model loading/inference, semantic indexing/retrieval, actual-media inspection, key generation, operational trust activation, provider call/download, actual-pilot admission, canonical-main integration, production activation, or Gate promotion. Source media stays immutable. Preserve restricted R246 private evidence through its existing 14-day deadline (2026-12-24 14:40:10 +03:00); do not delete or extend retention automatically.

## 9. Plan completion criteria and handoff

R247 planning is complete when this single document is reviewed against current source interfaces; `git diff --check` and narrow document consistency checks pass; branch/HEAD/tree and changed-path scope are reverified; and the document is reported to the Principal Architect for disposition. No source-code or test changes are in this checkpoint. The next authorized step is Architect review and, if accepted, an exact R248-style implementation grant naming writable paths, interface freezes, exclusive writers, sequence/parallel constraints and verification evidence.
