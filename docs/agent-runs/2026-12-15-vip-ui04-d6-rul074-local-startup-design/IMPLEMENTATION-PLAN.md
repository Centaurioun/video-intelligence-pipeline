# RUL076 / RUL074 — Ordinary Bridge Media Startup Adapter Plan

**Plan status:** PROPOSED_FOR_ADJUDICATION / IMPLEMENTATION_NOT_RELEASED
**Run/lane:** VIP-UI04-D6-20261215 / RUL074-LOCAL-STARTUP-DESIGN / RUL-076-LANE-B
**Source baseline:** bf2f1a3704f61479e7d59e51677459801e298efb (tree 03974771fece5c37477c3abb7edab8dcd288abc0)
**Design dependency:** 0382de094865323c121387c6960c62678f6540fb, docs/agent-runs/2026-12-15-vip-ui04-d6-rul074-local-startup-design/DESIGN.md (blob 56399c7727eed720d09d3d86c7a67ebd7afe869c)
**Authority boundary:** This plan authorizes no implementation, test/build execution, grant issuance, media access, production operation, or qualification.

## Goal

When independently trusted, media-specific local permission is available, ordinary Bridge startup should construct the existing MediaPresentationService from the paired media configuration and inject it into BridgeServer. Without that permission, existing non-media startup remains usable and media operations stay unavailable. The config and expected digest are integrity inputs; neither grants permission.

This is a bounded plan for an adapter over existing authority mechanisms. It does not create an issuer, broaden an issuer's rights, repurpose an existing grant, or qualify real media. A single trusted-origin decision below is a hard dependency. Until resolved and implementation is separately released, production media startup stays fail-closed; the existing synthetic path remains test-only.

## Pinned inputs and observed facts

- D5/D6 plan at b2288d3190894082438e85f2d9122828a0ad1894, docs/product-research/vip-ui-04/. D6 §2 defines paired --media-presentation-config and --expected-media-presentation-config-sha256 inputs, disabled behavior when absent, and T1/T2/T5/T8/T9 boundaries. D6 §3 allocates T5 the Bridge startup seam and T8 the typed collection store. The config is not authority by self-hash. Only an exact, current acknowledged result may authorize WINDOW lookup/save.
- UI04-D6-T2-AUTHORITY-001.json at bf2f1a3704f61479e7d59e51677459801e298efb states that authority binds nine properties: (1) trusted issuer; (2) exact media purpose; (3) admitted member/startup/completion/terminal context; (4) independently pinned workload and PTS/timebase evidence; (5) occurrence/revision/source digest/stream/window scope; (6) separate no-follow prepared and derivative-cache roots with device/inode identities; (7) expiry/retention/invalidation; (8) allowed derivative profiles and byte/dimension/resource ceilings; and (9) explicit SYNTHETIC_FIXTURE versus REAL domain. It marks real authority NOT_ESTABLISHED and prohibits creating a production issuer only to pass qualification.
- RUL-058-T8-INTEGRATION-CLOSEOUT.json at the same base records T8 integrated and closed. The cumulative accepted store/test paths are src/vip_fvs/collections.py and tests/vip_fvs/unit/test_media_window_collections.py; focused and legacy tests were reported 20 passed. The closeout keeps production retention authority NOT_ESTABLISHED, authorizes no further T8 remediation, holds T9/T10, and prohibits canonical-main mutation.
- Accepted startup design commit 0382de094865323c121387c6960c62678f6540fb records test-only synthetic issuance, separate permission/integrity/capability gates, explicit roots, independent read/write authority, and at-use validation.
- Source inspected at the lane base: src/vip_fvs/source_authority/contracts.py, local_v2_authority.py, source_authority/verification_policy.py, source_authority/verify.py, source_authority/signature_check.py, media_presentation.py, media_derivatives.py, ordinary_v2_build.py, bridge.py, desktop_workspace.py, and collections.py.

### Existing trusted local grants and exact applicability

