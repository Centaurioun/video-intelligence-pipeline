# Task 0 — Gate-0 schema/media baseline reproduction (evidence)

Status: **OBSERVED** (reproduction only; no fix, no Gate-0 claim)

- Lane: `.worktrees/g0-schema-media-closure-20261025`
- Branch: `implementation/g0-schema-media-closure-20261025`
- Frozen base: PR #166 head `d50bc631a4561775cf0bbd332cdde141e169b050` (= `d50bc631a`)
- Lane head at reproduction: `a2e9886e060fc5d5a221db7e5ee7beb14e744fac` (base + PR #168 plan doc `e9c2c9904`)
- Canonical main observed at start: `4144733cc3de04e928bff0c862693474a0a04c11` (not merged with #166)
- Python: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` 3.11.9, pytest 8.3.3, jsonschema 4.26.0
- ffmpeg/ffprobe: 9.0.2 (Homebrew)
- Reproduction script: [`baseline_repro.py`](baseline_repro.py) (disposable tmp inputs/outputs; only writes evidence JSON)
- Raw evidence: [`evidence/task0-baseline-summary.json`](evidence/task0-baseline-summary.json)

## Command

```bash
cd .worktrees/g0-schema-media-closure-20261025
PYTHONPATH=src ../../.venv-gate0/bin/python \
  docs/agent-runs/2026-10-25-g0-schema-closure/baseline_repro.py \
  --evidence-dir /tmp/g0_baseline_evidence
```

Runs the Wave-2 generated-media ten-stage chain (`prepare inventory split label preflight
extract embed rank evaluate report`) over freshly generated disposable MP4s
(`tests/gate0/fixtures/generated-media/build_media_corpus.py`), then the checked-in
verifier:

```bash
PYTHONPATH=src python scripts/verify-gate0.py --schema-payloads --candidate-root <run_dir>
```

## Observed result

| Stage | Exit |
| --- | --- |
| through `rank` | 0 |
| `evaluate` | 0 |
| `report` | **20** (expected: generated media blocks a Gate-0 decision; `gate_decision=NOT_RUN`, `status=NOT_RUN`) |

Published artifacts: exactly 13. Verifier `--schema-payloads` exit **30**.

```
source_manifest.json=FAIL                 discovery_authorizations.jsonl=PASS
split_manifest.json=FAIL                  policy_decisions.jsonl=PASS
gold_events.jsonl=FAIL                    queries.jsonl=PASS
window_sample_manifest.jsonl=FAIL         window_judgments.jsonl=PASS
run_manifest.json=FAIL                    gate_decision.md=PASS
ranked_candidates.jsonl=FAIL
runtime_and_failure_ledger.json=FAIL
metrics.json=FAIL
schema_payloads=FAIL:source_manifest.json
```

This exactly reproduces the eight failures reported by the PR #166 contract-owner proposal
(`docs/agent-runs/2026-10-25-four-gate-wave2/contract-owner-proposal.md`). Five artifacts
already validate.

## Failure classes (from the reproduction, literal pointers)

Payload diagnostic script also revalidates each artifact with
`jsonschema.Draft202012Validator` against the same checked-in schemas.

| Artifact | Errors | Representative literal pointers |
| --- | --- | --- |
| `source_manifest.json` | 6 | `/` — `records`/`revision_ids` unexpected; schema expects a bare record (`record_id`, `record_type`, `record_schema_version`, `record_digest`, `payload` required) |
| `split_manifest.json` | 6 | `/` — `records` unexpected; same bare-record expectation |
| `gold_events.jsonl` | 192 (48 rows) | `/payload/uncertainty` — `start`/`end` unexpected, `lower`/`upper` required; `/payload/time_domain` — `SEMANTIC_SECONDS` not in `[SOURCE_PTS, NORMALIZED_PTS, TIMELINE, TECHNICAL_WINDOW]` |
| `window_sample_manifest.jsonl` | 64 (32 rows) | `/payload` — `source_frame_identity`, `stream_index` unexpected; `/payload/coverage_status` — `SUCCEEDED` not in `[PLANNED, SELECTED, FAILED, OMITTED, QUARANTINED, EMPTY]` |
| `run_manifest.json` | 56 | `/` — ~30 extension keys (`corpus_kind`, `evidence_class`, `frozen_input`, …) unexpected; `/blinding` — `reviewer_ids` unexpected; `/artifact_envelopes/N/artifact_type` — filenames (`source_manifest.json`, …) do not match `^[a-z0-9][a-z0-9_-]{0,127}$`; `/artifact_envelopes/1/input_artifact_refs/0/artifact_type` |
| `ranked_candidates.jsonl` | 256 (256 rows) | `/payload` — `arm_id`, `end`, `input_artifact_refs`, `mapping_ref`, `origin`, `revision_id`, `start`, `time_base`, `window_id` unexpected |
| `runtime_and_failure_ledger.json` | 4 (4 events) | `/events/N` — `decision`, `outcome` unexpected |
| `metrics.json` | 13 | `/metrics/N/metric_id` — dot identifiers (`hit_at_10.metadata`, `family_hit_at_10.semantic.appearance`, `absent_query_diagnostic.metadata`, …) do not match `^[a-z0-9][a-z0-9_-]{0,127}$` |

No artifact was mutated; the media corpus was generated into a temporary directory and
discarded. No real/protected archive media, model, provider, or network access was used.

## Baseline test suite (separate finding D9)

```bash
PYTHONPATH=src ../../.venv-gate0/bin/python -m pytest tests/gate0 -q
```

Result at lane head: **621 passed, 1 failed in 197.20s**.

Failure: `tests/gate0/unit/test_evidence_seal.py::test_task15_has_no_successor_behavior_delta`
at `tests/gate0/unit/test_evidence_seal.py:128`:

```
AssertionError: .gitignore
assert '30b0e72579ab...7e77838a0288d' == '048cea246329...a382f5f4f1f6e'
```

Cause: PR #166 commit `d50bc631a` added, after the generic `media/` ignore rule in
`.gitignore`, the re-inclusion exceptions:

```
# Gate-0 `media` source/test packages are tracked implementation code, not generated media.
# (Re-include them after the generic generated-media `media/` rule above.)
!src/gate0/media/
!tests/gate0/media/
```

`test_task15_has_no_successor_behavior_delta` requires `.gitignore` (a Task-15-owned file in
the frozen predecessor plan) to be byte-identical to accepted commit
`bf7e68e856cc64ddc5ca86be8172331320f77e74`. The exceptions are functionally required
(main's `media/` rule would otherwise ignore new files under `src/gate0/media/`), but the
evidence-seal guard is not satisfied by PR #166 at its own head.

Consequence: the PR #166 execution report's "622 passed in 182.72s" is **not reproducible** at
`d50bc631a`; the observed count is 621 passed, 1 failed. This is pre-existing at the frozen
base (not introduced by this lane) and is recorded for adjudication (D9 in the decision memo),
not silently repaired. Task 7's "full pytest" gate is therefore blocked on D9's disposition.

## Non-claims

- No Gate-0 PASS. Benchmark/gate decision remains `NOT_RUN`.
- 8 schema failures are **observed drift**, not schema-semantic amendment; no schema or
  producer change is claimed or made by Task 0.
- Media sampling evidence class is `MEASURED`; embedding/ground truth remain
  `SYNTHETIC_FIXTURE`; experiment result remains `NOT_OBSERVED`.
