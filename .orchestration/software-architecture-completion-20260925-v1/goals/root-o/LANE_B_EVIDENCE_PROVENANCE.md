# LANE B — EVIDENCE / PROVENANCE (Root-O COLD falsification)

LANE_ID: LANE_B_EVIDENCE_PROVENANCE
REVIEW-ONLY. No product/test/schema/config/script path was modified. This memo is the only file written.
Fresh context: I did not author Roots I–N and did not read any prior Root-N chat transcript.

## SUBJECT_SHA

`458960a855800ff915a7ab26f7f511f6dcfbf557` (verified `git rev-parse HEAD` in worktree
`/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o`,
branch `execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer`, tree clean at read time).

## REFS/BLOBS VERIFIED

| Item | Expected | Observed | Result |
|---|---|---|---|
| Launcher (commit `ceae63b3d14ff8b0e6204aa8ee1d8e228293b6b9`, path `docs/handoffs/software-architecture-completion-20260925-v1/prompts/ROOT_O_COLD_FINAL_SOFTWARE_CLOSURE_LAUNCHER.md`) | readable | `git show` returned full text; file blob = `3ae9bdac33b3c632fb9fd8d96bc3d9b79b678f8f` (the launch text names `ceae63b3…`, which is the **commit**, not the file blob — content verified directly) | OK |
| Master design blob at `2527dfb91b80ddd3138ecff14f3bf375c84380b8` | `bd82a8a878ff28771ff57f98ad617655869c1df7` | `bd82a8a878ff28771ff57f98ad617655869c1df7` (`git hash-object` of the shown file) | EXACT |
| Root-N normalized evidence head | `d9533a4f1998717984f5cb1e46e6259da54ec2ef` | commit resolves; `handoff.json`=`e10effb716adb5b461cfccb492460fb7cc9ecdae`, `VERIFICATION_LEDGER.json`=`9523a8c18c0230072f032b951d0f4da01c2bc9fe`, `PROBLEMS.json`=`65c70ff2f0442359561d2eb38002b0fc56450739`, `MERGE_CHECKPOINTS.json`=`d7e6cd0af98a456aa2867f07cb8107549e420fd7`, `REPAIR_EVIDENCE.json`=`ec2e1b4d194654b7b06342a4b68c115f056cdc39`, `CONTEXT.md`=`c7010b6c53ede953eae027625d89319e908bbb84` | EXACT (all six) |

Command: `git rev-parse "d9533a4f1998717984f5cb1e46e6259da54ec2ef:.orchestration/.../root-n/<file>"` for each of the six files.

## COMMANDS

All commands run with cwd = the Root-O worktree above. Product bytes were never written; probes wrote only to OS temp dirs.

```bash
# C1 — environment identity
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -V          # Python 3.14.7
/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -V    # Python 3.11.9

# C2 — targeted Gate-3 evidence/provenance surfaces (NOT the whole tree)
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib \
 tests/gate3/test_third_continuation_falsification.py \
 tests/gate3/test_receipt_attestation_digest_binding.py \
 tests/gate3/test_aprime_honest_path.py \
 tests/gate3/test_aprime_subject_identity_falsification.py \
 tests/gate3/test_aprime_byte_authority_falsification.py \
 tests/gate3/test_qc_observed_evidence_ref_binding.py \
 tests/gate3/test_interval_and_subject_set_binding.py \
 tests/gate3/test_receipt_binding_falsification.py \
 tests/gate3/test_receipt_authoritative_subject_binding.py \
 tests/gate3/test_admission_type_hardening.py -q -p no:cacheprovider
# OBSERVED: 659 passed in 20.57s

# C3 — static sweeps (no execution)
grep -rn --include='*.py' -E 'evidence_class' src/ experiments/ scripts/
grep -rn --include='*.py' -E 'resolve_origin|traverse_origins|_ORIGIN_FIELD_CANDIDATES' .
grep -rn --include='*.py' '_origin_resolver|_admitted_mapping_digests' src/ tests/
grep -rn --include='*.py' 'build_run_manifest|policy_decision_refs' src/ scripts/ tests/
grep -rn --include='*.py' -E 'def verify_receipt|verify_receipt\(' src/ scripts/ experiments/ tests/   # (no output)

# C4 — adversarial probes (heredoc, PYTHONPATH=src, no repo writes); see REPRODUCTION
```

All `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python - <<'PY' … PY` probes below are read-only.

## STATIC EVIDENCE

