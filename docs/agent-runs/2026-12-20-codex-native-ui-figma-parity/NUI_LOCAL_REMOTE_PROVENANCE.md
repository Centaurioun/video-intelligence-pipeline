# NUI local and remote provenance

## Verified state

- Repository: `https://github.com/Centaurioun/video-intelligence-pipeline.git`.
- Reconciliation branch: `codex/vip-nui-rc03-reconciliation`, based on signed `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`, tree `149c5ecf218c331f9f3bc3bc8aad684727208475`.
- NUI PR #394 remains open and draft. Remote branch HEAD is signed `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc`.
- Local NUI HEAD is the same signed commit `8af2150…`, tree `17b131ed49b75c5fd7c030a689061c4f48716638`, followed locally by signed commits `972813663…` and `09998761…` in the ledger history; those later commits are not on the remote PR branch.
- Local NUI worktree contains 11 modified tracked paths and untracked `FIGMA_TRACEABILITY_MATRIX.md`. Build outputs under `.build/` and `apps/macos/VIPDesktop/.build/` are generated artifacts. No staged diff was present.

## Preservation receipt

The tracked NUI unstaged patch was copied into private local custody at `.private-evidence/original-nui-unstaged.patch`. Its SHA-256 is `26700a6b31cd12367e97a2572acf5bea5cfd6f5538046bdaa257fbc6c9b87885`. The staged patch is empty (SHA-256 `e3b0c442…`). The receipt files `local-ancestry.txt`, `tracked-dirty-paths.txt`, `untracked-nonbuild-paths.txt`, and `SHA256SUMS` record the observed inventory. The untracked traceability matrix remains in the original NUI worktree and is not copied as private evidence here. No build output was copied.

Private evidence is machine-local, untracked and must not be published. The original NUI worktree and PR #394 were not modified by this reconciliation work. Committed NUI changes are signed code evidence. Local uncommitted changes have no remote publication or independent acceptance. Generated GUI artifacts and qualification claims remain `NOT_OBSERVED` unless their individual evidence is cited in the ledger.
