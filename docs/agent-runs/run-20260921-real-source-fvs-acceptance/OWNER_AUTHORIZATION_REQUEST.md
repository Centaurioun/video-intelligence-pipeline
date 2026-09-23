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

## Owner-selected exact envelope for review

The owner has now supplied the source/query/model/scope values in the active
session. The exact JSON bytes are in
`owner-authorization-envelope.json`; the digest preimages are in
`authorization-digest-preimages.md`. This package remains review-only and is
not loaded by the product.

```text
query = a line of ballet students standing in a dance studio
query_digest = 432c54d25d964e15b80f2c79d93df73d0682530eaaed2986096abd9be7def71d
index_digest = ed20ba5b35cc500ae5f96c6f80cafa7c70c7d696c1b86f1100b9009a84865894
policy_digest = 6d0f613a4668b08ad331f90016ed02410dd4556998b98df66a25274fb7e461de
scope_digest = dd542434577647418e27f77162c35145aab90c1a7a1dd107a9935cefc778b3a3
record_digest = 275144d5f49a3efd4cd2b24dbac5bbe04e6fd8074ce6e3a6c875fc0be2931e73
expires_at = 2026-09-21T18:00:00Z
probe_executable = /opt/homebrew/bin/ffprobe
probe_sha256 = 0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605
probe_version = ffprobe version 9.0.1
device = mps
selected_stream_index = 0
```

The current product artifact intentionally does not include `query`, device,
probe path, or probe digest as authorization JSON fields; those are bound by
the prepare CLI invocation and the retained probe/tool evidence. The source
path has not been opened or inspected in preparing this package.
