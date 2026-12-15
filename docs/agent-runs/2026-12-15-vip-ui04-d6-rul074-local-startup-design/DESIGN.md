# RUL074 — Ordinary Local Startup Design

**Status: PROPOSED / NOT ADJUDICATED**  
**Run/lane:** `VIP-UI04-D6-20261215 / RUL074-LOCAL-STARTUP-DESIGN`  
**Evidence mode:** targeted read-only source and documentation review  
**Authority boundary:** design artifact only. This document does not authorize an implementation, production authorization path, source or contract changes, real-media access, or operational qualification.

## Purpose and scope

Propose the smallest ordinary local startup design that addresses the startup and authority concerns described as ISS-006 and ISS-018, and clarify how collections and T8 retention policy should compose around the shared Bridge surface (ISS-008). The audit issue text and pinned D6/T8 contract documents were not present in the inspected checkout. Accordingly, issue descriptions below are taken only from the assignment; source observations are grounded in this base, and contract-level claims remain unresolved pending the actual pinned texts.

This design preserves immutable source media, explicit user-selected roots, source occurrence/revision/digest/stream identity, local offline operation, separate read and write permission, and fresh checks when a capability is used. It does not decide production trust provisioning or authorize a new trust service.

## Evidence and limits

The checkout was bound to base `bf2f1a3704f61479e7d59e51677459801e298efb`, tree `03974771fece5c37477c3abb7edab8dcd288abc0`. The binding was clean before this artifact was created.

Observed in source:

- `BridgeServer` receives optional services and sessions through constructor injection. Its advertised operation set is derived from which capabilities exist; the request handler does not create a `personal_local_session` from request JSON. (`src/vip_fvs/bridge.py`.)
- `set_media_presentation_service` verifies the concrete service type and calls `_validate_authority` for `MANIFEST` at injection. Media operations validate the sealed authority again at use, including operation, expiry, and prepared/cache root identities. (`src/vip_fvs/bridge.py`, `src/vip_fvs/media_presentation.py`.)
- The inspected media-presentation authority issuer is explicitly synthetic-fixture-only and checks a sealed synthetic workload, source/catalog binding, distinct roots, and bounded expiry. It is not an ordinary production user-permission mechanism. (`src/vip_fvs/media_presentation.py`.)
- Collections are persisted through `DesktopWorkspace` and `CollectionStore`; selection records preserve occurrence, revision, source digest, stream, integer PTS and rational timebase, plus optional generation/space provenance. (`src/vip_fvs/desktop_workspace.py`, `src/vip_fvs/collections.py`.)
- E03 reports the accepted native library/collections presentation as sufficient for its inspected finish line, states archive coverage as `NOT_OBSERVED`, and reports no evidenced over-limit collection. This is a prior assessment, not current runtime evidence or authority to change Bridge. (`docs/agent-runs/2026-12-14-vip-e03-library-collections-assessment/ASSESSMENT.md`.)
- `source_adapter.py` verifies manifest and inventory digests and binds entries to authorization records and source identity. Those checks establish consistency/integrity of represented evidence; a digest supplied by a caller does not itself establish user permission.
- The repository's R182/R183 startup records concern synthetic `VIDEO_REFERENCE` MCP stdio startup, not a general production local authorization path. They should not be treated as the D6 contract for this task.

Not observed: actual source media or cache use; ordinary production startup authorization; live GUI, offline-machine behavior, or filesystem race behavior; current collection cardinalities; the audit issue text; pinned D6/T8 contract definitions; and the precise contract-defined retention object/scope. ISS-021 / RUL-059 and RUL-060 remain unresolved as instructed; no further forensics were performed.

## Authority vocabulary: three separate gates

The startup and use path must not collapse these questions:

1. **User permission / authorization — “may this principal perform this operation on this root and source?”** An explicit local grant must identify the user-authorized root or roots, allowed operation(s), source scope when applicable, and expiry/revocation policy. Read and write are separate grants. A grant must originate from the supported user-controlled authorization mechanism; a path, config file, or digest supplied by an arbitrary caller is not proof of permission.
2. **Integrity validation — “do the observed bytes and records match the independently expected identity?”** Validate canonical configuration/manifest structure, commitments, source digest, occurrence/revision/stream identity, and filesystem object identity against trusted expected values. A digest proves equality to its expected value, not entitlement to access those bytes. Never accept a digest from the same untrusted request as both expected value and permission.
3. **Application capability validation — “can this process safely perform the already-authorized operation?”** Verify the requested capability is implemented, allowed by policy, bounded, and supported by this runtime; check operation-specific prerequisites and resource/path constraints. An enabled UI or advertised Bridge operation is not user authorization.

