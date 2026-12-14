# D03 Synthetic Native macOS Qualification

**Candidate:** frozen EX-154 candidate `684ae454e1c036730cb6dd863f03672edad2738c`, tree `31751929dc54881dfc1cf85172c0a389f2148114`.

## Setup

- Built the existing `apps/macos/VIPDesktop` package in release mode with a temporary Swift scratch directory. No application source or dependency changed.
- Application bundle executable SHA-256: `7592c65d7da13d396869d193e22ef0f284d3633f2b37f81549a2d732572f1867`.
- Created one local synthetic JSON source and generated its manifest through the existing source inventory APIs under a synthetic-only policy. Manifest digest: `e13613b184887521f1840a0f2b3d54e81a00011f2cd00c7567a1867cfb01e75f`.
- Dedicated data root: `/Users/yusuf/VIP-Workspace/evidence/vip-ex154-d03-synthetic-20261214`; app `indexRoot` was its `index-root` child. No source media, model or provider was used.

## Observations

- Exactly one freshly built frozen-candidate application bundle was launched for this qualification.
- Discover rendered in Workspace mode; search remained disabled without a verified index.
- Library loaded the manifest and displayed the one synthetic occurrence, with source availability separate from index/preview verification.
- Collections created and listed a synthetic saved collection. The resulting `collections.sqlite3` was contained under the dedicated `indexRoot`.
- Index Manager rendered `NOT_VERIFIED`, showed one source, and explicitly marked mutations unavailable without trusted synthetic authorization. No reconcile or indexing mutation was started.
- Personal Local rendered the disconnected-session state; no query was submitted.
- Preview and playback were not activated because the fixture is a synthetic JSON source, not playable media.
- The app was quit after navigation. No VIPDesktop/Bridge child from this candidate remained. A separately pre-existing `VIPDesktop.app` process for the `vip05-synthetic-fixture-20261202a` checkout remained running and was not touched.

## Limits

This is a bounded native UI/navigation and contained collection-persistence qualification. It does not establish model-backed retrieval, media preview/playback, index-manager mutation, safe filesystem containment beyond the observed dedicated index root, or real aggregate Bridge operation. Search remained unavailable as expected with no verified index. No VM, OS settings, permissions, fixture reservation, or operational attempt was used.
