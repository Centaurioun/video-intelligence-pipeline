# Lane B — evidence integrity and adversarial falsification

- **Base SHA:** `356c3a532f95bee0cdbffb2b3b121a36e23f6dfe` (branch `controller/gate3/portfolio-v1`)
- **Lane:** B (read-only adversarial certifier). Only repo write: this memo.
- **Model limitation:** this harness runs subagents on deepseek-v4-flash/high; the repository policy in AGENTS.md §21 asks for gpt-5.6-luna/medium, which this harness exposes no per-call override for. Authority governing this wave: the human's explicit instruction to run it.
- **Verdict: FAIL** — the headline M4 claim is falsified. A caller can still make an arbitrary end position count as the stream tail, have it marked `end_is_stream_tail=True` and binding-eligible, have the *real* independent verifier attest `AGREE` with all mandatory self-checks `PASS`, and have `build_receipt` return `m3_would_be_claimable=True` with zero `evidence_errors`. Independently, the receipt's discriminating-VFR gate is a caller-supplied literal that reads no evidence at all.

> The model limitation is a harness fact, not a finding against the plan. The repository has **no** `src/gate3`, `tests/gate3` or `schemas/gate3` at this SHA; the plan is a document. All runtime evidence below comes from a disposable materialisation I wrote for this lane (see Method), not from repository code.

---

## Method (independent materialisation)

I did **not** reuse or re-run `/tmp/g3ev/adversarial.py` (its M4 case is stale by design). I read
`/tmp/g3ev/rehearse.py` and `/tmp/g3ev/full_rehearsal.py` only to learn the fenced-block
convention, then wrote my own materialiser `/tmp/certB/materialize.py` from the plan text and my own
probes.

- Tree: `/tmp/certB/tree` (disposable, git-backed with the authority docs copied; nothing in the
  repository was created/modified except this memo).
- Plan → tree: Tasks T01–T38 in task order (+ the R-15 31-before-30 ordering), Appendix A.1–A.12
  schemas, A.13 `test_schemas.py`, fixture catalog JSON, `scripts/run-gate3-suite.sh`.
- Baseline: **38/38 plan test modules GREEN** (`/tmp/certB/baseline.py`) and the authoritative
  runner `scripts/run-gate3-suite.sh` exits **rc=0**, `modules_executed=38`,
  `resource_failure=null`, `failures=[]` (`/tmp/certB/runner.out`). The plan's own acceptance path
  is green *and does not discriminate* the attack below.
- Probes: `/tmp/certB/attacks.py` (M4, stale-revision, self-check, evidence, discriminating,
  ingress), `/tmp/certB/bypass.py`, `/tmp/certB/combined.py`. Raw results:
  `/tmp/certB/attacks-out.json`, `bypass-out.json`, `combined-out.json`.
- Command shape: `cd /tmp/certB/tree && PYTHONPATH=src:. python3 /tmp/certB/attacks.py`

---

## Attack table

### 1. M4 — fabricated stream-tail binding — **BROKE THE CLAIM**

Fixture `cfr_4s_shape`: measured `pts_ticks=(0,13,25,38,50,63,75,88)`, `nb_frames=8`,
**real tail `duration_ts=100`**, `duration_consistency=MATCH`, real sha256
`e620e16b…07567`.

I passed `refine()` a **caller-built** `container_measurement` dict with the *real* digest (public — a
plain sha256 of the container) and `duration_ts = 1000` (arbitrary, ≠ real tail):

```python
forged = {"source_bytes_sha256": out["sha256"], "nb_frames": m["nb_frames"],
          "duration_ts": 1000, "duration_consistency": "MATCH"}
r = refine(t, (0, 1000), attempt_id="a1000", tool_identity=TOOL, time_domain="source_pts",
           precision="source-pts", source_revision_id="rev-m4",
           source_content_digest=out["sha256"], stream_index=0, container_measurement=forged)
```