Each stage fails closed. Authorization is checked before protected source reads or writes. Integrity is checked before data is admitted. Capability checks occur before performing the operation and do not grant permission by themselves.

## Options considered

| Option | Ordinary startup behavior | Assessment |
|---|---|---|
| Keep test-only authority injection | Synthetic fixtures can exercise sealed services; ordinary startup remains without an independently configured user capability. | Appropriate as a test mechanism, insufficient for the reported ordinary-startup gap. Retain it for tests. |
| Treat explicit config path or caller digest as authority | Process loads configuration or trusts a supplied expected hash. | Reject. Configuration location and integrity commitment do not prove permission. A same-caller digest is not independent evidence. |
| Add an authority daemon, custom IPC, or broad trust subsystem | New service mediates every local startup and operation. | Reject for this minimum design absent a demonstrated requirement; adds lifecycle, trust, and offline failure modes. |
| Bind a validated local authorization record to a narrow in-process capability snapshot | Startup resolves an explicit user grant and roots, validates it, and injects operation-scoped capabilities. Each operation rechecks grant status, identity, and object/root binding. | **Preferred design direction**, conditional on the actual D6/T8 contract allowing this grant representation and issuer. It uses the existing constructor-injection seam without treating synthetic test issuers as production permission. |

## Proposed minimum flow

1. **Explicit local selection:** A supported local user-controlled configuration names the authorized root(s), source/occurrence scope as needed, and permitted operation set. No implicit home-directory or whole-volume scan. No media is read merely to discover whether authority exists.
2. **Validate startup grant:** Parse bounded, regular, no-follow configuration; reject duplicate/unknown fields and unsupported versions. Resolve roots without silently normalizing away identity. Validate the grant's issuing/ownership basis according to the eventual D6 contract. If absent, malformed, expired, or unsupported, start without the dependent capability. Do not open a protected source to fill missing authority.
3. **Separate permission bits:** Produce independent read and write capability values. Read can support listing or source-derived operations only within its root/source scope. Write is absent unless separately granted and names a bounded application-owned destination and allowed mutations. Source-media paths are immutable and never become writable through an index, collection, preview, or playback grant.
4. **Bind source identity:** Bind use to the authorized occurrence and revision, source digest, selected stream, and source-native PTS/timebase wherever relevant. A path alone is not stable source identity; a digest alone does not distinguish repeated occurrences. Preserve these fields through collection references.
5. **Bind application capability:** Construct only the operations supported by this runtime and the validated grant. The Bridge may advertise the intersection of authorized operations and available handlers. Unsupported operations stay absent/refused; they are not inferred from a valid config.
6. **Revalidate at use:** Before each read or write, recheck grant expiry/revocation as required by contract; operation and root scope; root and relevant file identity; source occurrence/revision/digest/stream binding; and artifact or manifest commitment. Use descriptor-relative no-follow access and bounded reads/writes where supported. Do not rely solely on startup-time path resolution or a cached success boolean.
7. **Offline operation:** Use local grant/configuration and local evidence. No network service is required at startup or use. If the eventual authorization model needs online revocation or account resolution, that is a separate contract decision and changes the offline guarantee; do not silently add it here.

The authorization record's trust origin and revocation mechanics cannot be specified safely from the available audit/contract text. The design therefore does not invent a signature scheme, admin role, key store, account mechanism, or new IPC.

## Collections, Bridge ownership, and T8 retention composition

Collections are user data with independent read and write decisions. Collection listing/detail needs collection read permission; create/rename/add/remove needs collection write permission. Saving a candidate must not itself authorize reading the source, and source-read permission must not implicitly authorize collection mutation. A collection write may save a reference only after the candidate identity was validly admitted for that operation.

Retention is an eligibility constraint on evidence/artifacts/references under the T8 contract, not a permission grant and not authority to erase original source media. At collection use, resolve each saved reference against current manifest/source identity and current retention eligibility. Expired, missing, or identity-mismatched material should be reported unavailable/stale with its saved identity preserved; do not rewrite the saved record or promote it to current. Any cleanup/deletion of app-owned derivatives requires an explicitly authorized, separately bounded write/retention action. It must never reach immutable source paths.

The exact retained object, clock basis, expiration semantics, and permitted cleanup behavior are **NOT_OBSERVED** because the pinned T8 contract was not present. These details must be reconciled before implementation. Do not infer that T8 allows deletion or that a collection has a longer retention term than its referenced evidence.

