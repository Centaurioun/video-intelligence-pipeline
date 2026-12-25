# Retrieval Authorization Contract (`vip_fvs.retrieval_authorization.v1`)

## 1. Purpose and Authority Separation

Per `docs/architecture/CANONICAL_CONTRACTS.md` Section 5, governed cached projections
and local derived artifacts (indexes, vectors, query text, and retrieval results) require
active policy validation at use time. Unknown, expired, or revoked policy denies dispatch
and denies governed cached projection access.

The VIP operational trust architecture separates:
- **`BUILD` authority** (`PilotAuthorization`): single-source admission and index-build
  grants bound to `source_path` and `source_sha256` with stages such as `decode`, `embed`,
  and `index`.
- **`OUTPUT_ATTESTATION` authority**: attestation of completed generation artifacts.
- **`RETRIEVAL` authority** (`RetrievalAuthorization`): generation-bound, local-only,
  read-only query grants bound to `generation_id`, `index_root`, `index_digest`,
  `semantic_space_id`, model identity/revision/weights, and (for multi-source retrieval)
  `manifest_digest`.

`BUILD` authority does **not** confer `RETRIEVAL` authority. Tokens carrying `BUILD`,
`decode`, `embed`, `index`, `probe`, `refine`, `render`, or `export` stages are refused
fail-closed on all real-mode retrieval endpoints.

## 2. Schema (`schemas/vip_fvs/retrieval_authorization.v1.json`)

Required fields:
- `schema_version`: `"vip_fvs.retrieval_authorization.v1"`
- `authorization_id`: non-empty string
- `purpose`: non-empty string
- `index_root`: absolute local directory path
- `index_digest`: lowercase 64-hex SHA-256 of canonical JSON string of resolved `index_root`
- `generation_id`: non-empty generation identifier
- `model_root`: absolute local model directory path
- `model_identity`: non-empty model identifier
- `model_revision`: non-empty pinned revision
- `weights_sha256`: lowercase 64-hex SHA-256 of model weights
- `semantic_space_id`: non-empty semantic space identifier (`spec.space_id`)
- `allowed_stages`: `["query"]` only
- `local_only`: `true`
- `revoked`: boolean (`false` required for active use)
- `expires_at`: RFC 3339 timezone-aware timestamp (`> now` UTC required for active use)
- `policy_digest`: lowercase 64-hex SHA-256
- `scope_digest`: lowercase 64-hex SHA-256
- `record_digest`: lowercase 64-hex SHA-256 of canonical JSON body excluding `record_digest`

Optional fields:
- `manifest_digest`: lowercase 64-hex SHA-256 of `MultiSourceManifest` (required for
  `query-multi` / `retrieve_multi_source`; optional for single-source `query-local`)
- `query_digest`: lowercase 64-hex SHA-256 of canonical JSON query text (optional for
  exploratory queries; enforced when present)

## 3. Enforcement Boundaries

1. **CLI preflight (`vip_fvs.cli._product_runtime`)**:
   - Real-mode `query-local` and `query-multi` require `--retrieval-authorization` (or
     versioned `--pilot-authorization` pointing to a `vip_fvs.retrieval_authorization.v1`
     record during migration).
   - Missing, symlinked, revoked, expired, non-local, `BUILD`-stage, or mismatched tokens
     fail closed **before** `_real_runtime` / `open_local_model` loads local model weights.
   - For `query-multi`, `manifest_digest` (and persisted `.vip_fvs_multi_source_binding.json`
     when present) is validated before model load.
   - Synthetic `--fake-embedder` workflows remain isolated and reject real-mode
     authorization flags.
2. **Downstream Python API gates**:
   - `vip_fvs.coordinator.query_local_index`: when `runtime.fake` is `False`, enforces
     `require_retrieval_authorization(...)` against resolved `spec.generation_id`,
     `spec.space_id`, `index_root`, `index_digest`, and model identity before
     `engine.query` executes.
   - `vip_fvs.multi_source_retrieval.retrieve_multi_source`: when `runtime.fake` is
     `False`, enforces `require_retrieval_authorization(..., require_manifest_digest=True)`
     against `manifest.manifest_digest`, `generation_id`, `space_id`, `index_root`,
     `index_digest`, and model identity before `engine.query` or
     `engine.query_multi_locations` executes.

## 4. Governing Decision Dependency & Qualification Scope

- **ADR / Governance Dependency**: Production adoption of live `RetrievalAuthorization`
  enforcement inside `retrieve_multi_source` requires an explicit Owner and Principal
  Architect ADR superseding the H3-C05 v1.0.2 scope boundary in
  `docs/decisions/2026-10-26-h3-c05-owner-adoption-v102.md`. Historical decisions and
  frozen contract versions remain untouched.
- **Non-goals**: Does not modify `analyze-local` authorization
  (`src/vip_fvs/query_analysis_authorization.py`), index storage schemas, or historical
  receipts.
- **Qualification Note**: Static schema and synthetic `pytest` checks verify contract
  enforcement only; they do not qualify authentic local-model execution, native macOS
  runtime behavior, or protected archive access.
