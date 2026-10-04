# H3-B05 model artifact admission authority inventory

Task: `H3-B05-T1-MODEL-ARTIFACT-ADMISSION-REQUIREMENTS`
Repository base: `0f5b2c22965870578a4f57bd5fdcf84569c07a89`
Phase-A evidence: `2d138a1a19bd3ae68d0d7183294d6a3458143e8f`
Current B05 Frozen Core supplied by the task: `h3-b05-core-v1.0.2`
Semantic-index contract: `vip_fvs_semantic_index` / `e81fd15ee243b59b02bace14131c9d6b39b66701`

## Decision

`MODEL_SELECTION_AUTHORITY_UNRESOLVED`.

Repository authority constrains the family to a SigLIP-compatible local artifact and requires an exact, already-local identity with no download or silent substitution. It does not name one exact production `model_identity` and `frozen_revision`, nor an approved checkpoint manifest. The historical pilot's exact model values are not promoted to current B05 admission authority. No artifact can therefore be declared ready for protected admission.

## Verified repository authority

- The task-supplied B05 v1.0.2 Frozen Core requires semantic-space/model identity to be bound in query authorization; it keeps real query-local fail-closed until the authority source is selected and verified. It prohibits model/checkpoint downloads and silent model-family/runtime substitution. The exact text is in `.orchestration/remaining-work/prompts/H3-B05/v1.0.2/core.md` at the Phase-A evidence head (especially requirements 6 and the prohibited-scope section). The core does not select an exact semantic checkpoint or revision.
- The Phase-A approved B05 design's model section says no acquisition is authorized, the protected snapshot must name one exact already-available artifact by semantic revision and manifest digest, and every model/processor byte must be verified before load: `docs/superpowers/specs/2026-10-04-h3-b05-t1-protected-host-design.md`, section 4.8. This is an admission rule, not an exact model selection.
- Phase A records `required_family` as “SigLIP-compatible local artifact required by approved B05 design; no substitute used” and limits its result to authorized roots: `.orchestration/remaining-work/runs/H3-B05/protected-host-phase-a-20261004/inventory.json` at the evidence commit, lines 104–141. The independent review accepts only that root-scoped conclusion and explicitly leaves outside-root suitability `NOT_OBSERVED`: `.../independent-review.json`, lines 15–17 and 33.
- The current semantic-space implementation fixes the identity fields and shape at `experiments/persistent_local_index/model_space.py:30-79`: `model_identity`, `frozen_revision`, `weights_sha256`, `processor_digest`, `image_preprocessing_digest`, `text_preprocessing_contract`, `embedding_dim`, `dtype`, and `normalization`. It fixes `padding=max_length`, `768`, `float32`, `l2`, and six required processor assets at lines 30–47. These are contract requirements, not values selecting one checkpoint.
- `semantic_space_id` is SHA-256 over UTF-8 canonical JSON of the `SemanticSpace` dataclass mapping at `model_space.py:90-92,139-142`. Processor digest is SHA-256 over sorted asset names plus NUL plus each asset SHA-256 plus newline at lines 107–123. `image_preprocessing_digest` is the raw SHA-256 of `preprocessor_config.json` at lines 126–131.
- The current runtime boundary requires a 40-hex frozen revision, exact weights digest, processor digest, revision metadata and offline-only mode before open: `experiments/persistent_local_index/local_model.py:19-35,100-147`. Its concrete local loader currently models a single `model.safetensors` file (`:121-135`); the admission schema below explicitly covers one or more weight shards and is a proposed release-manifest layer, not a claim that this loader already implements sharded verification.
- Resource-policy v5 disallows model-checkpoint downloads, provider model activity and unrelated network activity: `docs/portfolio/portfolio-v1/resource-policy-v5.yaml:128-144`.

## Historical experiment evidence (not current admission authority)

The local real-semantic pilot recorded `google/siglip-base-patch16-224`, revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, processor digest `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980`, and space ID `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a`: `docs/agent-runs/run-20260921-local-semantic-real-pilot/normalized-results.json:12-22`.

