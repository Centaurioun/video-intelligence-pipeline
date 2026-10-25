# Gate-0 evidence-integrity wave-3 — independent adversarial review (F2/F3/F4)

- Reviewer: `review-g0-wave3` (independent; not an author of this candidate)
- Worktree: `.g0-wave3-worktrees/review`, branch `review/g0-wave3-independent`
- HEAD reviewed: `02b1c705c3a119fc60d7cc60d65f4698ce835ace`
- BASE diff target: `5439bfcc0624d3cb0ceba81bd54e923f0fe95075` (origin/main checkpoint)
- Interpreter: `.venv-gate0/bin/python` (3.11.9, pytest 8.3.3), `PYTHONPATH=src`
- Scope honoured: read-only on `src/`, `tests/`, `scripts/`, `schemas/`. Only this memo and
  `command-evidence.log` were written; all probe scratch work lived under `/tmp/g0w3-review-probes`.
- No push/merge/reset/rebase/clean was performed. No Gate-0 PASS is claimed.

## Verdict: ACCEPT_WITH_FINDINGS (0 blocking)

The candidate does what it claims: F2 is now a real, cross-artifact, non-tautological
window foreign key against the canonical `window_sample_manifest.jsonl` owner (plus a
representation→`source_manifest` revision FK); F3 enforces one ranked row per declared
arm only when ranked rows exist, with the pre-ranking state exempt; F4 dispatch now fails
closed, has an independent manifest-envelope DAG algorithm, and leaves the
`--schema-payloads` JSON-Schema-only layer untouched and behaviourally distinct.

No frozen constant/threshold/schema/registry/config/Gate-3 surface changed.
Findings are LOW/INFO only (one factually wrong determination-doc claim, and residual
pre-existing gaps that the lanes honestly recorded instead of inventing contract rules).

## Candidate composition (verified, not trusted)

`git log --oneline 5439bfcc0..HEAD` = 8 commits (F4: `f6a0ffc7c` test RED, `7067205e2` fix,
`bed49c1a1` docs; F2/F3: `f2c852f3e` test RED, `aac8143b0` fix F2, `1811e5c18` fix F3,
`02b1c705c` docs). `git diff --name-only 5439bfcc0..HEAD` = exactly 19 paths: 13 lane
docs/logs + `scripts/verify-gate0.py` + `src/gate0/contracts/validator.py` + 3 test files
+ 1 fixture. No `schemas/`, `config/`, registry, metric/query, threshold, or Gate-3 path.
Authors: F2/F3 commits `Disposable Test <86323645+Centaurioun@users.noreply.github.com>`,
F4 commits `impl-f4 <impl-f4@gate0.local>`; all inside the two lane scopes.

## Independent RED reproduction on BASE (test efficacy proven, not just trusted)

Staged BASE code into `/tmp` (`git show 5439bfcc0:...`) and ran the false-green probes
against it directly:

- `BASE bare --manifest-closure` → rc 0, stdout empty, stderr empty.
- `BASE --manifest-closure --candidate-root <semantic fixture copy>` → rc 0, no output.
- BASE `validate_artifact_set` (BASE validator loaded via `importlib`) accepted all five:
  ranked row unknown `window_id`; judgment unknown `window_id`; representation unknown
  `revision_id`; metadata-arm-only ranked rows; embedding-arm-only ranked rows.

Raw transcript in `command-evidence.log`. This proves the new tests would fail on
pre-fix code; historical chronological RED remains NOT_OBSERVED (I did not rerun the
lane commits in order — only the BASE behaviour).

## F2 — window FK: canonical and non-tautological

Implementation: `src/gate0/contracts/validator.py:311-322` builds `sampling_windows` from
every `sample_target` row in `window_sample_manifest.jsonl` (any coverage/pts status);
`:363` requires every representation `revision_id` in the `source_manifest` inventory;
`:388` requires every ranked `window_id` in `sampling_windows`; `:419` requires every
judgment `window_id` in `sampling_windows`.

Evidence (all probes independently constructed from a copy of
`tests/gate0/fixtures/semantic-closure`, never edited in place; script
`/tmp/g0w3-review-probes/probe_head.py`):

