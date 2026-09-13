# Post-remediation Stage-A certification — interfaces / science / TDD

## Preflight

- Candidate reviewed: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`
- Worktree HEAD: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428` (verified before review)
- Lane: `cert-lane-interfaces`
- Effective child model: `gpt-5.6-luna`, reasoning effort `medium`
- Review mode: read-only; no production paths were modified
- Candidate parent: `ddc60fd146a6a7230f408d5d79ba209dcd21076f`

## Evidence inspected

### Scientific core and SigLIP seam

`src/gate0/adapters/siglip_local.py` targets the frozen Transformers 5.17.0
API and documents that feature calls return `BaseModelOutputWithPooling`.
`_result_from_output()` obtains only `output.pooler_output`, rejects missing
pooling, non-CPU output, non-tensor values, non-finite values, and all-zero
vectors, then detaches and converts the pooled tensor to the
`EmbeddingResult` tuple. `embed()` limits the supported kinds to typed text
and encoded pixel bytes and calls `get_text_features`/`get_image_features`
under inference mode.

The focused test run under the exact Stage-A venv was:

```text
PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/gate0/unit/test_siglip_local.py tests/gate0/unit/test_runtime_profile.py tests/gate0/integration/test_ffmpeg_native_pts.py tests/gate0/integration/test_macos_stage_a.py -q
15 passed in 0.54s
```

The complete continuation unit/integration run was `188 passed in 1.48s`;
the historical Gate-0 baseline run was `202 passed in 1.00s` using the
preserved `.venv-gate0` environment. The tests cover pooled extraction,
complete-output non-vector rejection at the seam, missing/non-finite pooled
output, input/kind rejection, CPU-only configuration, runtime identity, and
native PTS integration.

The post-remediation clean-process receipts independently report image and
text dimensions of `768`, finite and non-zero vectors, with authoritative
digests:

```text
image ebc1b4bcd02b11a163de4d27febfd5f3d031eea39cbb6f9f40ccac694e1dd6ae
text  d7f2f70b6c6b4121c70eb2fe1e5b9cf9a13eacaeec92549f18e648114a10717e
```

### Runtime-profile interface

`src/gate0/runtime_profile.py` requires profile
`macos_native_dev_cpu_v1`, device `cpu`, exact Python `3.14.7`, arm64
platform/machine, lock digest, interpreter digest, and (when probing) the
resolved interpreter path. The focused runtime-profile tests passed. The
receipt runtime identity records `device=cpu`; MPS is not selected or used
(host availability is not evidence of execution).

### Source-native temporal evidence

`FFmpegDecoderAdapter` obtains PTS/time-base through ffprobe stream/frame
metadata. No nominal-FPS frame identity calculation exists in the reviewed
adapter or feasibility harness; the only matching references are explicit
documentation that nominal-FPS inference is not performed. The authoritative
post-remediation receipts bind stream `0`, time base `[1, 1000]`, and PTS
`[0, 200, 400, 600]`. The integration fixture persists/asserts its own
generation argv, fixture digest, selected stream, expected oracle, and
observed oracle.

### Linux/macOS evidence separation

The historical blocked predecessor and its Linux/bwrap evidence are not
rewritten by candidate `8bbb1288...`. The current receipt explicitly labels
native observations as macOS (`Darwin`, `arm64`) and the historical baseline
as a separate `.venv-gate0` regression environment; the `202 passed` count is
not relabeled as native macOS runtime execution.

## Verdict

`PASS`

The exact immutable candidate preserves the Gate-0 scientific core, uses the
frozen Transformers 5.17.0 pooled-output seam correctly, has passing TDD and
focused/full regression evidence, preserves source-native PTS/time-base
semantics without FPS inference, and keeps Linux historical evidence
distinct from native macOS evidence. No substantive interface/scientific/TDD
blocker was found.
