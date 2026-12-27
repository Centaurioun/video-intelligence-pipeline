# R06-D CodeScene disposition

**Campaign:** `VIP-CODEX-PRODUCT-COMPLETION-02`
**PR candidate:** `38b2e5b71f5f95cff3d850cf1c9b81d08d88b29b`
**Check run:** `160891380135`, CodeScene Code Health Review (main)
**Result:** `FAIL`
**Analysis:** [CodeScene delta 9071954](https://codescene.io/projects/86915/delta/results/9071954)

## Returned quality-gate evidence

The GitHub check diagnostics for the exact PR head report these failed gates:

- **Prevent hotspot decline:** five hotspots declined. `src/vip_fvs/cli.py` 3.70 → 2.07 (5 rules); `experiments/persistent_local_index/search.py` 2.84 → 2.16 (3); `src/vip_fvs/multi_source_index.py` 5.52 → 4.94 (3); `src/vip_fvs/real_source_service.py` 6.92 → 6.43 (2); and `src/vip_fvs/multi_source_lifecycle.py` 8.54 → 8.31 (1).
- **New code is healthy:** the diagnostic summary labels 174 files as “new files” with Code Health below 10.00. The returned summary does not expose the metric’s exact comparison scope or baseline, so campaign attribution is not established. The changed unit test file `tests/vip_fvs/unit/test_personal_local_retrieval_capability.py` is listed at 7.24 with five file rules. The branch adds 1,067 lines to this file relative to the PR base.
- **Critical rules:** 105 files are reported with Bumpy Road Ahead, Deep, Nested Complexity, Low Cohesion or Brain Method findings.
- **Advisory rules:** 186 files are reported with Complex Method, Complex Conditional, overall complexity, duplication, Large Method and other advisory findings.
- **Supervised goals:** five supervised files have findings in the hotspot rule set.

One quality gate passed. The CodeScene check itself remains failed. These counts are not proof of a behavioral regression, but the hotspot declines and large number of violations are material quality findings and cannot be waved away as inherited debt.

## R05-A `_copy_c11_generation_fixture`

R05-A changed the fixture in commit `24e2966c8018ce6e58ffc771f3ea2571c6c879eb`, splitting the original fixture responsibilities into helper functions. In the current candidate, `_copy_c11_generation_fixture` is a short dispatcher and the CodeScene check summary does not name this function as a method-level violation. The enclosing file is still listed for file-level health rules. This is evidence that the specific Large Method was likely resolved, but the detail page needed to verify the method-level disposition was not accessible through the available web retrieval. Record the exact CodeScene status for that helper as **not independently confirmed**; do not infer the whole file is healthy.

## Candidate attribution and limitation

All five declined hotspot files are changed in the branch relative to canonical main, so the reported declines are candidate-attributable for this review and require individual inspection before any refactor decision. The diagnostic summary names a complex method in `search.py`, `index_multi_source_manifest` in `multi_source_index.py`, `resume_multi_source_reconciliation` in `real_source_service.py`, and `reconcile_multi_source_manifests` in `multi_source_lifecycle.py`; `cli.py` has five hotspot rules, including the module-level function-count rule. The check summary does not provide a bounded per-line diff attribution for every rule.

The CodeScene details URL could not be opened by the available web retrieval, and GitHub check annotations were empty. The connected check-diagnostics response did provide the quality-gate summary above, but not enough evidence to independently confirm every function-level finding or establish whether each decline was introduced by a particular PR commit. No suppression or CodeScene setting was changed. No repository-wide refactor is justified by this summary alone.

**Disposition:** R06-D remains open. Keep the exact failed check attached to the candidate; investigate changed hotspot functions only when a specific material defect and bounded fix are established. The R05-A helper’s specific Large Method objective is likely resolved at source level, while its CodeScene confirmation remains `NOT_OBSERVED`.
