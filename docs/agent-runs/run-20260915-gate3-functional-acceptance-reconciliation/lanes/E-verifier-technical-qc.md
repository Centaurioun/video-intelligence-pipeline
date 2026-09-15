# LANE E — Verifier / Technical QC

**Run:** `run-20260915-gate3-functional-acceptance-reconciliation`
**Lane:** E (VERIFIER / TECHNICAL QC) — read-only
**Candidate worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1`
**HEAD inspected:** `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (docs-only commit on top of the code SHA)
**FINAL_FUNCTIONAL_CODE_SHA:** `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`
**Scope:** honest-path functionality only. Authority injection / trust roots / caller-supplied resolvers / hostile MATCHED fabrication are owner-deferred and NOT tested.
**Worktree writes by this lane:** none. All scratch under `/tmp/laneE/`. (Observed concurrent third-party writes into the worktree's untracked `docs/gate3/` at 18:53:21–18:53:56 during this lane — see §7; not this lane.)

---

## 0. Byte-identity of the inspected code

Command:

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline-functional-v1
git diff 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab -- src/gate3/
```

Observed: **empty output, exit 0**. `git diff --stat 1eddef9… -- src/ scripts/` also empty.
`git status --porcelain` = `?? docs/gate3/` only (pre-existing untracked).

Classification: **VERIFIED** — the inspected `src/gate3/*.py` bytes are identical to `FINAL_FUNCTIONAL_CODE_SHA`.

---

## 1. Is the independent verifier actually executed in the chain?

`run_verification` is imported at `src/gate3/functional_prototype.py:310` and **called in-chain** at:

- `src/gate3/functional_prototype.py:418-419`
  ```python
  report = run_verification(evidence_dir=str(out), subjects=[rec],
                            container_path=source["path"], attempt_id=attempt)
  ```
  - `subjects=[rec]` — the refinement produced at `:339-343` by the production `gate3.refinement.refine` over `intervals[0]`, where `intervals` (`:337`) are **index pairs into the measured PTS enumeration** (`select_intervals`, `:143-158`), not seconds × nominal FPS.
  - `container_path=source["path"]` — the just-generated `source.mp4` (`:325-329`), hashed at `:330` before measurement.
  - `attempt_id=attempt` — the run attempt minted at `:316` (`attempt_id or generate_attempt_id()`), the same value later given to `build_receipt(..., expected_verifier_attempt_id=attempt)` at `:516`.
- A second, independent call grounds the receipt's discriminating axis at `src/gate3/functional_prototype.py:453-454` (`subjects=[crec]`, `container_path=control["path"]`, same `attempt_id`).

Persisted proof: `.gate3-artifacts/run-20260915-gate3-functional-prototype-v1/F1-real/verification-report.json` exists and its `attestation.verifier_entry_point_id = "gate3.verify.run_verification"`, `independent_of_producer = true`, `agreement = "AGREE"`, `verification_verdict = "PASS"`.

Classification: **VERIFIED**.

---

## 2. Is AGREE/PASS re-derived from the produced artifacts, or self-reported?

`src/gate3/verify.py` re-derives, it does not trust the record:

- `verify.py:35` `m=parse_iso_bmff_timing(container_path)` — re-parses the **named container bytes**.
- `verify.py:53` `digest_ok=refinement.get("source_content_digest")==m["source_bytes_sha256"]` — declared digest compared to the digest measured from those bytes.
- `verify.py:49-52` stream identity compared **type-aware** (`isinstance(...,int) and not isinstance(...,bool)`), so `False`/`0.0` cannot coerce to `0`.
- `verify.py:55-60` endpoint re-derivation: for `end_is_stream_tail` it recomputes `tail_end(...)` from a `PtsTable(TimeBase(1,m["media_timescale"]), tuple(pts))` built from the **measured** PTS; otherwise it requires `start in pts and end in pts`.
- `verify.py:119-121` per-subject `ok = endpoints_are_pts_members and source_bytes_match and stream_identity_matches` (+ tail when applicable).
- `verify.py:122` `measured=hashlib.sha256(pathlib.Path(container_path).read_bytes()).hexdigest()` — the attestation's `named_input_digest` is a fresh hash of the actual bytes.
- `verify.py:123` `agreement="DISAGREE" if (same_path or not oks or not all(oks)) else "AGREE"` — AGREE is the **output of the re-derivation**, and `same_path` (`:63-71`, `:118`) forces DISAGREE if the subject names the verifier as its own producer.
- `verify.py:184-191` the four checks are computed from `ownership`, `rederived`, `identity`, `contract_ok`; `verify.py:195` `verification_verdict = "PASS" if ok else "FAIL"` where `ok` comes from `mandatory_checks_passed` (`:138-178`), which additionally requires `attestation.agreement == "AGREE"` (`:171`), `independent_of_producer is True` (`:173`), verifier/producer disjointness (`:155-161`), all `REQUIRED_ATTESTATION_FIELDS` (`:165-168`) and zero `observation_identity_errors` (`:73-106`, re-deriving each observation's summary booleans from its own typed fields).

**Verified container is the actual produced source.** Persisted F1-real values, all independently recomputed by me:
`sha256(.gate3-artifacts/.../F1-real/source.mp4) = a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8`
= `verification-report.json → attestation.named_input_digest`
= `attestation.named_inputs[0]` target
= `container-measurement.json → source_bytes_sha256`
= `chain-summary.json → refinement.source_content_digest`
= `receipt.json → container_source_sha256` and `named_input_digest`.

Classification: **VERIFIED** (AGREE/PASS is derived, not hard-coded; see §5 negative control).

---

## 3. Hard-coded `PASS` / `True` on the verdict path

| file:line | literal | assessed role |
| --- | --- | --- |
| `functional_prototype.py:423` | `{"check":"rendered_output_attribution","result":"PASS","evidence_class":"MEASURED"}` | **Hard-coded input**, not a hard-coded outcome. `qc.py:111` consumes it; `qc.status` still requires the verifier attestation and admitted support. The underlying fact *is* separately computed at `:401`/`:571-572` (`render_adapter.verify_rendered_output`) but `qc.py` never binds it. |
| `functional_prototype.py:425` | `{"check":"source_native_temporal_measurement","result":"PASS",...}` | Same: hard-coded input label. The measurement is separately real (`:333`, `:431`). |
| `functional_prototype.py:473` | `executed=True, returncode=0` | Fabricated execution record for harness-local steps. |
| `functional_prototype.py:474` | `outcome="PASS"` | Hard-coded outcome, but namespaced `harness-local:`; the production inventory cross-check refuses it → `module_execution_errors` yields `MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:harness-local:*`, and `receipt.json → m3_blocked_by = SUITE_COMPLETENESS_NOT_DERIVED`. |
| `functional_prototype.py:577-578` | `verifier_completed`, `verifier_agreement_agree` | The harness gate reads only *presence of checks* + agreement; it never reads `verification_verdict`/`mandatory_checks_passed`. See §7(b). |
| `functional_prototype.py:580` | `qc.status == "PASS"` | **Derived**. |
| `verify.py:190-191` | `"PASS" if ownership/rederived/identity/contract_ok` | **Derived**. |
| `verify.py:195` | `"PASS" if ok else "FAIL"` | **Derived** from `mandatory_checks_passed`. |
| `verify.py:116` | `o["residual"]=0; o["tolerance"]=0` | Declared constants inside the observation (the verifier's own comment at `:115`/`:166` explains `residual` is legitimately 0). Not measured. |
| `verify.py:133` | `"independent_of_producer":(not same_path) and VERIFIER_ID not in PRODUCING_IDS` | Derived, but the second conjunct is a static module constant. |
| `qc.py:150` | `return "PASS"` | **Derived** — reached only after the fail-closed gates of `qc.py:109-149`. |
| `qc.py:111` | `all(c.get("result")=="PASS")` | Consumes the declared check results; literal outcome is not minted here. |

No F1/F2 result is a hard-coded PASS: `chain-summary.json.all_checks_passed` (`:597`) = `all(checks[name] for name in required)`, where every required check is computed — media existence/probe/immutability, refinement binding eligibility, plan validity, render attribution, mapping exactness, reverse resolution, `qc.status`, manifest readback, etc. For F1-real all 26 observed / 23 required checks are true and the two QC checks are the only self-declared labels.

Classification: **PARTIALLY_VERIFIED** — the *outcome* booleans are derived; two QC check labels and the manifest execution records are self-declared/hard-coded inputs (the latter refused downstream).

---

## 4. Technical QC — what `QCReport.status == "PASS"` requires

`src/gate3/qc.py:107-150`. `status` returns PASS only after **all** of:

1. `qc_scope == "technical"` and every declared check `result == "PASS"` (`:109-111`).
2. `is_verifier_produced(verifier_attestation)` (`:112`) — `evidence.py:69-80`: all `VERIFIER_PROVENANCE_FIELDS` + A.10 fields present, non-empty `tool_and_runtime_identity`, verifier ∉ `producing_entry_point_ids`, non-empty observations, **and `_named_inputs_digest_ok` (`evidence.py:57-67`) re-hashes the named input files**.
3. `attestation.agreement == "AGREE"` and `independent_of_producer is True` (`:113`).
4. Non-empty `supporting_evidence_refs` (`:122-123`); a resolvable `_consumed_digest` (`:124-125`, `:95-106`) — an explicit `source_content_digest` that contradicts `named_input_digest` blocks.
5. `observation_identity_errors(attestation)` empty (`:126`).
6. `_named_bytes_stream_index` (`:13-21`) re-measures the **named container bytes**; unmeasurable/missing bytes or non-exact-int stream ⇒ BLOCKED (`:20`, `:127-128`).
7. Per consumed ref (`:133-149`) — **this is the failure path**:
   ```python
   record=self.support_records.get(ref)
   if not isinstance(record,dict):return "BLOCKED"          # qc.py:135
   origin=may_consume_for_binding_origin(...)               # qc.py:136
   if origin is None:return "BLOCKED"                       # qc.py:138
   if not may_consume_for_pass(...):return "BLOCKED"        # qc.py:145
   if not _consumed_subject_identity_ok(...):return "BLOCKED"  # qc.py:146
   if identity in admitted_evidence:return "BLOCKED"        # qc.py:148
   ```
   So `support_records` **must contain the referenced record** (`:134-135`), the record must carry the report's byte digest (`may_consume_for_binding_origin`, `:65`), must have exactly one attestation observation naming a 64-hex `observed_evidence_ref` (`:70-74`), must recompute its own `evidence_digest` (`:78-82`), must satisfy `may_consume_for_pass` (`evidence.py:122-158`: MEASURED + deterministic + replayable + attestation covers this subject for these bytes (`evidence.py:83`) + re-measured byte authority via `is_binding_eligible`) and must match the stream index measured from the named bytes (`_consumed_subject_identity_ok`, `:23-41`).

Empirical probe (`/tmp/laneE/qc_probe.py`, faithful reconstruction of the chain's QCReport at `functional_prototype.py:421-430`):

```
A faithful reconstruction (as functional_prototype.py:421-430) -> PASS
B support_records absent (empty dict)                          -> BLOCKED
C support_records missing the referenced record key            -> BLOCKED
D support record bound to a DIFFERENT byte source              -> BLOCKED
E no supporting_evidence_refs                                  -> BLOCKED
F attestation agreement DISAGREE                               -> BLOCKED
G attestation observation records identity failure             -> BLOCKED
H no attestation at all                                        -> BLOCKED
```

Classification: **VERIFIED** — QC cannot pass with absent support; the honest run's PASS is grounded in real re-measured support.

---

## 5. Reproducibility from persisted F1-real artifacts

Scratch script `/tmp/laneE/rerun_verify.py` (independent rebuild + fidelity check + negative control), run as:

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline-functional-v1
PYTHONPATH=src python3 /tmp/laneE/rerun_verify.py
```

Observed output (exact):

```
persisted source sha256: a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8
re-measured source_bytes_sha256: a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8 stream: 0 nb_frames: 60
rebuild binding_eligible: True start/end: 1024 16384
(a) rebuilt-subject  agreement=AGREE verdict=PASS mandatory=True
(b) persisted-subject agreement=AGREE verdict=PASS mandatory=True failures=[]
(c) tampered-bytes    agreement=DISAGREE verdict=FAIL mandatory=False failures=['independent_re_derivation: FAIL', 'source_stream_and_tail_identity: FAIL', 'attestation.agreement: DISAGREE', 'attestation.observations[ref_e1db39b46dfd70b8].source_bytes_match: NOT_VERIFIED']
```

(a) my own refinement rebuilt from the persisted bytes → AGREE/PASS; (b) the **persisted produced refinement record** re-verified against the persisted `source.mp4` → AGREE/PASS, observation identical to the committed report; (c) one flipped byte in a `/tmp` copy → DISAGREE/FAIL (proves the verdict is byte-derived, not hard-coded).

Classification: **VERIFIED**.

---

## 6. `scripts/verify-gate3.py`

**Read-only accommodation:** the literal command's default `--evidence-dir docs/gate3/evidence` writes into the candidate worktree, which this lane may not touch. I ran the same script/default code path with the evidence dir redirected to `/tmp`:

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline-functional-v1
python3 scripts/verify-gate3.py --evidence-dir /tmp/laneE/verify-gate3-evidence
```

Observed: **exit code 0**; stderr `verify-gate3: PASS`; stdout (104 lines) is the full `verification-report.json` with `agreement = "AGREE"`, `independent_of_producer = true`, `verification_verdict = "PASS"`, `mandatory_checks_passed = true`, and all four checks PASS:

```
gate3_does_not_import_other_gates: PASS
independent_re_derivation: PASS
source_stream_and_tail_identity: PASS
canonical_contract_blob_unchanged: PASS
```

Named input for this run was its own freshly synthesized `cfr_4s_shape` fixture (`/tmp/laneE/verify-gate3-evidence/verify-fixture/verify.mp4`), digest `56ab06f3…`, re-derived and hashed in `_subjects_from_fixture` (`scripts/verify-gate3.py:14-37`).

**What it DOES verify** (reading `scripts/verify-gate3.py:40-98`): that the `gate3` package sources import no other gates; that a refinement built from named container bytes is independently re-derived to AGREE; that source digest + stream index (+ tail, when declared) identity hold for those bytes; and that `docs/architecture/CANONICAL_CONTRACTS.md` still hashes to git blob `c0b665d7…`. Exit code can no longer be 0 with a FAIL (`:64-76`).

**What it does NOT verify:** it never executes the chain. It **synthesizes its own fixture and its own refinement** (`:14-37`, `:79-94`) — it does not consume the F1/F2 `functional_prototype` artifacts, `verify.py`'s own report, any `QCReport`, the receipt, the run manifest, the lease, rendered media decodability, mapping exactness, reverse resolution, or the candidate SHA. It has no provider/model/media coverage (its own `NOT_OBSERVED` says so). Passing it is necessary, not sufficient, for the F1 functional claims.

Classification: **VERIFIED** (4/4 PASS, exit 0) with the scope limits above.

---

## 7. Residual self-reference / self-report on the honest path

**(a) `functional_prototype.py:423,425` — QC check labels are harness-declared.** `qc.py:111` only reads `result == "PASS"`; `qc.py` never re-derives `rendered_output_attribution` or `source_native_temporal_measurement`. The facts exist elsewhere in the same process (`:401`/`:571-572`, `:333`/`:431`) but are not bound into `qc.status`. Severity for a synthetic prototype: **LOW** — the attestation/support gates of §4 still fail closed, so the label alone cannot manufacture a PASS.

**(b) `functional_prototype.py:577-578` — the harness gate does not consume the verifier's own verdict.** `required_checks` contains `verifier_completed` (`bool(report["checks"])`) and `verifier_agreement_agree`, never `verification_verdict == "PASS"` / `mandatory_checks_passed`. Demonstrated by running the *unmodified* harness from a non-repo CWD (writes only to `/tmp`):

```bash
cd /tmp/laneE/cwdtest
PYTHONPATH=<worktree>/src python3 <worktree>/src/gate3/functional_prototype.py \
  --scenario F1 --source-kind real --out-dir /tmp/laneE/F1-cwdtest --candidate-sha 1eddef9e…
```

Observed: **harness exit 0**, `all_checks_passed: true`, `verifier_agreement: "AGREE"`, `technical_qc: "PASS"` — while the same run's persisted `verification-report.json` says `verification_verdict: FAIL`, `mandatory_checks_passed: False`, failing `gate3_does_not_import_other_gates` and `canonical_contract_blob_unchanged` (both are CWD-relative: `verify.py:15` `CONTRACT_REL` and `scan_gate_sources()` resolve against the process CWD). `QCReport.status` is likewise still `PASS` there, because `qc.py` sees only the attestation, not the report-level mandatory checks. Severity: **MEDIUM as a gate weakness, non-blocking as a claim** — the summary honestly records `verifier.verdict = FAIL`, the receipt path *does* consume `mandatory_checks_passed` (`receipt.py:104-105`), and `m3_would_be_claimable` stays false; but the harness's own printed pass/exit-0 signal is weaker than the verifier it embeds. In the documented repo-root execution the verdict is PASS, so no recorded run is affected. Owner's functional finish line does **not** fail because of this.

**(c) `verify.py:116` — `residual`/`tolerance` declared as 0** rather than measured. **LOW**; the field is a declared zero by spec and A.10 requires presence only (`verify.py:165-168`).

**(d) `functional_prototype.py:473-474` — fabricated `executed=True/returncode=0/outcome="PASS"` records for `harness-local:` steps.** **LOW-MEDIUM**; safely refused by the production inventory cross-check (`runmanifest.py:216-265` → `MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY`), and the chain receipt explicitly reports `m3_blocked_by = SUITE_COMPLETENESS_NOT_DERIVED`. This is the honest self-limiting behaviour the handoff claims.

**(e) Provenance/durability observation (not a code residual).** `docs/gate3/` is untracked at `HEAD` (`git status` → `?? docs/gate3/`; `git ls-tree -r HEAD -- docs/gate3` empty; `git check-ignore` exit 1, i.e. not ignored, just never committed) and `.gate3-artifacts/` is gitignored (`.gitignore:48`). The handoff's "authoritative durable evidence" (`SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md:215-223`) therefore lives only in this working tree, not in the frozen revision. Additionally, during this lane an unrelated concurrent process rewrote `docs/gate3/` at 18:53:21-18:53:56 (`run-manifest.json`, `verification-report.json`, `receipt.json`, …); that fresh receipt reads `m3_would_be_claimable: false`, `m3_blocked_by: CANDIDATE_IDENTITY_UNBOUND` (`CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`). This lane wrote none of it and used `/tmp` exclusively. Severity: **LOW for functionality; evidence-stability caveat for reconciliation** (F1/F2 verdicts must be read from the frozen artifacts, not from this mutable directory).

---

## Per-claim classification

| # | Claim | Class |
| --- | --- | --- |
| 0 | Inspected `src/gate3` == `FINAL_FUNCTIONAL_CODE_SHA` | VERIFIED |
| 1 | `run_verification` executed in-chain with produced `source.mp4`, refinement, run attempt | VERIFIED |
| 2 | AGREE/PASS re-derived from produced bytes; verified container is the produced `source.mp4` | VERIFIED |
| 3 | No hard-coded PASS outcome on the F1/F2 verdict path | PARTIALLY_VERIFIED (two self-declared QC labels `:423,425`; fabricated `harness-local` records `:473-474` refused downstream) |
| 4 | QC requires AGREE + admitted, re-measured support; cannot pass with absent support | VERIFIED |
| 5 | Persisted F1-real re-verifies to AGREE/PASS; tampered bytes → DISAGREE/FAIL | VERIFIED |
| 6 | `scripts/verify-gate3.py` exits 0 with all four checks PASS (scope-limited) | VERIFIED |
| 7 | Residual self-report: harness gate ignores verifier verdict (`:577-578`); CWD-dependent contract/import checks | PARTIALLY_VERIFIED / non-blocking |

No claim was **NOT_OBSERVED** or **FAILED** within the honest-path scope.

---

LANE_E_VERDICT: SOUND — the in-chain verifier genuinely re-derives AGREE/PASS over the produced `source.mp4` (byte-flip control fails closed) and QC cannot pass without re-measured, attested support; the only residuals are two self-declared QC check labels (`functional_prototype.py:423,425`) and the harness gate at `functional_prototype.py:577-578` not consuming `verification_verdict`, neither of which yields a false PASS or a claimable receipt.