The existing source-authority system has purpose-bound signed envelopes, exact typed scopes, issuer reference/fingerprint, validity interval, local-only boundary, operation and artifact lists, and an injected TrustStore. verify_grant checks the exact expected purpose/scope, expiry and signature. local_v2_authority loads pinned trust configuration and status using its native verification path; the V2 source-rights consumer also checks trust-status freshness, expiry and listed revocation.

None of the existing grant purposes authorizes prepared-media presentation:

- CACHE_READ binds generation ID/digest and revision scope only.
- PROJECTION_READ adds projection scope, but still lacks prepared workload/execution context, media purpose, roots, derivatives, and media retention.
- ORDINARY_V2_SOURCE_RIGHTS supports only READ_FOR_INDEX and LOCAL_VIDEO_SEARCH. It does not authorize prepared-frame reads, derivative-cache reads, or derivative publication.
- LOCAL_V2_SERVING is model/runtime/session/query bound, not media-root or media-operation bound.
- The D6 media authority is currently test-only: _issue_synthetic_fixture_authority_for_test accepts a sealed synthetic workload, and _validate_authority requires SYNTHETIC_FIXTURE. Ordinary bridge.main calls _build_server(args) without media_presentation_authority; the paired config loader refuses missing authority. That is the current correct fail-closed state.
- A valid signature mechanism is not by itself an authorized media issuer. A user-owned trust file, a self-hash, source digest, attestation_trust synthetic approval, or a key chosen by the same untrusted config is not permission to issue media authority.

Do not reinterpret or reuse those grants. The remaining decision is whether a named already trusted issuer and status policy may issue a new exact media-presentation grant with the nine T2 bindings and separate read/write operations. If none is approved, leave REAL media presentation blocked; designing a new issuer or trust architecture is outside this plan.

## Minimal adapter after that decision

Reuse the existing paired Bridge arguments, T2 sealed VerifiedMediaPresentationAuthority, load_media_presentation integrity validator, _load_media_presentation_startup, source-authority verifier, and BridgeServer service injection. Add an adapter that converts an approved, independently verified media grant and current trusted status snapshot into a T2 authority in the consuming Bridge process. Do not add a daemon, custom IPC, second trust database, or general authorization framework.

A REAL authority may only be created from the approved media grant path. Keep the synthetic fixture issuer and registry separate, inaccessible to ordinary CLI startup, and unable to mint REAL authority. The media grant supplements, but cannot replace, T2's workload, PTS, execution context, roots, expiry/retention, source scope, profile and resource checks.

### Permission and capability split

- Read permission covers only authorized source/window manifest and summary, bounded prepared-sample reads, and derivative reads. Recheck purpose/expiry, scope, roots, parent commitment, profile, digest, MIME, dimensions and size at use.
- Write permission covers only derivative publication into the separately authorized app-owned cache, within the approved profile/resource limits. It never writes source media and does not imply collection write permission.
- Collection read and mutation remain separate local application capabilities. Collection write does not authorize media/source reads; media read/write does not authorize collection mutation. T8 persistence does not create media rights.
- The app must also implement the requested operation. A grant cannot add an unsupported handler or runtime capability.

Absent authority leaves the pre-existing non-media Bridge behavior unchanged. If the media config pair is incomplete, or is explicitly configured but has no valid grant, refuse the media startup path; never downgrade partially validated authority into a capability.

## Future exact source/test scope

These are proposed future paths only; none are leased by this plan.

