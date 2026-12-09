# R195 Persistent Runtime Foundation Receipt

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`
- Owner directive: R195-C
- Architect release: R195-D — `PHASES_2_TO_4_AUTHORIZED`
- Result: `READY_FOR_R195_PERSISTENT_RUNTIME_ADJUDICATION`
- Execution branch: `codex/vip07-r193-runtime-readiness-20261209`
- Parent/base: `0afee4a10c706405293d27984042872e75ce3fd0`; initial tree `3e55ee95ab933025081dc496f317d1561efe7982`
- Canonical main/origin main observed: `8b726fdb38835b808deddf6a654b22575abb3889`
- Authorized recovery engineering ref observed: `007c25186501ae9e0d047733686315e66c1deced`
- Writable repository scope used: `docs/agent-runs/2026-12-09-r193-runtime-readiness/`
- Report: `R195_PERSISTENT_RUNTIME_REPORT.md`
- Portable artifact/runtime manifest: `R195_RESOURCE_MANIFEST.json`

## Verified result

- Native model: `google/embeddinggemma-2@f9972ac22e696a105c482202646979e33e4b5a1e`, twelve files match historical P1.3 observed file digests and canonical inventory commitment `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`.
- Four verified files reused from the supplied ONNX directory; eight exact pinned files acquired through official Hugging Face revision paths. The ONNX Q4 resource remains a separately registered asset, not a VIP serving route.
- Runtime: CPython 3.13.18 / Darwin arm64; selected 48-package uv lock SHA-256 `e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000`; model-free package imports and `uv pip check` pass; PyTorch MPS reports built and available.
- Continuity: repeated bootstrap is idempotent; missing Pillow recovered offline in an isolated version; wrong artifact and architecture identities rejected; invalid-lock provisioning preserved the prior registry target and wrote an incomplete candidate; full offline reconstruction from the uv cache passed; separate worktrees resolved their own source trees with the same persistent interpreter.
- Tokenizer: local-only `GemmaTokenizer` check emitted no warning, vocabulary 262,144, BOS/EOS `2/1`; historical SigLIP2 PR #325 warning effect remains `NOT_OBSERVED` for that old route.
- Resource state: native artifacts `ARTIFACT_VERIFIED`; selected runtime `ENV_READY_MODEL_FREE`; neither is `RUNTIME_QUALIFIED`.

## Explicit non-actions and limits

No model load/inference, real/protected media access, indexing/retrieval, provider/cloud request, production/Gate operation, canonical-main integration, or source-code change. Historical P1.3 synthetic evidence remains historical. No real-world retrieval, ballet-query quality, or video-window qualification is claimed. Missing-model auto-restoration is not implemented by the local bootstrap; the exact approved artifact set is currently complete and verified. Repository-level permanent adoption awaits a path-specific Architect grant.

Detailed commands, sizes, evidence and limitations are in `R195_PERSISTENT_RUNTIME_REPORT.md`; package and file digests are in `R195_RESOURCE_MANIFEST.json`.
