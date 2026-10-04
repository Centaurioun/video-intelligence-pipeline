# H3-B05 exact model-selection decision dossier

**Task:** `H3-B05-T1-EXACT-MODEL-SELECTION-DECISION-DOSSIER`

**Status:** `B05_MODEL_SELECTION_DECISION_PACKET_READY`

**Evidence base:** Phase-A commit `2d138a1a19bd3ae68d0d7183294d6a3458143e8f`; model-admission audit branch `codex/h3-b05-t1-model-artifact-admission-20261004` at `88b412d8a3dfcf3fff78eb3c29ea916bd216ce79`

**Dossier branch base:** `88b412d8a3dfcf3fff78eb3c29ea916bd216ce79`

## Decision state

Current B05 authority does not uniquely mandate an exact `model_identity` and immutable revision. It constrains the family to a SigLIP-compatible local artifact and requires exact artifact admission, while leaving exact B05 selection unresolved. Therefore the status is `B05_MODEL_SELECTION_DECISION_PACKET_READY`; it is not `B05_MODEL_SELECTION_ALREADY_DETERMINED`.

The historical exact candidate is `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`. Repository records describe it as the preferred/acquired Gate-0 artifact and as the model in a one-source pilot. Those records do not select it for current B05 authority. No `main`, `latest`, or mutable branch value was substituted.

## Candidate classification

| Candidate | Classification | Exact revision | Current B05 status |
|---|---|---|---|
| `google/siglip-base-patch16-224` | `HISTORICAL_PILOT_ONLY` | `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` observed historically | Not selected or authorized as exact B05 model |
| Unnamed SigLIP-compatible artifact | `INSUFFICIENT_EVIDENCE` | `EXACT_REVISION_NOT_OBSERVED` | Family constraint only |
| `vip-fvs-fake-embedder`, `vip-fvs-test-embedder`, `local-test-model`, `model-1`, `model-v4`, `local`, `synthetic-test` | `TEST_FIXTURE_ONLY` | Not applicable | Synthetic/test labels |
| `other/model`, `other-model` | `INCOMPATIBLE` | Not applicable | Negative mismatch fixtures; not candidates |
| `Qwen/Qwen3-Embedding-0.6B-GGUF`, `unsloth/Muse-Glimmer-30B-GGUF` | `INCOMPATIBLE` | Not applicable | Historical B05 local-root inventory entries; nonmatching family and explicitly not substitutes |

No exact model is `CURRENTLY_MANDATED` or `CURRENTLY_PERMITTED` by current B05 authority. The full machine-readable inventory, including identities, hashes, statuses, and bounded-root observations, is in [candidate-matrix.json](candidate-matrix.json).

## Historical SigLIP evidence

The historical acquisition and pilot records contain:

- Model identity and immutable repository revision: `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`.
- `model.safetensors`: 812,672,320 bytes; SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.
- Processor digest: `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980`.
- Six processor/config assets with per-file historical sizes and SHA-256 digests, listed in `candidate-matrix.json`.
- Historical acquisition manifest: ten-file upstream tree, eight acquired repository files, `.gitattributes` and duplicate `pytorch_model.bin` excluded; the separate Google Big Vision license evidence was retained. The receipt and manifest are available from local Git object IDs `61723f17a96227a886fe6b5bfe42f1be0c9bf279` and `f801383f406fae7aa6a9b4916ad16df4bc245f8c`, referenced by `docs/audits/2026-09-13-gate0-model-acquisition-reconciliation.md`.
- Historical one-source pilot: 59 indexed rows and 7/7 queries labeled strong. This is not a B05 selection benchmark, archive-generalization result, or Gate promotion.

The historical manifest records the preprocessor file SHA-256 as `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a`. Using that value with the pilot identity, weights/processor digests, `padding=max_length`, 768, `float32`, and `l2`, a fresh deterministic canonical-JSON recomputation produced `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a`, equal to the pilot's recorded space ID. This establishes historical semantic-space compatibility from recorded metadata and the current hash rule; it does not establish current B05 selection authority or current local byte presence.

