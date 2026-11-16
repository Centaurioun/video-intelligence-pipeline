# VIP Source Authority Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement an offline local source-authority lifecycle around the existing selection, inventory, manifest, multi-source index, and query paths, while keeping governed real-source access disabled unless revocation freshness passes its explicit feasibility gate.

**Architecture:** Keep grant parsing, canonicalization, scope checking, and revocation-policy validation in Python modules that have no source-filesystem dependency; Python delegates cryptographic signature verification to the native Security.framework adapter. Isolate signing and explicit trust enrollment in that helper. Connect authorized inventory and PROCESS grants through narrow adapters to existing Gate-0 and multi-source components; the manifest remains provenance, never permission.

**Tech Stack:** Python 3.11+ existing project conventions; standard-library canonical JSON/hash/path handling where sufficient; macOS Swift + Security.framework / LocalAuthentication for production P-256 signing and verification; existing pytest and repository verification scripts. Python standard library has no ECDSA P-256 verifier, so Python calls the native verification interface. No new crypto dependency, service, database, network dependency, software signing fallback, or product framework.

**Spec:** `docs/superpowers/specs/2026-11-15-vip-source-selection-manifest-authority-design.md`

## Global Constraints

- One accountable local Owner; offline operation on a supported Mac; no service or provider/cloud path.
- Secure Enclave NIST P-256 is the signing target; unsupported hosts fail closed without a software-key fallback.
- Owner trust enrollment is an explicit, exceptional ceremony and is not inferred from username, path, filename, digest, JSON, or Git identity.
- DISCOVER, PROCESS, CACHE_READ, and PROJECTION_READ are distinct exact-scoped permissions; a manifest or proposal grants none.
- One bounded signed grant may enumerate several exact occurrences; no wildcard roots or implicit directory members.
- Verify all permissions before source metadata or bytes; never mutate source media.
- All source fixtures and embeddings are synthetic. No key enrollment, protected/archive media, authentic model, provider/network, production output, or Gate promotion is part of this plan.
- Package 3 is a hard feasibility gate for governed real-source processing/query. A signed chain and Keychain high-water item are not presumed rollback-proof.
- Expiry uses current timezone-aware time and fails closed on invalid/backward state.

## Review Focus

- Noncanonical JSON, duplicate fields, invalid UTF-8, and domain-confused signatures: Package 1 rejects before any use.
- User presence cancellation, locked host, unsupported hardware, missing key, and key loss: Package 2 returns explicit refusal without fallback.
- Valid old revocation prefixes, backups, restored old Keychain state, and clock rollback: Package 3 refuses; unresolved rollback keeps governed access blocked.
- Symlink/root escape, path replacement, short/failed reads, and multi-member partial success: Package 4 refuses before publication and leaves source bytes unchanged.
- Manifest, model, generation, output, retry, and retention substitution: Package 5 requires fresh exact PROCESS scope before source read or index mutation.
- Expired/revoked/cache-only/projection-only query authority: Package 6 denies before opening index rows or exposing projections/previews.

---

## Package map and dependency gates

| Package | Output | Depends on | Activation rule |
|---|---|---|---|
| 1. Offline trust contracts and pure verification | Versioned canonical grant envelopes, verifier interface, pure synthetic tests | None | Can be implemented using test-only keys/fixtures; never label them Owner-enrolled. |
| 2. macOS signing capability | Isolated native enrollment/sign/verify adapter and capability tests | Package 1 envelope and interface freeze | Native development/testing on supported and unsupported hosts; no actual Owner enrollment in planning task. |
| 3. Revocation state and freshness | Ledger validator, protected-state adapter, attack matrix, signed-off freshness claim or blocker | Packages 1–2 | **Hard gate.** If rollback resistance cannot be demonstrated, real-source processing and governed query stay blocked. |
| 4. Authorized inventory and snapshot | Grant-before-I/O inventory adapter, no-follow capture, all-or-nothing manifest | Packages 1–2 for synthetic-only implementation; Package 3 for any governed real-source activation | Synthetic implementation may proceed while Package 3 is unresolved. No governed source activation until Package 3 passes. |
| 5. PROCESS-gated indexing | Exact attempt grant adapter over existing multi-source index engine | Packages 1, 2, 4; Package 3 for real activation | Preserve synthetic-only current CLI; no real-source activation if Package 3 is blocked. |
| 6. Governed persistent query | CACHE_READ/PROJECTION_READ checks around existing query path | Packages 1–3; existing query-multi | May test with synthetic state; **not activation-ready** until Package 3 passes. |

