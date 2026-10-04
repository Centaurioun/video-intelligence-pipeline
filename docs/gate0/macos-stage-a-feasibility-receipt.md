# Stage-A Native macOS CPU Feasibility Receipt

**Run:** `run-20260913-macos-stage-a`  
**Disposition:** `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_BLOCKED`  
**Blocker:** `BLOCKED_NATIVE_PYTHON_3119`

## Authority and scope

The execution branch was based on planning SHA `78c6b5ab8533b7f7ede2194f1a6077c2984e064a`, with controller ledger/root SHA `4710eceb67fd42ee251077593989d6497d30ab30`. Start authority was verified as main `805e1e555185c3bde97e7a2cfe2b8efd31718465`, design `09df2c82e860dbe9f6137471fe98b523b43026c8`, and planning `78c6b5ab8533b7f7ede2194f1a6077c2984e064a`. The run was limited to synthetic/non-protected native CPU feasibility.

## Runtime blocker

Host identity was observed as macOS arm64. Existing Python candidates were Homebrew 3.14.7 arm64 and system 3.9.6 arm64; neither satisfies the exact 3.11.9 requirement. The only authorized acquisition was attempted using the official universal2 installer URL `https://www.python.org/ftp/python/3.11.9/python-3.11.9-macos11.pkg`. Download SHA-256 was `b6cfdee2571ca56ee895043ca1e7110fb78a878cee3eb0c21accb2de34d24b55`, and package signature/notarization checks were recorded in the runtime receipt. A user-home install produced a non-executable framework reference; system installation required unavailable root privileges. No alternate Python was substituted.

Consequently, no Stage-A venv, binary-wheel resolution, deterministic lock, `pip check`, real SigLIP load, real synthetic image embedding, clean-process harness, repeat comparison, or final certification was run. `requirements/gate0-macos-stage-a.lock` was **NOT_CREATED**. The existing canonical historical Gate-0 environment was used read-only for regression only: `187 passed`.

## Tool observation

The bounded Homebrew install of native FFmpeg/ffprobe completed without a general update. Observed version was 9.0.1; tool digests and paths are recorded in `docs/gate0/macos-stage-a-runtime-receipt.md`. The pure FFmpeg adapter candidate was integrated after focused unit/integration tests reported 8 passed under the shared historical `.venv-gate0`; native fixture execution remained `NOT_OBSERVED` in that lane because PATH did not yet expose the tools.

## Frozen model

The frozen local root was not loaded. The eight required asset hashes were independently checked against the frozen manifest and matched; no model was downloaded, repaired, replaced, or changed. Observed embedding dimension, processor/preprocessing digests, vector digests, and repeat identities are `NOT_OBSERVED`.

## Evidence policy

No protected/archive media, held-out labels/queries, scored Gate-0 execution, provider/cloud inference, MPS, Stage B, or Issue #17 activation occurred. OS-enforced network denial and combined peak memory are `NOT_OBSERVED`; no zero-egress claim is made. Run-scoped external roots were retained outside Git and contain no committed model weights, wheelhouse, venv, cache, or synthetic binaries.
