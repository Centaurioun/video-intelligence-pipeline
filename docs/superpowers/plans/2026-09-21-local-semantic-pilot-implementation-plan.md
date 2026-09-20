# Local Semantic Pilot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restore the already-proven frozen local SigLIP embedding path, bind it to the current persistent semantic index and FVS retrieval seam, and deliver a fail-closed Local Semantic Pilot implementation that is fully testable without downloading a model or running real media.

**Architecture:** Keep real model loading and semantic-space identity inside `persistent_local_index`; keep `vip_fvs` as orchestration only. A narrow local-model contract validates immutable local assets and constructs image/text embedding closures plus the existing `SemanticSpace`. Real-media execution remains behind an explicit pilot-authorization gate; the implementation milestone exercises the whole path with stubs/synthetic fixtures only.

**Tech Stack:** Python 3.14 historical local runtime, PyTorch 2.14, Transformers 5.17, NumPy, Pillow, FFmpeg/ffprobe, SQLite/memmap persistent index, pytest, Apple MPS where explicitly requested.

**Spec:** `docs/superpowers/specs/2026-09-21-local-semantic-pilot-design.md` at approved spec commit `767b0f1b4fdad147ca4314076ca0829772f49a5d`.

## Global Constraints

- Implementation branch: create `integration/local-semantic-pilot-v1` from `integration/functional-vertical-slice-v1@48d8889e2bc36f808128250bc67e794ff49b43f3`; do **not** implement from canonical `main` or the planning branch.
- Real-model lineage source: `experiment/persistent-local-semantic-index-v1@93f5d362091555937bf00ed221bb8dc24d656573`.
- Historical SigLIP adapter lineage source: `experiment/single-video-semantic-spike-v1@0c14fce1fa979d466292fbd5cfd1e876bfacee92`.
- Frozen model identity: `google/siglip-base-patch16-224`.
- Frozen revision: `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`.
- Frozen weights SHA-256: `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.
- Recorded local model root: `/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`.
- Recorded compatible runtime: `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv`.
- No dependency installation, model download/change, provider/cloud/network inference, protected/archive media, real-media pilot execution, production export, Gate promotion, or destructive Git in this implementation milestone.
- Model execution on real media is **not** part of this implementation plan. Real pilot execution requires a later explicit owner authorization naming the exact source file(s), model/runtime roots, index/output roots, purpose, and allowed stages.
- Source media are immutable.
- Semantic timestamps remain candidate evidence only; exact refinement remains measured source-native integer PTS + timebase.
- Never infer VFR frame positions from seconds × nominal FPS.
- `padding="max_length"` is load-bearing and must remain part of semantic-space identity.
- Missing/mismatched local assets fail closed; no hidden download and no provider fallback.
- `--fake-embedder` remains visibly synthetic/testing-only.
- The historical persistent-index index CLI keeps `--input`; do not add an alias unless separately designed.
- Active execution branch must be checkpoint-pushed after coherent integration batches and synchronized before terminal response under the repository remote-durability protocol.
- Canonical `main` is never automatically merged.

## Review Focus

1. **Model files change after an earlier inventory check:** real mode must revalidate the weights/processor contract immediately before constructing the session; pinned by Task 2 `test_assets_are_revalidated_before_runtime_open`.
2. **A caller supplies a real-media path but no exact pilot authorization:** the system must stop before decode, thumbnail generation, model load, or index mutation; pinned by Task 6 `test_missing_authorization_stops_before_processing`.
3. **Processor/padding identity changes while an older generation exists:** query/index must reject the old generation rather than mix vectors; pinned by Task 4 `test_text_contract_change_creates_incompatible_space`.
4. **Requested MPS is unavailable:** fail loudly without CPU fallback; pinned by Task 1 historical `test_requested_mps_unavailable_fails_loudly` and Task 2 `test_requested_device_is_preserved`.
5. **Real FVS configuration accidentally falls back to fake embeddings:** real mode must require checked local components and expose `fake_embedder_used=False`; pinned by Task 3 `test_real_mode_never_falls_back_to_fake`.

---

## File Map

### Restore from immutable historical lineage

- Create from `0c14fce1...`: `src/gate0/adapters/siglip_local.py` — frozen local-only Transformers adapter; preserve `padding="max_length"`, `local_files_only=True`, `trust_remote_code=False`, safetensors, and digest-before-load behavior.
- Create from `93f5d362...`: `experiments/persistent_local_index/embedding.py` — batch image/text embedding session wrapper with explicit CPU/MPS discipline.
- Create/minimally adapt from `93f5d362...`: `experiments/persistent_local_index/cli.py` — persistent index/query developer CLI.
- Restore: `experiments/persistent_local_index/tests/test_embedding.py` and the missing CLI-specific portions of `test_cli_e2e.py` needed by the current integrated closure.

### New focused modules

- Create: `experiments/persistent_local_index/local_model.py` — local asset contract, immutable identity validation, semantic-space construction, and runtime-opening boundary.
- Create: `experiments/persistent_local_index/tests/test_local_model.py`.
- Create: `src/vip_fvs/local_semantic.py` — FVS-facing configuration and adapter from checked persistent-index local runtime to `retrieval_adapter.retrieve`; it owns no Transformers/model logic.
- Create: `src/vip_fvs/pilot_authorization.py` — parse/validate the exact single-file developer-local pilot authorization record and fail closed before processing.
- Create: `src/vip_fvs/pilot_report.py` — versioned seven-query quality/performance report schema and aggregation only; no model ranking logic.
- Create: `tests/vip_fvs/helpers.py` — reusable synthetic semantic-space/model-contract test builders.\n- Create: `tests/vip_fvs/unit/test_local_semantic.py`.
- Create: `tests/vip_fvs/unit/test_pilot_authorization.py`.
- Create: `tests/vip_fvs/unit/test_pilot_report.py`.
- Create: `tests/vip_fvs/integration/test_local_semantic_synthetic.py`.

### Modify existing integration surfaces

- Modify: `src/vip_fvs/coordinator.py` — accept explicit local-semantic configuration and authorization boundary while leaving existing fake/synthetic path behavior unchanged.
- Modify: `src/vip_fvs/cli.py` — add explicit real-local model/runtime/authorization options; no inferred defaults that hide provenance.
- Modify: `src/vip_fvs/retrieval_adapter.py` only if required to preserve/return additional semantic-space/invocation provenance; do not move model loading here.
- Modify: `experiments/persistent_local_index/model_space.py` only if a missing explicit helper is needed; do not change existing identity semantics.

---

### Task 1: Restore the Proven Local SigLIP Embedding Closure

**Files:**
- Create: `src/gate0/adapters/siglip_local.py`
- Create: `experiments/persistent_local_index/embedding.py`
- Restore: `experiments/persistent_local_index/tests/test_embedding.py`
- Test: `experiments/persistent_local_index/tests/test_embedding.py`

**Interfaces:**
- Consumes: existing `gate0.adapters.embedding.EmbeddingAdapter`, `EmbeddingResult`; `persistent_local_index.model_space.EMBEDDING_DIM`, `TEXT_PREPROCESSING_CONTRACT`.
- Produces: `LocalSiglipSession`, `require_device(device: str) -> str`, `load_session(model_root: Path, expected_weights_sha256: str, *, device: str) -> LocalSiglipSession`, `embed_images(session, paths, *, batch_size=8) -> np.ndarray`, `embed_texts(session, texts) -> np.ndarray`.

- [ ] **Step 1: Restore the historical tests first and verify the current integrated branch is RED**

Restore `test_embedding.py` from `93f5d362...` without weakening assertions.

Run:

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest experiments/persistent_local_index/tests/test_embedding.py -q
```

