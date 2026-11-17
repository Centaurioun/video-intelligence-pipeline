# VIP Real Validation 01 — Execution Ledger

- Goal: `VIP/REAL-VALIDATION/01`.
- Governing objective: the owner authorization file read at Goal start.
- Canonical main start: `main = origin/main = c40a9336b86b70330fcda317155daa8f6b94dc4a` after fresh fetch.
- Execution base: PR #299 open draft head `57b01d8d13b5892f8f27aa32d17605c11b42f920`.
- H0 branch: `codex/vip-real-validation-01`.
- Primary checkout: preserved at its pre-existing dirty state; no tracked/untracked files there were changed by H0.
- Authority record: the tracked Owner authorization identified one existing alpha source. The Owner later directly confirmed rights/consent and bounded local processing; the exact retention/revocation terms and full declaration remain in a private record.
- Model record: current local SigLIP2 Base assets and the authorized runtime matched the pinned identity in private preflight. Authentic local inference was subsequently observed during indexing and fresh-process query. The model loader emitted token-ID configuration warnings; their effect on semantic quality is not established.
- Parallel lanes: S1 source authority; S2 model/runtime; S3 AC06 workflow; S4 prior query/label basis. All target independent read-only worktrees and unique memo paths; requested model `gpt-6-luna`, reasoning `medium`; effective metadata `NOT_OBSERVED` unless observable.

## Current state

- The Owner's rights/consent declaration cleared the source-use gate. The selected source identity was rechecked before processing and again after query; it remained unchanged. No other source was accessed.
- The first authenticated index attempt exposed a stale preflight semantic-space/runtime binding and was not attested. Its new private artifacts were preserved. A separate private execution binding corrected the distinction between environment identity and inference-adapter identity, then a fresh index root was used for the accepted run.
- The accepted run indexed the authorized single source into a private schema-v2 generation using authentic local SigLIP2 Base, with no skipped or failed item. Exact row, model, and source details remain private. The generation receipt verifies the source/model/generation binding and artifact set.
- An independent FFprobe audit checked source-native frame timing. The independent AC06 reviewer verified all indexed sample PTS values against that audit, checked thumbnail bytes, and verified the receipt/artifact set. It wrote and reverified an attestation; the Owner accepted that exact attestation digest before query. Exact frame counts and timebase remain private.
- A fresh OS process completed the authenticated offline query and returned bounded ranked candidates. All returned hits were attributed to the authorized source and retained source-native timing. S4 found no accepted query-specific ground truth; preliminary visual inspection also raised potential relevance concerns. Retrieval relevance is **NOT_VALIDATED**.
- A private execution binding records the accepted attestation and query used by the fresh process. Query content, its exact digest, raw ranking and path-bearing output remain outside Git.
- All source/model paths, source/weight hashes, query text, thumbnails, embeddings, receipts, attestations, commands and raw rankings remain outside Git. Public status here is sanitized.
- S1–S4 produced separate source-authority, model/runtime, AC06-workflow and query-baseline memos from isolated Luna-medium worktrees at the exact H0 base. S2, S3 and S4 were observed active concurrently; H0 verified each memo's exclusive path and sanitized contents before integration.
- S5 records a sanitized H0 summary of independent AC06 review: the reviewer verified authorization/binding, source/model/runtime identity, receipt and artifact hashes, indexed PTS against the independent FFprobe audit, and thumbnail hashes. The reviewer did not open source pixels or model weights. H0 independently ran the production attestation verifier; the Owner accepted that exact attestation digest before query. Private identities and digests remain outside Git. The reviewer identity API is not cryptographically authenticated.
- Independent S6 reviewed candidate `abbd7153cbf37255ca939bbb5128624c58cd015d` in a clean isolated worktree and returned `NEEDS WORK`: public checks were recorded against an earlier candidate, and the planned S5 public memo was missing. The S5 memo is now present and the exact-head checks must be rerun after these documentation changes. The reviewer confirmed the six-dimension boundaries and that retrieval relevance is not validated.
- Independent S6 then reviewed exact candidate `757a8216d62ed2b88c634d28b61794ad39c9cd39` in a clean isolated worktree and returned `NEEDS WORK`: the focused tests were unavailable in that review environment (`No module named pytest`), and this ledger did not state the exact-candidate outcomes. At that same candidate, H0 ran the focused tests in the Goal's project Python environment and observed `2 passed`; the other exact-candidate check results are listed below. The reviewer independently confirmed compileall, workspace verification, Gitleaks, diff check and privacy scan results; the only workspace verifier skip was the unavailable external reference-pack source/map. Review dimension assessments found no additional ranked findings.
- Independent S6 reviewed exact candidate `8252c55644e779d7671cf22238843535f9904f8c` in a clean isolated worktree and returned `NEEDS WORK` solely because this ledger still recorded checks at `757a8216d62ed2b88c634d28b61794ad39c9cd39`. The reviewer reran focused tests (`2 passed`), compileall, workspace verification, Gitleaks, diff check and privacy scan successfully at `8252`; the only workspace verifier skip was the unavailable external reference-pack source/map. It confirmed the other five review dimensions PASS with stated limits; delivery needs this ledger to identify the exact reviewed/check candidate. This commit records that evidence. Retrieval relevance remains NOT_VALIDATED.
- The H0 worktree is based on the PR #299 lineage. Local `main` and `origin/main` remain aligned; canonical main was not changed. The sanitized plan, ledger and S1–S5 lane memos are committed on the execution branch; final exact-head review, final verification, remote checkpoint and draft PR remain pending.

