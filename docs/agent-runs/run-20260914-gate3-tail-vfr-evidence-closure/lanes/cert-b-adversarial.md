# Lane B -- evidence integrity and adversarial falsification

- **Frozen SHA:** `d80e8734b1ab364eb5f900ccfcf0c530443b2948` (branch `controller/gate3/portfolio-v1`).
  Verified with `git rev-parse HEAD`; tree clean apart from a pre-existing untracked `.agents/`
  (not created by this lane). No checkout/commit/stash/reset/push was performed.
- **Effective model/reasoning:** **`deepseek-v4-flash` / reasoning `high`**. This human turn
  explicitly overrides `AGENTS.md` §21 for this wave. I do **not** claim `gpt-5.6-luna` compliance;
  the child was spawned under the override the task text authorizes. Honest limitation: I can read
  the exposed model id and reasoning setting, but I cannot independently attest the runtime's
  internal effort routing.
- **Verdict: FAIL** (B1 closure holds; **B2 closure does not**).
- **Method / materialization.** I read `/tmp/g3ev/rehearse.py` and `/tmp/g3ev/full_rehearsal.py`
  for the extraction *convention* only, then wrote my own materializer
  (`/tmp/certB2/mat.py`) and my own probes (below). I did **not** re-run `/tmp/g3v2/*.py`,
  `/tmp/g3ev/adversarial.py`, or any prior lane script. Tree: `/tmp/certB2/tree`
  (Task 31 before Task 30, per R-15). Baseline suite:
  `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -t . -q` -> **Ran 247 tests, OK
  (skipped=2)**. Declared per-module counts match reality (Task 31=16, Task 30=5, Task 32=6,
  Task 37=12). All probes are in `/tmp/certB2/probes/`; none mutate the tree.
  All verifier/receipt probes run with `cwd` = tree root, because `gate3.verify` resolves
  `docs/...` and `src/gate3` relative to CWD.

## Attack table

Commands (all `cd /tmp/certB2/tree`):
`python3 /tmp/certB2/probes/attacks_b1.py`,
`.../attacks_b1_verifier.py`, `.../attacks_b2.py`, `.../attacks_5_6_7.py`,
`.../attacks_b1_extra.py`.