### S1 — Taxonomy is one five-member vocabulary (no 6th class, no alias, NOT_OBSERVED never a class)
* `src/gate3/ingress.py:13` `CANONICAL_EVIDENCE_CLASSES=("MEASURED","MATCHED","VISUALLY_OBSERVED","AUDIO_OBSERVED","EDITORIAL_INFERENCE")`
* `src/gate0/labels.py:15-21` identical frozenset; `:23-25` names `NOT_OBSERVED_STATUS`; `:44` refusal message
* `src/gate1/types.py:34-39` `EvidenceClass` = the five; `:27-31` `AssertionStatus.NOT_OBSERVED` is a **different enum**
* `src/gate2/contracts.py:15-19` `EvidenceClass` = the five; `:22-24` `Availability(OBSERVED|NOT_OBSERVED)` is a **separate type**
* `src/vip_fvs/pilot_report.py:11` `EVIDENCE_CLASSES` = the five
* `src/gate3/qc.py:89` refuses any check class outside the five
* Sweep result: only `MEASURED`(7), `MATCHED`(4), `EDITORIAL_INFERENCE`(2) are ever *assigned* in `src/`; no 6th token; no schema `evidence_class` constraint admits `NOT_OBSERVED` (all schema constraints are `enum[5]`, `const MEASURED/MATCHED/EDITORIAL_INFERENCE`, `$ref $defs/evidenceClass`, or `type:null`).

### S2 — NOT_OBSERVED is modelled as status, and the status/class combination is refused (Gate-2)
`src/gate2/contracts.py:221-226` refuses a `NOT_OBSERVED` row that carries an evidence class or an assertion flag; `:228` requires `is_assertion == (evidence_class is not None)`.

### S3 — Measured-vs-matched authority is kind-separated
* `src/gate3/refinement.py:240` `is_structurally_eligible` requires `evidence_class == "MEASURED"`; `:353` `is_binding_eligible` adds byte re-measurement.
* `src/gate3/receipt.py:659-662` receipt subject authority refuses anything whose class is not exactly `MEASURED` (so MATCHED never reaches refinement-interval authority).
* `src/gate3/authority.py:170-181` distinct evidence projections per record kind (`_REFINEMENT_EVIDENCE_FIELDS` vs `_MATCHED_EVIDENCE_FIELDS`).

### S4 — Attestation carries its identities (recorded, and re-derived by the consumer)
`src/gate3/authority.py:182-243` (`_ATTESTATION_EVIDENCE_FIELDS`, observations over sorted keys); `src/gate3/receipt.py:347-392` (`verify_verifier_report` re-measures named bytes, PTS endpoints, stream, attempt, subject set, declared digest).

### S5 — Run-level custody IS recorded
`src/gate3/runmanifest.py:159` records `run_id/attempt_id/idempotency_key/input_revision_refs/policy_decision_refs/profile_config_digests/tool_runtime_observations/output_artifact_digests/failures/resource_evidence_ref/NOT_OBSERVED`. `receipt.py:456-500` binds the claimed `candidate_sha` to `manifest.input_revision_refs` and refuses the idempotency label as a revision.

### S6 — Editorial/inference boundary
`src/gate3/editorial.py:12-27` principal must be human/SYNTHETIC_HUMAN, rationale mandatory, fixture prefixes cannot confer authority, `principal_authority_evidence` is explicitly `None` (NOT_OBSERVED), `requested_modification_is_measurement` is `False`; `src/vip_fvs/human_decision.py:114` requires `EDITORIAL_INFERENCE`; `schemas/vip_fvs/human_decision.json:36` pins `const: EDITORIAL_INFERENCE`.

## FINDINGS

Every finding below is reproduced with an exact command and observed output in REPRODUCTION.
No CRITICAL / GOAL_BLOCKING finding was confirmed in this lane.

---

### FINDING B-1 — MATCHED support provenance is supplied *by the record itself*; a fabricated match can reach a technical QC PASS
SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO

`src/gate3/evidence.py:22-54` (`matched_support_authority`) resolves a MATCHED item's authority
through `record["_origin_resolver"]` and `record["_admitted_mapping_digests"]`, and
`src/gate3/evidence.py:155-158` reads **those two keys out of the consumed record**:
`resolver=r.get("_origin_resolver") or {}` / `admitted=r.get("_admitted_mapping_digests") or set()`.
`_resolve` (`evidence.py:9-20`) is a pure mapping lookup — it never re-measures bytes and never checks
that `mapping_artifact_ref` names an existing artifact. The keys are **excluded** from the MATCHED
evidence projection (`authority.py:179-181, 258-264`), so they are invisible to the recomputed
`evidence_digest` that the attestation observation must equal.

Reproduced (PROBE-1/PROBE-4): a MATCHED record whose `mapping_artifact_ref` is
`mapping:/nonexistent/never-written.bin` and whose two `subject_origins` resolve to fabricated digests
is admitted (`Admission(admitted=True, refusal=None)`) and drives `QCReport.status == "PASS"` for
`qc_scope="technical"`; the byte-identical record with those two keys removed — the shape any product
producer actually emits — yields `"BLOCKED"`.

