# Lane Q — regression command map and resource contention

## Envelope / preflight

- run_id: `run-20260921-local-semantic-pilot-implementation`
- lane_id: `Q-regression-map`
- task: review-only map of exact FVS, persistent-index, Gate-0, and Gate-3 regression commands plus resource contention
- effective model/reasoning: **VERIFIED EFFECTIVE `gpt-5.6-luna` / `medium`** (dispatch contract)
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/Q-regression-map`
- worktree_path: `/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/Q-regression-map`
- branch: `agent/run-20260921-local-semantic-pilot-implementation/Q-regression-map`
- base_sha: `9e421c36f6fca144dd839a87843182a83e74c6d6`
- head_sha: `9e421c36f6fca144dd839a87843182a83e74c6d6` (pre-write)
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/Q-regression-map.md`
- preflight: PASS; isolated non-main lane and observed head equals assigned base.
- pre-existing tracked/untracked state: clean at preflight (`git status --short --branch` showed only the lane branch).

## Canonical command map

Commands below are taken from the current branch's approved plan/receipt and the
integrated FVS closure evidence. They are command specifications; this lane did not
execute them, to keep the review-only lane read-only and avoid creating test artifacts.

### FVS / local semantic pilot

Primary focused FVS regression (requires the `experiments` and source roots plus
pytest, NumPy, and Pillow):

```bash
PYTHONPATH=experiments:src:. uv run --with pytest==8.3.3 --with numpy --with Pillow python -m pytest tests/vip_fvs -q
```

The acceptance path should additionally exercise both synthetic recipes through the
CLI (the test itself parametrizes `cfr_4s_shape` and `vfr_nonuniform`):

```bash
PYTHONPATH=src:. python -m vip_fvs.cli run --source <fixture> --query "target phrase" --index-root <tmp-index> --fake-embedder --scenario cfr_4s_shape
PYTHONPATH=src:. python -m vip_fvs.cli run --source <fixture> --query "target phrase" --index-root <tmp-index> --fake-embedder --scenario vfr_nonuniform
```

Use unique temporary `--index-root`/`--run-dir` values per invocation. The CLI
acceptance tests use fresh subprocesses and require source bytes to remain unchanged,
`all_checks_passed=true`, and `export_eligible=false`.

### Persistent local semantic index

The full persistent-index regression command, with the current package import root,
is:

```bash
PYTHONPATH=experiments:src uv run --with pytest==8.3.3 --with numpy --with Pillow python -m pytest -q experiments/persistent_local_index/tests
```

The earlier bare dependency form is useful only as a diagnostic because collection
requires NumPy/Pillow and the integrated closure must contain the `cli` and `embedding`
modules referenced by `test_cli_e2e.py` and `test_embedding.py`:

```bash
PYTHONPATH=experiments:src uv run --with pytest==8.3.3 python -m pytest -q experiments/persistent_local_index/tests
```

Historical inherited spike regressions (when that preserved experiment is present):

```bash
PYTHONPATH=src pytest -q experiments/single-video-semantic-spike/test_text_padding_regression.py experiments/single-video-semantic-spike/test_one_pass_sampler.py
```

The current branch does not contain that historical spike test directory, so the
inherited command is `NOT_OBSERVED` here and must not be reported as run.

### Gate-0

Receipt reproducibility commands for the local Python 3.11.9 environment:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/integration/test_synthetic_acceptance.py -q
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13 --synthetic-only
```

Approved implementation-plan full acceptance form (adds deny-network, security,
repeatability, and workspace checks):

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit tests/gate0/media tests/gate0/integration -q
PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py --synthetic-only --deny-network --schemas --foreign-keys --artifact-count=13 --secrets --redaction --prohibited-artifacts --no-provider
bash scripts/verify-workspace.sh
```

