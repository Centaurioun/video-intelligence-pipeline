# Functional Vertical Slice Integration Design v1

## 1. Purpose and Success Criterion

This design defines the smallest local/synthetic development workflow that connects the existing source inventory, persistent semantic retrieval, source-native temporal refinement, explicit editorial review, versioned planning, local rendering, technical QC, and a receipt. It is an integration design only: no Gate is reopened or promoted, no product code is implemented here, and no provider, cloud, protected-media, archive-scale, or model-download dependency is introduced.

Success is one synchronous developer command that accepts a local or synthetic video and a natural-language query, returns a deterministic ranked candidate with provenance, remeasures that named source using integer PTS and its time base, requires an explicit human or synthetic-fixture editorial decision, creates a pinned `EditPlanRevision`, produces a synthetic/local render, runs independent verification and technical QC, and persists a fail-closed receipt. A semantic timestamp remains a candidate locator; only source-native measured PTS evidence can authorize an exact refinement.

## 2. Selected Architecture

Use a thin vertical-slice coordinator plus four bounded adapters. Keep the persistent index as the retrieval engine and reuse Gate-0 and Gate-3 owners at their existing boundaries. Do not create a generalized orchestration framework, unify duplicate rational/identity types, or copy controller prose into runtime behavior.

The flow is:

```text
local source
  -> Gate-0 authorized inventory / source identity
  -> persistent_local_index generation + exact query
  -> retrieval-hit adapter / Gate-3 A.1 ingress
  -> named-source measured PTS refinement
  -> explicit EditorialDecision
  -> EditPlanRevision + TimelinePlacement
  -> SyntheticRenderAdapter (and optional local ffmpeg fixture output)
  -> independent verifier + technical QC
  -> manifest, artifacts, and fail-closed receipt
```

Adapter 1 maps an index `SearchHit` to a candidate envelope without changing exact ordering. Adapter 2 validates the constrained Gate-3 ingress record, resolves source bytes, and supplies measured endpoint evidence to refinement. Adapter 3 bridges the admitted refinement and operator decision into a new immutable plan revision. Adapter 4 runs the existing synthetic attribution/local media path, verifier, QC, and receipt choreography. The coordinator records every invocation, generation/model-space identity, source digest/revision mapping, attempt, artifact digest, and evidence state in one run directory.

## 3. Exact Source Refs and Reused Components

The following refs are immutable evidence and must remain recorded in any implementation receipt:

| Component | Ref and paths | Classification |
|---|---|---|
| Gate-0 inventory and identity | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`; `src/gate0/inventory.py`, `src/gate0/identity.py`, `src/gate0/stages/inventory.py` | `REUSE_AS_IS` behind the coordinator; `ADAPT` for cross-stage projection |
| Gate-0 temporal/provenance | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`; `src/gate0/temporal.py`, `src/gate0/contracts/types.py`, `src/gate0/arms/semantic.py`, `src/gate0/ranking.py` | `REUSE_AS_IS`; candidate projection only |
| Persistent local semantic index | `93f5d362091555937bf00ed221bb8dc24d656573`; `experiments/persistent_local_index/{indexer.py,search.py,model_space.py,cli.py,embedding.py}` | `REUSE_AS_IS` as experimental engine; `ADAPT` import/receipt boundary |
| Gate-3 functional chain | `d02186627ddb48113b79ddd97022dfc5062200bf`; `src/gate3/functional_prototype.py` | `EXTRACT_MINIMAL` choreography; do not call unchanged because it generates its own source |
| Gate-3 ingress/refinement/editorial/plan | same Gate-3 ref; `src/gate3/{ingress.py,refinement.py,editorial.py,plan.py}` | `REUSE_AS_IS` through a new ingress adapter |
| Render, verification, QC, receipt | same Gate-3 ref; `src/gate3/{render_adapter.py,verify.py,qc.py,receipt.py}` | `REUSE_AS_IS`; bridge only |
| Gate-1/Gate-2 | `fdb39ea358cbf8690321df2790696669818d91d6`, `2ff37268d032af7287fc1f685e0e76f5b7654d2d` | `DEFER`; neither is a first-slice prerequisite |

