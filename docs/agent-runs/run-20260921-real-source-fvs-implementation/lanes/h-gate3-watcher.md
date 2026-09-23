# Gate-3 real-source watcher review

## Identity and preflight

```text
run_id=run-20260921-real-source-fvs-implementation
lane_id=h-gate3-watcher
task=inspect Gate-3 real-path readiness; challenge receipt/mapping/renderer broadening
repository_root=/Users/yusuf/.codex/worktrees/real-fvs-h-gate3-watcher/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-h-gate3-watcher/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/h-gate3-watcher
base_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
head_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-source-fvs-implementation/lanes/h-gate3-watcher.md
effective_model=gpt-5.6-luna
effective_reasoning=medium
```

The preflight matched the assigned branch, worktree, and exact frozen base. No
product, test, fixture, configuration, media, provider, or model files were
changed.

## Scope and evidence inspected

Read the project reading order and lane protocol, current Gate-3 reconciliation
and project handoff, and inspected:

- `src/vip_fvs/coordinator.py`, `source_adapter.py`, and `refinement_adapter.py`;
- `src/gate3/refinement.py`, `receipt.py`, `mapping.py`, and `render_adapter.py`;
- Gate-3/FVS integration and adversarial tests;
- prior closure diagnostics in `docs/agent-runs/run-20260921-fvs-closure-v1/lanes/`.

No real media or provider/model execution was attempted.

## Findings

### F-1 — Real source authority is not available through the current FVS source boundary (BLOCKER)

`vip_fvs.source_adapter.inventory_source()` always emits `_synthetic_probe()`
(`source_adapter.py:57-67, 102-128`). It hashes and inventories a path, but does
not obtain a source-native timing table. `refinement_adapter.py` can consume an
actual local ISO-BMFF path when a retrieval hit names that path, and
`gate3.refinement._resolve_byte_authority()` correctly re-measures named bytes
and rejects digest/stream/enumeration mismatches. However, the current public
synthetic coordinator reads a JSON recipe and creates
`inventory/source-native/source-native.mp4` (`coordinator.py:137-160`), then
passes that generated file—not the inventoried descriptor—as refinement
authority. The descriptor digest and generated-media digest are carried in
parallel fields (`coordinator.py:97-100, 166-168, 198-210`). This is acceptable
only as a bounded synthetic seam; it is not a real-source path and must not be
broadened by relabeling the generated digest as the original source digest.

Minimal implication: a future real-source lane needs a Gate-0 binding that names
the actual immutable media path and measured source identity, followed by a
retrieval hit whose `source_path`/`source_sha256` are that same path/bytes. The
existing refinement byte-binding checks should remain unchanged.

### F-2 — Receipt is fail-closed for its own evidence, but the public coordinator still projects a separate receipt (BLOCKER)

`gate3.receipt.build_receipt()` has useful fail-closed checks for persisted
verifier reports, byte-bound measurement, resource evidence, discriminating VFR
evidence, attempt identity, module execution, and artifact inventory
(`receipt.py:101-118, 296+`). It is not a generic real-media receipt: it
expects a Gate-3 test-module inventory and its discriminating report API, and it
claims only `M1_CONTRACTED`/`m3_would_be_claimable` pending explicit promotion.

More importantly, `SyntheticVerticalSliceServices.run()` calls that authority,
then hand-builds the public `receipt` projection and uses descriptor
`source_content_digest` while the verifier is bound to generated BMFF bytes
(`coordinator.py:188-215, 300-353`). A real-path implementation must not broaden
the receipt schema by adding a second digest convention or by making a local
summary authoritative. It must instead bind one run/attempt, one actual source
digest, one persisted measurement, one verifier report, and one receipt result;
the public result can remain a projection only.

### F-3 — Mapping is structurally strong but not yet a real media-coordinate authority (BLOCKER for real rendering)

`MappingArtifact` recomputes exactness from typed transform evidence and refuses
unattributable records (`mapping.py:138-154, 298-323`). This should be preserved.
It does not itself discover source PTS→frame, frame→proxy, or timeline→rendered
correspondence from real media. The source-PTS hop requires an enumerated,
source-native sample and the mapping producer must provide measured evidence;
semantic seconds or nominal FPS are not substitutes.