Related kind-admission asymmetry (same family): `gate3.evidence.authoritative_observation_binding`
returns a non-`None` binding for `evidence_class == "MATCHED"` as well as `MEASURED`
(`evidence.py:258-260, 312`), skipping the canonical-subject and interval proofs for the MATCHED
branch. Product callers are safe today only because every caller pre-gates on `MEASURED`
(`receipt.py:660`); a future caller that trusts the primitive's docstring claim
("MATCHED support can never satisfy the refinement proofs", `evidence.py:327-329`) would accept a
MATCHED record as an authoritative observation binding with no interval identity.

Why not load-bearing today: repo-wide sweep shows **no product producer** of
`_origin_resolver` / `_admitted_mapping_digests` (only `tests/gate3/*` construct them;
`src/` has zero hits). Both product QC producers pass a MEASURED refinement
(`src/vip_fvs/coordinator.py:518-521`, `src/gate3/functional_prototype.py:615-620`), so the MATCHED
support branch is unreachable from any product flow at this SHA. If any lane/root later emits MATCHED
support records, this becomes claimability-relevant and should be re-rated GOAL_BLOCKING.

AFFECTED_PATHS: `src/gate3/evidence.py:9-20,22-54,155-158,254-260,312`; `src/gate3/authority.py:100-102,179-181,258-264`; `src/gate3/qc.py:60-80,104-175`; `tests/gate3/test_third_continuation_falsification.py:752-826`, `tests/gate3/test_interval_and_subject_set_binding.py:245-275`, `tests/gate3/test_qc_observed_evidence_ref_binding.py:235-262`

---

### FINDING B-2 — Gate-0's "identifiers are not content digests" invariant is unenforced (digest is a valid opaque id)
SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO

`src/gate0/identity.py:3` states "Identifiers are deliberately not content digests."
`src/gate0/identity.py:15` `OPAQUE_ID_PATTERN = r"^[a-z0-9][a-z0-9_-]{0,127}$"` — the lowercase-hex
digest alphabet is a subset, so `validate_opaque_id(<sha256>)` succeeds (PROBE-5:
`validate_digest("a"*64)=True`, `validate_opaque_id("a"*64)=True`).

`schema`-level: `schemas/gate0/source_manifest.json` `$defs/id` = `^[a-z0-9][a-z0-9_-]{0,127}$` is used
for `occurrence_id`, **`revision_id`** and `content_id`, while `content_digest` alone uses
`$defs/digest` = `^[a-f0-9]{64}$`. The contract validator's id gate is the same pattern
(`src/gate0/contracts/validator.py:37` `_ID`, `:87-90` `_id`, applied at `:208`
`revision_tuple = tuple(_id(v, "revision_id") …)`), so a content digest can be recorded as a
`revision_id` with **no refusal at any validation layer**, after which the discovery-policy
`revision_scope` equality check (`validator.py:209-211`) simply matches on the digest string.
Two distinct source occurrences carrying identical bytes would then share one revision identity.

Why not load-bearing today: no producer or config at this SHA writes a digest-shaped `revision_id`
(grep for `"revision_id": "<64-hex>"` in `config/`, `schemas/`, `.orchestration/` → no hits);
Gate-0 revision ids are configuration/fixture-supplied.

AFFECTED_PATHS: `src/gate0/identity.py:1-5,15-18,31-39`; `src/gate0/contracts/validator.py:37-38,87-95,201-211`; `schemas/gate0/source_manifest.json` (`$defs/id`, `$defs/digest`, payload `revision_id`/`content_id`/`content_digest`)

---

### FINDING B-3 — Run-manifest provenance fields are unvalidated free text, and the product producer fills one with a foreign identity
SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO

`src/gate3/runmanifest.py:146-161` (`build_run_manifest`) `list()`-ifies `input_revision_refs`,
`policy_decision_refs`, `profile_config_digests` with **no shape, domain or referent validation**.
No receipt axis reads `policy_decision_refs` (`grep -n policy src/gate3/receipt.py` → only a
docstring word at `:529`; `manifest_identity_errors` at `:456-499` and `suite_completeness_errors` at
`:393-455` never consult it). The Gate-3 product producer supplies a **refinement subject id** as the
policy-decision reference: `src/gate3/functional_prototype.py:849`
`policy_decision_refs=[rec["refinement_id"]]`.

So the field AGENTS.md item 10 calls "applicable policy" is recorded as an unvalidated string whose
only product-populated value is a different typed domain, and nothing (identity, inventory, suite or
receipt-claimability gate) detects it. This is a custody gap, not a false claim generator: the
prototype is a diagnostic harness (`functional_prototype.py:1053-1064` prints
`receipt_claimable`/`receipt_blocked_by`), and policy authorization for Gate-0/Gate-1 is enforced by
its own policy envelope, not by this field.

AFFECTED_PATHS: `src/gate3/runmanifest.py:146-161`; `src/gate3/receipt.py:393-499`; `src/gate3/functional_prototype.py:847-857`; `tests/gate3/test_gate3_runmanifest_inventory.py:243` (empty policy refs accepted)

