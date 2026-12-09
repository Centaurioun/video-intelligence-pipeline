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
fingerprint. Expected tensors are detached and cloned before calling
`model.encode`, so an intermediate mutation cannot rewrite the comparison
baseline. Shape, dtype, count, order, value, missing-input and ambiguous entry
mismatches fail closed. A failed correspondence snapshot is preserved with the
failure receipt. Internal model consumption remains `NOT_OBSERVED`.

## Native mode boundary

The direct-modality CLI requires an explicit `preflight-only` or
`actual-qualification` selection and a closed mode-bound R221 release. The
preflight branch follows the complete binding, candidate, source, runtime,
model-inventory, profile, fixture, generation and command checks, then writes
model-free preflight evidence and exits before creating the attempt root,
calling the model loader, or entering `run_bounded_eg2_qualification()`.
The parent command propagates the exact mode to its supervised child. The
immutable binding command, release mode and requested mode must all match. Thus
a preflight-only binding/release cannot satisfy the actual-qualification mode;
a future actual attempt needs a distinct actual-mode binding and separately
issued actual-mode release. R221 creates no actual-mode release.
Attempt-005 identity remains historical and is no longer accepted as current
direct-modality authority.

## Independent review and follow-up

The first focused read-only review was bound to the initial R221 candidate and
identified two high-severity gaps: the expected processor tensors shared mutable
storage with `model.encode`, and the identity validator forced
`preflight-only` in the bound command, preventing a distinct actual-mode
command/release from satisfying the contract. Both findings were corrected in
the successor: processor values are snapshotted before model processing, and
the command, request and release modes are validated as one bound value. The
initial preflight result is retained as historical evidence; the successor
preflight uses a candidate-SHA-suffixed result path. Follow-up independent
review is required before Architect adjudication.

The follow-up review found that callers could omit the model-entry observer and
thereby bypass video correspondence capture. Direct-modality-v2 now requires
the observer at the loader boundary before model imports or construction. The
regression test verifies that omission fails first and that the normal trusted
binding check remains active when observation is supplied. The exact-candidate
independent review of this remediation remains pending.

## Verification

Verification evidence is recorded in the matching R221 receipt. In particular,
the model-free native CLI result is persisted outside the repository beneath
`/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/` with a
candidate-SHA-suffixed filename; the
reserved `attempt-006` work root is not created by preflight. A successful
preflight is not model loading, inference, indexing, retrieval, real-media
qualification or release authorization.
Supervised stdout/stderr logs also use the immutable binding digest in their
filenames so successive candidates preserve earlier execution evidence.

## Product and operational boundary

The only inputs are deterministic synthetic text, image and ordered video
frames. No archive media, provider, network inference, production operation or
Gate promotion is involved. The six R215 ceilings remain the maximum permitted
for any later separately released execution. R221 authorizes only the
model-free preflight and engineering verification.
