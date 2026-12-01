# T6a — Preview cache identity contract

## Scope and ownership

Add a pure identity/admission contract that binds a preview reference to one canonical source revision and one canonical preview-configuration digest. Return explicit ADMITTED, STALE or MISSING. Reject malformed revision IDs, configuration values, digests, paths and URLs used where an opaque preview handle is required.

This is a cache-contract slice only. It does not decode or render media, read or write files, remove cache entries, mutate the index, or implement the UI/service that produces and resolves previews. Root owns integration; the local worker owned only the two new source/test files in its isolated snapshot.

## Baseline and applicable decisions

- Canonical base: 3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d.
- R1 Task T6a: source revision and preview configuration bind each cache entry; changed revision/configuration cannot serve stale output; missing preview is explicit; preview work never changes the index.
- Reuses the canonical SourceManifestEntry.revision_id semantic distinction; callers must supply that revision identity, not a locator.
- Architect: VIP-P2-ADR-002 accepted T6a as an independent READY lane.

## Files and behavior

- New src/vip_fvs/preview_cache.py: canonical JSON configuration digest, immutable revision/configuration identity, opaque cache-entry reference validation and admission.
- New tests/vip_fvs/unit/test_preview_cache.py: unchanged identity, source/config invalidation, missing entry, malformed values, key-order invariance, absolute-path rejection and HTTPS URL rejection.

## Verification

- RED: focused test failed before the module existed.
- GREEN: PYTHONPATH=src python3 tests/vip_fvs/unit/test_preview_cache.py — 9 tests passed.
- Syntax: py_compile of the module and focused test passed.
- Independent review closed one finding by rejecting path/URL shaped handles. Follow-up independent review found no further actionable issues.

## Limits and status

Local verification used the standard-library unittest runner in a partial snapshot. This helper does not verify that an admitted preview exists, resolve its opaque reference, implement cache I/O, or prove whole-package integration. No media, source video, model, protected index, private record or dependency download was used. Current disposition: LOCAL CONTRACT CANDIDATE — PREVIEW STORE/RESOLVER AND FULL REPOSITORY INTEGRATION UNVERIFIED.
