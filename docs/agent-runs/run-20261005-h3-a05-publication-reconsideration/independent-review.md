# Independent Review — H3-A05 Publication Reconsideration

**Run/lane:** `H3-A05-PUB-REVIEW-20261005`<br>
**Review base:** `3c9d9beac8874c29832cee397565256f130998de`<br>
**Reviewed documentation range:** `0f5b2c22965870578a4f57bd5fdcf84569c07a89..3c9d9beac8874c29832cee397565256f130998de`<br>
**Candidate source identity:** `bcbbb3b7e6c57e8e516c986bbdd2ede01d81835d`
**Disposition:** `NEEDS_REVISION` for the architecture memo before it is treated as an implementation-ready contract. Owner-decision hold is justified; no fourth repair should begin under either unresolved contract choice.

## Summary

The spec and alternatives do a strong job separating the product's success postcondition from independent verification, stating that the current candidate returns `SealResult` after publication without a real-ODB reread, and explaining why a post-publication failure cannot be turned into a strict zero-delta refusal through pack deletion. Alternatives A–E are all addressed across the requested criteria. The owner decision status and rejection of `GEN3_CANDIDATE_VERIFY_WORTHY` are justified by the unresolved core interpretation and generation-3 P001.

One concrete safety gap remains: generation-3 cleanup can unlink a final index that has become shared with a concurrent same-pack publisher. The reconsideration's broad prohibition against post-publication deletion does not fully cover this pre-pack race, even though the final pack is not yet published by the failing invocation. The failure matrix also needs an explicit directory-fsync failure boundary. These should be resolved before using this as a future implementation contract.

## Findings

### 🔴 High — Index cleanup is not safe under concurrent publication of identical pack content

Candidate source `macos_stage_b_evidence_seal.py` lines 259–267 links the final index, attempts to link the final pack, then unconditionally unlinks `index_path` on any pack-link `OSError`. The index filename is content-derived (`pack-{pack_sha}.idx`), not invocation-unique. If another process publishes the same pack between this invocation's index link and its pack link, the other process can successfully link the same final pack name. This invocation then gets `EEXIST` on its pack link and removes the index now needed by the other process's visible pack. The same issue exists if the concurrent process installs the pack after the other process's index link and before this cleanup.

This is an unrelated-object/readability corruption risk and contradicts the spec's rule that cleanup may unlink only an exact index path proven to have been created exclusively by this invocation. Exact path identity does not prove continuing exclusive ownership for a content-addressed name.

**Recommendation:** Define and enforce serialization/coordination for publication of the same pack name, or make cleanup prove that the final index still has the inode/link ownership created by this invocation and that no matching pack has appeared before unlinking. If exclusive ownership cannot be proved, preserve the orphan/index state and report residue. Add a concurrency/failure-injection case where a second publisher installs the matching pack before the first publisher's pack-link failure cleanup.

### 🟡 Medium — Failure matrix omits directory-fsync failure as a distinct boundary

The spec and plan correctly distinguish file `fsync` from containing-directory synchronization and call out host-crash durability as an owner/platform question. The matrix discusses crash after pack link and before directory fsync, but has no explicit ordinary-failure row for directory fsync failing after the pack name is visible. That failure has the same essential state transition as a post-publication reread failure: the pack may be process-visible, durability is uncertain, no success receipt can be returned, and deletion is unsafe.

**Recommendation:** Add a `during/after_pack_directory_fsync` boundary (and identify whether index-link directory sync is required before pack link). Specify that any sync failure after pack visibility returns the indeterminate outcome and preserves the pack; record platform-specific durability guarantees without describing the link as durable merely because the file contents were fsynced.

### 💭 Low — Requested generation-3 review JSON was absent at the specified candidate path

The supplied path `.orchestration/remaining-work/runs/H3-A05/repair-refusal-publication/independent-review-gen3.json` does not exist in candidate commit `bcbbb3b7e6c57e8e516c986bbdd2ede01d81835d` (`git show` reports the path absent). The docs consistently identify P001 as HIGH and P002 as LOW, and the source/tests independently substantiate the described issues, so this does not change the disposition. However, the review's direct validation of the historical review JSON was unavailable at the required immutable path.

## Requested topic assessment

1. **Product vs verification byte equality — soundly separated.** Product behavior is required to use the handoff projection bytes and validate its candidate; the independent oracle checks the returned commit through the real ODB and does not use the production member table as its sole expected-value source. The spec also correctly says test reread does not replace a production postcondition.
2. **Refusal and partial-B surfaces — broad and coherent.** Refs, loose objects, index, pack, candidate object IDs, inherited objects, temp ODB/scratch, and Git-visible residue are distinguished. The same-pack cleanup race above is the exception to the claimed exact-owned cleanup safety.
3. **Atomic visibility and reread — plausible with qualifications.** A fully staged index followed by a final pack hard link is a technically plausible single pack-visibility point: the two names are not jointly atomic, but an index-only state does not itself provide the packed objects. Fresh Git subprocess rereads after pack publication are sensible. The guarantees depend on same-filesystem no-clobber link semantics, supported filesystem behavior, and coordination with concurrent pack maintenance; the documents appropriately say these are assumptions to bind and test. Directory-sync failure needs the explicit matrix treatment above.
4. **Alternatives A–E and criteria — complete coverage.** Each alternative addresses leakage, success atomicity, post-publication failure, readers, pack/index order, crash windows, rollback, unrelated-object deletion risk, portability, testability, and complexity. The distinctions among B's receive-pack lifecycle, C's alternate path, D's hash-only construction, and E's ref atomicity are relevant to this operation.
5. **Crash/failure matrix and concurrent readers — nearly complete.** It covers private construction, validation, pack/index generation, real-directory staging, index publication, pre-pack, pack publication, and reread boundaries. Reader visibility is included at every row. Add the directory-sync failure boundary; include the same-pack concurrent-writer race from the high finding.
6. **Owner-decision status and GEN3 disposition — justified.** The frozen phrase “every refusal leaves no partial B” does not settle whether a complete but unreachable pack left after a failed post-publication reread is a refusal. Candidate source lines 351–352 publish then return without any real-ODB reread, substantiating P001's substance. The failure test at lines 419–454 injects on the second link but does not assert exact `.idx` then `.pack` suffix order, substantiating the described P002 gap. Neither status can be closed by documentation alone.
7. **Scope and prohibited recovery — respected by the proposed work.** The docs constrain this task to architecture analysis, prohibit destructive cleanup and broad deletion, and do not propose source/test/core/Atlas changes as current work. The conditional future plan clearly gates implementation on owner interpretation and separate authorization.

## Recommendation

Keep `CORE_INTERPRETATION_REQUIRES_OWNER_DECISION` and the no-repair hold. Before promoting this into a future repair contract, amend the publication cleanup rules and failure matrix to cover the same-pack concurrent publisher race and directory-fsync failure. Do not treat the current candidate's post-index cleanup as safe under concurrent writers until ownership or serialization is explicitly established.

**Verification/tests:** `NOT RUN` (review-only assignment; no candidate tests or verification executed).
