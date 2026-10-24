# Gate-0 Diagnostic Execution — Product Execution Report

- Instance: `VIP-GATE0-DIAGNOSTIC-EXECUTION`
- Goal: `VIP-20261025-G0-PRODUCT-EXECUTION`
- Role: Gate 0 Implementation Root (DeepSeek Flash, LOW reasoning)
- Branch: `implementation/g0-diagnostic-product-20261025`
- Base (verified synchronized `origin/main`): `fe2e5352a284f0ce39012eb42f062cd3a47681e2`
- Design checkpoint inherited from main history: `a39d7447a364b3ceac13a5cc6d466b185235b9af`
- Backup ref observed only, never modified: `backup/OWNER-DO-NOT-MODIFY-main-20261024-17edacbe` = `17edacbe64983ae284f09a8386377200bf538ec3`

This report is execution evidence, **not** a Gate-0 promotion record. No Gate-0 PASS is
claimed anywhere: the executable chain below explicitly projects `NOT_RUN` because it was
produced from synthetic fixtures, not from the authorized 60–120 minute corpus.

## 1. What was actually missing (reproduced, not assumed)

The already-merged first-wave readiness memo is not repeated here; this lane starts from
the executable code and reproduces each gap.

| # | Gap (reproduced) | Evidence |
|---|---|---|
| 1 | No end-to-end execution. `inventory → prepare → metadata/semantic arms → rank → evaluate → report` existed only as disconnected helpers. | `src/gate0/cli.py` printed `{"status":"NOT_OBSERVED"}` exit 20 for every stage except `preflight`/`repeat`; `grep -rn "def run\|pipeline" src/gate0` found no orchestrator; nothing wrote the closed 13-artifact set. |
| 2 | Multi-revision inventory violated its own canonical JSONL ordering. | `ValueError: JSONL records must be ordered by record_id` from `canonical_jsonl_bytes` when more than one revision was inventoried. |
| 3 | Sampling identity collided across revisions and was not opaque-ID legal. | `window_id="window_{i}"`, `target_id="rev:0:0"`, `mapping_ref="rev:frame"` — `verifier T01_INVALID: invalid target_id` (`^[a-z0-9][a-z0-9_-]{0,127}$`). |
| 4 | Evaluation could not consume the gold interval evidence the label builder produces. | `_intersects` used `float()` and required a gold `uncertainty` field; rational `{numerator,denominator}` wire evidence raised `ValueError: gold uncertainty evidence is invalid protocol`. |
| 5 | The erratum-mandated `evaluate --review-input` CLI surface did not exist, and its authorized root was absent. | `grep -rn review_input src tests config scripts` → config/schema only; `tests/gate0/fixtures/review-input/` missing. |
| 6 | Ranker output had no window/interval/mapping evidence, so the metric join could not run. | `RankedCandidate` carries score/rank/tie only; contract §9.3 matching needs revision, window, exact origin/time-base and normalized interval. |

## 2. What was implemented and verified

### 2.1 Executable synthetic experiment (`src/gate0/execution.py`, new)

A synthetic-input dispatcher behind the frozen CLI surface. It activates only when
`<input-root>/synthetic-corpus.json` exists; every other input root keeps the previous
`NOT_OBSERVED`/blocked behaviour, so no authenticated-corpus run can accidentally be treated
as synthetic. Stage order, `stage_transitions`, `attempts`, idempotency keys and immutable
`REPORTED` status are still owned by the existing lifecycle/run-state modules.

Per stage it publishes only the closed artifact owners (`prepare` writes the run manifest and
empty ledger; `inventory` reuses `stages.inventory` for the three discovery artifacts;
`split`/`label` reuse `split.freeze_relation_split`/`labels.build_queries`/`build_gold_events`;
`preflight` records the four blocked child-network sentinel events; `extract`/`embed` reuse
`temporal.sample_targets`/`arms.semantic.embed_windows` with the synthetic decoder and fake
embedding adapters; `rank` joins both arms to typed window evidence; `evaluate` reuses
`evaluation.load_reviewer_input`/`evaluate`; `report` reuses `stages.report.render_gate_decision`
and owns `gate_decision.md`).

Reproducibility: all record/attempt/decision timestamps are fixed at
`1970-01-01T00:00:00Z`, artifact bytes are canonicalized before digesting, and the report stage
performs an in-process frozen-index replay plus a full-pipeline replay before deciding.

