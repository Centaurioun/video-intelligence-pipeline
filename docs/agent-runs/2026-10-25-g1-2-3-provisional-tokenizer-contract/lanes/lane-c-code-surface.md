# Lane C — Code and test surface facts (SigLIP2 provisional tokenizer contract)

- **Lane:** C (code and test surface facts)
- **Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline/.agents/worktrees/docs/siglip2-provisional-tokenizer-contract-20261025`
- **Base commit (immutable):** `7b72e2b35716d4877d937c1eaff57cc160bc9c15` (== `origin/main`; re-verified with `git rev-parse HEAD` at start of this lane; `git status --porcelain` clean before this file was written)
- **Authorization:** static source reading + local synthetic test execution only. No model download, no authentic model-asset inspection, no model load, no inference, no network, no provider call, no code/test/schema change.
- **Write scope:** this file only.
- **Purpose:** establish what the repository *actually implements* today versus what it merely *declares* or *refuses*, so the provisional contract cannot over-claim.

---

## 0. Evidence classification used in this document

Assertion-level classes (chosen so that no runtime claim is inferred from reading source):

| Class | Meaning in this lane |
| --- | --- |
| `IMPLEMENTED_EXECUTED` | Executable code exists **and** a test in one of the suites run in §5 exercised it green. |
| `DECLARED_ONLY` | Present only as data: a dataclass field, a constant string, a checklist tuple, a schema enum, or a comment. No executable path consumes it to do the declared work. |
| `ABSENT` | No code and no declaration anywhere in non-doc source. |
| `NOT_OBSERVED` | Executable code exists, but this lane did not observe it run (either the path requires authentic model assets, which are out of scope, or the tests substitute in-memory doubles). This is an availability/status condition, **not** a positive evidence class. |

Every `file:line` below was read at the base commit above.

---

## 1. Module inventory

All three modules live in `experiments/persistent_local_index/`. The package `experiments/persistent_local_index/__init__.py` is **empty (0 lines)** — it exports nothing, and none of the three modules declares `__all__`. "Exported name" below therefore means "module-level public name imported by other repository code or tests".

### 1.1 `experiments/persistent_local_index/model_profile.py` (204 lines)

Module docstring (`model_profile.py:1-6`) states the closed model-free identity contract and, load-bearing for this contract, that *"The V2 text IDs below are synthetic identity labels, not validated tokenizer specifications."*

Imports (`model_profile.py:7-14`): `hashlib`, `json`, `re`, `dataclasses.dataclass`, `from . import model_space`. Nothing model-related.

**Private constants (all module-level, none re-exported):**

| Name | Definition | Line |
| --- | --- | --- |
| `_PROFILE_SPECS` | dict of the 3 closed profiles, value tuple = `(model_id, family, image_size, patch_size, embedding_dim, loader_kind)` | `:16-26` |
| `_SHA256` | `re.compile(r"^[0-9a-f]{64}$")` | `:27` |
| `_REVISION` | `re.compile(r"^[0-9a-f]{40}$")` | `:28` |
| `_IDENTITY_MAPPING_VERSION` | `"vip-model-profile-semantic-identity-v1"` | `:29` |
| `_ASSET_MAPPING_VERSION` | `"vip-processor-assets-v1"` | `:30` |
| `_SUPPORTED_DEVICE_BACKENDS` | `frozenset({"cpu", "pytorch-cpu", "pytorch-mps"})` | `:31` |
| `_SUPPORTED_PRECISION_POLICY_VERSIONS` | `{"v1-float32": {1}, "siglip2-fp16-compute-fp32-output": {1}, "siglip2-fp32-compute-fp32-output": {1}, "siglip2-q4-mixed-272-328-group32-fp16-compute": {1}}` | `:32-37` |
| `_TEXT_CONTRACT_IDENTITIES` | `{"vip-v1-siglip-base-224": "padding=max_length", "vip-v2-siglip2-base-224": "vip-v2-siglip2-base-224:text-synthetic:v1", "vip-v2-siglip2-so400m-384": "vip-v2-siglip2-so400m-384:text-synthetic:v1"}` | `:38-42` |

**Public class — `ModelProfile` (`model_profile.py:45-66`), verbatim shape:**

```python
@dataclass(frozen=True)
class ModelProfile:
    """Immutable, closed profile describing one vector representation."""

    profile_id: str
    model_id: str
    family: str
    frozen_revision: str
    weights_sha256: str
    processor_asset_digests: tuple[tuple[str, str], ...]
    processor_digest: str
    image_preprocessing_digest: str
    text_preprocessing_contract: str
    image_size: int
    patch_size: int
    embedding_dim: int
    output_dtype: str
    normalization: str
    loader_kind: str
    device_backend: str
    precision_policy_id: str
    precision_policy_version: int