---

### FINDING B-4 — Producer refusal records are labelled `evidence_class: "MEASURED"` although byte authority was refused
SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO

`src/gate3/refinement.py:395-420` (`_non_binding_record`) persists
`"evidence_class":"MEASURED"` alongside `"blocked": <reason>`,
`"produced_by_gate3_refinement_attempt": False`, `"binding_eligible": False`. It is a **real producer
output**: `refine()` returns it for a refused requested interval (`:438-445`) and for a refused byte
authority (`:470-476`), i.e. exactly the case where the caller-declared digest contradicts the named
bytes (`tests/gate3/test_aprime_byte_authority_falsification.py:495-510` asserts
`blocked == "SOURCE_DIGEST_DOES_NOT_MATCH_NAMED_BYTES"`).

The class label therefore asserts a measured class for a measurement that was refused. I verified
that **every current authority predicate refuses such a record**, so no unsound claim materializes:
`is_structurally_eligible` returns `False` (guarded by `produced_by_gate3_refinement_attempt` at
`refinement.py:239`), `is_binding_eligible` returns `False`, and receipt subject authority refuses it
with `SUBJECT_AUTHORITY_INVALID` (`tests/gate3/test_receipt_authoritative_subject_binding.py:666`).
The residual risk is label-level: several consumer gates test `evidence_class == "MEASURED"` as a
gate (`src/vip_fvs/real_source_service.py:415`, `src/vip_fvs/real_preview_receipt.py:216`,
`src/vip_fvs/review_bundle.py:181`); each is currently preceded by a binding/status check, so a future
consumer reading the class alone could mis-classify a refusal as a measurement.

AFFECTED_PATHS: `src/gate3/refinement.py:239-240,353-355,395-420,438-445,470-476`; `src/vip_fvs/real_source_service.py:404-415`; `src/vip_fvs/review_bundle.py:179-181`

---

### FINDING B-5 — The declared-origin resolution/traversal provenance protocol is dead code, and it violates its own module invariant
SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO

`src/gate3/authority.py:100-159` defines `_ORIGIN_FIELD_CANDIDATES`, `resolve_origin`,
`traverse_origins`, `ORIGIN_DEPTH_BOUND`, `TERMINAL_ORIGIN_KINDS`. A repo-wide grep
(`grep -rn -E 'resolve_origin|traverse_origins' .` excluding `.git`) returns **only the definitions
themselves** plus a stale `__pycache__` artifact — no caller in `src/`, `experiments/`, `scripts/`,
`tests/`, `docs/`, `schemas/` or `.orchestration/`. The Spec §5.4–§7.3 origin-resolution and bounded
origin-traversal protocol is therefore never exercised; live binding is done by the kind-specific
predicates in `evidence.py`/`refinement.py` instead.

`resolve_origin` also contradicts the module's own stated invariant (":10 this module never calls a
caller-supplied method") by doing `resolver.get((kind, ref)) if hasattr(resolver, "get") else None`
at `:125` — an arbitrary caller object exposing `get` is invoked. Because the function has no caller,
this is unreachable and cannot be exploited at this SHA; `evidence.py:9-20` already implements the
safe variant (requires a real `Mapping`) for the live path.

AFFECTED_PATHS: `src/gate3/authority.py:10,100-102,117-128,131-159`

---

### FINDING B-6 — The Gate-3 receipt is not digest-bound to itself and has no in-tree re-verifier
SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO

`src/gate3/receipt.py:849-932` `build_receipt` emits a plain JSON report. It records digests of its
*inputs* (`verifier_report_digest`, `container_measurement_digest`, `resource_evidence_digest`,
`module_execution_digest`, `discriminating_report_digest`) and binds `candidate_sha` only through the
persisted run manifest (`:456-499`), but it carries no self-digest and no signature, and
`grep -rn -E 'def verify_receipt|verify_receipt\(' src/ scripts/ experiments/ tests/` returns **no
output**: nothing in the tree re-validates a persisted `receipt.json`. A persisted receipt can
therefore be edited (e.g. flipping `m3_would_be_claimable` at `:929`) without any in-tree detection.

This is an explicitly disclaimed boundary rather than a hidden defect: the receipt itself declares
`"provenance_scope":"structural-content-addressed (NOT cryptographic non-forgeability)"` and
`"promotion_requires":"explicit owner promotion record referencing this run"` (`:929`), and no
consumer treats the receipt file as promotion authority. Cryptographic binding is outside the current
local/synthetic charter.

AFFECTED_PATHS: `src/gate3/receipt.py:849-932` (esp. `:456-499`, `:916-929`); `src/vip_fvs/coordinator.py:385-388,645-659`

---

### FINDING B-7 — `vip_fvs.pilot_report` defaults an unobserved row to `evidence_class="MEASURED"`
SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO

`src/vip_fvs/pilot_report.py:60` `def observation(metric_id, value=None, *, …, evidence_class: str = "MEASURED", status=None, …)`
and `:61` force `status=NOT_OBSERVED` when `value is None`; `:86-87` repeat the same default for a
bare mapping/scalar row. `Observation.__post_init__` (`:43-53`) only requires the class to be one of
the five, so the pair (`evidence_class=MEASURED`, `status=NOT_OBSERVED`, `value=None`) is admitted —
the exact combination `src/gate2/contracts.py:221-226` refuses for a measurement row.

Reproduced (PROBE-3): `m.observation("latency_p95").to_dict()` →
`{'metric_id': 'latency_p95', 'value': None, 'unit': None, 'evidence_class': 'MEASURED', 'status': 'NOT_OBSERVED'}`.
So the default path labels a never-observed metric with a MEASURED class.

Why not load-bearing today: `build_pilot_report` has **no product caller** (repo-wide grep: only
`tests/vip_fvs/unit/test_pilot_report.py`), and the envelope is `export_eligible = False`
(`:70`) with `scope = LOCAL_SYNTHETIC_ONLY` and explicit `non_claims` (`:15`). It is a latent
inconsistency with the repo-wide status/class rule.

AFFECTED_PATHS: `src/vip_fvs/pilot_report.py:11-15,34-61,63-91`; contrast `src/gate2/contracts.py:221-228`

## SEVERITY

| Finding | Severity | LOAD_BEARING |
|---|---|---|
| B-1 MATCHED support provenance is record-self-declared; fabricated match → technical QC PASS | MATERIAL_NONBLOCKING | NO |
| B-2 Gate-0 opaque-id pattern admits content digests (`revision_id`) | MATERIAL_NONBLOCKING | NO |
| B-3 Run-manifest `policy_decision_refs` unvalidated; product fills it with a refinement id | MATERIAL_NONBLOCKING | NO |
| B-4 Refusal records labelled `evidence_class="MEASURED"` | MATERIAL_NONBLOCKING | NO |
| B-5 Declared-origin resolve/traverse protocol is dead; `resolve_origin` calls a caller method | MATERIAL_NONBLOCKING | NO |
| B-6 Receipt has no self-digest and no in-tree re-verifier (disclaimed by `provenance_scope`) | MATERIAL_NONBLOCKING | NO |
| B-7 `pilot_report.observation` default class `MEASURED` for a NOT_OBSERVED row | MATERIAL_NONBLOCKING | NO |

No CRITICAL, GOAL_BLOCKING, or DEFERRED_EMPIRICAL finding. No finding invalidates the canonical
evidence taxonomy, the measured/matched/inferred separation, or any currently materialized claim.

## LOAD_BEARING = YES|NO

NO (overall). No Lane-B finding is load-bearing under the current charter: each is either (a)
unreachable from any product producer at this SHA (B-1, B-5), (b) a latent validator/label gap with no
current producer and no consumer gate (B-2, B-4, B-7), (c) an unvalidated field no gate consumes (B-3),
or (d) an explicitly self-disclaimed boundary (B-6).

## AFFECTED_PATHS

* `src/gate3/evidence.py`
* `src/gate3/authority.py`
* `src/gate3/qc.py`
* `src/gate3/receipt.py`
* `src/gate3/refinement.py`
* `src/gate3/runmanifest.py`
* `src/gate3/ingress.py`
* `src/gate3/functional_prototype.py`
* `src/gate0/identity.py`
* `src/gate0/contracts/validator.py`
* `src/gate0/labels.py`
* `src/gate1/types.py`
* `src/gate2/contracts.py`
* `src/vip_fvs/pilot_report.py`, `src/vip_fvs/review_bundle.py`, `src/vip_fvs/real_source_service.py`, `src/vip_fvs/coordinator.py`
* `schemas/gate0/source_manifest.json`
* `tests/gate3/test_third_continuation_falsification.py`, `tests/gate3/test_interval_and_subject_set_binding.py`, `tests/gate3/test_qc_observed_evidence_ref_binding.py`, `tests/gate3/test_aprime_byte_authority_falsification.py`, `tests/gate3/test_receipt_authoritative_subject_binding.py`, `tests/gate3/test_gate3_runmanifest_inventory.py`

No path was modified. `git status --porcelain` showed a clean tree before the memo write; this memo is
the only added file.

## REPRODUCTION