There is also a bounded synthetic inconsistency: `SyntheticRenderAdapter.render()`
constructs a `MappingArtifact` whose `digest` is the rendered-output byte digest
(`render_adapter.py:260-270`), while `mapping_is_attributable()` accepts only a
re-derived mapping-evidence digest or `sha256(mapping_id)` (`mapping.py:264-296`).
The render mapping is currently not passed to that consumer (as documented in
`mapping.py`), so this is not a reason to alter the synthetic path in this lane;
it is a concrete blocker to claiming that the existing mapping object is ready
for real-path evidence consumption. A later authorized implementation must make
the producer emit a proper mapping evidence digest and test every hop separately.

### F-4 — Renderer is intentionally synthetic and must not be broadened silently (BLOCKER for real output)

`SyntheticRenderAdapter` refuses production-scoped plans and writes a
`G3RENDER` test-harness blob with `production_eligible=False` and
`production_renderer_selected=False` (`render_adapter.py:1-5, 243-273`).
`render_synthetic()` likewise admits only checked synthetic ISO-BMFF fixture
bytes and always marks the result synthetic (`render_adapter.py:172-201`).
This is correct for Gate-3 functional-prototype scope and explicitly does not
provide a production renderer, codec/container export, or real reverse mapping.
Turning it into a real renderer would be a later Gate/owner-authorized scope
expansion, not a minimal fix for the real-source FVS watcher.

## Challenge to broadening proposals

- Do not broaden `receipt.py` by weakening inventory, attempt, digest, verifier,
  resource, or discriminating-evidence gates. The correct real-path change is a
  new measured evidence producer/adapter whose persisted artifacts satisfy the
  existing consumer contract, followed by explicit schema/authority review if
  new artifact types are required.
- Do not treat a `MappingArtifact` token or a rendered byte digest as proof of a
  coordinate mapping. Keep one typed mapping artifact per hop, with measured
  samples, exact domains/time bases, provenance, and a re-derived evidence
  digest.
- Do not replace the synthetic renderer with a production renderer in this
  Gate-3/FVS implementation epoch. Keep `production_renderer_selected=False`
  and `export_eligible=False` until explicit owner authority and a separate
  real-render contract exist.
- Do not use the JSON fixture recipe as a real source or infer frame accuracy
  from its PTS list. The current passing tests are synthetic evidence only.

## Checks run

```text
PYTHONPATH=src:experiments uv run --with numpy --with Pillow --with pytest python -m pytest \
  tests/gate3/test_fvs_synthetic.py \
  tests/vip_fvs/unit/test_source_adapter.py \
  tests/vip_fvs/adversarial/test_temporal_authority.py -q
8 passed in 0.11s

PYTHONPATH=src:experiments uv run --with numpy --with Pillow --with pytest python -m pytest \
  tests/vip_fvs/integration/test_vertical_slice.py -q
3 passed in 0.50s
```

An initial invocation without `PYTHONPATH=src:experiments` failed during
collection with `ModuleNotFoundError` for `gate3`, `gate0`, and `vip_fvs`; the
correct repository import path produced the results above.

## Blockers and NOT_OBSERVED

- Real-media execution, provider/cloud inference, model downloads, archive
  execution, production rendering, and real frame-accurate mapping:
  `NOT_OBSERVED` and outside this lane's authority.
- No product edits are proposed or made. The real-path blockers require an
  explicit measured source-binding/renderer contract rather than a documentation
  tweak.

## Verdict

`NEEDS_WORK / REAL_PATH_BLOCKED`: retain the current fail-closed receipt,
typed mapping, and synthetic-render boundaries. Before any real-source Gate-3
watcher can be accepted, it needs one actual source-byte authority chain,
attempt-bound persisted evidence, measured per-hop mappings, and a separately
authorized real renderer; no minimal product change is justified in this
review-only lane.

Candidate files changed: this memo only.
