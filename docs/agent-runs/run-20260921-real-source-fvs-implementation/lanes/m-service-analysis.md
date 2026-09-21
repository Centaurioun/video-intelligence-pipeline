# Lane m-service-analysis — real-source service boundary review

## Preflight

- Run/lane: `run-20260921-real-source-fvs-implementation` / `m-service-analysis`
- Branch: `agent/run-20260921-real-source-fvs-implementation/m-service-analysis`
- Frozen base/head reviewed: `b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`
- Effective executor: GPT-5.6 Luna / Medium (lane assignment)
- Write mode: `REVIEW_ONLY`; this memo is the only authored artifact.
- Worktree was clean at review start (`git status --short --branch` showed only the
  lane branch); `git diff --check` passed.
- Focused read-only tests passed: `35 passed` using the source, retrieval,
  refinement, local-semantic, authorization, and injected-runtime integration
  subsets. No real media, model weights, provider, network, or egress execution
  was performed.

## Executive verdict

`NEEDS_WORK` for a real-source FVS service boundary. The lower seams are useful and
fail closed, but the built-in public coordinator still selects
`SyntheticVerticalSliceServices` only for `*.source.json` recipes and its service
body constructs recipe-derived timing/media and synthetic downstream records. A
real `.mp4` source with a checked local runtime therefore has no runnable built-in
service path. The real pilot report proves a separate persistent-index CLI chain for
one authorized file; it does not prove coordinator/service integration.

This lane does not authorize or perform real-source execution. The next
implementation should add a narrowly scoped real-source service behind explicit
authorization and a checked runtime, with tests using stubs/fixtures only.

## Existing seams and their intended ownership

1. `src/vip_fvs/source_adapter.py` owns `SourceBinding`, logical revision/content
   identity separation, hashing, Gate-0 inventory publication, and preservation.
   However, `inventory_source()` always injects `_synthetic_probe()` and explicitly
   documents real probing as outside its scope (lines 51–62, 69–111). It cannot be
   the real-source inventory boundary without a real-probe dependency/adapter.
2. `src/vip_fvs/local_semantic.py` is the correct checked-runtime seam. It requires
   explicit image/text callables plus `SemanticSpace`, rejects fake runtime use in
   `build_local_semantic_runtime()`, and forwards the identity without fallback
   (lines 103–132, 175–203).
3. `src/vip_fvs/retrieval_adapter.py` is a thin persistent-index bridge. In explicit
   real mode it forwards the supplied embedders/space to `index_inputs()` and
   `query_generation()` and reports generation/space/invocation identity. It does
   not own policy, source probing, model opening, or endpoint refinement.
4. `src/vip_fvs/refinement_adapter.py` correctly keeps a retrieval hit non-binding,
   rehashes the named source before/after, requires integer source PTS endpoints,
   parses a source-native PTS table, and calls Gate-3 refinement. It deliberately
   leaves selection of `requested_pts` to its caller; that selection must be a
   measured, documented service operation, never seconds-times-FPS.
5. `src/vip_fvs/coordinator.py` validates real pilot authorization and builds a
   checked runtime before dispatch. But default service selection (lines 417–423)
   only permits scenarios whose source name ends in `.source.json`; the concrete
   service (lines 77 onward) reads JSON recipe bytes, calls inventory with a
   synthetic policy/probe, materializes `source-native.mp4` from `fixturegen`, and
   assembles synthetic editorial/render/receipt stages. Passing a real runtime to
   this service only changes the embedding callable; it does not make source
   inventory, decode/index input, refinement, or downstream artifacts real.
6. `src/vip_fvs/cli.py` opens the local model through `LocalModelSpec`/
   `open_local_model`, constructs the `SemanticSpace`, and passes the runtime to
   `run_vertical_slice()`. The separate `experiments/persistent_local_index/cli.py`
   has a real index/query path, but it is not the FVS service boundary and does not
   produce the coordinator's candidate/refinement/receipt chain.

## Blocking findings

### B1 — no built-in real-source service dispatch

`run_vertical_slice()` accepts a checked runtime, but default dispatch refuses a
real `.mp4` because the built-in condition requires `source.name.endswith(".source.json")`.
This makes the public FVS API unable to run the authorized source class described
by the pilot authorization (`source_path` is a regular arbitrary local file).

Required design: introduce an explicit `RealSourceVerticalSliceServices` (or an
equivalent service implementation) and a dispatch predicate based on an explicit
real-mode service/configuration, not filename suffixes. It must require the
already-validated `PilotAuthorization`, `CheckedLocalSemanticRuntime`, and an
authorized output/index root. Do not silently route `.mp4` through the synthetic
service.

### B2 — synthetic inventory/probe is not interchangeable with real inventory

The current `SourceBinding` is useful, but its probe evidence is a fabricated
single-video structural record and time base `(1, 1)`. A real service must obtain a
real source revision/probe through a bounded decoder/container adapter, retain the
selected stream/time base and probe identity, and never overwrite or copy the
source. If the existing Gate-0 inventory contract cannot accept real probe data,
add a separate adapter seam rather than weakening `_synthetic_probe()` semantics.

