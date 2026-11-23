# Warnings and run gaps

## Original-run warning (verbatim from `phase-a/index-attempt.json` stderr)

```text
[transformers] Model config: bos_token_id must be `None` or an integer within the vocabulary (between 0 and 31999), got 49406. This may result in unexpected behavior.
[transformers] Model config: eos_token_id must be `None` or an integer within the vocabulary (between 0 and 31999), got 49407. This may result in unexpected behavior.
```

- **Classification:** `UNRESOLVED_RUNTIME_CONTRACT`. The warning appears alongside successful CPU/MPS inference and indexing; it proves neither model failure nor correct text-token semantics in this run.
- The authentic-session requirements retain the tokenizer/special-token discrepancy as unresolved. A repository investigation on Transformers 5.21.0 argued that this warning was a config-validation artifact; that historical analysis does not establish behavior for this run's Transformers 5.17.0 runtime.
- The phase-B and phase-C command outputs also displayed this warning pair during model loading, but their raw stderr was not saved in the local run files. They are session-observed, not preserved raw logs.
- Initial failed provenance attempts are preserved as partial artifacts and were recorded in the execution session (`PRODUCER_SOURCE_REVISION_UNAVAILABLE` for the archive-only source tree; malformed inherited `GIT_CONFIG_*` for the worktree subprocess). Complete raw terminal logs are not present.
- Resource peaks, exact phase-B/phase-C durations, and per-stage exit codes are marked unobserved where saved run files lack them.

## Existing repository analysis

- [Tokenizer and runtime reconciliation](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d1b4c0f54f5e70d2964d78c942396009f089daea/docs/agent-runs/vip-retrieval-quality-01/TOKENIZER_AND_RUNTIME_RECONCILIATION.md)
- [Y1 root-cause investigation](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d1b4c0f54f5e70d2964d78c942396009f089daea/docs/experiments/video-retrieval-evidence/2026-11-15-three-track/01_Y1_ROOT_CAUSE_INVESTIGATION.md)

These are historical investigations from different Transformers/checkpoint contexts and do not supersede this run's warning record.
