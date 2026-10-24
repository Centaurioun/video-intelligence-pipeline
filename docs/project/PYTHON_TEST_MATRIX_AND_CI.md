# Python synthetic smoke CI and runtime scope (2026-10-24)

**Scope:** development-only, model-free / protected-media-free regression checks. This document does **not** authorize real archive execution, model downloads, provider calls, production editing, or Gate promotion.

GitHub Actions workflow: [`python-synthetic-smoke.yml`](../../.github/workflows/python-synthetic-smoke.yml).

- **CI interpreter matrix:** CPython **3.11** and **3.14** (Ubuntu GitHub-hosted runner).
- **Dependency inputs:** `requirements/gate0.lock` pins `pytest==8.3.3`; smoke workflow additionally installs `jsonschema==4.26.0` and `numpy>=2.3,<3` / `pillow>=11.1,<13` (VIP-FVS and persistent-index import graph). Neither downloads models or archive media.
- **Smoke coverage:** canonical JSON (Gate 0), synthetic three-arm compatibility (Gate 1), fault semantics (Gate 2), synthetic ISO-BMFF timing (Gate 3), source-snapshot single-read/PTS and preflight-overlay validation.
- **Git checkout:** full history to avoid false failures when deterministic provenance references Git objects.
- **Boundaries:** these are selected **smoke tests**, not the complete repository test suite, not a macOS runtime attestation, and not evidence of Python compatibility for all optional/pilot interfaces.
- **Current runtime packaging:** repository root has no `pyproject.toml` or `requires-python` declaration; the CI matrix is an executable test contract, not a claim that all production functions support either interpreter.

Do not declare the matrix green until both GitHub Actions jobs have completed successfully on the exact candidate commit. A blocked or unavailable Actions runner is `NOT_OBSERVED`, not PASS. The Owner decides whether to make these checks required for merging later; no GitHub ruleset changes are part of this work.
