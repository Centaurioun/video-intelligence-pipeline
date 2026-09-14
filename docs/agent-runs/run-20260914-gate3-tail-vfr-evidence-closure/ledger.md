# Run `run-20260914-gate3-tail-vfr-evidence-closure`

Bounded Gate-3 repair generation authorized by a direct human turn to close **B1**, **B2** and the
**8 VERIFIED MATERIAL** findings adjudicated in
`docs/agent-runs/run-20260914-gate3-evidence-integrity-closure/CERTIFICATION_OUTCOME.md`.

**This run does not resume, rewrite or reinterpret the closed evidence-integrity certification.** The
prior failure is treated as historical evidence, including its own false "M4 FIXED / GATE B GREEN"
claim, which is retained verbatim in the predecessor ledger.

## Binding identifiers

| Item | Value |
| --- | --- |
| Starting HEAD | `81a752e5c453d4602b1e0cf9a1a9b62a1e70be84` |
| Starting plan blob | `ef3ccbc08e751fce5281b1873fafe8eec11fbc5b` |
| `CANONICAL_CONTRACTS.md` blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (unchanged) |
| Approved design blob | `0e2a5a2b9669cd362360de7b936a458e214838fe` |
| Historical proposal blob | `351a03d896d1b0171b6c66b3e6713d4791e62de3` |
| `origin/main` | `d7ad5a66dec14524de330384fba981b90d62e069` |
| `G3_PLAN_EXECUTION_SHA` | NOT BOUND |
| `G3_TAIL_VFR_EVIDENCE_CERTIFICATION_SHA` | NOT YET BOUND |
| Gate-3 maturity | `M1_CONTRACTED` |

## Preflight (all verified before any edit)

Controller local HEAD == `origin/controller/gate3/portfolio-v1` at the expected starting SHA. Plan,
canonical-contract, approved-design and historical-proposal blobs all match their expected values.
`G3_PLAN_EXECUTION_SHA` is unbound (every occurrence in `docs/agent-runs/` is a statement that it was
*not* bound). No `src/gate3`, `tests/gate3`, `schemas/gate3` or `docs/gate3` path exists — the plan is
still a document and no Gate-3 implementation has been created. No concurrent Gate-3 writer: the
Gate-3 worktree is this one, and the other registered worktrees belong to Gate-0/1/2 and historical
lanes. All failed historical generations preserved.

## Model-policy status (recorded honestly)

AGENTS.md §21 normally requires VERIFIED EFFECTIVE `gpt-5.6-luna` / `medium`. **This human turn
explicitly overrides §21 for this task's repair-review and certification children only.** The harness
runs children on `deepseek-v4-flash` / `high`; no per-call override exists. This is **not** claimed as
Luna Medium compliance and does **not** amend repository-wide policy. Every BLOCKING or MATERIAL
finding used for the final verdict must be independently re-derived by the main controller from
repository bytes or executable probes; child agreement alone is never sufficient.

## Owner rulings driving the repair

- **B1 — tail authority must come from source bytes.** The forbidden pattern is any caller-owned
  dictionary carrying tail authority, including the previous repair's
  `container_measurement={"duration_ts": ...}`. `refine()` must MEASURE the named container bytes
  itself. A caller-supplied `duration_ts`, `nb_frames`, `binding_eligible`, `end_ticks`,
  `container_source_digest`, `extent_state` or `derivation` must have no authority.
- **B2 — discriminating VFR must be persisted, verified evidence.** The receipt gate must consume a
  persisted report produced by real deterministic measurement of a CFR control and the
  non-uniform fixture, not a caller boolean. The decisive property is real
  (`control -> vfr false`, `fixture -> vfr true`), not `basis == measured_span`.

## Repair matrix and current state

