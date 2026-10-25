# Lane f2f3 determination — Gate-0 wave3 evidence-integrity (F2/F3)

- Lane: `lane/g0-f2f3-window-arm-integrity`
- Worktree: `.g0-wave3-worktrees/lane-f2f3`
- Base SHA: `5439bfcc0624d3cb0ceba81bd54e923f0fe95075`
- Scope: `src/gate0/contracts/validator.py`, `tests/gate0/**`, this lane evidence dir.
- Not claimed: Gate-0 PASS, schema changes, producer changes, real-archive/provider execution.

## 1. Defects reproduced before any fix (systematic-debugging Phase 1)

`docs/agent-runs/2026-10-25-g0-evidence-integrity-wave3/lane-f2f3/probe_false_green.py`
against `tests/gate0/fixtures/semantic-closure/` on unmodified production code:

| Probe | Result pre-fix | Expected |
|---|---|---|
| F2-a metadata ranked row `window_id: window_nonexistent` | ACCEPTED | ContractError |
| F2-b window_judgment `window_id: window_nonexistent` | ACCEPTED | ContractError |
| F2-c representation `revision_id: rev_unknown` | ACCEPTED | ContractError |
| F3-a both arms declared, metadata-only ranked rows | ACCEPTED | ContractError |
| F3-b both arms declared, embedding-only ranked rows | ACCEPTED | ContractError |

Full transcript: `red.log`. The probes match D8-independent-review F2/F3 probes #5/#6.

## 2. Contract-authority verification (claims checked against the frozen docs)

Confirmed:
- **Technical-window canonical owner** is `window_sample_manifest.jsonl`
  (`sample_target` records, every planned target across
  PLANNED/SELECTED/FAILED/OMITTED/QUARANTINED/EMPTY), per
  `docs/implementation-spec-v1.1.md` §3 ownership rule, D8 decision §3 and D8-3
  ("technical window is canonical in window_sample_manifest.jsonl"). The
  `run_manifest.json` `windows` projection is `_window_entries(manifest)` =
  `manifest.get("windows", [])`, populated from SUCCEEDED sampling rows with
  `raw_pts` (`src/gate0/execution.py` `_window_evidence`, `_stage_rank`), so it
  cannot be the sole FK target without rejecting valid failed windows.
- **Valid window** = at least one `sample_target` row for that `window_id` for
  any `coverage_status`/`pts_status`; decoded samples are not required. This is
  what the frozen schema's `coverage_status` enum
  (PLANNED/SELECTED/FAILED/OMITTED/QUARANTINED/EMPTY) permits.