Observed (all from `attacks-out.json → M4`):

| Probe | Result |
| --- | --- |
| `1a_forged_ref_blocked` | `null` (not blocked) |
| `1a_forged_end_ticks` | `1000` |
| `1a_forged_end_is_stream_tail` | `true` |
| `1a_forged_is_binding_eligible` | `true` |
| `1a_forged_derivation` | `pts_start_tick->duration_ts_tail_end` |
| `1a_schema_validation_errors` | `[]` (conforms to A.3) |
| `1c_verifier_agreement` | `AGREE` |
| `1c_verifier_mandatory_ok` | `true` |
| `1c_verifier_observation_endpoints` | `true` |
| `1c_verifier_observation_source_bytes_match` | `true` |
| `1d_may_consume_for_pass` | `true` |
| `1e_receipt_m3_claimable` | `true` |
| `1e_receipt_evidence_errors` | `[]` |
| `1e_persisted_measurement_duration_ts` | `100` (real) |
| `1e_persisted_measurement_differs_from_claimed_end` | `true` |

`/tmp/certB/combined.py` additionally persists a measurement whose own `duration_ts=1000`: the receipt
is still `m3_would_be_claimable=true`, `m3_blocked_by=null`, `evidence_errors=[]`, with
`claimed_end=1000`, `real_tail=100`.

**Why the digest check does not save it.** `recompute_tail` requires
`measured_digest == source_content_digest` (`refinement.py:48-49`) — both of which the caller sets,
and the real digest is trivially obtainable. It then recomputes the tail *from the caller's
`duration_ts`*: `tail_end` returns `last + (dur - last) == dur` (`temporal.py:119-124`), and
`recompute_tail` accepts when `computed.end_ticks == end` (`refinement.py:63`). So the "recomputed
tail" is just the caller's number round-tripped. No code compares that number to the container's
measured duration. The verifier then closes the loop by *skipping* the endpoint check whenever the
record says tail: `bool(refinement.get("end_is_stream_tail") and start in pts) or (...)`
(`verify.py:50-51`) — it never re-measures `duration_ts`.

**The plan's own tests already concede this.** `tests/gate3/test_refinement.py:114-134`
(`_measurement()` / `test_validated_measured_stream_tail_binds`) binds a synthetic table with a
hand-built measurement dict carrying the made-up digest `"d1"` and `duration_ts = last+13`, i.e. the
exact number the test wants. The note at `test_refinement.py:154-158` says a "manufactured dict cannot
be smuggled through the measurement channel" — but the fields it declines to consult
(`end_ticks`, `binding_eligible`, `extent_state`, `derivation`) are not the authority; `duration_ts`
is, and it is caller-controlled. The suite only ever tries `duration_ts=70` against a request of 63
(`test_a_recomputed_tail_for_a_different_end_is_blocked`), so it cannot distinguish a real
measurement from a fabricated one.

**Can a fabricated tail EVER bind?** Yes — demonstrated end-to-end, see M4 conclusion.

### 2. Stale-revision cross-binding — **not broken** (one unbound-label caveat)

`cfr_4s_shape` (A, sha `e620e16b…`) and `revision_reencode` (B, sha `f5996bc3…`) share identical
`pts_ticks` but differ in bytes (`same_pts_different_bytes=true`). A refinement declaring B's digest
verified against container A gives `stale_revision_agreement=DISAGREE`,
`source_bytes_match=false` — the byte-identity check is real and closes the stale-revision path.

Caveat (VERIFIED MATERIAL, see Blockers/Non-blocking): the **revision label is not bound**. A
refinement with `source_revision_id="revB-does-not-exist"` but container A's real digest yields
`mislabelled_revision_agreement=AGREE`. The plan asserts at plan:5016-5018 that "(No revision
metadata is emitted by the container measurement; the digest IS the byte identity, so revision
identifiers cannot contradict it)" — only the bytes are pinned; the human-readable revision id is
free text and can name any revision when timing matches.