```

18 fields. **There is no tokenizer class/id, vocab size, max-length, special-token-id, tokenizer-config, pooling, or attention-mask field.** `text_preprocessing_contract` is an opaque identity string; the only fields that touch processor/tokenizer assets are the two digest fields, and they are caller-supplied digests of file bytes, not parsed assets.

**Public functions (verbatim signatures):**

| Signature | Line | Behaviour |
| --- | --- | --- |
| `def _is_digest(value: object) -> bool:` | `:69-70` | private helper: `isinstance(value, str) and _SHA256.fullmatch(value) is not None` |
| `def validate_model_profile(profile: ModelProfile) -> None:` | `:73-161` | fail-closed validation of every field |
| `def _effective_image_preprocessing_digest(profile: ModelProfile) -> str:` | `:164-182` | private: V1 returns the raw digest (`:171-172`); V2 hashes identity-mapping version + profile_id + raw digest + device backend + precision policy id + version |
| `def profile_semantic_space(profile: ModelProfile) -> model_space.SemanticSpace:` | `:185-198` | maps profile → `SemanticSpace` |
| `def profile_row_width_bytes(profile: ModelProfile) -> int:` | `:201-204` | `embedding_dim * 4` (3072 for 768-dim, 4608 for 1152-dim) |

**Refusal/exception paths in `validate_model_profile` (all `ValueError`, message prefixes verbatim):**

| Refusal code | Line | Trigger |
| --- | --- | --- |
| `MODEL_PROFILE_TYPE_UNSUPPORTED` | `:76` | value is not a `ModelProfile` |
| `MODEL_PROFILE_UNSUPPORTED` | `:78`, `:81` | caller-supplied profile id not derived from `_PROFILE_SPECS` |
| `MODEL_PROFILE_UNSUPPORTED:{field}` | `:95` | any of model_id / family / image_size / patch_size / embedding_dim / loader_kind differs from the closed spec |
| `MODEL_PROFILE_REVISION_INVALID` | `:97` | `frozen_revision` does not match `_REVISION` |
| `MODEL_PROFILE_DIGEST_INVALID:{field}` | `:104` | `weights_sha256` / `processor_digest` / `image_preprocessing_digest` not 64-hex |
| `MODEL_PROFILE_TEXT_CONTRACT_INVALID` | `:110` | `text_preprocessing_contract` is not the closed identity for that profile id |
| `MODEL_PROFILE_DEVICE_BACKEND_INVALID` | `:115` | device backend outside `_SUPPORTED_DEVICE_BACKENDS` |
| `MODEL_PROFILE_PRECISION_POLICY_INVALID` | `:117`, `:120` | unknown policy id, or non-`int` version |
| `MODEL_PROFILE_PRECISION_VERSION_INVALID` | `:125` | version not allowed for that policy id |
| `MODEL_PROFILE_V1_REPRESENTATION_POLICY_UNSUPPORTED` | `:131` | V1 profile not on `cpu` / `v1-float32` / version 1 |
| `MODEL_PROFILE_ASSETS_INVALID` | `:134`, `:138`, `:149` | asset-digest map malformed: not a tuple of 2-strings, duplicate asset names, or wrong asset-name set |
| `MODEL_PROFILE_PROCESSOR_ASSET_DIGEST_MISMATCH` | `:161` | declared `processor_digest` != recomputed digest of the asset map |

Also fixed at validation: `output_dtype == "float32"` and `normalization == "l2"` are enforced through the closed spec/`:95` path (`:82-95`); V1 additionally pins `device_backend == "cpu"`, `precision_policy_id == "v1-float32"`, `precision_policy_version == 1` (`:126-131`). **No field is validated against any tokenizer/vocab/special-token fact — there is no such field.**

### 1.2 `experiments/persistent_local_index/siglip2_native.py` (229 lines)

Module docstring (`siglip2_native.py:1-17`) declares "model-free boundaries" and states the module *"deliberately has no default factory, runtime loader, or authentic processor/tokenizer/model implementation"*; the genuine authentic runtime *"remains PENDING separate owner authorization and native acceptance"*.

Imports (`siglip2_native.py:19-26`), complete: `dataclasses.dataclass`, `pathlib.Path`, `typing` (`Any`, `Callable`, `Protocol`, `Sequence`, `runtime_checkable`), `numpy as np`, `from .model_profile import ModelProfile, validate_model_profile`. **No `torch`, no `transformers`, no PIL, no `tokenizers`, no network library.**

**Constants:**

| Name | Definition | Line |
| --- | --- | --- |
| `_PROFILE_DEVICE` | `{"cpu": "cpu", "pytorch-cpu": "cpu", "pytorch-mps": "mps"}` | `:28-32` |
| `_SESSION_METHODS` | `("encode_image_paths", "encode_texts")` | `:34` |
| `AUTHENTIC_SESSION_REQUIREMENTS` | 8 inert requirement strings | `:39-48` |

`AUTHENTIC_SESSION_REQUIREMENTS` verbatim (`:39-48`):

```python
AUTHENTIC_SESSION_REQUIREMENTS = (
    "processor_and_tokenizer_assets_digest_verified_before_open",
    "text_special_token_ids_resolved_49406_49407_discrepancy",
    "image_preprocessing_bound_to_profile_image_size_and_patch_size",
    "pooled_embedding_extraction_contract_pinned",
    "profile_precision_policy_applied",
    "device_backend_matches_profile_without_silent_cpu_fallback",
    "local_files_only_true_trust_remote_code_false_use_safetensors_true",
    "session_identity_bound_to_asset_digests_before_and_after_open",
)
```

The comment above it (`:36-38`) states explicitly that **none** of these eight values is observed, measured, or claimed as implemented. This is the single most important fact for the provisional contract: the repository's own source declares the authentic tokenizer/processor/pooling requirements to be *unmet*, not satisfied.

**Classes and functions (verbatim signatures):**

| Signature | Line |
| --- | --- |
| `@dataclass(frozen=True)` / `class Siglip2Adapter:` — fields `profile: ModelProfile`, `implementation: Any`; methods `def embed_images(self, images: Sequence[Any]) -> np.ndarray:` (`:58-61`), `def embed_texts(self, texts: Sequence[str]) -> np.ndarray:` (`:63-66`) | `:51-66` |
| `def _validate_rows(value: Any, expected_rows: int, dimension: int) -> np.ndarray:` | `:69-85` |
| `def create_adapter(profile: ModelProfile, factory: Callable[[ModelProfile], Any]) -> Siglip2Adapter:` | `:88-102` |
| `@runtime_checkable` / `class Siglip2Session(Protocol):` — attrs `profile: ModelProfile`, `runtime_identity: str`, `authentic: bool`; methods `def encode_image_paths(self, paths: Sequence[Path]) -> np.ndarray:` (`:122`), `def encode_texts(self, texts: Sequence[str]) -> np.ndarray:` (`:125`) | `:110-126` |
| `@dataclass(frozen=True)` / `class _InjectedSiglip2Session:` — private; `authentic` property hard-returns `False` (`:137-139`); encode methods delegate to `self.implementation` and shape-check (`:141-155`) | `:129-155` |
| `def _expected_device(profile: ModelProfile) -> str:` | `:158-164` |
| `def open_siglip2_session(profile: ModelProfile, model_root: Path, *, device: str, loader: Callable[[Path, str], Any] \| None = None,) -> Siglip2Session:` | `:167-229` |

**Refusal/exception paths (all `ValueError`, codes verbatim):**

`Siglip2Adapter` / `create_adapter` path:

- `ADAPTER_OUTPUT_SHAPE_INVALID:{rows.shape}!={(expected_rows, dimension)}` — `siglip2_native.py:72-74`
- `ADAPTER_OUTPUT_VALUES_INVALID` — `:80` (non-numeric/complex) and `:84` (nan/inf/overflow when cast to float32)
- `SIGLIP2_PROFILE_REQUIRED` — `:94`
- `ADAPTER_FACTORY_REQUIRED` — `:96`
- `ADAPTER_IMAGE_INTERFACE_REQUIRED` — `:99`
- `ADAPTER_TEXT_INTERFACE_REQUIRED` — `:101`

`open_siglip2_session` path, in evaluation order:

| Code | Line | Trigger |
| --- | --- | --- |
| `SIGLIP2_PROFILE_REQUIRED` | `:189` | `profile.family != "siglip2"` (so a V1 profile cannot enter the V2 boundary) |
| `SIGLIP2_MODEL_ROOT_MUST_BE_ABSOLUTE` | `:192` | relative `model_root` |
| `SIGLIP2_MODEL_ROOT_NOT_FOUND` | `:194` | `not root.is_dir()` |
| `SIGLIP2_DEVICE_PROFILE_MISMATCH:{device}!={expected_device}` | `:197-199` | requested device != profile-derived device |
| **`SIGLIP2_AUTHENTIC_RUNTIME_UNAVAILABLE:source_only_loader_required`** | `:200-203` | **`loader is None` — i.e. the default call refuses: there is no authentic runtime** |
| `SIGLIP2_LOADER_REQUIRED` | `:205` | loader not callable |
| `SIGLIP2_SESSION_IMPLEMENTATION_REQUIRED` | `:207-208` | injected loader returned `None` |
| `SIGLIP2_SESSION_INTERFACE_INCOMPLETE:{missing}` (+ `",".join(missing)`) | `:213-214` | implementation lacks `encode_image_paths`/`encode_texts` |
| `SIGLIP2_SESSION_IDENTITY_REQUIRED` | `:215-217` | `runtime_identity` absent/empty/not str |
| `SIGLIP2_SESSION_PROFILE_MISMATCH` | `:221-222` | implementation declares a different profile |
| `SIGLIP2_AUTHENTIC_HANDOFF_REQUIRES_NATIVE_ACCEPTANCE` | `:223-226` | implementation's `authentic` is not exactly `False` |

The **only** filesystem operation in the whole module is `root.is_dir()` at `:193`. No file is opened, read, hashed, or parsed; no asset listing occurs; no tokenizer/processor object is constructed.

### 1.3 `experiments/persistent_local_index/model_space.py` (359 lines)

This is the oldest module of the three and is *not* SigLIP2-specific: it is the V1 (SigLIP) semantic-space/manifest identity layer.

**Constants (`model_space.py:24-49`):**

| Name | Value | Line |
| --- | --- | --- |
| `SCHEMA_VERSION` | `1` | `:24` |
| `SAMPLING_POLICY_ID` | `"coarse-pts-4.5s"` | `:25` |
| `SAMPLING_POLICY_VERSION` | `1` | `:26` |
| `SAMPLING_INTERVAL_SECONDS` | `4.5` | `:27` |
| `SELECTED_STREAM_POLICY` | `"first-video-stream"` | `:28` |
| `TEXT_PREPROCESSING_CONTRACT` | `"padding=max_length"` (`:31` comment: "the trained contract; omitting it caused 7/7 MISS") | `:32` |
| `EMBEDDING_DIM` | `768` | `:34` |
| `EMBEDDING_DTYPE` | `"float32"` | `:35` |
| `VECTOR_NORMALIZATION` | `"l2"` | `:36` |
| `PROCESSOR_ASSETS` | `("config.json", "preprocessor_config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "spiece.model")` — docstring `:38-39`: "Required local processor/config assets whose identity participates in the processor digest. Hashed in lexical filename order, name plus content." | `:40-47` |
| `MANIFEST_SCHEMA_PATH` | `"manifest.json"` | `:49` |

**Public classes (verbatim field lists):**

```python
@dataclass(frozen=True)
class SemanticSpace:          # model_space.py:52-64
    model_identity: str
    frozen_revision: str
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    text_preprocessing_contract: str
    embedding_dim: int
    dtype: str
    normalization: str

@dataclass(frozen=True)
class GenerationSpec:         # model_space.py:67-78
    schema_version: int
    generation_id: str
    space: SemanticSpace
    space_id: str
    sampling_policy_id: str
    sampling_policy_version: int
    sampling_interval_seconds: float
    selected_stream_policy: str
```

**Public functions (verbatim signatures):**

| Signature | Line |
| --- | --- |
| `def canonical_json(payload: object) -> str:` | `:90-92` |
| `def digest_file(path: Path) -> str:` | `:95-104` |
| `def digest_processor_assets(model_root: Path) -> str:` | `:107-123` |
| `def digest_image_preprocessing_assets(model_root: Path) -> str:` | `:126-131` |
| `def semantic_space_id(space: SemanticSpace) -> str:` | `:139-141` |
| `def generation_id_for(*, space_id: str, schema_version: int, sampling_policy_id: str, sampling_policy_version: int, sampling_interval_seconds: float, selected_stream_policy: str) -> str:` | `:144-165` |
| `def build_generation_spec(space: SemanticSpace, *, sampling_interval_seconds: float = SAMPLING_INTERVAL_SECONDS) -> GenerationSpec:` | `:168-189` |
| `def assert_same_space(expected: SemanticSpace, live: SemanticSpace) -> None:` | `:209-217` |
| `def write_manifest(path: Path, spec: GenerationSpec, committed_rows: int) -> None:` | `:243-271` (atomic temp-file + `os.replace`) |
| `def read_manifest_committed_rows(manifest: Mapping[str, object]) -> int:` | `:274-279` |
| `def load_manifest(path: Path) -> dict[str, object]:` | `:282-295` |
| `def validate_manifest_compatibility(manifest: Mapping[str, object], live: GenerationSpec) -> None:` | `:298-334` |
| `def generation_spec_from_manifest(manifest: Mapping[str, object]) -> GenerationSpec:` | `:337-359` |

**Refusal codes:** `FILE_NOT_FOUND:{path.name}` (`:95-104`), `PROCESSOR_ASSET_MISSING:{name}` (`:107-123`, `:126-131`), `SEMANTIC_SPACE_MISMATCH:{field}:expected=...:live=...` (`:209-217`), `MANIFEST_COMMITTED_ROWS_NOT_INTEGER` (`:274-279`), `MANIFEST_MISSING:` / `MANIFEST_UNREADABLE:` / `MANIFEST_NOT_OBJECT:` / `MANIFEST_SPACE_NOT_OBJECT:` (`:282-295`), `MANIFEST_FIELD_MISSING:` / `MANIFEST_MISMATCH:` (`:298-334`).

**Critical limitation for the contract:** `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, and `spiece.model` occur in this repository **only as filenames inside `PROCESSOR_ASSETS`** (`:40-47`), used as byte-digest inputs by `digest_processor_assets` (`:107-123`). Nothing anywhere parses any of these files; their *content* semantics (vocabulary, special-token ids, tokenizer model type, max length) are never read.

---

## 2. Profile identity table (the three closed, model-free profiles)

Source of truth: `model_profile.py:16-26` (ids and spec tuples) + `model_profile.py:38-42` (text-contract identity) + validation constraints `model_profile.py:73-161`. All three profiles are *identity records only*; none can be instantiated into a runtime by any function in the repository.

| Field | `vip-v1-siglip-base-224` | `vip-v2-siglip2-base-224` | `vip-v2-siglip2-so400m-384` |
| --- | --- | --- | --- |
| `model_id` | `google/siglip-base-patch16-224` | `google/siglip2-base-patch16-224` | `google/siglip2-so400m-patch14-384` |
| `family` | `siglip` | `siglip2` | `siglip2` |
| `image_size` | 224 | 224 | 384 |
| `patch_size` | 16 | 16 | 14 |
| `embedding_dim` | **768** | **768** | **1152** |
| `loader_kind` | `siglip-v1` | `siglip2-auto` | `siglip2-auto` |
| `text_preprocessing_contract` (closed identity) | `padding=max_length` | `vip-v2-siglip2-base-224:text-synthetic:v1` | `vip-v2-siglip2-so400m-384:text-synthetic:v1` |
| `output_dtype` (validated) | `float32` | `float32` | `float32` |
| `normalization` (validated) | `l2` | `l2` | `l2` |
| `device_backend` (allowed) | `cpu` only | `cpu` / `pytorch-cpu` / `pytorch-mps` | `cpu` / `pytorch-cpu` / `pytorch-mps` |
| `precision_policy_id` (allowed) | `v1-float32` (v1) only | `siglip2-fp16-compute-fp32-output`, `siglip2-fp32-compute-fp32-output`, `siglip2-q4-mixed-272-328-group32-fp16-compute`, all v1 | same three |
| `frozen_revision` / `weights_sha256` / `processor_digest` / `image_preprocessing_digest` / `processor_asset_digests` | caller-supplied at construction; validated as 40-hex revision, 64-hex digests, and a non-empty closed asset-name map (`:97`, `:104`, `:132-161`) | same | same |
| tokenizer class / vocab size / max length / special-token ids / pooling mode | **absent from the schema entirely** | **absent** | **absent** |

Two explicit absences that a provisional tokenizer/processor/pooling contract must not paper over:

1. The V2 `text_preprocessing_contract` values are **synthetic labels**, and the module docstring says so (`model_profile.py:4-5`: *"The V2 text IDs below are synthetic identity labels, not validated tokenizer specifications."*). They pin an identity string, not a tokenizer behaviour.
2. No profile records a tokenizer implementation, vocabulary size, padding/truncation length, or any special-token id. `padding=max_length` names only the padding argument; the **length** that argument resolves to is nowhere declared.

---

## 3. Native session boundary — declares, refuses, does not do

### 3.1 What `siglip2_native.py` *declares*

- A structural `Siglip2Session` `Protocol` (`:110-126`) with attributes `profile`, `runtime_identity`, `authentic`, and methods `encode_image_paths` / `encode_texts`. This is a **shape** declaration; no implementation is provided.
- A `Siglip2Adapter` wrapper (`:51-66`) that validates row count and width of whatever an injected double returns.
- An eight-item `AUTHENTIC_SESSION_REQUIREMENTS` tuple (`:39-48`) whose own comment (`:36-38`) states none of the items is observed/measured/claimed as implemented.
- A guarded `open_siglip2_session` entry point (`:167-229`) that requires the caller to inject a `loader` **and** an implementation object.

### 3.2 What it *refuses*

- Refuses to open anything by default: `loader is None` → `SIGLIP2_AUTHENTIC_RUNTIME_UNAVAILABLE:source_only_loader_required` (`:200-203`). There is no default factory and no runtime loader in the module.
- Refuses non-SigLIP2 (V1) profiles: `SIGLIP2_PROFILE_REQUIRED` (`:189`).
- Refuses any implementation that claims `authentic` truthy: `SIGLIP2_AUTHENTIC_HANDOFF_REQUIRES_NATIVE_ACCEPTANCE` (`:223-226`). Injected doubles are structurally prevented from masquerading as authentic.
- Refuses untagged implementations: missing `runtime_identity` (`:215-217`) or mismatched `profile` identity (`:221-222`).
- Refuses interface incompleteness (`:213-214`), missing device agreement (`:197-199`), unknown profile device backend (`:161-163`), and malformed output arrays (`:72-74`, `:80`, `:84`).

### 3.3 What it does **not** do (all verified by import list, filesystem ops, and grep)

- **No `torch` / `transformers` / `tokenizers` / `PIL` import.** Import block `:19-26` contains only stdlib + `numpy` + local `.model_profile`. A repo-wide grep for model-library imports outside `src/gate0/adapters/siglip_local.py` finds none in this package.
- **No model loader, no weight file open, no config parse.** The only filesystem call in the file is `root.is_dir()` (`:193`).
- **No tokenizer object is ever constructed, and no tokenizer call is ever made.**
- **No processor call** (`processor(...)`) anywhere in the module.
- **No inference, no device placement, no precision application, no cache/network access.**
- **No pooling of its own** — rows come from the injected implementation and are only shape/value-validated.
- **No authentic identity assertion** — `_InjectedSiglip2Session.authentic` is a property that unconditionally returns `False` (`:137-139`).

Corroborating self-description in the test module header (`experiments/persistent_local_index/tests/test_siglip2_session.py:1-10`): the native entry points *"do not exist yet"*; the module defines *"the source boundary only: no authentic tokenizer, processor, model, device, cache, or network access"*; the genuine native runtime *"remains PENDING separate owner authorization and native acceptance. Tests inject in-memory doubles; they never open a real model bundle."*

---

## 4. Does any tokenizer / processor / pooling code exist anywhere in the repository (non-doc)?

**Short answer:** **Processor and pooler-output extraction code: YES — but V1/SigLIP only, and its runtime is `NOT_OBSERVED` in this lane. Tokenizer code: NO — none owned by this repository. SigLIP2 (V2) processor/tokenizer/pooling code: NO — none at all.**

Evidence, distinguishing *declared* from *executed*:

### 4.1 V1 processor + pooler path exists (code present, runtime not observed)

Entirely in `src/gate0/adapters/siglip_local.py` (Gate-0 adapter) and its persistent-index sibling `experiments/persistent_local_index/embedding.py`:

- `src/gate0/adapters/siglip_local.py:58` — `from transformers import SiglipModel, SiglipProcessor` (guarded; on `ImportError` raises `RuntimeError("TRANSFORMERS_REQUIRED")` at `:59-60`).
- `src/gate0/adapters/siglip_local.py:41` — `def load_cpu(cls, model_root: Path, *, expected_weights_sha256: str, revision: str = "") -> "LocalSiglipEmbeddingAdapter":`. This loader *does* read an authentic bundle: it requires `model.safetensors` (`:47-49`, `MODEL_WEIGHTS_NOT_FOUND`), sha256-hashes it and compares to `expected_weights_sha256` (`:50-52`, `MODEL_WEIGHTS_DIGEST_MISMATCH`); offline env vars `HF_HUB_OFFLINE=1` / `TRANSFORMERS_OFFLINE=1` at `:55-56`; then `SiglipModel.from_pretrained(str(root), local_files_only=True, trust_remote_code=False, use_safetensors=True)` at `:61-63` and `SiglipProcessor.from_pretrained(str(root), local_files_only=True, trust_remote_code=False)` at `:64-66` (note: `use_safetensors=True` is passed to the **model** call only, not the processor call). Imports are lazy/guarded: `:58` import, `:59-60` → `RuntimeError("TRANSFORMERS_REQUIRED")`.
- `src/gate0/adapters/siglip_local.py:115` — `inputs = self.processor(text=value, padding="max_length", return_tensors="pt")`.
- `src/gate0/adapters/siglip_local.py:123` — `inputs = self.processor(images=image, return_tensors="pt")`.
- `src/gate0/adapters/siglip_local.py:117` / `:125` — `self.model.get_text_features` / `get_image_features`.
- Pooling extraction: `pooled = getattr(output, "pooler_output", None)` at `src/gate0/adapters/siglip_local.py:81`, with failure codes `MISSING_POOLER_OUTPUT` (`:83`), `NON_CPU_POOLER_OUTPUT` (`:86`), `POOLER_OUTPUT_NOT_TENSOR` (`:89`), `POOLER_OUTPUT_NOT_NUMERIC` (`:99`), `NON_FINITE_POOLER_OUTPUT` (`:101`), `ZERO_POOLER_OUTPUT` (`:103`).
- `experiments/persistent_local_index/embedding.py:32` — `TEXT_PADDING = "max_length"`; `:239-261` `embed_texts` calls `session.adapter.processor(text=values, padding=TEXT_PADDING, return_tensors="pt")` (`:248-250`) then `get_text_features` (`:251`) and `_pooled_rows` (`:112-119`, pooler output), followed by L2 normalization (`:139-149`); `embed_images` at `:199-236`; `load_session` at `:82-109`.

**But there is no authentic tokenizer.** The only tokenizer behaviour in the repository is whatever the external `transformers.SiglipProcessor` object does internally. **This repository contains no tokenizer implementation, no vocabulary, no token-id mapping, and no special-token constants.**

### 4.2 The tokenizer surface that does *not* exist (grep-verified over `src/`, `experiments/`, `scripts/`, `tests/`, `*.py`)

Zero matches (excluding docs) for: `.tokenizer(`, `tokenize(`, `AutoTokenizer`, `SiglipTokenizer`, `convert_tokens_to_ids`, `vocab_size`, `special_tokens`, `bos_token`, `eos_token`, `pad_token`, `AutoProcessor`.

Near-misses that are **not** tokenizer surfaces:

- `padding="max_length"` / `TEXT_PADDING = "max_length"` — a keyword-argument string only (`siglip_local.py:115`, `embedding.py:32`, `model_space.py:32`, `model_profile.py:38-42`, `src/vip_fvs/retrieval_adapter.py:33` `_FAKE_TEXT_PREPROCESSING_CONTRACT`). No `max_length=` integer, no `truncation=` argument exists anywhere.
- `attention_mask` — **zero occurrences** in all non-doc Python. The processor's `attention_mask` output is never consumed or asserted.
- `special_tokens_map.json` — appears only as a digest-input filename (`model_space.py:40-47`).
- `src/gate0/arms/semantic.py:26` (`pooling: str`) and `:127` (`pooling="MEAN_TARGET_SLOTS"`, enum in `schemas/gate0/run_manifest.json:865-867`) — **naming-collision warning:** this is *temporal* pooling of target-tick frame embeddings inside a representation record. It is **not** text-token pooling and must not be cited as tokenizer pooling in the contract.

### 4.3 Declared-only versus executed

| Item | Declared? | Executed? |
| --- | --- | --- |
| `padding=max_length` contract identity | Yes — constant + closed identity map (`model_space.py:32`, `model_profile.py:38-42`) | Identity propagation executed in tests; the *actual padding of real text* is **NOT_OBSERVED** (tests substitute `_RecordingProcessor`, `experiments/persistent_local_index/tests/test_embedding.py:31-43`, which only records the `padding` kwarg at `:169-178`). |
| Tokenizer/processor artefact digests | Yes — `PROCESSOR_ASSETS` (`model_space.py:40-47`), `digest_processor_assets` (`:107-123`) | Executed against **synthetic** asset files in the green `experiments/persistent_local_index/tests` suite. Never executed against authentic SigLIP2 assets (out of scope). |
| Tokenizer semantics (vocab, ids, length) | **No** | **No** |
| Pooling = `pooler_output` | Yes — code (`siglip_local.py:81`, `embedding.py:112-119`) + requirement string (`siglip2_native.py:44`) | Logic executed only against `_FakeTensor`/`_Output(pooler_output=...)` doubles (`test_embedding.py:51-60`, `_Output` :51-53 and `_FakeTensor` :56-60; stand-ins, not real tensors); authentic pooling **NOT_OBSERVED**. |
| V2 authentic session | Declared as *pending*, with 8 unmet requirements (`siglip2_native.py:39-48`) | **Refused by design** (`:200-203`). |
| V2 fake profile runtime | Yes — `build_fake_profile_runtime` (`embedding.py:152-196`) emits hash-derived synthetic vectors from `str(path)`/text (salted `"image"`/`"text"`); no text or image processing of any kind | **Executed** in the green `tests/vip_fvs` suite (e.g. `tests/vip_fvs/integration/test_product_index_query.py::test_cli_fake_v2_profile_selects_its_own_semantic_space_and_vector_width` asserts shape `(1, 768)` and that the image path is never opened). |

**Definitive statement for the contract:** the repository today has (a) *no* tokenizer implementation, (b) *no* SigLIP2 processor path, (c) *no* V2 pooling implementation, (d) a V1 processor-invocation + `pooler_output` extraction code path that is present but has never been observed running against authentic assets, and (e) an explicit, self-documented refusal to open an authentic V2 runtime. Any contract claiming implemented tokenizer/processor/pooling semantics for SigLIP2 would over-claim.

---

## 5. Test evidence (only measured runtime facts in this document)

### 5.1 Interpreter / prerequisite note (recorded verbatim)

`python3 -m pytest` on the default interpreter **fails before collection**:

```
/Applications/Xcode.app/Contents/Developer/usr/bin/python3: No module named pytest
```

(default `python3`, Python 3.9.6; no `.venv` inside the worktree). Nothing was installed or modified. Suites were instead run with the pre-existing project environment already present in the repository family: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (Python 3.14.9, pytest 8.3.3, numpy 2.5.3, Pillow 12.3.0). Verified with `PYTHONPATH=src:experiments:scripts` that `persistent_local_index.__file__` and `vip_fvs.__file__` both resolve **inside this worktree**, not the parent checkout.

> Note: `~/.venvs/video-intelligence-pipeline-gate1-pytest833` also exists but carries pytest only (no numpy/PIL), so it cannot run suite 1; it was not used.

### 5.2 Exact commands and results

All from the worktree root, with `PYTHONPATH=src:experiments:scripts`:

| # | Command | Result |
| --- | --- | --- |
| 1 | `python -m pytest experiments/persistent_local_index/tests -q` | **310 passed, 10 skipped in 15.86s** |
| 2 | `python -m pytest tests/gate1 -q` | **211 passed in 4.60s** |
| 3 | `python -m pytest tests/vip_fvs -q` | **1217 passed, 1 xfailed in 10.00s** |

Supplementary single-node run (to observe the Gate-0 deferred-seam refusal):

| # | Command | Result |
| --- | --- | --- |
| 4 | `python -m pytest "tests/gate0/unit/test_authorized_local_d1_model_seam.py::test_deferred_siglip_seam_never_calls_local_adapter_load_cpu" -q` | **1 passed in 0.03s** |

### 5.3 Skips and xfail (exact reasons)

- **10 skips, all in suite 1**, all from `experiments/persistent_local_index/tests/test_media_pts.py:36`: 9 tests skip because the inherited synthetic fixture `/tmp/opt_media/cfr.mp4` is absent, 1 because `/tmp/opt_media/vfr.mp4` is absent. These are media-PTS tests unrelated to the tokenizer contract; they were **not** created (no fixture generation, per authorization).
- **1 xfail, suite 3:** `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py::test_duration_inconsistent_source_must_not_bind` — reason string: `"A-12/IT-6 PENDING: duration/tail policy undecided; v1 binding ignores duration_consistency"`. Unrelated to tokenizer/processor.

### 5.4 Per-file collection counts (context for the module inventory)

`test_model_profile.py` 42 nodes, `test_siglip2_native.py` 15, `test_model_space.py` 41, `test_siglip2_session.py` 26, `test_embedding.py` 19. (These agree with the older-base inventory in `docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/SOURCE_TEST_MAP.md` for the overlapping files.)

### 5.5 What these numbers do **not** prove

Green tests do **not** show that any authentic tokenizer, processor, pooling, or model path works. Every suite above either substitutes in-memory doubles (`_RecordingProcessor`, `_FakeTensor`, `_Output`, injected `loader` doubles) or exercises only identity/manifest logic. The single Gate-0 node run in row 4 positively asserts the opposite of an authentic path: after calling the deferred SigLIP seam it checks the monkeypatched `load_cpu` call list is empty and that `"transformers"` is **not** in `sys.modules` (`tests/gate0/unit/test_authorized_local_d1_model_seam.py`, around `:243-253`).

---

## 6. Contract field → implemented today? → where → evidence class

"Required by a tokenizer/processor/pooling contract" means a field a future authentic SigLIP2 contract would need in order to be executable and falsifiable.

| # | Contract field | Implemented today? | Where | Evidence class |
| --- | --- | --- | --- | --- |
| 1 | Tokenizer implementation (tokenize / ids) owned by this repo | **No** — delegated entirely to external `transformers.SiglipProcessor`; no repo tokenizer code | `src/gate0/adapters/siglip_local.py:58`, `:64`; nothing in `experiments/` | `ABSENT` (repo-owned) |
| 2 | Tokenizer/processor artefact identity (sha256 of tokenizer files) | Yes — digests opaque file bytes only | `model_space.py:95-123`, `:40-47`; `model_profile.py:132-161` | `IMPLEMENTED_EXECUTED` (synthetic asset files) |
| 3 | Vocabulary size | **No** | absent; zero `vocab_size` occurrences | `ABSENT` |
| 4 | Special-token ids (bos/eos/pad, incl. the 49406/49407 discrepancy) | **No** | only an unmet-requirement string: `siglip2_native.py:41` | `DECLARED_ONLY` (requirement) / `ABSENT` (field) |
| 5 | Tokenizer max length / truncation policy | **No** — no `max_length=` int and no `truncation=` anywhere | absent | `ABSENT` |
| 6 | Text preprocessing contract identity string | Yes | `model_space.py:32`; `model_profile.py:38-42`; `embedding.py:32` | `IMPLEMENTED_EXECUTED` (validated + propagated; 42 profile tests green) |
| 7 | Padding actually applied to a real tokenizer | V1 code path only | `siglip_local.py:115`; `embedding.py:248-250` | `NOT_OBSERVED` (tests inject `_RecordingProcessor`, `test_embedding.py:31-43`, `:169-178`) |
| 8 | Attention-mask production/consumption | **No** | zero `attention_mask` occurrences in non-doc Python | `ABSENT` |
| 9 | Image preprocessing asset identity (`preprocessor_config.json` digest) | Yes | `model_space.py:126-131` | `IMPLEMENTED_EXECUTED` |
| 10 | Image preprocessing *parameters* (resize/crop/mean/std/rescale) parsed and bound | **No** — the file is hashed, never parsed; profile `image_size`/`patch_size` never checked against it | `model_space.py:126-131`; `model_profile.py:86-95` | `ABSENT` (parse/binding) / `DECLARED_ONLY` (requirement `siglip2_native.py:42`) |
| 11 | Processor invocation for images | V1 code path only | `siglip_local.py:123`; `embedding.py:199-236` | `NOT_OBSERVED` |
| 12 | Any SigLIP2 (V2) processor/tokenizer path | **No** | `open_siglip2_session` refuses without loader (`siglip2_native.py:200-203`); zero SigLIP2 processor classes repo-wide | `ABSENT` |
| 13 | Pooling = `pooler_output` extraction (V1) | Yes (V1) | `siglip_local.py:81-103`; `embedding.py:112-119` | `IMPLEMENTED_EXECUTED` against tensor doubles; authentic `NOT_OBSERVED` |
| 14 | Mean/attention-mask token pooling | **No** — must not be conflated with `MEAN_TARGET_SLOTS` temporal pooling (`src/gate0/arms/semantic.py:127`) | absent | `ABSENT` |
| 15 | Pooled-embedding contract pinned for V2 | **No** | requirement string only, `siglip2_native.py:44` | `DECLARED_ONLY` |
| 16 | L2 normalization | Yes | `embedding.py:139-149`; `model_space.py:36`; `model_profile.py:82-95` | `IMPLEMENTED_EXECUTED` |
| 17 | Embedding dimension 768 / 1152 | Yes | `model_profile.py:16-26`, `:45-66`, `:201-204` | `IMPLEMENTED_EXECUTED` |
| 18 | Precision policy *applied* to compute | **No** — ids/versions validated only | `model_profile.py:32-37`, `:116-125`; requirement `siglip2_native.py:43` | `DECLARED_ONLY` |
| 19 | Device backend enforced, no silent CPU fallback | Partially — validated and mismatch-refused, but no device placement code | `model_profile.py:31`, `:115`; `siglip2_native.py:158-164`, `:196-199` | `DECLARED_ONLY` |
| 20 | Offline/safe loader flags (`local_files_only=True`, `trust_remote_code=False`, `use_safetensors=True`) | V1 only | `siglip_local.py:61-66`; requirement `siglip2_native.py:45` | `NOT_OBSERVED` |
| 21 | Authentic session open | **No** — refused by design | `siglip2_native.py:200-203`, `:223-226` | `ABSENT` |
| 22 | Downstream refusal when a runtime claims authentic identity | Yes | `siglip2_native.py:223-226`; test `test_siglip2_session.py::test_open_refuses_authentic_claim_from_injected_double` (`:241`) | `IMPLEMENTED_EXECUTED` |

---

## 7. Tests that a future authentic implementation would need and that do not exist yet

These are stated as **exact positive/negative assertions**, so they can be lifted directly into a future plan. None of them can pass today: fields 3-5, 8, 10, 12, 14, 18-21 in §6 have no implementation.

### Positive (must pass against authentic assets, offline)

1. **Tokenizer identity resolves.** Open the pinned processor/tokenizer with `local_files_only=True` and assert `tokenizer.vocab_size` equals a value pinned in the contract record; assert the tokenizer class name equals the pinned class. (Today: no such field, no such test.)
2. **Special token ids resolve and are in range.** Assert bos/eos/pad ids equal the pinned ids and are `< vocab_size`; assert the documented 49406/49407 discrepancy is resolved to one pinned pair. (Today: only `siglip2_native.py:41` names it as an unmet requirement.)
3. **Padding length is pinned.** Assert `processor(text=[short, long_text], padding="max_length", return_tensors="pt")["input_ids"].shape == (2, L)` for a pinned `L`, and that the pad token id fills the tail of the short row. (Today `max_length` is never passed; `L` is nowhere declared.)
4. **`attention_mask` is produced and correct.** Assert mask shape equals `input_ids` shape, short row has 0s in the padded tail and 1s on real tokens. (Today: zero `attention_mask` occurrences in code.)
5. **Image preprocessing is bound to the profile.** Assert `processor(images=RGB_image)["pixel_values"].shape == (1, 3, profile.image_size, profile.image_size)`; assert values fall in the declared rescaled range and match the pinned mean/std for a synthetic reference image. (Today the config is hashed but never parsed.)
6. **Pooling is the pinned operation.** Assert authentic `get_text_features(...).pooler_output.shape == (N, profile.embedding_dim)` and assert equality (within tolerance) to a pinned reference vector computed for a fixed text and fixed asset digests; assert it is **not** the mean over token embeddings.
7. **Dimension and normalization hold end-to-end.** Assert authentic text and image embedding width is 768 (base profiles) / 1152 (so400m) and `||row||₂ ≈ 1` within a pinned tolerance.
8. **Identity is bound before and after open.** Assert asset digests recomputed after session open equal the digests recorded before open, and equal the profile's `processor_digest`. (Today: requirement string `siglip2_native.py:46` only.)
9. **Offline and no-network.** Assert `local_files_only=True` / `trust_remote_code=False` / `use_safetensors=True` are the effective arguments, and assert zero socket creation / zero HTTP during open+encode.
10. **Determinism.** Same text twice in one session yields identical token ids and bit-identical (or toleranced per precision policy) embeddings.
11. **Device no-silent-fallback.** On a device-mismatch profile request, assert an explicit refusal rather than a CPU fallback (today only the declared-device comparison exists: `siglip2_native.py:196-199`).

### Negative (must fail closed)

12. **Asset digest mismatch refuses.** Corrupt one tokenizer/config file → `MODEL_PROFILE_PROCESSOR_ASSET_DIGEST_MISMATCH` (exists as a validator code, `model_profile.py:161`; no authentic-asset test).
13. **Vocab/special-token mismatch refuses.** Pin a wrong vocab size or a special-token id outside the vocabulary → explicit contract refusal, never silent continuation.
14. **Padding contract regression.** Call the processor without `padding="max_length"` and assert the contract check fails (the preserved spike recorded 7/7 MISS when the flag was omitted — `model_space.py:31`), so the guard must be enforced in code, not just documented.
15. **Image-size/patch-size drift refuses.** Point at a bundle whose preprocessor size differs from `profile.image_size` → refusal (today `image_size`/`patch_size` are validated only against the closed spec, never against the bundle).
16. **Pooling drift refuses.** An implementation whose pooled output equals token-mean pooling, or whose width differs from `embedding_dim`, is refused (`ADAPTER_OUTPUT_SHAPE_INVALID`, `siglip2_native.py:72-74`; a semantic pooling check does not exist).
17. **Unexpected processor outputs refuse.** Extra/unknown processor keys (e.g. `token_type_ids`) or missing `input_ids`/`pixel_values` → explicit refusal.
18. **Authentic-claim guard stays.** Injected double with `authentic=True` → `SIGLIP2_AUTHENTIC_HANDOFF_REQUIRES_NATIVE_ACCEPTANCE` (`test_siglip2_session.py:241`; keep as a permanent regression).
19. **Non-SigLIP2 profile cannot enter V2 boundary.** V1 profile → `SIGLIP2_PROFILE_REQUIRED` (`siglip2_native.py:189`).
20. **Revision mismatch refuses.** Model revision != `frozen_revision` → explicit refusal before any encode call.
21. **No model-asset read during open.** Keep `test_open_and_encode_never_read_model_assets` (`test_siglip2_session.py:407`) green for the source boundary, and add its authentic counterpart asserting exactly *which* files are read (and that nothing outside the pinned asset set is touched).

---

## 8. Limits of this lane (explicitly not claimed)

- No authentic model bundle, tokenizer file, or processor config was inspected, downloaded, or opened. All statements about what `transformers.SiglipProcessor` does internally are `NOT_OBSERVED` here; this lane only establishes that the repository does not implement that behaviour itself.
- Runtime behaviour is asserted only where a test was run (§5). Everything else is static reading of source at `7b72e2b`.
- The `src/gate0/adapters/siglip_local.py` and `experiments/persistent_local_index/embedding.py` V1 paths are described as *implemented code*; they are **not** claimed to work, because the only executed evidence in this repository uses in-memory doubles.
- This lane wrote exactly one file (this document). No source, test, schema, or config file was modified; nothing was committed or pushed.