### B3 — real retrieval must use the real source path and persist generation identity

The real service should call `retrieve()` with the authorized `SourceBinding`, real
runtime embedders, and a run-local index root, then persist the returned
`generation_id`, `space_id`, invocation/attempt identity, source revision/content
digest, sampling policy, and index artifact references. It must reject a result whose
hit source digest/path does not match the binding, and must not claim semantic score
or timestamp as technical/edit authority. Index and thumbnail/materialized outputs
need explicit policy/retention classification; an index root outside the
authorization must fail before indexing.

### B4 — endpoint selection is a missing service operation

`refine_retrieval_candidate()` requires an integer `(start_pts, end_pts)` pair. A
real service must define and test the deterministic bridge from a hit's integer PTS
to measured source-native endpoints (for example, first measured presentation PTS
strictly after each coarse endpoint, with explicit half-open semantics). It must
retain source PTS/time base/stream and before/after source digest, and preserve the
candidate as `MATCHED`/non-binding. Any missing or non-integer PTS, wrong stream,
non-monotonic table, or digest mutation must fail closed.

### B5 — downstream stages are not automatically valid for real input

The synthetic service creates fixture-only editorial decision, render, verifier,
QC, and receipt records. Reusing those records for real source would overclaim
editing authority and production readiness. Task 3 should either stop at the
retrieval → source-native refinement boundary, or define a separately authorized
real-service receipt whose `NOT_OBSERVED` fields explicitly exclude render/export,
human editorial decision, and production QC. The synthetic render adapter must not
be selected for real media.

## Recommended boundary shape

Keep model opening in the existing CLI/runtime factory and keep source policy
validation outside the service implementation. A real service can then receive a
small immutable context:

```text
RealSourceRequest
  source_path + source revision/content identity
  PilotAuthorization / effective policy reference
  checked local runtime + SemanticSpace identity
  query + top_k + sampling configuration
  index/output roots + run/attempt/idempotency refs
```

The service owns only:

```text
real probe/inventory
  -> local index/query through retrieval_adapter
  -> candidate projection (MATCHED, non-binding)
  -> measured PTS endpoint selection
  -> refinement_adapter (MEASURED, source_pts)
  -> digest-bound bounded receipt with explicit NOT_OBSERVED downstream fields
```

The service should return structured stage records, not hand-authored “PASS”
claims. A receipt verifier must rederive source digest, hit/source binding,
generation/space identity, refinement before/after digest, and manifest digests.

## Test plan (no real media/model/provider required)

Add a dedicated real-service unit/integration contract using injected stubs:

- **Dispatch:** a `.mp4`-named temporary fixture with checked runtime and valid
  authorization reaches the real service; a `.source.json` fake run remains on the
  synthetic service; absent/invalid authorization fails before runtime/index calls.
- **Probe/inventory:** fake real-probe result is carried into `SourceBinding`; assert
  selected stream/time base and source bytes are unchanged; synthetic probe cannot
  be used in the real path.
- **Retrieval wiring:** stub `index_inputs`/`query_generation`; assert the exact
  source path, index root, explicit embedders, semantic-space identity, top-k,
  invocation reference, generation ID, and source digest are retained.
- **Binding/provenance:** reject a hit with mismatched source path/digest, missing
  integer PTS, wrong revision, or incompatible generation/space identity.
- **Temporal refinement:** use a nonuniform PTS table and assert endpoint mapping
  uses measured ticks, never nominal FPS; assert candidate remains non-binding and
  refinement is `source_pts`/`MEASURED` with correct time base.
- **Mutation/race:** mutate or replace the source between pre/post hashes and
  assert refusal; ensure no output is reported as PASS after this failure.
- **Artifact/policy boundary:** index/output roots outside authorization, missing
  retention/provenance, or synthetic render selection all fail closed.
- **Receipt re-read:** serialize the bounded receipt and independently rederive its
  source/generation/refinement digests in a fresh process. Include explicit
  `NOT_OBSERVED` downstream claims.
- **Negative controls:** no provider/network/model-download invocation sentinel is
  touched; real service cannot be instantiated with `fake_runtime()`.

Do not use `/Users/yusuf/Movies/kolaj-1-uzun.mp4`, model weights, or provider
requests in these tests. The existing real pilot report remains evidence for the
separate authorized one-file CLI pilot, not for this service-boundary test.

## Risks and non-claims

- The existing real pilot's 7/7 anchor result and 26 parser tests are not proof that
  the coordinator service is real-source complete.
- `local_model._load_runtime()` remains a deliberately injectable/availability
  seam in this checkout; no implementation should turn that into implicit model
  acquisition or a provider fallback.
- Process-level egress denial is not established by offline environment variables;
  keep it `NOT_OBSERVED` unless separately measured.
- Semantic hit scores/times remain candidate evidence; no direct edit-boundary or
  frame-accurate claim may be emitted.
- A successful real retrieval/refinement service does not promote Gate 0/1/3 or
  establish archive-scale quality, throughput, or production readiness.

## Lane verdict

`NEEDS_WORK`: implement the explicit real-source service boundary and its injected
contract tests before accepting Task 3. This review made no product changes.

