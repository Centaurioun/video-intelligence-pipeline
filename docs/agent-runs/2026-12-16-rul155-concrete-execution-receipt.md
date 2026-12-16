# VIP-RUL-155 — Concrete harness follow-up receipt

**Authority:** RUL-155, issued after RUL-153 adjudication

**Qualification branch:** `codex/vip-rul145-sandbox-qualification-stage1-20261216`

**Frozen base:** `6bf4ad2453954e32de0900d96c434d5535dbe08d`
**Scope:** isolated qualification harness source/tests and sanitized `docs/agent-runs/` only

## Outcome

The authorized harness-only work is complete. RUL-150's single Stage 2 attempt remains consumed. No second Stage 2 attempt was made. The harness test runner is synthetic evidence and does not establish sandbox enforcement, application readiness, Python/PyTorch compatibility, operational qualification, product acceptance, or Gate status.

## Findings and disposition

| Finding | Disposition | Evidence |
|---|---|---|
| F23 — post-executor deadline | Fixed. The sequence checks monotonic time after every executor return, classifies late zero exit separately, and prevents later dispatch. Deadline ordering is validated. | Focused red/green logs and 33-check final run in the ignored RUL-155 output root. |
| F24 — evidence outcomes | Fixed. Sink outcomes distinguish complete, deadline, I/O failure, partial write, and completion after deadline; partial bytes are retained explicitly. | Test coverage includes descriptor-backed writes and distinct I/O/deadline outcomes. |
| F25 — consumed attempt | Fixed. Exclusive marker creation is descriptor-relative and durable; duplicate IDs fail closed across registry recreation and a separate synthetic process. Consumption is not authorization. | Tests cover fresh registry and fixture-process reconstruction plus ambiguous marker. |
| F26 — path race | Fixed for the tested root. No-follow descriptor traversal and exclusive creation pin the validated parent; root/nested symlinks and controlled parent replacement are covered. | Baseline probe recorded `PATH_CHECK_THEN_PATH_WRITE_DIVERTED=true` (expected failure, exit 1); candidate controlled race test passes. No writes escaped the synthetic output root. |
| F27 — concrete executor | Implemented as a minimal explicit-argv Foundation process executor restricted to an allowlisted regular executable. Bounded runtime, TERM/KILL, direct-child reap, output and lifecycle are recorded. | Actual inert fixture tests cover success, nonzero exit, timeout/escalation, reap, and disallowed executable. Descendant status remains `NOT_OBSERVED`. A pre-fix behavioral RED was not observed because RUL-153 had no concrete executor to exercise. |
| F28 — authority record | Recorded additively in [RUL-154 authority adjudication addendum](2026-12-16-rul154-authority-adjudication-addendum.md). RUL-154 adjudication controls; conflicting RUL-152 permission is revoked. | Historical RUL-150/RUL-152/RUL-154 records were preserved. |

The repeatability pass surfaced a fixed-name evidence-record collision on a second test run. The sink now creates per-instance UUID-prefixed evidence names; collision handling remains covered using a deliberately shared test prefix. The failed rerun log is retained. The frozen local output root is mode `0700`; no prior evidence was deleted.

## Verification

- Toolchain: `/usr/bin/swiftc`, macOS SDK `MacOSX27.3.sdk`, target `arm64-apple-macosx13.0`.
- Exact compile command and runner invocation are recorded in the [execution plan](2026-12-16-rul155-concrete-execution-plan.md).
- Final synthetic result: exit `0`, `SYNTHETIC_TESTS_PASSED=33`.
- `git diff --check`: passed after the final source changes.
- Independent review: performed on immutable source candidate `77532ab55f8a2b586b9d8d1b9f882da1eb59533a` (tree `bb6b7eddab14f59f0ea72d84a00011183601d1a7`). The reviewer independently compiled and ran the suite: exit `0`, 33 passed, 0 failed; no blocking findings. Review output/logs are preserved under `apps/macos/VIPSandboxQualification/.build/rul155-harness-tests/independent-review-final/review-2026-12-16/`.
- No app, helper, loopback control, shell, Python, `hdiutil`, model, media, protected runtime, network listener, or Stage 2 probe was run under this work package.

## Preserved state and limits

- RUL-150 attempt `rul147-20261216-a` remains consumed; no retry or detach command was issued here.
- Accepted Stage 1 app/helper/control artifacts were not rebuilt, re-signed, launched, or modified. Their previously accepted identities remain historical evidence, not a new operational check.
- The RUL-150 raw attempt log and out-of-scope `/tmp/rul150-start-record` remain preserved as documented by the prior receipt.
- Stage 2 execution, native sandbox behavior, scratch capacity, filesystem denial, loopback denial, and volume state are not established by this harness work.
- No engineering branch or canonical `main` change is included.

## Publication fields

The source candidate is signed and immutable. This receipt is published only on the qualification branch by a signed, non-force fast-forward commit.

- Source commit/tree: `77532ab55f8a2b586b9d8d1b9f882da1eb59533a` / `bb6b7eddab14f59f0ea72d84a00011183601d1a7`.
- Receipt commit: pending.
- Qualification remote readback: pending.
- Canonical `main` observed: `8b726fdb38835b808deddf6a654b22575abb3889` at start-of-turn fetch; final observation pending.
- Remaining restrictions: no Stage 2 retry; no sandbox artifact launch; no runtime, model, media, provider, production app/Bridge, T10-B1, integration, product acceptance or Gate promotion.
