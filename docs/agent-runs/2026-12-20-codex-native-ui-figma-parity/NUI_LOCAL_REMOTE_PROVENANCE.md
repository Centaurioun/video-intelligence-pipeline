# NUI local and remote provenance

## Verified state

- Repository: `https://github.com/Centaurioun/video-intelligence-pipeline.git`.
- Reconciliation branch: `codex/vip-nui-rc03-reconciliation`, based on signed `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`, tree `149c5ecf218c331f9f3bc3bc8aad684727208475`.
- NUI PR #394 remains open and draft. Direct `git ls-remote origin refs/heads/codex/vip-native-ui-figma-parity` returned signed HEAD `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc`. The source checkout's local `origin/codex/vip-native-ui-figma-parity` tracking ref was stale at `972813663`; the live remote value above is the authority for this statement.
- Local NUI HEAD is the same signed commit `8af2150…`, tree `17b131ed49b75c5fd7c030a689061c4f48716638`. The ancestry is `8af2150` → `972813663` → `09998761` → `817427414` → earlier commits. Therefore `972813663` and `09998761` are reachable ancestors of both local and remote HEAD, not local-only later commits. All three are signed. The working-tree diff is layered on top of remote HEAD.
- Local NUI worktree contains 11 modified tracked paths and untracked `FIGMA_TRACEABILITY_MATRIX.md`. Build outputs under `.build/` and `apps/macos/VIPDesktop/.build/` are generated artifacts. No staged diff was present.

## Preservation receipt

The tracked NUI unstaged patch was copied into private local custody at `.private-evidence/original-nui-unstaged.patch`. Its SHA-256 is `26700a6b31cd12367e97a2572acf5bea5cfd6f5538046bdaa257fbc6c9b87885`. The staged patch is empty (SHA-256 `e3b0c442…`). The receipt files `local-ancestry.txt`, `tracked-dirty-paths.txt`, and `untracked-nonbuild-paths.txt` were regenerated directly from `/Users/yusuf/.codex/vip-native-ui-figma-parity`; they record its exact HEAD/tree, tracking ref, commit ancestry, 11 modified tracked paths, and one non-build untracked matrix. `.private-evidence/original-nui-FIGMA_TRACEABILITY_MATRIX.md` is a byte-identical private preservation copy; the original untracked file remains in place. `.private-evidence/SHA256SUMS` covers every private receipt and copy while intentionally excluding itself. Generated build directories were excluded from the non-build inventory and not copied.

Private evidence is machine-local, untracked and must not be published. The original NUI worktree and PR #394 were not modified by this reconciliation work. Committed NUI changes are signed code evidence. Local uncommitted changes have no remote publication or independent acceptance. Generated GUI artifacts and qualification claims remain `NOT_OBSERVED` unless their individual evidence is cited in the ledger.
