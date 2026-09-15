# Gate-3 Static Re-Certification Round 2 — Lane A (Authority / Spec Compliance)

**Certifier:** Certifier A (authority / spec compliance), fresh sealed independent lane
**Run:** `run-20260914-gate3-selected-implementation-v1`, sub-directory `gen2-certification-2`
**Lane:** `A-authority-spec` · branch `gen2cert/A-authority-spec`
**Certified subject (CERTIFICATION_SHA):** `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932`
**Lane tip at time of certification:** `5cb60cf80b4b99ebb75c333f6b50359d1587b494`
**Reported HEAD SHA:** `5cb60cf80b4b99ebb75c333f6b50359d1587b494`

## 0. Verdict

```
CERT_A_VERDICT: ACCEPTABLE
```

No BLOCKER found. FR-01…FR-15 are `MET`; every frozen T1–T11 invariant I could exercise is `MET`.
Two MAJOR findings and two MINOR findings are recorded; none is authority-widening and none is
load-bearing for a production/export/promotion claim. One reproduced residual (fabricated,
internally consistent run manifest is claimable) is disclosed by the freeze artifact itself and is
recorded below with a minimal reproduction.

## 1. Identity, base tree and the docs-only relationship

The workspace was handed over at `a4fb19f4…` (clean tree). Mid-session the root committed a
documentation-only correction to the gen-2 freeze artifact. The certified subject is unchanged.

```
$ git rev-parse HEAD
5cb60cf80b4b99ebb75c333f6b50359d1587b494
$ git rev-parse HEAD~1
a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932
$ git diff --name-only a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932 HEAD -- src tests schemas scripts
          <-- EMPTY
$ git diff --name-only a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932 HEAD
docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md
$ git status --short            # at handover
          <-- clean
```

The only difference between the lane tip and the certified SHA is the freeze artifact itself.
`src`, `tests`, `schemas` and `scripts` are byte-identical, so every verification command in §4 was
run **in place** at the lane tip and is equivalent to running it at `a4fb19f4…`. I state this
explicitly rather than claiming a worktree-free run is a different tree.

