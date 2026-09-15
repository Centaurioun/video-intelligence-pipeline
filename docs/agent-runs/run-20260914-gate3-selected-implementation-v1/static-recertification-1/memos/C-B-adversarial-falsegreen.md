# Lane RC1-B — Adversarial False-Green Certification Memo

- **Lane:** RC1-B (adversarial false-green / authority attack)
- **Run ID:** run-20260915-gate3-static-recert-v1
- **Certifier identity:** fresh sealed static certifier RC1-B (adversarial), independent of the implementer and of any remediator
- **Base / frozen CERTIFICATION_SHA:** `32eb36438149ed307f8044425005838bf0c2c1f3`
- **PRODUCTION_CODE_SHA:** `32eb36438149ed307f8044425005838bf0c2c1f3`
- **Lane branch:** `recert1/B-adversarial-falsegreen`
- **Isolated worktree / CWD for all work:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-static-recert-v1/lanes/RC1-B-adversarial-falsegreen`
- **Certification question:** can malformed, forged, mismatched, incomplete, synthetic-as-real or caller-authored inputs still produce a false binding / PASS / claimable state?
- **Memo commit:** `0cfc6413efdcf37e2444e005fef658d6bc1d7763` (memo + all lane-B evidence); lane tip is the follow-up header-backfill commit on `recert1/B-adversarial-falsegreen`
- **Result:** `CERT_B_VERDICT: BLOCKERS` — **12 reproduced exploits across 11 findings** (7 BLOCKER-class, 4 MAJOR-class), 7 rejected attacks, 0 unobserved

---

## 0. Method, controls, and integrity of the frozen candidate

Every probe in this lane imports the frozen `src/gate3/**` and tries to manufacture a false
binding / technical PASS / claimable receipt from caller-authored, forged, mismatched or absent
input. Evidence-producing harness:

`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/lane-B/attacks_b.py`

Per-attack raw observation files: `.../static-recertification-1/lane-B/raw/attack-<id>.json`
Machine-readable roll-up: `.../static-recertification-1/lane-B/summary.json`

Identity and cleanliness verified before any work (both commands from the lane worktree):

```
$ git rev-parse HEAD
32eb36438149ed307f8044425005838bf0c2c1f3
$ git status --porcelain
(empty)
```

Frozen-suite controls (evidence that the tree is green and the exploits are candidate defects,
not local mutation or environment damage):

```
$ export TMPDIR=<lane>/.lane-tmp
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -t . -q
Ran 486 tests in 2.406s
OK (skipped=1)
exit=0
```

A 292-test focused batch over the FR-01/02/04/06/07/08/09/11/12/14/15 and FX-01..FX-08,
FX-D1c, FX-FR07 modules is also green (`raw/focused-unittest.txt`). Raw output:
`raw/full-discover.txt`.

Independence: I did not read `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/certification-round-1/`,
the sibling lane worktrees (RC1-A, RC1-C) or their memos, and I did not run
`bash scripts/run-gate3-suite.sh`. No tracked path outside the authorized prefixes was modified.

---

## 1. Attack matrix

Command for every row (run from the lane worktree):

```
export TMPDIR=<lane>/.lane-tmp
PYTHONPATH=src python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/lane-B/attacks_b.py
```

| # | Contract clause targeted | Script / artifact | Observed raw result (abridged) | Verdict |
| --- | --- | --- | --- | --- |
| B-01 | FR-02 / T8 / contract §2 | `attacks_b.py::b01_t8_mask`, `raw/attack-B-01.json` | bytes measured `has_b_frames=1, pts_equals_dts=false, dts_ticks=[0,40,80,120]`; forged record declares `has_b_frames=0, pts_equals_dts=true, dts_evidence_required=false, dts_ticks=[]`; `forged_record_binding_eligible=true`, `forged_record_consumable_for_binding=true` | **EXPLOIT** |
| B-02 | FR-02 / T2 / contract §2 | `attacks_b.py::b02_ordinal_overrun`, `raw/attack-B-02.json` | retained frames 8; `refine` API overrun refused (`SOURCE_FRAME_ORDINAL_OUTSIDE_RETAINED_ENUMERATION`); hand-authored record with `end_ticks=10**9` and with `start_ticks=-5` both `binding_eligible=true` | **EXPLOIT** |
| B-03 | FR-12 / FR-04 | `attacks_b.py::b03_mapping_proof`, `raw/attack-B-03.json` | without mapping `determination=NO_DETERMINATION`; mapping with `computed_exactness=unverified` and `may_support_binding=false` still yields `RELATIONS_RECORDED` + `DUPLICATE`; an unrelated-hop mapping also licenses a cross-stream `DUPLICATE` | **EXPLOIT** |
| B-04 | FR-06 / FR-14 / FR-15 | `attacks_b.py::b04_qc_different_bytes`, `raw/attack-B-04.json` | two containers share a `refinement_id` (`refinement_ids_collide=true`); attestation named digest `56ab06…` while consumed record digest `92f3cf…`; `qc_status_different_bytes_record="PASS"` | **EXPLOIT** |
| B-05 | FR-14 / FR-06 | `attacks_b.py::b05_qc_unbound_support`, `raw/attack-B-05.json` | support record with no named byte authority: `binding_eligible=false`, `is_structurally_eligible=false`, `may_consume_for_binding=false`, yet `may_consume_for_pass=true` and `qc_status_verified_plus_fabricated="PASS"` | **EXPLOIT** |
| B-06 | FR-07 | `attacks_b.py::b06_fake_pass_count`, `raw/attack-B-06.json` | caller-authored manifest `{modules_executed: 47, tests_passed: 1000000}`; `passed=1000000`; `m3_would_be_claimable=true`, `m3_blocked_by=null`, `evidence_errors=[]` | **EXPLOIT** |
| B-07 | FR-07 / FR-08 | `attacks_b.py::b07_tampered_manifest_inventory`, `raw/attack-B-07.json` | manifest inventory declares `src/gate3/refinement.py:000…0` while the on-disk digest is `real_digest`; `manifest_inventory_contradicts_on_disk_bytes=true`; `m3_would_be_claimable=true` | **EXPLOIT** |
| B-08 | FR-07 | `attacks_b.py::b08_manifest_attempt_cross_binding`, `raw/attack-B-08.json` | manifest `attempt_id="a-different-run-attempt"`, attestation/B2 attempt `rc1b-attempt`, `attempt_identities_agree=false`, `m3_would_be_claimable=true` | **EXPLOIT** |
| B-09 | FR-01 | `attacks_b.py::b09_fabricated_artifact`, `raw/attack-B-09.json` | caller-authored measurement artifact with digest `bbbb…` (no file hashes to it: `files_hashing_to_declared_digest=[]`) is `verified_by_module=true`; refined record `binding_eligible=true`, `consumable_for_binding=true` | **EXPLOIT** |
| B-10 | FR-09 | `attacks_b.py::b10_absent_resource_evidence`, `raw/attack-B-10.json` | resource evidence `{}` yields `evidence_errors=[]`, `m3_blocked_by=null`, `m3_would_be_claimable=true` | **EXPLOIT** |
| B-11 | FR-02 / FR-10 type seam | `attacks_b.py::b11_bool_stream_coercion`, `raw/attack-B-11.json` | measured stream index `1`; record declaring `stream_index=true` and record declaring `stream_index=1.0` are both `binding_eligible=true` | **EXPLOIT** |
| B-12 | FR-11 | `attacks_b.py::b12_unlisted_source_revision`, `raw/attack-B-12.json` | plan with `source_revision_ids=[]` pins a refinement whose `source_revision_id="rev-not-listed"` (constructs); the same mismatch with a non-empty list raises `ValueError` | **EXPLOIT** |
| C-01 | FR-01 | `attacks_b.py::c01_forged_source_authority`, `raw/attack-C-01.json` | forged table / forged digest / forged stream all blocked (`blocked` codes) and `binding_eligible=false` | REJECTED |
| C-02 | FR-04 / T10 | `attacks_b.py::c02_t10_forged_residual`, `raw/attack-C-02.json` | non-integral scale over `(0,1)` → `unverified`; single-element sample → `unverified` | REJECTED |
| C-03 | FR-06 robustness | `attacks_b.py::c03_malformed_attestation`, `raw/attack-C-03.json` | non-container `producing_entry_point_ids` never yields a false green (int raises TypeError; None/str return `(False, [...])`) | REJECTED |
| C-04 | FR-11 / contract §2 | `attacks_b.py::c04_real_plan_authority`, `raw/attack-C-04.json` | fixture/synthetic principals cannot export; `real_scope_synthetic_principal` raises | REJECTED |
| C-05 | FR-07 / FX-1 | `attacks_b.py::c05_absent_typed_fields`, `raw/attack-C-05.json` | removed typed fields do not compare equal: `may_consume_for_pass=false` | REJECTED |
| C-06 | anti-over-rejection | `attacks_b.py::c06_honest_positive_control`, `raw/attack-C-06.json` | honest refinement `binding_eligible=true` and honest receipt `claimable=true` | REJECTED |
| C-07 | FR-14 / contract §2 | `attacks_b.py::c07_editorial_scope_never_passes`, `raw/attack-C-07.json` | editorial scope `BLOCKED`; technical scope over `EDITORIAL_INFERENCE` refused (`ValueError: technical qc must measured`) | REJECTED |

---

## 2. Findings

### F-01 (BLOCKER) — `is_binding_eligible` never re-derives the T8 predicate from the named bytes

**Attack:** B-01. **Contract:** FR-02 acceptance (“decode order cannot masquerade as
source-frame; unsupported timing cannot become binding”), frozen invariant T8 (“DTS evidence with
B-frames or PTS!=DTS”), contract §2.

**Code path:** `src/gate3/refinement.py:158-164` (`_dts_evidence_ok` trusts the record's own
`dts_evidence_required` flag), `src/gate3/refinement.py:259-260` (`_byte_authority_covers`
compares DTS ticks *only when the record itself claims* `dts_evidence_required is True`), called
from `is_binding_eligible` at `src/gate3/refinement.py:268-279`.

**Reproduction:** B-01 builds `build_mp4(media_timescale=1000, sample_deltas=(40,40,40,40),
ctts_offsets=(0,0,0,80), declared_duration=240)`. The frozen parser measures
`pts_ticks=(0,40,80,200)`, `dts_ticks=(0,40,80,120)`, `has_b_frames=1`, `pts_equals_dts=False`, so
`dts_evidence_required(has_b_frames=1, ...) == True`. The honest `refine` record for the same bytes
has `dts_evidence_required=True` and binds. Flipping the C2 binding entry to
`has_b_frames=0, pts_equals_dts=True, dts_evidence_required=False, dts_ticks=[]` leaves
`forged_record_binding_eligible=true` and `forged_record_consumable_for_binding=true`. Raw:
`raw/attack-B-01.json`.

**Impact:** a caller-authored C2 record over a reordered/composition-offset source obtains
authoritative binding authority while declaring away the mandatory DTS evidence. `EditPlanRevision`
(`src/gate3/plan.py:51`) pins it, and the technical-QC path can consume it.

### F-02 (BLOCKER) — `source_frame` ordinals are never bounded by the retained enumeration

**Attack:** B-02. **Contract:** FR-02 / T2 (0-based retained presentation-order ordinal,
half-open in ordinal space).

**Code path:** `src/gate3/refinement.py:153-155` applies the endpoint-membership check only for
`time_domain=="source_pts"`; `_byte_authority_covers` (`src/gate3/refinement.py:242-266`) verifies
digest/stream/enumeration but never that `start_ticks`/`end_ticks` are valid retained ordinals.
`refine` itself enforces the bound at `src/gate3/refinement.py:296-299`
(`SOURCE_FRAME_ORDINAL_OUTSIDE_RETAINED_ENUMERATION`), so the gap is in the authoritative
predicate, not the producer.

**Reproduction:** B-02 takes an honest binding-eligible `source_frame` record over the 8-frame
`cfr_4s_shape` fixture and rewrites `end_ticks=1000000000` (and separately `start_ticks=-5`).
`refine` refuses the same request through its API, yet `is_binding_eligible` returns `true` for both
hand-authored records. Raw: `raw/attack-B-02.json`.

**Impact:** an interval covering a billion non-existent ordinals (or a negative ordinal) becomes
binding-eligible and pinnable.

### F-03 (MAJOR) — FR-12 “validated mapping” is a shape test, not the FR-04 authority predicate

**Attack:** B-03. **Contract:** FR-12 required result/acceptance; the frozen test module’s own
statement at `tests/gate3/test_fr12_match_comparability.py:28-31` that a licensing mapping must be
“validated … via `gate3.mapping` — `may_support_binding`/`validate_hop`”.

**Code path:** `src/gate3/relations.py:26-34` (`_mapping_proof`) accepts any mapping with
`reconstruction is False`, a non-`None` `residual`, a truthy `validated_sample`, and a non-empty
reference; `src/gate3/relations.py:37-44` (`_licensing_proof`) returns the first such mapping
without checking its exactness status, its hop, or that it relates the two compared coordinate
spaces.

**Reproduction:** two records with equal `[0,10)` intervals in `proxy_time` vs `timeline_time`
produce `NO_DETERMINATION` with no mapping. Adding
`MappingArtifact(..., method="affine", params={"scale_num":1,"scale_den":2},
validated_sample=(0,1), residual=0)`, whose `computed_exactness` is `unverified` and whose
`may_support_binding()` is `false`, flips the result to `RELATIONS_RECORDED` with a `DUPLICATE`
relation. A mapping for an unrelated hop also licenses a `DUPLICATE` between `stream_index` 0 and 7.
Raw: `raw/attack-B-03.json`. The frozen `test_g_a_mapping_that_is_not_validated_does_not_authorise_a_match`
only exercises `residual=None`/empty sample, so it does not cover this.

### F-04 (BLOCKER) — technical QC PASSes over support evidence that is not bound to the attestation’s bytes

**Attacks:** B-04 and B-05. **Contract:** FR-14 required result/acceptance (“every deterministic
support item consumed for technical PASS is independently admissibly verified; one verified plus one
unverified support cannot PASS”), FR-06 acceptance (“wrong subject/digest/stream … fail closed”),
FR-15 acceptance (“incomplete verification/QC … fail closed”).

**Code path:** `src/gate3/evidence.py:55-56` (`may_consume_for_pass`) checks
evidence class/method/replayability, `attestation_covers`, agreement, independence and
`_stream_binding_ok` — it never calls the authoritative `is_binding_eligible`/`may_consume_for_binding`
predicate and never compares the record’s `source_content_digest` to the attestation digest.
`src/gate3/qc.py:79-83` iterates the support refs through that predicate only, and
`src/gate3/qc.py:23-33` (`_consumed_subject_identity_ok`) verifies the *observation’s* digest/stream
and the record’s `stream_index`, but not the record’s own byte binding or digest.
The `refinement_id` used as the coverage key is not content-addressed —
`src/gate3/refinement.py:317` and `:334` derive it from
`attempt_id:source_revision_id:stream_index:start:end:time_domain` only, so two records bound to
different bytes collide.

**Reproduction B-04:** an honest verifier attestation is produced over `cfr_4s_shape`
(`digest 56ab06…`). A second honest binding-eligible refinement over `revision_reencode`
(`digest 92f3cf…`, identical PTS enumeration) has the *same* `refinement_id`. Feeding
`support_records={rid: r2}` to `QCReport` yields `status="PASS"`.
**Reproduction B-05:** a deep copy of the honest record with its byte authority stripped
(`byte_authority` all `None`, `derivation="attacker_declared"`) is neither structurally nor
authoritatively binding-eligible (`binding_eligible=false`,
`is_structurally_eligible=false`, `may_consume_for_binding=false`), yet
`may_consume_for_pass=true` and a report listing it as a support item reports `status="PASS"`.
Raw: `raw/attack-B-04.json`, `raw/attack-B-05.json`.

### F-05 (BLOCKER) — fake suite pass count is attributable only to the caller-authored manifest

**Attack:** B-06. **Contract:** FR-07 required result/acceptance (“derives completeness/success from
attributable evidence”; “fake pass count … block claimability”).

**Code path:** `src/gate3/receipt.py:98-128` (`suite_completeness_errors`). It requires
`failures == []` and `tool_runtime_observations.modules_executed` truthy, then accepts the
manifest’s own `tests_passed` as the attribution source. It never checks the runner’s own
invariant `tests_passed <= modules_executed` (`scripts/run-gate3-suite.sh:49` computes
`tests_passed = len(executed) - failing_modules`) nor any independent execution record.

**Reproduction:** honest attestation/container/QC/discriminating chain plus a persisted manifest
`{"idempotency_key": <CERT_SHA>, "attempt_id": "rc1b-attempt", "input_revision_refs":[<CERT_SHA>],
"failures": [], "tool_runtime_observations": {"modules_executed": 47, "tests_passed": 1000000}}`
and `passed=1000000`: `m3_would_be_claimable=true`, `m3_blocked_by=null`, `evidence_errors=[]`,
`receipt_tests_passed=1000000`. Raw: `raw/attack-B-06.json`.

### F-06 (BLOCKER) — the persisted run manifest’s load-bearing digest inventory is never re-verified on consumption

**Attack:** B-07. **Contract:** FR-07 acceptance (“tampered strings/digests all block
claimability”), FR-08 acceptance (“any load-bearing mutation changes/fails inventory”).

**Code path:** `src/gate3/receipt.py:139-151` loads the manifest and uses only
`idempotency_key`/`attempt_id`/`input_revision_refs`/`failures`/`tool_runtime_observations`;
`output_artifact_digests` is never read and `runmanifest.reconcile_output_artifact_digests`
(`src/gate3/runmanifest.py:70-98`) is never invoked by the receipt.

**Reproduction:** the honest chain plus a manifest whose
`output_artifact_digests=["src/gate3/refinement.py:000…0", …]` contradicts the on-disk
`src/gate3/refinement.py` digest: `manifest_inventory_contradicts_on_disk_bytes=true` and
`m3_would_be_claimable=true`. The same receipt is also claimable with no inventory key at all
(`absent_inventory_m3_would_be_claimable=true`). Raw: `raw/attack-B-07.json`. This is not a
cryptographic attack: no digest is forged that matches any byte source; the receipt simply performs
no inventory verification, so the declared candidate identity is never bound to the bytes that ran.

### F-07 (BLOCKER) — run-manifest attempt identity is not cross-bound to the verifier/B2 attempt

**Attack:** B-08. **Contract:** FR-07 required result (“receipt consumes exact persisted run
manifest for exact selected candidate/attempt”).

**Code path:** `src/gate3/receipt.py:149-151` uses `manifest["attempt_id"]` only as one of three
accepted spellings of the candidate SHA; the manifest attempt is never compared with
`expected_verifier_attempt_id` (checked only against the attestation at
`src/gate3/receipt.py:94-95` and the B2 report).

**Reproduction:** manifest `attempt_id="a-different-run-attempt"`, attestation/B2 attempt
`rc1b-attempt`, `expected_verifier_attempt_id="rc1b-attempt"`:
`attempt_identities_agree=false` and `m3_would_be_claimable=true`, `evidence_errors=[]`.
Raw: `raw/attack-B-08.json`.

### F-08 (BLOCKER) — the “verified persisted measurement artifact” branch is shape-only, so an unattributable caller table grants binding authority

**Attack:** B-09. **Contract:** FR-01 (“derive from named bytes or a **verified persisted
byte-bound** measurement artifact”; “caller-provided tables alone cannot create authority”), and
the FX-02 owner ruling quoted at `tests/gate3/test_fx02_authoritative_binding.py:7-10`.

**Code path:** `src/gate3/container.py:141-183` (`verified_measurement_artifact`) checks only field
presence, integer/non-negative shapes and internal duration arithmetic. It never binds the declared
`source_bytes_sha256` to any file, and it carries no producer/attempt identity.
`src/gate3/refinement.py:66-77` and `:231-240` accept it as a byte-authority source.

**Reproduction:** a hand-written JSON artifact with
`source_bytes_sha256="bbbb…", media_timescale=1000, nb_frames=3, duration_ts=130,
duration_consistency="MATCH", pts_ticks=[0,40,80], stream_index=0, stream_count=1` is accepted
(`artifact_verified_by_module=true`), no file on disk hashes to that digest
(`files_hashing_to_declared_digest=[]`), and `refine(... measurement_artifact_path=...)` returns a
record with `binding_eligible=true` and `consumable_for_binding=true`.
Raw: `raw/attack-B-09.json`. The frozen FR-01 tests never exercise the artifact branch of the
authoritative predicate at all (only “no named bytes and no artifact”), so the coverage gap is
invisible to the green suite.

### F-09 (MAJOR) — resource evidence that observes nothing is admitted as suite resource evidence

**Attack:** B-10. **Contract:** FR-09 (“authoritative timing covers whole suite including final
phase”; ceilings become negative evidence); the receipt gate named `NO_RESOURCE_EVIDENCE`
(`src/gate3/receipt.py:166`).

**Code path:** `src/gate3/lease.py:49-77` (`resource_consistency_errors`) skips every unobserved
field by design; `src/gate3/receipt.py:136` only checks that the file parsed.

**Reproduction:** an honest chain whose resource-evidence file is `{}` (and, separately,
`{"resource_failure": null}`) yields `evidence_errors=[]`, `m3_blocked_by=null`,
`m3_would_be_claimable=true`. Raw: `raw/attack-B-10.json`. `resource_failure is None` plus no
observed fields is indistinguishable from a compliant whole-suite run.

### F-10 (MAJOR) — no type discipline on the selected stream index at the binding seam

**Attack:** B-11. **Contract:** FR-02 (“selected video stream is explicit”), FR-10 (record shapes
and vocabularies match frozen authority; `stream_index` is a non-negative integer).

**Code path:** `src/gate3/refinement.py:83-85` and `:146-147` compare
`facts["stream_index"] != stream_index` with Python `!=` and no `isinstance(..., int)` /
`isinstance(..., bool)` guard, so `True == 1` and `1.0 == 1`.

**Reproduction:** over the `audio_then_video` fixture (selected video `stream_index=1`), records
declaring `stream_index=true` and `stream_index=1.0` are both `binding_eligible=true`, even though
the A.1/refinement schemas type the field as an integer.
Raw: `raw/attack-B-11.json`. Impact is type confusion rather than cross-stream authorization
(the coercion only matches the same numeric stream), but a schema-invalid record acquires binding
authority.

### F-11 (MAJOR) — a plan with an empty `source_revision_ids` admits an unlisted refinement source

**Attack:** B-12. **Contract:** FR-11 (“exact decision/refinement/source links”).

**Code path:** `src/gate3/plan.py:53-54`:
`if source_revision_id and self.source_revision_ids and source_revision_id not in self.source_revision_ids`
— the truthiness short-circuit skips the link check whenever the plan declares no sources.

**Reproduction:** `EditPlanRevision(..., source_revision_ids=[], plan_scope="SYNTHETIC_FIXTURE")`
pins a byte-bound refinement whose `source_revision_id="rev-not-listed"` and constructs
successfully; the identical mismatch with `source_revision_ids=["rev-other"]` raises `ValueError`.
Raw: `raw/attack-B-12.json`.

---

## 3. Rejected attacks (code path that rejects each)

| Attack | What was attempted | Rejecting code path (file:line) |
| --- | --- | --- |
| C-01 | forged PTS table / forged digest / forged stream against named bytes | `src/gate3/refinement.py:80-97` (`SOURCE_DIGEST_DOES_NOT_MATCH_NAMED_BYTES`, `STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES`, `ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES`) |
| C-02 | caller-declared zero residual for a non-integral scale / truncated sample | `src/gate3/mapping.py:104-133` (`_exact_eligible`, `_measured_residual` length guard) |
| C-03 | non-container `producing_entry_point_ids` in an attestation | `src/gate3/verify.py:110-150` (`mandatory_checks_passed` returns `False`; int input raises rather than passing) |
| C-04 | REAL scope + synthetic/fixture principal, fixture scope + human principal | `src/gate3/plan.py:59-60`, `src/gate3/editorial.py:18` (`real_authority_eligible`), `src/gate3/plan.py:72-78` (`export_eligible`) |
| C-05 | authority-required typed observation fields removed so `None == None` | `src/gate3/receipt.py:20-30,59-66` (`ABSENT_TYPED_FIELD_AXES`) and `src/gate3/evidence.py:7-17` |
| C-06 | honest chain must not be over-rejected | anti-over-rejection positive control: `binding_eligible=true`, receipt `claimable=true` |
| C-07 | editorial scope PASS, technical scope over `EDITORIAL_INFERENCE` | `src/gate3/qc.py:59` (`editorial` → `BLOCKED`), `src/gate3/qc.py:43` (`technical qc must measured`) |

## 4. NOT_OBSERVED

None. Every planned attack executed and produced raw evidence. I did not attempt to execute RT-01
through RT-04 (runtime lane), and no target-Mac runtime behavior was observed.

## 5. Verdict

```
CERT_B_VERDICT: BLOCKERS
```

12 reproduced exploits (F-01..F-11; F-04 reproduced two ways). The frozen static suite is green
(486 tests, 1 skip), which is precisely why these are static-certification blockers rather than
already-caught regressions.

## 6. Non-claims

- RT-01, RT-02, RT-03 and RT-04 were **NOT executed**; this lane is static-only.
- No real or protected media was read, edited, rendered or exported.
- No provider, cloud or model inference of any kind; no model download or change.
- No target-Mac runtime measurement, FFmpeg/ffprobe execution or timing claim.
- No maturity or gate promotion; the receipt’s `M1_CONTRACTED` non-promotion posture is untouched.
- No tracked path outside the authorized prefixes was modified; I did not patch what I broke.
- F-09/F-10/F-11 are severity-ordered by contract clause; the exact severity adjudication (and any
  decision that a finding is contract-sanctioned, e.g. the FR-01 artifact branch wording) remains
  the controller’s ruling. I record my adversarial reading, not a repair.

## 7. Durable artifacts

- Harness: `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/lane-B/attacks_b.py`
- Raw per-attack evidence: `.../lane-B/raw/attack-B-01.json` … `attack-C-07.json`
- Roll-up: `.../lane-B/summary.json`
- Suite controls: `.../lane-B/raw/full-discover.txt`, `.../lane-B/raw/focused-unittest.txt`, `.../lane-B/raw/run-console.txt`
- Memo commit: `0cfc6413efdcf37e2444e005fef658d6bc1d7763`; lane tip commit is the header-backfill commit that follows it on branch `recert1/B-adversarial-falsegreen`.
