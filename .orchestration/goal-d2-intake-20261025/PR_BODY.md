# Gate-0 D-2 intake validator + editor/gold loader conformance (PKT-D2-1 / PKT-D2-3)

Bounded, text-only readiness checker for the existing thirty-field D-2 Owner-input
matrix, plus source-only characterization of the existing query/gold loaders.

- **Base:** `48d33345b15dc33712ca4fc7201745d9ec38ef5c` (pinned canonical main)
- **Governing input:** `docs/gate0/D2_OWNER_INPUT_INTAKE_CHECKLIST_2026-10-25.md`
  (Part B rows, Part C state rules, Part D D-3 boundary) and
  `docs/gate0/D2_OWNER_INPUT_READINESS_2026-10-25.md` §9 packets
- **Does not grant anything.** D-3 remains `NOT_AUTHORIZED`; no Gate promotion,
  no real corpus/media/model/network access. Every report states
  `authenticity: DECLARED_NOT_AUTHENTICATED`, `owner_approval_claimed: false`,
  `execution_authorized: false`.

## What changed

| File | Change |
| --- | --- |
| `src/gate0/d2_intake.py` | New isolated validator: thirty-field registry bound to checklist Part B, fail-closed package evaluation, deterministic JSON + Markdown report. |
| `scripts/verify_gate0_d2_inputs.py` | New thin CLI: `--package <d2-package-dir> --format json\|markdown`; exit 0/1/2. Not wired into the Gate-0 run CLI or any stage. |
| `tests/gate0/unit/test_verify_gate0_d2_inputs.py` | New 52 tests (RED first: `ImportError`). |
| `tests/gate0/unit/test_editor_and_gold_loader_conformance_d1.py` | New 42 characterization tests for the existing unwired editor-query / human-gold loaders. |
| `src/gate0/labels.py` | **Narrow fix only** after a proven failing test: `build_gold_events` assertion identity now reduces declared coordinates to exact rationals instead of `tuple(raw)`, which for canonical `{numerator, denominator}` mapping form produced the dict keys and could merge two one-reviewer intervals into a false two-reviewer assertion. |
| `.orchestration/goal-d2-intake-20261025/` | Compact ledger, RED/GREEN logs, reproducible synthetic evidence script and reports. |

Not modified: `src/gate0/execution.py`, `src/gate0/evaluation.py`, frozen Gate-0
schema/config/thresholds, canonical WBS, Owner authorization documents.

## Design in one paragraph

The D-2 package is a validator input envelope (`gate0.d2-intake-package.v1`), not a
parallel Owner-input schema: package id, fixture marker, attestation, and per-field
rows carrying `declared_status`, package-relative evidence artifact names + SHA-256
digests, and notes. Evidence is validated by the existing canonical helpers
(`canonical_json`, `identity`, `execution.load_editor_queries`,
`labels.build_queries`, `execution._authorized_query_cardinality`). Declared media
paths are rejected and never resolved. State precedence is structural: observation
rows are `NOT_OBSERVED`, ruling rows are `BLOCKED` before evidence is examined, and a
declaration can never override a missing contract decision. Synthetic evidence can
reach `validator_check=VALID` but never `VERIFIED`.

## Thirty-field results on synthetic inputs (NOT real Owner input)

Synthetic complete package (`fixture: true`, `SYNTHETIC_FIXTURE`), CLI exit **1**:

`VERIFIED 0 / PENDING 7 / BLOCKED 21 / NOT_OBSERVED 2` — exactly the checklist Part B
baseline. The 7 closable rows pass their deterministic checks but remain `PENDING`
with reason `SYNTHETIC_EVIDENCE_CANNOT_VERIFY`; rows 18/19 are `NOT_OBSERVED`;
21 ruling rows stay `BLOCKED`.

<details>
<summary>Thirty-field table (synthetic complete package)</summary>

