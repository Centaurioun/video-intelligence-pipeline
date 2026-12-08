# VIP Controller Transition Ledger — 2026-12-08

## Binding decisions

- Ruling 123 resolved the P3-C projection contract; Ruling 127 independently verified and accepted it; Ruling 129 confirms it is closed and must not be reopened. The authoritative P3-C checkpoint is `e05cdbb24edd4c3639b1c7524ff05aae87014a40`.
- Accepted P3-C public projection: `query_provenance.reference_id` only; `query_media_sha256` top-level and nested; `query_provenance.ordered_reference_media_sha256` only; no separate `primary_file_sha256` field. No P3-C source change is authorized for the reported conflict.
- Ruling 128 keeps P3-D/E qualification and P6-T1/T2 frontiers active in parallel. Engineering integration and canonical-main mutation remain held.

## P3-C stale-base reconciliation

- Quarantined writer worktree: `/Users/yusuf/.codex/worktrees/1c20/video-intelligence-pipeline`, branch `codex/vip07-p3c-serving-109a`, committed HEAD `a67f6a278df59147204371941fc40afe70a51198`, tree `0a079454593b36b0f7ed8317b6e6f89578bf4c9a`.
- Its two dirty paths are `src/vip_fvs/video_serving.py` and `tests/vip_fvs/unit/test_video_serving.py`. Working-file SHA-256 values are `e4465dd23858215a0741e4b5d0a7849897e9a123b0dd47f98068c9867bce2857` and `2e7d8b230f1374c307c15a29b9f44145f067e72d92601270ea69fea8c4872881`; combined binary diff SHA-256 is `3e221127325122198c74b0154a8393f7e97bf63ab65aea5c18fe177ca9508bd3`.
- HEAD `a67f6a27` is an ancestor of accepted P3-C `e05cdbb2` through `71359b601ad278fab1f12df9b9a582d9bd019ec6`; the dirty candidate therefore lacks later accepted checkpoint changes. The accepted checkout `/Users/yusuf/.codex/worktrees/0630/video-intelligence-pipeline` is clean at `e05cdbb2` and has different source/test file hashes. Detached review checkout `/Users/yusuf/.codex/worktrees/0a4d/video-intelligence-pipeline` is at `71359b60` and also has distinct files.
- No test has run after the latest projection edits. Imported-module provenance for those edits is `NOT_OBSERVED`. Preserve the dirty candidate and worktree; do not edit, test, commit, or treat it as a candidate for the already accepted P3-C checkpoint.

## Active lane checkpoints

- P3-D qualification candidate `d71ef2679b17b9b038704109d6ce132a826ba1ff` (tree `d8263b632476e3784325315a36886900fe751a17`) is signed and pushed on `codex/vip07-p3d-qualification-125a`; exact-HEAD independent review is pending. Its prior authorized compatibility run reported 135 passed; workspace verification passed with one external-reference check `SKIPPED / NOT_OBSERVED`, source-authorization enforcement `DISABLED_BY_OWNER`, and no tracked secret matches.
- P6-T1 remediation remains on its assigned worktree and two owned paths pending final immutable handoff and independent review. Do not release T2 until T1 is accepted and durably checkpointed.

## Scope limits

No integration, canonical-main mutation, P4/P5-VIDEO implementation, T4, real archive/model/provider work, or Gate promotion is authorized by this ledger.
