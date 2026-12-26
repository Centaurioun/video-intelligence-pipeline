# COMP-I02B-COMPAT-01 — Persistent source-revision compatibility design

**Authority:** RUL-019 authorizes design only. No compatibility implementation, operational state access, migration, publication, or reopening.  
**Baseline:** qualified cumulative I02B2 `d2f6325fd2c5f3ee973df50303998fc4d138fe7b` / tree `6b1aaabc3eb4c879f50817f356859f95aec7e15b`.  
**Question:** How can a future persistence boundary discriminate historical source-revision derivation from corrected occurrence-bound derivation without silently rewriting identities or reading populated operational state?

## Source-derived facts

1. `InventoryEntry` carries `relative_path`, `occurrence_id`, `content_id`, `source_revision_id`, `size_bytes`, `modified_ns`, `sha256`, and optional relocation hint. The exact RC03 pre-correction source blob `c089edb19ecfac76fee9d1351b2fcd38340fa29f` used a library UUID5 namespace and `SHA-256:size:mtime_ns` input, omitting occurrence identity. The accepted I02B1 corrected source blob `732570d58324eb5780a662cc0b15f4b0fca5da66` derives the revision in the same library UUID5 namespace from the JSON array `[occurrence_id, SHA-256, size, mtime_ns]`. The corrected formula is recomputed on normal scans/cache refresh and verified against the source.
2. I02B2 generation manifest schema v1 commits the full canonical inventory snapshot digest, including occurrence, revision, size, mtime, SHA and issues. The manifest does not declare the revision derivation formula or its version. I02B2 established that schema-v1 validation accepts a self-consistent historical manifest/inventory while refusing that historical manifest against a corrected inventory.
3. RC03 publication stores a canonical immutable generation record containing the full serialized `InventorySnapshot`, job/generation/revision identifiers, and manifest. On reopen, it reconstructs `InventoryEntry` values and recomputes the generation manifest from that snapshot. That record is sufficient to recompute the corrected revision formula without reading source media, subject to exact schema validation and record/manifest integrity.
4. RC03 video persistence's declared inventory table contains ordinal, occurrence ID, source revision ID, source SHA, and authorization reference. It does **not** persist source size or modification nanoseconds. Its schema-version field concerns video storage/PTS shape, not source-revision derivation. That subsystem alone is insufficient for the proposed recomputation check.
5. The publication record is under a digest-named immutable path, and its embedded manifest commits the inventory snapshot digest. Existing checks establish structural consistency and detect ordinary corruption/mismatch; the source does not provide a cryptographic signature against an actor able to rewrite the record, manifest and pointer together. Adversarial local tampering is outside this design's demonstrated evidence and must not be claimed solved. Recomputing from persisted fields establishes formula consistency only: it does not prove the snapshot came from an authorized scan or that it still matches current media. Current-source agreement is a distinct scan fact available on the publish/rescan path; reopen expressly does not read source media.
6. Exact RC03 consumers and boundaries are in the independently accepted transaction map and its findings addendum. Actual populated legacy state and actual Desktop/MCP consumers remain `NOT_OBSERVED`.

## Builder–Critic–Quality iterative refinement (six cycles)

### Cycle 1 — Builder: locate the discriminator

Candidate boundary is not the pure generation validator: its contract is consistency with a supplied inventory. The candidate enforcement owner is the persistent publication/reopen reader, before returning a generation to search, reuse, or caller-facing retrieval. New publication must also reject an inventory not matching the current derivation contract.

### Cycle 2 — Critic: existing schema is not enough

Manifest schema v1, inventory digest, video storage schema v1/v2, generation ID and manifest digest do not independently identify the derivation formula. A content digest only proves consistency with its supplied data. The three I02B2 cases are direct evidence; do not infer compatibility from a matching opaque ID or successful manifest validation.

### Cycle 3 — Builder: test recomputation from persisted evidence

RC03's full publication `InventorySnapshot` contains the necessary inputs (library ID namespace, occurrence, SHA, size, mtime and stored revision). Recompute each expected corrected revision from those fields during reopen, compare it to the persisted `source_revision_id`, and fail the entire generation on any mismatch. This requires no source media read and no migration. Missing or malformed inputs fail closed.

### Cycle 4 — Critic: identify the missing-evidence boundary

The video-persistence database alone omits size and mtime, so recomputation cannot be based on its rows alone. The publication record is the authority that carries the full inventory. Any path that admits a raw video store or its cached identity without first establishing the persisted-record formula-consistency result must remain outside the authorized reader path. Do not treat a video schema version as the discriminator. Do not claim source authenticity/currentness or protection from coherent malicious rewrites because the existing record/pointer structure is not signed.

### Cycle 5 — Builder: make new semantics explicit

For newly written persistence, add a versioned generation-record envelope carrying a stable source-revision derivation identifier (provisional value: `vip.personal-local.source-revision.occurrence-bound.v2`). Keep I02B2's accepted manifest v1 unchanged. On legacy v1 records, derive persisted-record formula consistency by recomputation from the embedded full snapshot. On v2 records, require the explicit supported identifier **and** validate that every stored revision recomputes to the current formula. Unknown/missing versions, mixed IDs, malformed input or mismatch refuse the whole record. Historical records remain immutable and readable only as explicitly incompatible historical data; there is no translation or pointer rewrite.

