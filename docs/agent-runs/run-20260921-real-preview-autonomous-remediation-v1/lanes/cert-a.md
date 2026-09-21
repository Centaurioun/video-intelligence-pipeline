# Certification lane A — final integrated preview

run_id: `run-20260921-real-preview-autonomous-remediation-v1`
lane: `cert-a`
branch: `agent/run-20260921-real-preview-autonomous-remediation-v1/cert-a`
frozen_head: `9e17e628c993286e65fff73282b607e92144d9bc`
mode: `REVIEW_ONLY` (no product edits; no real preview rerun)

## Verdict

**PASS.** The integrated remediation at the frozen head is internally consistent,
the existing v3 output evidence is present and digest-valid, and the relevant
tests pass. No certification blocker was found.

## Checks and evidence

- Focused remediation/receipt/verifier/local-preview/CLI tests: **41 passed**.
- Full `tests/vip_fvs` suite: **249 passed**. Tests were run with the repository
  source paths and ephemeral `pytest`, `numpy`, and `pillow` dependencies via
  `uv`; no repository dependency/configuration files were changed.
- Existing output was inspected only. The sealed preview output is
  `/Users/yusuf/.codex/video-intelligence-pipeline/real-source-fvs-autonomous-remediation-20260921-v3/output/preview-real-v3/real-source-fvs-acceptance-20260921-plan-002.preview.mp4`:
  SHA-256 `7bd06d8661db9beb331b734a3c368ee9ed16703fb059ebecfe82719b3b0408ce`,
  305047 bytes.
- Existing `ffprobe` output confirms one H.264 video stream, timebase `1/600`,
  duration `10` ticks / `0.016667` seconds, and one frame. This is technical
  output evidence only; visual/audio/editorial claims remain `NOT_OBSERVED`.
- Source identity was rechecked read-only at `/Users/yusuf/Movies/kolaj-1-uzun.mp4`:
  841521389 bytes and SHA-256
  `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`.
  The ledger's before/after source digests agree.
- Tool identity agrees with authorization: `ffprobe` SHA-256
  `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605` and
  `ffmpeg` SHA-256
  `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1`.
- Sealed plan loaded and recomputed successfully. Exact digest mapping is:
  plan `8d6211cd8be20a3fdec317c3bc351de639872201573b178f9575c46121cc5f6f`,
  placement `b14cd5a73649b1a8fbf5d0e011c86c35d32d7dbef010bbeda643072e7dc317be`,
  mapping `ae9e3f85309605b9db54876e7f6e059a6ff542e58a7d5d774e1f3b845a8fc802`.
  All three match both the v3 authorization and receipt lifecycle envelope.
- Authorization `preview-auth-real-source-fvs-20260921-v3` recomputed and
  matches record digest
  `02203abb127ad07d098b8e6556eb6530dec036ed878754f8a93d26427e04253a`.
  Scope is `NON_PRODUCTION_PREVIEW`; production/export eligibility remain false.
- Existing verifier and technical-QC artifacts are present and receipt-bound:
  verifier SHA-256
  `01178e8e40ae309376c655e71d1d1113124fd6435bd2fe23646f34e8e4ede221`, QC
  SHA-256 `0beb8a26e956ce48d316ba9182c3e8ec7ee37f9abf19444cbf55580243503104`.
  Both report `PASS`, use the exact attempt id, and the receipt loader validates
  their on-disk bytes.
- Receipt canonical digest recomputes to
  `669f086413b6c1ef49430b35b4afe2308af9aa6dead8237437d729e05b665926`; stored
  receipt file SHA-256 is
  `c18cff45db062e266bb0fba140f7c619c60fabd0163733344e8607a412630e7d`.
- The receipt's tooling `configuration_digest`
  `510ba4e3756f3d88942eb10fb5d61dd45da410c771411df2608dbaab75fa39de` is the
  runtime argv attestation, while authorization `tool_config_digest`
  `4bc2566601507a42c9261de173995d3b0914a5a5c20e1ffb235df17e732749f4` is the
  pre-authorized tool-identity/configuration contract; the implementation keeps
  these distinct by design and all authorization/tool identity checks passed.

## Scope note

This certification accepts the code and already-recorded bounded local-real
preview evidence only. It does not promote the result to production/export,
does not infer visual or audio observations, and does not certify unobserved
provider/network/model activity.
