# Lane W1-fr10-front

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `W1-fr10-front` |
| Kind | **GREEN** — FR-10 phase 1 (FRONT), normative Appendix-A restoration |
| Exact base SHA | `f6b4df2638273bcf10140551573fd90b5110b0b9` (verified `git rev-parse HEAD`; the RED freeze) |
| Branch | `green/W1-fr10-front` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/W1-fr10-front` |
| Head SHA (deliverable commit) | `b373929` = `b373929ffdde02cdfa8421b30208ade75bac618c` (see §10; memo-only follow-up commit carries the final head) |
| Network / subagents | none used; no nested delegation |

## 2. Scope and question answered

I was asked, as the FR-10 phase-1 FRONT GREEN lane under root ruling R-03.1, to (1) restore all
twelve `schemas/gate3/*.json` files to the **verbatim** Appendix A.1–A.12 bodies, (2) replace
`tests/gate3/test_schemas.py` with the verbatim Appendix A.13 module, (3) extend
`src/gate3/schema_subset.py` with exactly the JSON-Schema keywords A.1–A.12 require, and (4)
**report but not fix** every producer whose emitted record the restoration breaks. I did **not**
edit `src/gate3/prerevision.py` (W4/FR-11), any other `src/gate3/*.py`, any other test module,
`tests/gate3/test_fr10_appendix_a_conformance.py` (the integrated RED authority), or the canonical
shared contract. I did not weaken, skip, xfail or rewrite any assertion.

## 3. Authority read

Read at base SHA `f6b4df2638273bcf10140551573fd90b5110b0b9`, in the order the packet requires:

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` (all;
   §2 rules, §3 environment, §5 GREEN requirements, §6 memo format, §7 chat discipline).
2. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-03-fr10-sequencing-correction.md`
   (all). Binding clause for this lane, verbatim:
   > one FR-10-FRONT lane restores the twelve `schemas/gate3/*.json` files to the **verbatim**
   > Appendix A.1–A.12 bodies … (2) extends `src/gate3/schema_subset.py` with the keyword support
   > the normative bodies require — at minimum `minItems` (A.8 `parents` needs it) … (3) runs A.13
   > and the full suite, and reports **every producer whose emitted record no longer conforms** to
   > its restored schema, with exact evidence.
3. `root/R-07-fr03-tail-schema-and-a3-clarifications.md` §R-07.f: **W1 restores A.1 verbatim, so the
   schema-level `minimum` is dropped** on A.1 `stream_index`; the runtime `reject_predicate` guard
   (`STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER`) plus A.3's own `minimum: 0` remain the enforceable
   surface. §R-07.f.2's blob-guard ownership table (W8 runtime + root static check + read-only lane
   assertion).
4. `root/R-09-dispositions-r05-r11-r12-r14.md` §R-09.a: A.9 declares exactly eight properties;
   `support_records`/`source_content_digest` are never emitted → **no schema change for FR-14**.
   §R-09.d.3 (W3 owns `invocation_provenance` `rank`/`score` reachability).
5. `root/R-01-appendix-a13-baseline-probe.md` (R-01.b/R-01.c: the `PreRevisionRecord` error is
   FR-11/W4's fix).
6. `root/R-04-verification-mechanics-and-cycle-breaks.md` §R-04.c (FR-10-front position).
7. `lanes/L04-normative-schemas.md` (all; the 37-discrepancy inventory; 7/7 positive RED; 21/21
   negative false-accept; the `minItems` capability gap; §4.4's validator keyword audit).
8. `lanes/R10-fr10-schema-conformance.md` (all; the integrated RED module and its counts).
9. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §2 (frozen invariants), §3
   (evidence classes), §4 FR-10, §5 (Candidate-B matrix), §6 (dependency constraints), §8.
10. `<schemas|src|tests>/gate3/AGENTS.md`.
11. `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` **Appendix A** lines
    7761–8128 (A.1–A.12 bodies + fence) and **A.13** lines 8129–8407.

**FR-10 acceptance, verbatim** (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:108-112`):

> ### FR-10 — Normative Appendix-A schema/conformance restoration
> **Severity:** MAJOR
> **Affected:** `schemas/gate3/*.json`, `schema_subset.py`, schema/contract tests.
> **Required result:** required/optional fields, vocabularies, conditionals and record shapes
> match frozen authority including repaired record shapes.
> **Acceptance:** normative positive examples validate and required negative matrix fails
> deterministically; canonical contract blob is unchanged.

## 4. Observed facts

Every fact below was produced by an actual command in this worktree; nothing is inferred unless it
says `INFERENCE`.

### 4.1 RED before editing (TDD gate)

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr10_appendix_a_conformance
Ran 58 tests in 0.253s
FAILED (failures=33, errors=1)
exit=1
```

The single error is byte-identical to R-01/R10 and is **cross-FR (W4)**:

```
ERROR: test_representative_RUNTIME_records_conform_to_their_schemas
TypeError: PreRevisionRecord.__init__() missing 1 required positional argument: 'revision_resolution'
  File ".../tests/gate3/test_fr10_appendix_a_conformance.py", line 245
```

`src/gate3/prerevision.py:6` still declares `record_id:str; occurrence_ref:str; revision_resolution:str;`
with no default, so the authority's own representative construction cannot execute.

### 4.2 Verbatim extraction

A.13 body (the ```python fence opened at 8131, closed at 8407):

```
$ sed -n '8132,8406p' docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md \
    > tests/gate3/test_schemas.py
$ wc -l -c tests/gate3/test_schemas.py   →  275  16917
$ sha1sum tests/gate3/test_schemas.py    →  8da8fe60b744d7ad084184db258c54a2bb956963
```

A.1–A.12 JSON bodies were extracted by fence line range (fence+1 .. close−1) from the same file:

| Schema | lines | Schema | lines |
| --- | --- | --- | --- |
| ingress_candidate | 7791–7842 | timeline_placement | 7969–7992 |
| prerevision | 7848–7858 | mapping_artifact | 7997–8023 |
| refinement | 7864–7895 | qc_report | 8029–8052 |
| editorial_decision | 7901–7921 | verifier_attestation | 8058–8083 |
| presentation_manifest | 7926–7940 | fixture_attestation | 8088–8103 |
| edit_plan_revision | 7946–7964 | run_manifest | 8108–8126 |

Byte-verbatim confirmation (repo file vs Appendix-A extraction), all twelve `verdict=True`:

```
ingress_candidate 3265   prerevision 513     refinement 2012   editorial_decision 1089
presentation_manifest 694 edit_plan_revision 1009 timeline_placement 1428 mapping_artifact 1650
qc_report 1337    verifier_attestation 1403  fixture_attestation 844  run_manifest 1053
test_schemas.py verbatim=True bytes=16917 sha1=8da8fe60b744d7ad084184db258c54a2bb956963 lines=275
```

### 4.3 `required` preserved exactly (R-03.4 / A.13 exact-set equality)

Per-schema comparison of `set(base.required)` vs `set(head.required)`: **equal for all twelve**
(20/3/16/8/6/8/13/13/6/13/9/9). All twelve keep `title` = `gate3.<name>`,
`additionalProperties == False`. No `required` key was added, removed or renamed.

### 4.4 Keyword inventory ⇒ the only validator extension needed is `minItems`

The complete JSON-Schema keyword set used by A.1–A.12 is
`$schema, title, type, additionalProperties, required, properties, enum, const, items, minLength,
minimum, minItems, allOf, if, then`. Of these, `src/gate3/schema_subset.py` (41 lines at base)
already implemented all but `minItems`. Therefore the minimal, authority-derived extension is the
single `minItems` branch; no other keyword is required by the normative bodies.

### 4.5 GREEN result — FR-10 module

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr10_appendix_a_conformance
Ran 58 tests in 0.230s
FAILED (errors=1)
```

57 ok / 1 error. The 57 includes **all 33 previously failing FR-10 assertions** (7 positive
restoration + 25 negative conformance + 1 `minItems` capability) plus the 24 pre-existing guards.
The only non-passing test is the W4-pending A.13 runtime test above. Verified with `-v`: every
`TestFr10*` test reports `ok`; the sole non-`ok` line is
`TestSchemas.test_representative_RUNTIME_records_conform_to_their_schemas ... ERROR`.

### 4.6 `tests/gate3/test_schemas.py` (A.13 verbatim)

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_schemas
Ran 18 tests in 0.233s
FAILED (errors=1)
```

17 ok / 1 error; the error is the same W4-pending `PreRevisionRecord` construction. **This is
`GREEN_PENDING_ON(W4)`**: the packet's "exit 0 with 18 tests" target is unattainable until FR-11
defaults `revision_resolution`, and the packet explicitly forbids working around it. I did not.

### 4.7 Full suite

```
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 332 tests in 1.028s
FAILED (failures=158, errors=5, skipped=1)
```

Clean base/head per-module diff (base tree extracted read-only with
`git archive f6b4df2 … | tar -x -C /tmp/w1/basefull`; no repo mutation) shows **exactly two
changed modules and zero regressions**:

```
< test_fr10_appendix_a_conformance   Ran 58 tests   FAILED (failures=33, errors=1)
> test_fr10_appendix_a_conformance   Ran 58 tests   FAILED (errors=1)
< test_schemas                       Ran 3 tests    OK
> test_schemas                       Ran 18 tests   FAILED (errors=1)
```

Every other module is byte-for-byte identical in status. `discover` moves 191f/4e/1s → 158f/5e/1s:
−33 failures (FR-10) and +1 error (the A.13 module replacing the 3-test module). The remaining 16
failing modules are exactly the other lanes' integrated RED modules — **not mine, not fixed**:

`test_fr01_source_authority` (5f), `test_fr02_presentation_ordinal` (12f),
`test_fr03_tail_state` (5f), `test_fr04_mapping_authority` (5f),
`test_fr05_ingress_constrained` (35f), `test_fr06_verifier_attestation` (10f),
`test_fr07_receipt_claimability` (7f), `test_fr08_run_manifest` (13f),
`test_fr09_resource_recovery` (12f), `test_fr11_plan_chain` (18f/1e),
`test_fr12_match_comparability` (8f/2e), `test_fr13_no_overlap_invariant` (6f),
`test_fr14_technical_qc_coverage` (11f), `test_fr15_full_chain` (11f),
`test_fr10_appendix_a_conformance` (1e, W4), `test_schemas` (1e, W4).

Per-module failure counts sum to exactly 158 failures / 5 errors, matching `discover`.

### 4.8 `scripts/run-gate3-suite.sh`

```
exit=1   wall(measured)=3.242s
"modules_executed": 53, "modules_expected": 53,
"complete_suite_wall_clock_seconds": 3.166933082975447,
"resource": {"observed_wall_clock_seconds": 3.1308, "observed_peak_disk_mib": 0.208,
             "observed_max_heavy_children": 1, "configured_concurrency": 1,
             "resource_failure": null},
"failures": [ 17 modules: the 16 RED modules above + test_schemas ]
```

Exit 1 is caused solely by the other lanes' integrated RED modules plus the W4-pending A.13 error;
the runner itself reports `resource_failure: null` and 53/53 modules executed. The runner generated
untracked `docs/gate3/evidence/{lease-evidence.json,run-manifest.json}`; I removed the generated
`docs/gate3/` directory so the tree stays clean (it is not an owned path and was not committed).

### 4.9 Static checks

```
$ PYTHONPATH=src python3 docs/agent-runs/.../root/checks/gate3_static_checks.py \
    --repo . --base f6b4df2638273bcf10140551573fd90b5110b0b9 --check scope,blob,schemas
[scope] PASS   [blob] PASS (c0b665d70b311dd98b7ff9f4f564b2d5750ed17b, 9755 bytes, sha256 87d3b05e…)
[schemas] PASS — all 12 schemas conform structurally to Appendix A
OVERALL: PASS   (exit 0)
```

Re-run after the deliverable commit (head ≠ base) is reported in §10; the canonical blob is
unchanged (`git hash-object docs/architecture/CANONICAL_CONTRACTS.md` →
`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, 9755 bytes).

## 5. Analysis

1. **OBSERVED — the restoration is byte-verbatim and required-set-neutral.** §4.2/§4.3. The twelve
   files are the Appendix-A bodies exactly; `required` is unchanged on all twelve (R-01.a/R-03.4).
2. **OBSERVED — `minItems` was the only missing keyword.** §4.4. The single-line branch added at
   `src/gate3/schema_subset.py:27` makes A.8 `parents: minItems 1` enforceable, closing the one
   `FALSE-ACCEPT` case that was a validator-capability gap rather than a schema-content gap.
3. **OBSERVED — FR-10's own RED is fully closed except the W4 edge.** §4.5. 33/33 FR-10 failures
   cleared; the sole remaining error is in `prerevision.py`, which is not FR-10's file.
4. **OBSERVED — no previously-green module regressed.** §4.7. Base/head per-module status is
   identical outside the two FR-10-owned modules.
5. **OBSERVED — the named producer-breakage candidates do not, in fact, break.** §6.3. This is a
   correction to the packet's and R-03.1's expectation: `refinement.py` already emits the exact
   authority `frame_ordinal_basis` shape, and `mapping.py`'s omissions are all *optional* A.8
   properties. The one genuine (latent) producer-conformance gap found is in `qc.py` (§6.3.d).
6. **INFERENCE (labelled) — restoration alone cannot make the FR-10 acceptance clause literally
   exit-green.** The A.13 runtime assertion is FR-10's own acceptance carrier and depends on
   FR-11's `PreRevisionRecord` default; until W4 lands, `test_schemas` exits 1 for that one error and
   nothing else. This matches R-01.c.

## 6. Deliverable detail

### 6.1 Change made (14 files, +523 / −986)

- `schemas/gate3/*.json` (12 files): replaced with the byte-verbatim Appendix A.1–A.12 bodies.
- `src/gate3/schema_subset.py`: `+1` line — `minItems` branch at line 27:
  `if isinstance(inst,list) and "minItems" in schema and len(inst)<schema["minItems"]: errors.append(f"{path}: shorter than minItems {schema['minItems']}")`.
- `tests/gate3/test_schemas.py`: replaced with the byte-verbatim A.13 module (275 lines / 16917
  bytes / sha1 `8da8fe60…`, 18 tests).

No other keyword was added (scope discipline): §4.4 proves `minItems` is the only authority-required
keyword outside the base validator's supported set.

### 6.2 Before/after test evidence

| Command | Before (base) | After (head) |
| --- | --- | --- |
| `test_fr10_appendix_a_conformance` | 58 tests, **33 failures + 1 error** | 58 tests, **0 failures + 1 error** (W4) |
| `test_schemas` | 3 tests, OK | 18 tests, 17 ok + 1 error (W4) |
| `discover -s tests/gate3` (332 tests) | 191 failures, 4 errors, 1 skipped | 158 failures, 5 errors, 1 skipped |
| `run-gate3-suite.sh` | not re-run at base by this lane | exit 1; wall 3.1669 s (runner-reported) / 3.242 s (shell-measured) |

### 6.3 Producer-breakage report (reported, NOT fixed; no schema property was added)

**(a) `src/gate3/refinement.py` — field `frame_ordinal_basis` (R-03.1's named example).
Observed: NO breakage.** `refine()` emits `frame_ordinal_basis=None` for `time_domain=source_pts`
and `{"ordering":"presentation","dedupe_policy":"RETENTION"}` for `source_frame` (refinement.py:62).
Both validate against the restored A.3 with `validate(...) == []`. `A.3`'s `["object","null"]` type
and the `const` pins are satisfied. Owning FR: FR-01/FR-02/FR-03 (`refinement.py`). **No follow-up
required from the restoration.**

**(b) `src/gate3/mapping.py` — `MappingArtifact.to_record()` omits `params`.
Observed: NO schema violation; producer drift only.** The emitted record omits `params`,
`digest_algorithm`, `parent_artifact_digest`, `from_domain`, `to_domain` (mapping.py:19). All five
are **optional** in A.8 (absent from `required`), so the record still validates to `[]`. The exact
consequence is that FR-12's comparability metadata (`from_domain`/`to_domain`) and FR-04's `params`
are not emitted. Owning FRs: FR-04 (`mapping.py`); FR-12/FR-15 consume the mapping metadata.

**(c) `src/gate3/ingress.py` — may reject or admit new shapes.
Observed: no new rejection, no new admission, one open FR-05 gap.** An A.1-conformant candidate is
still `ADMITTED` and validates to `[]`. `stream_index=-1` is still rejected deterministically with
`STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER` at `ingress.py:60`, even though restored A.1 declares only
`{"type":"integer"}` (R-07.f: the runtime predicate is the enforceable surface, and A.3 keeps
`minimum: 0`). Separately, `_recorded_provenance` (`ingress.py:31`) still returns exactly the 4-key
`INVOCATION_PROVENANCE_SHAPE` (`ingress.py:20`), so a raw `method` carrying `rank`/`score` yields a
record whose `invocation_provenance` has no `rank`/`score` (the values survive only in
`original_claim`). The restored A.1 now **admits** rank/score; the producer cannot yet surface them.
Owning FR: FR-05 (root R-09.d.3 is the open sub-task, W3). Not a restoration break — the record
validates.

**(d) ADDITIONAL FINDING — `src/gate3/qc.py` `QCReport` does not enforce the A.9-required `check`
key. Exact validation error:** `$.checks[0]: missing required 'check'`.
`QCReport.__post_init__` (qc.py:8-11) validates `result` and `evidence_class` but not `check`, so
`QCReport("q1", artifact_id="a1", qc_scope="technical", checks=[{"result":"PASS","evidence_class":"MEASURED"}]).to_record()`
produced a record the restored A.9 rejects; at base A.9 had unconstrained `checks` items so the same
record was admitted. No in-repo caller emits a check without `check` (all observed call sites in
`test_qc.py`, `test_fr14_technical_qc_coverage.py`, `test_fr15_full_chain.py` include it), so this is
a **latent constructor-conformance gap, not an observed chain break**. Owning FR: FR-14 (`qc.py`,
verifier/QC schema/tests); FR-15 also lists `qc.py`. Report-only, per R-03.1.

**No schema property was added to accommodate any producer** (R-03.1 forbids it unless Appendix A
declares it). No producer file was edited.

### 6.4 Probe evidence (read-only, under `/tmp/w1/probe_producers.py`)

```
[CONFORMS] validate_candidate A.13 payload -> ingress_candidate
[CONFORMS] validate_candidate rank/score downgrade record -> ingress_candidate
[INFO] ingress method-provenance rank/score disposition=ADMITTED reasons=[]
[CONFORMS] validate_candidate method-provenance record -> ingress_candidate
[INFO] ingress stream_index=-1 disposition=REJECTED reasons=['STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER']
[CONFORMS] refine() source_pts -> refinement          frame_ordinal_basis=None
[CONFORMS] refine() source_frame -> refinement         frame_ordinal_basis={'ordering':'presentation','dedupe_policy':'RETENTION'}
[CONFORMS] MappingArtifact.to_record() -> mapping_artifact
        omitted optional A.8 properties: ['params','digest_algorithm','parent_artifact_digest','from_domain','to_domain']
[CONFORMS] TimelinePlacement.to_record() -> timeline_placement
[CONFORMS] QCReport.to_record() -> qc_report
[BREAKS]   QCReport.to_record() check dict without 'check' key -> qc_report  ($.checks[0]: missing required 'check')
[CONFORMS] EditorialDecision.to_record() -> editorial_decision
[CONFORMS] EditPlanRevision.to_record() -> edit_plan_revision
[BREAKS]   PreRevisionRecord A.13 construction -> TypeError: ... missing 1 required positional argument: 'revision_resolution'
[CONFORMS] PreRevisionRecord.to_record() (explicit PENDING) -> prerevision
[CONFORMS] build_run_manifest() -> run_manifest
[CONFORMS] build_fixture_attestation() -> fixture_attestation
[CONFORMS] build_verifier_attestation_from_re_derivation() -> verifier_attestation
        omitted optional A.10 properties (FR-06 required result): ['residual','tool_and_runtime_identity']
```

`build_verifier_attestation_from_re_derivation` (`verify.py:30`) conforms structurally to A.10; the
omitted `residual`/`tool_and_runtime_identity` are optional and are FR-06's required-result
enhancement, not a restoration break.

## 7. Owned paths actually changed

- `schemas/gate3/ingress_candidate.json`
- `schemas/gate3/prerevision.json`
- `schemas/gate3/refinement.json`
- `schemas/gate3/editorial_decision.json`
- `schemas/gate3/presentation_manifest.json`
- `schemas/gate3/edit_plan_revision.json`
- `schemas/gate3/timeline_placement.json`
- `schemas/gate3/mapping_artifact.json`
- `schemas/gate3/qc_report.json`
- `schemas/gate3/verifier_attestation.json`
- `schemas/gate3/fixture_attestation.json`
- `schemas/gate3/run_manifest.json`
- `src/gate3/schema_subset.py`
- `tests/gate3/test_schemas.py`
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/W1-fr10-front.md` (this memo)

Exactly the assigned writable set. `git status --short` before the deliverable commit showed only
these paths (plus the removed untracked `docs/gate3/` runner output). No other path was written.

## 8. Candidate-B mapping

No Candidate-B source was read or ported. Per contract §5 ("current B M-8 validator | REJECT | do
not port unchanged") and `FINAL_RECONCILIATION.79b8b526.md:299` ("FR-10 Candidate B contribution:
none"), the disposition is **REJECT** for B schema files and the B validator; at most **TEST_ONLY**
transcription of adversarial payloads, none of which was needed here because Appendix A plus R10's
integrated matrix already covers the surface. No `src/gate3_challenger_b/**` or
`tests/gate3_challenger_b/**` path was created.

## 9. Risks / NOT_OBSERVED

- **`GREEN_PENDING_ON(W4)` (blocking FR-10 literal closure).** `tests/gate3/test_schemas` cannot exit
  0 until FR-11/W4 defaults `PreRevisionRecord.revision_resolution="PENDING"`
  (`src/gate3/prerevision.py:6`; R-01.b/R-01.c). 17/18 tests pass; the 18th is present and failing by
  design. I did not edit `prerevision.py` and did not soften the assertion.
- **`stream_index.minimum` removal is intentional, not a loss.** R-07.f rules the A.1 schema bound is
  dropped; `ingress.py:60` rejects negatives at runtime and A.3 retains `minimum: 0`. `NOT_OBSERVED`:
  no lane has yet asserted the A.1 runtime rejection in a dedicated test (R-07.f.1 permits R10 to do
  so later).
- **Other FRs' RED modules remain red** (16 modules, §4.7). They are other lanes' authority-derived
  work; fixing them here would be scope widening. The full-suite and `run-gate3-suite.sh` exit codes
  are therefore 1 by construction until the GREEN wave lands.
- **Latent `qc.py` gap (§6.3.d)** is reported, not fixed: FR-14 owns `qc.py`. It is not exercised by
  any in-repo path today, so it is `INFERENCE`-free but low-severity.
- **NOT_OBSERVED at this lane:** real/protected media execution, provider/model calls, Candidate-B
  internals, and runtime behaviour of any downstream consumer once the remaining FRs land. No
  network, no subagents, no scratch files left in the repo.
- **No fabrication:** every count, SHA, byte size and error string in this memo was captured from an
  actual command on base `f6b4df2638273bcf10140551573fd90b5110b0b9` or on the committed head.

## 10. Handoff

- **Status:** complete (GREEN implemented, committed, evidenced).
- **Verdict:** `GREEN_ACHIEVED_PENDING_W4` — all 33 FR-10-specific RED failures cleared
  (58-test module: 33f+1e → 0f+1e); the twelve schemas are byte-verbatim Appendix A.1–A.12; A.13 is
  adopted verbatim (18 tests); `schema_subset` gained exactly `minItems`; `required` sets and the
  canonical blob (`c0b665d7…`, 9755 bytes) are unchanged; static checks `scope,blob,schemas` PASS.
- **Deliverable commit:** `b373929ffdde02cdfa8421b30208ade75bac618c` — "green(gate3): FR-10 phase-1
  verbatim Appendix-A restoration (W1)" (14 paths). The memo-only follow-up commit on this branch is
  the lane's final head, reported in the lane chat handoff.
- **Blockers:** `GREEN_PENDING_ON(W4)` — FR-11 must default `PreRevisionRecord.revision_resolution`
  for `test_schemas`/the FR-10 module to reach exit 0.
- **Recommended next action (root):** (1) sequence W4's one-line `prerevision.py` default so FR-10
  phase 1 closes; (2) route the §6.3 producer items: W3/FR-05 (`invocation_provenance.rank/score`
  reachability, already R-09.d.3), W4/FR-04 (`mapping.py to_record()` optional params/domains),
  W4/FR-14 (`QCReport` `check`-key guard); (3) hold FR-10-tail until FR-03/04/06/08/11/14 are
  integrated (R-03.3).
