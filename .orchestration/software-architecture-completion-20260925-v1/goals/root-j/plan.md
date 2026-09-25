# Root J — Gate-1 Framework Mainline Closure: Internal Executable Plan

**Goal:** Produce a current-main-native Gate-1 synthetic benchmark/framework capable of
representing and synthetically exercising future capability/representation benchmarks,
closing only genuine remaining Gate-1-local software-contract gaps, and stopping before
any real model/provider benchmark or winner selection.

**Architecture:** Historical Root E already produced a coherent, independently reviewed
Gate-1 framework. Gap-first revalidation against current main shows the entire Gate-1
surface is ABSENT from main (0 paths) while E's gate1 commit range touches only
`src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**` and gate1-local docs/state. E's
`src/gate1` depends on no non-Gate-1 product module (stdlib + intra-package only). Root J
therefore salvages E's terminal framework as current-main-native, adapts the one
mainline-incompatible artifact, then independently falsifies and boundedly repairs.

**Spec (binding):** `docs/superpowers/specs/2026-09-25-software-architecture-torrent-completion-design.md`
blob `bd82a8a878ff28771ff57f98ad617655869c1df7` (read from the read-only planning branch).

**Plan (binding):** `docs/superpowers/plans/2026-09-25-software-architecture-torrent-completion-execution-plan.md`
blob `54a882314f2abcb3e9dacb18c0fd478837591373`, Task 3 (Root J).

**Tech Stack:** Python 3 stdlib, pytest, JSON Schema draft 2020-12, UTF-8 canonical JSON,
SHA-256. No new package, provider SDK, model runtime, or network dependency.

## Global Constraints

- Base is `72c71b7474968fa2dc88ecf9145489226a4cc986`; execution branch is
  `execution/software-architecture-completion-20260925-v1/root-j-gate1-framework-closure`.
- Writable: `src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**`, `config/gate1/**` only if
  a verified gap requires it, `.orchestration/software-architecture-completion-20260925-v1/goals/root-j/**`.
- Everything else READ-ONLY; an external/shared need is recorded as `PRODUCED_CONTRACT_DELTA`, not edited.
- Historical E (`9b49e35a66d5bdea424eb12d3406bcabdb244773`) is READ-ONLY salvage/evidence.
  No wholesale merge/cherry-pick onto E; no reimplementation on E.
- No provider/model calls, no model downloads, no real benchmark, no winner/superiority
  claim, no Gate promotion, no protected media, no production execution, no force push,
  no main merge, no sibling mutation.
- Evidence classes stay exactly MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED,
  EDITORIAL_INFERENCE. `NOT_OBSERVED` is a status, not an evidence class.
- Never weaken a test to obtain GREEN.
- Bounded remediation: max three evidence-supported failed repair generations per
  load-bearing root-cause family, then park and continue independent READY work.

## Cycle 1 — SURVEY (COMPLETE)

Verified anchors:

| Anchor | Expected | Observed | Status |
|---|---|---|---|
| canonical main / base | `72c71b74…c986` | `72c71b7474968fa2dc88ecf9145489226a4cc986` | MATCH |
| design blob | `bd82a8a8…1df7` | `bd82a8a878ff28771ff57f98ad617655869c1df7` (planning branch) | MATCH |
| plan blob | `54a88231…1373` | `54a882314f2abcb3e9dacb18c0fd478837591373` (planning branch) | MATCH |
| historical E head | `9b49e35a…4773` | `9b49e35a66d5bdea424eb12d3406bcabdb244773` | MATCH |
| Root-J remote branch | pre-implementation = base | `72c71b74…c986` | MATCH |

Gap-first classification of historical E assets versus current main:

- Entire Gate-1 surface: **NEWLY_REQUIRED** (main has 0 gate1 paths; `git ls-tree origin/main | grep -c gate1` = 0).
- E base `d3b477db…` **IS** an ancestor of main; E is 50 commits ahead of the merge base on a
  gate1-local range only.