Expected: FAIL during import because `persistent_local_index.embedding` is absent.

- [ ] **Step 2: Restore the exact proven SigLIP adapter**

Copy `src/gate0/adapters/siglip_local.py` from `0c14fce1...`. Preserve the load-bearing calls:

```python
model = SiglipModel.from_pretrained(
    str(root),
    local_files_only=True,
    trust_remote_code=False,
    use_safetensors=True,
)
processor = SiglipProcessor.from_pretrained(
    str(root),
    local_files_only=True,
    trust_remote_code=False,
)
...
inputs = self.processor(
    text=value,
    padding="max_length",
    return_tensors="pt",
)
```

Do not add a model-id/network path.

- [ ] **Step 3: Restore `persistent_local_index.embedding`**

Restore from `93f5d362...` and keep the explicit MPS guard:

```python
def require_device(device: str) -> str:
    if device not in ("cpu", "mps"):
        raise ValueError(f"UNSUPPORTED_DEVICE:{device!r}")
    if device == "mps" and not _mps_available():
        raise RuntimeError("MPS_REQUESTED_BUT_UNAVAILABLE")
    return device
```

- [ ] **Step 4: Run focused GREEN and historical text-padding regression**

Run:

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest   experiments/persistent_local_index/tests/test_embedding.py   experiments/single-video-semantic-spike/test_text_padding_regression.py -q
```

Expected: exit 0; selected tests PASS. No model inference is required by these tests.

- [ ] **Step 5: Commit**

```bash
git add src/gate0/adapters/siglip_local.py         experiments/persistent_local_index/embedding.py         experiments/persistent_local_index/tests/test_embedding.py
git commit -m "feat: restore local SigLIP embedding seam"
```

---

### Task 2: Add the Fail-Closed Local Model / Offline Contract

**Files:**
- Create: `experiments/persistent_local_index/local_model.py`
- Create: `experiments/persistent_local_index/tests/test_local_model.py`
- Modify: `experiments/persistent_local_index/embedding.py`
- Test: `experiments/persistent_local_index/tests/test_local_model.py`

**Interfaces:**
- Consumes: `digest_file`, `digest_processor_assets`, `digest_image_preprocessing_assets`, `SemanticSpace`, `TEXT_PREPROCESSING_CONTRACT`, `load_session`.
- Produces:

```python
@dataclass(frozen=True)
class LocalModelContract:
    model_root: Path
    model_identity: str
    model_revision: str
    weights_sha256: str
    device: str

