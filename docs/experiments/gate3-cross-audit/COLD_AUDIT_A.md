# Gate 3 Cross-Audit — Cold Baseline Audit: Candidate A

**Audit role:** Fresh Independent Cold Code Auditor  
**Audit branch:** `audit/gate3-cold-code-auditor-v1`  
**Sealed auditor baseline:** `2f983feed2c533ac9d1bb613873485ffb803fc79`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Candidate A implementation SHA:** `b8af3378da7c9b84a07573f5c71ca03ae86f1087`  
**Candidate A freeze-record SHA:** `762d84fbf856d847993846a62ff7901433739f62`  
**Gate-3 maturity:** `M1_CONTRACTED`  
**Audit status:** `SEALED_A_ONLY_BASELINE`

## 1. Independence and evidence boundary

This report is an A-only cold audit against the current Gate-3 authority and approved design. I inspected the frozen Candidate A implementation, its freeze record only for freeze/provenance, and governing repository authority. I did **not** inspect Candidate B, the Challenger-B branch/findings, the Master Auditor branch, or any Master Auditor report. A sentence inside Builder A's freeze record referring to a Master spot-check was not used as audit evidence.

This is primarily a **static code/schema/test/repository audit**. I did not execute the frozen candidate in the target macOS / Python 3.14.7 / FFmpeg 9.0.1 environment. Any claim requiring that environment remains `NOT_OBSERVED`. Disposable predecessor/Linux results recorded by Builder A are not upgraded into target-runtime evidence here.

Severity in this report means:

- **BLOCKER:** can admit a materially false binding/certification result or violates a load-bearing frozen temporal/evidence contract.
- **MAJOR:** substantial authority, traceability, verification, or integration defect requiring targeted repair before relying on the surface.
- **MINOR:** bounded repository/readiness weakness that does not independently invalidate the core architecture.

## 2. Executive disposition

**Disposition: `NEEDS_TARGETED_REPAIR`**

Candidate A is not a wholesale architectural failure. It has a coherent Gate-3-local scaffold, preserves the synthetic/protected-media boundary in several important places, contains the required exact B2-style byte remeasurement attacks, carries the M-8 ingress hardening, and uses exact-rational/T7 measured-span machinery in the intended direction.

However, three static load-bearing defects prevent treating the frozen candidate as a trustworthy source-binding/M3-certification candidate. The defects are concentrated enough to justify targeted repair rather than a fresh redesign.

| Severity | Count |
| --- | ---: |
| BLOCKER | 3 |
| MAJOR | 7 |
| MINOR | 2 |

## 3. Blockers

### B-01 — Binding authority can be self-authored instead of source-byte/derivation bound

**Evidence state:** static code/test inspection; target runtime not required to establish the defect.

`src/gate3/refinement.py` accepts a caller-supplied `PtsTable`, `source_content_digest`, and `stream_index` for ordinary non-tail refinements. It reads named container bytes only for the special tail path. `is_binding_eligible()` then accepts a record largely because it says `produced_by_gate3_refinement_attempt=true`, has `MEASURED`, and names a source binding domain. `src/gate3/evidence.py` has the same weak binding predicate.

The weakness continues into `src/gate3/plan.py`: `EditPlanRevision` accepts a pinned refinement if its dictionary merely contains a truthy `produced_by_gate3_refinement_attempt`. The plan does not call the binding predicate, does not require the full C2 derivation/source identity, and does not prove that the pinned `EditorialDecision` actually names the same refinement/revision represented by the dictionary key. `tests/gate3/test_plan.py` demonstrates the permissiveness by accepting an intentionally skeletal refinement dictionary.

This violates the approved rule that a binding must be a Gate-3 deterministic source-native C2 output with recorded derivation, not a re-labelled or opaque record. An independent verifier is required for technical `PASS`, but the edit-plan consumption boundary itself is already too permissive.

**Repair acceptance condition:** the binding/plan boundary must fail closed unless the refined interval is structurally and provenance-wise tied to the named source revision/stream/measurement derivation, and the editorial decision pins the exact refinement revision it decided on. Add adversarial tests for relabelled/incomplete C2 records, wrong digest/stream/table provenance, and mismatched decision/refinement revisions.

### B-02 — `source_frame` / presentation-order semantics are not implemented according to T2/T8

