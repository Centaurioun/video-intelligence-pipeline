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
- [x] S1 checked current tracked authorization and source-use records before source access. The Owner then authorized only read-only local identification and integrity checks; source-use rights/consent remain a separate execution gate.
- [ ] S2 inspects the current SigLIP2 profile and local asset/runtime identity without constructing a model session or running inference; it records only sanitized match status in Git.
- [ ] S3 traces the current index → receipt → independent attestation → digest-gated query path and runs only appropriate synthetic tests; it does not access the real source or model assets.
- [ ] S4 examines the historical query/anchor evaluation contract and existing operator instructions; it does not access the source, model, private artifacts or thumbnails.
- [ ] H0 verifies exact-base handoffs and memo contents before admitting their conclusions.

### Task 2: Exact private preflight

**Files:**
- Modify: private local run record outside the repository (source/model/runtime/index paths and full commands remain private).
- Public summary: `docs/agent-runs/vip-real-validation-01/ledger.md` (sanitized evidence only).

- [x] Reconcile S1 against the new Owner instruction. Read-only identity and integrity checks are authorized; actual media processing remains gated on an Owner rights/consent declaration.
- [x] Read the source path only from the existing Owner artifact; stream-hash the current file and compare exact SHA-256 and byte count. Record exact values privately; publish only MATCH.
- [x] Verify the local SigLIP2 model profile, frozen revision, model weight digest, required processor assets and runtime versions. No model load or inference.
- [x] Confirm the selected MPS device is available without fallback; create new private empty index/output roots after collision checks.
- [x] Verify FFmpeg/FFprobe binary identities and record offline invocation settings. No frame decode or sampling was performed.
- [ ] Obtain Owner confirmation of rights basis, authority, consent or other permitted basis for depicted people/performers, retention limit and revocation condition before any decode, sample, embedding, index or query operation.

### Task 3: Supported single-source authenticated index

**Files:**
- Product implementation is owned by the existing CLI and indexer; code changes are not admitted unless a specific defect is demonstrated and given an exclusive TDD writer lane.
- All index artifacts, source snapshots, thumbnails, SQLite data, receipts and logs: private local output only.

- [ ] Run `python -m persistent_local_index.cli index` once for the authorized source using the verified local SigLIP2 profile, explicit device, new private index root, and `VIP/REAL-VALIDATION/01` execution reference. Set offline flags. The exact arguments and stdout are retained only in the private run record.
- [ ] Require exactly one discovered source, successful source snapshot, zero failed items, authentic schema-v2 generation, loader-issued model session, expected semantic space and source immutability.
- [ ] Verify source count, row count/range, vector geometry, manifest, DB state, thumbnail artifact set and generation receipt. Record source-native PTS/timebase facts separately from semantic timestamps.
- [ ] Confirm the original source hash is unchanged and no previous index path or generation was modified.

### Task 4: Independent AC06 verification and artifact preparation

**Files:**
- Write owner E: `docs/agent-runs/vip-real-validation-01/lanes/S5-ac06-review.md`
- Private artifacts: immutable generation receipt and attestation under the new private generation root.

- [ ] Dispatch an independent read-only reviewer on the exact indexed generation and receipt digest. The reviewer recomputes receipt/artifact digests, verifies model/source/generation binding and confirms no source, model, index or output mutation; all media/model paths remain private.
- [ ] If the review passes, have that reviewer produce the AC06 generation review attestation bound to the exact receipt and artifact revision. Do not let H0 self-assert independent review.
- [ ] Independently verify the resulting attestation bytes and digest. Record a sanitized Owner decision packet containing exact candidate SHA, attestation digest, scope, verdict and explicit limitations.
- [ ] Stop before authenticated query. Ask the Owner to accept this exact AC06 attestation digest; do not label the Goal complete while acceptance is pending.

### Task 5: Authenticated fresh-process retrieval after Owner acceptance

**Files:**
- Private query result and execution logs outside Git.
- Public summary: `docs/agent-runs/vip-real-validation-01/ledger.md`.

- [ ] After the Owner's explicit acceptance of the exact digest, run `python -m persistent_local_index.cli query` in a new OS process with the same verified local model/profile/device, the accepted generation attestation SHA-256, one previously documented natural-language query, and bounded top-k.
- [ ] Require AC06 verification to succeed before text-model construction; require exact generation/space identity and expected source-only attribution. Keep query text and raw ranking private.
- [ ] Record ranked POINTs with integer PTS, positive rational timebase, row identity and source digest. Never represent them as exact cuts.
- [ ] Compare results with the historical labeled anchor only if S4 confirms the label/query contract is valid for this unchanged source; otherwise report the observed ranking without fabricated quality claims.

### Task 6: Final independent verification and handoff

**Files:**
- Write owner F: `docs/agent-runs/vip-real-validation-01/lanes/S6-final-review.md`
- Modify: `docs/agent-runs/vip-real-validation-01/ledger.md`.

- [ ] Run an independent exact-head review of source-code delta and sanitized evidence, with six dimensions: user value, reuse, concurrency/dependencies, adversarial correctness, authority/privacy, delivery.
- [ ] Run fresh focused acceptance commands, py_compile, privacy scan, secret scan, `git diff --check`, workspace verifier and final canonical-main/execution-branch fetch comparison.
- [ ] Report exact source/model/index/attestation/query identities to the Owner in the private handoff, and include only sanitized, consent-compatible evidence in the draft PR.
- [ ] Publish a new draft PR based on PR #299 only after all public paths pass privacy review. Never merge canonical main.