| # | Attack | What I did | Observed | Broke the claim? |
|---|--------|-----------|----------|------------------|
| 1a-i | old `container_measurement=` kwarg | `refine(..., container_measurement={real digest, nb_frames 8, duration_ts 1000, MATCH})` | `TypeError: refine() got an unexpected keyword argument 'container_measurement'` | no |
| 1a-ii | original `tail=` kwarg | `refine(..., tail={...})` | `TypeError: refine() got an unexpected keyword argument 'tail'. Did you mean 'table'?` | no |
| 1a-iii | **the literal prior exploit** (real cfr_4s bytes, real digest, request end=1000, true tail 100) | `refine(table,(0,1000),container_path=<real>,source_content_digest=<real>)` | `{"blocked":"TAIL_RECOMPUTED_END_DIFFERS","requested":1000,"recomputed":100}`; no `refinement_id` | no |
| 1a-iv | control: true tail | request `(0,100)` | accepted, `end_is_stream_tail=True`, `is_binding_eligible=True` | no (correct) |
| 1c | same PTS, different bytes | `revision_reencode` digest declared while `cfr_4s_shape` bytes measured (both PTS `(0,13,...,88)`, digests differ) | `TAIL_MEASUREMENT_SOURCE_DIGEST_MISMATCH` | no |
| 1d-i | `stream_index=99` on tail path, 1-stream container | request `(0,100)`, stream 99 | `TAIL_STREAM_INDEX_MISMATCH`; `stream_count=1` | no |
| 1d-ii | `stream_index=99` on **non-tail** path | request `(0,50)`, stream 99 | **record emitted, `stream_index=99`, `is_binding_eligible=True`, container never opened** | **yes (refine layer)** |
| 1e | end not the measured tail | end=200, 99 (100 true tail) | `TAIL_RECOMPUTED_END_DIFFERS` | no |
| 1e-b | end = real interior member | end=88 | accepted as a non-tail PTS interval (legitimate, not a tail claim) | no |
| 1f-i | extra kwargs / subclassed dict | `container_facts=EvilDict(...)` | `TypeError` | no |
| 1f-ii | mutate measurement between refine and verify | honest record `end=100` then set `end_ticks=1000` (tail flag on, and off) | verifier `agreement=DISAGREE`; `independent_re_derivation=FAIL` | no |
| 1f-iii | **caller-owned PTS table supplies a member end** | `PtsTable(TimeBase(25,1),(0,1000))`, end=1000, real digest, real `container_path` | **emitted, `end_is_stream_tail=False`, `binding_eligible=True`, no measurement performed**; verifier later `DISAGREE` (`endpoints_are_pts_members=false`) | **yes (refine layer only)** |
| 1f-iv | caller table len != measured `nb_frames` | `PtsTable(...,(0,50,1000))`, end=1000 | emitted, `binding_eligible=True` | yes (refine layer only) |
| 1f-v | **subclassed `PtsTable`** | `class LyingTable(PtsTable): is_boundary_member -> True` | emitted, `binding_eligible=True`, end=1000, `derivation=pts_start_tick->pts_end_tick`, **no container opened**; verifier `DISAGREE` | **yes (refine layer only)** |
| 1f-vi | no `container_path` at all on a non-tail path | end is a member of caller table | emitted, `binding_eligible=True` | yes (refine layer only) |
| 1f-vii | monkeypatch | not attempted as a finding: `recompute_tail` imports `parse_iso_bmff_timing` at call time, so any in-process patch defeats any measurement. Code/byte modification is outside the caller-authored channel and outside the plan's trust boundary. | — | no (out of scope by construction) |
| MAT-1 | declared duration contradicts stts | `build_mp4(declared_duration=999)` (derived 88, `MISMATCH`) | tail requests 999/1000/88 all `TAIL_NOT_BINDING_ELIGIBLE`; verifier tail claim at 999 -> `DISAGREE`, `derived_tail_end_ticks=None` | no |
| 2 | **bypass `refine`, hand `run_verification` a fabricated tail subject** | subjects with `end_is_stream_tail=True`, real digest, stream 0, start 0, ends 1000/88/200/0/100 | 1000/88/200/0 -> `agreement=DISAGREE`, `derived_tail_end_ticks=100`, `tail_matches_measured_tail=False`, `mandatory_checks_passed=False`; only end=100 -> `AGREE` | no |
| 2b | non-tail subject with arbitrary end | ends 88 (member), 1000 (non-member) | 88 -> AGREE (legitimate member); 1000 -> DISAGREE | no |
| 3 | receipt claimability for a fabricated tail | honest chain + receipt | claimable only with the honest tail subject; any fabricated tail subject never reaches `AGREE`, hence never claimable | no |
| 3b | receipt for a forged subject sharing a `refinement_id` | honest persisted report, forged in-memory record with `end=1000` | `m3_would_be_claimable=True` for the *persisted* chain; the receipt never carries/inspects the record, only `claimed_subject_ref` | non-blocking observation |
| 3c | swap the measurement for another container (same PTS) | `revision_reencode` measurement substituted | `m3_blocked_by=VERIFIER_REPORT_INVALID`, `NAMED_INPUT_DIGEST_MISMATCH` | no |
| 4a | valid persisted discriminating report | honest `build_discriminating_report` + paths | `m3_would_be_claimable=True`, `evidence_errors=[]` | no (correct) |
| 4b | no report file | nonexistent path | `NO_DISCRIMINATING_VFR` | no |
| 4c | caller boolean | `build_receipt(..., discriminating_vfr_passed=True)` | `TypeError: build_receipt() got an unexpected keyword argument 'discriminating_vfr_passed'` | no (boolean is genuinely gone) |
| 4d | report present, measurement evidence missing | `control_measurement={}` | blocked: `CONTROL_IS_NOT_CFR`, `CONTROL_DIGEST_DISAGREES_WITH_MEASUREMENT`, `CONTROL_MEASUREMENT_WITHOUT_SOURCE_DIGEST` | no |
| 4e | control records vfr=true (field edited) | edit report | blocked (`control_is_cfr` FAIL) | no |
| 4f | fixture records vfr=false (field edited) | edit report | blocked (`fixture_is_vfr` FAIL) | no |
| 4f-inv | **real CFR bytes used as the "VFR fixture" with `vfr` asserted true** | control = real `cfr_4s_shape`; fixture = real `revision_reencode` (measured `vfr=false`, distinct real digest); report's `fixture_measurement.vfr="true"` and `fixture_is_vfr/contrast_is_discriminating` PASS; **real `control_container_path`/`fixture_container_path` supplied** | `verify_discriminating_report(...) -> (True, [])`; `build_receipt -> m3_would_be_claimable=True, m3_blocked_by=None, evidence_errors=[]` | **YES -- primary blocker** |
| 4f-ter | designated "mandatory discriminating fixture" not enforced | `build_discriminating_report` over an arbitrary non-uniform container `build_mp4(timescale=1000, deltas=(7,11,900))` (measured `vfr=true`), PTS `(0,7,18)` | accepted: `verify_ok=True`. `REQUIRED_CHECKS` has **no** naive-`seconds x nominal FPS`-vs-enumerated-lookup check; no fixture id/recipe is ever checked | **yes (material)** |
| 4g | on-disk digest contradicts evidence | swapped control/fixture paths, **paths supplied** | blocked: `CONTROL/FIXTURE_MEASUREMENT_EVIDENCE_DIGEST_MISMATCH` | no |
| 4g-b | same swap, **production call shape (no paths)** | `build_receipt` exactly as `scripts/make-gate3-receipt.py` calls it | `m3_would_be_claimable=True`, `errors=[]` | **YES** |
| 4g2 | **fully hand-written discriminating report, no container ever measured** | fabricated digests (`"a"*64`/`"b"*64`) matching no bytes, all required checks PASS, production call shape | `m3_would_be_claimable=True`, `m3_blocked_by=None`, `evidence_errors=[]` | **YES** |
| 4h | report from an unrelated run | `expected_verifier_attempt_id` mismatch | `DISCRIMINATING_REPORT_FROM_ANOTHER_RUN` | no |
| 4i | checks stripped / `mandatory_checks_passed` falsely true | `checks=[]`; required check FAIL + `mandatory_checks_passed=True`; required checks dropped | all blocked | no |
| 4i-b | extra FAIL check while `mandatory_checks_passed=True` | append `{"check":"made_up_check","result":"FAIL"}` | claimable (`mandatory_checks_passed` is not cross-checked against the full check list) | minor |
| 4j | degeneracy to `basis == "measured_span"` | set `governing_basis="measured_span"` on **both** sides | claimable, but the gate reads the `vfr` contrast, not `basis` -> **the gate does NOT degenerate to `basis`** | no |
| 5 | mandatory verifier checks made missing/FAIL/lies | drop `source_stream_and_tail_identity` / `independent_re_derivation`; FAIL the contract check; lie `mandatory_checks_passed=True` over a FAIL; `checks=[]`; `independent_of_producer=False`; empty `NOT_OBSERVED` | **all blocked** -- `mandatory_checks_passed` is *recomputed* from `checks`, not trusted (5d confirms the field alone is ignored) | no |
| 5c | **fully hand-written verifier report persisted to a file** | all mandatory checks PASS, hand-authored `agreement="AGREE"`, `named_input_digest` = real digest, `subject_ref` matches | `m3_would_be_claimable=True`, `m3_blocked_by=None` | **yes (disclosed forgery class; but see note)** |
| 6a | M-6 stream identity, multi-stream container | built a 2-timing-`trak` ISO-BMFF myself | `stream_count=2`, measured `stream_index=0` | observed |
| 6b | name another stream | `stream_index` 0/1/2/99 | only 0 -> `AGREE`; 1/2/99 -> `DISAGREE`, `measured_stream_index=0` | no (fails closed, but see 6c/6d) |
| 6c | `refine` stream binding | stream 99, non-tail path | emitted with `stream_index=99`, `binding_eligible=True` (see 1d-ii) | yes (refine layer) |
| 6d | measurement stream vs attestation stream at the receipt | measurement `stream_index=7`, report/attestation stream 0 | `m3_would_be_claimable=True` -- never cross-checked | yes (non-blocking) |
| 7 | M-8 ingress enums | see below | 6 ADMITTED records that violate the real A.1 schema; 1 crash | **yes (material)** |

