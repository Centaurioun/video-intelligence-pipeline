# R200 Runtime Adoption and Preflight Preparation Receipt

## Disposition submitted

`READY_FOR_R200_MODEL_PREFLIGHT_OWNER_REVIEW`

R200 engineering integration and model-free identity preparation are complete. The actual-model invocation is not authorized by this receipt and has not been run.

## Engineering integration

- Authorized source recovery engineering ref: `antigravity/vip07-shared-product-retrieval-recovery-20261206` at `007c25186501ae9e0d047733686315e66c1deced`.
- R200 fast-forward target: reviewed R199 candidate `5334ecc4981e58798ea6ba15ba964c8f9aa9c413`, tree `e410f9a78756e9dcbe5c7d16287c51aa42c0da7f`.
- Immediately before integration, live `git ls-remote` showed the target at `007c251...`, execution branch at `5334ecc...`, and canonical `main` at `8b726fdb38835b808deddf6a654b22575abb3889`. `git merge-base --is-ancestor 007c251... 5334ecc...` passed.
- A normal non-force push advanced the recovery engineering ref from `007c251...` to `5334ecc...`; direct `git ls-remote` readback confirmed `5334ecc4981e58798ea6ba15ba964c8f9aa9c413`. Canonical main remains `8b726fdb...`.
- The existing local Antigravity worktree was left untouched because it contains untracked `apps/macos/VIPDesktop/.build/`. Its branch/worktree state is preserved; only the explicitly authorized remote engineering ref was advanced.

## Corrected preflight packet

See [R199_LANE_B_MODEL_FREE_PREFLIGHT_PACKET.md](R199_LANE_B_MODEL_FREE_PREFLIGHT_PACKET.md), corrected for R200. The proposed exact invocation now uses an `env -i` allowlist, active-worktree absolute `PYTHONPATH`, the pinned persistent interpreter, and both mandatory offline flags `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. It also includes the CLI's generated synthetic POINT and VIDEO_WINDOW persistence and retrieval, confined to the dedicated campaign `--work-root`:

`/Users/yusuf/VIP-Workspace/evidence/vip07_r200_eg2_synthetic_preflight/attempt-001`

The campaign work-root was confirmed absent during preparation. The command loads the real pinned checkpoint and performs inference; it remains unexecuted pending the Owner's scoped grant. It accesses no media/archive and makes no provider/cloud request.

## External model-free identity record

Machine-local record: `/Users/yusuf/VIP-Workspace/evidence/vip07_r200_preflight_identity.json`.

SHA-256: `7f18012c9ef466c0deb2af15de5d8ca72b9a2a437dfabcf3b42d70bc212e52e7`.

It binds active source commit/tree `5334ecc4981e58798ea6ba15ba964c8f9aa9c413` / `e410f9a78756e9dcbe5c7d16287c51aa42c0da7f`; Python 3.13.18, Darwin arm64, resolved interpreter and interpreter SHA-256 `747ca8797fea0949368e9e39d0f75b1eeadbae6c24edadda792ae22299e47a01`; all 48 installed dependency versions compared against the exact lock; the lock SHA-256; all twelve observed model artifact commitments and canonical inventory SHA-256 `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`; tokenizer and processor digests; PyTorch 2.15.0 with MPS built/available and the source-configured `torch.bfloat16` route; exact command; deterministic synthetic image/frame digests, ordered PTS/timebase; and all six resource ceilings.

This is a pre-invocation local identity record, not an independent authorization root. Recompute/compare it against the active checkout and local runtime immediately before an authorized model run. The recorded MPS availability and configured dtype do not prove actual model compatibility or bfloat16 inference.

## Model-free revalidation

The first restricted bootstrap invocation returned `BLOCKED / UV_UNAVAILABLE_FOR_DEPENDENCY_CHECK` because the intentionally narrow `PATH` omitted the already-installed `/opt/homebrew/bin/uv`. No install or mutation was performed. With that existing `uv` path included, the persistent interpreter ran:

`scripts/vip-runtime-bootstrap.py --offline`

and returned `READY_MODEL_FREE`; it verified the exact dependency lock and all twelve model artifact digests. Output reported model load and inference `NOT_PERFORMED`. The inventory and lock digests matched the approved values above. This was model-free local integrity checking, not qualification.

## Operational limits and synchronization

- No model loading, inference, real/protected media or archive access, external provider/cloud request, package installation, model acquisition, production activity, or Gate promotion was performed.
- The actual-model command remains held for the Owner's scoped authorization. Once received, immediately revalidate the exact source/runtime/model identity and empty work-root before running the exact command; stop on any mismatch.
- Execution branch and recovery engineering remote refs read back as `5334ecc4981e58798ea6ba15ba964c8f9aa9c413`; canonical main read back as `8b726fdb38835b808deddf6a654b22575abb3889`.
