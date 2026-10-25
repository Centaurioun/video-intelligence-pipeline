# Goal VIP-G0-D2-INTAKE-VALIDATOR-AND-LOADER-CONFORMANCE — lead ledger

Base: `48d33345b15dc33712ca4fc7201745d9ec38ef5c` (pinned main).
Branch: `goal/d2-intake-validator-20261025`.
Worktree: `.worktrees/goal-d2-intake-20261025`.

## Scope actually executed

| Packet | Status | Paths |
| --- | --- | --- |
| PKT-D2-1 D-2 intake validator | delivered | `src/gate0/d2_intake.py`, `scripts/verify_gate0_d2_inputs.py`, `tests/gate0/unit/test_verify_gate0_d2_inputs.py` |
| PKT-D2-3 loader conformance tests | delivered | `tests/gate0/unit/test_editor_and_gold_loader_conformance_d1.py` |
| Narrow loader fix (failing test first) | delivered | `src/gate0/labels.py` `_assertion_coordinate` + assertion grouping |
| PKT-D2-2 / PKT-D2-4 / PKT-D2-5 | not attempted | outside exclusive write scope (execution.py / evaluation.py / frozen schemas) |

Not modified: `src/gate0/execution.py`, `src/gate0/evaluation.py`, `schemas/`, `config/`,
`docs/`, canonical WBS, Owner authorization documents. D-3 remains `NOT_AUTHORIZED`.

## Design decisions

1. **DTO, not a parallel Owner-input schema.** The D-2 package is a validator *input
   envelope* (`gate0.d2-intake-package.v1`): package id, fixture marker, attestation,
   and per-field rows (`declared_status`, evidence artifact + digest, notes). It does
   not redefine Owner facts, does not replace the merged checklist (which remains the
   authority index), and is not consumed by the Gate-0 run CLI or any stage.
2. **Reuse, not reinvention.** Editor-query evidence is validated with the existing
   `execution.load_editor_queries` + `labels.build_queries` +
   `execution._authorized_query_cardinality`. Digests use
   `canonical_json.canonical_bytes`; ids use `identity.validate_opaque_id`;
   refusals raise `AuthorizedLocalError`-style fail-closed errors.
3. **`inspect_freeze_readiness` rejected** for this packet: it audits frozen-config
   digest binding, not D-2 Owner declarations; using it would imply config-freeze
   authority the D-2 package does not carry. Recorded as a deliberate decision.
4. **No authenticity from text.** Every report carries
   `authenticity = DECLARED_NOT_AUTHENTICATED` and `owner_approval_claimed = false`.
   A synthetic package can reach `validator_check = VALID` but never `VERIFIED`
   (`SYNTHETIC_EVIDENCE_CANNOT_VERIFY`). A self-marked `OWNER_SIGNED` package still
   reports `DECLARED_NOT_AUTHENTICATED`; attestation remains external.
5. **Precedence is structural, not declarative.** RULING rows are `BLOCKED` before
   any evidence is examined; OBSERVATION rows are `NOT_OBSERVED`. A `COMPLETE`
   declaration cannot override either (test 13/D2_REASON_RULING).
6. **Exit codes.** 0 = all VERIFIED (structurally unreachable under the current
   contract: 21 BLOCKED + 2 NOT_OBSERVED); 1 = incomplete with per-id state and
   missing evidence; 2 = refused (duplicate/unknown/missing id, placeholder digest,
   media or escaping path, authorization claim, schema mismatch, unreadable package).
7. **No filesystem probing of declared media.** Evidence references are
   package-relative names validated for media suffixes and path escapes; artifact
   digests are computed over the referenced JSON inside the package directory only.
   A unit test monkeypatches `os.stat/lstat/open/listdir/scandir` + `io.open` to prove
   declared corpus/media paths are never resolved.
8. **labels.py fix was trigger-limited.** The only production change was forced by a
   proven failing invariant test: `build_gold_events` grouped assertions on
   `tuple(raw coordinate)`, which for the canonical `{numerator, denominator}` mapping
   yields the dict *keys*, conflating distinct intervals (false two-reviewer
   acceptance) and falsely rejecting valid 4-row packages. The fix reduces declared
   coordinates with the existing exact-rational helper. Not fixed (documented as
   findings, no frozen invariant proven): absent-on-DEVELOPMENT accepted by loaders,
   duplicate editor query text, loader-level gold identity representation variants,
   absence of interval/uncertainty coherence, gold authenticity/editor-authorship
   surfaces.

## Independent review rounds

- **Round 1 (adversarial, separate lane, read-only code, scratch-only packages):**
  verdict `FIX_REQUIRED` — F1 blocker (D-3 claims/absolute media roots in free-text
  `notes` and inside referenced JSON artifacts were not refused), F2 major (symlink
  artifact escape followed and read), F3/F4/F5/F6/F7 minor, F8/F9 nits. Confirmed
  clean: 30/30 field fidelity, synthetic cap, BLOCKED precedence, determinism,
  scope, and the minimality of the `labels.py` fix.
- **Fixes (tests first, chronological RED recorded):** `_scan_text_claims` /
  `_scan_document_claims` refuse D-3 tokens, claim verbs, absolute roots and media
  suffixes in manifest members, notes and referenced artifact values; artifacts are
  resolved strict with `is_relative_to(package)` + `is_file` (symlink escape ->
  `D2_PACKAGE_PATH_ESCAPE`); directory/invalid/duplicate-member artifacts ->
  `D2_ARTIFACT_INVALID`; `load_d2_package` prefetches referenced artifacts so those
  refusals are package-level exit 2 while a genuinely missing artifact stays a
  per-row PENDING condition; `ABSENT` + evidence -> PENDING
  `DECLARED_ABSENT_BUT_EVIDENCE_PRESENT`; `labels.interval_id` now derives from
  reduced coordinates. F5 docstring relabelled; F8 claim scoped to state values;
  F9 accepted without change.