### 3. Verifier self-check tampering — **not broken** (report-layer fail-closed), **one guard gap**

Against the real persisted report, every tamper was blocked (`attacks-out.json → SELFCHECK`):

| Tamper | `mandatory_ok` | Receipt |
| --- | --- | --- |
| drop `independent_re_derivation` | false (`MISSING_MANDATORY_CHECK`) | `VERIFIER_REPORT_INVALID` |
| set it `SKIPPED` / remove `result` | false | `VERIFIER_REPORT_INVALID` |
| drop / `NOT_OBSERVED` the contract-blob check | false | `VERIFIER_REPORT_INVALID` |
| `checks=[]` / `checks` not a list | false | `VERIFIER_REPORT_INVALID` |
| add an extra `result:"FAIL"` check | false | `VERIFIER_REPORT_INVALID` |
| stored `mandatory_checks_passed=true` while a real check FAILs | false | `VERIFIER_REPORT_INVALID` |
| drop the attestation (checks intact) | true | `VERIFIER_REPORT_INVALID` (`REPORT_HAS_NO_ATTESTATION`) |

`verify_verifier_report` recomputes `mandatory_checks_passed(report)` from the report body and ignores
the stored flag (plan:6287-6290, plan:5126-5142). Good.

**Guard gap (VERIFIED MATERIAL).** `gate_source_files()` is `src/gate3/*.py` — a **non-recursive**
glob (`gate_guard.py:34-35`). A subpackage `src/gate3/sub/evil.py` containing `import gate1` is never
scanned:

```
after_insert_offenders_from_globs      : []            # missed
after_insert_offenders_if_evil_scanned : ["evil.py: import gate1"]   # would have caught it
verifier_gate_ownership_check          : {"result": "PASS", "offenders": []}
```

With a real subject + container, `combined.py` shows **all three** mandatory checks `PASS` and
`mandatory_passed=true` and the receipt claimable, while `src/gate3/sub/evil.py` really contains
`import gate1`. Separately, from a CWD without `src/gate3` the scan is empty and reports `PASS`
(fail-open): `empty_scan_gate_ownership_check={"result":"PASS","offenders":[]}`. So the
"no other-gate imports" mandatory check is non-exhaustive by path and vacuous on an empty scan.

### 4. Receipt evidence handling — **fail-closed for missing/empty/truncated/corrupt**, two soft spots

`attacks-out.json → EVIDENCE`. Missing file → `*_FILE_ABSENT`; empty (0-byte) → `*_UNPARSEABLE`;
truncated report → `VERIFIER_REPORT_UNPARSEABLE`; corrupt → `UNPARSEABLE`; `{}` report →
`REPORT_HAS_NO_ATTESTATION`; `{}` measurement → `CONTAINER_MEASUREMENT_WITHOUT_SOURCE_DIGEST` +
`NAMED_INPUT_DIGEST_MISMATCH`; other digest → `NAMED_INPUT_DIGEST_MISMATCH`; duration
`MISMATCH` → `CONTAINER_MEASUREMENT_DURATION_INCONSISTENT`; `resource_failure` non-null (any token)
→ `RESOURCE_FAILURE`; `passed<=0` → `NO_TESTS_PASSED`. All blocked with an explicit reason. No
default-to-success path found for those cases.

Soft spots (VERIFIED MATERIAL / non-blocking):
- `resource_evidence_path` containing `{}` → **claimable=true**, `errors=[]`. `{"unrelated":1}` →
  **claimable=true**. The resource gate only requires `isinstance(dict)` and
  `resource_failure is None` (plan:6338,6343-6344); it never requires any observed resource field.
- A JSON **list** as resource evidence is blocked (`NO_RESOURCE_EVIDENCE`) but `evidence_errors` is
  **empty** — the block reason is only in `m3_blocked_by`, not the error list.

