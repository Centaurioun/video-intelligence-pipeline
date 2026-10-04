# Task15 Lane D Independent Review

**Task:** `PERSISTENT-INDEXER-LEDGER-TASK15-LANE-D-INDEPENDENT-REVIEW`
**Review mode:** Independent, read-only; no product/test edits
**Review time:** 2026-10-04 23:53 UTC
**Candidate:** `e841275ed236604273793321c042ac859cc3aed0` (tree `abbc6ce9b9c1e1ed6218baa1c55cefdcc08a6e6e`)
**Controller:** `2f7599a6bf5aa8e4b2dc8f1b4fc32822b3959023` (tree `f65191d45fd00d0095f2d0ee2baf9d107267425f`)
**Protocol:** `cd774f142b61fd066f037cb944540ec1b5b1aedd` (tree `8817094337d5a45a3c48db251c05db437a544f26`)
**Disposition:** `TASK15_LANE_D_REVIEW_FINDINGS`

## Binding and method

At review start, after `git fetch --prune origin`, `integration/h3-c02-p008-verified-adoption-20261005` and its origin tracking ref resolved to the required controller SHA/tree above. Candidate, controller, and protocol commit/tree pairs were resolved directly from Git objects. Local `main` and `origin/main` were equal at `0f5b2c22965870578a4f57bd5fdcf84569c07a89`. The source checkout's unrelated dirty/untracked state was preserved; review work and outputs were isolated in a worktree based on the exact candidate.

The candidate diff contains only `scripts/remaining_work_contracts.py` and `tests/scripts/test_remaining_work_contracts.py`. This review inspected the patch, its surrounding ledger validation, the ledger schema, the exact pinned controller Atlas/registry/C03 records, the C02 adoption evidence in that controller, and the Task15 protocol amendment. No tests or product commands were run. The review cross-check found no additional candidate-code defect.

## Review matrix

| Attack surface | Review result |
|---|---|
| Ledger provenance and immutable candidate/source evidence | Candidate leaves the existing SHA/tree/blob and dependency-evidence checks unchanged. No defect found in this patch. |
| Ordered-transition immutability and sequence semantics | The patch now rejects persisted snapshot sequence values that are not JSON integers before predecessor-sequence comparison. It also rejects non-integer historical edge ordinals before prefix equality. |
| Boolean/integer parity and schema/runtime parity | The guard uses `_is_json_integer`, which excludes Python booleans. The added regression injects `true` into historical `sequence` and `ordinal`, recomputes the digest, asserts schema rejection, and expects runtime `ledger_history_rewrite`. |
| Historical Batch authentication vs current state | The Task15 amendment requires immutable launch-snapshot and generated-candidate commit/tree/blob authentication for Batches 001, 002, and 006. This review did not run those historical verifications; current refusals cannot stand in for them. No weakening is introduced by this candidate. |
| Historical/current separation; verifier/preflight source binding | Candidate does not change verifier/preflight wiring. The amendment's requirement to bind the invocation source and relevant helper blobs remains applicable. |
| `EXPECTED_FAIL_CLOSED` adjudication and stale packets | Candidate does not alter the amended rule requiring each refusal's exact current reason to be corroborated by Atlas and the relevant overlay/materialized-base object identity. A refusal alone is insufficient. |
| No V2/V3 downgrade or mutable branch authority | Candidate does not alter registry/ledger tip checks or historical-reference validation. The ledger contract uses commit SHAs and object/blob evidence for the indexer transition; mutable branch names are not introduced by this patch. |
| Current Atlas/C03/registry coherence | **Finding F-01.** Pinned controller state conflicts with its own C02 adoption record; details below. C03 remains `DIRTY_BY_CONTRACT_DELTA`, and the registry is at the V2 fingerprint `8400a3fb52945a539995b041f72f1c1370f64d40`. |

## Findings

### F-01 — C02 adoption receipt is not reflected in the pinned Atlas

**Severity:** High / Task15-blocking state-integrity finding
**Evidence:** In the exact controller tree, `.orchestration/remaining-work/runs/H3-C02/controller-adoption-p008-verified-20261005.json` records `C02_VERIFIED_ADOPTED`, candidate `44a7d4d931d5219efc781f8da54fab850ba8bcc1`, verification `VERIFIED_PASS`, and says the controller state was set to `VERIFIED` (lines 4, 7, 13, 47). The same controller's `.orchestration/remaining-work/atlas/atlas.json` still records H3-C02 as `VERIFY_READY` with candidate `33cfc22825970c1839e118a6f5769b593587245c` (lines 1433–1441). Its H3-C03 record is `DIRTY_BY_CONTRACT_DELTA` and has no candidate generation, consistent with the separate C03 reconciliation note; the registry remains at the V2 indexer fingerprint.

This conflicts with the supplied current-state assertion that C02 is VERIFIED at `44a7d4d…`. Task15's current Atlas/C03/registry coherence check cannot treat the receipt as equivalent to the Atlas state or make a pass claim from this snapshot. The exact controller anchor is binding for this review, so the mismatch is a finding rather than an assumed later update.

**Remediation owner:** Owner of current controller/Atlas reconciliation (Task15 aggregation/controller owner). Update only under the applicable controller authority, then bind a new exact controller SHA/tree and rerun Task15's current Atlas verifier and former Batch-006 preflight adjudications. The candidate/parity patch author is not the owner of this state discrepancy.

**Required disposition:** Keep Task15 aggregation open until the C02 Atlas entry and its adoption evidence agree at one exact controller snapshot. Do not classify any resulting refusal as `EXPECTED_FAIL_CLOSED` solely from its reason text.

## Checks and limits

- Candidate/tree, controller/tree, and protocol/tree bindings were confirmed from Git objects.
- Patch review and targeted source/schema inspection completed; no test suite was run.
- Historical Batch-001/002/006 authentication and Task15 verifier/preflight execution are not certified by this read-only code review. The required workspace verifier ran and failed on two repository-level conditions: this review branch is not `main`, and reference-pack source/map integrity is `INPUT_NOT_AVAILABLE`. The staged high-confidence secret scan returned no matches.
- No source or test files were modified. The only intended writes are this review and its two binding/receipt JSON artifacts.