@dataclass(frozen=True)
class ValidatedLocalModel:
    contract: LocalModelContract
    processor_digest: str
    image_preprocessing_digest: str
    semantic_space: SemanticSpace

def validate_local_model(contract: LocalModelContract) -> ValidatedLocalModel: ...
def open_local_runtime(validated: ValidatedLocalModel) -> LocalSiglipSession: ...
```

- [ ] **Step 1: Write RED tests for absolute-local-only and identity checks**

Create tests such as:

```python
def test_digest_mismatch_fails_before_runtime_open(tmp_path, monkeypatch):
    root = make_model_root(tmp_path / "model")
    (root / "model.safetensors").write_bytes(b"wrong")
    opened = []
    monkeypatch.setattr(local_model, "load_session", lambda *a, **k: opened.append(True))
    contract = LocalModelContract(
        model_root=root.resolve(),
        model_identity="google/siglip-base-patch16-224",
        model_revision=REVISION,
        weights_sha256="0" * 64,
        device="cpu",
    )
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        validate_local_model(contract)
    assert opened == []

def test_model_root_must_be_absolute():
    contract = LocalModelContract(
        model_root=Path("relative/model"),
        model_identity="google/siglip-base-patch16-224",
        model_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        device="cpu",
    )
    with pytest.raises(ValueError, match="MODEL_PATH_MUST_BE_ABSOLUTE"):
        validate_local_model(contract)

def test_text_contract_change_creates_incompatible_space(validated):
    changed = dataclasses.replace(
        validated.semantic_space,
        text_preprocessing_contract="padding=longest",
    )
    assert semantic_space_id(changed) != semantic_space_id(validated.semantic_space)
```

Run:

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest   experiments/persistent_local_index/tests/test_local_model.py -q
```

Expected: FAIL because the module/interfaces do not yet exist.