- E assets inside `src/gate1`, `schemas/gate1`, `tests/gate1`: **REUSABLE_AS_IS** with exactly one
  mainline adaptation (see Cycle 2 ADAPT-1).
- E's gate1-local `docs/superpowers/{specs,plans}/2026-09-24-gate1-*` and
  `.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-gate1-framework/*`:
  **OBSOLETE** as Root-J product (belong to the superseded portfolio; preserved as provenance
  on the historical branch, not re-added to main).
- E's `scripts/verify-workspace.sh` allowlist assumption: **CONFLICTS_WITH_CURRENT_AUTHORITY**
  as an implementation target — superseded by Root H (see E-DELTA-2 disposition).

Historical E terminal-claim verification against actual code (do not trust handoff):

- E handoff `GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS`, substantive head `0c433a20`.
- E-DELTA-1: handoff/state record it `RESOLVED` (remediated in `326d7bf4`). **Verified in code:**
  `src/gate1/errors.py` `ErrorCode` is a `StrEnum` closed vocabulary of 98 named codes; every
  failure identity is a typed member rather than a detail-string prefix. `Gate1Error.__init__`
  validates the code and raises `ValueError` for an unknown code.
- E-DELTA-3: handoff/state record `RESOLVED_BY_OWNER_RULING` (commit `a86a79f4`). **Verified in
  code:** owner ruling requires `operation` and `input_mode` to be MATERIAL + required pinned
  controls but NOT treatment-axis eligible, with treatment allowlist =
  `MATERIAL_DESCRIPTOR_FIELDS - {operation, input_mode}`. Lane L02 independently re-verifies.
- E-DELTA-2: handoff records `DEFERRED_SHARED_CONTRACT_DELTA` against
  `scripts/verify-workspace.sh`'s hard-coded `src/gate0/**` allowlist. Root H has since replaced
  that allowlist architecture with local-Git/manifest-derived authority resolution. Therefore
  E-DELTA-2 is **NOT reimplemented**. Compatibility verified empirically instead.

## Cycle 2 — PARTITION

Internal Gate-1 DAG (module dependency order):

```
errors, canonical, types
  -> descriptors -> comparison
  -> splits
  -> lineage
  -> accounting
  -> synthetic -> ranking -> evaluation
  -> artifacts
  -> verify
  -> control
```

Exclusive writer ownership (no two concurrent writers share a path):

| Owner | Exclusive paths | Nature |
|---|---|---|
| Root J | `src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**`, `goals/root-j/**` | only writer on the execution branch |
| Falsification lanes L01–L08 | `goals/root-j/lanes/<OWN>.md` only | READ-ONLY on all product paths |

Mechanically detected issues and dispositions:

- **Same-file writers:** none. Only Root J writes product paths; each lane writes exactly one memo.
- **Interface consumers/producers:** E's `src/gate1` imports only stdlib + `src/gate1.*`
  (verified by extracting every `import`/`from` line across all 15 modules). No cross-gate
  producer/consumer edge exists, so no shared-surface coordination is required.
- **Schema/implementation mismatches:** 14 schemas ship; all are valid JSON, all declare
  draft 2020-12. Registry declares 14 unique artifact ids and 14 unique paths with an explicit
  parent DAG. Registry `schema_version` is the artifact schema identifier (filename
  convention, e.g. `comparison.v1`) while a payload-local `schema_version` const is a distinct
  namespace; lane L04 verifies enforcement of both and of every named registry failure.
- **Duplicate concepts:** none found. E deliberately separates `schema_version`
  (registry-level artifact schema identifier) from `payload_schema_version` (payload-local).
- **Stale historical assumptions:** two, both handled:
  - ADAPT-1 (below) — pytest basename collision.
  - E-DELTA-2 — do not reimplement the obsolete allowlist.

