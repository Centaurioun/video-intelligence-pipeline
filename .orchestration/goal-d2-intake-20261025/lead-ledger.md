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
- `.../lanes/L-review.md` — independent adversarial review memo.

## Claim discipline

These results are synthetic-input behaviour of the validator. They are **not** Owner
input, **not** Owner approval, **not** D-2 completeness in reality, and **not** a D-3
authorization. No real corpus, media, model, protected archive, network, or provider
call was touched.