- **Round 2 (same lane, re-review of e614783):** verdict `FIX_REQUIRED` with
  narrow residuals N1-N6. Fixed tests-first (`review-round2-red.log` ->
  `review-round2-green.log`, 111 + 197 passed): grant-claim scanning now applies to
  free-text values and requires an authorization *verb plus target* (N1/N6);
  absolute/media paths are refused as mapping keys (N2); glued absolute paths
  (`root=/Users/x`) are detected (N3); duplicate artifact members are detected
  recursively (N4); N5 closed by the completed full regression.
- **Round 3 (re-review of 78b0805):** verdict `ACCEPT_WITH_FIXES`; N7 (D-3 token as
  mapping key) and N8 (over-refusal of benign "approved the execution ..." prose)
  fixed tests-first (`review-round3-red.log` -> `review-round3-green.log`,
  113 + 197 passed), claim targets narrowed to authorization objects (D-3,
  "execution/processing/discovery authorization", corpus access, authorized root).
  N9 accepted as documented residual heuristic limits: a sufficiently paraphrased
  claim (synonym verb, >~60-character gap, spaced D-3 token) may not be refused by
  text heuristics; this cannot grant anything because no state value is ever
  AUTHORIZED/GRANTED/FROZEN/PASS and no declared media/root is resolved or read.
- **Round 4 (final verification of 62e094e):** verdict `ACCEPT` — N7/N8/N9/N5 PASS,
  no new safety-relevant finding, no state/authority change. Reviewer caveat: bare
  "owner approved execution" (no authorization noun) remains accepted and belongs to
  the documented N9 heuristic residual. Cleared to push and open the PR.
- **N5 evidence:** full Gate-0 regression on the fixed tree =
  `1199 passed in 206.53s`, exit 0, recorded in
  `evidence/gate0-full-regression-after-review-fixes.log`.
- **Isolation-guard note:** the package-only test guard allows ancestor directories
  because `Path.resolve` legitimately stats them; it remains lexical (`abspath`) and
  symlink escape is covered by its own module-level test.

## Evidence

- `.orchestration/goal-d2-intake-20261025/evidence/lead-red.log` — ImportError
  (`gate0.d2_intake` absent), the chronological RED.
- `.../lead-green.log` — 52 passed.
- `.../labels-fix-red.log` — 2 failed before the labels fix.
- `.../labels-fix-green.log` — 94 passed (both new suites) / 197 passed (affected
  existing gold+label+reviewer suites).
- `.../build_synthetic_evidence.py` — reproduces the three CLI reports below.
- `.../synthetic-complete-report.{json,md}` — synthetic complete package: exit 1,
  VERIFIED 0 / PENDING 7 / BLOCKED 21 / NOT_OBSERVED 2, `SYNTHETIC_FIXTURE`.
- `.../synthetic-declared-report.json` — same declarations marked OWNER_SIGNED:
  VERIFIED 7 / PENDING 0 / BLOCKED 21 / NOT_OBSERVED 2, still
  `DECLARED_NOT_AUTHENTICATED`, exit 1.
- `.../empty-baseline-report.json` — checklist Part B baseline reproduced exactly.
- `.../synthetic-complete-thirty-field-table.md` — the 30-row deliverable table.
- `.../lanes/B-conformance.md` — PKT-D2-3 lane verdicts.
- `.../lanes/L-review.md` — independent adversarial review memo (round 1 findings and
  round 2 re-review).
- `.../review-fix-red.log` — 9 failed / 6 passed: the RED for the review fixes.
- `.../review-fix-green.log` — 106 passed (both new suites) / 197 passed (affected
  suites) after the review fixes.
- `.../gate0-full-regression-after-review-fixes.log` — full `tests/gate0/` rerun on
  the fixed tree: 1199 passed in 206.53s, exit 0.
- `.../review-round2-{red,green}.log`, `.../review-round3-{red,green}.log` — RED/
  GREEN for the round-2 (N1-N4, N6) and round-3 (N7, N8) review fixes.

## Claim discipline

These results are synthetic-input behaviour of the validator. They are **not** Owner
input, **not** Owner approval, **not** D-2 completeness in reality, and **not** a D-3
authorization. No real corpus, media, model, protected archive, network, or provider
call was touched.

## Integrator evidence-vocabulary review (post-PR, same branch)

The integration review independently identified an **assertion-level evidence vocabulary collision** in the original D-2 report output: the noncanonical values `SYNTHETIC_FIXTURE` and `DECLARED_NOT_AUTHENTICATED` were emitted under `evidence_class`. Neither is an admissible project evidence class (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`). This is a D-2 *input attestation* state and never assertion evidence.

The integrator added an explicit RED test commit `1cb7371e3f80c4df0d84075d44019ee6f87cd77d`, then corrected the not-yet-merged module/report key to `attestation_state`, updated test assertions and regenerated-equivalent synthetic report examples without changing underlying row values, statuses, artifact identities, media safeguards or original historical RED/GREEN logs. `authenticity` remains `DECLARED_NOT_AUTHENTICATED`; genuine approval is never asserted. CI on the post-repair head is required before integration; old green runs do not certify this correction.