**Evidence state:** static code/schema/test inspection; target runtime not required to establish the design mismatch.

The approved design defines `source_frame` as a zero-based **presentation-order ordinal** with duplicates retained and requires DTS/reorder evidence when B-frames/reordering are present.

Candidate A does not maintain that distinction:

- `refine()` treats `source_pts` and `source_frame` endpoints identically as members of `PtsTable` and emits `start_ticks` / `end_ticks` for both domains rather than frame ordinals for `source_frame`.
- `PtsTable.ordinal_of()` maps duplicate PTS values to the first occurrence, so reverse PTS→ordinal identity is ambiguous when duplicates are retained.
- `ordinal.py` defines `dts_evidence_required()`, but the requirement is not enforced by refinement or verification.
- `container.py` constructs values named `pts_ticks` by cumulatively expanding `stts`. In ISO-BMFF, `stts` supplies decoding/sample timing; composition offsets needed for reordered presentation timing (`ctts`) are not parsed. Thus a reordered/B-frame stream can be represented as if decode timing were presentation PTS.
- `verify.py` repeats the same PTS-membership logic and does not independently establish source-frame ordinals or required DTS/reorder evidence.
- The synthetic fixture set contains no reorder/B-frame/`ctts` case, and the source-frame path has no discriminating test.

This is a direct violation of frozen T2/T8 and can scramble frame identity while still producing a binding-eligible record.

**Repair acceptance condition:** either correctly derive and verify presentation-order PTS/ordinal evidence including reorder handling, or explicitly fail closed for unsupported/reordered source-frame cases. `source_frame` values must be ordinals, the duplicate-retention basis must be unambiguous, and the verifier must independently re-derive the same facts. Add a discriminating reorder fixture/test or an explicit unsupported-case blocker.

### B-03 — M3 receipt can false-GREEN without proving the mandatory suite ran on the named candidate

**Evidence state:** static certification-chain inspection; target runtime not required to establish the under-binding.

`src/gate3/receipt.py` never consumes or validates the run manifest. `candidate_sha`, `suite_command`, and the number of passed tests are caller-supplied values. The test gate is only `passed > 0`. `scripts/make-gate3-receipt.py` exposes `--candidate-sha` and `--passed` as CLI inputs and can therefore produce `m3_would_be_claimable=true` without proving that the authoritative 38-module serial suite executed successfully against that exact SHA.

`tests/gate3/test_receipt.py` confirms the under-binding: it supplies `candidate_sha='x'`, `passed=1`, hand-authored resource JSON, and expects the receipt to be claimable. The persisted `run-manifest.json` produced by `scripts/run-gate3-suite.sh` is not an input to the receipt at all. The receipt also does not require evidence that the authorized synthetic render round trip and technical-QC chain were actually part of the candidate-certification run.

This creates a static false-GREEN route in the evidence chain even if every individual verifier test is correct.

**Repair acceptance condition:** the certification receipt must be tied to persisted run evidence for the exact candidate SHA, prove the mandatory suite identity/completeness/success, and fail closed on missing/mismatched run-manifest evidence. Any M3-claimability predicate must also require the authorized round-trip/technical-QC evidence that the governing acceptance path says is mandatory, rather than trusting a caller-supplied pass count.

## 4. Major findings

### M-01 — Tail uncertainty/derivation state is not preserved in the C2 record

**Evidence state:** static.

T1 requires a stream-tail interval to retain the tail marker, uncertainty state, and measured/derived boundary provenance. `tail_end()` computes `extent_state` and a derivation, but `refine()` drops that detail from the emitted C2 record apart from choosing a generic tail derivation string. The refinement schema makes `uncertainty` optional and has no required assertion-status/derived-not-observed representation. The result can therefore lose the evidence-state distinction the design explicitly requires.

### M-02 — T10 mapping exactness trusts caller assertions instead of performing the required round trip

**Evidence state:** static.

`MappingArtifact` accepts caller-provided `validated_sample` and `residual`; `validate_hop()` declares an artifact exact whenever the supplied residual is zero. It does not execute sampled round-trip validation against an enumerated PTS sequence and does not prove the transform is exact-rational. `test_mapping.py` only constructs a zero-residual object and observes that it becomes `exact`.

