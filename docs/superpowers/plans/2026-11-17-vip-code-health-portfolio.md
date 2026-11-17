# VIP Git-Backed Code Health Portfolio — Implementation Plan

> **For agentic workers:** REQUIRED Superpowers routing: use `using-git-worktrees` for the isolated writer, `test-driven-development` for any behavior change, `systematic-debugging` for unexpected failures, `dispatching-parallel-agents` for real independent evidence collection, `requesting-code-review` for the exact convergence candidate, and `verification-before-completion` for success claims. Do not manufacture per-microtask reviewer loops.

**Goal:** make historic and current CodeScene findings available to both Codex and ChatGPT as immutable, exact-scan JSON evidence and a current owned triage backlog; enable useful parallel quality work without interrupting product delivery.

**Architecture:** one read-only evidence importer/validator, append-only per-scan JSON and a single-writer `backlog.json` on GitHub. One logical H0 dispatches Product and Quality leads with nonoverlapping source ownership. Code health bands are queueing signals, not automatic code-change orders.

**Tech stack:** Python 3.11+ standard library, existing GitHub/CodeScene source references, JSON Schema-equivalent validation, pytest/unittest. CodeScene API/export if accessible through current account permissions; otherwise bounded Brave evidence and prior recorded source with candid limitations.

**Spec:** `docs/superpowers/specs/2026-11-17-vip-local-registry-code-health-portfolio-design.md`

**Source orientation:** historical CodeScene PR #283 `047959f09a772e089ebe110c60bb366a15e7444d` (full scan 8440649) and current controller PR #295 `ce78d7137223a089ae08cd8d6087175f5e981c70` CodeScene PR delta; no assumption that old full scan is current main.

## Global constraints

- All Code Health reports on GitHub; no local-only authoritative quality DB. Use immutable snapshots, only one writer for aggregate backlog.
- Every measured score requires actual analysis ID/source URI, scope kind, source commit/branch and observed date. Unknown metrics remain NOT_OBSERVED. Never manufacture new score values or call old full-scan values current.
- Only first-party code affecting VIP execution/verification/tests; exclude vendored packages, generated assets, models, caches and irrelevant repos.
- Code Health is not runtime performance or test outcome. A score alone does not grant refactoring or assert vulnerability.
- Remediation cannot modify source paths currently owned by Product, or violate frozen Gate/source evidence contracts. User scheduling freeze successor is not alpha acceptance.
- All changes in non-main isolated branches and draft PRs until independently reviewed; no automatic main merge.

## Review focus

1. Full CodeScene scan and PR delta cover different commits/scopes; comparisons must refuse incomparable timelines.
2. Missing analysis timestamp/file name or a duplicated snapshot ID with different content: fail closed, preserve historical file.
3. A score 2.51 on an inactive verifier must not automatically preempt a current high-impact product correction.
4. Quality reviewer discovers product owner holds the same file path: quality source-writing is parked, independent inspection continues.
5. Code Health rises while behavior changes: fails targeted regressions or equivalence; do not present as an accepted improvement.

### Task 1 — Pure snapshot validation and historical import

**Files:**
- Create `scripts/vip_controller/code_health_portfolio.py`
- Create `tests/vip_controller/test_code_health_portfolio.py`
- Create `docs/quality/code-health/README.md`
- Validate/reuse existing `docs/quality/code-health/snapshots/8440649-96e14fd6.json` from this design branch (historical recorded source; mark `OWNER_RELAYED` wherever not independently reproduced).
- Validate/reuse existing `docs/quality/code-health/snapshots/pr295-ce78d713.json` from this design branch (PR delta; cite exact CodeScene check run/details URL and provenance).

**Proposed interfaces:** `validate_snapshot(snapshot: dict) -> dict`; `classify_scope(left, right) -> Comparable | NotComparable`; `import_historical_record(record: dict, source_refs: list[str]) -> Snapshot`.