Package 1 freezes the byte/envelope and verifier interfaces. Package 2 supplies the production Secure Enclave signer and ECDSA verifier through those interfaces. Package 3 starts once both interfaces are fixed. Package 4 synthetic implementation may proceed after Packages 1–2 while Package 3 investigates freshness; Package 5 synthetic implementation may follow Package 4. Package 6 may implement and test governed checks against synthetic revocation state, but cannot enable real governed access unless Package 3 passes. None may route around the Package 3 activation gate. No execution begins under this planning task.

## Shared verification conventions

- RED means a focused generated-fixture test fails for the intended missing behavior, not for import/environment failure.
- GREEN means the focused test passes and adjacent ownership tests remain green.
- Candidate commands below run from the repository root in the implementation worktree; use its project environment. Never run a source command against an archive path.
- Relevant existing regression surfaces include `tests/gate0/integration/test_inventory_policy.py`, `tests/vip_fvs/unit/test_source_selection.py`, `tests/vip_fvs/integration/test_source_selection_cli.py`, `tests/vip_fvs/unit/test_source_adapter.py`, `tests/vip_fvs/integration/test_multi_source_indexing.py`, and `tests/vip_fvs/integration/test_multi_source_retrieval.py`.
- Final documentation/code review commands: `git diff --check`; the applicable focused `pytest` commands; `bash scripts/verify-workspace.sh --help` then the documented worktree mode; the repository's existing secret checks; and `trail check`. Do not claim a check ran if the local command or hosted check was unavailable.

## Package 1 — Offline trust contracts and pure verification

**Files:**

- Create `src/vip_fvs/source_authority/__init__.py`.
- Create `src/vip_fvs/source_authority/contracts.py` for canonical envelopes and exact scope types.
- Create `src/vip_fvs/source_authority/verify.py` for pure signature and policy validation interfaces.
- Create `tests/vip_fvs/unit/test_source_authority_contracts.py` and `tests/vip_fvs/unit/test_source_authority_verify.py`.
- Add only versioned schema files if repository schema conventions require persisted JSON validation; keep schema and Python field sets cross-checked.

**Interfaces:** `GrantEnvelope` carries schema version, domain/purpose, grant ID, issuer key fingerprint, issue/expiry times, exact occurrence/revision scope, operation/artifact scope, local-only boundary, retention, and signed payload bytes. `SignatureVerifier.verify(public_key, message, signature) -> bool` is injected; Package 1 implements the interface boundary and uses a deterministic fake verifier in pure unit tests. Package 2 supplies the production native ECDSA P-256 implementation via Security.framework; the fake is never accepted by a production adapter. `verify_grant(envelope, trust_store, now, expected_scope) -> VerifiedGrant` fails closed.

**Inputs/outputs:** Serialized canonical grant and an explicitly enrolled public-key record in tests → either immutable verified scope or a typed refusal. Test keys are ephemeral fixture material and are never stored as Owner enrollment.

**Prerequisites:** Design review fixes byte encoding, Unicode handling, duplicate-key rejection, timestamp format, domain prefixes, signature encoding, and exact field allowlist. Existing canonical JSON conventions in `src/gate0/canonical_json.py` are reused if they match the required contract.

**RED/GREEN:** Add tests for duplicate JSON keys, noncanonical bytes, unknown fields/version, wrong purpose, widened or reordered scope, expiry, invalid time, unknown/replaced key, altered payload/signature, and cross-domain replay. RED must fail on the verifier behavior. GREEN requires all malformed or mismatched envelopes to refuse before yielding `VerifiedGrant`; exact-scope fixtures pass only when the injected test verifier approves. Production ECDSA behavior is not considered proven until Package 2's Security.framework tests pass.

**Security invariants:** Signature authenticates exact bytes only; rights/custody truth remains Owner responsibility. Scope comparison is exact and ordered where the proposal/manifest contract requires order. No filesystem or network calls occur. No fixture key is described as enrolled.