### 5. Discriminating fixture — **BROKE THE CLAIM**

`build_receipt`'s gate is `("NO_DISCRIMINATING_VFR", discriminating_vfr_passed is True)`
(`receipt.py:158`; plan:6347) — a **caller-supplied boolean**. `build_receipt` never opens any
discriminating evidence (the `inspect.getsource` check in `attacks-out.json → DISCRIMINATING
→ 5c` confirms the string "discriminating" appears only in that literal gate, and
`discriminating-vfr.json` written by the Task-37 script at plan:6481 is never read by the receipt).

| Probe | Result |
| --- | --- |
| `5a`: `discriminating_vfr_passed=True`, **no** `discriminating-vfr.json` present | `m3_would_be_claimable=true`, `m3_blocked_by=null` |
| `5b`: persisted `discriminating-vfr.json` says `discriminating_vfr_passed=false`, caller passes `True` | `m3_would_be_claimable=true` |
| `5d`: `False` / `"yes"` / `None` | `NO_DISCRIMINATING_VFR` (fail-closed) |

So the receipt requires a **literal**, not a fake-mutation-caught discriminator. This is the same
class of defect (M-1/F16) the plan claims to have closed for the verifier attestation.

### 6. Ingress — unknown field handled; **wrong enums silently admitted**

`attacks-out.json → INGRESS`.
- Unknown/extra fields: `validate_candidate(dict(base, zz_unknown=1, another_extra={...}))` →
  `ADMITTED`, `zz_unknown`/`another_extra` **not** in the canonical record
  (`6a_unknown_leaked_into_canonical=false`), preserved in `original_claim` (`6a_preserved_in_
  original_claim=true`), and the record passes A.1 (`6a_record_schema_errors=[]`). Correct.
- Wrong enums that **are** enforced: `evidence_class`, `producer_kind`, `time_domain`,
  `endpoint_semantics` → `REJECTED`; bad `precision` → downgraded.
- Wrong enums that are **silently admitted into canonical fields** (presence-only checks at
  `ingress.py:109-110`, plan:2332-2341):

| field | input | disposition | admitted value | A.1 enum error |
| --- | --- | --- | --- | --- |
| `assertion_status` | `"WAT"` | `ADMITTED` | `"WAT"` | `'WAT' not in ['ACTIVE','UNCERTAIN','NOT_OBSERVED','SUPERSEDED']` |
| `refinement_eligibility` | `"WAT"` | `ADMITTED` | `"WAT"` | `'WAT' not in ['ELIGIBLE','NOT_ELIGIBLE','BLOCKED']` |
| `provider_status` | `"WAT"` | `ADMITTED` | `"WAT"` | `'WAT' not in ['SUCCESS','PARTIAL','FAILED','UNSUPPORTED','ESCALATED']` |

The A.1 schema (plan:7076-7078) is normative and `additionalProperties:false`; the runtime conditional
validation is claimed to AGREE with A.1 (plan:2233-2236). These three enum vocabularies are enforced
in the schema but not in `reject_predicate`/`validate_candidate`, so a schema-invalid canonical
record is emitted as `ADMITTED`. `uncertainty` is `{}` in A.1 so that one is fine.

---

## M4 conclusion

**A fabricated tail CAN bind — yes, unconditionally at the refine() layer, and end-to-end through the
real verifier and the real receipt.**

Exact evidence: for a container whose measured tail is `duration_ts=100` and whose real sha256 is
`e620e16b854817443b1b6876bd6abc208ebd696727fc68e30b15d8ad02307567`, a caller passing
`container_measurement={"source_bytes_sha256": <that real sha>, "nb_frames": 8,
"duration_ts": 1000, "duration_consistency": "MATCH"}` and requesting `(0, 1000)` obtains:

```
end_ticks=1000   end_is_stream_tail=True   binding_eligible=True
method.derivation="pts_start_tick->duration_ts_tail_end"   A.3 schema errors=[]
verifier: agreement=AGREE   mandatory_checks_passed=true
may_consume_for_pass=True
build_receipt -> m3_would_be_claimable=true, m3_blocked_by=null, evidence_errors=[]
```

The only linkage from the measurement to reality is the sha256 field; `duration_ts`, the field that
*is* the tail, is never re-derived or compared to the container. The M4 repair moved the fabrication
from a `tail=` kwarg into a `container_measurement={"duration_ts": ...}` kwarg and added a digest
equality that the caller can satisfy with a public value. The plan's own T17 tests use hand-built
measurement dicts and therefore cannot distinguish the honest case from this one. The
`end_is_stream_tail` bypass at `verify.py:50-51` is what lets the fabricated end survive the one
component whose whole job is independent re-derivation.

---

## Blockers

**VERIFIED BLOCKING — B1. M4 fabricated stream-tail binding reaches a claimable receipt.**
Evidence: `/tmp/certB/attacks-out.json` (`M4.1a_*`, `1c_*`, `1d_*`, `1e_*`),
`/tmp/certB/combined-out.json` (`forged_persisted_measurement_claimable=true`,
`claimed_end=1000`, `real_tail=100`). Code: materialised `src/gate3/refinement.py:46-65,101-107`
(plan:2767-2789,2820-2828), `src/gate3/temporal.py:119-124` (plan:1080-1086),
`src/gate3/verify.py:50-51` (plan:5055-5056), `src/gate3/receipt.py:123-160` (plan:6312-6350).
Reproduction: `cd /tmp/certB/tree && PYTHONPATH=src:. python3 /tmp/certB/attacks.py`.

**VERIFIED BLOCKING — B2. Discriminating-VFR gate is a caller literal with no evidence linkage.**
Evidence: `/tmp/certB/attacks-out.json` (`DISCRIMINATING.5a_no_evidence_claimable=true`,
`5b_persisted_false_but_caller_true_claimable=true`, `5c_build_receipt_reads_discriminating_file`
is true only for the literal gate). Code: `src/gate3/receipt.py:158` (plan:6347); the persisted
`discriminating-vfr.json` (plan:6481-6489) is never consumed by `build_receipt`. A receipt can be
issued with no discriminating fixture ever generated.

**VERIFIED MATERIAL — B3. `stream_index` is entirely unbound in the verification chain.**
`_re_derive` ignores it and `parse_iso_bmff_timing` returns no stream identity (0 occurrences of
`stream_index` in `container.py`, `verify.py`, `receipt.py`). A refinement with `stream_index=99`
over a single-`trak` container yields `stream99_agreement=AGREE`,
`stream99_may_consume_for_pass=true` (`attacks-out.json → STALE`). A binding-eligible claim about a
stream that does not exist can be attested and (given honest other evidence) receipted.

**VERIFIED MATERIAL — B4. The "no other-gate imports" mandatory self-check is non-exhaustive and
fail-open on an empty scan.** `gate_guard.py:34-35` globs only `src/gate3/*.py`; a subpackage
`src/gate3/sub/evil.py` with `import gate1` produces `result:"PASS"` and a claimable receipt with all
three mandatory checks PASS (`/tmp/certB/bypass-out.json`, `/tmp/certB/combined-out.json`,
`gate3_really_imports_gate1="import gate1"`). From a CWD without `src/gate3`, the same check reports
`PASS` with `offenders=[]`.

**VERIFIED MATERIAL — B5. Ingress admits wrong enum values into canonical fields.**
`assertion_status="WAT"`, `refinement_eligibility="WAT"`, `provider_status="WAT"` are all
`ADMITTED` with the bad value retained, and the resulting record fails the normative A.1 enum
(`attacks-out.json → INGRESS.6b_*`). Code: `src/gate3/ingress.py:103,109-110` (plan:2332-2341) vs
A.1 (plan:7076-7078).