**ADAPT-1 (the only product adaptation):** `tests/gate1/unit/test_verifier.py` collides with the
pre-existing `tests/gate0/unit/test_verifier.py`. The repository has ZERO `__init__.py` files
anywhere under `tests/` and relies on rootdir-relative, basename-unique test modules. Both
files collected fine in isolation but a combined `pytest tests` aborted with a
`import file mismatch` collection error. Resolution: rename the Gate-1 file to
`tests/gate1/unit/test_framework_verifier.py` (a Gate-1-local path, so no shared-surface edit
and no change to any shared convention). Verified: combined `pytest tests` then collects and
passes 881 tests.

## Cycle 3 — BUILD

B1. Salvage E's terminal gate1 tree byte-for-byte: 43 assets
    (15 `src/gate1` modules, 14 `schemas/gate1` schemas, 12 `tests/gate1` suites, 1 fixtures README,
    1 `conftest.py`). Verified with `git hash-object` against `git rev-parse <E>:<path>`:
    **all 43 blobs byte-identical to historical E prior to ADAPT-1**.
B2. Apply ADAPT-1.
B3. Commit the verified baseline (`187baad58939c7cfc961c31958d11f5dfd34f263`).

Initial verification of the salvaged baseline on current main:

- `tests/gate1` -> **269 passed**
- `tests/gate0` -> **179 passed**
- combined `tests` -> **881 passed** (after ADAPT-1)

Environment (resource-policy-v4 routine prerequisite recovery, REUSE-first ladder):
`.venv-gate1` goal-local venv; `pytest==8.3.3` (matches `requirements/gate0.lock`), plus
`numpy` and `Pillow`, which the pre-existing `tests/vip_fvs` collection requires. These are
test-only prerequisites; no product dependency, lockfile, or shared-environment change was made.
Recorded as package / resolved version / package manager / environment / install command under
the goal state; no elevated privilege, no provider/model activity.

## Cycle 4 — FALSIFY

Eight independent READ-ONLY lanes over the committed baseline, each writing exactly one memo:

| Lane | Attack surface |
|---|---|
| L01 | label / evaluation leakage firewall (`lineage.py`) |
| L02 | descriptor identity/material/treatment-axis semantics + schema conformance |
| L03 | source split / freeze contracts + source identity |
| L04 | artifact registry / manifest / digest integrity / run-root closure |
| L05 | deterministic ranking + downstream recomputation independence |
| L06 | frozen population / unit accounting / conservation |
| L07 | mode guards / fail-closed authority / synthetic non-claim / malformed input |
| L08 | whole-suite test efficacy (mutation-style) + 13-capability spec coverage |

Each lane must reproduce every claim with a runnable probe; unreproduced claims are
hypotheses, not findings.

## Cycle 5 — REPAIR

Bounded, TDD-first, Gate-1-local fixes to confirmed findings only, using
systematic-debugging. No test weakening. Max three failed repair generations per
load-bearing root-cause family.

## Cycle 6 — PROVE

- focused Gate-1 tests; complete `tests/gate1`; combined `tests` including Gate-0 regression;
- syntax/static checks; JSON Schema validity; workspace verifier;
- changed-path and secret audit; verification-before-completion;
- non-force push of Root J; fetch/read-back; prove local == remote Root-J terminal SHA;
- prove canonical main unchanged at `72c71b74…c986`.

## Review Focus

1. Real/unknown mode must be refused BEFORE any input open, provider/model resolution, or
   output-root creation — a dormant real route would be a critical authority defect.
2. Label data hidden behind aliases, nested references, digest preimages, or mutable objects
   must be found transitively.
3. Omitted pin entries, identity churn, or mixed fixture kinds must not disguise multiple
   material treatment changes.
4. A split connected by newly discovered byte/relation evidence must invalidate, not silently
   reallocate; balanced aggregates must not hide one missing plus one duplicate unit.
5. A re-digested but semantically forged ranking/report must fail at the recomputation
   boundary; synthetic values must never substantiate a real capability or winner claim.
