# Linux/bwrap dormant preservation manifest

Status: FROZEN_BY_GOVERNANCE_AND_IMMUTABLE_COMMIT_ID

Freeze timestamp (UTC): 2026-09-13T09:02:14Z

Purpose: preserve the Linux/bwrap-oriented Gate-0 line as dormant future
portability work while current product development evaluates native Apple-
Silicon macOS. This preservation set is not an endorsement that Linux is the
current deployment target.

## Exact anchors

- Repository: `https://github.com/Centaurioun/video-intelligence-pipeline`
- `MAIN_SHA`: `805e1e555185c3bde97e7a2cfe2b8efd31718465`
- `PLANNING_SHA`: `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`
- Exact-anchor tags:
  - `archive/linux-bwrap-pre-macos-pivot-20260913-main-anchor`
  - `archive/linux-bwrap-pre-macos-pivot-20260913-planning-anchor`
- Manifest branch: `archive/linux-bwrap-pre-macos-pivot-20260913`

The main and planning histories are intentionally both preserved because they
are divergent historical evidence surfaces. The exact-anchor tags point to the
commits above; this manifest branch is a separate manifest-bearing commit and
must not be confused with either exact anchor.

## Frozen model/acquisition identity

- Model: `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- Acquisition receipt path on `PLANNING_SHA`:
  `docs/model-acquisition/gate0/siglip-base-patch16-224/acquisition-receipt.md`
- Acquisition receipt blob: `61723f17a96227a886fe6b5bfe42f1be0c9bf279`
- Artifact manifest path on `PLANNING_SHA`:
  `docs/model-acquisition/gate0/siglip-base-patch16-224/artifact-manifest.json`
- Artifact manifest blob: `f801383f406fae7aa6a9b4916ad16df4bc245f8c`
- Primary weights: `model.safetensors`
- Primary weights SHA-256:
  `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`
- Historical run-scoped staging path:
  `/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- Model binaries are outside Git and are not included in this preservation
  set.

## Recovery evidence

- Same-disk bundle:
  `/Users/yusuf/.codex/recovery/video-intelligence-pipeline/2026-09-13-pre-pivot/pre-pivot-main-and-planning.bundle`
- Bundle SHA-256:
  `e605dfa27f5934ba9879533eac4da13dc750272dfb16dfba32d0eaa2e8a87141`
- Bundle verification: complete history; contains both exact refs.
- GitHub durability: exact-anchor tags and this manifest branch are intended
  for normal non-force push and remote verification.
- Same-disk limitation: the bundle is not host-loss protection. GitHub refs are
  the remote durability surface; no server-side deletion/update protection was
  independently verified.

## Preservation policy

Do not rewrite, rebase, force-move, merge new development into, delete,
repurpose, or garbage-collect supporting recovery evidence for this set unless
the user explicitly authorizes resuming or altering the Linux preservation
line. Resume Linux only on explicit user authorization.

The achieved immutability claim is governance plus immutable commit IDs, not
cryptographic or server-enforced immutability. Native-macOS work must not
silently update this set.

## Recovery instructions

1. Verify the exact-anchor tags and commit IDs against GitHub.
2. Obtain the GitHub refs or the verified bundle above.
3. Restore both histories as refs without rewriting either commit.
4. Reconstruct the Linux line only after explicit user authorization and a new
   bounded implementation/reconciliation task.