That ledger records a bounded, separately authorized one-source pilot and a PASS disposition (`ledger.md:12-25,33-37`). It does not approve production or protected-host model selection. Its normalized result has no `image_preprocessing_digest` field, exact protected release manifest, full weight-shard list, or publication generation. The pilot cannot satisfy the current complete admission identity without a new exact owner decision and independent byte verification.

The FVS `OWNER_AUTHORIZATION_REQUEST.md:14-20` repeats those values as repository-resolved values that still require owner confirmation; the document says it is a request, not authorization (`:1-5,39-53`). It is not a current artifact approval.

## Research recommendation (not authority)

`docs/research/pre-astra/03-local-embeddings.md:130-145,232-258` recommends identifying model family, exact model ID/revision, weight digest, runtime/quantization, processor revision, preprocessing, and output geometry in a content-addressed space. It explicitly leaves the exact model/checkpoint reversible (`:369-382`) and records no local checkpoint verification (`:260-269`). It supports the shape of the manifest only; it does not choose an artifact.

## Test fixtures (not artifact evidence)

Tests under `tests/vip_fvs/` include synthetic/fake model names, zero digests, and `NOT_OBSERVED` space identity. For example, `tests/vip_fvs/helpers.py:26-62` and `src/vip_fvs/retrieval_adapter.py:77-89` identify fake/synthetic paths explicitly. They demonstrate fail-closed interface behavior only. No fixture value is promoted to an approved model or digest.

## Existing generation evidence

No checked-in real approved `GenerationSpec` record was found containing the full current semantic identity, including `image_preprocessing_digest`. The historical pilot record contains five useful historical values but is missing that field and lacks protected release provenance. Synthetic generation fixtures are not suitable. The exact `space_id` for a future protected release is therefore not currently derivable.

## Local artifact observation

The Phase-A search scope is limited to:

1. `/Users/yusuf/.cache/huggingface/hub` — enumerate immediate model entries and inspect only small snapshot `config.json` metadata;
2. `/Users/yusuf/.lmstudio/models` — filename inventory through maximum depth 5;
3. `/Users/yusuf/Repos/video-intelligence-pipeline` — matching names through maximum depth 5.

Phase A found no suitable SigLIP-compatible artifact in those roots and did not inspect weights, calculate a model digest, or claim host-wide absence. This turn repeated only bounded name/config metadata checks within those same roots. It found zero SigLIP config matches among six small Hugging Face snapshot configs; LM Studio entries were nonmatching `.gguf` models; repository matches were source/docs and a Git worktree metadata path, not a complete model release. No candidate path, shard list, bytes, owner/mode, size, processor digest, weight digest, or semantic-space ID was observed. Outside those three roots remains `NOT_OBSERVED`.

Detailed machine-readable observations are in `local-artifact-inventory.json`.

## Future owner authorization required for acquisition

If the exact approved artifact is not already present, a separate explicit owner authorization must name all of the following before acquisition begins:

- exact model family, `model_identity`, and immutable `frozen_revision`;
- trusted source and exact repository/object or source release identity;
- expected closed relative file set, including every weight shard and required processor/tokenizer/config asset, plus expected byte sizes and digests or a trusted verification procedure that establishes them;
- independent verification method and authority for accepting the resulting `weights_sha256`, `processor_digest`, `image_preprocessing_digest`, and `space_id`;
- explicitly bounded network scope and allowed source endpoints, or a statement that bytes are supplied offline; no implied provider/model API use;
- exact protected release storage destination and publication generation policy;
- license and redistribution/use restriction review for the named artifact;
- explicit no-fallback rule, and approval for any additional runtime/quantization metadata that affects identity.

This task performed none of that acquisition work. No model was downloaded, loaded, or sent to a provider. Git remote fetches occurred only for required repository synchronization; artifact/model network access was not used.
