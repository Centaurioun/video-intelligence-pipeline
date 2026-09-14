# Lane W3-fr05-ingress

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `W3-fr05-ingress` |
| Kind | GREEN (FR-05) |
| FR | FR-05 — ingress constrained fields and observation-group idempotency |
| Base SHA (packet) | `f9580b4be0e05e95ba0b4d5c4a8a5d7ac2e0ad9b` — **not an object in this repository** (`git cat-file -t` → `could not get object info`); treat as a packet typo |
| Base SHA (actual worktree HEAD) | `f9580b429ff43fe9e44f969ca086062a9e3cd810` (`f9580b4 fix(root-checks): stop placeholder self-match on token lists`) — **used as the base** |
| Branch | `green/W3-fr05-ingress` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/W3-fr05-ingress` |
| Head SHA after this lane's commit | Reported in the lane handoff message (a file cannot contain the SHA of the commit that adds it) |
| Shared static-check base | `f6b4df2638273bcf10140551573fd90b5110b0b9` |
| Verdict | `GREEN` — FR-05 RED module 35 failures → 0; new R-09.d.3 RED 7 failures → 0; no regression |

## 2. Scope and question answered

Implement the minimal `src/gate3/ingress.py` behavior required by the integrated FR-05 RED module
`tests/gate3/test_fr05_ingress_constrained.py` and by root rulings R-04.d / R-09.d: a deterministic
type guard for `invocation_ref`; a total `observation_group_key`; a keyword-only
`stage_idempotency_key` (the run-manifest logical `idempotency_key`, never `producer_attempt_id`,
never persisted into the A.1 record) threaded from the single call site; a deterministic
disposition for a non-mapping `raw`; rejection of a malformed caller-supplied top-level
`invocation_provenance`; and the bounded R-09.d.3 sub-task admitting the A.1-optional
`invocation_provenance.rank`/`.score` and carrying them into the emitted record. Author one new,
file-disjoint RED module for the sub-task and observe it failing first. Not done: no schema edit
(`schemas/gate3/**` is W1/FR-10), no pre-existing test edited, no network, no subagents, no
Candidate-B namespace, no `scripts/**` change (R-04.d records `scripts/run-gate3-suite.sh:34`'s
hard-coded identity as FR-08/W6's).

## 3. Authority read

All as present in this worktree at base SHA `f9580b429ff43fe9e44f969ca086062a9e3cd810`:

| Authority | Sections read |
| --- | --- |
| `docs/agent-runs/.../CHILD_LANE_CONTRACT.md` | whole file (§2 rules, §5 GREEN, §6 memo format) |
| `docs/agent-runs/.../root/GREEN_PACKETS.md` | `## W3 — FR-05 ingress` (the lane packet), `## Root-reserved integration work` |
| `docs/agent-runs/.../root/R-04-verification-mechanics-and-cycle-breaks.md` | `R-04.d` (lines 107-123); `R-04.e` for interface-ownership context |
| `docs/agent-runs/.../root/R-09-dispositions-r05-r11-r12-r14.md` | `R-09.d` (lines 85-116), `R-09.e` |
| `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` | whole file; §3, FR-05 (§4), §5 matrix line 154, §6, §8 |
| `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` | Appendix A.1 (`:7781-7843`), frozen A ingress reference implementation (`:2318-2491`) |
| `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` | §6 (`:360-399`) |
| `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md`, root `AGENTS.md` | whole files |
| `tests/gate3/test_fr05_ingress_constrained.py` | whole file (the specification) |
| `docs/agent-runs/.../lanes/R05-fr05-ingress-constrained.md` | whole file (measured failure detail) |
| `docs/agent-runs/.../lanes/L03-ingress-hardening.md` | grepped FR-05 / M-8 / ingress hardening |
| `schemas/gate3/ingress_candidate.json` | `invocation_provenance` (W1-integrated), `required`, `additionalProperties` |
| `schemas/gate3/run_manifest.json` | `required`, `attempt_id`, `idempotency_key` |
| `docs/architecture/CANONICAL_CONTRACTS.md` | `:153-154` |
| `tests/gate3/test_ingress.py`, `tests/gate3/test_schemas.py`, `tests/gate3/test_fr10_appendix_a_conformance.py` | read-only controls that must not regress |

Verbatim binding acceptance, `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:78-82`:

> ### FR-05 — Ingress constrained fields and observation-group idempotency
> **Required result:** preserve A's canonical ingress model; include Stage-attempt idempotency identity in observation grouping; malformed scalar/container forms reject deterministically without exceptions.
> **Acceptance:** original M-8 attacks, bool endpoints, and list/dict enum-shaped inputs produce deterministic dispositions and never `TypeError`.

Verbatim interface ruling, `R-09.d:87-90`:

> 1. **Interface names: CONFIRMED** exactly as R05 encoded them, matching R-04.d:
>    `observation_group_key(producer_kind, invocation_ref, config_digest, input_digests, *, stage_idempotency_key=None) -> str`
>    and `validate_candidate(raw, *, stage_idempotency_key=None) -> dict`. The identity is **not**
>    persisted into the A.1 record.

Verbatim R-09.d.3 sub-task, `R-09.d:105-112`:

> **Required W3 behaviour:** `_valid_provenance` requires the four mandatory members
> (`method_kind`, `tool`, `derivation`, `config_digest`) and **admits** the optional `rank`/`score`;
> `_recorded_provenance` carries `rank`/`score` through so the A.1 record can express the demotion.
> **TDD requirement:** W3 first authors a **new, file-disjoint** RED module
> `tests/gate3/test_fr05_invocation_provenance.py`, observes it failing for the exact reason above,
> records the observed failure, and only then implements.

Verbatim identity rule, `R-04.d:113-118` and `CANONICAL_CONTRACTS.md:153-154`:

> the identity is passed as a **keyword-only parameter** to `observation_group_key(...)` … It is **not** persisted into the A.1 record. The canonical logical identity is `attempt.idempotency_key` (`schemas/gate3/run_manifest.json:23`) — **not** `producer_attempt_id`, because genuine retries of one logical Stage attempt must collapse to a single observation group.
> The logical idempotency key is separate from the attempt ID and content digests.

A.1 optional members, `2026-09-13-gate3-editing-qc-implementation.md:7830-7831`:
`"rank":{"type":["integer","null"]}, "score":{"type":["number","null"]}` inside an
`additionalProperties:false` object whose `required` is the four mandatory members.

## 4. Observed facts

All commands run from the worktree root. Python 3.14.7 (darwin/arm64). Probes live in `/tmp`.

**F1 — pre-fix FR-05 RED.**
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest tests.gate3.test_fr05_ingress_constrained`:
`Ran 17 tests in 0.007s` → `FAILED (failures=35)`; the 8 RED methods fail, the 9 guards pass.
Failure text is the R05 memo's §6.1 table (re-observed, not copied): e.g.
`TypeError: sequence item 1: expected str instance, list found` at `src/gate3/ingress.py:93` → `:25`;
`validate_candidate raised TypeError: validate_candidate() got an unexpected keyword argument 'stage_idempotency_key'`;
`AssertionError: 'ADMITTED' != 'REJECTED'` for `invocation_provenance={}`/`[]`/partial/bogus.

**F2 — pre-fix full suite.** `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`
(before the authoritative runner had ever run in this worktree): `Ran 332 tests in 1.158s` →
`FAILED (failures=127, errors=2, skipped=1)`; `test_fr05_ingress_constrained` contributes 35.

**F3 — pre-fix static checks.**
`python3 docs/agent-runs/.../root/checks/gate3_static_checks.py --repo . --base f6b4df26… --check scope,blob,properties`
→ `[scope] PASS` (28 integrated paths), `[blob] PASS` (`c0b665d7…`), `[properties] PASS`, `OVERALL: PASS`.

**F4 — new sub-task RED, observed before implementation.** Command:
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest tests.gate3.test_fr05_invocation_provenance -v`
→ `Ran 7 tests in 0.001s` → `FAILED (failures=7)`. Exact observed text:
- r1 (`optional={'rank': None, 'score': None}` and 4 more):
  `AssertionError: False is not true : A.1 (plan:7830-7831) declares invocation_provenance.rank/score as OPTIONAL members of a closed object; _valid_provenance must admit them (optional={'rank': None, 'score': None})`
- r2: `AssertionError: None != 3 : a provider rank must be carried into invocation-scoped provenance`
- r3: `AssertionError: None != 2`
Guards g1–g4 pass at base. The failure terminus is `src/gate3/ingress.py:34` (base line numbering)
`set(p)==set(INVOCATION_PROVENANCE_SHAPE)` and the four-key-only return at base `:28-31`.

**F5 — post-fix FR-05.**
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest tests.gate3.test_fr05_ingress_constrained tests.gate3.test_fr05_invocation_provenance`
→ `Ran 24 tests in 0.001s` → `OK`. Individually: FR-05 constrained `Ran 17 tests … OK`; new module
`Ran 7 tests … OK`.

**F6 — post-fix full suite.** `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`
→ `Ran 339 tests in 1.133s` → `FAILED (failures=92, errors=2)`; **11** failing modules remain, all
other FRs': `test_fr01_source_authority` 5, `test_fr02_presentation_ordinal` 12,
`test_fr03_tail_state` 5, `test_fr04_mapping_authority` 5, `test_fr06_verifier_attestation` 10,
`test_fr07_receipt_claimability` 7, `test_fr09_resource_recovery` 12, `test_fr12_match_comparability`
10 (+2 errors), `test_fr13_no_overlap_invariant` 6, `test_fr14_technical_qc_coverage` 11,
`test_fr15_full_chain` 11. `test_fr05_ingress_constrained` is absent. Net: 127+2 = 129 → 92+2 = 94,
exactly the 35 FR-05 failures fixed, no new failures. (The `skipped=1` in F2 is
`tests/gate3/test_suite_budget.py:8`, which skips only until `docs/gate3/run-manifest.json` exists;
after F7 it runs and passes, so the post-runner suite reports `skipped=0`.)

**F7 — authoritative runner, post-fix.**
`bash scripts/run-gate3-suite.sh` → **exit 1** (expected while other FRs are red).
`modules_executed=54`, `modules_expected=54`, `failures=11` (one per failing module, all
`kind=FAILED`): `test_fr01`, `test_fr02`, `test_fr03`, `test_fr04`, `test_fr06`, `test_fr07`,
`test_fr09`, `test_fr12`, `test_fr13`, `test_fr14`, `test_fr15`. FR-05 modules are not listed.
Per acceptance instructions exit 1 was **not** forced to 0. Pre-fix runner output was not measured
in this lane (`NOT_OBSERVED`); the pre-fix signal is F1/F2.

**F8 — post-fix static checks.**
Same command as F3 with `--check scope,blob,properties` → `[scope] PASS`, `[blob] PASS`
(`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`), `[properties] PASS` (`all 12 schemas declare exactly
the Appendix-A property sets`), `OVERALL: PASS`. No schema was touched, so `properties` cannot have
regressed; the only `scope` note is the lane's own new untracked test file, which is inside
`tests/gate3/` and is committed by this lane.

**F9 — independent in-process probe of the new semantics** (`PYTHONPATH=src python3` heredoc):
retry with the same `stage_idempotency_key` collapses (`True`); two distinct identities differ
(`True`); an explicit identity changes the no-identity baseline (`True`); differing
`producer_attempt_id` alone keeps one key (`True`); a rank/score candidate is `DOWNGRADED` with
`['RANK_OR_SCORE_DEMOTED_TO_INVOCATION_PROVENANCE']`, its `record["invocation_provenance"]` is
`{'method_kind':'model_scored','tool':'t','derivation':'provider_rank','config_digest':'c','rank':2,'score':0.5}`,
and that record validates against the real `schemas/gate3/ingress_candidate.json` with **zero**
errors (`gate3.schema_subset.validate`); non-mapping `raw ∈ {None,'s',5,[1],(),set(),b'x',True}`
are all `REJECTED` with `record is None`.

## 5. Analysis

1. **OBSERVED — `invocation_ref` guard.** `reject_predicate` had no type test, so a container form
   passed the presence loop and reached `"|".join` (`base ingress.py:25`). Added
   `INVOCATION_REF_NOT_STRING` (contains `INVOCATION_REF`, so the RED's substring assertion holds)
   for any non-`None`, non-`str` value. `None`/absent/`""` keep the pre-existing
   `MISSING_INVOCATION_REF` path (guard g9).
2. **OBSERVED — total group key.** `_canonical_component` gives every participant a deterministic
   string (str verbatim; `None`→`""`; bool; bytes hex; numeric `repr`; list/tuple/set/frozenset/
   Mapping recursed with canonical key+value ordering; other objects by type name), and
   `_canonical_digests` makes `input_digests` total (including `None`, a bare string/bytes, and
   non-iterables) and sorts canonical strings so mixed `['a', 1]` cannot raise `'<' not supported`.
3. **OBSERVED — Stage-attempt identity.** `observation_group_key(..., *, stage_idempotency_key=None)`
   includes the identity as a payload component and is called only from `validate_candidate`
   (`base ingress.py:93`, now line 149) with `stage_idempotency_key=stage_idempotency_key`. The
   identity is never written to `record`, so the A.1 `additionalProperties:false` shape is untouched.
   `producer_attempt_id` is and remains a non-participant (guard g6), which is what makes genuine
   retries collapse.
4. **OBSERVED — non-mapping `raw`.** `reject_predicate` now returns `["CANDIDATE_NOT_A_MAPPING"]`
   for anything that is not a `collections.abc.Mapping` before any membership/`.get` access;
   `validate_candidate`'s existing early return then yields `REJECTED`/`record None` identically on
   repeat.
5. **OBSERVED — malformed top-level `invocation_provenance`.** A caller-supplied value is now routed
   through `_valid_provenance` in `reject_predicate`. `{}`, `[]`, a partial object and a bogus
   `method_kind` all reject with `INVOCATION_PROVENANCE_INVALID`; an A.1-conformant object is
   admitted (guard g2 in the new module).
6. **OBSERVED (R-09.d.3) — optional rank/score.** `_valid_provenance` now requires the four
   mandatory members (superset test), rejects unknown extra keys (preserving
   `additionalProperties:false`), keeps the `method_kind` enum and the non-empty-string checks on
   `tool`/`derivation`/`config_digest`, and admits `rank`/`score` with A.1's types
   (`integer|null`, `number|null`; `bool` excluded exactly as `gate3.schema_subset.py:12-13`
   excludes it). `_recorded_provenance` copies a present top-level `raw["rank"]`/`raw["score"]`
   into the normalized provenance, mirroring the frozen A reference at plan lines 2356-2359, so the
   `RANK_OR_SCORE_DEMOTED_TO_INVOCATION_PROVENANCE` downgrade is now expressible in the emitted
   record (F9: A.1 validates with zero errors).
7. **INFER (bounded, stated for the root).** Precedence follows the frozen A reference: only
   **top-level** `rank`/`score` are carried (that is what `_downgrade_predicate` reads). A
   `rank`/`score` nested only inside `method` is still not copied; I did not invent that extension.
   Similarly, when a caller supplies `invocation_provenance` **and** separate top-level
   `rank`/`score`, the supplied object is kept verbatim and the top-level values are not merged in.
   Neither route is exercised by any authority test; both are reported as residual edges rather
   than silently implemented.
8. **OBSERVED — no regression.** The legacy root-reserved controls `tests/gate3/test_ingress.py`
   (6 tests) and `tests/gate3/test_schemas.py` (19 tests, including the representative A.1 runtime
   record) are `OK`; the full-suite failing-module set is exactly the pre-fix set minus FR-05.

## 6. Deliverable detail

**Change made (minimal, single file `src/gate3/ingress.py`, +64/−8):**
`INVOCATION_PROVENANCE_OPTIONAL` constant; `Mapping` import; `_canonical_component` /
`_canonical_digests` helpers; total `observation_group_key` with keyword-only
`stage_idempotency_key`; `_recorded_provenance` rank/score carry-through; rewritten
`_valid_provenance` (mandatory-subset + sanctioned-optional + type checks); `reject_predicate`
non-mapping guard, `INVOCATION_REF_NOT_STRING`, and top-level provenance validation;
`validate_candidate(raw, *, stage_idempotency_key=None)` with the identity threaded at the single
call site.

**New module `tests/gate3/test_fr05_invocation_provenance.py`** (7 methods: 3 RED, 4 guards):
r1 `_valid_provenance` admits A.1-conformant rank/score (incl. `null`); r2 `_recorded_provenance`
carries top-level rank/score; r3 the end-to-end demotion reaches `record["invocation_provenance"]`;
g1 `INVOCATION_PROVENANCE_SHAPE` stays the exact four mandatory members; g2 an A.1-conformant
top-level rank/score provenance stays `ADMITTED` and is carried; g3 non-conformant shapes
(empty/non-dict/missing member/bogus kind/`None` or `""` tool/unknown extra) stay invalid;
g4 A.1-invalid rank/score types (`"1"`, `True`, `1.5`, `[]`, `{}`) stay invalid.

**Before/after evidence:**

| Command | Before | After |
| --- | --- | --- |
| `… -m unittest tests.gate3.test_fr05_ingress_constrained` | `Ran 17 … FAILED (failures=35)` | `Ran 17 … OK` |
| `… -m unittest tests.gate3.test_fr05_invocation_provenance` | `Ran 7 … FAILED (failures=7)` (F4) | `Ran 7 … OK` |
| `… -m unittest discover -s tests/gate3 -p 'test_*.py'` | `Ran 332 … FAILED (failures=127, errors=2, skipped=1)` | `Ran 339 … FAILED (failures=92, errors=2)`; 11 other-FR modules remain |
| `bash scripts/run-gate3-suite.sh` | not measured (`NOT_OBSERVED`) | exit **1**, 54/54 modules, 11 failing modules, FR-05 absent |
| static `--check scope,blob,properties` | `scope PASS / blob PASS / properties PASS` | `scope PASS / blob PASS / properties PASS` |

## 7. Owned paths actually changed

- `src/gate3/ingress.py` (modified)
- `tests/gate3/test_fr05_invocation_provenance.py` (new)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/W3-fr05-ingress.md` (this memo)

All three are inside the assigned writable set. `docs/gate3/**` (the authoritative runner's own
generated output: `run-manifest.json`, `evidence/lease-evidence.json`, `evidence/staging-set.json`)
is present but untracked by design and is **not** committed. No `ROOT_RESERVED_EDIT_REQUEST` is
raised: no pre-existing test needed a change.

## 8. Candidate-B mapping

The M-8 mutation battery remains **TEST_ONLY** (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:154`). The
original six mutations, bool endpoints and Cold list/dict enum shapes are locked as guards g2–g4 of
`tests/gate3/test_fr05_ingress_constrained.py` and are green before and after; I extended nothing
into a second authority path. Candidate B's validator stays **REJECT** (`:155`) — its set-membership
tests raise on unhashable list/dict values, the opposite of FR-05's requirement — so no B validator
code was ported. No `src/gate3_challenger_b/**` or `tests/gate3_challenger_b/**` path was created.

## 9. Risks / NOT_OBSERVED

- **`NOT_OBSERVED` — pre-fix runner and pre-fix static checks were not re-measured at base.** The
  static-check before/after pair was run at the same base `f6b4df26…` with and without the lane
  diff; the runner was only run post-fix.
- **Packet base SHA mismatch.** `f9580b4be0e05e95ba0b4d5c4a8a5d7ac2e0ad9b` (packet) is not an object
  in this repository; the actual worktree HEAD `f9580b429ff43fe9e44f969ca086062a9e3cd810` was used
  per the packet's own "verify … and use the ACTUAL value" instruction. The two share the 7-char
  prefix.
- **Residual provenance edges** (§5.7): method-nested-only rank/score, and top-level rank/score
  combined with a caller-supplied `invocation_provenance`, are not merged/carried. Neither is
  required by R-09.d.3's ruling or exercised by any authority test; flagged for the root rather than
  invented.
- **`_canonical_component` for opaque objects** maps any unlisted type to `"<type name>"`, so two
  distinct `object()` instances share a component. FR-05's acceptance only requires a deterministic
  non-raising digest for malformed participants (r2), which holds; residual uniqueness for opaque
  objects is `NOT_OBSERVED` as a requirement.
- **FR-08 dependency.** `scripts/run-gate3-suite.sh:34` still hard-codes
  `idempotency_key='gate3-synthetic-implementation-suite'`; FR-05 defines the input contract only
  (R-04.d consequence). No downstream consumer of `observation_group_key` exists in `src/`, so the
  grouping change has no observed runtime effect beyond the interface.
- No schema file was read-modified; `schemas/gate3/**` is untouched, so `properties`/`blob` cannot
  have drifted. No network, no provider call, no protected media; pure-Python in-process tests only.

## 10. Handoff

- **Status:** implemented, focused + regression + runner + static evidence recorded, memo committed.
- **Verdict:** `GREEN`. FR-05 RED `35 → 0`; new R-09.d.3 RED `7 → 0`; full suite `127+2 → 92+2`
  (exactly the 35 FR-05 failures removed, 11 other-FR modules still red as expected); runner exit 1
  with FR-05 absent; `scope`/`blob`/`properties` all PASS.
- **Blockers:** none. No `ROOT_RESERVED_EDIT_REQUEST`.
- **Recommended next action:** root re-runs the two focused commands, the full discovery and the
  runner, then integrates `src/gate3/ingress.py` + `tests/gate3/test_fr05_invocation_provenance.py`
  into `experiment/gate3-selected-candidate-v1` and disposition W3.