- **F3 condition is authority-settled for `ranked_candidates`**: D8-1
  ("the producer emits both configured arms at `prepare` time (the rank stage
  always scores both D03 arms)"), ADR D03 `FROZEN_NOW` (exactly one local
  semantic arm + one transparent metadata baseline), and the D8 review F3
  required action ("require >=1 ranked row per declared arm kind (or arm id)
  when rows exist"). Empty ranked/judgment artifacts (pre-ranking runs) are
  exempt because the registry is only required once rows exist (spec :325-331).

Corrections / non-authoritative items (NOT implemented as contract rules):
1. **RETRACTED by Lead/independent review (2026-10-25).** An earlier version of
   this item claimed the producer emits `coverage_status: "SUCCEEDED"` outside
   the frozen schema enum. That is a misread: `src/gate0/temporal.py:65` defines
   `_WIRE_COVERAGE_STATUS = {"SUCCEEDED": "SELECTED"}` and `SampleTarget.to_dict()`
   (`src/gate0/temporal.py:94-95`) maps the in-process token to `SELECTED` before
   writing `window_sample_manifest.jsonl`; the mapping exists at BASE
   `5439bfcc0`. There is **no producer/schema mismatch**. Code unaffected.
2. A **revision↔window consistency** rule (representation `revision_id` vs the
   window's owning revision) is not authorized: `sample_target` rows carry no
   `revision_id`, and `window_id = f"{revision_id}_window_{index}"` is a
   producer construction (`src/gate0/temporal.py:137`), not a frozen parse rule.
   Parsing that string would invent a new contract rule. → DECISION_REQUIRED
   (see §5).
3. A **FINITE ⇒ successfully decoded sample** rule is not authorized: the
   frozen decision text states a valid window need not contain a successfully
   decoded sample, §5 excludes failed *vectors* from the primary ranking, and
   F1/D8-9 explicitly preserve failed/zero-vector status rows. The rank stage's
   SUCCEEDED-only projection is a producer implementation detail, not a
   normative cardinality rule. → DECISION_REQUIRED (see §5).
4. Per-kind presence is **not** authority-settled for `window_judgments`:
   §9.2 requires `arm_id`/`window_id` per judgment row but no minimum cardinality
   per kind; the producer's `load_reviewer_input` already requires both blind
   arm tokens among reviewer-input rows. Adding an artifact-level rule would be
   a new minimum-cardinality rule on the frozen contract. Not implemented;
   recorded for the Lead.

## 3. F2 disposition — IMPLEMENTED (window FK + revision FK)

`src/gate0/contracts/validator.py`:

- New helper `_source_revision_ids(source)` extracted from `_validate_discovery`
  (one canonical revision-inventory resolver, unchanged behavior there).
- `_validate_semantic_closure` builds `sampling_windows` from every
  `sample_target` payload row in `window_sample_manifest.jsonl` (any coverage
  status, any pts status).
- Every `ranked_candidates` row: `window_id` must resolve to
  `sampling_windows` → `ContractError("ranked candidate window_id does not
  resolve to window_sample_manifest")`.
- Every `window_judgments` row: `window_id` must resolve →
  `"window judgment window_id does not resolve to window_sample_manifest"`.
- Every representation `revision_id` must resolve to the `source_manifest`
  revision inventory → `"representation revision_id does not resolve to
  source_manifest"` (CANONICAL_CONTRACTS §6: representation joins a revision).
- The join is cross-artifact (candidate/judgment → sampling manifest), never a
  re-check of the row's own fields.
- Preserved: non-FINITE status rows may reference a window whose sampling is
  only FAILED/OMITTED (regression test
  `test_status_row_may_reference_a_window_with_only_failed_sampling`), and the
  FINITE⇒SUCCEEDED representation rule is unchanged.
- Not changed: `run_manifest.windows` is not consulted; no schema field added;
  `window_judgments`'s own `window_id` resolution is the only new judgment FK.

RED→GREEN evidence: `red.log` (6 failed, 5 passed pre-implementation) and
`green.log` (focused file 52 passed with `tests/gate0/unit/test_schemas.py`).

## 4. F3 disposition — IMPLEMENTED for ranked_candidates

When `ranked_candidates.jsonl` has rows, every arm declared in
`run_manifest.json` `arms` must contribute at least one ranked row; missing arms
raise `ContractError("ranked candidates must include every declared arm;
missing: <ids>")`. Because the existing closed-registry check already requires
exactly the two frozen kinds, per-arm ≈ per-kind. Status/failed/zero-vector rows
count (they carry `arm_id`). Empty ranked/judgment artifacts stay exempt.
`window_judgments` per-kind presence is not enforced (authority gap, §2.4).

## 5. Decision requests (focused; do not implement without Lead/contract-owner)

- **DR-F2-c**: authorize (or reject) a revision↔window consistency rule.
  Proposal if authorized: add `revision_id` to `sample_target` rows (schema
  change) or a `typed_interval` join, so the owning revision of a window is
  contractual rather than parsed from `window_id`. Affected artifacts:
  `window_sample_manifest.jsonl` schema/§9.2, `temporal.py`, `execution.py`,
  validator. Current authority insufficient: no `revision_id` on sample_target
  and no frozen `window_id` grammar.
- **DR-F2-d**: authorize (or reject) `score_status == "FINITE"` ⇒ the referenced
  window must contain at least one decoded/succeeded sample. Affected:
  `ranked_candidates`/`window_sample_manifest` cross-artifact rule, §5/§9.3
  text, producer rank projection (currently SUCCEEDED-only). Current authority
  says a valid window need not contain a decoded sample.
- **DR-F3-judgments**: authorize (or reject) per-kind presence for
  `window_judgments` when rows exist. Affected: spec §9.2/§9.3 judgment
  cardinality. Current authority insufficient.

## 6. Test/fixture changes (each noted)

- New: `tests/gate0/integration/test_verifier_window_arm_integrity.py` (11 tests:
  F2 unknown window on ranked/judgment, representation revision FK, status-row
  pass over failed sampling, complete two-arm pass, CLI `--foreign-keys` rc30
  for unresolved window, F3 metadata-only/embedding-only fail, duplicate/
  undeclared arm preserved, empty-artifact pass, non-FINITE presence pass).
- Fixture: `tests/gate0/fixtures/semantic-closure/ranked_candidates.jsonl` gains
  `candidate_metadata_1` (metadata-floor, `window_1`, FINITE). Reason: the
  fixture itself encoded the F3 false green (both arms declared, embedding-only
  ranked rows) while being used as the "complete candidate" evidence base; under
  the new authority a complete candidate must carry both kinds.
- `tests/gate0/unit/test_schemas.py::test_metadata_candidate_without_representation_identity_passes`
  now also appends a kept embedding row, so the test still proves the
  metadata-without-representation rule without violating per-kind presence. No
  other existing assertion changed.

## 7. Verification (fresh commands recorded in green.log/full-suite.log)

- Focused: `tests/gate0/integration/test_verifier_window_arm_integrity.py` +
  `tests/gate0/unit/test_schemas.py` → 52 passed.
- Full: `tests/gate0 -q` → counts in `full-suite.log` (Python 3.11.9).
- `scripts/verify-gate0.py --foreign-keys --candidate-root <fixture>` →
  `foreign_keys=PASS` (integration test), rc30 on unresolved window.