- [ ] **Step 2: Implement local validation without loading**

Implement `validate_local_model()` so it:
1. requires an absolute existing directory;
2. hashes `model.safetensors`;
3. requires exact weights digest;
4. hashes all `PROCESSOR_ASSETS`;
5. hashes `preprocessor_config.json`;
6. validates explicit device with `require_device`;
7. constructs `SemanticSpace` from those exact values.

Do not call Transformers here.

- [ ] **Step 3: Implement runtime open as a second boundary**

```python
def open_local_runtime(validated: ValidatedLocalModel) -> LocalSiglipSession:
    # Revalidate immediately before construction to catch local asset replacement.
    fresh = validate_local_model(validated.contract)
    if fresh.semantic_space != validated.semantic_space:
        raise ValueError("MODEL_ASSET_IDENTITY_CHANGED")
    return load_session(
        fresh.contract.model_root,
        fresh.contract.weights_sha256,
        device=fresh.contract.device,
    )
```

This pins Review Focus #1.

- [ ] **Step 4: Add an offline-loader assertion**

Monkeypatch the historical adapter's Transformers classes and assert the adapter calls them with `local_files_only=True`, `trust_remote_code=False`, and no remote model identifier. Preserve `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.

- [ ] **Step 5: Run GREEN + embedding regression and commit**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest   experiments/persistent_local_index/tests/test_local_model.py   experiments/persistent_local_index/tests/test_embedding.py -q
```

Expected: exit 0; selected tests PASS.

```bash
git add experiments/persistent_local_index/local_model.py         experiments/persistent_local_index/embedding.py         experiments/persistent_local_index/tests/test_local_model.py
git commit -m "feat: add fail-closed local model contract"
```

---

### Task 3: Restore the Persistent Index CLI and Wire Real Retrieval into FVS

**Files:**
- Create/minimally adapt: `experiments/persistent_local_index/cli.py`
- Create: `src/vip_fvs/local_semantic.py`
- Modify: `src/vip_fvs/retrieval_adapter.py` only if extra provenance must be exposed
- Modify: `src/vip_fvs/coordinator.py`
- Modify: `src/vip_fvs/cli.py`
- Restore/update: `experiments/persistent_local_index/tests/test_cli_e2e.py`
- Create: `tests/vip_fvs/unit/test_local_semantic.py`

**Interfaces:**
- Consumes: `validate_local_model`, `open_local_runtime`, `embed_images`, `embed_texts`, `retrieve(...)`.
- Produces:

```python
@dataclass(frozen=True)
class LocalSemanticConfig:
    contract: LocalModelContract

@dataclass(frozen=True)
class LocalSemanticRuntime:
    semantic_space: SemanticSpace
    image_embedder: Callable[[Sequence[Path]], np.ndarray]
    text_embedder: Callable[[Sequence[str]], np.ndarray]

def build_local_semantic_runtime(config: LocalSemanticConfig) -> LocalSemanticRuntime: ...
```

- [ ] **Step 1: Restore historical CLI tests and verify RED**

Restore the missing CLI collection surface from `93f5d362...`.

Run:

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest   experiments/persistent_local_index/tests/test_cli_e2e.py -q
```

Expected: FAIL because `persistent_local_index.cli` is absent.

- [ ] **Step 2: Restore CLI with `--input`, then route model identity through Task 2**

Preserve the historical command names:

```text
persistent_local_index index --input ...
persistent_local_index query --index-root ... --query ...
```

Replace duplicate private semantic-space derivation with Task 2's `validate_local_model` result where practical. Fake CLI mode remains available only as hidden/synthetic test plumbing.

- [ ] **Step 3: Write RED FVS real-mode tests**

Example:

```python
def test_real_mode_never_falls_back_to_fake(monkeypatch, source_binding, tmp_path):
    import numpy as np
    from persistent_local_index.model_space import build_generation_spec
    from tests.vip_fvs.helpers import make_local_model_contract, make_semantic_space

    def image_embedder(paths):
        return np.tile(np.eye(1, 768, dtype=np.float32), (len(paths), 1))

    def text_embedder(texts):
        return np.tile(np.eye(1, 768, dtype=np.float32), (len(texts), 1))

    runtime = LocalSemanticRuntime(
        semantic_space=make_semantic_space(),
        image_embedder=image_embedder,
        text_embedder=text_embedder,
    )
    monkeypatch.setattr(local_semantic, "build_local_semantic_runtime", lambda config: runtime)
    result = run_retrieval(
        source_binding,
        "a dancer",
        tmp_path / "index",
        LocalSemanticConfig(contract=make_local_model_contract(tmp_path)),
    )
    assert result.fake_embedder_used is False
    assert result.space_id == build_generation_spec(runtime.semantic_space).space_id
```

Also assert missing config fails with `REAL_EMBEDDING_CONFIG_REQUIRED`; do not instantiate the real model in tests.

- [ ] **Step 4: Implement the FVS-facing adapter**

`src/vip_fvs/local_semantic.py` calls Task 2's checked persistent-index runtime and passes only:
- `semantic_space`
- image callable
- text callable

to `retrieval_adapter.retrieve(... fake_embedder=False ...)`.

Do not import Transformers from `vip_fvs`.

- [ ] **Step 5: Extend `vip-fvs run` arguments without changing fake-mode defaults**

Add explicit arguments for:
- `--model-root`
- `--weights-sha256`
- `--model-identity`
- `--model-revision`
- `--device cpu|mps`
- `--pilot-authorization`

Do not infer model identity from directory names in real mode.

- [ ] **Step 6: Run focused GREEN + existing FVS fake-path regression and commit**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest   experiments/persistent_local_index/tests/test_cli_e2e.py   tests/vip_fvs/unit/test_local_semantic.py   tests/vip_fvs/unit/test_retrieval_adapter.py   tests/vip_fvs/unit/test_coordinator.py -q
```

Expected: exit 0; selected tests PASS.

```bash
git add experiments/persistent_local_index/cli.py         experiments/persistent_local_index/tests/test_cli_e2e.py         src/vip_fvs/local_semantic.py src/vip_fvs/retrieval_adapter.py         src/vip_fvs/coordinator.py src/vip_fvs/cli.py         tests/vip_fvs/unit/test_local_semantic.py
git commit -m "feat: wire real local semantic retrieval"
```

---

### Task 4: Pin Generation Identity and Provenance Across the Real Seam

**Files:**
- Modify: `experiments/persistent_local_index/model_space.py` only if a helper is needed
- Modify/Test: `experiments/persistent_local_index/tests/test_model_space.py`
- Modify/Test: `experiments/persistent_local_index/tests/test_search_materialization.py`
- Create: `tests/vip_fvs/adversarial/test_local_semantic_identity.py`

**Interfaces:**
- Consumes: `SemanticSpace`, `GenerationSpec`, `RetrievalResult`.
- Produces: no new public runtime abstraction; this task locks identity/provenance behavior with tests.

- [ ] **Step 1: Write RED adversarial identity tests**

Pin at least:
- weights digest change -> different `space_id`;
- processor digest change -> different `space_id`;
- `padding=max_length` change -> different `space_id`;
- same semantic space but sampling policy change -> different `generation_id`;
- incompatible existing generation cannot be queried.

Example:

```python
def test_text_contract_change_creates_incompatible_space():
    base = make_semantic_space()
    changed = dataclasses.replace(base, text_preprocessing_contract="padding=longest")
    assert semantic_space_id(base) != semantic_space_id(changed)
    with pytest.raises(ValueError, match="SEMANTIC_SPACE_MISMATCH:text_preprocessing_contract"):
        assert_same_space(base, changed)
