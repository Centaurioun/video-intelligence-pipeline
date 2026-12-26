# COMP-I02B1-R01 TDD and compatibility result addendum

**Ruling:** VIP-COMPLETION-RUL-016  
**Candidate branch:** `codex/comp-i02b1-r01`  
**Worktree:** `/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02b1-r01`

## Exact candidate and TDD evidence

The reviewed test was frozen with the original uncorrected RC03 inventory module in baseline commit `5c1f16a0f529bbc8cedeb775d79d94cb1b76a5b4`, tree `427bab94b7df7bac7b103cdf09ecfba76b1b43a0`. Its parent is the accepted I02A commit `e1f41b043b684b537605b9bd81bc954fb0f5770e`. Baseline source blob: `c089edb19ecfac76fee9d1351b2fcd38340fa29f`; reviewed test blob: `aeaef193f24c8cfa2975b4e61eedc9759087e651`. The test-only review ACCEPTed the legacy-cache case and cross-occurrence verification setup.

The one authorized RED attempt failed at the intended distinct `source_revision_id` assertion: both distinct occurrences with deliberately identical bytes, size, mtime and digest received `rev_04c6e4d5a1f05a26a38640f25d953b4e`. One test was collected; one failed; no collection errors; pytest exit 1. Evidence is preserved in `i02b1-r01-red-0001.command-record.txt`, `.stdout.txt`, and `.stderr.txt`.

After that intended RED, the narrow correction changed only `src/vip_fvs/personal_library_inventory.py`. Revision identity now serializes `[occurrence_id, digest, size, mtime_ns]` unambiguously as JSON within the existing `rev_` UUID5 domain, whose namespace is the library ID. Occurrence is resolved before deriving revisions. Cached unchanged entries recompute the new identity instead of reusing a legacy value. `verify_source_revision` uses the same occurrence-bound function. Content IDs and relocation candidate rules were not changed.

The single authorized GREEN attempt ran the full inventory test file: `16 passed`, exit 0, no failures or skips, in 0.12 seconds. Evidence is preserved in `i02b1-r01-green-0001.command-record.txt`, `.stdout.txt`, and `.stderr.txt`. No dependency was installed and no media outside generated test fixtures was accessed.

Corrected candidate HEAD is `6aaf7820802f4a2702795a3d8620455f5148736d`, tree `cd2967652b8f47d9d973a7c3d736f9f2a2cf649c`, parent baseline `5c1f16a0f529bbc8cedeb775d79d94cb1b76a5b4`. It contains exactly the two authorized paths; the final commit changes only the source module. Test blob remains `aeaef193f24c8cfa2975b4e61eedc9759087e651`; corrected source blob is recorded by the candidate commit. Independent final candidate and receipt review is pending.

## Read-only compatibility map

On exact RC03 source revision `24a2211ccfd5e75fc782b35914f704fd3ca90d47`, targeted source inspection of `experiments/persistent_local_index/video_persistence.py` found:

- Declared inventory and expected occurrence bindings carry `occurrence_id` and `source_revision_id` together; validation compares the binding revision with its declared inventory entry.
- Temporal binding digests include both IDs, so changing a revision ID changes binding evidence.
- The immutable video generation manifest commits generation/policy/space identity and declared inventory/coverage digests. Video generation/revision IDs are a separate identity domain; no derivation from the personal inventory revision was observed in this seam.
- Persistent admitted video records retain occurrence/revision bindings in SQLite and admitted snapshots transport declared inventory plus occurrence bindings. This is persistence and transport/validation of opaque IDs, not personal inventory revision derivation.
- The code requires exact manifest, seal, admission, database and vector commitments when reading admitted generations. No automatic translation of personal inventory revision IDs was observed.

The main checkout's current FVS source-adapter/CLI paths also carry opaque revision IDs in authorization, source bindings, persisted source snapshots and evidence manifests, but these use other caller-supplied or policy-scoped revision domains. No direct caller from `personal_library_inventory` into these flows was established by this bounded inspection. Desktop/MCP activation and any populated legacy reference state remain `NOT_OBSERVED`. Existing persistent population, any saved reference affected in practice, and migration requirements therefore remain unmeasured. This mapping does not authorize migration, reindexing, public activation or integration.