## B1 conclusion

**Can a fabricated tail bind? No -- not end to end.**

- The exact prior exploit is dead: real bytes + real digest + requested end 1000 with true tail 100
  returns `TAIL_RECOMPUTED_END_DIFFERS` (`recomputed=100`) with no record. The tail is derived from
  the **measured** `duration_ts` (`end = last + (duration_ts - last) = duration_ts`), so the binding
  end is pinned to the bytes, not the caller.
- Both former channels are gone as parameters: `container_measurement=` and `tail=` raise `TypeError`.
- Same-PTS/different-bytes is blocked; a `MISMATCH`-duration container can never yield a binding tail
  (MAT-1 holds); a 1-stream container rejects `stream_index=99` *on the tail path*.
- At the **verifier**, a hand-crafted subject claiming `end_is_stream_tail=True` at 1000/88/200/0 with
  the real digest and stream 0 reaches `agreement=DISAGREE`
  (`derived_tail_end_ticks=100`, `tail_matches_measured_tail=False`); only `end=100` agrees. Mutating
  a genuine record between `refine` and `run_verification` is caught by re-derivation.
- Consistently, no genuine (`run_verification`-produced) chain can make `m3_would_be_claimable=True`
  with a fabricated tail.
- All four sub-claims of the B1 fix text are individually true: path-taking `refine`, removed dict
  parameter, verifier-side tail re-derivation (no endpoint exemption), mandatory
  `source_stream_and_tail_identity`.

