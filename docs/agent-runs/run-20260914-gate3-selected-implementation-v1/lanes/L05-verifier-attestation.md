# L05 — Verifier Attestation (FR-06) Discovery Memo

## 1. Lane identity

- RUN ID: `run-20260914-gate3-selected-implementation-v1`
- LANE ID: `L05-verifier-attestation`
- WORKTREE: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/L05-verifier-attestation`
- BRANCH: `disc/L05-verifier-attestation`
- EXACT BASE SHA: `ce4208037ea50c04984562f5e91af4e64a9f2ae2` (`git rev-parse HEAD` verified clean, empty `git status --porcelain`)
- FR SCOPE: FR-06 (BLOCKER) — complete verifier attestation/provenance/self-check
- WRITE MODE: read-only discovery; only this memo is writable. No production/test/schema edits, no nested delegation, no network.

## 2. Scope/question

Determine the current (base-SHA) verifier representation and independence logic, and which
FR-06 acceptance clauses already fail closed versus fail open. Questions: completeness of the
frozen verifier representation; producer/verifier independence derivation; subject/digest/stream/
runtime/contract failure modes; presence of the canonical-contract blob self-check; current vs
FR-06-required `verifier_attestation.json` fields; and the exact `scripts/verify-gate3.py` /
`run_verification` call graph.

## 3. Authority read

Binding contract — `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` L84–88 (verbatim):

> ### FR-06 — Complete verifier attestation/provenance/self-check
> **Severity:** BLOCKER
> **Affected:** `verify.py`, `evidence.py`, attestation schema, `scripts/verify-gate3.py`, verifier/evidence/contract tests.
> **Required result:** complete frozen verifier representation, attestation-bound independence, runtime/tool identity, named inputs, agreement/residual/tolerance, and canonical-contract blob self-check.
> **Acceptance:** same-path producer/verifier, missing/contradictory identities, wrong subject/digest/stream, missing runtime identity, or contract mismatch fail closed.

Section 3 evidence discipline (L42–50), binding: canonical classes are exactly `MEASURED`,
`MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is a state
marker, not a class; "No agent/model identity upgrades evidence." Section 6 dependency constraints
(L161–171), binding for sequencing: "FR-06/08/09/10/14/15 precede final FR-07 claimability closure";
"FR-06 and FR-10 precede FR-14"; "FR-01/02/04/06/07/11/13/14 precede FR-15"; FR-10 "must reflect
repaired record shapes from FR-03/04/06/08/11/14".

Candidate-B adoption row (L157), binding: `report-level verifier independence logic | REJECT |
independence remains attestation-bound`.

