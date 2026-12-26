# COMP-I01 — Personal-library discovery authority bridge

## Status

Packet preparation is complete; disposition is BLOCKED_BEFORE_IMPLEMENTATION_RELEASE pending the authority-owner/context decision below. No source edits, branch changes, test runs, app/MCP launch, media access, model/provider activity, or integration were performed for this packet.

## Run identity and exact bases

- Campaign/controller: `VIP-AUTONOMOUS-PRODUCT-COMPLETION-01` / `VIP-COMP-ORCH-01`.
- Architecture authority: `VIP-COMPLETION-RUL-008`, `COMP-L02-S1 APPROVED_WITH_LIMITATIONS`.
- Canonical target: main `3eed6239a395006409554325b6b256a6f59b1c26`, tree `4e1492ef1d7ee44b048013723706008e4e7f6776`.
- Product-bearing source: RC03 `24a2211ccfd5e75fc782b35914f704fd3ca90d47`, tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c`.
- Proposed implementation base: RC03, because the personal-library inventory/generation/management call path to be changed exists there and is absent from main. The later integration destination remains main. This is a candidate base proposal only; before a write lane, establish an isolated clean worktree at the approved base and verify ownership, exact tree, and exclusive paths.
- Proposed branch: `codex/comp-i01-personal-source-authority-bridge` (provisional, not created).

## Demonstrated deficit

At exact RC03, `InventoryRoot` in `personal_library_inventory.py` is an explicit selected-root capability. `scan_inventory()` walks the root, hashes stable regular files, and creates library-scoped `occurrence_id`, `source_revision_id`, and SHA-256 values. The personal modules in this path do not import or consume `source_authority` `DiscoverMember`, `DiscoverScope`, `GrantEnvelope`, or a verified grant. `personal_library_generation.py` validates the inventory snapshot and its digest; `personal_library_publication.py` binds the snapshot and sealed video-generation identity; `personal_delivery.py` rechecks occurrence/revision and has a separate source-playback authorization path.

At exact main, `source_authority/contracts.py` defines typed exact-scope `DiscoverMember` (`occurrence_id`, `root`, `relative_locator`, `custody_ref`) and `DiscoverScope` (`proposal_digest`, ordered members), with purpose-bound discovery operations. `source_adapter.py`/`SourceBinding` are a separate Gate-0 inventory/policy adapter. `source_authority.verify.verify_grant()` checks envelope, expected scope, expiry, issuer anchor, and signature; its `VerifiedGrant` defaults `authority_status` to `UNAUTHENTICATED_TEST_OR_INJECTED_VERIFIER` and `revocation_checked` to `False`. No revocation check was observed in the inspected verifier path. Main can express the member scope, but a production/live/revocation-aware caller context is not established. Exact occurrence/root/custody mapping and trust lifecycle remain unresolved; no ID-format incompatibility is asserted.

This is an observed integration seam, not an observed unauthorized runtime operation. Personal-library discovery currently proceeds under its explicit selected-root capability. Before changing that flow, the campaign must decide whether that capability is complete authority for the personal-library operating scope, or whether the main DISCOVER grant is required there. The proposed bridge cannot mint an allow decision or reinterpret an unverified grant.

## Scope: proposed exact edit set

1. **Potential add** `src/vip_fvs/personal_library_authority.py` on the isolated RC03 implementation base, only if the Architect confirms canonical DISCOVER grants govern this operating scope and names an existing live/revocation-aware caller context. It may bind/forward a verified decision to an `InventoryRoot` and candidate member list; it may not sign grants or own the allow/deny decision.
2. **Potentially modify** `src/vip_fvs/personal_library_inventory.py`: after the caller contract is settled, require the admitted scope before content hashing; refuse missing authority, extra/missing/duplicate members, changed root/member identity, or stale proposal digest before opening source bytes. Expiry, signature, and revocation enforcement must stay with the identified authority decision owner. Preserve current no-follow/stable-file checks, IDs, and snapshot format. A two-phase path enumeration may be necessary so the complete proposal can be checked before hashing; do not weaken source race checks.
3. **Potentially modify** `src/vip_fvs/personal_delivery.py` only if an already-owned context can be supplied. Current source has no such parameter/path. No new authority provider, keychain behavior, verifier or revocation service is included.
4. **Potentially add** `tests/vip_fvs/unit/test_personal_library_authority.py` with generated temporary-root byte fixtures and an injected, already verified authority context; update only directly affected existing inventory/management selectors if a release is granted.

No edits to shared `source_authority` schemas/contracts, playback policy, MCP wire schemas, GUI, generation publication format, or main are proposed. If exact mapping requires changing any of those, stop and return a revised packet rather than expanding this scope.

## Contract mapping

| Dimension | Current source finding | Packet treatment |
|---|---|---|
| Authority owner | Main has typed exact-scope grant structures and a verifier for envelope/scope/expiry/issuer/signature; the inspected result explicitly says revocation unchecked. RC03 personal inventory uses an explicitly selected root capability without a grant reference. | Decision owner/context is unresolved for this cross-scope use. The adapter cannot mint or supersede authority. No release until the Architect identifies the existing live/revocation-aware context or confirms separate root-capability authority. |
| Occurrence identity | RC03 uses library-namespaced stable path occurrence IDs; main grant carries an opaque occurrence ID. | Carry the exact existing ID; no normalization or regeneration. Mapping equality is `NOT_ESTABLISHED` until proven by caller construction. |
| Revision identity | RC03 derives source revision from digest, size and modified time within library namespace. Main discovery member scope binds occurrence/root/locator; later processing scope carries revision IDs. | Do not claim direct revision-ID equality. Bind after discovery through the existing operation-specific contract; do not change either ID algorithm. |
| Semantic space | Personal video build identity has video-space and runtime/profile identities. Main processing scope carries `semantic_space_id`. | This first slice does not authorize a space mapping; treat it as a downstream generation slice. |
| Generation | RC03 sealed generation carries independent video generation identity and personal publication manifest SHA. Main grant processing scope carries generation ID. | Preserve both domains; no equality assertion or schema change in S1. |
| Reference context | RC03 hit/reference stores bind library, generation, occurrence, revision, window fingerprint and source digest. | Existing bindings remain unchanged; S1 binds discovery admission before generation. |
| Refusal | Main verifier refuses envelope/scope/expiry/issuer/signature failures; revocation handling is not established in the inspected path. Personal inventory rejects unavailable/replaced sources. | A future adapter can map exact-scope mismatches to refusal before reads, but expiry/signature/revocation remain with the authority owner. No revocation claim until a concrete owner/context is identified. |
| Persistence ownership | Personal registry, inventory and sealed publication own their respective durable objects. | Authority stays with the main authority decision path; adapter result is derived admission state, never an independent persisted allow record. |

## TDD and proposed verification

Existing evidence inspected, not rerun: `tests/vip_fvs/unit/test_personal_library_inventory.py`, `test_personal_library_generation.py`, `test_personal_library_publication_rcs.py`, `test_source_adapter.py`, and source-authority contract/verification tests.

Proposed RED/GREEN selector (not executed):

- New: `tests/vip_fvs/unit/test_personal_library_authority.py`.
- Existing regression candidates: `tests/vip_fvs/unit/test_personal_library_inventory.py` and `tests/vip_fvs/unit/test_personal_library_management.py`.

No executable RED is established yet: the existing entry point has no authority-context argument, so a test now would invent a future API. After the Architect settles the operating-scope authority and existing caller context, the generated test should show exact scope accepted and changed root/relative locator/occurrence, extra/omitted member or changed proposal digest refused before the source-read/hash seam. Signature/expiry can be exercised only through the existing verified context. Revocation is out of scope until the authority owner/context is demonstrated. Assert no unexpected writes, no follow-symlink access, immutable snapshot identity, and unchanged source bytes.

Tests must use temporary generated files only; do not invoke ffmpeg, models, providers, app, MCP subprocess or real media. Static selector preparation is authorized. Execution is not included in this packet; if released, determine applicable existing local test environment and proportionate controls first. Q06’s narrow exception is not a precedent for application-level tests. No TDD RED/GREEN claim exists until actual runs are separately released and observed.

## Reuse and alternatives

- If canonical DISCOVER governs this scope, reuse main’s existing `DiscoverMember`/`DiscoverScope`/verification code; do not extend the grant schema. Existing verifier behavior does not establish revocation.
- Reuse RC03’s `InventoryRoot`, stable scan, generation, publication, and playback checks; do not replace their IDs or storage formats.
- Rejected: merging the whole RC03 branch, changing main authority schemas, adding a second personal authority/policy service, or copying Gate-0 source adapter code wholesale into a new layer. No source/schema edit is justified until the exact verified context and custody reference can be supplied by the existing owner.

## Ownership, dependencies, and recovery

- Designated writer: none until packet release; later use one fresh isolated implementation lane with exact base/tree and exclusive ownership.
- Exclusive path set if released: the four paths listed above. No concurrent writer may own them.
- Hard dependency: identify the real trusted grant/verifier/revocation context at the existing personal-library caller. If absent, packet is blocked before implementation and must return the smallest authority-wiring decision.
- Preserve main and RC03 refs plus all campaign receipts. No branch/worktree cleanup. Abandon candidate if the adapter weakens fail-closed semantics, opens bytes before scope admission, changes source IDs or snapshot identity, or creates competing authority state. Roll back only the isolated candidate; main remains the comparison boundary.

## Independent review

Reviewer lane `COMP-I01-PREP-REVIEW` independently confirmed the missing personal-inventory-to-`DiscoverScope` call path and recommended reusing existing contracts rather than changing shared schemas. Reviewer found no personal-library entry-point parameter for a verified grant. The exact verifier path inspected checks envelope/scope/expiry/issuer/signature; `VerifiedGrant.revocation_checked` defaults false. Custody derivation, proposal-digest construction and any alternate integration outside reviewed paths remain unestablished. Reviewer found the RED description premature until the existing authority caller and behavior contract are identified. No tests or edits were performed.

## Blocker and Architect decision requested

The call-path absence is a demonstrated integration seam, but implementation is not ready: the personal-library caller has no verified main grant input, and the inspected main `VerifiedGrant` explicitly has `revocation_checked=False`. Releasing the proposed conditional file set now would invent either an authority caller or revocation semantics.

Please decide one of these bounded routes:

1. **Personal-root authority:** confirm the explicit selected-root capability (`InventoryRoot` plus the existing scoped library admission path) is the complete authority for the personal-library operating scope, separate from main Gate-0 DISCOVER grants. If so, do not build this bridge; advance to the next actual shared identity/generation integration deficit.
2. **Canonical DISCOVER required:** identify the existing source of a verified, live and revocation-aware grant context that the personal-library caller must consume, or authorize a separate design packet for that owner/context. Keep product implementation held until that dependency is concrete.

No source mutation or test execution is requested in this packet. The proposed adapter and test set remain conditional options, not approved changes.

A successful implementation packet would establish only that generated personal-library inventory refuses outside its exact verified discovery scope and preserves existing identity. It would not establish cold-restart journey completion, independent MCP retrieval of the same saved identity, current-candidate native playback/seek, F23, production readiness, or whole-product completion.
