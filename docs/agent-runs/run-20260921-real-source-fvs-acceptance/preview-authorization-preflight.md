# Local REAL preview authorization preflight — review only

`PREVIEW_AUTHORIZATION_STATUS=REVIEW_ONLY`

`REAL_PREVIEW_EXECUTED=NO`

The acceptance branch and canonical main were fetched before this preflight.
Acceptance HEAD was `a4c85eaccfde35c0ce93cf79f0af1336d35d3c47`; canonical main
remained `aed09ca6404c20609d6d14bd11e46e8392254fb9`.

The production loaders verified the sealed ReviewBundle, HumanDecisionArtifact,
and REAL plan before constructing this candidate. The source revision loaded
from the plan/refinement lineage is
`real-source-acceptance:kolaj-1-uzun:3834a376ecdb0358`.

## Tool identity

- ffprobe: `/opt/homebrew/bin/ffprobe`
- ffprobe SHA-256: `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`
- ffprobe version: `ffprobe version 9.0.1 Copyright (c) 2007-2026 the FFmpeg developers`
- ffmpeg: `/opt/homebrew/bin/ffmpeg`
- ffmpeg SHA-256: `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1`
- ffmpeg version: `ffmpeg version 9.0.1 Copyright (c) 2000-2026 the FFmpeg developers`
- Production `tool_configuration_digest`: `335f7d8589ddb15f2846cf50ba6854f23b8c27f8e38e9018089360932d8b42af`

## Candidate

- Authorization ID: `preview-auth-real-source-fvs-20260921-v1`
- Authorization digest: `4a654f8d527a1c82aac8466d04beb68abc8026b18fc3c0271eab136a8bc25c82`
- Candidate JSON: `preview-authorization-review-only.json`
- Output root: `/Users/yusuf/.codex/video-intelligence-pipeline/real-source-fvs-acceptance-20260921-150cfa60/output/preview-real-v1`
- Issued: `2026-09-21T17:28:48Z`
- Expires: `2026-09-21T18:28:48Z`
- Timeout: `120.0` seconds
- Maximum output bytes: `100000000`
- `production_eligible=false`; `export_eligible=false`; `revoked=false`

The candidate binds the exact sealed plan, placement, mapping, ReviewBundle,
human decision, source revision/SHA, and current executable digests. The output
namespace did not exist and no media output was created.

No `preview-real` command, ffmpeg media processing, render, export, provider,
network, model download, or production action was performed.