Reconciliation (`reference/FINAL_RECONCILIATION.79b8b526.md`) L241–251 adds the remedy field list
("subject refs, verifier/producer entry-point identities, unique attempt identity, named inputs,
method/config digest, observed result, agreement, independence, residual/tolerance, tool/runtime
identity, `NOT_OBSERVED`") and L134–135: independence is `ATTESTATION-BOUND`; verifier provenance is
`STATIC_REPAIR_REQUIRED` ("complete frozen representation/runtime/self-check absent").

## 4. Observed current behavior (facts)

### 4.1 Current verifier representation is partial, not a frozen complete record

`src/gate3/verify.py:22-30` — `build_verifier_attestation_from_re_derivation` emits exactly 15 keys
(probe A1): `NOT_OBSERVED, agreement, attestation_id, configuration_digest, expected_total_tests,
independent_of_producer, method, named_input_digest, named_inputs, observations, observed_result,
producing_entry_point_ids, subject_assertion_refs, verifier_attempt_id, verifier_entry_point_id`.

- `observed_result` (L30) is a verbatim duplicate of `observations`; the actual self-check outcomes
  (`checks`, pass/fail, `mandatory_checks_passed`) are **not** part of the attestation.
- No `runtime_identity`, no `tool_identity`, no `residual`, no `tolerance`, no contract-blob field
  (probe A1). So it is a partial/derived summary of the verification, not a complete FROZEN record.
- `verifier_attempt_id` (L30) = `"vatt_"+sha256(measured_digest+VERIFIER_ID)[:16]` — a pure function
  of container bytes + module constant. No run/attempt nonce. Probe A7: two runs on the same
  container with **different** `config_digest` produced the identical id `vatt_a23f26e5d154ff50`.
- `observations` carries only the re-derivation dicts from `_re_derive` (L7–21); there is no recorded
  verifier method/tool/runtime fingerprint per observation.

### 4.2 Independence is a module constant, never derived from the subject

`src/gate3/verify.py:30`: `"independent_of_producer":VERIFIER_ID not in PRODUCING_IDS`.
`VERIFIER_ID`/`PRODUCING_IDS` are literals at L5. The subject records consumed by the verifier carry
no producing entry-point identity at all (`src/gate3/refinement.py:55-63` has `attempt_id` and
`method.tool`, but no `producing_entry_point_id`). Therefore the attestation can never observe who
actually produced a subject:

```
== A2 independence is a module constant, not derived from subjects ==
VERIFIER_ID gate3.verify.run_verification PRODUCING_IDS ('gate3.refinement.refine', 'gate3.fixturegen.generate_fixture')
emitted independent_of_producer = True
same-path subject -> independent_of_producer = True | agreement = AGREE | producing_entry_point_ids = ['gate3.refinement.refine', 'gate3.fixturegen.generate_fixture']
same-path subject may_consume_for_pass = True
```

`src/gate3/evidence.py:13` (`a["verifier_entry_point_id"] in a["producing_entry_point_ids"] -> False`)
is the **only** identity relation; it compares two caller-declared strings and never binds them to
the actual producer. Probe C "caller-forged divergent identities" (`verifier='attacker.path'`,
`producing=['attacker.path.different']`) yields `may_pass=True`.

### 4.3 Contradictory identity and a bare forged report pass the self-check

`src/gate3/verify.py:31-37` — `mandatory_checks_passed` inspects only `report["checks"]`; it never
inspects `report["attestation"]`, never compares top-level vs nested identity, and ignores any FAIL
check not in the named tuple.

```
== A3 contradictory top-level vs nested identity ==
mandatory_checks_passed(contradictory top-level) = True []
nested att verifier_entry_point_id = gate3.verify.run_verification | top-level = gate3.refinement.refine
== A4 report with checks all PASS but no attestation/identity ==
mandatory_checks_passed(bare forged report) = (True, [])
```

### 4.4 Stream binding absent at the evidence consumption boundary

`src/gate3/evidence.py:16-17` (`attestation_covers`) and `:19-20` (`may_consume_for_pass`) never read
`stream_index` or `observations[*].measured_stream_index`. Probe A5:

```
== A5 wrong stream accepted at evidence consumption ==
attestation_covers(wrong stream) = True
may_consume_for_pass(wrong stream) = True
```

Only `src/gate3/receipt.py:26-28` cross-checks stream (and only when `stream_index is not None`).
`run_verification` itself would compute `DISAGREE` for this subject, but a persisted/forged
attestation is accepted verbatim by `evidence.py` and `qc.py`.

### 4.5 Digest is a trusted field; named bytes are never re-hashed on consumption

Probe A6: an attestation whose `named_inputs=['/nonexistent/does-not-exist.mp4']` but whose
`named_input_digest` equals the subject digest passes:

```
is_verifier_produced(nonexistent named_inputs) = True
may_consume_for_pass(nonexistent named_inputs) = True
```

`run_verification` does re-derive from bytes (`verify.py:29` `measured=sha256(read_bytes)`), so the
*built* attestation is byte-anchored; the *consumed* attestation is not.

### 4.6 Canonical-contract blob self-check is absent from the verifier path

The target implementation (`docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md`
L5361–5370, `_check_contract_blob`, git-blob sha1 vs `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`) is
not present in the base code:

```
== B1 mandatory checks + runtime checks emitted ==
MANDATORY_VERIFIER_CHECKS = ('gate3_does_not_import_other_gates', 'independent_re_derivation', 'source_stream_and_tail_identity')
canonical_contract_blob_unchanged in mandatory list? False
module has _check_contract_blob? False
emitted check names = ['gate3_does_not_import_other_gates', 'independent_re_derivation', 'source_stream_and_tail_identity']
```

The contract file exists and currently matches the pinned blob (probe B5: observed
`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`), so no self-check compares it.
`tests/gate3/test_contract_compat.py` only checks forbidden-gate imports and `.gitignore`.

### 4.7 Schema required fields vs FR-06 demands, and the schema blocks the repair

`schemas/gate3/verifier_attestation.json` `required` (L71–85): `attestation_id,
subject_assertion_refs, verifier_entry_point_id, verifier_attempt_id, producing_entry_point_ids,
named_inputs, named_input_digest, method, configuration_digest, observed_result, agreement,
independent_of_producer, NOT_OBSERVED`. `observations` is a property but **not required**;
`additionalProperties:false` (L3). Probe B3 shows every FR-06-required extra is rejected today:

```
+ ['runtime_identity'] -> ["$: additional property 'runtime_identity' not admitted"]
+ ['tool_identity'] -> ["$: additional property 'tool_identity' not admitted"]
+ ['residual'] -> ["$: additional property 'residual' not admitted"]
+ ['tolerance'] -> ["$: additional property 'tolerance' not admitted"]
+ ['contract_blob_digest'] -> ["$: additional property 'contract_blob_digest' not admitted"]
```

Probe B4: `validate(att without observations) = []` — the schema admits an attestation with no
observations at all. So FR-06 cannot be satisfied without a **coordinated FR-10 schema change**.

### 4.8 `scripts/verify-gate3.py` asserts nothing; `run_verification` call graph

`scripts/verify-gate3.py:1-7` — args are only `--evidence-dir`; it always calls
`run_verification(evidence_dir=...)` with `subjects=None, container_path=None`, prints the report and
`return 0` unconditionally.

Exact call graph (L38–48):
`run_verification(evidence_dir, subjects=None, container_path=None, config_digest)`
→ `scan_gate_sources()` + `find_forbidden_gate_imports()` (`gate_guard.py:14-18`, `:3-13`)
→ if `subjects and container_path`: `build_verifier_attestation_from_re_derivation(...)` → per subject `_re_derive()` → `parse_iso_bmff_timing`, `PtsTable`, `TimeBase`, `tail_end`
→ builds `checks` (3) → writes `<evidence_dir>/verification-report.json` → returns `report`.
`mandatory_checks_passed(report)` and any non-zero exit are **never** invoked by the wrapper.
`scripts/run-gate3-suite.sh` does not call `verify-gate3.py` at all (grep: no match).

Observed wrapper run (probe B/C):

```
$ PYTHONPATH=src python3 scripts/verify-gate3.py --evidence-dir /tmp/l05_ev
{ ... "checks": [ {"check":"gate3_does_not_import_other_gates","result":"PASS"},
                  {"check":"independent_re_derivation","result":"FAIL"},
                  {"check":"source_stream_and_tail_identity","result":"FAIL"} ],
  "attestation": {"agreement": "DISAGREE"} }
wrapper exit code: 0
$ PYTHONPATH=src python3 scripts/verify-gate3.py --evidence-dir /tmp/l05_ev --container /tmp/x.mp4
verify-gate3.py: error: unrecognized arguments: --container /tmp/x.mp4
exit code: 2
report agreement = DISAGREE
has mandatory_checks_passed key? False
```

### 4.9 Baseline focused tests are green

`cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_verify tests.gate3.test_evidence tests.gate3.test_attestation tests.gate3.test_m3_end_to_end tests.gate3.test_contract_compat -v`
→ `Ran 10 tests ... OK`. Current green tests therefore encode the fail-open behavior.

## 5. Gap analysis per acceptance clause (fail-closed matrix)

| Clause (contract L88) | Current behaviour (probe) | Required |
| --- | --- | --- |
| same-path producer/verifier | **OPEN** — `independent_of_producer` is a module constant (`verify.py:30`); subject carries no producer id; A2 `may_consume_for_pass=True` | verifier identity must be bound to, and provably distinct from, the subject's recorded producer entry point; equal/absent producer ⇒ DISAGREE/no PASS |
| missing identity | **SPLIT** — closed at `evidence.is_verifier_produced` (probe C: missing verifier id / digest / observations ⇒ False) but **OPEN** in the verifier self-check: `mandatory_checks_passed` ignores the attestation entirely (A4 `(True,[])`) | missing verifier/producer/attempt identity makes `mandatory_checks_passed` False and receipt refuse |
| contradictory (top-level vs nested) identity | **OPEN** — A3 `(True, [])`; only nested values are ever read | report and nested attestation identities must be single-sourced or cross-checked; mismatch ⇒ FAIL |
| unique attempt identity | **OPEN** — A7 two distinct attempts share `vatt_a23f26e5d154ff50` | per-attempt unique id; replayed id across attempts ⇒ reject |
| wrong subject | **CLOSED** — probe C `covers=False`, `may_pass=False` (`evidence.py:17`) | keep closed; add regression test |
| wrong declared digest | **CLOSED** — probe C wrong digest / `None` ⇒ `covers=False`; `test_verify.test_same_pts_wrong_bytes_disagree` green | keep closed |
| digest vs actual named bytes | **OPEN** — A6 nonexistent `named_inputs` + forged digest ⇒ `may_pass=True`; no re-hash on consumption | consumption must re-hash `named_inputs` (or verify a signed measurement artifact) |
| wrong stream | **OPEN** at `evidence.py`/`qc.py` — A5 `may_pass=True`; only `receipt.py:26-28` checks it | attestation must carry/bind measured stream; wrong stream ⇒ no PASS everywhere |
| missing runtime/tool identity | **OPEN** — A1 no runtime/tool keys; B3 schema rejects them; nothing requires them | emit + require `runtime_identity`/`tool_identity`; absent ⇒ reject (needs FR-10 schema change) |
| residual/tolerance | **OPEN** — absent from attestation and schema (A1/B3) | record agreement residual/tolerance per subject; out-of-tolerance ⇒ not AGREE |
| contract mismatch | **OPEN** — B1/B5 no `canonical_contract_blob_unchanged` check or constant in the verifier path | self-check pinned to `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, mandatory, emitted in `checks` |
| wrapper/self-check enforcement | **OPEN** — `verify-gate3.py` returns 0 always, no `--container`/`--subjects-json`, no `mandatory_checks_passed`/failure keys | wrapper drives real verification, prints check outcomes, exits non-zero on any mandatory failure |

Score: **2 of 12 rows fully closed today** (wrong subject, wrong declared digest); identity
uniqueness/provenance/independence/runtime/contract are open, and two clauses are closed only at
the `evidence.py` boundary but open in the verifier self-check.

## 6. RED test design

All designs are authority-derived, pre-fix RED, and add no production behavior. They must be written
against the exact base SHA and must not weaken existing tests. Fixture setup is shared
(see `tests/gate3/test_verify.py:10-11` `chain`): `generate_fixture('cfr_4s_shape', d, out_name='a.mp4')`
→ `parse_iso_bmff_timing` → `PtsTable(TimeBase(1, m['media_timescale']), m['pts_ticks'])`
→ `refine(t, (0,50), attempt_id='a', tool_identity={'name':'g3','version':'0.1'},
time_domain='source_pts', precision='source-pts', source_revision_id='rev',
source_content_digest=o['sha256'], stream_index=0)` inside `scratch_dir(...)`.

### R1 — same-path producer/verifier fails closed
- File/function: `tests/gate3/test_verify.py::T.test_same_path_producer_verifier_fails_closed`
- Setup: `o,m,r = self.chain(d)`; `sp = dict(r, producer_entry_point_id='gate3.verify.run_verification')`;
  `rep = run_verification(evidence_dir=d, subjects=[sp], container_path=o['path'])`
- Assert: `self.assertFalse(rep['attestation']['independent_of_producer'])` and
  `self.assertEqual(rep['attestation']['agreement'], 'DISAGREE')` and
  `self.assertFalse(mandatory_checks_passed(rep)[0])`.
- Pre-fix failure mode (OBSERVED, probe A2):
  `same-path subject -> independent_of_producer = True | agreement = AGREE` and
  `same-path subject may_consume_for_pass = True`.

### R2 — missing verifier identity fails closed in the self-check
- File/function: `tests/gate3/test_verify.py::T.test_missing_verifier_identity_fails_closed`
- Setup: `rep = run_verification(...)`; `del rep['attestation']['verifier_entry_point_id']`
- Assert: `self.assertFalse(mandatory_checks_passed(rep)[0])` and the failure list names a missing
  verifier identity.
- Pre-fix failure mode (OBSERVED, probe A4): `mandatory_checks_passed(bare forged report) = (True, [])`
  (the attestation is not inspected at all), so the post-delete call also returns `True`.

### R3 — contradictory identities fail closed
- File/function: `tests/gate3/test_verify.py::T.test_contradictory_verifier_identity_fails_closed`
- Setup: `rep = run_verification(...)`; `rep['verifier_entry_point_id'] = 'gate3.refinement.refine'`
  (leaving nested = `gate3.verify.run_verification`)
- Assert: `self.assertFalse(mandatory_checks_passed(rep)[0])`.
- Pre-fix failure mode (OBSERVED, probe A3):
  `mandatory_checks_passed(contradictory top-level) = True []`.

### R4 — wrong stream fails closed at the evidence boundary
- File/function: `tests/gate3/test_evidence.py::T.test_wrong_stream_index_fails_closed`
- Setup: build honest `att` via `build_verifier_attestation_from_re_derivation`;
  `ws = dict(r, stream_index=7)`; `att_ws = copy.deepcopy(att)` with
  `observations[0] = {..., 'claimed_stream_index': 7, 'measured_stream_index': 0, 'stream_identity_matches': False}`
- Assert: `self.assertFalse(may_consume_for_pass(ws, att_ws, source_content_digest=o['sha256']))`.
- Pre-fix failure mode (OBSERVED, probe A5):
  `attestation_covers(wrong stream) = True` / `may_consume_for_pass(wrong stream) = True`.

### R5 — named-input digest must match named-input bytes
- File/function: `tests/gate3/test_evidence.py::T.test_named_input_digest_must_match_named_input_bytes`
- Setup: `att` honest; `att['named_inputs'] = ['/nonexistent/does-not-exist.mp4']`;
  `att['named_input_digest'] = o['sha256']`
- Assert: `self.assertFalse(is_verifier_produced(att))` / `self.assertFalse(may_consume_for_pass(r, att, source_content_digest=o['sha256']))`.
- Pre-fix failure mode (OBSERVED, probe A6):
  `is_verifier_produced(nonexistent named_inputs) = True` and
  `may_consume_for_pass(nonexistent named_inputs) = True`.

### R6 — runtime/tool identity is required
- File/function: `tests/gate3/test_verify.py::T.test_attestation_requires_runtime_and_tool_identity`
- Setup: `att = build_verifier_attestation_from_re_derivation(subjects=[r], container_path=o['path'], config_digest='gate3-default')`
- Assert: `self.assertTrue(att.get('runtime_identity'))`, `self.assertTrue(att.get('tool_identity'))`,
  and after `att.pop('runtime_identity')`, `self.assertFalse(is_verifier_produced(att))`.
- Pre-fix failure mode (OBSERVED, probe A1):
  `A1 runtime_identity present? False | tool_identity present? False | residual present? False | tolerance present? False`.
  FR-10 coupling (probe B3): adding the field to the emitted record currently fails the frozen schema
  (`"$: additional property 'runtime_identity' not admitted"`), so the RED test must land with the
  coordinated schema repair.

### R7 — contract mismatch fails closed
- File/function: `tests/gate3/test_contract_compat.py::T.test_canonical_contract_blob_self_check`
- Setup: call a restored `_check_contract_blob()` (plan L5361–5370) and
  `run_verification(evidence_dir=d)` with `unittest.mock.patch.object(pathlib.Path, 'read_bytes', return_value=b'tampered')`
  to simulate a contract mismatch without touching the repo.
- Assert: `self.assertIn('canonical_contract_blob_unchanged', MANDATORY_VERIFIER_CHECKS)`;
  `self.assertEqual(run_verification(evidence_dir=d)['checks'][i]['result'], 'PASS')` on honest bytes;
  under the patch `self.assertEqual(..., 'FAIL')` and `self.assertFalse(mandatory_checks_passed(rep)[0])`.
- Pre-fix failure mode (OBSERVED, probe B1/B5):
  `canonical_contract_blob_unchanged in mandatory list? False`, `module has _check_contract_blob? False`,
  `emitted check names = ['gate3_does_not_import_other_gates', 'independent_re_derivation', 'source_stream_and_tail_identity']`.

### R8 — unique verifier attempt identity
- File/function: `tests/gate3/test_verify.py::T.test_verifier_attempt_ids_are_unique_per_attempt`
- Setup: two `run_verification` calls on the same container with differing `config_digest`/attempt
  inputs; capture `rep['attestation']['verifier_attempt_id']`.
- Assert: `self.assertNotEqual(a1, a2)` and replay of an old attempt id with different inputs is
  rejected by the (repaired) consumption path.
- Pre-fix failure mode (OBSERVED, probe A7):
  `attempt_id run1 = vatt_a23f26e5d154ff50`, `attempt_id run2 = vatt_a23f26e5d154ff50`,
  `two distinct verifier attempts share an attempt id? True`.

### R9 — wrapper enforces mandatory checks (regression)
- File/function: `tests/gate3/test_verify.py::T.test_verify_gate3_wrapper_exits_nonzero_on_failure`
- Setup: `subprocess.run([sys.executable, 'scripts/verify-gate3.py', '--evidence-dir', d, '--container', o['path'], '--subjects-json', p], ...)`
- Assert: `self.assertNotEqual(rc, 0)` when a mandatory check fails; `rc == 0` for the honest chain.
- Pre-fix failure mode (OBSERVED, §4.8):
  `wrapper exit code: 0` on a DISAGREE/FAIL report, and
  `verify-gate3.py: error: unrecognized arguments: --container /tmp/x.mp4` / `exit code: 2`.

### Already-closed cases (regression only, do not weaken)
- Wrong subject ref (`evidence.py:17`), wrong declared digest / `source_content_digest=None`,
  missing/empty `observations`, missing `independent_of_producer`, `independent_of_producer=False`,
  `agreement='DISAGREE'`, `verifier id == declared producer id`: probe C all `may_pass=False`.
- `test_verify.test_same_pts_wrong_bytes_disagree` / `test_fake_tail_disagree` are green on the base SHA.

## 7. Write-collision file list

Shared paths and the exact functions/symbols each repair would touch — concurrent writers must not
own these at the same time:

- `src/gate3/evidence.py` (shared with FR-01, FR-14, FR-15):
  `VERIFIER_PROVENANCE_FIELDS`, `A10_REQUIRED_FIELDS`, `A10_REQUIRED_PRESENT`, `method_kind_of`,
  `is_verifier_produced`, `subject_identity`, `attestation_covers` (FR-01 digest binding),
  `may_consume_for_binding` (FR-01/FR-15), `may_consume_for_pass` (FR-14/FR-15).
- `src/gate3/verify.py` (shared with FR-01, FR-02, FR-03, FR-14, FR-15):
  `VERIFIER_ID`, `PRODUCING_IDS`, `MANDATORY_VERIFIER_CHECKS`, `_re_derive` (FR-01 source-byte
  authority, FR-02 stream/presentation identity, FR-03 tail derivation),
  `build_verifier_attestation_from_re_derivation`, `mandatory_checks_passed` (FR-14),
  `run_verification` (FR-15 chain).
- `schemas/gate3/verifier_attestation.json` — FR-06 and FR-10 both own this file (FR-10 must reflect
  FR-06 record shapes; `additionalProperties:false` makes the fields mutually blocking).
- `scripts/verify-gate3.py` — FR-06 owns; FR-07/FR-15 consume its report.
- Tests: `tests/gate3/test_verify.py` (FR-01/FR-02/FR-03 also), `tests/gate3/test_evidence.py`
  (FR-01/FR-14), `tests/gate3/test_contract_compat.py`, `tests/gate3/test_m3_end_to_end.py` (FR-15).
- Consumers whose reading of the repaired records changes: `src/gate3/qc.py:12,18-20` (FR-14),
  `src/gate3/receipt.py:15-29,33,43` (FR-07), `src/gate3/runmanifest.py` (FR-08, run/tool identity).

## 8. Candidate-B observations

- The REJECT row is satisfied in the sense that no report-level independence channel is *trusted*
  today: consumers read `report['attestation']['independent_of_producer']`. The risk is that
  `run_verification` already emits **duplicate top-level** `verifier_entry_point_id` /
  `producing_entry_point_ids` (`verify.py:47`) that contradict the nested attestation without
  detection (A3). The repair must not promote those top-level fields into an independence channel.
- B's digest/subject/stream comparisons are ADAPT-eligible: `receipt.py:26-28`
  (`MEASUREMENT_STREAM_INDEX_MISMATCH`) is the only stream binding in the tree; the same semantic
  must be moved behind the full attestation and reused by `evidence.py` (R4).
- B's historical wrong-byte regression is already represented by
  `test_verify.test_same_pts_wrong_bytes_disagree` (green).

## 9. Risks / NOT_OBSERVED

- `NOT_OBSERVED`: runtime identity content (Python/platform/FFmpeg versions, tool fingerprints) — no
  such field exists at the base SHA, so no honest value could be recorded; the repair must define it
  and FR-10 must admit it.
- `NOT_OBSERVED`: `residual`/`tolerance` semantics for verifier agreement — absent from code and
  schema; design must come from the frozen verifier-attestation representation (reconciliation L248),
  not invented here.
- `NOT_OBSERVED`: cryptographic non-forgeability. `receipt.py:43` explicitly scopes provenance as
  "structural-content-addressed (NOT cryptographic non-forgeability)"; fail-closed here means
  structural/attestation binding, not signatures.
- Risk: the FR-10 schema change and FR-06 code change are mutually blocking
  (`additionalProperties:false`); whichever lane proceeds first must not half-land.
- Risk: adding a mandatory `canonical_contract_blob_unchanged` check makes any unrelated contract
  edit break the suite; the pinned blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` is currently
  correct (probe B5), and section 6 forbids canonical edits.
- Risk: `mandatory_checks_passed` currently ignores non-mandatory FAIL entries
  (`verify.py:34-37`); the repaired version must fail on any emitted FAIL, or a failing contract
  check can be silently non-mandatory.
- No network, no protected media, no model/provider execution was observed or performed; probes ran
  only against stdlib synthetic fixtures under `/tmp`.
## 10. Handoff

- Status: READ-ONLY DISCOVERY COMPLETE. Base SHA `ce4208037ea50c04984562f5e91af4e64a9f2ae2`, branch
  `disc/L05-verifier-attestation`, worktree clean before memo commit.
- Verdict: FR-06 is **NOT SATISFIED** at the base SHA. 10 of 12 acceptance rows fail open (or are
  closed only at the `evidence.py` boundary while the verifier self-check is open); 2 are fully
  closed (wrong subject, wrong declared digest).
- Highest-value repairs, in dependency order (FR-01/FR-02 measurement identity precede FR-06):
  1. bind verifier independence to the subject's recorded producer identity (R1);
  2. single-source/cross-check report vs nested identity and make the self-check inspect the
     attestation, including non-mandatory FAILs (R2/R3);
  3. bind stream + re-hash named inputs at the consumption boundary (R4/R5);
  4. emit and require runtime/tool identity, residual/tolerance (R6) with the FR-10 schema change;
  5. restore the canonical-contract blob self-check as a mandatory emitted check (R7);
  6. make `verify-gate3.py` a real entry point that accepts subjects/container, emits
     `mandatory_checks_passed`, and exits non-zero (R9).
- FR-07/FR-14/FR-15 must not be closed before FR-06/FR-10 (contract section 6).
- Durable evidence: this memo; throwaway probes live only under `/tmp`
  (`/tmp/l05_probe_a.py`, `/tmp/l05_probe_b.py`, `/tmp/l05_probe_c.py`) and are not committed.
- Blockers: none for discovery; implementation is blocked on the FR-10 schema coordination above.