**Residual B1 defect (material, not blocking claimability):** the tail path is only taken when the
requested end is **not** a member of the caller-supplied `PtsTable`. A caller who supplies a table
(subclassed `PtsTable` overriding `is_boundary_member`, or simply a table containing the fabricated
tick) gets `refine` to emit a `MEASURED`, `binding_eligible=True` record with caller-authored
endpoints, `stream_index=99`, and the real source digest -- **with the container never opened**
(1d-ii, 1f-iii/iv/v/vi, 6c). In this materialization no production code consumes `is_binding_eligible`
(the only consumers are tests; `gate3.evidence.may_consume_for_binding` is likewise unconsumed in
`src/`), and the verifier rejects all such records, so claimability is untouched. But the plan's
stated B1 property ("no caller-authored dictionary can become binding tail evidence"; `refine`
"MEASURES the bytes itself") is narrower than it reads: **caller-authored numbers still become a
`binding_eligible` record whenever they are presented as an interior endpoint.**

## B2 conclusion

**Can a caller boolean or non-measured evidence satisfy the gate? The boolean: no. Non-measured /
mis-measured evidence: YES.**

- The boolean parameter is genuinely removed (`TypeError`), the path is required and opened, and
  missing/fileless/stripped/FAILed checks are refused. That part of the claim holds.
- But the decisive classification is **never re-derived**. `verify_discriminating_report` checks only
  that the report's own `control_measurement.vfr`/`fixture_measurement.vfr` equal the expected
  strings, that digests agree with sibling fields, and (only when paths are passed) that the recorded
  digests equal the on-disk bytes. It never calls `classify_container` on the named containers. The
  fix **renamed** the caller-controlled verdict from a `bool` (`discriminating_vfr_passed`) to two
  caller-controlled strings inside a JSON file (`fixture_measurement.vfr`), and added no
  re-derivation -- exactly the failure class this lane was told to look for.
