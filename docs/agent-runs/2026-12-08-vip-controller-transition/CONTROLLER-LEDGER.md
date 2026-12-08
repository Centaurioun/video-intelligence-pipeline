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

- P3-D base candidate `d71ef2679b17b9b038704109d6ce132a826ba1ff` (tree `d8263b632476e3784325315a36886900fe751a17`) is signed and pushed on `codex/vip07-p3d-qualification-125a`. Independent review found two gaps. The repair delta is frozen for review in `/Users/yusuf/.codex/worktrees/482c/video-intelligence-pipeline`, branch `codex/vip07-p3d-qualification-repair-20261208`, still based at `d71ef267`; exact test SHA-256 `1899d683651ed47081fc4284d22cf5289fa08421d92f6d63500d5496611643fd`, receipt SHA-256 `82bd17fabcf1581675785aa59712574a956d36cb8b18378c250536cc233a6cb2`. The authorized eight-module set reports 137 passed; fresh independent review is pending. Ruling 127 verbatim text remains `NOT_OBSERVED` in the checkout/handoff.
- P6-T1 is accepted after independent `READY_FOR_P6_T1_ADJUDICATION` review and durably checkpointed as signed commit `6f06891021dae97d4144a0352678947fd1cce8a5` on `codex/vip07-p6-t1-r119`; parent `68a3ce9e83acf92f0414b6e5f939663c43a7e224`; workspace verification passed with one external-reference check `SKIPPED / NOT_OBSERVED`, source-authorization enforcement `DISABLED_BY_OWNER`, and no tracked secret matches. The reviewer did not rerun tests; its disposition relied on worker-reported 5 baseline-derived RED failures, 18 selected passes, and 67 owning-unit passes. Chronological TDD RED remains `NOT_OBSERVED`.
- P6-T2 is released per Ruling 128 and active on branch `codex/vip07-p6-t2-r119`, based on the exact accepted T1 commit `6f06891021dae97d4144a0352678947fd1cce8a5`; its sole source/test ownership is `eval_partitions.py` and `test_eval_partitions.py` plus its unique receipt. Ruling 119 §2.2 assigns partition-derived asset/source-occurrence-to-movement crosswalk verification to T2; T1 remains untouched.

## Scope limits

No integration, canonical-main mutation, P4/P5-VIDEO implementation, T4, real archive/model/provider work, or Gate promotion is authorized by this ledger.