| # | Finding | Status | Where |
| --- | --- | --- | --- |
| M-4 | A.8 method/exactness drift | **CODE APPLIED** | `mapping.py`: `METHOD_TOKENS` narrowed to A.8's method enum; new `EXACTNESS_TOKENS`; new `exactness` field (declared last, so positional construction is unaffected); `exactness` emitted by `to_record()` |
| M-5 | A.6 projection not JSON-serialisable | **CODE APPLIED** | `plan.py`: new `_decision_projection`; `to_record()` emits pinned decisions as A.4 records |
| M-7 | ownership guard non-recursive / fail-open | **CODE APPLIED** | `gate_guard.py`: `scan_gate_sources()` with `rglob`, explicit `GATE3_SOURCE_ROOT_MISSING` / `GATE3_SOURCE_SCAN_EMPTY` problems |
| M-8 | ingress admits A.1-invalid enums | **CODE APPLIED** | `ingress.py`: closed-vocabulary enforcement for `assertion_status`, `refinement_eligibility`, `provider_status`; raw claim still preserved in `original_claim` |
| M-1 | `scripts/verify-gate3.py` declared but unspecified | **OPEN** | Task 30 |
| M-2 | `docs/gate3/implementation-receipt.md` staged but never produced | **OPEN** | Task 37 |
| M-3 | Task 30 claims 8 tests, defines 3 | **OPEN** | Task 30 (recount after B1/B2 changes) |
| M-6 | stream identity unbound | **OPEN** | `container.py` (Task 31) + `verify.py` (Task 30) + `receipt.py` (Task 37) |
| B1 | fabricated stream-tail binding | **OPEN** | Tasks 17 / 30 / 31 / 37 |
| B2 | discriminating-VFR caller boolean | **OPEN** | Task 32 (new persisted report) + Task 37 + Task 36 |

**Patch 1 (M-4, M-5, M-7, M-8)** applied via `/tmp/g3v2/patch1.py`; all nine anchors matched exactly
once and `apply.validate` (fences, tables, JSON, Python AST) passed afterwards. Plan grew to 8,003
lines. These four fixes are code-only so far: their **tests are not yet added**, so they are
**NOT yet closed** — closure requires executable evidence per the standing rule.

## Established design decisions for the remaining work

1. **Task ordering.** Task 17 (refinement) precedes Task 27 (fixturegen) and Task 31 (container), so
   Task 17 cannot exercise the tail path with real bytes. The positive/negative **real-byte tail
   binding tests move to Task 31** (the first task where both `container.py` and `fixturegen` exist).
   Task 17 keeps the ordinary-endpoint cases plus the fail-closed cases that need no container:
   missing container path, unmeasurable path, and the two legacy-kwarg `TypeError` proofs
   (`tail=` and `container_measurement=`), which is exactly the "a caller dictionary changed shape"
   guard the owner ruling demands.
2. **B1 API.** `refine(..., container_path: str | None = None)` replaces
   `container_measurement: dict | None`. `recompute_tail` calls
   `parse_iso_bmff_timing(container_path)` itself, requires the measured digest to equal
   `source_content_digest`, requires the measured stream identity to equal `stream_index`, derives the
   tail from MEASURED facts via `tail_end`, and requires the recomputed end to equal the requested end.
3. **M-6.** `parse_iso_bmff_timing` gains `stream_index` and `stream_count` (count of timing-bearing
   `trak` boxes). The verifier requires `subject.stream_index == measured stream_index`; the receipt
   inherits it through the persisted measurement plus the mandatory verifier checks.
4. **B2.** New Gate-3-local `src/gate3/discriminating.py` in Task 32 producing and verifying a
   persisted discriminating-VFR report; `build_receipt` takes a report **path** and opens it.
   `discriminating_vfr_passed` is removed from the production receipt path.

## Next actions (in order)

1. Add the M-4 / M-5 / M-7 / M-8 tests and update affected test counts.
2. B1: rewrite Task 17 refinement block + tests; Task 31 container stream identity + real-byte tail
   tests; Task 30 verifier re-derivation; Task 37 receipt consumption.