| ID | Domain | Declared | State | Check | Ruling | Title |
| --- | --- | --- | --- | --- | --- | --- |
| G0-D2-01 | B.1 | COMPLETE | PENDING | VALID | - | Authorized corpus designation (60-120 min, >=3 sessions, >=6 revisions, family coverage) |
| G0-D2-02 | B.1 | ABSENT | BLOCKED | NOT_EVALUATED | R-03 | Rights/ownership basis and attesting authority |
| G0-D2-03 | B.1 | ABSENT | BLOCKED | NOT_EVALUATED | R-04 | Source-use and retention policy binding per revision |
| G0-D2-04 | B.1 | ABSENT | BLOCKED | NOT_EVALUATED | R-16 | Sensitivity/consent state |
| G0-D2-05 | B.1 | ABSENT | BLOCKED | NOT_EVALUATED | R-09/R-10 | Purpose-scoped ALLOW separating discovery from processing |
| G0-D2-06 | B.1 | ABSENT | BLOCKED | NOT_EVALUATED | R-05 | Egress-manifest content plus no-egress policy |
| G0-D2-07 | B.1 | ABSENT | BLOCKED | NOT_EVALUATED | R-14 | Inclusion/exclusion decisions per revision |
| G0-D2-08 | B.1 | ABSENT | BLOCKED | NOT_EVALUATED | R-16 | Relation grouping (exact-byte / transformed / partial-copy / same-session) |
| G0-D2-09 | B.1 | ABSENT | BLOCKED | NOT_EVALUATED | R-14/D-3-AUTH-1 | Source-disjoint development/evaluation partition (development 10-15 min) |
| G0-D2-10 | B.2 | COMPLETE | PENDING | VALID | - | 24 positive editor queries, 6 per family |
| G0-D2-11 | B.2 | COMPLETE | PENDING | VALID | - | 8 plausible-absent editor queries |
| G0-D2-12 | B.2 | COMPLETE | PENDING | VALID | - | 8 development queries distinct from evaluation |
| G0-D2-13 | B.2 | ABSENT | BLOCKED | NOT_EVALUATED | R-11 | Frozen query/split/gold/rubric/reviewer/config/threshold digests |
| G0-D2-14 | B.3 | COMPLETE | PENDING | VALID | - | Two named reviewers |
| G0-D2-15 | B.3 | ABSENT | BLOCKED | NOT_EVALUATED | R-01 | Reviewer independence criteria and declaration |
| G0-D2-16 | B.3 | ABSENT | BLOCKED | NOT_EVALUATED | R-02 | Adjudicator appointment and procedure |
| G0-D2-17 | B.3 | COMPLETE | PENDING | VALID | - | Blinding values, token map and access scope |
| G0-D2-18 | B.3 | ABSENT | NOT_OBSERVED | NOT_APPLICABLE | D-3-AUTH-2 | Two-reviewer full-corpus catalog grades 0/1/2 with interval uncertainty |
| G0-D2-19 | B.3 | ABSENT | NOT_OBSERVED | NOT_APPLICABLE | R-18 | Post-ranking blinded top-ten-union audit |
| G0-D2-20 | B.4 | ABSENT | BLOCKED | NOT_EVALUATED | R-06 | Offline model identity/weights/processor/dimension plus public licence |
| G0-D2-21 | B.4 | ABSENT | BLOCKED | NOT_EVALUATED | R-06 | Runtime precision, preprocessing, pooling, space id and tie rule frozen |
| G0-D2-22 | B.4 | ABSENT | BLOCKED | NOT_EVALUATED | R-07/R-08 | Host and sandbox/child-boundary attestation |
| G0-D2-23 | B.4 | ABSENT | BLOCKED | NOT_EVALUATED | dependency-authorization | Dependency lock, no-install, BLAS and cache discipline |
| G0-D2-24 | B.5 | ABSENT | BLOCKED | NOT_EVALUATED | R-11 | Configuration freeze approval |
| G0-D2-25 | B.5 | ABSENT | BLOCKED | NOT_EVALUATED | R-10/D-3-AUTH-3 | Explicit execution authorization |
| G0-D2-26 | B.5 | COMPLETE | PENDING | VALID | - | gate_owner_id bound and equal across config and manifest |
| G0-D2-27 | B.5 | ABSENT | BLOCKED | NOT_EVALUATED | R-15 | Post-run Owner acceptance and signed promotion record |
| G0-D2-28 | B.5 | ABSENT | BLOCKED | NOT_EVALUATED | D-3-AUTH-2 | Real review_input.authorized_root and file digest |
| G0-D2-29 | B.5 | ABSENT | BLOCKED | NOT_EVALUATED | R-04/D-3-AUTH-3 | Retention/cleanup/tombstone execution authority |
| G0-D2-30 | B.5 | ABSENT | BLOCKED | NOT_EVALUATED | R-09 | Discovery authorization scope (DISCOVER/HASH/PROBE only) |