**Host dependencies:** Portable Python for parsing/scope unit tests. No production cryptography is embedded in Package 1; its production verification dependency is the Package 2 macOS helper. Non-macOS unit tests inject deterministic test verification and cannot certify production signatures.

**Verification/completion:** `pytest -q tests/vip_fvs/unit/test_source_authority_contracts.py tests/vip_fvs/unit/test_source_authority_verify.py`; schema consistency test if schemas are added; `git diff --check`. Complete when exact byte/scope behavior is deterministic, verifier injection is explicit, errors are typed and fail closed, and module imports have no source-I/O dependency. End-to-end cryptographic verification remains Package 2's gate.

**Blockers/escalation:** If a stable canonical byte/signature contract cannot be agreed without changing canonical policy requirements, record the exact delta and return it for Owner/contract-owner decision; do not silently normalize.

## Package 2 — macOS signing capability

**Files:**

- Create `native/source-authority/Package.swift` and a minimal Swift executable under `native/source-authority/Sources/SourceAuthority/main.swift` (or use the repository's existing native packaging convention if one is found at implementation start).
- Create `src/vip_fvs/source_authority/macos.py` as a narrow process adapter to that executable.
- Create `tests/vip_fvs/unit/test_source_authority_macos_adapter.py` with a fake helper process; add native capability tests beside the Swift target.

**Interfaces:** Native helper operations are `capabilities`, `enroll`, `public-key`, `sign`, and `verify`. `sign(message_bytes, displayed_grant_summary, key_reference)` returns a signature or a typed refusal. `verify(public_key_bytes, message_bytes, signature_bytes)` returns `VALID` or `INVALID_SIGNATURE`; malformed key/signature encodings, unsupported algorithm, and native API errors return typed refusal codes and never a truthy result. Both operations consume the exact Package 1 domain-separated bytes. Enrollment returns public key/fingerprint and OS key reference; it is a separately invoked exceptional Owner action. Tests use an isolated test keychain or mock and never enroll the real Owner key.

**Inputs/outputs:** Canonical bytes + key reference + interactive context → P-256 signature; enrollment → public key/fingerprint and OS key reference. No grant is signed when presence is canceled or scope display cannot be confirmed.

**Prerequisites:** Package 1 contract; macOS with Security.framework; supported Secure Enclave host (Apple developer guidance specifies Apple silicon M1+ or Touch Bar/Touch ID Macs); explicit app signing/entitlement decision if required by chosen Keychain access pattern.

**RED/GREEN:** RED adapter tests for missing executable, malformed response, nonzero exit, cancellation, locked keychain, unsupported host, absent key, and invalid key type. Native RED/GREEN capability tests verify P-256 key generation in Secure Enclave, public-key export/fingerprint stability, `sign` and `verify` over exact Package 1 bytes, modified-byte rejection, malformed signature/key refusal, and explicit status errors. Do not infer “fresh prompt per call”; verify observed user-presence behavior under the selected access-control configuration.

**Security invariants:** Private key never leaves Secure Enclave; no software-key fallback; no ambient automatic enrollment; no signing of undisplayed or changed scope; helper and Python verifier agree on exact bytes/domain.

**Host dependencies:** macOS, Swift toolchain, Security.framework and LocalAuthentication; supported host for hardware tests. Unsupported CI hosts run adapter refusal tests only and report native capability `NOT_OBSERVED`, not PASS.

**Verification/completion:** `swift test` in the native package on a supported host; `pytest -q tests/vip_fvs/unit/test_source_authority_macos_adapter.py`; record OS/hardware/API outcome. Complete when supported-host tests prove signing and refusal paths and unsupported-host tests prove fail-closed behavior. No actual Owner trust key enrollment is included.

**Blockers/escalation:** If the deployment Mac is outside Apple's supported Secure Enclave signing set, if the Keychain configuration cannot bind the key to the intended user-presence policy, or if enrollment/fingerprint confirmation is ambiguous, stop and keep real-source operation disabled; no software-key substitute.

## Package 3 — Revocation state and freshness (hard feasibility gate)

**Files:**

- Create `src/vip_fvs/source_authority/revocation.py` for signed event-chain and head validation.
- Create `src/vip_fvs/source_authority/protected_state.py` for an interface to the proposed protected reference/high-water state (implementation only after its rollback assumptions are proven).
- Create `tests/vip_fvs/unit/test_source_authority_revocation.py` and a macOS attack harness under `tests/vip_fvs/integration/test_source_authority_revocation_macos.py`.
- Update the source-authority spec/plan with observed results; do not modify canonical policy contracts without Owner decision.

**Interfaces:** `validate_revocation_state(events, pinned_head, now) -> CurrentRevocationState | Refusal` verifies signer, monotone sequence, previous-event digest, grant/key revocations, expiry, and exact state head. A separate `FreshnessAnchor.read() -> (sequence, head)` must identify its protection and restoration limits explicitly; missing or stale reads refuse.

**Inputs/outputs:** Synthetic signed ledgers plus simulated/real protected-state snapshots → validated current state or refusal and a bounded evidence report.

**Prerequisites:** Packages 1–2; threat model enumerating independent file replacement, truncation, old valid prefix replay, local backup restore, older Keychain restore, key rotation/loss, locked device, and clock rollback.

**RED/GREEN:** Unit RED/GREEN for malformed links, gaps, reordered events, old valid prefix, mismatched sequence/head, revoked grant/key, expiry, missing anchor and invalid time. Host attack tests attempt each listed restore/replacement and verify detection before artifact access. Include a control showing a signed chain alone accepts an older valid prefix, so the verifier cannot claim the chain itself is anti-rollback.

**Security invariants:** Current signature validity is not freshness. A prior signed state must never be accepted just because its signatures verify. Do not claim the Keychain HWM is monotonic unless platform evidence or adversarial host tests establish the guarantee across the stated restoration model.

**Host dependencies:** Supported target Mac, Keychain/Secure Enclave configuration, documented backup/restore behaviors, and a non-destructive isolated test keychain. No production Owner key or protected media.

**Verification/completion:** Focused pytest suite plus the named macOS attack harness; preserve exact OS version, hardware, restore method, and result. Package passes only if each relevant rollback scenario is detected and the anchor's recovery/loss behavior is specified. A platform document that does not promise anti-rollback is not a pass.

**Blockers/escalation:** If old state can be restored without detection, or public platform guarantees remain absent and the threat model includes that restoration, mark `BLOCKED_FEASIBILITY`; stop governed real-source processing/query activation and return the required stronger trust anchor to the Owner. Do not silently relax the requirement.

## Package 4 — Authorized inventory and snapshot handling

**Files:**

- Create `src/vip_fvs/source_authority/inventory.py` as the grant-aware adapter.
- Create `src/vip_fvs/source_authority/snapshot.py` for descriptor-relative no-follow bounded snapshot capture.
- Modify `src/vip_fvs/source_adapter.py` only to accept verified snapshot/binding inputs through a narrow existing-compatible seam; retain current synthetic fixture behavior.
- Create `tests/vip_fvs/unit/test_source_authority_inventory.py` and `tests/vip_fvs/integration/test_source_authority_snapshot.py`.

**Interfaces:** `authorize_inventory(proposal, discover_grant, verifier, now) -> AuthorizedSelection`; `capture_snapshot(authorized_member, limits) -> SnapshotRecord`; `inventory_authorized_batch(selection, snapshot_store, output_root) -> CanonicalMultiSourceManifest`. All batch grants validate before any candidate stat/open. Root and relative locator bind literally; secure traversal begins only after authorization.

**Inputs/outputs:** #279 proposal plus verified exact-list DISCOVER grant and synthetic files → private snapshots and complete canonical manifest with occurrence/revision, observed digest, snapshot digest, custody reference, grant lineage and attempt provenance.

**Prerequisites:** Packages 1–2. Package 3 may remain in feasibility testing concurrently; all Package 4 implementation and verification here uses synthetic generated files only. Package 3 must pass before any later governed real-source activation, and separate execution authority is still required.

**RED/GREEN:** Guard `stat`, `open`, `read`, probe, and output publication. Missing, invalid, expired, revoked, wrong-scope, unknown-key or one-denied-member grant must touch no source. Test symlink/root escapes, duplicate locators, concurrent path replacement, inode/metadata change, oversized/short-read input, snapshot byte equivalence, and all-or-nothing publication. Verify source pre/post digest unchanged and no partial artifacts after failure.

**Security invariants:** No `resolve()` or path-only containment as the authorization check; use descriptor-relative no-follow traversal. Probe and later process the captured snapshot, not a mutable source path. Never invent custody, collapse equal-content occurrences, print full private locators, or publish partial manifests.

**Host dependencies:** macOS/POSIX file-descriptor APIs and filesystem behavior; synthetic temporary files only. If identity/snapshot guarantees are not available on a supported filesystem, refuse that host/path.

**Verification/completion:** `pytest -q tests/vip_fvs/unit/test_source_authority_inventory.py tests/vip_fvs/integration/test_source_authority_snapshot.py tests/vip_fvs/unit/test_source_selection.py tests/vip_fvs/integration/test_source_selection_cli.py tests/vip_fvs/unit/test_source_adapter.py`; complete when refusal-before-I/O and whole-batch publication are proved.

**Blockers/escalation:** Any unproven source/snapshot equivalence, symlink race, unknown custody, or scope expansion means no manifest publication and a recorded blocker. Package 3 failure prohibits governed real activation even if synthetic tests pass.

## Package 5 — PROCESS-gated indexing

**Files:**

- Create `src/vip_fvs/source_authority/processing.py` for exact one-attempt PROCESS grant validation.
- Modify `src/vip_fvs/multi_source_index.py` only at the existing explicit source-use callback/adapter boundary; do not weaken `index-multi` synthetic-only admission.
- Create `tests/vip_fvs/unit/test_source_authority_processing.py` and `tests/vip_fvs/integration/test_source_authority_processing.py`.

**Interfaces:** `verify_process_grant(grant, manifest_digest, occurrence_revisions, attempt_id, generation_id, model_identity, processor_identity, semantic_space_id, outputs, retention, now) -> VerifiedProcessGrant`. An adapter supplies only verified snapshot paths to the existing multi-source engine and binds exact attempt provenance.

**Inputs/outputs:** Canonical manifest, captured snapshot records, exact signed PROCESS grant and existing model/processor/space configuration → indexed generation and receipt bound to grant, manifest, attempt, source revisions and artifact inventory. Retry or changed scope requires a new signed grant.

**Prerequisites:** Packages 1, 2, 4; Package 3 passed before any governed real-source activation. Existing model/inference path remains synthetic/fake-embedding in implementation tests.

**RED/GREEN:** Tests prove DISCOVER-only, missing/expired/revoked/wrong-purpose, manifest/revision/model/processor/space/output/retention mismatch and replayed attempt refuse before snapshot read, decoder/embedder call or generation mutation. GREEN with generated snapshots and fake embeddings verifies deterministic multi-source indexing, exact receipt provenance, and no source-path reopen.

**Security invariants:** One grant authorizes one attempt; no DISCOVER-to-PROCESS escalation; same bytes at distinct occurrences remain separate; bind exact revision, manifest digest, attempt, model/processor/semantic-space, output and retention; current synthetic CLI behavior remains synthetic-only.

**Host dependencies:** Python engine and fake embeddings for tests. Authentic model weights, inference, archive sources and network are excluded.

**Verification/completion:** `pytest -q tests/vip_fvs/unit/test_source_authority_processing.py tests/vip_fvs/integration/test_source_authority_processing.py tests/vip_fvs/integration/test_multi_source_indexing.py tests/vip_fvs/integration/test_multi_source_cli.py`; complete when denial-before-read/mutation and synthetic GREEN behavior both pass.

**Blockers/escalation:** Any engine path that reopens a mutable source locator, scope omission, or attempt replay blocks integration. Package 3 failure bars real-source activation; synthetic implementation evidence cannot override that state.

## Package 6 — Governed persistent query

**Files:**

- Create `src/vip_fvs/source_authority/query.py` for exact query-session and read-purpose validation.
- Modify `src/vip_fvs/multi_source_retrieval.py` at the query boundary and the narrow persistence/projection/preview access points it calls.
- Create `tests/vip_fvs/unit/test_source_authority_query.py` and `tests/vip_fvs/integration/test_source_authority_query.py`.

**Interfaces:** `verify_query_session(session, generation_digest, manifest_revisions, now, current_revocation_state) -> VerifiedQuerySession`; before row access require `CACHE_READ` on exact generation and revisions; before attribution/result/preview materialization require `PROJECTION_READ`. Revalidate expiry and revocation freshness before each governed access and before result release. Keep `query-multi` source-free for existing synthetic generations.

**Inputs/outputs:** Existing-generation query, signed bounded session containing both read permissions and exact generation/revision set → ranked POINT candidates with existing PTS/timebase and preview references, or refusal before any governed persisted artifact is opened.

**Prerequisites:** Packages 1–3 and the current `query-multi` contract. Package 3 must pass before any governed activation. The session lifetime is a bounded configurable policy parameter; initial synthetic UX evaluation may use 15 minutes as one candidate, not a settled standard. Recheck canonical/approved policy constraints before changing their values.

**RED/GREEN:** Instrument SQLite/vector row access, result joins/serialization and preview reads. Missing/expired/revoked/stale/rolled-back session, CACHE_READ-only, PROJECTION_READ-only, wrong generation/revision, and invalid time all deny before their corresponding read. Fresh-process valid synthetic session returns deterministic existing results without media stat/open/probe/decode/embed. Test multiple queries within a session and expiry/revocation between queries.

**Security invariants:** Both read purposes are enforced at their access boundaries; manifest is not permission; any denied collection member denies the whole governed query; query never decodes source media or creates previews; source-free fresh-process query remains supported.

**Host dependencies:** Existing local persistence/query engine and synthetic fixtures. No source archive, inference model, remote service, or provider.

**Verification/completion:** `pytest -q tests/vip_fvs/unit/test_source_authority_query.py tests/vip_fvs/integration/test_source_authority_query.py tests/vip_fvs/integration/test_multi_source_retrieval.py`; complete implementation only when access probes prove checks precede every governed index/projection/preview read. Activation-ready status is separate and requires Package 3 feasibility pass plus separately authorized execution.

**Blockers/escalation:** Package 3 `BLOCKED_FEASIBILITY` means governed real-source query stays disabled, regardless of synthetic package tests. Any canonical contract change to permission semantics or session limits returns for Owner decision.

## Refinement cycles recorded

1. **Reconciliation:** Earlier pre-I/O and no-I/O selection gaps are closed by #278–#280; update statuses and retain historical baseline claims.
2. **Trust feasibility:** Apple's P-256 signing/verification and access-control APIs fit an isolated native boundary on qualifying Macs; prompt freshness and target-host behavior remain untested.
3. **Revocation:** A signed chain admits old valid prefixes; Keychain HWM rollback resistance is not guaranteed by the evidence reviewed; governed activation is blocked pending proof.
4. **Source safety:** Policy-before-I/O is fixed; proposal is source-I/O-free; authenticated batch verification, no-follow snapshots and stable descriptor identity remain unimplemented.
5. **Usability:** One bounded collection grant, one exact PROCESS attempt, and one bounded query session avoid per-file prompts; 15 minutes is an unmeasured candidate cap pending synthetic UX measurement and contract check.
6. **Executable readiness:** Six packages have clear file/interface/test boundaries; synthetic RED/GREEN evidence is planned; Package 3 gates governed activation and review/verification gates are explicit.

## Final acceptance and stop conditions

- No product code, signing key, real/protected source, model, provider, or production artifact is touched during planning.
- #278, #279, and #280 behavior is reflected as implemented/tested at the reconciled base; historical statements remain dated and are not rewritten.
- Every grant has exact canonical bytes, domain separation, issuer verification, scope, expiry, revocation and refusal behavior before use.
- Unsupported hosts and failed authentication fail closed; no key fallback exists.
- Package 3 either proves rollback detection under the declared restoration threat model or records `BLOCKED_FEASIBILITY`; in the latter case, governed real-source activation is not ready and no local-only workaround is substituted.
- Every package passes focused generated-fixture tests and repository checks before separate implementation acceptance; this plan itself creates no execution authorization.
