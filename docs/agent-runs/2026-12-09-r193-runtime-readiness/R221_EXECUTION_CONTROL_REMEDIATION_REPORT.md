# R221 Execution Control and Observer Remediation Report

## Scope and disposition

Task: `VIP07-R221-OBSERVER-AND-EXECUTION-CONTROL-REMEDIATION`.

This report covers the bounded implementation and model-free verification for
reserved campaign `vip07-r221-eg2-shared-retrieval-006`, attempt `attempt-006`.
The actual model qualification remains held. Attempt-005 is terminal; R221
does not authorize another model load.

## Attempt-005 preserved outcome

The immutable failure receipt is retained at
`/Users/yusuf/VIP-Workspace/evidence/vip07_r215_shared_retrieval/attempt-005/eg2_failure_receipt.json`
(SHA-256 `45f4d046367ac72cdf889b77a641857fda2876f10a2605d7221e651073c5cb0a`).
It records one model load and three accounted input units before the video
operation failed during model-entry observation. The three units are not three
successful embeddings. POINT and VIDEO_WINDOW index persistence and retrieval
remain `NOT_OBSERVED`.

The recorded ceilings were respected: one load of one permitted; 3/16 input
units; maximum sampled elapsed time 5.43 s; peak RSS 1,254,686,720 bytes;
MPS driver memory 2,665,283,584 bytes; temporary campaign storage 0 bytes.
Complete raw stdout/stderr was not preserved. This limitation is recorded in
the immutable interception-failure record
(`df378f10f909ad681b607c765039dc099c9545d2eec5846276ae5c9a954109c3`); the
missing log content has not been reconstructed.

## Observer correction

The R220 failure was reproduced without model weights in the pinned V2 Torch
runtime. The local processor produced `num_frames_per_video` as a one-element
int64 tensor. Passing that tensor through the original row serializer indexed
its only row into a scalar and raised the recorded scalar byte-view
`RuntimeError`. The replacement serializer flattens detached CPU copies before
byte reinterpretation and is shared by full-tensor and ordered-row hashes. It
does not replace or mutate arguments supplied to the model.

Video entry capture now binds named and positional backbone arguments,
compares the processor's expected per-video frame count, pixel values and video
position IDs against the actual entry tensors, records any legitimate
pixel-dtype conversion, and attributes each result to the ordered video-window
fingerprint. Shape, dtype, count, order, value, missing-input and ambiguous
entry mismatches fail closed. A failed correspondence snapshot is preserved
with the failure receipt. Internal model consumption remains
`NOT_OBSERVED`.

## Native mode boundary

The direct-modality CLI requires an explicit `preflight-only` or
`actual-qualification` selection and a closed mode-bound R221 release. The
preflight branch follows the complete binding, candidate, source, runtime,
model-inventory, profile, fixture, generation and command checks, then writes
model-free preflight evidence and exits before creating the attempt root,
calling the model loader, or entering `run_bounded_eg2_qualification()`.
The parent command propagates the exact mode to its supervised child. A
preflight-only binding/release cannot satisfy the actual-qualification mode.
Attempt-005 identity remains historical and is no longer accepted as current
direct-modality authority.

## Verification

Verification evidence is recorded in the matching R221 receipt. In particular,
the model-free native CLI result is persisted outside the repository beneath
`/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/`; the
reserved `attempt-006` work root is not created by preflight. A successful
preflight is not model loading, inference, indexing, retrieval, real-media
qualification or release authorization.

## Product and operational boundary

The only inputs are deterministic synthetic text, image and ordered video
frames. No archive media, provider, network inference, production operation or
Gate promotion is involved. The six R215 ceilings remain the maximum permitted
for any later separately released execution. R221 authorizes only the
model-free preflight and engineering verification.