PROBE-1/PROBE-2 (B-1, fabricated MATCHED provenance):
```bash
cd <root-o worktree>
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python - <<'PY'
from gate3 import authority
from gate3.evidence import matched_support_authority
mdig="c"*64
rec={"refinement_id":"ref-forged-1","evidence_class":"MATCHED","method_kind":"deterministic",
 "replay_availability":"replayable","source_content_digest":"a"*64,"stream_index":0,
 "match_relation_ref":"match:forged","mapping_artifact_ref":"mapping:DOES-NOT-EXIST-ANYWHERE",
 "mapping_evidence_digest":mdig,"subjects":["subj-a","subj-b"],"relation":"same-source-interval",
 "coordinate_space_key":"source_pts",
 "subject_origins":[{"kind":authority.ORIGIN_NAMED_BYTES,"ref":"named:fabricated-a"},
                    {"kind":authority.ORIGIN_NAMED_BYTES,"ref":"named:fabricated-b"}],
 "origin":{"kind":authority.ORIGIN_MATCH_RELATION,"ref":"match:forged"},
 "_origin_resolver":{(authority.ORIGIN_NAMED_BYTES,"named:fabricated-a"):"d"*64,
                    (authority.ORIGIN_NAMED_BYTES,"named:fabricated-b"):"e"*64,
                    (authority.ORIGIN_MATCH_RELATION,"match:forged"):"f"*64},
 "_admitted_mapping_digests":{mdig}}
a=matched_support_authority(rec,origin_resolver=rec["_origin_resolver"],
                            admitted_mapping_digests=rec["_admitted_mapping_digests"])
print("PROBE-1 self-declared resolver ->",a.admitted,a.refusal)
rec2={k:v for k,v in rec.items() if k not in ("_origin_resolver","_admitted_mapping_digests")}
a2=matched_support_authority(rec2,origin_resolver={},admitted_mapping_digests=set())
print("PROBE-2 product shape      ->",a2.admitted,a2.refusal)
PY
```
OBSERVED:
```
PROBE-1 self-declared resolver -> True None
PROBE-2 product shape      -> False Refusal(reason='AUTHORITY_ORIGIN_RESOLUTION_FAILED', detail='named:fabricated-a')
```

PROBE-4 (B-1 end-to-end: fabricated match → technical QC PASS). Short form of the executed probe:
build a real container `build_mp4(media_timescale=1000, sample_deltas=[40]*5, ctts_offsets=[0,80,0,80,0])`,
`refine(...,(0,160), source_revision_id="rev-A")`, `build_verifier_attestation_from_re_derivation`,
then retarget its single observation to a MATCHED record (`refinement_id="ref-forged-matched"`,
`mapping_artifact_ref="mapping:/nonexistent/never-written.bin"`, fabricated `subject_origins` +
record-supplied resolver) with `observed_evidence_ref = authority.evidence_digest(RECORD_KIND_MATCHED, record)`
and a rehashed `evidence_digest`; then
`QCReport("qc-1","artifact-1","technical", checks=[{"check":"render_attribution","result":"PASS","evidence_class":"MEASURED"}], supporting_evidence_refs=[rec["refinement_id"]], verifier_attestation=forged, support_records={rec["refinement_id"]: rec}, source_content_digest=<measured sha>)`.
OBSERVED:
```
resolver keys excluded from the evidence projection: True
mapping_artifact_ref target exists: False
MATCHED identity over fabricated origins: e22778630a27e549
QC status WITH record-self-declared resolver keys      : PASS
QC status WITHOUT record-self-declared resolver (product): BLOCKED
QC to_record persisted check row: [{'check': 'render_attribution', 'result': 'PASS', 'evidence_class': 'MEASURED'}]
```

PROBE-3 (B-7):
```bash
PYTHONPATH=src …python - <<'PY'
import importlib.util, sys
spec=importlib.util.spec_from_file_location("pilot_report","src/vip_fvs/pilot_report.py")
m=importlib.util.module_from_spec(spec); sys.modules["pilot_report"]=m; spec.loader.exec_module(m)
print(m.observation("latency_p95").to_dict())
print(m.Observation("m",None,None,"MEASURED","NOT_OBSERVED").to_dict())
PY
```
OBSERVED:
```
{'metric_id': 'latency_p95', 'value': None, 'unit': None, 'evidence_class': 'MEASURED', 'status': 'NOT_OBSERVED'}
{'metric_id': 'm', 'value': None, 'unit': None, 'evidence_class': 'MEASURED', 'status': 'NOT_OBSERVED'}
```
(Loaded by file path because `import vip_fvs.pilot_report` pulls in `vip_fvs/__init__.py` →
`coordinator` → `persistent_local_index`, which needs `PYTHONPATH` to include `experiments/`.)

PROBE-5 (B-2):
```bash
PYTHONPATH=src …python - <<'PY'
from gate0.identity import validate_opaque_id, validate_digest
print(validate_digest("a"*64), validate_opaque_id("a"*64))
PY
```
OBSERVED: `True True`