| Purpose | Exact paths | Ownership and limit |
|---|---|---|
| Add one exact media purpose/scope to the signed grant contract only if Gate A approves | src/vip_fvs/source_authority/contracts.py; tests/vip_fvs/unit/test_source_authority_contracts.py (confirm actual test filename at activation) | Serialized source-authority owner; existing purpose scopes stay unchanged. |
| Adapt verified grant/status into T2 sealed authority and preserve synthetic separation | src/vip_fvs/media_presentation.py; new tests/vip_fvs/unit/test_media_presentation_startup_authority.py | T2 owner; all nine bindings; no ordinary_v2_build.py edits absent separate evidence/lease. |
| Bind the verified authority on ordinary CLI startup and inject the existing service | src/vip_fvs/bridge.py; new tests/vip_fvs/integration/test_bridge_media_presentation_startup.py | One Bridge writer only. Non-media startup compatibility required. |
| Compose exact hit verification with T8 persistence | src/vip_fvs/bridge.py, src/vip_fvs/desktop_workspace.py; tests/vip_fvs/integration/test_bridge_media_presentation.py under the same serialized owner | Bridge supplies a verifier to DesktopWorkspace and its existing CollectionStore constructor seam. Do not alter accepted T8 schema/store paths. |
| If later proven necessary for a desktop-owned process launch | Exact Swift Bridge launch settings and tests to be named after source inspection and explicit path lease | Out of this CLI-only plan; no implicit Swift or shared-path scope. |

If the trusted grant requires changes to local_v2_authority.py, a trust-status contract, Swift launch paths, or the T8 store, stop and request a path/interface delta before writing.

## Bounded task order

**Gate A — issuer decision, no source writes.** The Architect names the authorized existing issuer, trusted config/status path, exact new media purpose/scope, grant artifact and retention identifiers, operation set, and how freshness/revocation is checked. Confirm the issuer has authority for these rights; signature validity alone is insufficient. If any element is unestablished, stop with REAL_MEDIA_STARTUP_BLOCKED. No worker can resolve this.

**T1 — grant contract and tests, serialized after Gate A.** Add only the approved purpose/scope and expected-scope verification. Bind issuer/fingerprint, exact operation tuple, artifact types, retention, source/root/member/execution identity and expiry. Reject purpose/scope/issuer mismatches and permission expansion. Synthetic test keys may test signature mechanics only and must never be accepted as production credentials.

**T2 — authority adapter, after T1.** Load already approved trust config and current status through existing bounded/no-follow/pinned local verifier; read grant/config through bounded no-follow reads; verify exact expected scope, signature, current time and status; then issue sealed media authority only after validating all nine bindings. Preserve separate prepared/cache root identities, exact source occurrence/revision/digest/stream/window, workload SHA and PTS/timebase SHA, startup/completion/terminal commitments, retention/expiry, profile/resource limits and explicit evidence domain. Do not load model weights, construct inference runtime, access original source media, or decode media at Bridge startup. Revalidate expiry, operation, roots and artifact evidence at each use. Do not claim revocation checks without a real current-status source that is rechecked.

**T3 — ordinary Bridge binding, after T2.** bridge.main supplies only the verified media authority to _build_server; existing paired config parsing/loading constructs MediaPresentationService; inject through BridgeServer(media_presentation_service=...). With both media options absent, preserve old non-media startup. Incomplete pairs or explicitly configured invalid authority fail closed. Startup reads no source media and does not trigger preparation, model load, inference, or extraction. Preserve offline flags, existing handlers and the 65,536-byte line bound.

**T4 — accepted hit and T8 composition, after T3.** For WINDOW media lookup or saving, require the exact HitKey to resolve in MediaAcceptedHitRegistry's acknowledged complete snapshot for this Bridge startup. Staged-only, malformed, denied, failed, late, too-large, stale, or client-fabricated hits are refused. For collection add, pass a verifier from BridgeServer through DesktopWorkspace into the existing CollectionStore.window_reference_verifier seam. MediaAcceptedHitRegistry currently exposes only a boolean resolve_hit result; add a narrow resolver for the exact acknowledged hit provenance (query, HitKey and original rank/score/evidence class), then verify those candidate fields before producing VerifiedWindowReference. Do not expose a mutable registry record or trust request copies. Persist only the T8 reference fields. Never persist a grant, capability, session key, path, readable token, or ability to replay a live query.

T8's stored reference is not a source grant. Listing/reopening it may display historical query and identity metadata, but grants no media read and triggers no query. If a later, separately released consumer supports RETAINED_WINDOW, resolve selection_id through the trusted store, derive the saved HitKey server-side, require current independent media-read authority for the same source/window, recheck T2 expiry/retention and artifact identity, then request one bounded presentation. Do not mutate the saved identity, resurrect expired derivatives, or delete source bytes. This plan does not add the retained-window media consumer; keep it unavailable until its exact contract is separately released.