| Probe | Result |
|---|---|
| ranked metadata row `window_id=window_nonexistent` | rejected: `ranked candidate window_id does not resolve to window_sample_manifest` |
| window_judgment `window_id=window_nonexistent` | rejected: `window judgment window_id does not resolve to window_sample_manifest` |
| representation `revision_id=rev_unknown` | rejected: `representation revision_id does not resolve to source_manifest` |
| referenced window removed from sampling evidence (another window added) | rejected (same window message) |
| embedding row moved to FAILED/OMITTED-only window with FAILED representation status row | **accepted** (valid sampling state preserved) |
| metadata row `score_status=NON_FINITE`, no `representation_id` | **accepted** |
| window resolvable only via a `run_manifest.json` `windows` projection | rejected (proves the FK is not satisfied by the projection) |

The join is cross-artifact (row → different artifact's owner records), not a re-check of
the row's own fields, and the positive fixture carries only `window_1` in
`window_sample_manifest.jsonl`, so a test run cannot pass by looking at
`run_manifest.windows` (that key is absent from the fixture).

Residual (LOW, out of stated scope): a representation record that is **not** referenced by
any embedding ranked row is not checked against `sampling_windows`; adding an orphan
representation with `window_id=window_nonexistent` is accepted (probe:
`/tmp/g0w3-review-probes/probe_rep_window.py`, returns True). Ranked-referenced
representations are transitively constrained by `representation window mismatch` + the
ranked window FK, and the real synthetic run references all 8/8 representations. The D8
F2 required action names ranked/judgment `window_id`s; this is a narrow completeness gap,
not a false green for downstream ranking evidence.

## F3 — ranked per-arm presence: contract-justified; `window_judgments` gap acceptable

Implementation: `validator.py:403-411` — when `ranked_candidates.jsonl` has rows, every
declared arm id must appear in at least one ranked row; status/failed/zero-vector rows
count because they carry `arm_id`; empty ranked (+ judgments) remains exempt.

Authority: `docs/agent-runs/2026-10-25-g0-schema-closure/D8-independent-review.md:39`
(F3 required action: "Require >=1 ranked row per declared arm kind (or arm id) when rows
exist; add a negative test"), `:25` D8-1, and ADR D03 (`FROZEN_NOW`: exactly one semantic
embedding arm + one metadata baseline). The rule does not hardcode arm ids (it derives
from the closed registry) and does not fabricate rows.

Evidence: metadata-only ranked → rejected `missing: offline-development-arm`;
embedding-only ranked → rejected `missing: metadata-floor`; duplicate arm declaration →
rejected `duplicate arm id`; undeclared arm on a ranked row → rejected `unknown arm id`;
empty ranked (with or without judgments) → accepted; FAILED status row counted as presence
for its arm → accepted.

`window_judgments` is intentionally not per-kind checked. D8 F3 names only ranked rows;
spec §9.2 requires `arm_id`/`window_id` per judgment row but no minimum cardinality. A
candidate with valid two-arm ranked rows and judgments covering only one arm is accepted
(probe `GAP judgments only cover one declared arm`). Adding that rule would be a new
minimum-cardinality rule on the frozen contract, so deferring it as
`DR-F3-judgments` is contract-justified. It remains a real (LOW) residual
evidence-integrity gap for a later contract decision — not a defect of this candidate.

## F4 — verifier dispatch: fails closed; layer separation preserved

Implementation: `scripts/verify-gate0.py:157-255` new `validate_manifest_closure`
(13 envelopes exactly one per owner with `source_manifest`/`discovery_authorization`/
`policy_decision` aliases, unique ids, 64-hex digests, `producer_attempt_id` resolvable in
`run_manifest.attempts`, typed `{artifact_id,payload_digest,artifact_type}` refs resolving
by id+type+digest, no self-reference, DFS cycle detection). `:269` adds
`semantic_requested` incl. `manifest_closure`, so the static/semantic dispatch no longer
swallows it; `:339-341` requires `--candidate-root`.

Positive (real deterministic synthetic run built independently: `python -m gate0.cli`
prepare→inventory→split→label→preflight→extract→embed→rank→evaluate→report, `report`
rc 20 = expected refusal, 13 artifacts):

- `--manifest-closure --candidate-root` → rc 0 `manifest_closure=PASS`
- `--foreign-keys --candidate-root` → rc 0 `foreign_keys=PASS`
- `--schema-payloads --candidate-root` → rc 0, 13 per-artifact `PASS` lines + `schema_payloads=PASS`
- combined `--foreign-keys --manifest-closure --schema-payloads --artifact-count 13` →
  rc 0 with `artifact_count=13`, `foreign_keys=PASS`, `manifest_closure=PASS`, 13 PASS
  lines, `schema_payloads=PASS`

Negative (all rc 30, `T01_INVALID:` on stderr, no PASS line):

- bare `--manifest-closure` (no root): `--candidate-root is required for manifest closure validation`
- tampered single envelope `payload_digest`: `unresolved or wrong-digest artifact reference in run_manifest.json`
- unresolvable `producer_attempt_id`: `unresolved artifact producer attempt for metrics.json`
- self-reference: `self-referential artifact envelope for metrics.json`
- dependency cycle (source_manifest→metrics): `artifact envelope dependency cycle at source_manifest.json`
- payload-digest format, unknown envelope owner, duplicate envelope id, ref with extra key:
  rejected with specific messages
- missing artifact file / extra file in root: `candidate root must contain exactly 13 result files`
- 12 envelopes: `manifest closure requires one artifact envelope per owner (13)`
- `--manifest-closure --synthetic-only` (no root): static `synthetic_only=PASS` then rc 30
  `T01_INVALID` — no silent rc 0
- `--artifact-count 12`: rc 30 `artifact count must be exactly 13`

Layer separation: a schema-valid candidate whose `ranked_candidates.jsonl` envelope ref
digest is corrupted yields `--schema-payloads` rc 0 (`schema_payloads=PASS`, no
`foreign_keys=`/`manifest_closure=` lines) while `--foreign-keys` and `--manifest-closure`
fail; a JSON-Schema-invalid metrics payload yields `schema_payloads=FAIL:metrics.json`.
This matches `tests/gate0/integration/test_verifier_dispatch.py:253`
(`test_schema_payloads_does_not_claim_semantic_closure`). The `--schema-payloads` code
path is unchanged by the diff (only the branch predicate changed), and BASE showed
identical schema-payload behaviour.

Residual (LOW, pre-existing, not introduced by this candidate): neither closure layer
recomputes artifact bytes from the declared `payload_digest`. Changing `metrics.json`
bytes while leaving `run_manifest.json` untouched yields rc 0 for both
`--manifest-closure` and `--foreign-keys`. The new function's docstring correctly scopes
itself to typed digest *references between owners*, and F4's mandate was dispatch, so
this is not a regression; verifying payload bytes would be a separate authority decision.

## Documentation accuracy check (lane memos)

- `lane-f2f3/determination.md:49-52` claims: "Producer `src/gate0/temporal.py` emits
  `coverage_status: "SUCCEEDED"`, which is not in the frozen schema enum. Pre-existing
  producer/schema mismatch". **This is factually wrong.** `src/gate0/temporal.py:65`
  defines `_WIRE_COVERAGE_STATUS = {"SUCCEEDED": "SELECTED"}` and `SampleTarget.to_dict()`
  (`:94-95`) maps the in-process token to the schema token before writing
  `window_sample_manifest.jsonl`; the mapping and the explanatory comment already exist
  at BASE `5439bfcc0` (verified with `git show`). There is no producer/schema mismatch
  for `coverage_status`. Severity LOW (doc-only, code unaffected) but worth correcting:
  the claim could drive a needless contract/schema decision.
- `lane-f4/reproduction.md` is accurate, including that the semantic-closure fixture has
  hand-made non-schema payloads and that schema-payload positives use a real synthetic run.
- F2/F3/F4 lane logs (red/green/full-suite) are internally consistent with my own reruns.

## Note on the task brief's `--schema-payloads` oracle

The brief's expected positive "13 per-artifact PASS lines + `schema_payloads=PASS` on
`tests/gate0/fixtures/semantic-closure`" is not achievable: that fixture is deliberately
hand-made/non-schema-valid. Observed: `--schema-payloads --candidate-root <fixture copy>`
→ rc 30, 12 of 13 FAIL, final `schema_payloads=FAIL:source_manifest.json`; only
`ranked_candidates.jsonl` and `gate_decision.md` pass. The correct positive oracle is a
real deterministic synthetic run, where 13/13 PASS as shown above. This is an error in
the brief, not in the candidate; the F4 lane documented the same thing.

## Test quality / silent-pass analysis

- `tests/gate0/integration/test_verifier_window_arm_integrity.py` (11 tests): non-tautological
  negative tests for unknown ranked/judgment window, unknown revision, FAILED-only window
  pass, two-arm pass, CLI rc 30, F3 one-arm fails, duplicate/undeclared arms preserved,
  empty exemption, non-FINITE presence.
- `tests/gate0/integration/test_verifier_dispatch.py` (16 tests): drives a real synthetic
  pipeline (temp run dir), asserts explicit output and rc 30 with message fragments for
  each defect class; includes layer-boundary independence tests.
- Could any test silently pass if the defect returned? Not as a suite. The only soft spot
  is `tests/gate0/integration/test_verifier_semantic_closure.py:22`
  (`test_complete_candidate_is_semantically_closed`): it passes `--manifest-closure` in a
  combined invocation but asserts only `foreign_keys=PASS`. On its own that test would not
  catch `--manifest-closure` regressing to a no-op; the dedicated dispatch tests do
  (`test_bare_manifest_closure_runs_validation_and_reports_pass`,
  `test_manifest_closure_without_candidate_root_fails_closed`, tamper/cycle tests), so the
  suite as integrated is not silently-passing. Recommend (optional) adding the
  `manifest_closure=PASS` assertion there.
- Fixture edit (`ranked_candidates.jsonl` gains `candidate_metadata_1`) is deliberate and
  does not hide the old false green: it makes the shared "complete candidate" genuinely
  two-arm, old row semantics are preserved (index 0 still the embedding row), and the new
  tests explicitly delete arm rows to prove rejection. `test_schemas.py` adjustment
  (append kept embedding row) preserves the intent of the metadata-without-representation
  test. No fixture edit hides a false green.

## Frozen-surface / provenance check

- Thresholds 20/24, 5/24, 3/6, 13 metric identities, four query families, 24 positive /
  8 absent protocol, source-native PTS/rational timebase and metadata-floor vs embedding
  identities are unaffected: no changed path can influence them (`config/`, `schemas/`,
  `src/gate0/{execution,temporal,ranking,arms,metrics}`, Gate-3 docs and shared frozen
  contracts are untouched; numeric literal changes in the diff are only the new closure
  constants 13/64/ID regex).
- No Gate-3 edits; no secret material added; no generated media/artifacts added.

## Test counts observed (this worktree, HEAD)

- Focused (6 files):
  `tests/gate0/integration/test_verifier_window_arm_integrity.py` (11) +
  `tests/gate0/integration/test_verifier_dispatch.py` (16) +
  `tests/gate0/integration/test_verifier_semantic_closure.py` (7) +
  `tests/gate0/integration/test_verifier.py` (2) +
  `tests/gate0/integration/test_verifier_payload_schema.py` (11) +
  `tests/gate0/unit/test_schemas.py` (41) = **88 passed, exit 0** (two runs: 3.86s / 4.02s).
- Full suite `tests/gate0 -q -p no:cacheprovider` = **806 passed, exit 0** (two runs: 209.80s / 185.40s).
- Lane logs recorded 52/790 (F2/F3 lane HEAD) and 16+20/795 (F4 lane HEAD); the current
  cherry-picked HEAD has the larger combined suite (806) and passes.

## NOT_OBSERVED

- Historical chronological RED (lane commits rerun in order) — not rerun; BASE behaviour
  and test efficacy were proven directly instead.
- Generated-MP4 ten-stage pipeline, schema-payloads on the real generated-MP4 run, real
  models/providers/network/archive execution (Lead-owned; out of this review's scope).
- No Gate-0 PASS claim is made or implied; the synthetic run's `report` still returns rc 20.