PROBE-6 (taxonomy + upgrade negative controls, all refuse):
```bash
PYTHONPATH=src …python - <<'PY'
from gate3.ingress import reject_predicate
from gate3.qc import QCReport
from gate0.labels import _required_evidence_class, EvidenceClassError
from gate1.types import EvidenceClass as G1, AssertionStatus
from gate2.contracts import EvidenceClass as G2, Availability, MetricObservation
raw={"assertion_id":"a","source_revision_id":"r","interval_id":"i","stream_index":0,
 "time_domain":"semantic_seconds","origin_description":"d","start":0,"end":10,
 "endpoint_semantics":"half_open","evidence_assertion_refs":[],"producer_attempt_id":"p",
 "evidence_class":"NOT_OBSERVED","producer_kind":"model","invocation_ref":"inv",
 "precision":"semantic-window","assertion_status":"ACTIVE","refinement_eligibility":"NOT_ELIGIBLE"}
print("ingress:",[r for r in reject_predicate(raw) if "EVIDENCE_CLASS" in r])
try: QCReport("q","a","technical",checks=[{"check":"c","result":"PASS","evidence_class":"NOT_OBSERVED"}])
except ValueError as e: print("qc:",e)
try: _required_evidence_class({"evidence_class":"NOT_OBSERVED"})
except EvidenceClassError as e: print("gate0.labels:",str(e)[:60])
try: G1("NOT_OBSERVED")
except ValueError: print("gate1.EvidenceClass: refused; AssertionStatus.NOT_OBSERVED is separate:",
                        AssertionStatus.NOT_OBSERVED.value, "NOT_OBSERVED" in {m.value for m in G1})
try: G2("NOT_OBSERVED")
except ValueError: print("gate2.EvidenceClass: refused; Availability.NOT_OBSERVED:",Availability.NOT_OBSERVED.value)
try:
    MetricObservation("m","s",None,"d","a"*64,"run","att",G2.MEASURED,Availability.NOT_OBSERVED,"gone",
        is_assertion=True,subject_id="s",predicate="p",value_type="number",producer="tool",
        producer_ref="r",input_refs=("i",),input_coverage="all",uncertainty="u",assertion_status="ACTIVE")
    print("gate2 NOT_OBSERVED+MEASURED -> ACCEPTED (DEFECT)")
except ValueError as e: print("gate2 NOT_OBSERVED+MEASURED -> refused:",e)
PY
```
OBSERVED: `ingress: ['EVIDENCE_CLASS_OUTSIDE_CANONICAL_SET']` / `qc: bad evidence class` /
`gate0.labels: unsupported evidence_class …` / `gate1.EvidenceClass: refused; AssertionStatus.NOT_OBSERVED is separate: NOT_OBSERVED False` /
`gate2.EvidenceClass: refused; Availability.NOT_OBSERVED: NOT_OBSERVED` /
`gate2 NOT_OBSERVED+MEASURED -> refused: unobserved measurement rows cannot be assertions`.

PROBE-7 (S3 negative control — relabelling MATCHED as MEASURED mints a different identity and no authority):
```bash
PYTHONPATH=src …python - <<'PY'
from gate3 import authority
from gate3.refinement import is_structurally_eligible, is_binding_eligible
base={"refinement_id":"ref-x","evidence_class":"MATCHED","source_content_digest":"a"*64,"stream_index":0,
 "match_relation_ref":"m","mapping_artifact_ref":"p","mapping_evidence_digest":"c"*64,
 "subjects":["s1","s2"],"relation":"r","coordinate_space_key":"source_pts"}
m=authority.evidence_digest(authority.RECORD_KIND_MATCHED,base)
r=authority.evidence_digest(authority.RECORD_KIND_REFINEMENT,base)
r2=authority.evidence_digest(authority.RECORD_KIND_REFINEMENT,dict(base,evidence_class="MEASURED"))
print(m!=r, r!=r2, is_structurally_eligible(base), is_binding_eligible(base))
PY
```
OBSERVED: `True True False False`

## REJECTED_FALSE_POSITIVES

1. **"A sixth class or an alias of two classes exists."** REJECTED. Only the five strings are ever
   assigned in `src/` (sweep: MEASURED×7, MATCHED×4, EDITORIAL_INFERENCE×2); every class-set literal
   in `src/` and `schemas/` is byte-identical; no schema admits a 6th value.
2. **"NOT_OBSERVED is accepted as an evidence class somewhere."** REJECTED at six independent seams
   (PROBE-6) and in all `schemas/**` `evidence_class` constraints. `NOT_OBSERVED` appears in schemas
   22× but always as a status/field/absent-marker, never inside an `evidence_class` enum or `const`.
3. **"NOT_OBSERVED can be upgraded to MEASURED without new observation."** REJECTED in the
   measurement model: `gate2.contracts.MetricObservation` refuses the combination outright
   ("unobserved measurement rows cannot be assertions"), and `gate2`/`gate3` parse through the
   closed `EvidenceClass`/`Availability` types. (The separate `pilot_report` default is Finding B-7,
   test-only.)