For Bridge composition, the design boundary is a startup capability bundle supplied by the owner of ordinary startup, with separate read, collection-write, media-publish, and recovery capabilities if applicable. The bundle is intersected with implemented Bridge handlers; Bridge does not mint permissions. Revalidation remains in the domain service that owns the source/artifact operation. This document does not assume a writer lease for `bridge.py`, and it requests no Bridge/source edits.

## Compatibility and migration impact

- No public request or response schema change is required by this design. Authorization remains out-of-band at local startup and is not caller-selectable per request.
- Existing capability injection and operation discovery are compatible seams, but production use needs an authorization issuer/validator defined by D6. The existing synthetic media fixture issuer cannot be promoted or reused as that issuer.
- Existing collection identity fields can support source binding. Retention/authorization metadata migration may be needed only if T8 requires persisted grant/retention references; the contract is unavailable, so no schema change is proposed here.
- Existing digest validation remains useful for integrity and must stay independent from permission. Existing test bootstrap paths should continue working under explicit fixture authority.
- Existing local configurations should default to no newly granted operation until they are migrated or explicitly selected under the eventual user flow. No silent conversion from “path exists” or “digest known” to “authorized.”

## Suggested verification plan (for a separately authorized implementation)

These are proposed test cases, not tests run in this design task.

**Positive cases:**

- Explicit, valid local read grant for a selected root enables only authorized read operations, works without network, and preserves occurrence/revision/digest/stream/timebase identity.
- Independent read and write grants yield separate operations; read-only cannot mutate collections or publish artifacts; collection-write alone cannot read source media.
- A supported explicit app-owned derivative destination can be written only with its specific write grant; source root remains unwritable.
- Valid integrity commitments for config, manifest, source, and derivative pass only when they match independently established expected identities.
- Expiry and any contract-defined revocation semantics are enforced on each operation, including after startup.
- Existing synthetic fixture injection continues to work only through its test-scoped path.

**Negative/adversarial cases:**

- No grant, malformed/oversized/duplicate-key config, unsupported version, config symlink, root symlink, changed root identity, root outside user-authorized scope, unsupported operation, expired/revoked grant: no dependent capability and no protected source read/write.
- A caller-supplied digest with no independent permission grant does not enable any operation; valid digest plus denied permission is still denied; permission plus mismatching bytes fails integrity.
- Wrong occurrence/revision/source digest/stream or PTS/timebase, stale source, swapped file/root between startup and use, and stale saved collection reference are refused or surfaced unavailable.
- Collection-write denied while source-read is allowed, and source-read denied while collection-write is allowed; neither permission implies the other.
- Expired T8 retention blocks the covered derivative/reference operation without deleting source media or silently changing collection identity.
- Offline startup and operation succeed for locally verifiable grants; no hidden network fallback occurs.
- Unsupported runtime/application capability remains absent even with a valid user grant.

Use synthetic fixtures for initial implementation checks. No tests, builds, model/runtime execution, real media, GUI qualification, or production provisioning were performed or authorized here. Verification should include the existing focused Bridge/media/collections tests plus new startup and at-use authorization tests after exact paths and contract fingerprints are granted.

## Decisions required before implementation

1. Supply and pin the exact D6 and T8 contracts, including their source SHAs/fingerprints, and the ISS-006/ISS-018/ISS-008 audit text.
2. Identify the supported local user authorization source and issuer. Is it an OS user action/configuration, an already-existing trusted owner, or another contract-defined mechanism? Define revocation and expiry without adding an unapproved service.
3. Define root semantics: canonicalization policy, file identity checks, allowed root overlap, whether config roots can be changed by the user while the process runs, and the operation/source scope each root represents.
4. Define exactly which operations require read versus write permission, including collection mutations, recovery, derivative publication, and any cache access.
5. Resolve T8 retention object/scope, time source, expiration behavior, collection-reference behavior, and whether any application-owned cleanup is allowed.
6. Confirm migration behavior for existing collection/config records and fail-closed user messaging.
7. Assign exclusive implementation and test path leases. `bridge.py` is a shared surface; this design makes no assumption that it can be concurrently edited.

ISS-021 / RUL-059 and RUL-060 remain unresolved. This design performs no additional investigation into them.

## Disposition

This artifact proposes a minimal direction for adjudication. It is **not adjudicated**, does not settle the missing contract questions, and grants no authority for code changes, production authorization/startup, source access, media processing, or operational qualification. An independent parent/Architect disposition is required; the author does not self-accept this design.
