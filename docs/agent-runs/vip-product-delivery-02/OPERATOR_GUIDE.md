# Generated-fixture operator guide

This guide runs the local product checks using **newly generated fixtures and a synthetic SigLIP2-shaped profile with the fake embedder**. It does not authorize or require actual video, an existing real index, authentic model assets, provider access, or cloud access. Run commands from the repository root with the project test Python, pytest, NumPy, Pillow, FFmpeg, and FFprobe already available.

## Run the product checks

For generated CLI workflows, follow the [multi-source operator recipe](../vip-product-coding-gaps-01/C2-OPERATOR-GUIDE.md) or the [editorial handoff guide](../../guides/vip-fvs-synthetic-editorial-handoff.md).

Each command creates its own temporary generated inputs. The CLI scenarios run as separate OS processes where the milestone requires persistence across restart.

```bash
PYTHONPATH=src:experiments python -m pytest -q \
  tests/vip_fvs/integration/test_product_index_query.py::test_supported_cli_indexes_then_queries_persisted_fixture_in_fresh_processes
```

This runs `vip_fvs.cli index-local` and then `query-local` with `--fake-embedder` and the generated test profile. The test removes the generated source before the fresh-process query. The JSON contract checked by the test includes the same `generation_id` and `space_id`, `query_count`, and ranked `hits` with `rank`, `score`, `source_sha256`, integer `pts`, and positive `timebase_num` / `timebase_den`. Those source-native coordinates identify a point; they do not define an edit interval. The test also checks a profile mismatch is refused.

```bash
PYTHONPATH=src:experiments python -m pytest -q \
  tests/vip_fvs/integration/test_siglip2_pts_candidate_contract.py::test_persistent_engine_ranks_generated_vfr_hits_with_container_pts
```

This generates a nonuniform-PTS video, reads its presentation timestamps independently with FFprobe, and queries through the persistent engine. Every returned point must use an integer source PTS present in the probed frame table and the stream’s positive rational timebase. The sampler’s ambiguous or invalid PTS refusal cases are covered by `experiments/persistent_local_index/tests/test_media_pts.py`. A PTS point is not cut-boundary authority.

```bash
PYTHONPATH=src:experiments python -m pytest -q \
  tests/vip_fvs/integration/test_fixture_editorial_handoff.py::test_fixture_plan_can_be_built_from_persisted_bundle_and_explicit_decision
```

This exercises the fixture-only API `vip_fvs.editorial_plan.build_fixture_plan_from_review_bundle(...)`. It reloads a saved ReviewBundle and its E01 evidence, requires a canonical synthetic provenance sidecar and a caller-supplied typed decision, saves the versioned plan, then reopens it and checks its digest. The editorial handoff guide covers the CLI and caller-supplied decision JSON. This API test shows the equivalent typed input.

```bash
PYTHONPATH=src:experiments python -m pytest -q \
  tests/vip_fvs/integration/test_multi_source_cli.py::test_three_generated_videos_index_and_query_in_fresh_processes
```

This generates three local clips under two temporary roots, selects and binds them to a synthetic manifest, indexes with the fake embedder, then runs `query-multi` in two fresh processes. The checked JSON includes `generation_id` and `candidates` attributed by `revision_id`, source digest, integer `source_sample_pts`, positive `source_timebase_den`, and `candidate_type=POINT`. Repeating the query must produce identical JSON. A changed manifest revision is refused with `MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH`.

An older multi-source generation without a committed manifest binding is refused with `MULTI_SOURCE_INDEX_BINDING_MISSING`. For this synthetic recipe, create a fresh fixture generation and run `index-multi` once with the complete current manifest before querying; do not hand-edit the binding. A changed-revision refusal requires refreshing the manifest and reindexing the generated fixture.

```bash
PYTHONPATH=src python -m pytest -q \
  tests/gate0/integration/test_synthetic_end_to_end.py
```

This rechecks the existing generated Gate-0 diagnostic. Its fixture report expects `hit_at_10.semantic=18/24`, `hit_at_10.metadata=4/24`, `paired_lift.semantic_minus_metadata=14/24`, and the declared semantic family gap `0/6`. The outcome is `NOT_RUN` with `SYNTHETIC_FIXTURE_NOT_AUTHORIZED_CORPUS`; these metrics describe generated fixtures only and are not a Gate result or evidence of real-archive retrieval quality. See the [existing diagnostic record](../../2026-10-25-four-gate-first-wave/gate0-diagnostic-execution.md) for metric definitions and limitations.

## Read the evidence correctly

- A semantic search candidate is `MATCHED` and nonbinding.
- A validated source-native refinement is separately `MEASURED`.
- `EDITORIAL_INFERENCE` remains distinct from both source measurements and a supplied decision.
- The M3 acceptance input is an explicit `SYNTHETIC_HUMAN` decision with `SYNTHETIC_FIXTURE` scope. It is test data, not a real person’s approval.
- Saved fixture plans remain `SYNTHETIC_FIXTURE` and export-ineligible.

For the exact generated test scenarios, see the linked test names above. Do not substitute an existing video, model profile tied to authentic assets, or index directory for the test-created temporary paths.