</details>

Second run: identical declarations marked `OWNER_SIGNED` (still no external
attestation) gives `VERIFIED 7 / PENDING 0 / BLOCKED 21 / NOT_OBSERVED 2`, exit 1,
`authenticity: DECLARED_NOT_AUTHENTICATED`. Empty package reproduces the baseline
exactly. `exit 0` is therefore structurally unreachable under the current contract
(21 `BLOCKED` + 2 `NOT_OBSERVED`), by design.

## RED → GREEN chronology

1. RED `evidence/lead-red.log`: `ImportError: cannot import name 'd2_intake'`.
2. GREEN `evidence/lead-green.log`: 52 passed.
3. PKT-D2-3 characterization wrote the new conformance suite, found the
   `build_gold_events` identity defect (memo `lanes/B-conformance.md`).
4. RED `evidence/labels-fix-red.log`: 2 failed with the pre-existing conflation.
5. GREEN `evidence/labels-fix-green.log`: 94 passed (both new suites) and 197 passed
   (affected existing gold/label/reviewer suites).

## Local verification

```
cd .worktrees/goal-d2-intake-20261025
PYTHONPATH=src:experiments:scripts <repo venv python 3.14.9> -m pytest -p no:cacheprovider -q \
  tests/gate0/unit/test_verify_gate0_d2_inputs.py \
  tests/gate0/unit/test_editor_and_gold_loader_conformance_d1.py
# 94 passed

... -q tests/gate0/unit/test_schema_gold_events.py \
      tests/gate0/unit/test_authorized_local_d1_label_seams.py \
      tests/gate0/unit/test_split_labels.py \
      tests/gate0/unit/test_review_isolation.py \
      tests/gate0/unit/test_reviewer_envelope_d1.py
# 197 passed

PYTHONPATH=src:experiments:scripts ... scripts/verify_gate0_d2_inputs.py --package <synthetic> --format json
# exit 1, 0/7/21/2
```

Full Gate-0 regression (local, Python 3.14.9): `pytest -q tests/gate0/` — **1199 passed,
0 failed, 0 skipped in 206.53s** on the final fixed tree (exit 0) — see
`evidence/gate0-full-regression-after-review-fixes.log`. The pre-review baseline run
was 1182 passed (`evidence/gate0-full-regression.log`); the +17 are the new
round-1/2/3 hardening tests.

Local testing is not GitHub CI coverage; CI on this PR is the authoritative
cross-version run (Python 3.11 / 3.14).

## PKT-D2-3 verdict summary

- ENFORCED by existing loaders: 23/25-positive rejection; 6-per-family skew
  rejection; 7/9 absent and development rejection; duplicate query id; duplicate
  gold assertion key; malformed gold vocabularies/fractions/grades/third reviewer;
  reviewer-label isolation (`gold_excluded_from_ranker`, exact key sets).
- NOT_ENFORCED (documented, not silently "fixed"): absent rows accepted on
  DEVELOPMENT split; duplicate editor query text accepted; loader-level gold
  identity representation-dependent; no interval/uncertainty coherence. Only the
  assertion-identity defect that violated the frozen two-distinct-reviewers
  invariant was fixed, with a failing test first.