3. B2: Task 32 discriminating module; Task 37 receipt gate + script; Task 36 call sites.
4. M-1 (`scripts/verify-gate3.py` producing block), M-2 (receipt writer emits the Markdown receipt),
   M-3 (recount Task 30).
5. Structural validation, then normal system rehearsal, then the falsification-oriented adversarial
   matrix.
6. Freeze `G3_TAIL_VFR_EVIDENCE_CERTIFICATION_SHA` only if every gate is GREEN; then one three-lane
   read-only certification wave; main-controller adjudication with independent re-derivation.

---

## Progress — patch 2: tests + count resync (M-4, M-5, M-7, M-8 CLOSED)

Patch 2 (`/tmp/g3v2/patch2.py`) added the executable evidence for patch 1 and then **recomputed each
touched task's `OK (N tests)` claim from the actual number of `def test_` methods in that task**, so a
count can no longer drift from the code — the M-3 defect class is now mechanically prevented for these
tasks rather than hand-maintained.

`gate_guard.scan_gate_sources()` gained an injectable `root` so the guard's own tests can exercise a
nested tree and a missing tree without leaving the repository.

Rehearsal: the patched plan was materialized into a fresh disposable tree and the touched modules were
executed (`/tmp/g3v2/verify1.py`):

| Module | Result | Tests |
| --- | --- | --- |
| `test_mapping` | GREEN | 7 |
| `test_ingress` | GREEN | 18 |
| `test_plan` | GREEN | 8 |
| `test_contract_compat` | GREEN | 9 |
| `test_schemas` (A.13) | GREEN | 18 |
| `test_refinement` | GREEN | 18 |

`test_schemas` still passing at 18 is significant: adding `exactness` to the A.8 projection did **not**
break the real runtime→A.8 conformance case, so the M-4 fix is schema-admissible rather than merely
internally consistent.

**Dispositions — these four are now CLOSED by executable evidence** (module fix + real test run, not a
planned edit):

| # | Finding | Disposition | Evidence |
| --- | --- | --- | --- |
| M-4 | A.8 method/exactness drift | **CLOSED** | `test_exactness_tokens_are_not_method_tokens`, `test_exactness_is_emitted_from_its_own_vocabulary`, `test_an_explicit_exactness_outside_its_vocabulary_is_rejected`; A.13 mapping→A.8 still 0 errors |
| M-5 | A.6 projection not JSON-serialisable | **CLOSED** | `test_pinned_decisions_project_to_json_without_live_objects` — `json.dumps` succeeds, no live `EditorialDecision`, round-trip preserved |
| M-7 | ownership guard non-recursive / fail-open | **CLOSED** | `test_a_nested_forbidden_import_is_detected`, `test_a_clean_nested_tree_passes`, `test_a_missing_source_tree_fails_closed_instead_of_passing_vacuously`, `test_the_real_gate3_tree_scans_recursively_and_cleanly` |
| M-8 | ingress admits A.1-invalid enums | **CLOSED** | `test_out_of_vocabulary_canonical_enums_are_rejected_not_admitted`, `test_every_admitted_record_satisfies_the_A1_enum_vocabularies` |

**Remaining OPEN:** M-1, M-2, M-3, M-6, **B1**, **B2**.