Blob self-check: `git hash-object docs/architecture/CANONICAL_CONTRACTS.md` =
`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (unchanged, as required).

`REPORTED HEAD SHA` note: the lane tip advanced by one docs-only commit after my §4 runs. The
`src/tests/schemas/scripts` bytes certified are identical at both SHAs.

## 2. Sealed independence

I did not read, before forming and recording the conclusions in this memo, any of the following:
`static-recertification-1/**`, `certification-round-1/**`, `gen2/lanes/**`,
`SELECTED_CANDIDATE_STATIC_RECERTIFICATION_1_OUTCOME.md`. I did not read a sibling lane. I did not
delegate any work. I read only: the execution contract, the authorization, the two freeze/handoff
gate artifacts that are not on the forbidden list (`SELECTED_CANDIDATE_STATIC_FREEZE_AND_RUNTIME_HANDOFF.md`,
`SELECTED_CANDIDATE_REMEDIATION_GEN1_FREEZE_AND_RUNTIME_HANDOFF.md` — the former is superseded and
self-banners as such), `AGENTS.md` files, `CANONICAL_CONTRACTS.md`, the frozen Appendix A normative
bodies in the implementation plan, and the production/test/schema tree. The gen-2 freeze artifact
`SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md` was read **last**, as the object of certification.

**Method order used:** derive each FR from the authority text → read the implementation → execute
authority-derived probes → only then read what the freeze claims. Where the freeze names a defeated
attack, I re-derived and re-attempted it independently.

## 3. What I read in the implementation (independent derivation first)

Authorities: contract §2 (frozen T1–T11), §3 (five canonical evidence classes; `NOT_OBSERVED` is a
marker), §4 (FR-01…FR-15), §6 (dependency constraints), §10 (static-certification gate), §5
Candidate-B DIRECT/ADAPT/TEST_ONLY/REJECT map; `CANONICAL_CONTRACTS.md` §2/§3/§4/§6; implementation
plan Appendix A.1–A.13 (normative record shapes and the A.13 conformance module).

Production surfaces read in full: `refinement.py`, `container.py`, `pts.py`, `ordinal.py`,
`temporal.py`, `rational.py`, `timeline.py`, `evidence.py`, `attestation.py`, `gate_guard.py`,
`ingress.py`, `prerevision.py`, `editorial.py`, `presentation.py`, `refinement_request.py`,
`mapping.py`, `relations.py`, `plan.py`, `placement.py`, `qc.py`, `verify.py`,
`render_adapter.py`, `receipt.py`, `runmanifest.py`, `lease.py`, `discriminating.py`,
`fixturegen.py`, `schema_subset.py`; `scripts/run-gate3-suite.sh`, `scripts/verify-gate3.py`,
`scripts/make-gate3-receipt.py`; all 12 `schemas/gate3/*.json`.

## 4. Frozen verification surface — exact commands and verbatim counts

All run at the lane tip whose `src/tests/schemas/scripts` bytes equal `a4fb19f4…`.

### 4.1 `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`

```
......................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................x....x.............................................................................................................s.................
----------------------------------------------------------------------
Ran 667 tests in 4.210s

OK (skipped=1, expected failures=2)
```

(The same command re-run after all my probes and after removing the generated `docs/gate3/` tree:
`Ran 667 tests … OK (skipped=1, expected failures=2)` — unchanged. The 1 skip is
`test_suite_budget.T.test_persisted_evidence_if_present`, conditional on the authoritative runner
artifact being absent; the 2 expected failures are MINOR-1 and MINOR-3, §8.)

### 4.2 `bash scripts/run-gate3-suite.sh`

```
EXIT=0
{
  "modules_executed": 73,
  "modules_expected": 73,
  "complete_suite_wall_clock_seconds": 6.998228707932867,
  "attempt_id": "attempt-20260915T131141Z-38341-bcb6554c49c6986b",
  "idempotency_key": "gate3-synthetic-implementation-suite",
  "candidate_revision": "5cb60cf80b4b99ebb75c333f6b50359d1587b494",
  "manifest_path": "docs/gate3/run-manifest.json",
  "manifest_sha256": "63d73753b22fd5fab900205de0701dcb5412d61b9dba1da400bec9825c6c97d2",
  "staging": ["docs/gate3/run-manifest.json", "docs/gate3/evidence/lease-evidence.json"],
  "resource": {"observed_wall_clock_seconds": 6.96, "observed_peak_disk_mib": 1.11,
               "observed_max_heavy_children": 1, "configured_concurrency": 1,
               "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
               "resource_failure": null, "suite_completed": true,
               "phases": ["C"], "phase_windows": [{"name": "C", "seconds": 0.0305, "completed": true}]},
  "failures": []
}
```

The runner also performed its own fresh-process readback of the persisted manifest
(`manifest_sha256` recomputed in a new interpreter and the staged artifacts resolved) with no
readback failure recorded. `docs/gate3/**` is untracked generated state and was removed after I
recorded these outputs, so the manifest bytes no longer exist on disk; the digest above is the
recorded evidence.

### 4.3 `python3 scripts/verify-gate3.py`

```
EXIT=0
verify-gate3: PASS
verification_verdict PASS
mandatory_checks_passed True
checks [('gate3_does_not_import_other_gates','PASS'), ('independent_re_derivation','PASS'),
        ('source_stream_and_tail_identity','PASS'), ('canonical_contract_blob_unchanged','PASS')]
agreement AGREE   independent_of_producer True   verifier_attempt_id vatt_c865dd096139db68
tool_and_runtime_identity {'verifier': 'gate3.verify.run_verification', 'python': '3.14.7', 'platform': 'darwin'}
```

### 4.4 `python3 docs/agent-runs/.../root/checks/gate3_static_checks.py --repo . --base f6b4df2… --check placeholders,scope,blob,schemas,properties,inventory`

```
gate3_static_checks  repo=…/A-authority-spec
base=f6b4df2638273bcf10140551573fd90b5110b0b9  head=5cb60cf80b4b99ebb75c333f6b50359d1587b494  changed_paths=184
[placeholders] PASS
[scope]        PASS   (integrated paths checked: 184)
[blob]         PASS   MATCH docs/architecture/CANONICAL_CONTRACTS.md: blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
[schemas]      PASS   all 12 schemas conform structurally to Appendix A
[properties]   PASS   all 12 schemas declare exactly the Appendix-A property sets (plus sanctioned additive deltas)
[inventory]    PASS   recursive load-bearing entries: 123 / top-level-glob entries: 118 / omitted: 5
OVERALL: PASS
EXIT=0
```

The inventory's 123 (narrow static-check surface: `src/gate3`, `tests/gate3`, `schemas/gate3` + the
3 Gate-3 scripts, generated files excluded) is consistent with `runmanifest.load_bearing_files('.')`
= 129 = 123 + the 6 other tracked `scripts/**` files that `load_bearing_files` also inventories. I
verified `load_bearing == tracked == 129` with no untracked files under any surface, so there is no
inventory drift.

### 4.5 Shipped receipt entry point (both raw runs recorded)

```
$ python3 scripts/make-gate3-receipt.py --candidate-sha 5cb60cf80b4b99ebb75c333f6b50359d1587b494 --passed 667
{"m3_would_be_claimable": false, "m3_blocked_by": "SUITE_COMPLETENESS_NOT_DERIVED",
 "run_manifest_present": true,
 "evidence_errors": ["RUN_MANIFEST_ATTEMPT_ID_NOT_BOUND_TO_EXPECTED_VERIFIER_ATTEMPT",
                     "SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:667!=73"]}   EXIT=1

$ python3 scripts/make-gate3-receipt.py --candidate-sha a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932 --passed 667
{"m3_would_be_claimable": false, "m3_blocked_by": "SUITE_COMPLETENESS_NOT_DERIVED",
 "evidence_errors": ["CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA",
                     "RUN_MANIFEST_ATTEMPT_ID_NOT_BOUND_TO_EXPECTED_VERIFIER_ATTEMPT",
                     "SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:667!=73"]}    EXIT=1
```

See **MAJOR-A1** for the isolated minimal reproduction of the attempt-identity seam.

### 4.6 My own independent probes

Five probe scripts authored by me under this lane directory, all executed against the real
production entry points with synthetic in-repo fixtures. **291 probes, 291 PASS, 0 FAIL.**

```
$ PYTHONPATH=src python3 …/lane-A/probe_fr01_02_03_source_authority.py
TOTAL 64 probes, 64 PASS, 0 FAIL
$ PYTHONPATH=src python3 …/lane-A/probe_fr04_05_11_12_13.py
TOTAL 71 probes, 71 PASS, 0 FAIL
$ PYTHONPATH=src python3 …/lane-A/probe_fr06_14_15.py
TOTAL 39 probes, 39 PASS, 0 FAIL
$ PYTHONPATH=src python3 …/lane-A/probe_fr07_08_09_10.py
TOTAL 82 probes, 82 PASS, 0 FAIL
$ PYTHONPATH=src python3 …/lane-A/probe_t_invariants_and_boundaries.py
TOTAL 35 probes, 35 PASS, 0 FAIL
```

```
probe_fr01_02_03_source_authority.py      FR-01 / FR-02 / FR-03 (named bytes, ordinals, reorder, tail)
probe_fr04_05_11_12_13.py                 FR-04 / FR-05 / FR-11 / FR-12 / FR-13
probe_fr06_14_15.py                       FR-06 / FR-14 / FR-15 (attestation, QC, full chain, render)
probe_fr07_08_09_10.py                    FR-07 / FR-08 / FR-09 / FR-10 + evidence-class discipline
probe_t_invariants_and_boundaries.py      T1/T3/T4/T5/T6/T7/T8/T9/T11, no-nominal-FPS, authority boundaries
```

## 5. FR-01 … FR-15 table

Each row states the authority predicate I read and the probe evidence I personally produced.

| FR | Sev | Verdict | Authority predicate and my evidence |
| --- | --- | --- | --- |
| FR-01 | BLOCKER | **MET** | Named-byte authority is re-measured at predicate time: `is_binding_eligible` = `is_structurally_eligible` **and** `_byte_authority_covers`, which calls `_remeasured_facts` and re-reads the `byte_authority` container path (or a byte-resolved persisted artifact) and compares digest/stream/enumeration/time base/DTS. 18 probes: honest named-bytes derivation binds (`ref_0600994d7c0680f4`); no-bytes → `BYTE_BOUND_SOURCE_AUTHORITY_REQUIRED`; forged digest → `SOURCE_DIGEST_DOES_NOT_MATCH_NAMED_BYTES`; wrong stream/time base/non-contiguous enumeration → named refusals; absent bytes → `CONTAINER_UNMEASURABLE`; post-hoc tamper of digest/`byte_authority`/cross-container re-point → all refused by the authoritative predicate; persisted artifact with no resolvable bytes (including a false `files_hashing_to_declared_digest` list) → `MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED`; honest byte-resolved artifact binds (`derivation='persisted_measurement_artifact'`); artifact facts contradicting the named bytes → refused. A source-PTS contiguous sub-sequence table is admitted by design, but the emitted binding entry still names the **full** measured presentation enumeration. |
| FR-02 | BLOCKER | **MET** | `pts_ticks` (measured composition PTS) and `source_frame` are separate domains; `FrameOrdinalBasis` refuses `ordering='decode'`; the selected stream is an explicit video `trak` and ambiguous/unsupported timing fails closed. 32 probes: duplicate PTS retained → `ordinals_of(5)=(1,2)` and ambiguous collapse refused; honest `source_frame` binds over the retained enumeration with `derivation='retained_presentation_ordinal_start->ordinal_end_half_open'`; decode-order basis refused; `ctts_reorder_signed` measures `pts_ticks=(0,120,40,80)` / `presentation_pts_ticks=(0,40,80,120)`, `PtsTable` refuses the decode-order sequence, and a reordered refinement fails closed (`ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES`) — no decode-order masquerade; a hand-forged structurally-eligible sorted enumeration over reordered bytes is refused by re-measurement; ambiguous multi-video fails without a selector and resolves with one; `soun`-only selector refused; `elst` empty/multi-segment/negative-origin refused; non-zero origin measured and refused (`EDIT_LIST_ORIGIN_NOT_APPLIED`); crafted `ctts` version 2 / zero-length run / non-covering table refused. Authoritative-predicate tamper matrix (14 cases) refuses negative/past-retained/huge/degenerate/inverted ordinals, bool/float integers at every identity field, and a tail off-by-one, while admitting a legitimate interior ordinal interval. See **MINOR-A1**. |
| FR-03 | MAJOR | **MET** | A tail record carries `extent_state`, derivation, uncertainty and `tail_measurement_ref`, and binds only with admissible measured end-boundary evidence. 9 probes: honest tail binds with `end=100`, `extent_state='DERIVED_NOT_OBSERVED'`, `last_frame_extent=null` plus an `UNCERTAIN` `last_frame_extent` uncertainty item (T5 separation); removing `extent_state`/`tail_measurement_ref`/`byte_authority`, substituting an unadmitted `extent_state`, moving `end_ticks`, or flipping the container `duration_consistency` to `MISMATCH` all make `is_binding_eligible` false; `recompute_tail` binds honestly and refuses a wrong digest. |
| FR-04 | BLOCKER | **MET** | T10 status is computed from exact-rational transform eligibility **and** a measured sampled round-trip residual; a caller-declared `exactness` is never the status. 10 probes: identity over a uniform sample → `exact`; caller-declared `exact` with `piecewise`+empty params → `unverified`; affine `1/2` landing on integers over `(0,2,4)` → `unverified` (T10 eligibility, FX-3); affine `2/1` with forged residual 0 → `unverified` (measured 3), residual 3 → `quantized`; identity over non-uniform `(0,1000,1250)` with residual 0 → `unverified` (measured 750), residual 750 → `quantized`; `reconstruction=True` never supports binding; `method='exact'` rejected as a method token. |
| FR-05 | MAJOR | **MET** | A's canonical ingress model is preserved; grouping binds to the Stage-attempt idempotency key; malformed scalar/container forms reject deterministically without exceptions. 22 probes: 18 malformed forms (bool/null endpoints, list/dict `time_domain`/`evidence_class`/`producer_kind`/`assertion_status`/`refinement_eligibility`, non-string `invocation_ref`, non-list refs/coverage, non-bool/true `asserts_policy_authorization`, bool stream index, `PARTIAL` without coverage, non-string `config_digest`, invalid `invocation_provenance`) all → `REJECTED` with the expected named code and **no `TypeError`**; a source-domain claim without recorded deterministic provenance is `DOWNGRADED` (not deleted) to `semantic_seconds`/`NOT_ELIGIBLE` with `original_claim` preserved; the admitted record is `binding_eligible:false` and conforms to A.1; different `stage_idempotency_key` values produce different `observation_group_key`s and the key is never persisted; the helper is total for dict/list/set/bytes/object/None and canonical across mapping order. |
| FR-06 | BLOCKER | **MET** | Complete frozen verifier representation, attestation-bound independence, runtime/tool identity, named inputs, agreement/residual/tolerance, contract blob self-check; contradictions fail closed. 15 probes: honest verification → all 4 mandatory checks PASS, `agreement=AGREE`, `independent_of_producer=True`, full A.10 required set present, runtime identity present, contract blob matches; same-path producer/verifier → `DISAGREE`/`independent=False`/mandatory FAIL; verifier naming itself as producer → FAIL; contradictory top-level vs attestation identity → FAIL; missing runtime identity → FAIL; forged `named_input_digest` → `is_verifier_produced=False` and `verify_verifier_report` returns `ATTESTATION_INVALID`; absent named input → not verifier-produced; an observation recording its own stream-identity failure, and a summary boolean contradicting its own fields, are both detected; wrong subject → `SUBJECT_NOT_COVERED`; wrong stream → stream-identity errors; contract self-check FAILs closed when run from a non-repository cwd. `mandatory_checks_passed` does not itself re-hash named inputs — the digest attack is blocked at the persisted-report consumption seam (`is_verifier_produced`/`verify_verifier_report`), and the only producer (`run_verification`) computes the digest itself. |
| FR-07 | BLOCKER | **MET** (see MAJOR-A1, MAJOR-A2) | The receipt consumes the exact persisted manifest, binds candidate identity only to `input_revision_refs`, cross-binds the manifest attempt to the expected verifier attempt, and derives suite completeness from the manifest's `failures`/`modules_executed`/`tests_passed`. 24 probes: honest library chain → `m3_would_be_claimable=True`, `m3_blocked_by=None`, `evidence_errors=[]`, `derived_from='persisted_run_manifest'`, maturity not promoted; wrong SHA / `UNBOUND` / fake caller pass count / unbound or wrong attempt / absent manifest / absent measurement / absent resource evidence / a fully self-consistent B2 pair over a **different** candidate → all blocked on the named axis; manifest with `failures`, without inventory, with a tampered digest, with an incomplete inventory, or with `tests_passed > modules_executed` → blocked; one-sided tampered measurement digest → `VERIFIER_REPORT_INVALID`/`NAMED_INPUT_DIGEST_MISMATCH`; tampered report subjects → `SUBJECT_NOT_COVERED`; ceiling breach and a vacuous resource record → blocked. |
| FR-08 | MAJOR | **MET** | Unique per-execution attempt identity separate from idempotency, complete recursive recompute-verified load-bearing inventory, atomic persistence, durable staging. 11 probes: 50/50 `generate_attempt_id` unique; two `build_run_manifest` calls with the same key share the key but differ in attempt; `load_bearing_files('.')` = 129 files, recursive, bytecode-excluded, equal to `git ls-files` over the four surfaces; `reconcile_output_artifact_digests` flags `DIGEST_MISMATCH`+`DIGEST_UNVERIFIABLE`+`DIGEST_MALFORMED` and completes the inventory; `persist_run_manifest` returns the sha256 of the persisted bytes, leaves no temp residue, and a **fresh process** recomputes and matches the digest; a content mutation and a new file both change the recomputed inventory. The runner additionally performs a fresh-process readback (§4.2). |
| FR-09 | MAJOR | **MET** | Resource consistency is recomputed, whole-suite timing covers the final phase, and stale-owner recovery is bounded while preserving concurrency=1. 12 probes: a live lease blocks a second acquire; `observed_wall_clock_seconds` raises while held, is available after release, and the recorded phase C window is complete and within the wall clock; the lease evidence is substantive; a provably dead owner recovers deterministically and the recovered lock names the new owner after release; a provably live owner is never recovered; an unreadable lock older than the bounded ceiling recovers and a fresh one blocks; wall/disk/concurrency ceiling breaches are negative evidence; a contradictory declared ceiling and a contradictory failure verdict are detected; a vacuous record yields **no** consistency errors but **4** substance errors, so the substance recomputation is what catches it. |
| FR-10 | MAJOR | **MET** | Appendix A required/optional fields, vocabularies, conditionals and record shapes match the frozen authority. 12 schemas: `additionalProperties:false`, `gate3.*` titles, and required-key sets exactly equal to the A.13 `EXPECTED_REQUIRED` map; the three FR-03 tail fields are optional additive properties with no `enum`/`const` and `required` unchanged (16 keys); no schema extends a canonical vocabulary; the `evidence_class` enum is exactly the five canonical classes in both `ingress_candidate` and `qc_report.checks.items`; `NOT_OBSERVED` appears only as a status value in `assertion_status` and never as an evidence class or an `edit_qc_status` value; no placeholder text; honest source-PTS, tail and source-frame refinement records, plus A.1/A.9/A.12 records, validate; undeclared fields, `binding_eligible:true`, a technical QC `PASS` without an attestation ref, and a manifest missing required keys are all rejected. Canonical contract blob unchanged. |
| FR-11 | MAJOR | **MET** | Deep immutable/versioned plan records; only authoritatively binding refinements may be pinned; exact decision/refinement/source links; valid supersession identity; structural scope never implies production authorization. 24 probes: `to_record()` is a deep mutable projection — mutating it does not change the frozen revision digest or scope; internal records are `MappingProxyType`-frozen; a tampered (non-binding) refinement cannot be pinned; the key must equal `refinement_id`; the decision must be decided on its pinned refinement; a model/tool principal cannot decide; non-digest supersession and a supersedes/prior-digest mismatch are refused; `new_revision` records the prior digest in `supersedes` **and** `derived_from_refs`; a REAL plan cannot pin a synthetic principal and must declare a listed source revision; REAL scope alone is not export authorization (`export_eligible=False` without a resolving `policy_decision_ref`); a fixture-prefixed policy ref never authorizes; a synthetic plan is never real/export authorized. See **MINOR-A2**. |
| FR-12 | MAJOR | **MET** | Overlap/duplicate relations require the same attributable coordinate space or a validated mapping. 9 probes: numerically equal intervals in incompatible domains with no mapping → no relation and `NO_DETERMINATION`; a validated exact `source_pts_to_frame` mapping whose declared pair set-equals the two differing domains → `DUPLICATE`; a mapping whose hop/declared pair does not connect the two spaces, a `reconstruction=True` mapping, and a mapping whose claimed `exact` is recomputed to `unverified` all → no relation; a plain mapping **record** is recomputed through `validate_hop` rather than trusting its `exactness`; a hostile `dict` subclass whose `may_support_binding()`/`__getattr__` raise never has those methods called; legitimately same-space records remain comparable. |
| FR-13 | MAJOR | **MET** | Same-track no-overlap is a construction/validation invariant, not an optional helper. 6 probes: overlapping same-track placements cannot construct an `EditPlanRevision` (`__post_init__` → "same-track placements overlap"); `[0,100)+[100,200)` is accepted (T1 half-open adjacency is not overlap); different tracks may overlap; same track in non-comparable timeline domains is refused; `new_revision` routes through the same invariant; the `check_no_overlap` helper agrees with construction. |
| FR-14 | MAJOR | **MET** | Every deterministic support item consumed for a technical PASS must be independently admissibly verified. 11 probes: a fully verified MEASURED support → `PASS` and the record carries the attestation ref; one verified plus one unverified support → `BLOCKED`; a support stripped of byte authority → `BLOCKED`; a support whose digest contradicts the report → `BLOCKED`; no supporting refs → `BLOCKED`; editorial scope → `BLOCKED`; technical PASS without a verifier attestation → `BLOCKED`; a disagreeing attestation → `BLOCKED`; a technical check claiming a non-`MEASURED` class raises; MATCHED support is correctly held to the digest+coverage+stream guards rather than forced through the MEASURED-only binding shape. |
| FR-15 | BLOCKER | **MET** | A synthetic/non-production render emits an attributable mapping and reverse resolution; the full chain executes; wrong mapping/source/stream, incomplete verification/QC or production leakage fail closed; the chain stays synthetic. 17 probes: the chain executes fixture → refinement → synthetic decision → plan → A.7 placement → render → computed mapping (`exact` via `validate_hop`) → reverse resolution back to `(0,50)` and `placement_id='p1'`; the rendered artifact is never production-eligible; a production-scoped plan and non-fixture source bytes are refused; tampered rendered bytes fail re-measurement; A.6 id resolution refuses an unknown id and a partial A.7 record; a contradicting mapping is refused on reverse resolution; the chain reaches a technical QC `PASS` and remains synthetic end to end. The receipt step of the chain is not positively claimable through the **shipped CLI** — see MAJOR-A1. |

### Frozen T-invariant table

| Invariant | Verdict | Evidence |
| --- | --- | --- |
| T1 half-open interval/tail | MET | `Interval`/`TimelineInterval` admit only `half_open` and reject `closed`; adjacency (not overlap) accepted by FR-13; tail semantics consistent in FR-03. |
| T2 `source_frame` = 0-based retained presentation ordinal, duplicates retained | MET | 4-frame duplicate-PTS fixture → ordinals `(1,2)` for tick 5; `FrameOrdinalBasis` refuses decode ordering; authoritative predicate bounds `0<=start<end<=retained`. |
| T3 first PTS >= start, first PTS > end | MET | `resolve_start(14)=25`, `resolve_end(38)=50` (strictly after), exact member start kept, beyond-last → `None`. |
| T4 exact rational; display round-half-even only | MET | `Rational` is `Fraction`-backed and reduced; `1/8@2=0.12`, `3/8@2=0.38`, `1/20@1=0.0`, `3/20@1=0.2` (half-even, not half-up). |
| T5 duration = end-start; last-frame extent separate | MET | `duration_ticks(iv)=100`; `last_frame_extent` is a distinct field and is `null` on a derived tail with its own uncertainty item. |
| T6 typed precision-token domains | MET | Exactly five Gate-3-local precision tokens; unknown token refused by `validate_precision` and by `Interval`. |
| T7 measured-span-primary VFR | MET | No declared rate → `measured_span` (period `88/7`); a consistent declared rate → `declared_rate_confirmed`; an inconsistent declared rate records `DECLARED_RATE_INCONSISTENT_WITH_ENUMERATED_SEQUENCE` with `governing_basis='measured_span'`. |
| T8 DTS evidence with B-frames or PTS!=DTS | MET | Re-derived from measured bytes in both predicates. Positive path: a composition-offset stream (`pts=(40,80,120,160)`, `dts=(0,40,80,120)`, `has_b_frames=1`) produces a **binding** `source_frame` record carrying `dts_evidence_required=True` and re-measured `dts_ticks`; masking the requirement and removing `dts_ticks` makes it non-binding. |
| T9 no refinement across a PTS discontinuity | MET | A material gap is detected (`(120,620)`), a span across it is refused (`DISCONTINUITY_SPANNED`), VFR jitter is not a discontinuity, and a refinement within a continuous run is allowed. |
| T10 sampled round-trip exactness/quantization | MET | FR-04 probe set; a forged zero residual cannot manufacture `exact`. |
| T11 exact-rational integer timeline ticks | MET | `tick_to_seconds(1500)=3/2`, `1/1000`; half-open, positive-duration timeline intervals; degenerate intervals refused. |
| no seconds × nominal FPS | MET | No nominal-FPS arithmetic in `refinement.py`/`container.py`/`pts.py`/`ordinal.py`/`temporal.py`; the only such arithmetic is in `discriminating.py`, which is documented as the TEST_ONLY adversarial comparator and never supplies a binding coordinate. |
| semantic/model timestamps are candidates only | MET | `refinement.py` is the only binding producer and admits only `source_pts`/`source_frame`; ingress for a source domain without recorded deterministic provenance is downgraded. |
| source media immutable | MET | No production module writes, renames or deletes source bytes; the only writes are to generated evidence/render outputs. |
| measurement-first / render-second | MET | The render adapter admits only named synthetic fixture bytes, attributes the artifact by the bytes actually written, and re-measures on verify. |
| separate independent verifier | MET | `verify.py` computes independence from exact entry-point identity; same-path and self-naming producers fail closed. |
| technical and editorial QC distinct | MET | `qc_scope` is a closed enum; editorial scope always returns `BLOCKED`; a technical check must claim `MEASURED`. |
| synthetic human structural testing does not create real editorial authority | MET | `EditorialDecision.real_authority_eligible` requires `principal_kind=='human'`, `fixture_scope is None` and a non-fixture `principal_ref`; a synthetic principal forces a `SYNTHETIC_FIXTURE` plan, which is never export-eligible. |
| no production eligibility from synthetic or merely REAL-scoped structural records | MET | `fixture_attestation` pins `production_eligible:false`/`real_authority_eligible:false` and its scope cannot widen; `render_synthetic`/`SyntheticRenderAdapter` mark outputs `production_eligible:false`; `export_eligible` requires `plan_scope=='REAL'` **and** a resolving `policy_decision_ref` to a pinned non-fixture decision; a REAL-scoped plan without one is not export-eligible. See MINOR-A2. |

## 6. Counterexamples attempted (all recorded, whether rejected or successful)

Every FR row above lists its attack cases; this section names the adversarial attempts and their
outcome. **290 of 291 probes are attacks/negative controls that were correctly rejected by the
authority.** The single successful counterexample is recorded as a reproduced residual.

### 6.1 Correctly rejected (selected high-value falsification attempts)

- **FR-01** forged digest `b*64` against real bytes; non-contiguous forged enumeration; forged time
  base; absent bytes; post-production tamper of `pts_ticks`, `source_bytes_sha256`, and
  `byte_authority.container_path`; cross-container re-point to different **real** bytes; persisted
  artifact with no resolvable bytes; persisted artifact with a false file listing; persisted
  artifact whose digest does not hash its own listed file; artifact facts contradicting the named
  bytes. **All refused.**
- **FR-02** decode-order `PtsTable`; decode-order ordinal basis; reordered-source refinement; a
  hand-forged structurally-eligible sorted enumeration over reordered bytes; unsupported `ctts`
  version/zero run/non-covering table; three `elst` forms; non-zero edit-list origin; ambiguous
  multi-video selector; `soun` selector; 14 authoritative-predicate type/bound tampers. **All refused.**
- **FR-03** tail with no `extent_state`/`tail_measurement_ref`/`byte_authority`, unadmitted
  `extent_state`, moved tail end, or flipped duration consistency. **All refused.**
- **FR-04** forged `exact` with `piecewise`/empty params; `1/2` scale landing on integers; `2/1`
  scale with forged zero residual; identity over a non-uniform sample with forged zero residual;
  caller-declared `exactness`; `method='exact'`. **All refused.**
- **FR-05** 18 malformed scalar/container ingress forms (the M-8 attack family including Cold
  list/dict enum shapes and bool endpoints). **All deterministic rejections, no exception.**
- **FR-06** same-path producer/verifier; verifier naming itself as producer; contradictory
  identities; missing runtime identity; forged `named_input_digest`; absent named input; observation
  self-identity failure; contradictory summary boolean; wrong subject; wrong stream; contract
  mismatch (non-repo cwd). **All fail closed.**
- **FR-07** wrong SHA; `UNBOUND`; fake caller pass count; unbound/wrong attempt; absent manifest;
  absent measurement; absent resource evidence; B2 pair over a different candidate; manifest with
  failures / no inventory / tampered digest / incomplete inventory / impossible pass arithmetic;
  one-sided tampered measurement digest; tampered report subjects; ceiling breach; vacuous resource
  record. **All blocked on a named axis.**
- **FR-08** digest mismatch / unresolvable path / malformed entry; inventory omission; content
  mutation. **All detected.**
- **FR-09** second acquire on a live lease; live owner; fresh unreadable lock; ceiling breaches
  hidden behind a null failure verdict; vacuous record. **All blocked** (the vacuous record is
  caught by the substance recomputation, not by the consistency predicate).
- **FR-10** undeclared refinement property; `binding_eligible:true`; technical QC `PASS` without an
  attestation ref; manifest missing required keys; any schema extending a canonical vocabulary.
  **All rejected.**
- **FR-11** post-construction mutation of the emitted record; in-place mutation of the frozen
  internal record; non-binding refinement pinned; key/`refinement_id` mismatch; decision/subject
  mismatch; model principal; non-digest and mismatched supersession; REAL plan + synthetic
  principal; REAL plan with a missing/mismatched source link; REAL scope without a resolving policy
  ref; fixture-prefixed policy ref. **All refused.**
- **FR-12** numerically equal cross-domain intervals with no mapping / wrong-hop mapping /
  reconstruction mapping / recomputed-unverified mapping / hostile mapping object. **All refused.**
- **FR-13** overlapping same-track placements (direct and via `new_revision`); non-comparable
  domains on one track. **All refused.**
- **FR-14** one-verified-plus-one-unverified support; byte-authority-stripped support; cross-byte
  support; no refs; editorial scope; no attestation; disagreeing attestation; non-MEASURED
  technical class. **All blocked.**
- **FR-15** production-scoped plan; non-fixture source bytes; tampered rendered bytes; unknown A.6
  id; partial A.7 record; contradicting mapping. **All refused.**

### 6.2 Successful counterexample — reproduced residual (disclosed)

**Fabricated, internally consistent run manifest is claimable.** I constructed a manifest with
`runmanifest.build_run_manifest(... tool_runtime_observations={'modules_executed':47,'tests_passed':47} ...)`
(so the load-bearing inventory is genuinely recompute-consistent against the real tree), persisted
it, and called `build_receipt(..., passed=47)`:

```
NOTE  FR-07.RESIDUAL_fabricated_internally_consistent_manifest  claimable=True blocked_by=None errors=[]
```

Reproduction: `probe_fr07_08_09_10.py` → assertion
`FR-07.fabricated_manifest_residual_characterised`. This matches the gen-2 freeze's own BLOCKER-5
statement ("**characterised residual, NOT closed**"). No authority is widened by it: the manifest
lives in the run's own evidence directory, i.e. the same write trust level as the receipt and the
`docs/gate3/**` tree, and `build_receipt`'s own `provenance_scope` field records
`"structural-content-addressed (NOT cryptographic non-forgeability)"`. I report it as **MAJOR-A2**
(MINOR on strict reading) rather than a blocker because the governing contract requires
*attribution*, not signature.

### 6.3 MINOR-1 — I tried and could not falsify a false-authority outcome

I attempted to make a reordered (B-frame) source produce a binding record with a wrong presentation
enumeration. It cannot: `PtsTable` refuses the decode-order sequence, `verified_measurement_artifact`
refuses it as `MEASUREMENT_ARTIFACT_PTS_NOT_MONOTONIC`, and `refine` refuses the sorted table as
`ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES`. The implementation is **fail-closed**, not false-green.

## 7. Findings

### 7.1 MAJOR-A1 — the shipped receipt CLI cannot reach a claimable receipt against the shipped runner's manifest

**Governing authority:** contract §4 FR-07 ("receipt consumes exact persisted run manifest for exact
selected candidate/attempt"), §10 ("durable manifest/receipt/provenance artifacts exist"), §4 FR-15
(full chain executes through receipt). Affected file per FR-07: `scripts/make-gate3-receipt.py`.

**Minimal reproduction** (isolated to the attempt-identity seam; the manifest is the honest one my
probe persists, with `attempt_id='certA-receipt-attempt'`):

```
$ python3 scripts/make-gate3-receipt.py \
    --candidate-sha a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932 --passed 1 \
    --evidence-dir <work> --run-manifest <work>/run-manifest.json
exit=1 claimable=False blocked_by=CANDIDATE_IDENTITY_UNBOUND
errors=['RUN_MANIFEST_ATTEMPT_ID_NOT_BOUND_TO_EXPECTED_VERIFIER_ATTEMPT']
```

`make-gate3-receipt.py` hardcodes `attempt_id='receipt-attempt'` for its own refinement and
verifier run and `expected_verifier_attempt_id='receipt-attempt'`, while
`scripts/run-gate3-suite.sh` persists a manifest whose `attempt_id` is a freshly generated
per-execution identity. `receipt.manifest_identity_errors` therefore requires
`manifest['attempt_id'] == expected_verifier_attempt_id` and always fails for the shipped
runner+CLI combination. This is **over-conservative, never authority-widening**: no unauthorized
claim becomes claimable, and the library-level honest path **is** claimable (probe:
`FR-07.honest_chain_is_claimable` → `claimable=True`, `blocked_by=None`, `evidence_errors=[]`; also
asserted by existing positive controls in `test_receipt.py`, `test_gen2_r7_integration_seams.py`,
`test_fx_fr07_manifest_completeness.py`, `test_fr09_resource_recovery.py`).

**Suggested minimal fix (not applied — this lane is read-only):** add an
`--expected-verifier-attempt-id` option (default: the manifest's `attempt_id` when present, else the
CLI's own minted attempt) and pass the module count for `--passed`, so the shipped entry point can
demonstrate the positive binding the contract's §10 artifact list implies.

### 7.2 MAJOR-A2 — fabricated internally consistent run manifest is claimable (disclosed residual)

**Governing authority:** contract §4 FR-07 acceptance ("fake pass count … block claimability").
**Minimal reproduction:** §6.2. Self-reported pass counts that are internally consistent with a
forged manifest are not distinguishable inside `receipt.py`, because `run-gate3-suite.sh` persists
no per-module execution record and the manifest is untrusted-but-unattributable beyond its own
structure. The freeze artifact discloses this as BLOCKER-5 "characterised residual, NOT closed", and
`build_receipt` labels its provenance `"structural-content-addressed (NOT cryptographic
non-forgeability)"`. Under the contract's stated threat model (local/synthetic, one root-reserved
writer, no network) this is not load-bearing. **Strict reading:** if FR-07's "fake pass count" clause
is read to include a forged manifest, that one clause is not satisfied. I record it as MAJOR and
explicitly note the strict-reading alternative; it does not change my verdict because it grants no
production, export or promotion authority.

### 7.3 MINOR-A1 — reordered presentation enumeration (MINOR-1) is a real but non-load-bearing gap

**Governing authority:** contract §2 T2/T8; contract §4 FR-02 ("unsupported `ctts` … fail closed
unless deterministic support is implemented"). `container.parse_iso_bmff_timing` emits
`pts_ticks` = composition PTS in **decode/sample order** and `presentation_pts_ticks` = sorted. The
field the whole binding chain consumes as "the retained presentation enumeration" is therefore not
presentation-ordered for genuinely reordered media, so no binding-eligible record can be produced
for such media (`ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES`), and
`verified_measurement_artifact` refuses the canonical artifact
(`MEASUREMENT_ARTIFACT_PTS_NOT_MONOTONIC`).

**Is it load-bearing for any FR?** I judge **no**, for these reasons, each of which I verified:
1. FR-02 explicitly permits fail-closed behaviour for unsupported composition timing, and the
   failure is named and deterministic;
2. T2 is not violated — no incorrect ordinal is ever produced, because the non-monotonic
   enumeration is rejected before any ordinal is derived;
3. T8's requirement remains enforceable and is exercised positively on composition-offset streams
   whose presentation order is representable (probe `T8.binding_source_frame_record_carries_re_measured_dts_evidence`);
4. no FR requires B-frame/reordered-source refinement.

It would become load-bearing if a later FR or the runtime matrix required refinement of reordered
sources; then the fix is to make the canonical measurement emit a presentation-ordered enumeration
in the field the chain consumes (and to re-author the frozen `test_fr02_presentation_ordinal.py:281`
assertion, as the expectedFailure note itself warns). This is consistent with the freeze's decision
to record MINOR-1 rather than patch it.

### 7.4 MINOR-A2 — REAL scope and "real human" editorial authority are self-declared

**Governing authority:** contract §2 ("synthetic human structural testing does not create real
editorial authority"; "no production eligibility from synthetic or merely REAL-scoped structural
records"), §4 FR-11.

`EditPlanRevision.real_authority_eligible` is a pure function of the caller-declared
`plan_scope=='REAL'`, and `export_eligible` requires a `policy_decision_ref` string that keys a
pinned `EditorialDecision` whose `real_authority_eligible` is itself computed from caller-declared
`principal_kind=='human'` + a non-fixture `principal_ref`. No synthetic path reaches it (a synthetic
principal forces `SYNTHETIC_FIXTURE`, which is never export-eligible), so no synthetic or
merely-REAL-scoped structural record *derived from synthetic data* gains production authority. I
confirmed the negative direction by probe. The residual is that Gate-3 holds no independently
verifiable real-human/policy artifact, so the REAL boundary rests on caller honesty. This is a
gate-scope limitation rather than an authority-widening defect, and it is contained by the fact that
Gate-3 has no real-media authority at all.

### 7.5 MINOR-B1 — MINOR-3 reproduced: the mandatory forbidden-gate check is AST-shallow

`verify.py` enforces `gate3_does_not_import_other_gates` solely through
`gate_guard.find_forbidden_gate_imports`, which walks `ast.Import`/`ast.ImportFrom`. I reproduced
that an `importlib.import_module('gate0.util')` / `__import__('gate2.x')` dependency is invisible to
it while plain imports are caught:

```
NOTE  MINOR-3.replication  static findings=['…/static.py: import gate0.util',
     '…/static.py: from gate2.x import'] dynamic findings=[]
```

This is a detection-completeness gap in a guard helper, not an authority-widening defect: no such
dynamic import exists anywhere in `src/gate3` (I scanned the tree), and the guard still fails closed
on a non-repository cwd. Marked out of scope by the freeze; recorded as MINOR.

### 7.6 MINOR-B2 — tail refinement is refused through the persisted-measurement-artifact route

`refine()` refuses a tail request unless a `container_path` is supplied
(`TAIL_REQUIRES_MEASURED_CONTAINER`), so the FR-01 "verified persisted measurement artifact"
disjunct cannot produce a binding tail. This is fail-closed and consistent with FR-03's requirement
for admissible measured end-boundary evidence; recorded so that a future persisted-artifact tail
path is a deliberate decision rather than an accident.

## 8. `unittest.expectedFailure` markers (MINOR-1, MINOR-3) — my own judgment

There are exactly two `@unittest.expectedFailure` markers and one conditional skip; I did not defer
to the freeze artifact's framing.

- `test_gen2_r7_integration_seams.Minor1ReorderedPresentationEnumeration.test_minor1_decode_order_composition_pts_cannot_be_the_retained_presentation_enumeration`
  (MINOR-1). **Not load-bearing for any FR**, by the four reasons in §7.3. The frozen companion
  control `test_minor1_reordered_refinement_is_fail_safe_with_a_named_blocker_not_a_false_green`
  passes and the inverted-artifact assertion `test_minor1_reordered_measurement_artifact_is_refused_by_its_own_admissibility_predicate`
  passes, so the fail-safe behaviour is permanently gated while the coverage gap is documented. If
  this marker ever XPASSes the suite will report an unexpected success and force removal, which is
  the correct failure mode.
- `test_gen2_r7_integration_seams.Minor3GateGuardScope.test_minor3_dynamic_forbidden_gate_import_is_not_detected`
  (MINOR-3). **Not load-bearing** for any FR: the contract's mandatory check is about the actual
  dependency graph, and no dynamic cross-gate import exists in the tree. The enforced static check
  `gate3_does_not_import_other_gates` currently returns PASS on the real sources. Recorded as
  MINOR-B1.

I ran both directly: each reports `x` / `OK (expected failures=1)`, i.e. they fail exactly as
documented, and each has a passing companion control.

## 9. Evidence-class discipline and synthetic-vs-real boundaries (independent check)

- The five canonical classes appear **exactly** as `MEASURED, MATCHED, VISUALLY_OBSERVED,
  AUDIO_OBSERVED, EDITORIAL_INFERENCE` in every schema that enumerates an evidence class, with no
  additions and no contradiction of `CANONICAL_VOCABULARIES` (contract §3).
- `NOT_OBSERVED` is a status value only (`assertion_status`) and a list marker on attestations; it is
  **not** a member of any `evidence_class` enum and **not** a member of `edit_qc_status`, matching
  Appendix A's explicit "NOT_OBSERVED is **not** a value" note.
- No synthetic or merely REAL-scoped structural record gains production/export authority:
  `fixture_attestation` pins both flags false and its scope cannot widen; rendered artifacts are
  `production_eligible:false`; a `SYNTHETIC_FIXTURE` plan is never `real_authority_eligible` or
  `export_eligible`; `REAL` scope alone is not export authorization.
- The `NOT_OBSERVED` arrays on the verifier attestation, fixture attestation, receipt and run
  manifest explicitly enumerate real-media / provider / model / editorial non-observations.

## 10. `NOT_OBSERVED` (including the effective child model identity)

- **Effective child model identity and reasoning effort: NOT_OBSERVED.** I am a fresh agent inside
  this session and was given no supported runtime/config/metadata surface from which to read my own
  effective model or reasoning effort. I therefore cannot certify that this lane ran as
  `gpt-5.6-luna` at reasoning effort `medium` (repository `AGENTS.md` rule 21). This is a
  process-compliance observation for the root, not a defect in the certified tree.
- `RT-01`–`RT-04`: **NOT executed** — not authorized and explicitly outside static certification.
  No runtime evidence of any kind exists in this lane.
- Protected/archive media, real-media editing/export, provider/cloud inference, model download or
  change: **NOT_OBSERVED / not performed.**
- Real human editorial authority: **NOT_OBSERVED** — every decision in evidence is a synthetic
  fixture.
- Local FFmpeg/ffprobe agreement and target-Mac runtime equivalence: **NOT_OBSERVED** — no external
  tool was invoked; all measurement is the in-repo ISO-BMFF parser against synthetic in-repo bytes.
- `docs/gate3/**`: the runner/CLI generated it as untracked state during §4; I recorded its output
  and then removed the tree so that only this memo and my probe scripts are committed. The manifest
  bytes and their sha256 are recorded above but no longer exist on disk.
- Maturity/promotion/export/Gate promotion: **not claimed**; this artifact is static evidence only.

## 11. Non-claims and scope

This memo is a static authority/spec compliance certification of the exact tree at
`a4fb19f4…` (production bytes identical at the lane tip `5cb60cf…`). It is not runtime
certification, not an adversarial false-GREEN certification, not an integration/completeness
certification, and not a Gate, maturity, production, export or real-media authorization. It creates
no authority and promotes nothing.

## 12. Lane artifacts

```
docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2-certification-2/lane-A/
  AUTHORITY_SPEC_CERTIFICATION.md              this memo
  probe_fr01_02_03_source_authority.py         64 probes, FR-01/02/03
  probe_fr04_05_11_12_13.py                    71 probes, FR-04/05/11/12/13
  probe_fr06_14_15.py                          39 probes, FR-06/14/15
  probe_fr07_08_09_10.py                       82 probes, FR-07/08/09/10 + evidence-class discipline
  probe_t_invariants_and_boundaries.py         35 probes, T1/T3-T9/T11 + boundaries + MINOR-3
```

Re-run all probes from the repository root:
`for p in probe_*.py; do PYTHONPATH=src python3 <lane-A>/$p; done`
Expected: `exit 0`, `291 probes, 291 PASS, 0 FAIL`.