```

- [ ] **Step 2: Add FVS retrieval provenance assertion**

Assert real-mode `RetrievalResult` exposes:
- `generation_id`
- `space_id`
- `invocation_ref`
- `fake_embedder_used is False`
- hit `source_sha256`, `source_path`, integer `pts`, `timebase_num`, `timebase_den`.

No semantic score becomes binding edit evidence.

- [ ] **Step 3: Implement only missing helper/field propagation**

Do not redesign `SemanticSpace`; the current identity contract already covers the required fields.

- [ ] **Step 4: Run GREEN + persistent search/model-space regression and commit**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest   experiments/persistent_local_index/tests/test_model_space.py   experiments/persistent_local_index/tests/test_search.py   experiments/persistent_local_index/tests/test_search_materialization.py   tests/vip_fvs/adversarial/test_local_semantic_identity.py -q
```

Expected: exit 0; selected tests PASS.

```bash
git add experiments/persistent_local_index/model_space.py         experiments/persistent_local_index/tests/test_model_space.py         experiments/persistent_local_index/tests/test_search_materialization.py         tests/vip_fvs/adversarial/test_local_semantic_identity.py
git commit -m "test: bind local semantic generation identity"
```

---

### Task 5: Add the Fully Synthetic Local-Semantic Acceptance Harness

**Files:**
- Create: `tests/vip_fvs/integration/test_local_semantic_synthetic.py`
- Modify: `src/vip_fvs/coordinator.py` only for dependency injection needed by the test
- Test: existing `tests/vip_fvs/**`

**Interfaces:**
- Consumes: Task 3 real-retrieval configuration surface, but injects stub local runtime rather than loading SigLIP.
- Produces: no new product API.

- [ ] **Step 1: Write a RED end-to-end test using a stubbed “real” runtime**

The test must:
1. materialize the existing synthetic media fixture;
2. provide a `LocalSemanticRuntime` with deterministic **injected** image/text embeddings;
3. run through persistent indexing/search;
4. pass the candidate to existing source-native refinement;
5. preserve explicit synthetic editorial decision;
6. reach render/verifier/QC/receipt;
7. assert `fake_embedder_used=False`;
8. assert no model loader or network function was invoked.

- [ ] **Step 2: Add explicit negative cases**

At minimum:
- missing model config -> `REAL_EMBEDDING_CONFIG_REQUIRED`;
- model loader would be called but authorization absent -> must fail before loader;
- incompatible generation -> fail closed;
- source digest replacement -> fail before refinement;
- semantic candidate remains `binding_eligible=False` until measured refinement.

- [ ] **Step 3: Implement the smallest dependency-injection seam required**

Prefer an injected `runtime_builder` or service object at the FVS boundary rather than global monkeypatch-only production code. Do not create a provider registry.

- [ ] **Step 4: Run full FVS suite**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs -q
```

Expected: exit 0; selected tests PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/vip_fvs/integration/test_local_semantic_synthetic.py         src/vip_fvs/coordinator.py
git commit -m "test: prove synthetic real-semantic FVS wiring"
```

---

### Task 6: Implement the Explicit Real-Pilot Authorization Boundary

**Files:**
- Create: `src/vip_fvs/pilot_authorization.py`
- Create: `tests/vip_fvs/unit/test_pilot_authorization.py`
- Modify: `src/vip_fvs/coordinator.py`
- Modify: `src/vip_fvs/cli.py`

**Interfaces:**
- Produces:

```python
@dataclass(frozen=True)
class PilotAuthorization:
    source_path: Path
    source_sha256: str
    purpose: str
    model_root: Path
    model_revision: str
    weights_sha256: str
    runtime_root: Path
    index_root: Path
    output_root: Path
    allowed_stages: tuple[str, ...]

def load_pilot_authorization(path: Path) -> PilotAuthorization: ...
def require_pilot_authorization(
    authorization: PilotAuthorization,
    *,
    source_path: Path,
    model_contract: LocalModelContract,
    index_root: Path,
    output_root: Path,
) -> None: ...
```

- [ ] **Step 1: Write RED fail-before-processing tests**

Use spies:

```python
def test_missing_authorization_stops_before_processing(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(local_semantic, "build_local_semantic_runtime", lambda *_: calls.append("model"))
    with pytest.raises(ValueError, match="REAL_MEDIA_AUTHORIZATION_REQUIRED"):
        run_vertical_slice(
            tmp_path / "developer.mp4",
            "query",
            tmp_path / "index",
            fake_embedder=False,
            local_semantic_config=fake_config(),
            pilot_authorization=None,
        )
    assert calls == []
```

Also spy on `index_inputs`/decode if necessary to prove nothing processed.

- [ ] **Step 2: Implement exact JSON authorization parsing**

Reject:
- missing fields;
- directory/broad discovery in v1;
- source path mismatch;
- source digest mismatch;
- model root/revision/weights mismatch;
- index/output root mismatch;
- required stage absent.

Do not manufacture an authorization record in product code. The later owner-authorized execution creates the exact artifact.

- [ ] **Step 3: Revalidate immediately before real processing**

Compute the source SHA-256 read-only immediately before the first decode/embed/index action and require it to equal the authorized digest. Then revalidate Task 2 model assets.

- [ ] **Step 4: Run unit + coordinator/CLI negative regressions**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest   tests/vip_fvs/unit/test_pilot_authorization.py   tests/vip_fvs/unit/test_coordinator.py   tests/vip_fvs/integration/test_cli_acceptance.py   tests/vip_fvs/integration/test_local_semantic_synthetic.py -q
```

Expected: exit 0; selected tests PASS. No real media/model execution occurs.

- [ ] **Step 5: Commit**

```bash
git add src/vip_fvs/pilot_authorization.py         src/vip_fvs/coordinator.py src/vip_fvs/cli.py         tests/vip_fvs/unit/test_pilot_authorization.py
git commit -m "feat: gate real local semantic pilot execution"
```

---

### Task 7: Add Versioned Pilot Quality / Performance Reporting and Close the Implementation Milestone

**Files:**
- Create: `src/vip_fvs/pilot_report.py`
- Create: `tests/vip_fvs/unit/test_pilot_report.py`
- Create: `docs/agent-runs/run-20260921-local-semantic-pilot-implementation/LOCAL_SEMANTIC_IMPLEMENTATION_RECEIPT.md` during execution
- Modify: `src/vip_fvs/cli.py` only to emit/report paths if needed

**Interfaces:**
- Produces:

```python
QUALITY_LABELS = ("STRONG", "USEFUL", "WEAK", "MISS", "NOT_OBSERVED")

@dataclass(frozen=True)
class PilotQueryObservation:
    query_id: str
    query: str
    label: str
    best_relevant_rank: int | None
    explanation: str
    generation_id: str
    space_id: str
    source_sha256: str

@dataclass(frozen=True)
class PilotTiming:
    model_load_s: float | None
    decode_sample_s: float | None
    image_embedding_s: float | None
    text_embedding_s: float | None
    search_s: float | None
    total_wall_s: float | None
    source_duration_s: float | None
    device: str
    batch_size: int | None

def build_pilot_report(...) -> dict[str, object]: ...
```

- [ ] **Step 1: Write RED report tests**

Pin:
- only five allowed quality labels;
- raw per-query observations retained;
- `(STRONG + USEFUL) / observed` computed only over observed labels;
- no precision/recall/mAP or exact-boundary field;
- missing timing remains `NOT_OBSERVED`/null rather than zero;
- report contains model/revision/weights/processor/generation/space/source identities;
- a synthetic run is marked `SYNTHETIC_PLUMBING_ONLY`.

- [ ] **Step 2: Implement the report builder**

Do not interpret a report as Gate-1 selection or Gate-2 readiness. Preserve historical seven-query wording as versioned metadata only; do not run it on real media.

- [ ] **Step 3: Run the complete synthetic/local implementation verification**

Fresh commands:

```bash
git diff --check

PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs -q

PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest   experiments/persistent_local_index/tests/test_embedding.py   experiments/persistent_local_index/tests/test_local_model.py   experiments/persistent_local_index/tests/test_model_space.py   experiments/persistent_local_index/tests/test_indexer.py   experiments/persistent_local_index/tests/test_search.py   experiments/persistent_local_index/tests/test_search_materialization.py   experiments/persistent_local_index/tests/test_source_lifecycle.py   experiments/persistent_local_index/tests/test_storage.py   experiments/persistent_local_index/tests/test_media_pts.py   experiments/persistent_local_index/tests/test_cli_e2e.py -q

PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/gate0 -q
PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/gate3/test_fvs_synthetic.py -q
```

Expected: exit 0; selected tests PASS. If a historical test is genuinely outside the restored dependency closure, classify it explicitly rather than silently deleting it.

- [ ] **Step 4: Run actual synthetic CLI acceptance**

Run the existing materialized CFR and VFR fixtures with fake mode, plus the new local-semantic stubbed integration test. Also run a real-mode CLI attempt **without** authorization and prove it exits fail-closed before model/media processing.

Do not run the real model or any developer real-media file in this milestone.

- [ ] **Step 5: Whole-branch review and bounded remediation**

Run one whole-branch review against:
- approved spec `767b0f1...`;
- this plan;
- FVS base `48d8889...`;
- offline/no-download/no-real-media boundaries;
- model-space identity;
- source-native temporal authority.

Classify findings:
- `BLOCKING_FUNCTIONAL`
- `BLOCKING_HARD_BOUNDARY`
- `DEFERRED_HARDENING`
- `NIT`

Resolve load-bearing findings internally with one bounded fix/rereview cycle. Do not create a certification campaign.

- [ ] **Step 6: Commit, push, and verify remote durability**

```bash
git add src/vip_fvs/pilot_report.py tests/vip_fvs/unit/test_pilot_report.py         docs/agent-runs/run-20260921-local-semantic-pilot-implementation/LOCAL_SEMANTIC_IMPLEMENTATION_RECEIPT.md
git commit -m "feat: complete local semantic pilot implementation"
git fetch --prune origin
git push origin integration/local-semantic-pilot-v1
git fetch origin
```

Require:

```text
local integration/local-semantic-pilot-v1 HEAD
==
origin/integration/local-semantic-pilot-v1 HEAD
```

Canonical `main` must remain unchanged.

---

## Dependency / Parallelism Order

The implementation Goal is one owner-facing milestone, not seven owner interactions.

Use this internal DAG:

```text
Task 1 ──> Task 2 ──┬──> Task 3 ──┬──> Task 5 ──┐
                     │             │             │
                     ├──> Task 4 ──┘             ├──> Task 7
                     │                           │
                     └──> Task 6 ────────────────┘
```

Practical rolling-frontier decomposition should split each task into independent writer/read-only shards where ownership permits: historical extraction, tests, offline guards, CLI, provenance adversarial tests, authorization tests, reporting, regression mapping, and reviews can run concurrently. The main agent integrates accepted commits continuously and checkpoint-pushes coherent batches.

Do not force one child per numbered task. Numbered tasks are reviewable product units; the execution Goal may decompose them into roughly 20–40 internal shards when genuinely independent.

---

## Implementation Milestone Terminal Condition

The implementation Goal may return `LOCAL_SEMANTIC_IMPLEMENTATION_READY` only when:

1. historical local SigLIP adapter + persistent embedding/CLI closure are restored;
2. local asset/runtime contract fails closed and performs no hidden download;
3. FVS has an explicit real-local retrieval configuration seam with no fake fallback;
4. semantic-space/generation provenance is pinned by tests;
5. the full synthetic FVS path remains green;
6. real-media execution requires an exact authorization artifact and fails before processing when absent;
7. quality/performance report schema exists and preserves non-claims;
8. focused FVS / persistent-index / Gate-0 / Gate-3 regressions pass;
9. whole-branch review has no unresolved load-bearing finding;
10. `integration/local-semantic-pilot-v1` is remotely synchronized;
11. no model inference on real media, network/provider activity, model download, protected/archive-media access, production export, Gate promotion, or canonical-main merge occurred.

The next step after this implementation milestone is **not automatically real pilot execution**. It is an owner authorization decision for one exact developer-local media pilot.