- [ ] **RED:** missing exact code SHA, file path, analysis kind, timestamp, mixed scan scopes, duplicate finding IDs, nonsensical score outside valid scale, same snapshot ID conflicting evidence.
- [ ] **GREEN:** smallest pure validator and deterministic importer; immutable, stable JSON ordering. Preserve the six official targets from the prior verified record with their exact two-decimal display values and historic analysis ID. PR #295's three production scores and test score are PR delta evidence only.
- [ ] Publish an explicit limitations list: CodeScene historical source quoted from prior owner-relayed Brave review; not a new live API scan.
- [ ] No user-home paths, browser cookies, private browsing URL, full personal chat transcripts or locally generated media evidence in JSON.

### Task 2 — Triage and history tracking

**Files:**
- Modify `scripts/vip_controller/code_health_portfolio.py`
- Modify `tests/vip_controller/test_code_health_portfolio.py`
- Validate/reuse existing `docs/quality/code-health/backlog.json` from this design branch; update only through the single-writer guarded flow

**Proposed interfaces:** `propose_triage(snapshots: list[Snapshot], ownership: dict, impact: dict) -> list[Finding]`; `apply_backlog_proposal(previous: dict, proposal: dict, expected_base_sha: str) -> dict`.

- [ ] **RED:** exact same analysis replay changes priority silently, stale base, conflicting writers, PR-delta vs full-scan history compared as score trend, absent product-importance evidence yields fabricated P0.
- [ ] **GREEN:** sorted deterministic finding records, 1.0–3.9 / 4.0–5.9 / 6.0–7.9 / 8.0–8.9 / 9.0–10.0 band labels, with P0/P1 choices contingent on real ownership/impact/test/failure evidence.
- [ ] Preserve old snapshot records even when current rank or current source SHA changes. Prior PR #283 decision and existing debt stay historically correct.
- [ ] Publish backlog as JSON that can be fetched by ChatGPT; optional Markdown summary is derived, not another authority.

### Task 3 — Quality review frontier without duplicated H0s

**Files:** propose only minimal H0-level adapter in `scripts/vip_controller/` after exact existing PR #295 scheduler interface inspection and path ownership review, plus focused tests. Avoid editing `scheduling_state.py` unless a demonstrated missing pure contract forces it.

- [ ] **RED:** Product and Quality both try to write same source, quality worker edits current source while a product branch is stale, scanner has no source evidence, unapproved large refactor starts solely because score is low.
- [ ] **GREEN:** one H0 ownership/lease authority with optional Product and Quality area leads. READ_ONLY scan may proceed concurrently while source writes are exclusive; one non-main integration route remains.
- [ ] Distinguish `DISCOVERY_READY`, `REFRACTOR_CANDIDATE`, `WRITE_READY`, `BLOCKED_OWNERSHIP`, `PARKED`, and `ACCEPTED`; no blanket permission implicit in CodeScene alerts.
- [ ] Present a short priority-ordered proposal for quality work, but do not start full-repository refactors in this tooling milestone.

### Task 4 — Independent verification and publication

- [ ] Run focused `tests/vip_controller`, applicable relevant regression tests, JSON validation against source, file/secret leakage scan, whitespace and workspace verifier.
- [ ] Independent read-only exact-candidate review and CodeScene check analysis; do not optimize solely for a numeric score.
- [ ] Publish immutable snapshots, backlog, source/tests, and sanitized evidence in a draft PR on the verified existing H0/Quality stack. A separate documentation-only PR is permissible if integration requires it; never change canonical main directly.
- [ ] Report imported scans, all score sources, known missing CodeScene data and ownership conflicts, actual priority recommendations and `CODE_HEALTH_PORTFOLIO_READY` or precise BLOCKED disposition.
- [ ] Continue independent product work in parallel when already authorized; quality tooling itself is not the finished VIP product.

**Dependencies:** this can be implemented in parallel with the local registry after exact H0 integration/shared-contract ownership is assigned. No duplicate local SQLite Code Health database.