Gate-0 `RevisionRef` is not a complete provenance envelope by itself; retain the original inventory artifact and observed byte digest beside it. The index `source_sha256` is byte identity, not automatically a logical `source_revision_id`. A local mapping must be explicit and auditable. Gate-0 and Gate-3 rational classes remain separate; convert integer PTS/time-base at the adapter boundary.

## 4. Data Flow and Contract Adapters

**Source and inventory.** The coordinator calls Gate-0 `build_inventory()` only for the supplied local/synthetic source and retains its `ArtifactEnvelope`, `RevisionRef`, policy decision, custody state, and observed `content_digest`. It never rewrites or deletes the source. The index is invoked only after this authorization and records its own attempt and generation artifacts.

**Retrieval candidate adapter.** `index_inputs()` creates a frozen generation (`generation_id`, `space_id`, model/revision/weights and processor identities, sampling policy, and artifact digests). `query_generation()` returns exact deterministic `SearchHit` ordering with source SHA/path, integer `pts`, `timebase_num/den`, row ID, score/rank, and thumbnail status. The adapter preserves the raw hit and adds `query_id`, stable candidate ID, representation/generation refs, invocation/config digest, and Gate-0 provenance refs. It does not re-sort, infer a frame from nominal FPS, or treat `timestamp_human` as authority.

**Ingress/refinement adapter.** Build the existing A.1 candidate shape and call `validate_candidate(raw, stage_idempotency_key=<manifest logical idempotency key>)`. Retrieval score/rank belongs to invocation provenance; the candidate remains non-binding and must not assert policy authorization. Rehash the hit path and require equality with `source_sha256`; map the bytes to a documented local `source_revision_id`. Select endpoint indices from a fixture-declared measured-PTS policy, then call Gate-3 refinement with the named container, source digest, stream, `time_domain="source_pts"`, and `precision="source-pts"`. No seconds×nominal-FPS conversion is permitted.

**Editorial/edit-plan bridge.** Require an explicit `EditorialDecision` with principal kind `human` for operator input or `SYNTHETIC_HUMAN` for a clearly marked fixture. Pin the decision, refinement evidence digest, source revision, and policy decision ref into a new `EditPlanRevision`; construct non-overlapping `TimelinePlacement` records. Preserve the deliberate distinction between structural validity and `export_eligible`; a synthetic plan must not become production authority.

**Render/QC/receipt bridge.** Use `SyntheticRenderAdapter.render` for deterministic attribution. If the local ffmpeg fixture path is enabled, keep its decodable media artifact separate and remeasure its output. Run subject-bearing independent verification and technical `QCReport`; persist the run manifest, artifact digests, fresh-process readback, and receipt. Retain `NOT_OBSERVED` for providers, protected/real media, model execution when fake embeddings are used, and real editorial authority.

## 5. First Developer-Facing Command/API

The first surface is one synchronous command with a programmatic twin:

```text
vip-fvs run --source <local-or-synthetic-video> \
  --query "<natural-language query>" \
  --index-root <local-index-root> \
  [--fake-embedder] [--scenario <fixture>]
```

The same coordinator is exposed as `run_vertical_slice(...)` for tests. It prints one compact summary containing candidate, refinement, plan, render, QC, receipt paths, `all_checks_passed`, `export_plan_structurally_valid`, `export_eligible`, and explicit blockers. The command is local-only, synchronous, and fails closed on generation incompatibility, missing path, digest mismatch, malformed ingress, insufficient measured endpoints, overlap, verifier disagreement, or production-scoped plans.

## 6. Synthetic/Local End-to-End Acceptance Scenario