Still to be accounted for before freeze: Task 29's `gate_source_files()` contract test still uses the
non-fail-closed accessor for the real tree; the mandatory verifier self-check in Task 30 must be
switched to `scan_gate_sources()` so a missing tree is a mandatory FAIL rather than a vacuous PASS
(part of the M-7 closure at the verifier layer, to be done with B1's verifier rewrite).

---

## Progress — patch 3: **B1 CLOSED**, **M-6 CLOSED**

### B1 — tail authority now comes from the source bytes

`refine(..., container_path=...)` replaces `container_measurement: dict | None`. `recompute_tail`
opens and MEASURES the named container itself via `parse_iso_bmff_timing`, then requires, in order:
the measured digest equals the refinement's declared `source_content_digest`; the measured stream
identity equals the requested `stream_index`; the tail derived by `tail_end` from the MEASURED facts
is binding-eligible; and the DERIVED end equals the requested end. **No parameter remains through
which a caller-authored dictionary could carry tail authority** — neither `tail={...}` nor the
`container_measurement={...}` that merely renamed it.

The verifier no longer exempts a tail subject from endpoint checking. `_re_derive` now derives the
real tail from the measured container facts and requires the subject's `end_ticks` to equal it, and
a new MANDATORY check `source_stream_and_tail_identity` carries source+stream+tail identity
independently of `independent_re_derivation`.

### Independent adversarial verification (main controller, not the plan's own tests)

`/tmp/g3v2/adv_b1.py` reproduces the exact exploit that defeated the previous repair:

| Probe | Observed |
| --- | --- |
| **Former exploit** — forged `container_measurement` dict (real digest, `duration_ts=1000`, requested end 1000) | `TypeError` — **the channel is gone** |
| Fabricated long tail over the REAL bytes (`container_path`, real digest, request 1000; real tail is 100) | **`TAIL_RECOMPUTED_END_DIFFERS`**, no record emitted |
| Wrong source digest | `TAIL_MEASUREMENT_SOURCE_DIGEST_MISMATCH` |
| Bogus `stream_index=99` over a one-stream container | `TAIL_STREAM_INDEX_MISMATCH` |
| **Hand-crafted subject bypassing `refine()` entirely** — genuine PTS start, `end_ticks=1000`, `end_is_stream_tail=True`, real digest, stream 0, fed straight to `run_verification` | **`DISAGREE`**; `derived_tail_end_ticks=100`; `tail_matches_measured_tail=false`; `endpoints_are_pts_members=true` yet **two mandatory checks FAIL** (`independent_re_derivation`, `source_stream_and_tail_identity`) |
| Honest measured tail | `AGREE`, `mandatory_ok=true`, `end_is_stream_tail=true`, binding-eligible |

The fifth row is the decisive one and is exactly what the previous repair could not do: the old
verifier exempted tail subjects from the endpoint check
(`bool(end_is_stream_tail and start in pts) or (start in pts and end in pts)`), so a fabricated end
survived `AGREE`. It now survives neither the refinement nor the verifier — and note that the
forgery's start **is** a legitimate PTS member, which is precisely why PTS membership alone could
never have been sufficient.

### M-6 — stream identity bound

`parse_iso_bmff_timing` now returns `stream_index`, `stream_count` (count of timing-bearing `trak`
boxes) and `stream_identity_derivation`. The refinement requires the measured stream to equal the
requested `stream_index`; the verifier compares the subject's stream against the measured one; the
new mandatory check propagates it; the receipt inherits it through the persisted measurement and the
mandatory-check rule. A bogus index is never silently reinterpreted as stream 0.

### Test placement

Task 17 keeps only the fail-closed cases it can actually run — `container.py` does not exist until
Task 31, so the missing-container case returns **before** any container import. The real-byte
**B1-A…B1-F** matrix lands in Task 31, where both `container.py` and `fixturegen` exist. Counts were
resynced automatically: **Task 17 = 15**, **Task 31 = 16**.

### Rehearsal

Fresh disposable tree, all touched modules GREEN: `test_refinement` 15, `test_container_timing` 16,
`test_verify` 3, `test_contract_compat` 9, `test_schemas` 18, `test_mapping` 7, `test_ingress` 18,
`test_plan` 8.

| # | Finding | Disposition |
| --- | --- | --- |
| **B1** | fabricated stream-tail binding | **CLOSED** — former exploit fails closed at BOTH the refinement and the verifier; a caller dictionary also changed shape *and lost its channel* |
| **M-6** | stream identity unbound | **CLOSED** — measured, required at the producer, compared by the verifier, mandatory in the receipt |

**Remaining OPEN:** B2, M-1, M-2, M-3. The receipt (`build_receipt`) still takes
`discriminating_vfr_passed` and has not yet been given a tail/source/stream consistency check of its
own; Task 30's `scripts/verify-gate3.py` producing block and the Task 30 test count are still
outstanding.

---

## Progress — patch 4/5/6: **B2 CLOSED**, **M-1, M-2, M-3 CLOSED** — ALL 10 FINDINGS CLOSED

### B2 — the discriminating-VFR gate now consumes persisted, MEASURED evidence

New Gate-3-local module `src/gate3/discriminating.py` (Task 32). It MEASURES two real containers and
persists the contrast: a CFR control must classify `vfr "false"` and the non-uniform fixture
`vfr "true"`. `build_receipt` takes `discriminating_report_path` and OPENS and validates it — the
`discriminating_vfr_passed` boolean **no longer exists as a parameter**, so it has no channel at all.

Independent adversarial probe (`/tmp/g3v2/adv_b2.py`, main controller, attacking the RECEIPT):

| Probe | Observed |
| --- | --- |
| A. valid persisted report | `m3_would_be_claimable = true` |
| B. no report file | `NO_DISCRIMINATING_VFR` |
| **C. caller passes `discriminating_vfr_passed=True`** | **`TypeError` — no channel** |
| D. report present but measurement evidence missing | `NO_DISCRIMINATING_VFR` |
| E. control classifies `vfr true` | `NO_DISCRIMINATING_VFR` |
| F. fixture classifies `vfr false` | `NO_DISCRIMINATING_VFR` |
| G. recorded evidence digest disagrees with the bytes | `NO_DISCRIMINATING_VFR` |
| H. report from an unrelated run | `NO_DISCRIMINATING_VFR` |
| H'. checks stripped from the report | `NO_DISCRIMINATING_VFR` |
| measured contrast | `control_vfr="false"`, `fixture_vfr="true"` |
| **`basis == "measured_span"` is true for BOTH** | `true` — proving the gate is NOT that test |

That last row matters: `basis == measured_span` holds for the control **and** the fixture, so it
discriminates nothing. The gate is the real measured contrast, exactly as §4.1 requires.

### M-1 — `scripts/verify-gate3.py` is now produced

Task 30 gained the producing fenced block for the wrapper it declares and stages. Verified in the
rehearsal tree: the file exists (1643 B) and **runs**, exiting non-zero when the mandatory checks do
not hold (`rc=1` against an unmeasurable container) — it is not an "always 0" stub. Reasoning kept in
one place so `independent_of_producer` stays meaningful.

### M-2 — `docs/gate3/implementation-receipt.md` is now produced

The Task 37 script renders it from the OBSERVED receipt and writes the declared durable path.
Verified present (1503 B) with the required sections: Scope and boundary, Observed checks,
Reproducibility, NOT_OBSERVED, and an explicit statement that promotion was not performed.

### M-3 — Task 30's count is real

Two genuine verifier tests were added — a fabricated-tail subject must `DISAGREE` (its start is a
legitimate PTS member while its tail is not), and a subject naming a stream the container lacks must
`DISAGREE`. Task 30 now has **5** tests and the claim says 5; the prose enumeration that promised
unreachable cases is gone. Counts are recomputed from the code, not hand-maintained.

### Two legitimate failures found and fixed properly

Patch 4 exposed two real defects, both fixed at the source rather than by weakening a check: the
Task 32 test read the persisted report **after** `scratch_dir` had been deleted (transient
TemporaryDirectory), and the Task 37 "complete forgery" fixture had to forge the **fourth** mandatory
check to remain a complete forgery.

### Normal system rehearsal — **GREEN**

38/38 modules; M2 path green; authoritative runner rc=0 with `modules_executed=38`,
`failures=[]`, `resource_failure=null`; ceilings 1.723 s / 0.096 MiB / max heavy children 1; receipt
command rc=0 with `m3_would_be_claimable=true`, `m3_blocked_by=null`, `evidence_errors=[]`,
`discriminating_vfr_verified=true`; all declared durable artifacts present including
`docs/gate3/implementation-receipt.md`.

| # | Finding | Disposition |
| --- | --- | --- |
| B1 | fabricated stream-tail binding | **CLOSED** |
| B2 | discriminating-VFR caller boolean | **CLOSED** |
| M-1 | `scripts/verify-gate3.py` orphan | **CLOSED** |
| M-2 | `implementation-receipt.md` orphan | **CLOSED** |
| M-3 | Task 30 test count | **CLOSED** |
| M-4 | A.8 method/exactness drift | **CLOSED** |
| M-5 | A.6 not JSON-serialisable | **CLOSED** |
| M-6 | stream identity unbound | **CLOSED** |
| M-7 | ownership guard fail-open | **CLOSED** |
| M-8 | ingress A.1-invalid enums | **CLOSED** |

**Next:** the §17 falsification-oriented adversarial matrix, structural/deterministic validation, then
freeze `G3_TAIL_VFR_EVIDENCE_CERTIFICATION_SHA` and the single three-lane certification wave.

---

## FREEZE GATE — all conditions GREEN

### §17 falsification matrix — 21/21 cases fail closed

Independent main-controller matrix (`/tmp/g3v2/matrix.py`), each case an ATTEMPT TO BREAK a claim:

| # | Case | Result |
| --- | --- | --- |
| 1 | real measured tail accepted | PASS |
| 2 | **real digest + fabricated duration == requested end** | FAILS (`TAIL_RECOMPUTED_END_DIFFERS`) |
| 3 | same PTS / different bytes | FAILS (digest mismatch) |
| 4 | `stream_index=99` over 1-stream container | FAILS |
| 5 | fabricated measurement dict | no authoritative path (`TypeError`) |
| 6 | real container, requested end != measured tail | FAILS |
| 6.1 | hand-crafted tail subject bypassing `refine()` | `DISAGREE`, 2 mandatory checks FAIL, while `endpoints_are_pts_members=true` |
| 7 | valid persisted measured report | fully claimable |
| 8 | no report file | `NO_DISCRIMINATING_VFR` |
| 9 | caller boolean override | `TypeError` |
| 10 | wrong control classification | `NO_DISCRIMINATING_VFR` |
| 11 | wrong fixture classification | `NO_DISCRIMINATING_VFR` |
| 12 | missing measurement evidence | `NO_DISCRIMINATING_VFR` |
| 13 | unrelated run/attempt | `NO_DISCRIMINATING_VFR` |
| 13.1 | recorded digest disagrees with on-disk bytes | `NO_DISCRIMINATING_VFR` |
| 14 | missing source tree | mandatory failure (not vacuous PASS) |
| 15 | nested forbidden gate import | detected |
| 16 | invalid canonical enums | cannot produce ADMITTED A.1-invalid record |
| 17 | MappingArtifact projection | JSON-serialises AND validates against A.8 |
| 18 | invalid method/exactness tokens | rejected at the producer |
| 19 | EditPlanRevision projection | JSON-serialises AND validates against A.6 |

A harness bug in the matrix was found and fixed rather than worked around: cases 8–13 initially read
`VERIFIER_REPORT_INVALID` because the matrix reused the evidence directory holding the *fabricated*
subject's report, so an EARLIER gate blocked and the assertions were measuring gate ORDER rather than
B2. With a fresh honest chain, case 7 asserts full claimability (`m3_would_be_claimable is True`,
`m3_blocked_by is None`) and every B2 case blocks for the right reason.

### §15 deterministic/structural validation — GREEN

Fences, tables, JSON and Python AST valid; every task's `OK (N tests)` claim equals its real count;
every declared `**Files:**` deliverable is produced; every `git add` path is declared or produced;
changed-interface closure clean (`container_measurement: dict | None`,
`container_measurement=container_measurement`, `discriminating_vfr_passed: bool | None`,
`discriminating_vfr_passed is True` and `find_forbidden_gate_imports(gate_source_files())` all have
ZERO live occurrences); the two B1 channels exist only as deliberate negative controls.

The v1 checker raised five flags that were ALL checker defects, not plan defects, and each was
investigated rather than assumed: Task 38's range ran on into Appendix A.13 (its own module has
exactly 4 tests); the fixture catalog is deliberately written as pure JSON with no leading comment
line; Task 37's `Files:` declaration spans two lines and its `.md` is emitted via `write_text`; and
the two caller-dict negative controls each span two source lines. The corrected checker is
`/tmp/g3v2/structural2.py`.

