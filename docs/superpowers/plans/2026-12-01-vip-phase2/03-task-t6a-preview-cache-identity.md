# T6a — Preview cache identity contract

## Scope and ownership

Add a pure identity/admission contract that binds a preview reference to one canonical source revision and one canonical preview-configuration digest. Return explicit ADMITTED, STALE or MISSING. Reject malformed revision IDs, configuration values, digests, paths and URLs used where an opaque preview handle is required.

The first slice was a pure identity/admission contract. The current follow-up resolves an admitted opaque reference to an existing regular artifact under an absolute trusted cache root. It still does not create, render, write, remove or decode previews, mutate the index, or implement the UI/service. Root owns integration; the identity helper began in an isolated snapshot and is copied into the verified partial source snapshot for this follow-up.

## Baseline and applicable decisions

- Canonical base: 3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d.
- R1 Task T6a: source revision and preview configuration bind each cache entry; changed revision/configuration cannot serve stale output; missing preview is explicit; preview work never changes the index.
- Reuses the canonical SourceManifestEntry.revision_id semantic distinction; callers must supply that revision identity, not a locator.
- Architect: VIP-P2-ADR-002 accepted T6a as an independent READY lane.

## Files and behavior

- `src/vip_fvs/preview_cache.py`: canonical JSON configuration digest, immutable revision/configuration identity, opaque cache-entry reference validation/admission, and `resolve_preview_artifact`.
- `tests/vip_fvs/unit/test_preview_cache.py`: identity/configuration cases plus synthetic artifact resolution, stale/missing no-path results, absolute-path/URL handle rejection and symlink refusal.

`resolve_preview_artifact` maps the opaque handle to a file name under the trusted cache root. It returns an already-open binary file handle only after exact identity admission, then opens relative to a no-follow cache-directory descriptor and verifies a regular file. A later symlink swap cannot redirect that open handle. The function fails closed on platforms without the required no-follow/dir-fd support. Its cache root and `PreviewCacheEntry` must come from trusted local metadata; add a handle store before exposing resolution to user-controlled requests. The file handle is local application data and is not included in the default MCP allowlist.

## Verification

- RED: focused test failed before the module existed.
- Initial direct test invocation was blocked by the partial snapshot's missing `persistent_local_index` dependency imported by the package initializer. With the same namespace-package bootstrap used for T3, all 15 focused tests passed.
- Syntax: py_compile of the module and focused test passed.
- TDD regressions cover disappearance immediately before open and a symlink swap after open; tests also cover stale/missing results, relative roots and pre-existing symlinks. The identity-contract review closed the path/URL handle finding. A separate review of the filesystem resolver found no remaining actionable issue under the stated trusted-root and trusted-metadata assumptions.

## Limits and status

Local verification used the standard-library unittest runner in a partial snapshot. The resolver does not verify preview content, media format, rendering, UI behavior, or whole-package integration. No source video, model, protected index, private record or dependency download was used. Current disposition: LOCAL IDENTITY/RESOLVER CANDIDATE — FULL PACKAGE AND UI INTEGRATION UNVERIFIED.