### 2.2 Contract repairs (smallest compatible)

- `src/gate0/temporal.py`: revision-qualified, opaque-ID-legal identity —
  `window_id=f"{revision_id}_window_{i}"`, `target_id=f"{revision_id}_w{i}_t{tick}"`,
  `mapping_ref=f"{revision_id}_map_{frame_id}"`. Locked by
  `tests/gate0/unit/test_window_identity.py` (RED: 32 pairs vs 16 unique; GREEN after fix).
- `src/gate0/inventory.py`: sort `discovery_authorizations` records by `record_id` before
  packaging, matching the canonical JSONL requirement (digest unchanged in meaning).
- `src/gate0/evaluation.py`: exact rational interval join (`_exact` → `Fraction`, symmetric
  uncertainty expansion, exact half-open intersection, preserved error vocabulary). Landed via
  the `eval-rational-repair` lane commit `697058885473d7c90fb5281e61a91a8e80675e50`, integrated as
  `2e4c9a8e4 fix(gate0): evaluate exact rational interval evidence`.
- `src/gate0/cli.py`: `evaluate` now requires `--review-input` exactly once (structural
  failures exit 30; policy denial later) and dispatches to the execution layer when the
  synthetic corpus is present. Existing host `preflight` binding and `repeat` semantics are
  untouched.
- `tests/gate0/fixtures/synthetic-input/generate.py`: deterministic synthetic corpus/labels/
  query-vector generator (4 revisions, 3 evaluation sessions, 6 windows, 4 s half-open
  windows, 2 FPS targets, unit and non-unit time bases, 24 positive + 8 absent + 8 development
  queries, two reviewers, declared zero-uncertainty intervals, graded scene family deliberately
  missed).
- `tests/gate0/fixtures/review-input/`: created the config-authorized review-input root that
  the erratum requires; only a README is committed. The end-to-end test writes the generated
  reviewer envelope there and deletes it in `finally`.

## 3. Executed commands and results (synthetic only)

Environment: repository-local Python 3.11.9, pytest 8.3.3, no installs, no network, no model
weights, `PYTHONPATH=src`.

| Command | Result |
|---|---|
| `pytest tests/gate0 -q` | **509 passed in 164.35s** (baseline before this lane: 487 collected; unit 425, integration 48) |
| `pytest tests/gate0/integration/test_synthetic_end_to_end.py -q` | **3 passed** — full chain, missing `--review-input` → 30, review-input outside authorized root → 30 |
| `pytest tests/gate0/unit/test_window_identity.py -q` | 1 passed |
| `pytest tests/gate0/unit/test_metrics_decision.py -q` | 31 passed |
| 10-stage CLI chain over generated fixtures | all stages exit 0 except `report` (20 by design) |
| `scripts/verify-gate0.py --candidate-root <run> --foreign-keys --manifest-closure --artifact-count 13` | exit **0**: `artifact_count=13`, `foreign_keys=PASS`, `manifest_closure=PASS` |
| `gate0.cli repeat --mode frozen-index --predecessor-run-id … --frozen-input-digest <manifest>` | exit **0**, `{"status":"EQUAL","evidence_state":"MEASURED"}` |

Measured synthetic metric values (fixture-declared, exact rational comparison):

| Metric | Value |
|---|---|
| `hit_at_10.semantic` | 18 / 24 |
| `hit_at_10.metadata` | 4 / 24 (transparent basename/parent token-set floor, unchanged) |
| `paired_lift.semantic_minus_metadata` | 14 / 24 |
| `family_hit_at_10.semantic.scene_composition_camera_movement` | 0 / 6 (deliberate gap) |
| other three semantic families | 6 / 6 each |

Decision projection: `benchmark_status=NOT_RUN`, `gate_decision=NOT_RUN`,
`stop_reason=NOT_RUN`, `stop_reason_detail=SYNTHETIC_FIXTURE_NOT_AUTHORIZED_CORPUS`,
exit 20. The report stage refuses a Gate-0 PASS from synthetic evidence by construction
(`validity="NOT_RUN"` when `evidence_class=SYNTHETIC_FIXTURE`); the replay comparison is still
`EQUAL`, so the refusal is attributable rather than masking a repeatability failure.

## 4. Frozen-contract invariants preserved

- 24 positive evaluation queries (six per family) + 8 plausible absent queries, plus a
  separate 8-query development set; frozen query version and blinded procedure ordering.
