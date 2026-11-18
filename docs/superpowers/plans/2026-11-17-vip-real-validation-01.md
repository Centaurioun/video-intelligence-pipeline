# VIP Real Validation 01 — Single-Video SigLIP2 Base Plan

> **For H0 and assigned workers:** Use `superpowers:executing-plans` for H0's ordered validation sequence, `superpowers:dispatching-parallel-agents` for independent preparation/review lanes, and `superpowers:test-driven-development` for any behavior change. H0 owns the canonical execution branch and integration; workers use isolated Luna-medium lanes and disjoint memo paths.

**Goal:** Produce one locally executed, source-bound SigLIP2 Base validation with an independently reviewed AC06 artifact, Owner acceptance bound to the exact attestation digest, and authenticated fresh-process retrieval.

**Architecture:** Reuse the accepted local persistent index and AC06 implementation from PRs #291, #293, #298, and #299. Verify the existing Owner source-use record and current local source/model/runtime identities before accessing media bytes; write the new generation only into a new private local index root; keep all path-bearing run evidence and media-derived artifacts outside Git. Indexing produces a content-addressed receipt; an independent verifier checks the receipt and artifact bytes; H0 requests Owner acceptance of the exact attestation digest; authenticated query runs only after that acceptance.

**Tech Stack:** Python 3.14 project runtime, `persistent_local_index` authentic SigLIP2 Base CLI, FFmpeg/FFprobe, local SQLite/vector persistence, Gate-3 source-native PTS verification, AC06 generation receipts and review attestations.

**Spec:** Owner authorization VIP/REAL-VALIDATION/01, supplied in the active Goal.

## Global Constraints

- Base: PR #299 head `57b01d8d13b5892f8f27aa32d17605c11b42f920`; local `main` and `origin/main` both `c40a9336b86b70330fcda317155daa8f6b94dc4a` at start.
- One source only, selected from existing Owner-authorized information; verify exact current source digest and permitted use before probe/decode/sample/index/retrieval.
- Use only the already-local authentic `google/siglip2-base-patch16-224` asset after exact local revision, weights, processor, runtime and device checks. Never download model assets or call a provider.
- Preserve original source and every pre-existing index. Use a new, collision-checked private index/output root and one unique attempt identity.
- Preserve integer source-native PTS and positive rational timebase. A semantic POINT is not an edit interval or cut boundary.
- Keep private source/model paths, media/query content, thumbnails, generated embeddings, full logs and raw output outside GitHub. Public receipts disclose only sanitized status and permitted digests.
- No bulk/archive processing, model acquisition, provider/cloud inference, production export, Gate promotion, destructive cleanup or canonical-main merge.
- Set supported local-only runtime flags before loading assets. Stop on any unexpected egress, identity mismatch, source mutation, PTS ambiguity, artifact verification error or output-root escape.
- Do not run the authenticated fresh-process query until the Owner accepts the exact verified AC06 attestation digest.

## Review Focus

1. Source authorization does not prove current byte identity; compare the exact current file hash and byte count with the existing Owner artifact before source processing.
2. The previous local source authorization and the new SigLIP2 goal have different model identities; reuse its source grant only, and verify the new model independently.
3. Existing index roots and prior receipts must remain untouched; fail if the chosen new index root already exists or overlaps a source/index root.
4. A schema-v2 authenticated generation requires the loader-issued session, exact model-space identity and execution-authorization reference; never use fake embedding or a synthetic receipt.
5. Probe/PTS disagreement, missing timestamps or duplicate/ambiguous source PTS must remain unresolved and stop exact temporal claims.
6. An AC06 attestation is not Owner acceptance; request acceptance for its exact digest, then bind the later fresh-process query to that digest.

## Execution Tasks

### Task 1: Parallel read-only readiness lanes

**Files:**
- Write owner A: `docs/agent-runs/vip-real-validation-01/lanes/S1-source-authority.md`
- Write owner B: `docs/agent-runs/vip-real-validation-01/lanes/S2-model-runtime.md`
- Write owner C: `docs/agent-runs/vip-real-validation-01/lanes/S3-ac06-workflow.md`
- Write owner D: `docs/agent-runs/vip-real-validation-01/lanes/S4-query-baseline.md`

- [ ] Dispatch the four read-only tasks concurrently from this exact base using isolated Luna-medium worktrees.
- [x] S1 checked current tracked authorization and source-use records before source access. The Owner later confirmed rights, participant consent, local processing, retention and revocation terms before media processing.
- [x] S2 reviewed the tracked SigLIP2 profile/loader contract and wrote sanitized findings. H0 preflight and the independent AC06 review separately verified the actual authorized asset/runtime identities; no static memo is treated as runtime evidence.
- [x] S3 traced the index → receipt → independent attestation → digest-gated query path using source and synthetic tests only; it did not access the real source or model assets. H0 ran two focused synthetic attestation-gating tests.
- [x] S4 examined the historical query/anchor evaluation contract and operator instructions without accessing the source, model, private artifacts or thumbnails. It found no valid exact query-to-label anchor for this run.
- [x] H0 verified exact-base handoffs, exclusive memo paths, sanitized contents and final dispositions before admitting conclusions.

