# VIP FVS Generated-Only Multi-Source Reels Rough-Cut Operator Journey (`M6`)

## 1. Purpose and Scope

`vip_fvs.cli_reels_journey` provides the cohesive, deterministic, **generated/synthetic-only** local operator journey linking all six stages of the multi-source Reels rough-cut pipeline:

1. **`FIXTURE_AND_MANIFEST`**: Materializes four deterministic ISO-BMFF synthetic video source occurrences via `gate3.fixturegen.build_mp4` (including **two distinct occurrences of identical bytes** at different paths plus mixed CFR `1/25`, VFR `1/1000`, and NTSC `1/30000` timebases), writes and validates digest-bound `vip_fvs.fixture.v1` recipe descriptors (`synthetic_recipe.load_synthetic_recipe`), inventories every occurrence through Gate-0 (`source_adapter.inventory_source`), and persists an occurrence-attributed `MultiSourceManifest` (`schema_version="vip_fvs.multi_source_manifest.v1.1"`).
2. **`INDEX_AND_RETRIEVE`**: Generates synthetic corpus-separation attestations (`evidence_state="SYNTHETIC_ONLY"`), indexes the manifest into a local persistent generation (`multi_source_index.index_multi_source_manifest`) using `local_semantic.fake_runtime()`, executes provenance-verified multi-occurrence retrieval (`multi_source_retrieval.retrieve_multi_source(..., allow_verified_multi_occurrence_attribution=True)`), and runs cross-source diversity and presentation-only duplicate grouping (`candidate_quality.diversify_candidates`, `group_presentation_duplicates`).
3. **`TEMPORAL_REFINEMENT`**: Refines eligible `POINT`/`MATCHED` candidates into byte-bound `MeasuredClipWithHandles` records (`temporal_handles.refine_clip_with_handles`) with separate Gate-3 `is_binding_eligible(record) is True` core and handle refinements, preserving source-native integer PTS and rational timebases without nominal-FPS conversion.
4. **`PROPOSAL_GENERATION`**: Assembles **5 materially distinct, nonbinding Reels rough-cut proposal variants** (`ReelsProposalSet`, `status="PROPOSAL"`, `evidence_class="EDITORIAL_INFERENCE"`, `binding_eligible=False`, `export_eligible=False`) across multiple distinct occurrences (`reels_proposal.build_reels_proposal_set`) and persists `proposal_set.json`.
5. **`INTERCHANGE_AND_QC_DIAGNOSTICS`**: For every proposal variant, constructs the non-production Gate-3 `EditPlanRevision(plan_scope="SYNTHETIC_FIXTURE")` using `SYNTHETIC_HUMAN` editorial decisions (`bridge_variant_to_synthetic_edit_plan`), builds the authoritative `EditableTimelineInterchange` (`timeline_interchange.build_editable_timeline_interchange`), persists `interchange_<variant_id>.json` and `otio_<variant_id>.otio.json`, and verifies lossless OTIO JSON readback round-trip (`load_otio_timeline_json` -> `import_otio_timeline_dict`).
6. **`JOURNEY_RECEIPT`**: Verifies source byte SHA-256 invariance (`source_bytes_unchanged=True`) and writes `journey_receipt.json` (`vip_fvs.reels_journey_receipt.v1`) and `journey_journal.json` (`vip_fvs.reels_journey_journal.v1`).

---

## 2. Explicit Non-Claims and Hard Boundaries

This operator journey is strictly local-first and synthetic-only:

- **`synthetic_only: true`**: Uses deterministic generated ISO-BMFF containers and `vip-fvs-fake-runtime/v1` synthetic vectors. Fake embeddings do **not** demonstrate real visual/semantic retrieval quality (`SYNTHETIC_FAKE_EMBEDDINGS_DO_NOT_DEMONSTRATE_SEMANTIC_QUALITY`).
- **`export_eligible: false` & `real_authority_eligible: false`**: Proposal variants (`ReelsProposalSet`) and `SYNTHETIC_FIXTURE` edit plans carry no production render or export authority.
- **`human_gold_accepted: false`**: Synthetic human decisions (`principal_kind="SYNTHETIC_HUMAN"`) never substitute for authentic human editorial approval or the frozen 177-judgment evaluation protocol.
- **`external_nle_import: "NOT_OBSERVED"`**: OpenTimelineIO (`Timeline.1`) JSON serialization and local library readback are verified offline, but import into Adobe Premiere Pro, DaVinci Resolve, or Final Cut Pro remains `NOT_OBSERVED`.
- **Fail-closed unattested source rejection**: Even when `DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER`, arbitrary unattested external video files are refused (`JOURNEY_UNATTESTED_SOURCE_REFUSED`).

---

## 3. Reproducible Command-Line Recipe

Run the operator journey from the repository or worktree root using the shared read-only `.venv` with `GIT_CONFIG_COUNT` unset and `PYTHONNOUSERSITE=1`:

```sh
env -u GIT_CONFIG_COUNT PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH="src:experiments:scripts" \
  .venv/bin/python -m vip_fvs.cli_reels_journey \
  --output-root /tmp/vip_fvs_reels_journey_demo \
  --query "ballet rehearsal spin performance" \
  --seed 42 \
  --target-duration-seconds 30 \
  --requested-variant-count 5
```