- Metadata baseline unchanged: original basename + immediate parent, casefold, non-letter/
  non-digit split, token-set Jaccard, no annotations/transcript/model text; empty/all-zero ties
  still logged.
- Two independent human reviewers per judgment group; labels are not ranker input; the rank
  stage's input surface is recorded in `run_manifest.label_isolation` and excludes
  `synthetic-labels.json` and `gold_events.jsonl`.
- No semantic timestamp is promoted to an edit boundary: candidates remain half-open 4 s
  technical windows with declared origin/time-base evidence; gold events remain
  semantic intervals with uncertainty.
- No seconds×FPS arithmetic: targets are integer ticks compared to integer PTS by
  cross-multiplication through exact rationals (`temporal.py`, `evaluation.py`).
- No Gate-0 PASS, no real-media edit/export, no model download, no provider/cloud call,
  no protected-media access, no canonical-main write.

## 5. Deliberate limitations and remaining dependencies

Synthetic evidence only. The following are **not** satisfied and must not be reported as
Gate-0 completion:

1. **Authorized corpus (G0.1.5)** — no 60–120 minute, ≥3 session, ≥6 revision local corpus
   was authorized in this run; `source_manifest` therefore covers synthetic revisions only.
2. **Editor-authored queries (G0.2.2)** — the 32 evaluation queries used here are synthetic
   placeholders. Real editor wording/version must be frozen separately; none of the synthetic
   query texts may be presented as editor input.
3. **Blind human labels (G0.2.3)** — no human review occurred. The generated reviewer envelope
   is a structural stand-in for the two-reviewer workflow, not human ground truth.
4. **Offline embedding model (G0.3.1/G0.3.3)** — the semantic arm used
   `SYNTHETIC_FAKE_EMBEDDER_V1` through the existing `FakeEmbeddingAdapter` seam. Model
   identity, weights digest, processor digest and space ID remain `NOT_OBSERVED`; the real
   `adapters/siglip_local.py` path requires licensed local weights.
5. **Host sandbox attestation (G0.1.4)** — the macOS/Stage-B bwrap child boundary is
   `NOT_OBSERVED`; synthetic runs record a config-bound attestation marked
   `host_sandbox_observation=NOT_OBSERVED` and must not be read as host enforcement evidence.
6. **Schema/contract drift (follow-up, shared contract — not modified here)**:
   `ranked_candidates` schema has no home for the interval/mapping evidence the metric join
   requires; `gold_events` schema has no `uncertainty` field (the stage injects the declared
   uncertainty from the label input); `window_sample_manifest` enums lack producer statuses;
   the checked-in `semantic-closure` fixture payloads do not satisfy the closed schemas. The
   enforced path here is `validate_artifact_set`; candidate-vs-schema validation is a
   contract-revision item, not something this lane may change.
7. **Real decoder/ffprobe adapter** — sampling PTS correctness is verified against the
   synthetic decoder contract; real media decode remains unexecuted.

## 6. WBS mapping (no checkmarks claimed; WBS not modified)

| WBS task | Status after this run |
|---|---|
| G0.1.1 inventory/source identity | VERIFIED_NO_CHANGE — existing code unchanged, exercised end-to-end |
| G0.1.2 arms foundations | VERIFIED_NO_CHANGE — metadata floor unchanged; semantic arm exercised through fake adapter |
| G0.1.3 S8 evidence extraction | VERIFIED_NO_CHANGE — untouched |
| G0.1.4 readiness reconciliation | **Advanced materially**: executable gaps 1–6 reproduced and repaired; host/real-corpus prerequisites remain, so task stays open |
| G0.2.1 query families/rubric | VERIFIED_NO_CHANGE — four families, grade 0/1/2 preserved |
| G0.2.2 query preparation | Not completed (synthetic placeholders only) |
| G0.2.3 blind ground-truth review | Blocked on G0.1.5 + human reviewers |
| G0.3.1 configuration freeze | Not completed (no authorized source/config freeze; synthetic config only) |
| G0.3.2 metadata baseline | Product functionality **implemented and executed** on synthetic corpus; task remains corpus-dependent |
| G0.3.3 semantic visual arm | Same — implemented/executed with fake embeddings; real model blocked |
| G0.3.4 repeatability | Implemented and verified for synthetic runs (frozen-index EQUAL, no differences); real-resource measurements NOT_OBSERVED |
| G0.4.1–G0.4.3 metrics | Implemented and executed (Hit@10, lift, family split, secondary metrics, absent queries); no real-corpus values |
| G0.4.4 attributable decision | Implemented; projects NOT_RUN for synthetic evidence |
| G0.4.5 acceptance/promotion | Not started — requires separate owner authorization |

