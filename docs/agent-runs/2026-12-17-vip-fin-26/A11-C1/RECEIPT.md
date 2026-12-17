# VIP-FIN-26 A11-C1 producer snapshot identity binding receipt

- Assignment: VIP-RUL-186 A11-C1, producer-owned expected source digest and selected stream binding.
- Base: `e0fd7d610740ac7a90ac6716d4100f9b51e2e221` (A11 candidate preserved separately).
- Branch: `codex/vipfin26-a11-c1-20261217`.
- Worktree: `/Users/yusuf/.codex/worktrees/vipfin26-a11-c1-20261217/video-intelligence-pipeline`.
- Exclusive paths: `experiments/persistent_local_index/indexer.py`; `experiments/persistent_local_index/tests/test_indexer.py`; `src/vip_fvs/semantic_index.py`; `src/vip_fvs/multi_source_index.py`; `tests/vip_fvs/integration/test_multi_source_indexing.py`; this receipt.

## Change

The persistent producer accepts optional expected snapshot digest and selected stream identity. It verifies digest immediately after its existing single snapshot acquisition, before completed-object reuse; probes the requested stream from that snapshot; and passes that stream into sampling. Any mismatch returns a per-source failure before reuse, sample, embedding, or source-location association. The multi-source caller passes the manifest identity only to the concrete persistent producer; other injected engines retain their existing call shape. The earlier separate stream probe of the mutable locator was removed. Existing callers without identity arguments keep their prior behavior. The original source is never rewritten and there is no additional media copy.

## Verification

- `experiments/persistent_local_index/tests/test_indexer.py`: `30 passed`.
- `tests/vip_fvs/integration/test_multi_source_indexing.py`: `19 passed`.
- `git diff --check`: clean.
- Generated regression cases verify digest mismatch before probing; stream mismatch before sampling; no COMPLETE object or location association is created; source bytes remain unchanged.

No real media, model/provider, archive, operational, or production activity occurred. Independent exact-candidate review is pending. No publication or main integration.