### Freeze conditions

| Condition | State |
| --- | --- |
| Normal system rehearsal | **GREEN** (38/38, runner rc=0, ceilings green, receipt claimable) |
| Full adversarial matrix | **GREEN** (21/21 fail closed) |
| B1 closed by executable evidence | **YES** |
| B2 closed by executable evidence | **YES** |
| All 8 material findings closed | **YES** |
| Structural/deterministic validation | **GREEN** |
| Canonical contract blob unchanged | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| `G3_PLAN_EXECUTION_SHA` | still NOT bound |
| Gate-3 maturity | `M1_CONTRACTED` |

Frozen as **`G3_TAIL_VFR_EVIDENCE_CERTIFICATION_SHA`** (the commit containing this record). Plan bytes
are immutable from this point until the certification wave reports.

---

## Post-verdict round — VERIFIED B2 repair design (plan deliberately untouched)

The governing rule for this task forbids further repair, a second wave, binding `G3_PLAN_EXECUTION_SHA`
and starting implementation. Nothing in the plan was modified this round; the frozen plan blob is
unchanged. Instead, the B2 finding was converted into a **proven** design so the next authorized
generation cannot repeat the failure.

**Root cause, stated once and precisely.** Two generations failed identically because the decisive value
remained caller-authored and was never re-derived from the named bytes: generation 1 moved `tail=` to
`container_measurement=`; generation 2 moved `discriminating_vfr_passed` to the caller-authored strings
`control_measurement.vfr` / `fixture_measurement.vfr`. Removing a parameter is not removing an authority
channel. `verify_discriminating_report` compares the RECORDED value against an expected CONSTANT and
calls `classify_container` zero times.