## 7. Executable instructions for the eventual authorized corpus run

These are placeholders for the owner-authorized execution; do not fabricate inputs.
Prerequisites: authorized local corpus + retention policy, editor-frozen `queries.jsonl`
(24 positive/8 absent, 8 development), two independent reviewers, licensed offline embedding
model, Linux host with `/usr/bin/bwrap` + interpreter, reviewed config.

```bash
export REPO=/path/to/video-intelligence-pipeline
export PYTHONPATH=$REPO/src
INPUT_ROOT=/authorized/local/inputs     # corpus per frozen source manifest
OUTPUT_ROOT=/authorized/local/outputs
RUN_ID=run_gate0_eval_$(date -u +%Y%m%dT%H%M%SZ)

# 1. Inventory/prepare/split/label with the frozen manifests, then host preflight
for stage in prepare inventory split label preflight; do
  python -m gate0.cli "$stage" --run "$OUTPUT_ROOT/$RUN_ID" --config config/gate0/default.json \
    --input-root "$INPUT_ROOT" --output-root "$OUTPUT_ROOT" --run-id "$RUN_ID" || exit $?
done

# 2. Extract/embed/rank the frozen semantic arm
for stage in extract embed rank; do
  python -m gate0.cli "$stage" --run "$OUTPUT_ROOT/$RUN_ID" --config config/gate0/default.json \
    --input-root "$INPUT_ROOT" --output-root "$OUTPUT_ROOT" --run-id "$RUN_ID" || exit $?
done

# 3. Evaluate with the two-reviewer envelope beneath policy.review_input.authorized_root
python -m gate0.cli evaluate --run "$OUTPUT_ROOT/$RUN_ID" --config config/gate0/default.json \
  --input-root "$INPUT_ROOT" --output-root "$OUTPUT_ROOT" --run-id "$RUN_ID" \
  --review-input /authorized/review-inputs/reviewer-envelope.json

# 4. Report (sole gate-decision publisher), then read-only repeatability
python -m gate0.cli report --run "$OUTPUT_ROOT/$RUN_ID" --config config/gate0/default.json \
  --input-root "$INPUT_ROOT" --output-root "$OUTPUT_ROOT" --run-id "$RUN_ID"
DIGEST=$(python -c "import json;print(json.load(open('$OUTPUT_ROOT/$RUN_ID/run_manifest.json'))['frozen_input_digests']['frozen-index'])")
python -m gate0.cli repeat --run "$OUTPUT_ROOT/$RUN_ID" --config config/gate0/default.json \
  --input-root "$INPUT_ROOT" --output-root "$OUTPUT_ROOT" --run-id "$RUN_ID" \
  --mode frozen-index --predecessor-run-id "$RUN_ID" --frozen-input-digest "$DIGEST"

# 5. Verify the closed artifact set
python scripts/verify-gate0.py --candidate-root "$OUTPUT_ROOT/$RUN_ID" \
  --foreign-keys --manifest-closure --artifact-count 13
```

Only after that run may G0.4.1–G0.4.4 values be reported, and only a separate owner
authorization (G0.4.5) may promote the result.

## 8. Next READY Gate-0 tasks (no authentic corpus required)

1. Add a real `ffprobe`-based probe adapter to produce live `ProbeEvidence` (existing media
   tests show the adapter contract) — still requires no archive access if pointed at synthetic
   media bytes generated locally.
2. Add the real-media decoder adapter + PTS/time-base coverage-failure tests (VFR/non-unit
   time base, missing PTS, duplicate PTS) against synthetic containers generated locally.
3. Reconcile the shared artifact schemas with the producer fields this lane needed
   (candidate interval/mapping evidence, gold uncertainty, sample statuses) — requires the
   contract owner, not this lane.
4. Wire `siglip_local.load_cpu` behind an explicit licensed-asset precondition check that
   fails closed with `BLOCKED_PREREQUISITE` until weights are present.
5. Owner-corpus authorization package (G0.1.5) and editor query freeze (G0.2.2); then labels
   (G0.2.3), config freeze (G0.3.1), and the real paired experiment.