This violates T10's requirement that exactness be established by actual sampled round trip plus exact-rational transform evidence.

### M-03 — `observation_group_key` is not bound to the Stage-attempt idempotency key

**Evidence state:** static.

The approved ingress hardening rule binds the observation-group digest to producer/config/input set **and** the canonical Stage-attempt idempotency key so retries cannot manufacture independent corroboration. Candidate A hashes producer kind, invocation ref, config digest, and input digests, but no Stage-attempt idempotency key is represented or consumed. There is no adversarial retry/grouping test.

### M-04 — Overlap/duplicate relations compare coordinates that may be in incomparable domains

**Evidence state:** static.

`relations.py` compares raw `start`/`end` numbers only. It does not establish equality of source revision, stream, time domain, time base, or compatible mapping before emitting `DUPLICATE` or `OVERLAP`. Two numerically overlapping intervals from different revisions/streams/domains can therefore be declared related as if canonical interval comparison had occurred.

### M-05 — Verifier/run provenance is insufficiently attributable

**Evidence state:** static; target runtime identity itself remains `NOT_OBSERVED`.

The frozen verifier representation requires tool/runtime identity. Candidate A's verifier attestation schema and producer omit `tool_and_runtime_identity`. The verifier attempt ID is deterministically derived from input digest plus verifier ID rather than a distinct run attempt, while the authoritative suite hard-codes `attempt_id='sandbox-linux'` / `idempotency_key='sandbox-linux'`. A later target-Mac execution would therefore not, as written, yield a clean, unique, environment-attributable run identity.

### M-06 — Resource evidence has a separate false-GREEN path

**Evidence state:** static; actual target resource usage remains `NOT_OBSERVED`.

`Lease.evidence()` correctly computes the configured 300 s / 256 MiB / concurrency-1 limits when produced honestly. But the receipt later trusts the persisted `resource_failure` field instead of recomputing consistency from the recorded measurements. A self-inconsistent resource JSON can therefore be accepted. The receipt test itself supplies a minimal hand-authored resource object.

Additionally, `run-gate3-suite.sh` captures its `complete_suite_wall_clock_seconds` before the phase-C `test_suite_budget` subprocess, so the named complete-suite timing excludes part of the authoritative runner. Tests cover the constants/happy path but not ceiling-exceeding or self-inconsistent resource evidence.

### M-07 — L2/L3 immutability, cross-reference, and production-eligibility semantics are too weak

**Evidence state:** static.

The approved L2/L3 model is immutable/versioned and must pin refined intervals, source revisions, and live decisions. Candidate A uses frozen dataclasses but retains mutable nested lists/dicts; a caller can mutate `placements`, `pinned_refinements`, `pinned_decisions`, or an editorial decision's `options_considered` without creating a new revision. The plan digest is then recomputed over mutable content and omits some plan-state fields.

Cross-reference checks are also incomplete: the plan does not prove that the decision's `decided_on_refinement` / revision matches the pinned refinement, nor that source-revision pins match the C2 inputs. Finally, `export_eligible` is simply true for any `REAL` plan with a human decision, even though production export/policy authorization remains explicitly outside current authorization. No production execution occurs here, but the field's semantics overstate current eligibility.

## 5. Minor findings

### m-01 — Run-manifest artifact hashing is incomplete

**Evidence state:** static.

The suite runner hashes only top-level files matched by `glob('*')` under `src/gate3`, `tests/gate3`, and `schemas/gate3`. Nested fixture metadata such as `tests/gate3/fixtures/catalog.json`, scripts, and other execution-relevant surfaces are not covered by that output list. This weakens exact-run traceability even after the larger receipt/run binding problem is repaired.

### m-02 — Heavy-execution lease is vulnerable to a stale global lock

**Evidence state:** static; operational frequency is `NOT_OBSERVED`.

The single-heavy-execution lease is implemented as a fixed temporary lock file with `O_EXCL`. A process crash can leave the lock behind with no owner/PID/age recovery protocol, causing subsequent authorized runs to fail as `lease held`. This is fail-closed rather than unsafe concurrency, so it is a readiness/recovery weakness rather than a correctness blocker.

## 6. Six-dimension assessment

### 6.1 Authority and traceability