This future envelope/schema change is a proposal, not yet approved for implementation. The exact field name, value and whether it belongs in the outer immutable record or a later manifest schema require Architect approval.

### Cycle 6 — Quality: disposition and scope

Recommend the paired mechanism for future B4: (a) deterministic recomputation for existing v1 records that contain the full snapshot; (b) an explicit derivation identifier in a new immutable record schema for future records. The evidence is the canonical persisted inventory snapshot bound by the recomputed inventory digest and immutable generation manifest, under the product's local integrity assumptions. This proves persisted formula consistency only, not authorized-scan provenance or source-currentness. Any missing/unsupported/inconsistent evidence yields an explicit incompatible/unavailable result, never silent fallback. This design does not authorize schema migration, archive access, source reads, state rewrite, reindexing, or activation.

## Proposed enforcement contract

- **Write owner:** `personal_library_publication.publish` must validate the corrected inventory snapshot before materializing its immutable record. It must retain the existing source rescan and publication-guard/CAS order.
- **Read owner:** `personal_library_publication._load_with_snapshot` / `reopen` must establish persisted-record formula consistency before returning manifest/identity/snapshot to `completed_generation`, `reusable_windows`, or other readers. A cache hit is valid only when its stored compatibility-policy version is current and its result was established under this predicate; it must bind the exact record/manifest digest and stable file identities. A cache entry admitted without the predicate cannot satisfy the read. Stale/missing artifacts still refuse.
- **Lower persistence boundary:** Direct video-persistence reopen remains an internal structural validator. It has insufficient fields to independently attest source revision derivation; B4 must not expose it as a compatible personal-library generation without the full record check.
- **Classification:** `PERSISTED_FORMULA_MATCH` only when every entry has all required validated fields and stored revision equals deterministic current recomputation, plus manifest/artifact integrity. `PERSISTED_FORMULA_MISMATCH` when recomputation differs. `UNKNOWN_OR_CORRUPT` for missing fields, unknown record/schema version, mixed derivation, digest mismatch, or malformed data. Only `PERSISTED_FORMULA_MATCH` may be admitted for current publication/reopen/search/reuse; it does not prove current media agreement on reopen. Current-source agreement requires a separate scan.
- **Failure behavior:** refuse the complete generation and do not move `current`, rewrite identities, repair records, or infer a partial compatible subset. Preserve original bytes and pointer for later explicit migration design.
- **Saved references/retrieval:** retain reference IDs as historical; never remap to a new generation. Before dereference, require the compatibility result. The exact current saved-reference behavior is not yet established by the source map and must be inspected in a later bounded read-only task before implementation.

## Alternatives disposition

| Option | Current evidence | Disposition |
|---|---|---|
| A. Explicit derivation version | Robust forward discriminator, but absent from v1; adding it requires a future record/schema change and trust in the writer. | Recommend for new immutable record envelope, paired with recomputation. |
| B. Existing schema/generation boundary | v1 does not identify derivation; video storage v1/v2 describes storage/PTS shape. | Reject as sole discriminator. |
| C. Recompute from persisted evidence | Full publication snapshot has required occurrence/SHA/size/mtime inputs; lower video DB alone lacks size/mtime. No media access is needed. | Recommend for legacy-v1 reopen, scoped to the full immutable publication record. |
| D. Separate namespace/state | Could isolate new compatible generations, but by itself does not classify existing v1 records and adds parallel state lifecycle. | Reject as sole discriminator; reconsider only if record evolution cannot preserve references. |
| E. Explicit migration/regeneration | Could produce corrected state but changes/replaces data and has cost/authority implications. | Future separately authorized option only; no migration now. |

## Synthetic acceptance and open questions

Future synthetic tests should cover: corrected v1 record passes recomputation; legacy v1 record refuses; self-consistent but wrong-formula v1 record refuses; missing size/mtime/occurrence/SHA refuses; tampered digest/manifest refuses; mixed old/current revision identities refuse whole generation; unknown record version refuses; a warmed cache entry without the current compatibility-policy version cannot satisfy reopen; cold and warm accepted paths recheck exact record/manifest binding and stable file identities; old pointer remains unchanged on refusal; new v2 explicit identifier plus recomputed entries passes; unknown identifier refuses. Use generated fixture-only roots and isolated temp state. No populated library or media.

**Open for Architect approval:** exact version field/schema location; explicit error codes/result surface; policy for historical references (display-only status vs unavailable); whether authorization/persona evidence must be included in the trusted envelope; threat-model boundary for coordinated local record/manifest/pointer rewrites. Do not implement before these choices and an exact packet release.

## Limits

Design only. Source-derived facts are pinned to RC03 `24a2211ccfd5e75fc782b35914f704fd3ca90d47` and qualified I02B2 `d2f6325fd2c5f3ee973df50303998fc4d138fe7b`. No operational DB, index, archive or media was opened; no tests or model/provider/runtime activity occurred. No integration, publication, migration, push or Gate promotion is authorized.