**T5 — synthetic regression evidence, after T1–T4.** Generated fixtures only. Prove valid synthetic authority works only in its test process; ordinary CLI cannot consume a synthetic grant as REAL. Prove each of nine bindings individually: exact match passes and a change to each refuses. Prove missing/partial/bad/untrusted/expired/out-of-scope authority advertises no media capability and causes no protected read. Prove old non-media startup behavior. Prove exact acknowledged hit is required for WINDOW lookup/save; stored refs do not grant reads or trigger search. No real grant, media, archive, model/provider, network, destructive operation, or production qualification.

## Future behavior tests and commands

Required positive synthetic behavior:
- No media flags preserves prior operation set and non-media startup behavior.
- Full valid synthetic test proof enables only supported test-domain media operations in its fixture process; ordinary CLI cannot treat it as REAL authority.
- Each of the nine RUL-010 bindings is checked independently.
- Read-only cannot publish; publish permission cannot write source; neither implies collection mutation.
- Expired authority, changed root identity, wrong occurrence/revision/stream/window, altered parent/artifact digest, disallowed profile, wrong MIME/dimensions/length return no image bytes.
- Only the exact acknowledged hit in the active startup can fetch or be saved as a WINDOW reference.
- T8 round-trip preserves exact HitKey/query/evidence fields and stores no authority material. Listing saved refs causes no query or source access; expired retention remains historical/unavailable and does not delete source media.

Required negative ordinary-startup behavior:
- Missing config pair, incomplete pair, malformed/oversized/symlink config or grant, self-hash without trusted signature, unknown or mismatched issuer, unapproved purpose, CACHE_READ/PROJECTION_READ/source-rights supplied as media permission, stale/unavailable status, expired/revoked grant, TEST_ONLY authority presented as REAL, or any missing T2 binding: fail closed before media capability advertisement or protected reads.
- Valid permission cannot enable an unsupported application capability.
- Invalid explicit media configuration follows D6's refusal contract; absence of media config preserves non-media compatibility.

For a later implementation release, use the verified active-worktree interpreter and D6 model-free/offline environment. Do not run this in the plan lane:

    PYTHONPATH=src:experiments python -m pytest --import-mode=importlib -q \
      tests/vip_fvs/unit/test_source_authority_contracts.py \
      tests/vip_fvs/unit/test_media_presentation.py \
      tests/vip_fvs/unit/test_media_derivatives.py \
      tests/vip_fvs/unit/test_media_presentation_startup_authority.py \
      tests/vip_fvs/integration/test_bridge_media_presentation.py \
      tests/vip_fvs/integration/test_bridge_media_presentation_startup.py \
      tests/vip_fvs/unit/test_media_window_collections.py

Confirm the current source-authority test filename at activation and use the pinned project interpreter if bare python is not the verified environment. Add existing Bridge discovery/non-media startup tests as regression controls. Run then-current scoped workspace verification, secret audit and git diff --check if required by repository publication protocol. No Swift build is indicated for this CLI-only adapter; any Swift launch extension requires new exact paths and a lease.

## Stop conditions and only remaining decision

Stop without repair if no issuer is authorized for the exact media purpose; trust/status cannot be verified; one of the nine T2 bindings cannot be established; implementation requires weakening T2 validation, promoting the synthetic issuer, treating config self-hash as permission, touching source media, introducing provider/network authority, editing Bridge concurrently, or changing T8 contract/store outside the lease. Record NOT_ESTABLISHED.

**Single unresolved Architect decision:** identify and authorize a trusted origin for an exact media-specific read/write grant within the existing source-authority model, or explicitly keep REAL media presentation blocked. Current contracts do not permit reusing CACHE_READ, PROJECTION_READ, LOCAL_V2_SERVING, or ORDINARY_V2_SOURCE_RIGHTS for presentation. Even after that decision, implementation requires a separate release and exclusive path lease. This plan is not authorization.