- Concretely, with **real containers and matching real digests and the container paths supplied**,
  a report whose fixture is a genuine **CFR** re-encode but asserts `vfr="true"` verifies
  `(True, [])` and yields `m3_would_be_claimable=True, evidence_errors=[]` (4f-inv). No bytes are
  forged; one field is asserted.
- The production call site never binds the report to bytes at all: `scripts/make-gate3-receipt.py:74`
  is the **only** non-test `build_receipt` call and it passes neither `control_container_path` nor
  `fixture_container_path` (those two parameters appear only in the signature and in `test_receipt`).
  Under that exact shape a fully hand-written report whose digests match no bytes is claimable
  (4g2), and swapping the on-disk containers is undetected (4g-b).
- The plan's prose requires the fixture to be the **mandatory discriminating fixture** (naive
  `seconds x nominal FPS` must give the wrong frame *and* enumerated-PTS lookup the right one), but
  `REQUIRED_CHECKS` contains no such check; any non-uniform container passes (4f-ter). The
  "discriminating" property actually enforced is merely uniform-vs-non-uniform, which is close to
  degenerate for the stated purpose.
- The gate does **not** degenerate to `basis == "measured_span"` (4j): `basis` is ignored entirely.
  That part of the concern is not realized.

## Blockers

**VERIFIED BLOCKING -- B2 closure fails: the discriminating-VFR gate accepts asserted, never
re-measured evidence.**
1. `verify_discriminating_report` trusts `control_measurement.vfr` / `fixture_measurement.vfr`;
   no re-classification of the named bytes occurs even when `control_path`/`fixture_path` are
   supplied. Evidence: 4f-inv -> `verify_ok=True`, `m3_would_be_claimable=True` with a real CFR
   container as the "VFR fixture" and real, digest-matching paths.
2. The production receipt path (`scripts/make-gate3-receipt.py:74`) passes no container paths, so the
   discriminating report is bound to nothing on disk; a hand-written report with digests matching no
   bytes yields `m3_would_be_claimable=True` (4g2).
3. The plan's stated mandatory-discriminating-fixture (naive-vs-lookup) requirement is not
   implemented (4f-ter), so an honest report over any non-uniform container satisfies M3.
   Contradiction to fix: plan docstring lines ~6024-6026, 6894-6896 vs `discriminating.py`
   `REQUIRED_CHECKS`/`verify_discriminating_report`.

**VERIFIED BLOCKING -- the plan's own defense-in-depth argument for receipt forgery is invalid.**
`tests/gate3/test_receipt.py::test_the_structural_validator_alone_does_not_demonstrate_claimability`
asserts that a complete forgery "passes the structural layer" but cannot be handed to `build_receipt`
because it takes *paths*. Persisting that same dict to a file defeats the argument: 5c reaches
`m3_would_be_claimable=True` with a hand-authored `AGREE` attestation. The module docstring does
disclose "structural-content-addressed (NOT cryptographic non-forgeability)", so this is disclosed
residual risk -- but the test and plan text present the PATHS indirection as a mitigation it is not.

**VERIFIED MATERIAL -- M-8 not fully closed.** Non-null enum *strings* for `assertion_status`,
`refinement_eligibility`, `provider_status` are correctly rejected. However `validate_candidate`
still returns `ADMITTED` for records the real A.1 schema rejects:
`provider_status=None` (enum violation), `invocation_provenance={}` (4 missing required subfields),
`invocation_provenance.rank="NaN"` (wrong type), `original_claim="str"`, `input_coverage="f0"`,
`time_base_or_rate={"num":1,"den":25,"junk":1}` (`additionalProperties: false`), and
`config_digest=123` raises `TypeError` inside `observation_group_key` instead of being rejected or
downgraded. `validate_candidate` has no in-repo production consumer and the M-8 claim text names
only the three enum fields, so I rank this material rather than blocking M3.