Use a committed `cfr_4s_shape` fixture for the first path and `vfr_nonuniform` for temporal protection. Create two synthetic local sources, a temporary index root, deterministic fake image/text embeddings, and a minimal local processor-asset fixture; no network or model download is allowed.

1. Inventory and index the sources; query one natural-language phrase. Assert a deterministic top-K hit with generation/space identity, source SHA/path, integer PTS/time base, and rank/score provenance.
2. Rehash the hit path, normalize it through A.1 ingress, and assert `binding_eligible=false` regardless of rank or score.
3. Resolve two fixture-declared measured PTS endpoints, run source-native refinement, and assert `MEASURED` evidence, source digest, stream identity, and binding eligibility. The VFR fixture must demonstrate why nominal-FPS arithmetic is invalid.
4. Supply an explicit `SYNTHETIC_HUMAN` decision scoped to the fixture, create a non-overlapping plan revision, and assert structural validity while `export_eligible=false`.
5. Render the synthetic attribution envelope; optionally run local ffmpeg and assert output decodability. Verify exact mapping and reverse resolution.
6. Run independent verifier and technical QC; require verifier `AGREE`, QC `PASS`, source digest equality before/after, fresh-process readback, and a receipt carrying the expected `NOT_OBSERVED` states.

## 7. Implementation Units

1. **Local source/inventory runner** — wraps Gate-0 inventory and immutable source/revision mapping. Depends on no later unit. Acceptance: source bytes remain unchanged and the run manifest contains observed digest, revision mapping, policy, and custody evidence.
2. **Persistent-index retrieval adapter** — exposes library calls, generation/model-space identity, exact `SearchHit` ordering, and raw-hit persistence without copying the search engine. Depends on Unit 1. Acceptance: repeated fixture queries yield identical rank/tie order and complete PTS/time-base/provenance fields.
3. **Candidate ingress and measured-refinement adapter** — maps a hit to A.1, validates it, rehashes the source, selects fixture endpoints, and calls Gate-3 refinement. Depends on Units 1–2. Acceptance: semantic hits remain non-binding; measured source-PTS refinement is the only binding authority and rejects digest/PTS mismatches.
4. **Editorial and plan bridge** — captures explicit operator/fixture decision and creates a pinned `EditPlanRevision` with timeline placement. Depends on Unit 3. Acceptance: plan pins decision/refinement/source evidence, rejects overlap, and never marks the synthetic plan export-eligible.
5. **Render, QC, and receipt coordinator** — invokes synthetic/local render, independent verifier, technical QC, manifest, and receipt/readback. Depends on Unit 4. Acceptance: mapping is exact, verifier agrees, QC passes, artifacts are digest-bound, and the receipt is fail-closed with explicit non-observed states.

## 8. Deferred / Explicitly Out of Scope

Defer Gate-1 winner selection, Gate-2 scale/reliability, provider/cloud adapters, real inference and model acquisition, protected or archive-wide media, scheduler/daemon/queue, browser UI, ANN/vector services, production export/editing, real human principal attestation, Stage-B macOS work, schema unification, deduplication/canonicalization, and any Gate promotion or recertification. Historical branches and third-party sources remain untouched.

## 9. Known Risks and Reconsideration Triggers

The primary risk is semantic overreach: a model-scored sample being mistaken for an exact cut, or fake embeddings being presented as measured evidence. Reconsider the adapters if the index changes its sampling/generation schema or locator semantics; if Gate-3 changes A.1 or refinement authority; if local source paths become unavailable; if VFR/discontinuity fixtures require multi-interval semantics; or if human/export authority is explicitly authorized. Package/import drift between the experimental index ref and main must be pinned in the implementation receipt before code is integrated.

## 10. Owner Review Gate

This document is ready for owner review only. Approval authorizes a later implementation plan review; it does not authorize product implementation, Gate certification, provider execution, model downloads, or protected-media access. The implementation plan must preserve the immutable refs, adapter-only scope, local/synthetic acceptance scenario, and explicit deferrals above.
