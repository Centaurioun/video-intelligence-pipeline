# Lane: model-evidence

## Run identity

- Run: `run-20260913-gate0-prereq-preflight`
- Lane: `model-evidence`
- Base SHA: `5ff21c8b68ce8af3e181656d3df77c24795e6e3d`
- Mode: `REVIEW_ONLY`
- Scope: repository configuration/lock/environment metadata and already-existing standard local model-cache locations only; no network, installs, downloads, inference, protected media, or unrelated user-directory crawling.

## Initial status

Evidence collection completed read-only on the frozen base. No repository files
other than this memo were modified.

## Scope and method

Inspected only the repository's Gate-0 configuration, lockfile, implementation
specification/plan references, source file inventory, and standard local model
cache roots already present for the current user. Used local interpreter
metadata/import discovery and local `pip show` only; no package installation,
index access, network request, model loading, inference, or media access was
performed. No unrelated user-directory crawl was performed.

## Repository evidence

- `config/gate0/default.json` configures `model_identity: NOT_OBSERVED`,
  `weights_digest: null`, `space_id: NOT_OBSERVED`, `dimension: 0`, a zero
  placeholder `processor_digest`, and `offline_only: true` with
  `provider_model_boundary: local_only`.
- `schemas/gate0/config.json` permits the placeholder state; it does not bind a
  model identity, framework, processor, or local path.
- `requirements/gate0.lock` contains only `pytest==8.3.3`; it contains no
  embedding framework, model package, processor package, or accelerator
  runtime. The file itself states runtime feasibility remains
  `NOT_OBSERVED`.
- `src/` contains configuration/contracts/identity/validator code and no
  embedding adapter, semantic arm, model loader, processor implementation, or
  model artifact. The prepared plan names future interfaces under
  `src/gate0/adapters/embedding.py` and `src/gate0/arms/semantic.py`, but
  those paths are not present in the frozen base.
- The frozen specification requires one offline local text-to-image model and
  explicit model/weights/processor/runtime/space provenance; it explicitly
  says current runtime results are `NOT_OBSERVED` and no model selection is
  frozen.

## Existing local model-cache evidence

The already-existing standard cache root
`/Users/yusuf/.cache/huggingface/hub` was checked at shallow depth. It contains
these model namespaces: `opendatalab/PDF-Extract-Kit-1.0`,
`Qwen/Qwen3-TTS-12Hz-1.7B-Base`, `mlx-community/Qwen3-4B-4bit`,
`ResembleAI/chatterbox`, `mlx-community/Qwen3-0.6B-4bit`,
`mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16`, `openai/whisper-base`,
`opendatalab/MinerU2.5-Pro-2605-1.2B`, and
`openai/whisper-large-v3-turbo` (cache namespace names only). No
text-to-image embedding checkpoint namespace (for example a CLIP/Qwen-VL
embedding checkpoint) is present. These observed namespaces are TTS, ASR,
document extraction, general text, or speech-related and are not locally
verified as Gate-0-compatible text-to-image embedding models. The standard
`~/.cache/torch`, `~/.cache/torch/hub`, `~/Library/Caches/huggingface`, and
`~/Library/Caches/torch` roots are absent.

No model snapshot was loaded or recursively inspected. Therefore no exact
model identity, immutable weights/revision digest, processor/preprocessor
identity or digest, compatible vector space/dimension, local license evidence,
complete-file status, or model-path/config binding is established.

## Existing local runtime/package evidence

- `python3` resolves to `/opt/homebrew/bin/python3` (real executable
  `/opt/homebrew/opt/python@3.14/bin/python3.14`), Python `3.14.7`.
- `/usr/bin/python3` exists at the Xcode developer-tools path and reports
  Python `3.9.6`.
- `/usr/bin/python3.11` does not exist.
- Import discovery under both available interpreters found no `torch`,
  `transformers`, `sentence_transformers`, `open_clip`, `onnxruntime`, or
  `PIL`. Homebrew Python has `numpy`; the Xcode Python has none of these
  packages. Local `pip show` found no torch, transformers,
  sentence-transformers, open-clip-torch, onnxruntime, or pillow package.
- Consequently, even if a compatible checkpoint were later identified, the
  required model framework/processor runtime is not locally established and
  would require a separate authorization to install or otherwise provide it.

## Lane conclusion

`MODEL_PREREQUISITE_REQUIRES_SEPARATE_AUTHORIZATION`.

The model prerequisite is `BLOCKED_PREREQUISITE` on current evidence, with the
next action requiring new authorization: either the owner must identify and
authorize use of an already-local, complete, licensed text-to-image embedding
model plus its processor/runtime and permit immutable provenance capture, or
the owner must separately authorize model/runtime acquisition and installation.
That authorization must not be inferred from this preflight. No smoke or
inference is feasible to claim under the current evidence. The exact Gate-0
model/runtime requirement remains unmet; no production behavior, canonical
`main`, model cache, or protected media was changed or accessed.
