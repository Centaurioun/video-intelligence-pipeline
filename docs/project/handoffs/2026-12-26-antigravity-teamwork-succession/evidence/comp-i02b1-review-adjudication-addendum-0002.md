# COMP-I02B1 focused review addendum

**Ruling context:** VIP-COMPLETION-RUL-014  
**Reviewer thread:** `01a2b2b7-b137-7fc2-b979-d66b2a711f3c`  
**Disposition:** `NEEDS_CORRECTION` on a material source-revision identity question

The reviewer verified the exact released inventory and test blobs against candidate parent `e1f41b043b684b537605b9bd81bc954fb0f5770e`. No tests, imports, media, or operational inventory were run.

The implementation computes `_revision(namespace, digest, size, modified_ns)` without `occurrence_id`. Consequently, two separate occurrences under one library that contain identical bytes and share size and modification time can receive the same `source_revision_id`. The reviewer compared this with `docs/architecture/CANONICAL_CONTRACTS.md` lines 26–28, which defines a source revision as an immutable statement about a specifically read source occurrence. The current tests do not assert distinct revision IDs for duplicate-content occurrences.

This is the remaining in-scope blocker. The earlier request for public caller/authorization wiring is outside RUL-014's dormant helper-only scope. The test name `test_occurrence_identity_survives_rename...` is misleading relative to its assertion, but the tested path-bound occurrence and advisory relocation behavior is not the material blocker.

No I02B1 worktree, lease, source transfer, test execution, or candidate commit was created. The Controller asked the Architect to confirm the contract interpretation and, if occurrence-specific IDs are required, authorize a narrow source/test correction with fresh exact blobs and independent review. Q01's single authorized attempt is separately exhausted after an import collection error; no retry was attempted.