License evidence is locally referenced but remains `LICENSE_AUDIT_CONDITIONAL`: the historical model card declares Apache-2.0 and the recorded acquisition retained Google Big Vision Apache-2.0 text. The historical audit does not certify runtime dependency licenses or settle training-data and acceptable-use terms. No license bytes were re-read in this task.

## Current bounded local-artifact observations

Search scope is exactly the three roots already authorized by the Phase-A/model-admission evidence. The exact bounded methods and fresh 2026-10-05 counts are captured in `candidate-matrix.json` under `fresh_local_search_observation`:

1. `/Users/yusuf/.cache/huggingface/hub`: root observed; 14 immediate `models--*` entries and 7 small snapshot `config.json` files were seen; zero SigLIP config matches. Only small config metadata was read. No candidate config/tokenizer digest was observed.
2. `/Users/yusuf/.lmstudio/models`: bounded maximum-depth-5 name search found no SigLIP candidate. The previously recorded GGUF names are nonmatching family artifacts and are not substitutes.
3. `/Users/yusuf/Repos/video-intelligence-pipeline`: maximum-depth-5 name matches were one historical lane memo, one adapter source file, and Git worktree metadata; no complete model release was found.

The historical acquisition path `/Users/yusuf/.codex/model-acquisition/...` is outside these currently authorized roots and was not inspected. Outside-root local state is `NOT_OBSERVED`. No weights were opened or rehashed; no model was downloaded or loaded; no provider/cloud call, model network lookup, host provisioning, or installation occurred. Git fetches for required repository synchronization are tracked separately from model-network activity.

## Owner decision options

### Option A — select the historical pilot identity and revision

**Benefit:** Uses the only locally evidenced exact SigLIP identity/revision, with historical file digests, a compatible recomputed semantic-space ID, and a one-source pilot result.

**Risk:** It remains historical authority only; the bounded roots contain no current complete artifact, the prior license disposition is conditional, and B05 still needs an owner-bound selection record plus a fresh protected-byte admission and independent verification.

**Exact owner sentence:** “I authorize `google/siglip-base-patch16-224` at immutable revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` as the single exact B05 semantic-model selection, using only `model.safetensors` plus the six processor/config assets and recorded per-file digests in this dossier, with expected weights SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, processor digest `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980`, image-preprocessing digest `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a`, and semantic-space ID `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a`; this selection does not authorize acquisition, network access, model loading, provider use, host provisioning, or protected execution.”

**Acquisition required:** Yes under the present bounded-root observation unless the exact authorized bytes are separately supplied offline and then verified.

**Network authorization required:** Yes for any remote acquisition; offline byte supply does not require model-network authorization.

### Option B — require a new explicit model-selection benchmark before B05 provisioning

**Benefit:** Keeps the pilot in historical context and requires an owner-approved selection method and comparative evidence before naming B05's exact model/revision.

**Risk:** Adds a benchmark design/decision step, and the current bounded roots contain no SigLIP candidate artifact. Any benchmark needing absent candidate bytes still needs a separate acquisition decision.

**Exact owner sentence:** “Do not select a B05 model from historical pilot evidence; require a separately scoped and explicitly authorized model-selection benchmark to return one exact model identity, immutable revision, closed artifact manifest, semantic-space identity, and license/use assessment before B05 model provisioning; this decision authorizes no artifact acquisition or network access.”

**Acquisition required:** Yes if the benchmark's chosen candidate bytes are absent when separately inventoried; the benchmark decision itself does not authorize that acquisition.

**Network authorization required:** Yes for any remote artifact acquisition; offline byte supply avoids model-network authorization.

No repository-supported third exact choice was found, so no Option C is proposed. The owner options do not authorize Gate promotion, provider/cloud activity, host provisioning, model loading, or protected execution.

## Recommendation and next action

Recommend **Option B** as the process disposition: require the fresh, separately authorized selection benchmark before B05 provisioning. This recommendation does not select a model. If the owner instead chooses Option A, the next work still needs a distinct exact authority record, bounded current-byte inventory, protected release manifest and verification, and license/use review.

The machine-readable unresolved authority items and later admission prerequisites are in [authority-gaps.json](authority-gaps.json). The separate review record is [independent-review.md](independent-review.md).
