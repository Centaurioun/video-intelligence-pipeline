# R223 Attempt 007 Execution Receipt

## Disposition

`R223_SYNTHETIC_QUALIFICATION_PREDICATES_PASSED / REAL_WORLD_RETRIEVAL_QUALITY_NOT_OBSERVED`

The single authorized actual-mode attempt completed successfully on the accepted R223 candidate. The native receipt reports `QUALIFIED_REAL_EG2`, all 26 qualification predicates true, and no failed predicates. This result qualifies the bounded synthetic EG2 execution and isolated synthetic POINT / VIDEO_WINDOW persistence and retrieval path. It does not establish real-archive or ballet-query retrieval quality, production readiness, or Gate promotion.

## Binding execution identity

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`.
- Task: `VIP07-R223-QUALIFICATION-PREDICATE-AND-EVIDENCE-CLOSURE`.
- Architect release: R226, `CONDITIONAL_ATTEMPT_007_RELEASE_CONFIRMED`.
- Campaign / attempt: `vip07-r223-eg2-shared-retrieval-007` / `attempt-007`.
- Accepted source candidate / tree: `6fcc75ec56aaf0029b4153653e46edd02f910880` / `6ec6acd17f6e2dba9b1f342b9959d9027afe7ec4`.
- Branch: `codex/vip07-r193-runtime-readiness-20261209`.
- Model: pinned local `google/embeddinggemma-2`, revision `f9972ac22e696a105c482202646979e33e4b5a1e`; weights SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`.
- Runtime: existing V2 CPython 3.13.18, macOS arm64, MPS, bfloat16; lock SHA-256 `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`.
- Scope: `SYNTHETIC_ONLY`; no archive media, network inference, external provider, production activation, or Gate promotion.
- Fresh synthetic video revision: `111c8c98-a867-4081-8cff-5bffa81de560`.
- Actual pre-call binding SHA-256: `a2aa601bfe5e82409fc6dae8f96027939f8b067a7cdab93aa1e719df052b5e7d`.
- Actual binding file SHA-256: `f7efb625637359158f4534b66032b9f4dfa27c91425efc905ca0918560bd3443`.
- Actual execution-release file SHA-256: `f4d92add1864af80d92953092d0800c77a704408dd18df2e95f1a24f68ad2b29`.

The accepted model-free preflight result is candidate-bound and reports zero model loads, inference calls, index writes, and qualification-runner calls. Its SHA-256 is `2704d9008cbc88610fa0ee4bea7f7e6e60aec4ce573bf0bf133f2095500c3628`; preflight binding SHA-256 is `3f6ada2ca1dc349da3b8061f6ca707c2b0651576c2e623eb9dbdd6e678e9f2f0`.

## Invocation and outcome

The normal supervised parent CLI invocation completed with exit code 0. Exactly one model load occurred and five input units were accounted: text, image, a four-frame synthetic video window, and two subsequent text units. No retry or additional model call was made. Video model-entry evidence matched all four ordered synthetic pixel rows, frame grouping, and video-position rows. `internal_model_consumption` remains `NOT_OBSERVED`.

The qualification receipt records successful POINT and VIDEO_WINDOW persistence and retrieval, all six required negative probes refused at their intended boundaries, provisional normal admission refused, and all 26 named predicates true. The observed top hits were:

- POINT: rank 1, row 0, score `0.5312461256980896`, PTS 10 with timebase 1/30, synthetic source identity.
- VIDEO_WINDOW: rank 1, vector row 0, score `0.5859416789124812`, PTS `[0, 4000)` with timebase 1/1000, fresh synthetic video revision above.

These scores and matches describe retrieval over the synthetic fixture only; they are not relevance judgments. The intended query, “Sahnenin ortasında piruet yapan balerini bul,” has not been evaluated against real performing-arts footage.

The sampled maxima were 5.610 seconds elapsed, 1,245,511,680 bytes RSS, 2,685,714,432 bytes MPS driver memory, and 190,211 bytes campaign temporary storage. Five units were within the 16-unit cap and the one model load was within the one-load cap. Sampling is not a continuous peak guarantee. All six authorized ceilings were respected by the recorded observations.

## Preserved evidence and verification

External attempt root:

`/Users/yusuf/VIP-Workspace/evidence/vip07_r223_shared_retrieval/attempt-007`

Native result receipt SHA-256: `54fbfecc4e7137d75bc45c2f69dfabd3584dab03fce3a328d886b23ddd8a1bb7`.

Complete external evidence inventory: `/Users/yusuf/VIP-Workspace/evidence/vip07_r223_shared_retrieval/attempt-007-evidence-manifest.json`, SHA-256 `e6dcaf4ba38bbbf8cba341f439e776f6947629a78d1add33f6984db9413e27ba` (31 files inventoried, including the immutable bindings/releases, preflight result, attempt artifacts and invocation logs). The earlier pre-invocation command-vector mismatch is also preserved in its candidate-bound stderr log; it stopped before model loading, created no attempt root, and did not consume the single model attempt. The corrected immutable actual-mode binding and release were used for the successful invocation.

The attempt artifacts remain outside Git. The signed repository receipt records their paths and hashes without copying model, runtime, index, or private machine artifacts into the repository. The execution branch was fast-forward-pushed and directly read back at the accepted candidate before this receipt was added. Canonical local and remote `main` remain at `8b726fdb38835b808deddf6a654b22575abb3889`.

## Limits and next disposition

This is bounded synthetic execution evidence. It does not establish model internals consumption, usefulness on real video, ballet-query relevance, access authority for any archive, production admission, or Gate maturity. Preserve attempt-007 unchanged. Continue with the Principal Architect's next directive; no further model attempt is authorized by this receipt.