- NOT_OBSERVED (text cannot prove): gold authenticity vs synthetic origin; editor
  authorship / AI-rewrite provenance; editor-as-reviewer leakage. These stay
  `NOT_OBSERVED`/`BLOCKED` per the goal contract rather than being asserted.

## Independent review

Independent adversarial review was performed in a separate lane with read-only
code access and scratch-only packages (memo:
`.orchestration/goal-d2-intake-20261025/lanes/L-review.md`). Initial verdict:
**FIX_REQUIRED** (1 blocker, 1 major, 5 minor/nits). All substantive findings were
fixed with failing tests first (see `evidence/review-fix-red.log` then
`evidence/review-fix-green.log`); the review section below records disposition.

| ID | Severity | Finding | Disposition |
| --- | --- | --- | --- |
| F1 | BLOCKER | D-3 grant claims / absolute media roots in free-text `notes` or inside referenced JSON artifacts were not refused | **FIXED** — `_scan_text_claims` / `_scan_document_claims` now refuse D-3 tokens, claim verbs, absolute roots and media suffixes in notes, record keys and referenced artifact values (`D2_AUTHORIZATION_CLAIMED` / `D2_PACKAGE_PATH_ESCAPE` / `D2_MEDIA_PATH_DECLARED`, exit 2). Tests added for every probe the reviewer used. |
| F2 | MAJOR | Symlink artifact escaping the package directory was followed and read | **FIXED** — `artifact_path` resolves with `strict=True`, requires `is_relative_to(package_root)` and `is_file`; symlink escape -> `D2_PACKAGE_PATH_ESCAPE`. Test `test_symlink_artifact_escaping_package_is_refused`. |
| F3 | MINOR | Directory / unreadable / invalid-JSON artifacts raised raw `OSError` or a generic internal reason | **FIXED** — mapped to `D2_ARTIFACT_INVALID` except a genuinely missing artifact, which stays the documented per-row PENDING condition. Tests added. |
| F4 | MINOR | Duplicate members in artifact JSON were silently last-wins | **FIXED** — artifact JSON parsed with the same strict duplicate-detecting hook as the manifest; duplicates -> `D2_ARTIFACT_INVALID`. Test added. |
| F5 | MINOR | One conformance test was mislabelled "FIXED" although it passed before the fix | **FIXED** — relabelled **CHARACTERIZATION: pre-existing loader asymmetry, unchanged by the fix**; the two genuine pre-fix failures remain labelled as such. |
| F6 | MINOR | Equivalent mapping-vs-sequence assertion coordinates produced different `interval_id` per reviewer | **FIXED** — `interval_id` now derives from reduced coordinates, so both shapes share identity; regression test added. |
| F7 | NIT | `declared_status` reported but unused; `ABSENT` + valid digest could reach `VERIFIED` | **FIXED** — `ABSENT` together with evidence is inconsistent and stays PENDING (`DECLARED_ABSENT_BUT_EVIDENCE_PRESENT`); test added. |
| F8 | NIT | "never emits tokens" claim was broader than the machine output | **SCOPED** — documentation and claims now say no *state value* may be `AUTHORIZED`/`GRANTED`/`FROZEN`/`PASS`; the only occurrences of such words are the negated warnings (`NOT_AUTHORIZED`, `NOT_YET_AUTHORIZED`, "AUTHORIZED is not an allowed state"). |
| F9 | NIT | Self-referential artifact path / `__pycache__` | **ACCEPTED, no change** — self-reference is harmless (same-file digest binding) and `__pycache__` is git-ignored; no behaviour risk. |

Round 2 (re-review of `e614783`) returned `FIX_REQUIRED` on narrow residuals; all were
fixed tests-first (`evidence/review-round2-red.log` -> `review-round2-green.log`):