### Task 2: Exact private preflight

**Files:**
- Modify: private local run record outside the repository (source/model/runtime/index paths and full commands remain private).
- Public summary: `docs/agent-runs/vip-real-validation-01/ledger.md` (sanitized evidence only).

- [x] Reconcile S1 against the new Owner instruction. Read-only identity and integrity checks are authorized; actual media processing remains gated on an Owner rights/consent declaration.
- [x] Read the source path only from the existing Owner artifact; stream-hash the current file and compare exact SHA-256 and byte count. Record exact values privately; publish only MATCH.
- [x] Verify the local SigLIP2 model profile, frozen revision, model weight digest, required processor assets and runtime versions. No model load or inference.
- [x] Confirm the selected MPS device is available without fallback; create new private empty index/output roots after collision checks.
- [x] Verify FFmpeg/FFprobe binary identities and record offline invocation settings. No frame decode or sampling was performed.
- [x] Obtain Owner confirmation of rights basis, authority, consent or other permitted basis for depicted people/performers, retention limit and revocation condition before any decode, sample, embedding, index or query operation.

### Task 3: Supported single-source authenticated index

**Files:**
- Product implementation is owned by the existing CLI and indexer; code changes are not admitted unless a specific defect is demonstrated and given an exclusive TDD writer lane.
- All index artifacts, source snapshots, thumbnails, SQLite data, receipts and logs: private local output only.

- [x] Run the authorized single-source CLI with offline flags and a private execution-authorization reference. The first run's stale identity binding was preserved as a non-attested attempt; a corrected private binding and fresh index root were used for the accepted run. Full commands and output remain private.
- [x] Require exactly one discovered source, successful source snapshot, zero failed items, authentic schema-v2 generation, loader-issued model session, matching corrected semantic-space binding and source immutability.
- [x] Verify source count, row count/range, vector geometry, manifest, DB state, thumbnail artifact set and generation receipt. An independent source-native PTS audit was compared to all indexed sample PTS values.
- [x] Confirm the original source hash is unchanged and no pre-existing index path or generation was modified.

### Task 4: Independent AC06 verification and artifact preparation

**Files:**
- Write owner E: `docs/agent-runs/vip-real-validation-01/lanes/S5-ac06-review.md`
- Private artifacts: immutable generation receipt and attestation under the new private generation root.

- [x] Dispatch an independent read-only reviewer on the exact indexed generation and receipt digest. The reviewer recomputed receipt/artifact digests, verified model/source/generation binding and confirmed the source and model weights were not opened in review; all paths remain private.
- [x] The independent reviewer produced the AC06 generation review attestation bound to the exact receipt and artifact revision.
- [x] H0 independently verified the resulting attestation bytes and digest; the sanitized owner decision is reflected in the local run evidence and ledger.
- [x] Stop before authenticated query until Owner acceptance of the exact AC06 attestation digest. The Owner accepted that digest before query.

### Task 5: Authenticated fresh-process retrieval after Owner acceptance

**Files:**
- Private query result and execution logs outside Git.
- Public summary: `docs/agent-runs/vip-real-validation-01/ledger.md`.

- [x] After Owner acceptance of the exact digest, run the query in a new OS process with the verified local model/profile/device, accepted generation attestation, recorded query and bounded top-k. The private command, stdout and stderr are retained locally.
- [x] AC06 verification succeeded before text-model construction; the query used the attested generation/space and all five hits resolve to the single authorized source. Query text and raw ranking remain private.
- [x] The private result records ranked POINTs with integer PTS, positive rational timebase, row identity and source digest. These results are not exact cuts.
- [x] S4 found no accepted query-specific ground truth for this run, and preliminary visual inspection raised potential relevance concerns. Retrieval relevance is **NOT_VALIDATED**; no quality claim is made.

### Task 6: Final independent verification and handoff

**Files:**
- Write owner F: `docs/agent-runs/vip-real-validation-01/lanes/S6-final-review.md`
- Modify: `docs/agent-runs/vip-real-validation-01/ledger.md`.

- [x] Independent exact-head review completed for candidate `9885c6d8ddd0b739ae83669762770407683535c0` in a verified clean isolated worktree. Its NEEDS WORK disposition identified stale pending-status text in the handoff; the ledger now records that finding and its bounded repair. A fresh review is required for the follow-up candidate.
- [ ] Run focused acceptance tests, Python compileall, candidate privacy scan, candidate-range Gitleaks, `git diff --check`, and workspace verifier against the follow-up committed candidate. The verifier's existing external-reference integrity check may remain `SKIPPED / NOT_OBSERVED` in an isolated worktree; report that limitation and retain the exact results in the final PR description.
- [x] After the `9885c6d8ddd0b739ae83669762770407683535c0` candidate push, fetch and compare canonical main and the execution branch: local and remote execution branch matched, as did local and remote main. The follow-up candidate must be synchronized again before publication; do not merge canonical main.
- [ ] Report exact source/model/index/attestation/query identities to the Owner in the private handoff, and include only sanitized, consent-compatible evidence in the draft PR.
- [ ] Publish a new draft PR based on PR #299 only after all public paths pass privacy review. Never merge canonical main.
