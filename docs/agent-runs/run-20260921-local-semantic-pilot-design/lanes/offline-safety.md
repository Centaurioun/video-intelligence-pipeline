# Offline-safety lane memo

## Handoff

- Run/lane: `run-20260921-local-semantic-pilot-design/offline-safety`
- Base: `f33080d6562b8d7ff0a3e72c712a8e7379d056ff`
- Mode: `REVIEW_ONLY`; this memo is the only changed path.
- Effective executor: `gpt-5.6-luna`, reasoning `medium`.
- Verdict: `READY_FOR_INTEGRATION` (design recommendation; no product code).

## Fresh read-only observations

The historically recorded model root exists:

`/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

The bundle contains `model.safetensors`, `config.json`, `preprocessor_config.json`,
`tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, and
`spiece.model` (plus license/readme).  A fresh SHA-256 read of `model.safetensors`
returned:

`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`

which matches the packet's frozen digest.  The six required processor/config
asset digests, in the historical `model_space.PROCESSOR_ASSETS` order, are:

| asset | SHA-256 |
|---|---|
| `config.json` | `cd85b3d28829722820bcb89a2cfbb4160e55fd359249a3044da724166a8d9688` |
| `preprocessor_config.json` | `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a` |
| `tokenizer.json` | `c6e405cb7c670d56636a9402c81023a55bc6c3c53d89cf02b92f5c5005bfe920` |
| `tokenizer_config.json` | `d6423dae508cc3a129d22ea443841c111832a1a73125b8f25ea8736951698bcb` |
| `special_tokens_map.json` | `2b6a1ff67a27e0df9ac0c7d93250cf0d87431c7b366b3d5669217104f9088a26` |
| `spiece.model` | `1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec` |

The name-and-content-bound aggregate processor digest prescribed by
`experiments/persistent_local_index/model_space.py:107-123` is:

`4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980`

The image preprocessing digest (`preprocessor_config.json`) is
`d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a`.

The recorded runtime root exists:
`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv`.
Read-only package inspection reported `torch 2.14.0`, `transformers 5.17.0`,
`numpy 2.5.3`, `Pillow 12.3.0`, `protobuf 7.36.1`, and `safetensors 0.8.0`.
The interpreter reported MPS built and available (`True`, `True`).  No model was
loaded and no media, network, provider, package installation, or model download
was attempted.  State: `VERIFIED_PRESENT_MATCHING`; runtime state: `READY` for
the historical local path, subject to future smoke verification in an authorized
implementation run.

## Immutable implementation lineage

The real adapter is preserved at
`src/gate0/adapters/siglip_local.py` on historical spike commit
`f54f54b6679176d66ec72c484f5736fc16046a08` (lineage begins at
`181493e81143705ca3a30f17c5841af88186d10f`, with the corrected text/device path
in `f54f54b`).  Its `LocalSiglipEmbeddingAdapter.load_cpu` contract
(lines 29-74) requires an absolute directory and verifies `model.safetensors`
before calling `SiglipModel.from_pretrained` and `SiglipProcessor.from_pretrained`
with `local_files_only=True`, `trust_remote_code=False`, and `use_safetensors=True`.
Its text path uses `padding="max_length"` (lines 106-125); this is the preserved
spike correction and must remain part of the preprocessing identity.

The historical persistent-index wrapper (`experiments/persistent_local_index/embedding.py`)
adds explicit device validation, pre-load weights verification, and rejects
relative paths (`load_session`, lines 49-83), but currently does not verify the
processor aggregate digest in that loader.  The CLI derives the processor and
preprocessing identities (`experiments/persistent_local_index/cli.py:46-73`) and
binds them into `SemanticSpace`; `model_space.py:196-217` then fails closed on
the first mismatch.  The implementation should retain this identity chain and
move its processor verification into the pre-load asset gate.

## Exact fail-closed contract for the pilot

Implement one narrow local asset preflight before importing/loading Transformers:

1. Require `--model-root` (or equivalent config) to be an existing absolute
   directory. Resolve it, reject unresolved paths/symlink escapes, and require it
   to be under an explicitly configured approved local model root. Never accept a
   model name such as `google/siglip-base-patch16-224` as the loader input.