**VERIFIED MATERIAL -- `refine` binding eligibility is not measurement-backed on the non-tail path.**
1d-ii/1f-iii/iv/v/vi/6c: caller-authored endpoints (including `stream_index=99`) yield a
`MEASURED`, `binding_eligible=True` record with no container access. Not blocking in this
materialization because no production code reads the flag and the verifier rejects such records.

## Non-blocking observations

- `source_revision_id` is caller-authored and is not bound to `source_content_digest` anywhere
  (refine, verifier, receipt). The verifier docstring says revision labels are "still not emitted",
  but `refine` **does** emit `source_revision_id`; a tail measured on container B may be labelled
  `revA`. The digest is the real identity, so this is cosmetic, but the disclosure is inaccurate.
- `build_receipt` never cross-checks the persisted measurement's `stream_index` against the
  attestation's stream (6d: measurement stream 7, attestation stream 0, still claimable).
- `build_receipt`'s `m3_would_be_claimable` refers only to the persisted chain; it does not carry or
  inspect the subject record (3b).
- An extra non-required check with `result="FAIL"` is tolerated (4i-b); `mandatory_checks_passed` is
  not cross-checked against the full check list.
- `parse_iso_bmff_timing` always reports `stream_index=0` ("first timing-bearing trak in moov
  order"); on a 2-trak container the second stream can never be named (6b). Stream identity is
  genuine but single-stream-only.
- `recompute_tail` imports `parse_iso_bmff_timing` inside the function body, so it is patchable
  in-process. Expected for a same-process adversary; not a caller-data channel.
- `is_binding_eligible` / `may_consume_for_binding` have no production consumers in the
  materialized tree; they are labels today.
- Test counts declared per task (16/5/6/12) match the materialized suite exactly; no plan/test
  matrix drift found there.

## NOT_OBSERVED

- **Real media / real archive / provider / model execution:** not available and not authorized; no
  real container was ever created or read.
- **Two-timing-trak container from the plan's own generator:** `build_mp4` has no second-trak option;
  I constructed one myself, so 6a/6b are observed, but the plan's fixtures never exercise
  `stream_count>1`.
- **Behaviour of any consumer outside this materialized tree:** the repository contains no
  `src/gate3`, so the artifact's semantics *are* the materialization; anything in Tasks 33-38 beyond
  the full-suite run was not individually adversarially probed.
- **Reasoning-effort routing:** not independently verifiable from inside the child.
- **Cryptographic non-forgeability:** explicitly out of the plan's stated scope; I observed it is
  absent (any evidence file can be fabricated), not that it was promised.

## Residual risk (honest)

The entire B1/B2 chain is **structural and content-addressed, not authenticated**. Any actor able to
write into the evidence directory can fabricate the verifier report (`5c`), the discriminating report
(`4g2`), the container measurement and the resource evidence, and reach `m3_would_be_claimable=True`
with no container in existence. The plan discloses this, and I do not treat disclosure as a fix -- but
it is the dominant residual risk for the whole M3 claim. The **undisclosed** part, and the reason this
lane fails, is narrower and more damaging: even with genuine bytes and genuine digests, the
discriminating-VFR verdict is asserted rather than re-derived, so a report can name real CFR bytes as
a "VFR fixture" and still be accepted (`4f-inv`). B2's rename removed the boolean but left the
caller in control of the decisive value. I did not find a way to make a fabricated *tail* bind
end-to-end without either code modification or full evidence-chain forgery; within the plan's stated
trust boundary, B1 is closed. My probes exercised only the plan-derived tree at the frozen SHA; a
different extraction convention (e.g. ordering or fixture handling) could in principle change which
code runs, though the full suite passing 247/247 with declared counts matching gives reasonable
confidence the tree is faithful.
