# CP02 Versioned Runtime Implementation Plan

**Authority:** VIP-RUL-393, continued by VIP-RUL-394. **Original implementation base:** `17437d00760f03a8c98f02ebc4e7acbb0fbff48c` / `a0f391fc9b4cfe849d42bcc167bbbe3af3597f97`. **Writable surface:** `codex/vip-personal-product-completion-20261219`; canonical `main` is observational only.

## Goal and frozen decisions

Deliver an installable, model-free-verifiable, immutable source runtime shared by Desktop and MCP. Releases are user-owned and versioned; they contain an allowlisted source/runtime closure and hash manifest, not the Git database, credentials, source media, model assets, environment, indexes, or private evidence. One stable resolver selects and validates `current` once per process. Existing Python and model assets are referenced. Desktop normal mode and MCP invoke stable launchers and cannot resolve source from a checkout. Staging and pointer changes are atomic, with retained releases and explicit rollback. No owner-facing activation is performed.

Architect decisions are frozen: source release rather than wheel/full bundle; `~/VIP-Workspace/runtime/releases/<release-id>/`; common Desktop/MCP resolver; user-owned active pointer; no privilege; no implicit development-checkout fallback; no overwrite of client config; normal Desktop mode does not require editable project/Python paths; retained settings may only act as explicit advanced/development overrides. Model-free tests only.

## Six-cycle refinement

1. **Authority and facts:** exact commit/tree input, CP02-T01–T25, read-only current launch/import/environment inventory; no RC01 writes or model invocation.
2. **Boundaries:** runtime source closure vs environment/models/user data; release authenticity is local integrity only under accepted same-UID threat model; separate normal and explicit development launch mode.
3. **Failure and lifecycle:** reject incomplete/corrupt artifacts, missing dependencies/tools, symlink/path escapes, current pointer races, stage/activation failure; preserve active release and old process resolution.
4. **TDD execution:** write failing model-free tests per builder/resolver/launcher/activation seam before production behavior. Generated releases in unique temporary directories only.
5. **Adversarial verification:** import-origin isolation, absent tools/dependencies, tampered hashes, interrupted activation, rollback, old process pinning, source/media/credential exclusion, RC01 and user-data digest sentinels.
6. **Evidence and release:** full in-scope matrix with explicit NOT_OBSERVED gaps; independent feature review; verifier/secret audit; exact Git identities and synchronized campaign branch; submit for Architect review, do not activate for Owner.

The implementation files in this plan were preserved from an interrupted attempt. Their original chronological test-first RED is `NOT_OBSERVED`; the existing passing fixture tests are treated as candidate verification, not proof that TDD was followed chronologically. Recovery preservation and code-to-contract reconciliation are recorded in `CP02_IMPLEMENTATION_PROGRESS.md` and the campaign ledger.

## Work sequence

### CP02-A — Inventory and deterministic builder

1. Freeze the allowlisted file inventory for Desktop/MCP normal runtime entrypoints plus transitive regular/local imports and runtime license/assets. Keep `experiments/persistent_local_index` in the closure. Document excluded families and generated-data/media/credential filters.
2. Add a builder that reads only committed blobs from an exact Git commit/tree, verifies tree agreement, writes the allowlist into a caller-supplied staging root, and emits deterministic SHA-256 inventory and source identities. Reject dirty-source use by construction; never read the worktree for file payloads.
3. TDD: exact commit/tree binding; byte-repeat deterministic manifest; missing blob/path rejection; no `.git`, test/evidence/media/model/cache/credential inclusion.

### CP02-B — Common resolver

1. Define versioned manifest/config types and diagnostics. Resolve configured stable workspace, canonicalize active target once, reject malformed identity, hash mismatch and absent required entrypoints.
2. Validate selected interpreter identity/version/architecture, required import/version/origin compatibility, referenced model identity/path without reading weights, FFmpeg/FFprobe discovery and stable user-data paths. Missing requirements report actionable instructions.
3. Sanitize inherited Python import controls and assemble only active-release import roots plus existing approved environment. Carry one immutable resolved-release value through process lifetime.
4. TDD invalid/corrupt/missing inputs and pointer-switch-after-resolution behavior.

### CP02-C — Stable launch integration

1. Add stable user-level launcher entrypoints for Desktop and MCP to call the same resolver; both return the same release identity/path contract.
2. Desktop normal mode resolves runtime settings and presents release/health diagnostics; old checkout/Python fields cannot override normal mode. Preserve explicit advanced/development path only if tests show pilot/developer behavior remains stable.
3. MCP uses stable launcher entrypoint, not client-specific internal release imports. Do not edit existing client configuration. Pass resolved path and identity through Python bridge and spawned model worker.
4. Test launch argument/environment construction and actual model-free installed launch surfaces with generated fixtures.

### CP02-D — Atomic activation/rollback

1. Build to unique sibling stage; validate hashes, dependency references, and model-free startup before publication.
2. Publish immutable version directory without overwriting an existing release; atomically replace active pointer on same filesystem; retain prior release.
3. Provide explicit rollback to retained prior target. Failed build/validation/pointer update must preserve old current. No automatic old-release cleanup.
4. TDD all stage/activation/rollback failure injection with temporary fixture roots only.

### CP02-E — Qualification and disposition

1. Run CP02-T01–T25 and mark each PASS/FAIL/NOT_OBSERVED with command/evidence path. Require installed launch path exercise, not import-only probes, where host prerequisites permit.
2. Run focused regressions for Desktop startup/settings and MCP launch, then selected Python/MCP/personal retrieval regression set; never claim entire suite green unless actually complete.
3. Protect pre-existing user/index/model/RC01 state with identity checks; no actual activation or client config write.
4. Independent review, secret audit, workspace verifier, exact commit/tree, changed-file inventory and branch synchronization; return complete packet to Architect.

## CP04 read-only investigation (in parallel, no implementation)

Inspect current worker/session lock, stop-marker and Desktop/MCP process boundaries. Compare: (a) independent per-client resident workers with exclusive lock; (b) one local model owner with multiple IPC clients; (c) another strictly simpler shared ownership design. Evaluate memory, serial/parallel scheduling, cancellation, client disconnect, owner crash/orphan recovery, lock ownership, emergency stop, continuous RSS/MPS observation, release compatibility, same-user IPC trust and recovery. Use generated/model-free experiments only if read-only source inspection is insufficient. Produce recommendation, tradeoffs, failure cases, required tests and explicit NOT_OBSERVED live behaviors. No service/broker implementation or native MPS operation.

## Binding acceptance matrix

Implement Architect matrix CP02-T01 through CP02-T25 as recorded in VIP-RUL-393; the qualification receipt must include one row per ID. Core groups: source identity/hashes/closure (T01–T03); Desktop/MCP and all three module origins (T04–T08); worktree independence (T09–T10); environment/assets/diagnostics (T11–T14); corruption and activation/current/rollback semantics (T15–T19); unchanged user assets and RC01/no privilege/no fallback (T20–T23); supervised-worker module path and historical launch compatibility (T24–T25).

## Explicit prohibitions and stop conditions

No real EG2 load, model/package download, sudo/system installation, RC01 modification, source/index/media mutation, client configuration overwrite, destructive cleanup, canonical-main mutation, or actual Owner-facing activation. If existing dependencies or model assets cannot be inspected without loading/copying them, record NOT_OBSERVED and request Architect ruling only if it blocks remaining model-free work. No worktree source import may be used to hide a release closure omission.