### Simulated Interruption and Deterministic Restart (`--stop-after-stage` / `--resume`)

You can stop after any stage (`FIXTURE_AND_MANIFEST`, `INDEX_AND_RETRIEVE`, `TEMPORAL_REFINEMENT`, `PROPOSAL_GENERATION`, `INTERCHANGE_AND_QC_DIAGNOSTICS`) and resume deterministically from `journey_journal.json`:

```sh
# 1. Stop after Stage 3 (TEMPORAL_REFINEMENT)
env -u GIT_CONFIG_COUNT PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH="src:experiments:scripts" \
  .venv/bin/python -m vip_fvs.cli_reels_journey \
  --output-root /tmp/vip_fvs_reels_journey_resume_demo \
  --query "ballet rehearsal spin performance" \
  --seed 42 \
  --target-duration-seconds 30 \
  --requested-variant-count 5 \
  --stop-after-stage TEMPORAL_REFINEMENT

# 2. Resume to completion and verify byte-identical proposal_set_digest & interchange_digests
env -u GIT_CONFIG_COUNT PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH="src:experiments:scripts" \
  .venv/bin/python -m vip_fvs.cli_reels_journey \
  --output-root /tmp/vip_fvs_reels_journey_resume_demo \
  --query "ballet rehearsal spin performance" \
  --seed 42 \
  --target-duration-seconds 30 \
  --requested-variant-count 5 \
  --resume
```

---

## 4. Emitted Artifact Directory Layout

Inside `--output-root`, the journey emits the following link-guarded (`O_NOFOLLOW`, `st_nlink == 1`) artifacts:

```text
<output-root>/
├── generated_fixture_provenance.json      # Synthetic generator & recipe SHA-256 provenance
├── manifest.json                          # MultiSourceManifest (vip_fvs.multi_source_manifest.v1.1)
├── retrieval_candidates.json              # Occurrence-attributed POINT/MATCHED candidates
├── candidate_quality_report.json          # Cross-source diversity, duplicate groups & coverage report
├── measured_clips.json                    # Gate-3 MeasuredClipWithHandles pool
├── proposal_set.json                      # 5-variant ReelsProposalSet (status="PROPOSAL")
├── journey_journal.json                   # Stage-level checkpoint journal with artifact SHA-256 pins
├── journey_receipt.json                   # Final digest-pinned receipt (vip_fvs.reels_journey_receipt.v1)
├── media/
│   ├── dance_cfr_primary.mp4              # Occurrence 1 (1/25 CFR, identical bytes to Occurrence 2)
│   ├── dance_cfr_duplicate_copy.mp4       # Occurrence 2 (1/25 CFR, identical bytes to Occurrence 1)
│   ├── rehearsal_vfr_nonuniform.mp4       # Occurrence 3 (1/1000 VFR nonuniform deltas)
│   └── stage_ntsc_30000_1001.mp4          # Occurrence 4 (1/30000 NTSC rational timebase)
├── recipes/
│   └── *.recipe.json                      # Validated vip_fvs.fixture.v1 timing descriptors
├── inventory/
│   └── rev_journey_*/                     # Gate-0 source_manifest.json & discovery_authorization.json
├── synthetic_admission/
│   └── *-attestation.json / *-binding.json
├── index/
│   ├── .vip_fvs_multi_source_binding.json
│   └── generations/<generation_id>/       # Local SQLite & float32 vector index
└── interchange/
    ├── interchange_<variant_id>.json      # Tier 1 EditableTimelineInterchange
    ├── otio_<variant_id>.otio.json        # Tier 2 OpenTimelineIO Timeline.1 JSON
    └── synthetic_edit_plan_<variant_id>.json
```

---

## 5. Fail-Closed Refusal Codes

| Refusal Code | Trigger Condition |
| :--- | :--- |
| `JOURNEY_INPUT_PIN_MISMATCH` | Resuming with a different `query`, `seed`, `target_duration_seconds`, or `requested_variant_count` than recorded in `journey_journal.json`, or invalid input parameters. |
| `JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED` | Any stage artifact or `journey_journal.json` is missing on resume, truncated, non-canonical JSON, or its SHA-256 digest mismatches the journal. |
| `JOURNEY_SOURCE_MUTATED_OR_MISSING` | Any generated source `.mp4` under `media/` was modified, replaced, or deleted between stages or across resume runs. |
| `JOURNEY_UNATTESTED_SOURCE_REFUSED` | Caller supplied external/unattested source paths or a recipe descriptor failed `vip_fvs.fixture.v1` validation. |
| `JOURNEY_PATH_UNSAFE` | `--output-root` or any intermediate/leaf artifact path is relative, contains `..`, traverses a symlink, targets a hardlinked file (`st_nlink != 1`), or reuses a non-empty directory without `--resume`. |
| `JOURNEY_STAGE_INVALID` | `--stop-after-stage` names an unknown stage outside `JOURNEY_STAGES`. |