The implementation plan also names `scripts/verify-gate0.py --config --digests`,
`--inventory --source-immutable --selected-stream`, `--split --labels`,
`--sampling --target-conservation --selected-stream`, `--representations
--no-provider`, `--ranking --determinism`, `--metrics --decision-precedence`,
`--retention --rollback --invalidation --manifest-closure`, and
`--repeatability --repeat-comparison-closure --synthetic-only` as task-card checks.
These are focused options, not separate Gate-0 runtime lanes.

### Gate-3

The current branch's concrete local Gate-3 synthetic regression is:

```bash
PYTHONPATH=src uv run --with pytest==8.3.3 python -m pytest tests/gate3/test_fvs_synthetic.py -q
```

The FVS-integrated Gate-3 subset is included in the FVS command above (`tests/vip_fvs`).
At this SHA, `tests/gate3/` contains only `test_fvs_synthetic.py`.

Historical Gate-3 runner/verifier command paths are referenced by
`src/gate3/functional_prototype.py` and receipt code but are absent from the current
tree: `scripts/run-gate3-suite.sh`, `scripts/verify-gate3.py`, and
`scripts/make-gate3-receipt.py`. Therefore a full historical Gate-3 suite command and
its test inventory are **NOT_OBSERVED / unavailable at this SHA**; do not substitute a
fabricated command. The current supported executable test surface is the one-file
command above plus the FVS suite.

## Resource contention and scheduling constraints

1. Portfolio policy `docs/portfolio/portfolio-v1/resource-policy-v2.yaml` sets
   `heavy_local_exec.policy=SERIAL_OR_EXPLICIT_LEASE`,
   `max_concurrent_without_new_measurement=1`, and the same limit for
   `ffmpeg_or_model_heavy_exec`. Do not run persistent indexing, FVS CLI acceptance,
   and Gate-3 functional-prototype/media work concurrently.
2. Gate-3's local lease (`src/gate3/lease.py`) is an actual global lock at
   `/tmp/gate3-heavy-lease.lock`, with `MAX_CONCURRENCY=1`, a 300-second wall-clock
   ceiling, and 256 MiB watched-disk ceiling. A live owner must never be treated as
   stale; contention should fail closed. A recovered stale lock remains auditable.
3. Persistent-index tests use per-test temporary roots and exercise a single-writer
   lifecycle. Keep persistent-index writer/CLI tests serial with any other index-root
   writer; use distinct temporary roots for parallel lightweight unit collection only
   if the runner has explicitly accepted that resource plan.
4. FVS CLI tests invoke fresh subprocesses and synthetic media/FFmpeg paths; serialize
   them against Gate-3 and persistent-index heavy tests. FVS unit/adversarial tests
   without CLI/media are lighter, but the approved plan's safe default is one focused
   regression command at a time.
5. Gate-0 synthetic pytest/verifier checks are mostly lightweight and local, but the
   full integration/media/deny-network form can touch decoder/sandbox fixtures. Run it
   outside the heavy lease and do not claim host bwrap enforcement: current evidence
   leaves actual Linux child-boundary execution `NOT_OBSERVED`.
6. Never run real media, model downloads, provider/cloud requests, protected/archive
   media, or later-Gate execution as part of these regression commands. The accepted
   evidence is synthetic/local only; real-media and model-feasibility claims remain
   `NOT_OBSERVED`.

## Findings / verdict

- `FVS_COMMAND`: exact focused suite and CFR/VFR CLI acceptance commands are available.
- `PERSISTENT_INDEX_COMMAND`: exact full suite is available with NumPy/Pillow; the
  bare-dependency form is collection-diagnostic only. Historical spike regressions are
  unavailable in this tree.
- `GATE0_COMMAND`: exact receipt/plan suite and verifier commands are available.
- `GATE3_COMMAND`: current supported command is the one-file synthetic test; historical
  runner/verifier scripts named in source are missing at this SHA (`NOT_OBSERVED`).
- `RESOURCE_CONTENTION`: heavy local/model/FFmpeg execution must remain serial; Gate-3
  global lease is concurrency 1 and fail-closed.
- verdict: `COMPLETE — review-only command/resource map recorded; no canonical production files changed.`