| ID | Severity | Finding | Disposition |
| --- | --- | --- | --- |
| N1 | MAJOR | Grant claims in free-text artifact values were exempt from the verb scan | **FIXED** — the scan applies to every string leaf; a claim now requires an authorization verb *and* a nearby authorization target (D-3, execution/processing/discovery authorization, corpus access, authorized root), so real claims refuse while benign prose does not (also N6). |
| N2 | MINOR | Absolute/media path used as a JSON mapping key was accepted | **FIXED** — mapping keys go through the full claim/path/media scan. |
| N3 | MINOR | Glued absolute paths (`root=/Users/x`) were not detected | **FIXED** — absolute-path regex matches glued, quoted, parenthesised and whitespace-delimited forms. |
| N4 | MINOR | Only top-level artifact duplicate members were detected | **FIXED** — duplicate detection recurses through the whole parsed artifact. |
| N5 | NIT | Full-regression evidence log was truncated mid-run | **FIXED** — rerun to completion on the fixed tree: 1199 passed, exit 0. |
| N6 | NIT | Over-refusal of benign prose | **FIXED** — narrowed claim targets; pinned by a test. |

Round 3 (re-review of `78b0805`) returned `ACCEPT_WITH_FIXES`; the remaining two
findings were fixed tests-first (`evidence/review-round3-red.log` ->
`review-round3-green.log`):

| ID | Severity | Finding | Disposition |
| --- | --- | --- | --- |
| N7 | MINOR | D-3 token used as an artifact mapping key was accepted | **FIXED** — keys now go through `_scan_text_claims`, which includes the D-3 token and grant-pair scan. |
| N8 | MINOR | Operation words in ordinary prose (e.g. "approved the execution of the jump") were refused | **FIXED** — claim targets narrowed to authorization objects; benign execution wording accepted and pinned by a test. |
| N9 | NIT | Heuristic evasions accepted (synonym verb, split token, >~60-character gap, fullwidth/single-backslash path) | **ACCEPTED, documented limitation** — a sufficiently paraphrased claim can evade text heuristics. This cannot grant anything: no state value is ever `AUTHORIZED`/`GRANTED`/`FROZEN`/`PASS`, D-3 authority is never representable, and no declared media/root is resolved or read. |

Round 4 (final verification of `62e094e`) returned **ACCEPT**, cleared to push and open
the PR: N7/N8/N9/N5 PASS; no new safety-relevant findings; no state or authority
change. One expectation caveat was recorded by the reviewer: the bare paraphrase
"owner approved execution" (no authorization noun) is still accepted, which belongs
to the documented N9 heuristic-scope residual rather than to a claim of refusal.

Reviewer-confirmed clean on the previous rounds and re-checked on the fixed tree: exact
30/30 field fidelity against checklist Part B (`0 / 7 / 21 / 2`), synthetic cap
cannot produce `VERIFIED` real-Owner evidence, exit 0 structurally unreachable
today, BLOCKED precedence over declarations, structural smuggling/path escapes
refused with exit 2, byte-identical determinism, and the `labels.py` fix is
minimal and provably closes the two-reviewer bypass without touching
`execution.py`/`evaluation.py`.



## Local verification notes

- Focused RED/GREEN logs are chronological and kept under
  `.orchestration/goal-d2-intake-20261025/evidence/`; the full run above is local
  (Python 3.14.9, `pytest 8.3.3`) — GitHub Actions results are reported separately on
  the PR and are not claimed here before they exist.
- `scripts/verify-workspace.sh` was also run in this worktree: high-confidence secret
  scan PASS, tracked-credential scan PASS, architecture/reference checks PASS except
  three environment-only failures that are not content regressions: (a) it requires
  the branch to be `main` (this is a feature worktree by design), (b) it needs the
  `external/` sparse checkouts, which exist only in the primary checkout, and
  (c) it expects the local-only ignored `prototypes/google-video-analyzer/.env.local`,
  which also exists only in the primary checkout.

## Boundaries

No real corpus or protected-archive operation, no media stat/listdir/read/probe/
hash/decode, no model download/load/inference, no network or provider call, no Gate
promotion, no production processing, no destructive Git. D-3 remains `NOT_AUTHORIZED`.
