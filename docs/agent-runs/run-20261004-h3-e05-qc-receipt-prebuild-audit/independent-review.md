# Independent Review — H3-E05 Prebuild Audit

**Status:** `REVIEWED_WITH_MINOR_CORRECTION`

**Reviewed candidate:** `a7e61e81c92b5b2532c7ed95f823fce08017663f`

**Audit base:** `9095573c3090700859a8c7f445b545f2daa9a358`

## Summary

The audit correctly identifies a material source-byte binding gap and its `CORE_SUCCESSOR_NEEDED` disposition is supported by both the verifier implementation and the scoped locator contract. The evidence-class boundaries and planned generalized cross-product are represented clearly. I recommend accepting the package after correcting one oracle wording that overstates the verifier's current source-byte observation.

## Findings

- 🟡 **Clarify source byte-count oracle versus current verifier behavior.** In `oracle-map.json`, `source_digest_mismatch.acceptance` says source bytes are bound to “before/after byte counts,” while `current_evidence` summarizes the verifier as hashing source and comparing authorization/artifact digests. At `src/vip_fvs/real_preview_verifier.py:292-309`, the verifier performs one `_sha256(source)` read, then compares that single measured size with producer-recorded `source_byte_count_before` and `source_byte_count_after`; it does not independently measure the source twice. The audit's main scoped-locator finding correctly describes separate probe and hash opens, but the oracle wording could be read as claiming independent before/after measurements already exist. Rephrase acceptance as a future binding requirement and explicitly state that current evidence only compares one measured size to both recorded counts.

## Scoped-locator disposition

The finding is accurate. `_probe_source` passes the mutable pathname to ffprobe (`src/vip_fvs/real_preview_verifier.py:135-138`), and `verify_preview` later hashes the path separately (`:288-307`). The frozen E05 Core requires source rehashing and source remeasurement but does not bind the bytes consumed by ffprobe to the digest-verified bytes; its consumed-contract list also omits the scoped locator contract. The contract explicitly requires a private snapshot or stable handle whose consumed bytes remain bound to the verified digest and says a path hash followed by a tool reopening that path is insufficient. Therefore blocking launch pending exact contract reconciliation is justified.

## Strengths

- The audit ties its six module fingerprints to the frozen Core and records the base and dependency uncertainty rather than inventing the H3-E04 head.
- The oracle map separates current code evidence from future adversarial matrices and covers the central refusal and lineage dimensions.
- TechnicalQC, human ACCEPT, and visual/audio NOT_OBSERVED claims are kept in their distinct evidence classes.
- The status and next action preserve the distinction between a prepared oracle package and launch prerequisites that remain unresolved.

## Recommendation

Accept after the source-count wording correction. Keep `H3-E05` launch-blocked until the scoped locator invariant and consumed-contract fingerprint are reconciled into an accepted Core successor and the exact H3-E04 dependency head is resolved.
