# R212 — Isolated Direct-Modality EG2 Experiment

## Decision

Use the pinned local EmbeddingGemma 2 checkpoint and the already verified V2 runtime, but identify this path as `vip07-eg2-direct-modality-experimental-v1`. The experiment changes only the loaded Sentence Transformers `Transformer.modality_config` instance: it copies the checkpoint configuration and omits the `message` key for that instance. It does not edit checkpoint files, normal runtime profiles, installed libraries, or dependency locks. The historical representation and fingerprints remain untouched.

Text uses `encode_query(..., prompt_name="Retrieval-query")` with the checkpoint's exact saved prompt. Image and ordered video use the existing direct dictionary inputs and existing video processor options. Sentence Transformers' checkpoint pooling is retained; encoder normalization is requested as disabled and the returned vectors are explicitly converted to float32 and L2-normalized, matching the existing loader's output contract.

## Video grouping finding

The earlier R211 summary reported `num_frames_per_video` tensor shape `[1]`, which is the expected shape for one video and is not its value. The R212 controlled probe observes its value. With one video containing four distinct synthetic frames, the installed Gemma4 video processor returns `num_frames_per_video=[4]`, pixel and position tensors with four rows, and distinct per-row hashes in input order. With two videos of two frames each it returns `[2,2]` over four concatenated rows. The Transformers model consumer documents these as per-video frame counts and splits the concatenated frame axis using those values. This resolves the apparent count ambiguity; inference-time observation will separately capture the actual tensors passed to the model.

## Experiment boundaries

- One pinned checkpoint, V2 49-package lock, local MPS and configured bfloat16.
- One model load; up to sixteen encoded input units; 60 seconds; 6 GiB peak RSS; 8 GiB MPS driver memory; 64 MiB temporary storage.
- No archive media, external provider, network, normal index admission, persistence integration, product-profile update, or Gate promotion.
- The success criterion is valid text, image, and ordered-video embedding generation plus a small synthetic cross-modal similarity observation. Similarities are diagnostic only and are not retrieval-quality evidence.
- The runner records actual video preprocessing values and forward-bound video tensor/grouping evidence. Processor outputs alone are not described as model-consumed evidence.
- Any failure is terminal for attempt-003. No fourth attempt is authorized by R212.

## Rejected alternatives

Generic chat-template injection, checkpoint mutation, speculative package changes, and silently changing the established product profile are rejected. A successful experiment does not establish historical equivalence, product qualification, or production readiness.
