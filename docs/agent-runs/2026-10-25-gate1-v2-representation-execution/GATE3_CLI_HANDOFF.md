# Gate-3 CLI Integration Handoff — V2 Representation Runtime Seam

**From:** Gate-1 Implementation Root (`2026-10-25-gate1-v2-representation-execution`)
**To:** Gate-3 CLI integration owner
**Base:** `fe2e5352a284f0ce39012eb42f062cd3a47681e2`; implementation head `4815ff0ce`
**Status:** interface handoff only — Gate 1 did **not** edit `src/vip_fvs/cli.py`, `embedding.py`,
`local_model.py`, `local_semantic.py`, or any shared interface.

## 1. What Gate 1 now provides (stable source contracts)

`experiments/persistent_local_index/siglip2_native.py`:

```python
class Siglip2Session(Protocol):
    profile: ModelProfile
    runtime_identity: str
    authentic: bool
    def encode_image_paths(self, paths: Sequence[Path]) -> np.ndarray: ...
    def encode_texts(self, texts: Sequence[str]) -> np.ndarray: ...

def open_siglip2_session(
    profile: ModelProfile,
    model_root: Path,
    *,
    device: str,
    loader: Callable[[Path, str], Any] | None = None,
) -> Siglip2Session: ...
```

- `loader` is the only authentic-factory seam; there is no default loader by design.
- `authentic=True` is refused for any injected double
  (`SIGLIP2_AUTHENTIC_HANDOFF_REQUIRES_NATIVE_ACCEPTANCE`); returning a session from this boundary is
  **not** native acceptance.
- Error codes to surface/translate, in order: `SIGLIP2_PROFILE_REQUIRED`,
  `SIGLIP2_MODEL_ROOT_MUST_BE_ABSOLUTE`, `SIGLIP2_MODEL_ROOT_NOT_FOUND`,
  `SIGLIP2_DEVICE_PROFILE_MISMATCH:{device}!={expected}`,
  `SIGLIP2_AUTHENTIC_RUNTIME_UNAVAILABLE:source_only_loader_required`, `SIGLIP2_LOADER_REQUIRED`,
  `SIGLIP2_SESSION_IMPLEMENTATION_REQUIRED`, `SIGLIP2_SESSION_INTERFACE_INCOMPLETE:{missing}`,
  `SIGLIP2_SESSION_IDENTITY_REQUIRED`, `SIGLIP2_SESSION_PROFILE_MISMATCH`,
  `SIGLIP2_AUTHENTIC_HANDOFF_REQUIRES_NATIVE_ACCEPTANCE`.
- `AUTHENTIC_SESSION_REQUIREMENTS` is the eight-item checklist an authentic loader must satisfy; treat it
  as the acceptance checklist for native work, not as evidence that any item is done.

`experiments/persistent_local_index/model_profile.py` /
`model_space.py` (already merged before this run):

- `profile_semantic_space(profile) -> SemanticSpace`, `profile_row_width_bytes(profile) -> int`
  (3072 bytes at 768-D, 4608 bytes at 1152-D); use the profile, never CLI strings, to build the
  `GenerationSpec`/space.
- `build_generation_spec(profile_semantic_space(profile))` is the correct identity path for V2.

`experiments/persistent_local_index/storage.py`:

- `require_committed_geometry(committed_rows, committed_bytes, row_width_bytes)` is now shared by writer
  and read paths; any alternative index backend must honor the same invariant
  (`COMMITTED_ROWS_BYTES_DISAGREE` / `COMMITTED_BYTES_NOT_ROW_ALIGNED`).

## 2. Current CLI behavior (verified read-only at base)

- `--model-profile-json` is **synthetic-only**: `_fake_profile_runtime()` reads the profile JSON and calls
  `embedding.build_fake_profile_runtime(profile)`; the real mode refuses profile JSON
  (`MODEL_PROFILE_JSON_REQUIRES_EXPLICIT_FAKE_MODE`) and mixed fake/real inputs
  (`FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS`).
- The real V1 path (`_real_runtime`, `src/vip_fvs/cli.py:369+`) verifies the pre-registered source snapshot
  **before** runtime construction, then builds a V1 `SemanticSpace` from V1 constants and
  `open_local_model(spec, loader=lambda root, device: load_session(...))`, and wraps it via
  `checked_runtime(..., fake=False)`.
- Index/query consume `checked.image_embedder` / `checked.text_embedder`
  (`src/vip_fvs/coordinator.py:168`, `:201`; `src/vip_fvs/semantic_index.py:46`, `:52`).

## 3. Changes Gate-3 must make (its ownership, its grant)

1. **Authentic V2 real-mode branch.** When a V2 profile JSON is selected in real mode, build the space via
   `profile_semantic_space(profile)` + `build_generation_spec(...)`, open the runtime via
   `open_siglip2_session(profile, model_root, device=device, loader=<authentic loader>)`, and wrap it as
   `checked_runtime(image_embedder=session.encode_image_paths,
   text_embedder=session.encode_texts, semantic_space=space, fake=False,
   runtime_identity=session.runtime_identity)`.
2. **Preserve source-capture ordering.** The pre-registered source snapshot must be verified **before**
   any runtime construction/open, so an unauthorized source path cannot initialize a model
   (`test_rejected_source_does_not_open_v2_model`).
3. **Preserve V1 default behavior byte-for-byte.** No-flag / `--model-identity` V1 behavior must be
   unchanged; V2 selection must be an explicit separate branch, and the synthetic fake path
   (`build_fake_profile_runtime`) must keep working under T5-SYN.
4. **No silent CPU fallback.** Device must equal the profile-pinned backend mapping
   (`cpu`/`pytorch-cpu`→`cpu`, `pytorch-mps`→`mps`); an unavailable MPS request must fail, not fall back.
5. **Keep distinct representation identities.** V1 768-D and V2-Base 768-D spaces/generations must never
   match (`test_v1_and_v2_base_768_spaces_never_match`); query must keep the existing manifest/space
   compatibility refusals.
6. **Do not fabricate identity.** Runtime identity, processor/tokenizer digests and revision must come from
   the authentic loader; synthetic fixtures must stay `fake=True`/`authentic=False`.

## 4. Tests Gate-3 should add/keep (ADR-0002 review-focus names)

- `test_v1_and_v2_base_768_spaces_never_match`
- `test_1152_tail_reconciles_only_uncommitted_bytes`
- `test_siglip2_text_special_token_contract_rejects_inconsistent_ids`
- `test_rejected_source_does_not_open_v2_model`
- `test_so400m_memory_or_mps_blocked_without_load`
- plus negative CLI tests: profile JSON in real mode without authentic authorization, fake+real ambiguity,
  device/profile mismatch, incomplete loader, authentic-claim refusal from a double.

## 5. Blocking dependencies for the real path

- Gate B / Task 0 receipt is not satisfied; the authentic Task 4/5 source-only exception is
  `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION` (PENDING Owner decision).
- No model acquisition/download, authentic model execution, MPS inference, provider calls, real media, or
  three-arm benchmark are authorized by the Gate-1 run.
- Until then, Gate 3 may wire and test the seam with injected doubles only; those tests must not be
  presented as native acceptance evidence.