**Prototyped and EXECUTED** in a disposable tree (`/tmp/g3v2/b2_fix.py`; the plan was not touched):

| # | Probe | Result |
| --- | --- | --- |
| 1 | honest chain | claimable |
| 2 | **assert the EXPECTED values over wrong bytes** — the exact attack that defeated the frozen version | **REJECTED** |
| 3 | that asserted report cannot make the receipt claimable | **REJECTED** |
| 4 | paths absent | fails closed (`DISCRIMINATING_MEASUREMENT_PATHS_REQUIRED`) |
| 5 | honest report still verifies against real bytes | `(True, [])` |
| 6 | hand-written report with invented digests | **REJECTED** |
| 7 | the plan's real `vfr_nonuniform` fixture IS discriminating | true — the new mandatory check is satisfiable, not vacuous |

The required properties, the exact code, and the six mandatory probes for the next generation are
recorded in `B2_REPAIR_SPEC.md`, together with the six material findings (M-8-res, Task-6-block,
§2-drift, M-A, M-B, M-6-res) and their fixes.

**Process lesson recorded for the next wave:** the frozen generation's matrix reported 21/21 fail-closed
because it tampered fields to values *deviating from* the expected constants — which the old code caught
— and never tried asserting the expected values over wrong evidence. Any future adversarial lane must be
instructed to attempt the *latter*, and the main controller must reproduce it directly rather than
trusting the lane's verdict. This is the second consecutive generation defeated by the same blind spot.