**Mixed / repair required.** The candidate is cleanly descended from the declared authority base, the freeze commit is a documentation-only direct child of the implementation SHA, and the implementation diff is Gate-3-local plus the declared `.gitignore` prerequisite. The candidate and freeze record retain `M1_CONTRACTED` and do not claim protected-media/provider/model authorization. Traceability becomes inadequate at run/certification time because exact candidate/suite/run identity is not bound into the receipt.

### 6.2 Implementation correctness

**Not acceptable as frozen.** Exact-rational primitives, T3 snapping, measured-span-first T7 logic, synthetic/real editorial separation, and several local boundaries are directionally sound. The binding path, source-frame/reordering semantics, T10 mapping validation, and tail evidence state contain load-bearing static defects.

### 6.3 Test/adversarial adequacy and false-GREEN risk

**Mixed, with strong B2 coverage but material blind spots.** The discriminating-VFR tests are a substantive positive: they remeasure named bytes, reject caller-tampered VFR labels, reject expected classification asserted over wrong real bytes, reject invented digests, and fail closed when paths are absent.

The larger suite does not adversarially cover the source-frame/reorder path, forged binding records, T10 residual forgery, retry-corrobation grouping, receipt/run-manifest mismatch, receipt candidate-SHA mismatch, resource-evidence inconsistency, or decision/refinement cross-reference mismatches. The receipt happy-path test itself demonstrates a false-GREEN route.

### 6.4 Architecture and integration consistency

**Needs targeted repair.** Gate-3-local ownership and the synthetic-only render boundary are preserved, and technical vs editorial QC remain separated. The critical departures are from T2/T8 source-frame semantics, T10 mapping authority, the binding-only-C2 rule, and the independent evidence chain required for technical certification.

### 6.5 Repository and execution readiness

**Structurally substantial, not certification-ready.** The expected package/test/schema/script surfaces are materialized, generated media is not committed, `.gitignore` contains the Gate-3 artifact prerequisite, and resource constants match authority. The run-manifest/receipt chain, run identity, resource consistency checking, and complete artifact digest coverage need repair. Target Mac/Python/FFmpeg execution remains `NOT_OBSERVED`.

### 6.6 Strategic remaining frontier

The next useful step is **targeted remediation of the identified static blockers/majors before spending scarce local-runtime validation effort on M3 claimability**. DeepSeek/Mac runtime execution cannot repair a static evidence-authority defect merely by making the current tests green. After a repaired frozen SHA exists, the bounded target runtime matrix should then test the exact source-frame/reorder behavior (or explicit fail-closed boundary), B2 attacks, receipt/run binding, resource ceilings, synthetic round trip, persistence, and full serial suite.

This recommendation does not authorize any repair from this auditor branch and does not widen Gate-3 scope.

## 7. Positive controls retained

The audit specifically found these useful properties worth preserving through repair:

- exact B2-style named-byte VFR remeasurement and adversarial tamper coverage;
- explicit digest and measured-stream checks in the verifier/receipt path;
- M-8 constrained ingress-field validation without a schema dependency at ingress;
- measured-span-primary T7 direction and exact-rational time-base implementation;
- Gate-3-local implementation with a guard against imports from other gates;
- synthetic render artifacts explicitly marked `production_eligible=false`;
- synthetic-human decisions barred from real-plan authority;
- editorial QC remains blocked in the synthetic frontier;
- maturity remains `M1_CONTRACTED` and target/protected-media claims remain explicitly unobserved.

## 8. Runtime state / non-claims

The following remain `NOT_OBSERVED` in this Cold A-only audit:

- execution of Candidate A on target macOS;
- Python 3.14.7 compile/test behavior on the target machine;
- FFmpeg/ffprobe 9.0.1 interoperability on the target machine;
- exact frozen-SHA full serial-suite runtime and resource measurements on that machine;
- target filesystem persistence/restart behavior;
- protected/archive-media editing/export;
- provider/model execution;
- real human editorial QC or production export.

The last three are not merely pending tests: they remain outside current authorization.

## 9. Final disposition

`NEEDS_TARGETED_REPAIR`

**Counts:** 3 BLOCKER / 7 MAJOR / 2 MINOR.  
**Gate-3 maturity:** `M1_CONTRACTED` — unchanged.  
**Sealed-audit state after this report:** A-only baseline frozen; no B-only or A-vs-B work performed.