## Reproducible checks

At candidate `8252c55644e779d7671cf22238843535f9904f8c` (tree `4c72a44bab87187be8da635641cff12b3fcaf3b4`), focused AC06 tests passed (`2 passed` in 0.08s), compileall exited 0, workspace verification passed with one reference-pack integrity check `SKIPPED / NOT_OBSERVED`, Gitleaks found no leaks, `git diff --check` passed, and the plan/lane-memo privacy scan returned no matches. The independent reviewer reran these checks at this exact HEAD; development source authorization enforcement was reported `DISABLED_BY_OWNER`. This ledger update records exact-head results and the review disposition. The new candidate changes only this verification documentation; final applicable checks must run at the new candidate before publication.

```sh
PYTHONPATH=experiments python -m pytest -q experiments/persistent_local_index/tests/test_indexer.py::test_review_attestation_writer_requires_existing_verified_receipt experiments/persistent_local_index/tests/test_search.py::test_production_verifier_rejects_synthetic_attestation_before_embedder
python -m compileall -q experiments/persistent_local_index
bash scripts/verify-workspace.sh --mode feature-worktree --expected-head <candidate-head>
gitleaks git --log-opts='57b01d8d13b5892f8f27aa32d17605c11b42f920..<candidate-head>' --redact --no-banner
git diff --check 57b01d8d13b5892f8f27aa32d17605c11b42f920..<candidate-head>
rg -n '(^|[[:space:]`])/[A-Za-z][^[:space:]`]*|/[U]sers/|/[V]olumes/|Application[[:space:]]Support|\.[m]p4|[[:xdigit:]]{64}' docs/superpowers/plans/2026-11-17-vip-real-validation-01.md docs/agent-runs/vip-real-validation-01/lanes
```

## Hard sequence

Source-use and identity checks → local model/runtime checks → one authenticated index → independent AC06 verification/attestation → Owner accepts exact attestation digest → fresh-process authenticated natural-language query → final review/PR.

Completed sequence: source-use rights and exact source/model/runtime identity → one authenticated private index → independent AC06 receipt/artifact review and attestation → Owner acceptance of the exact attestation digest → fresh-process authenticated offline query. Final six-dimension exact-head review, final post-commit verification/push and draft PR publication remain to be completed. Keep all paths, source/model details, query text, raw media-derived artifacts and full logs outside Git.