2. Require the frozen revision string, expected weights SHA-256, expected
   processor aggregate SHA-256, expected preprocessing digest, and expected
   embedding dimension as explicit configuration. Hash `model.safetensors` and
   every required processor/config file before model construction; any missing,
   extra/substituted required asset, or mismatch returns a named failure such as
   `MODEL_ASSETS_NOT_OBSERVED`, `MODEL_WEIGHTS_DIGEST_MISMATCH`, or
   `PROCESSOR_ASSET_DIGEST_MISMATCH`. Do not construct a model or index generation
   after a preflight failure.
3. Set `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, and
   `HF_DATASETS_OFFLINE=1` in the process environment before importing the
   Transformers stack. Pass `local_files_only=True`, `trust_remote_code=False`,
   `force_download=False`, and `use_safetensors=True` to both model and processor
   loads. These are defense-in-depth controls, not the authorization boundary.
4. The launcher/preflight must install an egress-deny guard for the pilot process
   (the repository's existing local-only/no-network mechanism where available),
   with unit tests that patch socket/connect and assert zero attempted bytes. A
   network exception is a hard failure, never a retry or remote resolution.
   Tests must prove that a model-name input, missing file, digest mismatch, and
   mocked attempted connection all fail before inference.
5. The only automatic result of absent/incompatible assets is a nonzero,
   machine-readable failure and an implementation receipt carrying
   `MODEL_ASSETS_NOT_OBSERVED`/the precise reason. There is no alternate model,
   CPU/MPS fallback when the requested device is unavailable, provider/cloud
   fallback, or implicit download. `--fake-embedder` remains an explicitly named
   synthetic verification mode and is never selected after real-model failure.

The current historical adapter sets `HF_HUB_OFFLINE` and
`TRANSFORMERS_OFFLINE` inside `load_cpu` (lines 54-63), which is useful but too
late to serve as the sole guard and omits the aggregate processor check. The
new gate should perform all path/digest/policy checks before that call. Do not
use `AutoModel`, `trust_remote_code=True`, or a remote revision/cache lookup.

## Generation and provenance consequence

The generation's semantic-space identity must include model identity
`google/siglip-base-patch16-224`, frozen revision
`7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights digest, processor aggregate
digest, image preprocessing digest, text contract `padding=max_length`,
dimension `768`, dtype `float32`, and normalization `l2`.  This is already the
shape of `SemanticSpace` (`model_space.py:52-65`), and deterministic generation
IDs include the resulting `space_id` (`model_space.py:139-188`).  A change to any
asset, revision, preprocessing setting, dimension, dtype, or normalization must
produce a distinct generation or fail closed; never reuse/migrate a prior index.

## Design recommendation to the main agent

Select architecture A, with the historical real embedding wrapper restored
behind a narrow adapter at the persistent-index/FVS seam. It has the strongest
proven lineage and already has digest-bound generation identity. Do not create a
generic provider abstraction or a separate bridge that could conceal failures.
Retain provider neutrality by making the local adapter the only pilot provider
and by treating provider fallback as structurally impossible in the CLI/API.

## Evidence pointers

- `docs/agent-runs/run-20260921-local-semantic-pilot-design/TASK_PACKET.md:250-276`
  — lane requirements and explicit no-download boundary.
- `experiments/persistent_local_index/model_space.py:38-47,107-123,196-217` on
  historical commit `93f5d362091555937bf00ed221bb8dc24d656573` — required assets,
  aggregate digest, and mismatch behavior.
- `experiments/persistent_local_index/embedding.py:41-83` on the same commit —
  absolute root, weight precheck, explicit device behavior.
- `experiments/persistent_local_index/cli.py:46-73,149-163,193-240` on the same
  commit — identity derivation, local model path, and separate fake mode.
- `src/gate0/adapters/siglip_local.py:29-74,106-130` on
  `f54f54b6679176d66ec72c484f5736fc16046a08` — immutable adapter loading and
  corrected text preprocessing lineage.
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-evidence.md:17,70-71`
  — historical local/offline and no-network/no-download claims (not current run
  execution evidence).

## Scope / safety statement

Only read-only repository, package, metadata, and digest inspection was performed.
No product source, model, media, runtime, canonical branch, or external service
was mutated. The current model/runtime observations are fresh for this lane but
do not authorize real-media execution or a model acquisition step.