4. **"MATCHED can be relabelled MEASURED and gain measured authority."** REJECTED:
   `is_structurally_eligible` requires `evidence_class == "MEASURED"` and byte re-measurement;
   relabelling changes the recomputed evidence identity (PROBE-7), so the attestation observation's
   `observed_evidence_ref` no longer matches, and the receipt's subject authority refuses non-MEASURED
   kinds (`receipt.py:659-662`).
5. **"An attestation can be replayed for a different interval / subject / revision / byte source."**
   REJECTED by independent reproduction (not merely by trusting the suite): honest
   `refine()`+`build_verifier_attestation_from_re_derivation` pair → `authoritative_subject_errors == []`;
   mutation of the observation to a **different-but-valid** PTS member `(80,160)` or `(0,200)` with a
   rehashed attestation `evidence_digest` → `['SUBJECT_AUTHORITY_INVALID','SUBJECT_AUTHORITY_INTERVAL_MISMATCH']`;
   foreign `subject_ref` → `SUBJECT_AUTHORITY_SUBJECT_MISMATCH`; `rev-A→rev-B` →
   `SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH`; foreign byte digest →
   `SUBJECT_AUTHORITY_SOURCE_DIGEST_MISMATCH`.
6. **"Two distinct sources collapse to one refinement subject identity."** REJECTED:
   `canonical_refinement_id` (`refinement.py:366-392`) preimages on
   `attempt_id:source_revision_id:stream_index:start_ticks:end_ticks:time_domain:<resolved content digest>`
   with exact-type discipline; both the revision id and the resolved content digest are in the
   preimage, so a digest cannot stand in for a revision, and a rewritten interval cannot keep the
   old subject.
7. **"`is_verifier_produced` requiring a truthy `NOT_OBSERVED` field is a defect."** REJECTED as a
   finding: it is odd (an all-observed attestation cannot satisfy it) but the honest producer always
   emits a non-empty non-claim list (`verify.py:145`, `:204`) and the field is a forgery-free
   declaration either way, so it confers no authority.
8. **"QC check `evidence_class` labels are laundered measurements."** REJECTED: the label is
   mandatory boilerplate for `qc_scope="technical"` (`qc.py:90`) and PASS never rests on it — it rests
   on the verifier attestation, the re-measured named bytes and the per-item binding predicates.
   `qc_scope="editorial"` can never PASS (`qc.py:106`).

## DEFERRED_ITEMS

1. **Cryptographic receipt/attestation binding** (signature/HMAC/key management, replay across trust
   domains): out of the current local/synthetic charter and explicitly disclaimed by
   `provenance_scope` (`receipt.py:929`). Not evaluated here; requires a separate
   runtime/security architecture decision.
2. **Should `policy_decision_refs` become a claimability/receipt gate?** (B-3) This is an
   authority/spec question, not a software repair; the field's required semantics belong to the
   Gate-3/Gate-0 policy contract.
3. **Promoting the record-self-declared `_origin_resolver`/`_admitted_mapping_digests` interface to an
   explicit caller parameter with an artifact-store-backed resolver** (B-1): a behavior change
   requiring repair authority; also needs a decision on whether MATCHED support records are in scope
   for the current charter at all.
4. **Gate-1 evidence-class enforcement was read statically only** (`splits.py:181,184-199`,
   `verify.py:43,141-150`): the sets match the canonical five and cross-check `relation_class`
   against `evidence_class`, but I did not run Gate-1 runtime probes.
5. **Full-artifact-graph confirmation of B-2** (a validated 13-artifact Gate-0 candidate bearing a
   digest-shaped `revision_id`): I verified the schema `$defs/id` and the validator `_id` gate, not a
   complete end-to-end accepted candidate.
6. **Gate-0 partition / whole-tree verification, K public-interface digest, Root-G 132-node surface,
   DEF-8 bridge, A-prime controls**: not this lane's scope; not run (no whole-tree suite, per rules).

## LANE_DISPOSITION

LANE_B_COMPLETE_NO_LOAD_BEARING_DEFECT_FOUND.

The canonical evidence taxonomy falsification FAILED to break: the five approved classes remain
distinct and identically enumerated across `gate0/gate1/gate2/gate3/vip_fvs` and `schemas/`, no code
path adds or aliases a class, and `NOT_OBSERVED` is a status/availability condition at every seam
(enum-level, schema-level, and runtime-probed). Silent upgrade NOT_OBSERVED→MEASURED and
MATCHED→MEASURED is refused; measured-vs-inferred authority is kind-separated; attestation
interval/subject/revision/byte-source replay is refused with named axes under independent
reproduction.

Seven MATERIAL_NONBLOCKING, non-load-bearing gaps are recorded (B-1 strongest: MATCHED support
provenance is record-self-declared and can reach a technical QC PASS, but no product producer emits
the required record-supplied keys at this SHA). No CRITICAL or GOAL_BLOCKING defect was confirmed, so
no STOP-for-remediation is triggered by this lane. No repair was performed and no protected/archive
media, provider call, download or dependency install occurred.
