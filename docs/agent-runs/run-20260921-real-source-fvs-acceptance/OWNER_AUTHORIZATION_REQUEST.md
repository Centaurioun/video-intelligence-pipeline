# Owner authorization request — prepare-only real-source FVS

This document is a request for one current owner authorization. It is not an
authorization artifact and does not permit any real-media access.

## Repository-resolved contract values

These values are derived from the frozen repository evidence and may be reused
only if the owner confirms that the local runtime/model/index still match them:

```text
execution_branch = integration/real-source-fvs-integration-v1
execution_sha = 63551cd23bf507338256f3af8f01435fa8757769
model_identity = google/siglip-base-patch16-224
model_revision = 7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed
weights_sha256 = 2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8
processor_digest = 4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980
semantic_space_id = 3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a
generation_id = 648dd7391ec2a92e51aacdd20d11c4bd5c1a5c3ce88755066c819e0faa852508
model_root = /Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed
runtime_root = /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv
historical_source_path = /Users/yusuf/Movies/kolaj-1-uzun.mp4
historical_source_sha256 = 3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139
historical_index_root = /Users/yusuf/.local/share/video-intelligence-pipeline/pilots/2026-09-21-kolaj-1-uzun/index
historical_output_root = /Users/yusuf/.local/share/video-intelligence-pipeline/pilots/2026-09-21-kolaj-1-uzun/output
```

The source path, source digest, model root bytes, runtime root, index root,
and output root have not been inspected in this phase. Historical values are
orientation only and are not current authorization.

## Owner must supply or explicitly confirm

```text
authorization_id = <owner value>
purpose = <owner value>
source_path = <exact current local source path>
source_sha256 = <current SHA-256, explicitly attested by owner>
source_revision_id = <opaque owner revision ID>
source_byte_count = <current byte count>
query = <one exact natural-language query>
query_digest = <canonical digest of query>
model_root = <confirm exact root above or replace>
model_identity = <confirm exact identity above or replace>
model_revision = <confirm exact revision above or replace>
weights_sha256 = <confirm exact digest above or replace>
semantic_space_id = <confirm exact canonical ID above or recompute>
runtime_root = <confirm exact local runtime root>
index_root = <exact authorized index root>
index_digest = <canonical index-root digest>
output_root = <exact authorized output root>
run_dir = <unique attempt/run directory under the authorized output boundary>
selected_stream_index = <explicit index, or owner-approved measured first-video-stream policy>
probe_executable = <absolute local ffprobe executable path>
policy_digest = <owner policy digest>
scope_digest = <owner scope digest>
expires_at = <future timezone-aware timestamp>
allowed_stages = [decode, embed, index, probe, retrieve, refine]
local_only = true
revoked = false
```

The owner must also explicitly attest:

1. The source is one permitted developer-local source and may be accessed for
   this bounded prepare operation.
2. The model is already present locally; no acquisition or download is
   authorized.
3. Provider/cloud/network access is prohibited. OS-level egress isolation is
   currently `NOT_OBSERVED` for the FVS path and must not be implied by receipt
   booleans.
4. Output/run paths are unique for this attempt and do not overlap the source.
5. The operation must stop at exactly `AWAITING_EDITORIAL_DECISION`.

## Explicit exclusions

This authorization does **not** permit:

- fabricated or model-generated editorial decisions;
- `ACCEPT`, `REJECT`, or `MODIFY` on the owner’s behalf;
- REAL plan creation;
- preview, render, export, or production use;
- model download/acquisition or provider/cloud requests;
- protected/archive-media expansion;
- Gate promotion or archive-wide quality claims.

## Current unresolved choices

The repository cannot safely infer the exact current source identity, query,
owner policy/scope/expiry, output/run namespace, probe executable, or stream
selection. A completed owner authorization record containing those values is
required before Phase B can begin.