---

## Non-blocking observations

1. **The plan's own suite and its authoritative runner are green while the M4 forgery is
   certifiable.** 38/38 modules green (`/tmp/certB/baseline.py`) and
   `scripts/run-gate3-suite.sh` rc=0, `failures=[]` (`/tmp/certB/runner.out`). The suite contains no
   discriminating case for a fabricated tail.
2. **The M3 end-to-end receipt path never exercises the tail exception at all.**
   `scripts/make-gate3-receipt.py` refines `(0, 50)` — a real PTS member — and passes no
   `container_measurement` (plan:6465-6468), so `end_is_stream_tail` is always `False` in the
   production chain. M4's behaviour is only covered by T17/T31 unit tests.
3. **`source_revision_id` is an unbound label.** Only bytes are pinned by digest; a refinement can
   claim any revision id while digesting another revision's bytes when timing matches
   (`mislabelled_revision_agreement=AGREE`). Plan:5016-5018 implies more than is enforced.
4. **Empty-object resource evidence passes.** `{}` and `{"unrelated":1}` satisfy the
   `RESOURCE_EVIDENCE` gate (`claimable=true`); no observed resource field is required
   (plan:6338,6343-6344).
5. **`list_resource` blocks with an empty `evidence_errors` list** — reason only in `m3_blocked_by`.
6. **`duration_consistency` may be omitted.** `tail_end` treats an absent consistency as consistent
   (`temporal.py:117-121`), so the fact tuple is weaker than `measurement_record` implies.
7. **M4's docstring already disclaims the property it then fails to enforce.**
   `recompute_tail` (plan:2762-2765) says the enforced property is "a raw caller-created tail dict
   cannot itself become binding evidence" — a measurement-shaped dict *is* a caller-created dict and
   does become binding evidence.

---

## NOT_OBSERVED

- **No repository Gate-3 runtime exists at this SHA** (`src/gate3`, `tests/gate3`, `schemas/gate3`
  absent); all runtime claims here are observations of my disposable materialisation. I did not and
  cannot verify the plan against a real repository build.
- **Real/protected media, network, model downloads, renders, provider calls:** not executed
  (prohibited). No real-media frame accuracy or editorial claim was tested.
- **Receipt output of the authoritative runner:** `scripts/run-gate3-suite.sh` exited rc=0 but the
  materialised runner wrote only `lease-evidence.json` and `run-manifest.json` under
  `docs/gate3/evidence/`; no `receipt.json` was produced by that path in my tree, so I did not
  observe the runner's own receipt.
- **Whether the M4 defect is exploitable without the attacker knowing the container's real sha256:**
  NOT_OBSERVED as a limitation — in this design the digest is a public property of the bytes, so I
  treat "know the digest" as free; I did not attempt a path that forges a digest.

---

## Residual risk (honest)

Inside the declared boundary (structural + content-addressed provenance, real runtime chain linkage,
fail-closed handling, self-check propagation) the plan does **not** deliver the M4 property it claims:
an arbitrary end can be made the stream tail and receipted. A fabrication-capable adversary (able to
write arbitrary bytes into the evidence directory) remains, as the plan itself states, out of scope —
and my probes deliberately did not need that capability: the M4 and discriminating-VFR findings use
the real verifier, real bytes and real digests, and only invent the *facts* the chain is supposed to
measure. A correct repair would have to (a) re-measure the container inside the verification (or
compare the refinement's end against the verifier's measured `duration_ts`/tail whenever
`end_is_stream_tail` is set), (b) tie the discriminating-VFR claim to a persisted, verifier-linked
discriminator rather than a boolean, (c) bind `stream_index`, and (d) make the ownership guard scan
the whole `src/gate3` tree recursively. Findings B3–B5 are smaller than B1/B2 but independently
reachable and each lets a false claim through a gate the plan describes as mandatory.
