# Python synthetic smoke CI and runtime scope (2026-10-24)

**Scope:** development-only, model-free / protected-media-free regression checks. This document does **not** authorize real archive execution, model downloads, provider calls, production editing, or Gate promotion.

GitHub Actions workflows:

- [`python-synthetic-smoke.yml`](../../.github/workflows/python-synthetic-smoke.yml) — the selected smoke subset summarized below.
- [`gate0-d1-integrated-regressions.yml`](../../.github/workflows/gate0-d1-integrated-regressions.yml) — targeted D-1 A/B/C and frozen Gate-0 synthetic contract regressions.
- [`gate0-broad-synthetic-regressions.yml`](../../.github/workflows/gate0-broad-synthetic-regressions.yml) — the complete `tests/gate0` selection (the broad Gate-0 regression surface). It installs only the pinned synthetic CI test prerequisites and pre-flights the frozen historical Git objects with `git cat-file -e`, so a checkout without preserved history fails loudly instead of surfacing as an opaque test error.
- [`gate2-receipt-report-regressions.yml`](../../.github/workflows/gate2-receipt-report-regressions.yml) — Gate-2 frozen synthetic carriers, narrative erratum, and report/receipt suite (`tests/gate2`).
- [`canonical-history-regressions.yml`](../../.github/workflows/canonical-history-regressions.yml) — canonical-history manifest validation and 33-node execution lane (`scripts/run_canonical_history_lane.py`).
- [`vip-mega-goal-synthetic.yml`](../../.github/workflows/vip-mega-goal-synthetic.yml) — generated-only VIP M0–M8 portfolio contract, unit, integration, and adversarial regressions.

- **CI interpreter matrix:** CPython **3.11** and **3.14** (Ubuntu GitHub-hosted runner).
- **Dependency inputs:** synthetic CI prerequisites (`pytest==8.3.3`, `jsonschema==4.26.0`, `numpy>=2.3,<3`, `pillow>=11.1,<13`) are declared in root [`pyproject.toml`](../../pyproject.toml) under `[dependency-groups].ci-synthetic` and pinned with transitive SHA-256 hashes in [`uv.lock`](../../uv.lock). All six synthetic CI workflows invoke the shared composite action [`.github/actions/setup-ci-python/action.yml`](../../.github/actions/setup-ci-python/action.yml), which keys the `uv` cache to `uv.lock` and installs the locked group with `--require-hashes --no-deps`. To regenerate `uv.lock` after updating `pyproject.toml`, run `uv lock`. Frozen [`requirements/gate0.lock`](../../requirements/gate0.lock) remains unchanged as a Gate-0 contract input. None of the workflows downloads models or archive media, and none adds a dependency beyond this locked set.
- **Smoke coverage:** canonical JSON (Gate 0), synthetic three-arm compatibility (Gate 1), fault semantics (Gate 2), synthetic ISO-BMFF timing (Gate 3), source-snapshot single-read/PTS and preflight-overlay validation.
- **Git checkout:** full history to avoid false failures when deterministic provenance references Git objects.
- **Boundaries:** these are selected **smoke tests**, not the complete repository test suite, not a macOS runtime attestation, and not evidence of Python compatibility for all optional/pilot interfaces.
- **Current runtime packaging:** root `pyproject.toml` declares `requires-python = ">=3.11"` and `[dependency-groups].ci-synthetic` with `[tool.uv] package = false` (no build backend or package installation); the CI matrix is an executable synthetic test contract, not a claim that all production functions support either interpreter.

Do not declare the matrix green until both GitHub Actions jobs have completed successfully on the exact candidate commit. A blocked or unavailable Actions runner is `NOT_OBSERVED`, not PASS. The Owner decides whether to make these checks required for merging later; no GitHub ruleset changes are part of this work.
