# Root M Authoritative Subject Binding Final Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close M3-OPEN-2 by making receipt-side M3 claimability depend on a canonically revalidated, byte-bound authoritative refinement record whose subject, interval, source, stream and evidence identity exactly match the verifier observation.

**Architecture:** Add one sanctioned canonical refinement-ID helper, factor the existing QC observation/support binding semantics into a neutral Gate-3 evidence consumer primitive, and make `build_receipt` require an explicit authoritative subject record for positive M3 claimability. Missing authority remains diagnostic-but-nonclaimable. Root M does not modify the K-owned coordinator; Root N will wire the already-available authoritative refinement into the new receipt input.

**Tech Stack:** Python stdlib, existing Gate-3 authority/evidence/refinement primitives, pytest, generated synthetic ISO-BMFF fixtures. No new dependency, resolver service, persistence layer, provider, model or real-media activity.

**Spec:** `docs/superpowers/specs/2026-09-25-root-m-authoritative-subject-binding-final-closure-design.md` (blob `1b09a5361ca4efc18654d4a22e3045d64a01177c`)

## Global Constraints

- Authorized continuation starts from Root-M remote head `32a587a0e1e00ecedc213a4b51afb6a9629efb42`.
- Canonical main remains `72c71b7474968fa2dc88ecf9145489226a4cc986`.
- M3-R1, M3-R2, M-R1, M-R2 and Root-G compatibility are already accepted; do not weaken them.
- `m3_would_be_claimable=True` requires an explicit authoritative refinement record; absence is fail-closed.
- A caller-provided dictionary is not authority merely because it is named authoritative.
- The authoritative refinement must pass its own evidence-digest recomputation, canonical subject-ID rederivation and `is_binding_eligible` byte-authority revalidation.
- Receipt-side named-byte digest and stream identity must equal the authoritative refinement's source/stream identity.
- The matching attestation observation must exactly equal the authoritative refinement's time domain, start, end and stream-tail identity.
- Exact source-native PTS/timebase remains temporal authority; no nominal-FPS or floating-seconds boundary derivation.
- No generic resolver or new persistence contract is introduced in Root M.
- `src/vip_fvs/coordinator.py` and `src/vip_fvs/cli.py` remain read-only; Root N owns caller wiring.
- M3-OPEN-3 remains a separately recorded N/O cold-review debt and is not bundled into this repair.
- No protected/archive media, production render, provider/model activity, Gate promotion, force push or canonical-main mutation.
- Every behavior change uses TDD; unexpected failures use systematic-debugging; terminal claims require fresh verification.
- One active writer at a time for overlapping Gate-3 product paths.

## File Structure

- Modify `src/gate3/refinement.py` — expose/reuse canonical refinement subject-ID derivation without changing refinement semantics.
- Modify `src/gate3/evidence.py` — own the neutral authoritative observation/support binding primitive.
- Modify `src/gate3/qc.py` — delegate its existing M3-R2/interval support binding to the neutral primitive while preserving behavior.
- Modify `src/gate3/receipt.py` — accept authoritative subject input, fail closed when absent/invalid, and include subject-authority errors in M3 claimability gating.
- Modify focused `tests/gate3/**` files; add one dedicated authoritative-subject-binding test module if that keeps the threat matrix readable.
- Modify only Root-M durable state under `.orchestration/software-architecture-completion-20260925-v1/goals/root-m/**`.
- Do not modify `src/vip_fvs/**`, Root-G protected product, schemas, or shared workspace verifier in this continuation.

## Review Focus

1. **Record + digest rewrite with stale subject ID:** changing interval and rehashing the refinement must still refuse because canonical subject identity changes.
2. **Record + digest + subject-ID rewrite:** a completely self-consistent alternate refinement must still refuse against the originally selected caller/attestation subject.
3. **Valid refinement bound to other bytes/stream:** a genuine record for another source or stream must not satisfy this receipt.
4. **Missing authority on old callers:** omission must yield a diagnostic receipt with `m3_would_be_claimable=False`, never an exception or silent legacy success.
5. **Shared primitive migration:** QC's previously accepted positive and negative behavior must remain byte-for-byte semantically equivalent after factoring.

---

### Task 1: Pin the A′ RED threat contract

**Files:**
- Create: `tests/gate3/test_receipt_authoritative_subject_binding.py`
- Modify only if fixture reuse is necessary: `tests/gate3/test_interval_and_subject_set_binding.py`

**Interfaces:**
- Consumes: current `gate3.refinement.refine`, `authority.evidence_digest`, `receipt.verify_verifier_report`, `receipt.build_receipt`.
- Produces: RED tests for missing authority, wrong valid interval, rewritten refinement identity and honest authority.

- [ ] **Step 1: Add a focused honest fixture using only in-repo producers**

Build a synthetic container with `gate3.fixturegen.build_mp4`, parse it, produce the authoritative refinement with `gate3.refinement.refine`, and produce the verifier attestation with `build_verifier_attestation_from_re_derivation`.

The fixture must expose:
- authoritative refinement record;
- its declared `evidence_digest`;
- its `refinement_id`;
- source-byte digest;
- verifier report;
- persisted receipt prerequisites already required by `build_receipt`.

No hand-authored evidence digest is allowed where the producer can create it.

- [ ] **Step 2: Add RED missing-authority claimability test**

Call `build_receipt(..., subject_ref=record["refinement_id"])` without the new authority input.

Assert:

```python
assert receipt["m3_would_be_claimable"] is False
assert "SUBJECT_AUTHORITY_NOT_BOUND" in receipt["errors"]
```

At the current head this must fail because no such gate exists.

- [ ] **Step 3: Add RED valid-member wrong-interval + attestation-rehash test**

Mutate the verifier observation from the authoritative interval to a different pair of valid measured PTS members, recompute the attestation evidence digest, and preserve every pre-existing accepted axis.

Supply the honest authoritative refinement record.

Assert:

```python
assert receipt["m3_would_be_claimable"] is False
assert any("SUBJECT_AUTHORITY_INTERVAL_MISMATCH" in e for e in receipt["errors"])
```

- [ ] **Step 4: Add RED refinement-rewrite tests**

Pin both:

**stale subject ID**
- mutate authoritative `start_ticks` or `end_ticks`;
- recompute refinement evidence digest;
- leave original `refinement_id`.

Expected: refused on canonical subject identity.

**fully recomputed alternate subject**
- mutate interval;
- recompute the canonical-looking subject ID using the producer's current formula in the test only to express the attack;
- recompute evidence digest;
- retain original caller `subject_ref` and attestation subject.

Expected: refused because selected subject identities no longer cross-bind.

- [ ] **Step 5: Add RED alternate-byte-source test**

Produce a second valid refinement over different synthetic container bytes and attempt to use it as authority for the first receipt.

Expected: nonclaimable with source/authority mismatch.

- [ ] **Step 6: Run the RED slice**

Run:

```bash
python -m pytest tests/gate3/test_receipt_authoritative_subject_binding.py -q
```

Expected: new A′ assertions fail on the current product state.

- [ ] **Step 7: Commit RED tests**

```bash
git add tests/gate3/test_receipt_authoritative_subject_binding.py
git commit -m "test(gate3): pin authoritative receipt subject binding"
```

Record exact failing assertions in Root-M durable continuation evidence.

---

### Task 2: Expose one canonical refinement subject-ID primitive

**Files:**
- Modify: `src/gate3/refinement.py`
- Test: `tests/gate3/test_receipt_authoritative_subject_binding.py`
- Test: existing refinement tests discovered by `git grep "refinement_id" tests/gate3`

**Interfaces:**
- Produces:
  - `canonical_refinement_id(*, attempt_id, source_revision_id, stream_index, start_ticks, end_ticks, time_domain, source_content_digest) -> str | None`
- Consumes: no new external dependency.

- [ ] **Step 1: Add RED direct helper tests**

Assert that the helper:
- reproduces an honest producer's exact `refinement_id`;
- returns/refuses non-authority for bool/float stream or endpoints;
- returns/refuses missing/empty identity strings;
- changes identity when start/end/source digest/stream/time-domain changes.

Use the repository's existing exact-type conventions.

- [ ] **Step 2: Implement the helper in `src/gate3/refinement.py`**

Exact public signature:

```python
def canonical_refinement_id(
    *,
    attempt_id: str,
    source_revision_id: str,
    stream_index: int,
    start_ticks: int,
    end_ticks: int,
    time_domain: str,
    source_content_digest: str,
) -> str | None:
    ...
```

It must use the producer's existing preimage formula exactly and return the full persisted `ref_<16 hex>` identifier.

Do not add fields to the identity preimage in this task; doing so would silently migrate existing refinement identity.

- [ ] **Step 3: Make `refine()` call the shared helper**

Replace the inline identity calculation for both binding and named non-binding refinement records where the existing formula is semantically identical.

If a non-binding path intentionally permits malformed endpoint values that the canonical binding helper refuses, preserve its existing non-binding identity path rather than widening the new helper.

- [ ] **Step 4: Run refinement + A′ focused tests**

Run the new test module plus existing Gate-3 refinement test files.

Expected: helper tests GREEN; Task-1 receipt tests may remain RED until later tasks.

- [ ] **Step 5: Commit**

```bash
git add src/gate3/refinement.py tests/gate3/test_receipt_authoritative_subject_binding.py
git commit -m "refactor(gate3): expose canonical refinement subject identity"
```

---

### Task 3: Factor a neutral authoritative observation-binding primitive

**Files:**
- Modify: `src/gate3/evidence.py`
- Modify: `src/gate3/qc.py`
- Test: `tests/gate3/test_qc_observed_evidence_ref_binding.py`
- Test: `tests/gate3/test_interval_and_subject_set_binding.py`
- Test: `tests/gate3/test_receipt_authoritative_subject_binding.py`

**Interfaces:**
- Produces:
  - `authoritative_observation_binding(record, attestation, *, source_content_digest: str, expected_subject_ref: str | None = None) -> str | None`
- Consumes:
  - Task-2 `canonical_refinement_id(...)`;
  - existing `authority.assert_evidence_digest`;
  - existing `may_consume_for_binding`;
  - current exact observation/evidence-ref semantics.

- [ ] **Step 1: Add RED direct primitive tests**

For an honest refinement + attestation:

```python
identity = authoritative_observation_binding(
    record,
    attestation,
    source_content_digest=record["source_content_digest"],
    expected_subject_ref=record["refinement_id"],
)
assert identity == record["evidence_digest"]
```

Pin `None` for:
- stale canonical subject ID;
- wrong expected subject;
- missing/malformed/mismatched refinement evidence digest;
- non-binding refinement;
- wrong source digest;
- missing or duplicate matching observation;
- wrong `observed_evidence_ref`;
- interval/time-domain/tail mismatch;
- non-exact tick/reference types;
- MATCHED record substitution.

- [ ] **Step 2: Implement the neutral primitive in `src/gate3/evidence.py`**

The primitive must perform, in fail-closed order:

1. require a refinement-like MEASURED record;
2. rederive canonical refinement ID from the record and require equality with stored `refinement_id`;
3. when `expected_subject_ref` is supplied, require exact equality with the canonical/stored subject;
4. recompute and verify the record's refinement `evidence_digest`;
5. require `may_consume_for_binding(record)` / `is_binding_eligible(record)`;
6. require record source digest equals `source_content_digest`;
7. isolate exactly one matching attestation observation;
8. require exact interval/time-domain/tail equality;
9. require exact `observed_evidence_ref == recomputed refinement evidence digest`;
10. return that recomputed evidence identity, else `None`.

Do not call caller-supplied methods/resolvers.

- [ ] **Step 3: Make QC delegate without changing its public behavior**

Keep the current public/import compatibility of:

`gate3.qc.may_consume_for_binding_origin(...)`

by turning it into a thin wrapper over `evidence.authoritative_observation_binding(...)`.

Do not leave a second independent interval/evidence-ref implementation in QC.

- [ ] **Step 4: Run QC regression locks**

Run:

```bash
python -m pytest   tests/gate3/test_qc_observed_evidence_ref_binding.py   tests/gate3/test_interval_and_subject_set_binding.py   tests/gate3/test_third_continuation_falsification.py   tests/gate3/test_third_continuation_honest_path.py   -q
```

Expected: all existing QC semantics remain GREEN.

- [ ] **Step 5: Commit**

```bash
git add src/gate3/evidence.py src/gate3/qc.py         tests/gate3/test_qc_observed_evidence_ref_binding.py         tests/gate3/test_interval_and_subject_set_binding.py         tests/gate3/test_receipt_authoritative_subject_binding.py
git commit -m "refactor(gate3): unify authoritative observation binding"
```

---

### Task 4: Gate receipt claimability on authoritative subject authority

**Files:**
- Modify: `src/gate3/receipt.py`
- Test: `tests/gate3/test_receipt_authoritative_subject_binding.py`
- Modify as required for honest-path API adaptation:
  - `tests/gate3/test_receipt_honest_path_preservation.py`
  - `tests/gate3/test_receipt_binding_falsification.py`
  - `tests/gate3/test_receipt_named_byte_binding.py`
  - `tests/gate3/test_receipt_attestation_digest_binding.py`
  - `tests/gate3/test_gate3_qc_receipt_negative_controls.py`

**Interfaces:**
- Produces:
  - `build_receipt(..., authoritative_subject_record=None)`
  - named receipt error `SUBJECT_AUTHORITY_NOT_BOUND`
  - deterministic subject-authority mismatch errors.
- Consumes: Task-3 `authoritative_observation_binding(...)`.

- [ ] **Step 1: Extend `build_receipt` with one keyword-only semantic input**

Add:

```python
authoritative_subject_record=None
```

to the existing keyword-only signature.

Do not add a resolver/path/persistence parameter.

- [ ] **Step 2: Add one receipt-side authority validation helper**

Implement a private helper in `receipt.py`, for example:

```python
def authoritative_subject_errors(
    record,
    attestation,
    *,
    subject_ref,
    source_content_digest,
    measured_stream_index,
) -> list[str]:
    ...
```

It must:
- report `SUBJECT_AUTHORITY_NOT_BOUND` when absent;
- call the neutral binding primitive;
- distinguish at least canonical-subject mismatch, source/stream mismatch and interval/evidence binding failure where deterministic diagnosis is available;
- never raise on malformed attacker-controlled input.

Do not reimplement canonical hashing or interval logic locally.

- [ ] **Step 3: Add subject authority to the claimability gate**

The authority errors must be included in the receipt's accumulated `errors`.

Add a named gate such as:

```
SUBJECT_AUTHORITY_NOT_BOUND
```

or `SUBJECT_AUTHORITY_INVALID` according to the exact cause.

The central rule is:

```
m3_would_be_claimable = blocked is None and not module_errs and not subject_authority_errors
```

Do not allow another positive axis to override subject-authority failure.

- [ ] **Step 4: Preserve diagnostic receipt behavior**

When authority is absent/invalid:
- return a receipt object;
- preserve all other independently derived diagnostics;
- set `m3_would_be_claimable=False`;
- record the exact authority refusal;
- do not raise merely because an older caller omitted the new input.

- [ ] **Step 5: Update honest Gate-3 receipt tests**

Every test that legitimately expects positive `m3_would_be_claimable` must now supply the exact authoritative refinement produced by its own fixture.

Negative tests that never reach claimability may omit it only when the omission is itself the intended blocker; otherwise supply honest authority so the tested axis stays discriminating.

Do not mechanically add a fake dictionary just to make tests green.

- [ ] **Step 6: GREEN the A′ focused suite**

Run:

```bash
python -m pytest   tests/gate3/test_receipt_authoritative_subject_binding.py   tests/gate3/test_receipt_honest_path_preservation.py   tests/gate3/test_receipt_binding_falsification.py   tests/gate3/test_receipt_named_byte_binding.py   tests/gate3/test_receipt_attestation_digest_binding.py   tests/gate3/test_gate3_qc_receipt_negative_controls.py   -q
```

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add src/gate3/receipt.py tests/gate3
git commit -m "fix(gate3): bind receipt claimability to authoritative refinement"
```

---

### Task 5: Quantify and freeze the Root-N caller convergence delta

**Files:**
- Create/update only Root-M durable state:
  - `.orchestration/software-architecture-completion-20260925-v1/goals/root-m/**`
- Do not modify `src/vip_fvs/coordinator.py`.

**Interfaces:**
- Consumes: Task-4 new `build_receipt(... authoritative_subject_record=...)`.
- Produces: exact N integration contract.

- [ ] **Step 1: Run the current K-owned coordinator path without modification**

Exercise the existing synthetic coordinator scenarios that reach Gate-3 receipt construction.

Expected after A′:
- the old caller omits authoritative subject input;
- receipt remains diagnostic;
- `m3_would_be_claimable=False`;
- no false `CLAIMABLE` state may be produced from receipt authority.

Record any current test failures caused solely by this intentional cross-root contract delta.

- [ ] **Step 2: Prove the caller already possesses the correct record**

Record repository evidence that the coordinator's local variable `authoritative` is:
- the exact measured refinement record;
- already passed into `QCReport.support_records`;
- therefore the intended Root-N wiring input.

No new lookup/resolver is required.

- [ ] **Step 3: Record the exact Root-N patch contract**

Durably record:

```
ROOT_N_M_RECEIPT_AUTHORITY_WIRING:
  caller: src/vip_fvs/coordinator.py
  call: gate3.receipt.build_receipt(...)
  add: authoritative_subject_record=authoritative
  no_new_resolver: true
```

Do not apply the patch in Root M.

- [ ] **Step 4: Add a synthetic direct-call positive integration test within Gate-3 authority**

Use the exact same authoritative refinement shape that the coordinator produces and prove:

`build_receipt(... authoritative_subject_record=authoritative)["m3_would_be_claimable"] is True`

when every other M3 gate is honest.

This separates “Root M API works” from “Root N has not wired the K-owned caller yet”.

- [ ] **Step 5: Commit durable delta + focused test**

Commit the exact cross-root convergence record and the Gate-3 positive test.

---

### Task 6: Fresh non-author threat-cycle falsification

**Files:**
- Create/update Root-M falsification evidence under:
  `.orchestration/software-architecture-completion-20260925-v1/goals/root-m/**`
- Add regression tests only for newly confirmed load-bearing defects.

**Interfaces:**
- Consumes: integrated Task-1..5 product candidate.
- Produces: independent falsification result and bounded repair requirements if any.

- [ ] **Step 1: Dispatch a fresh A′ identity-forgery lane**

Attack:
- attestation valid-member interval rewrite + rehash;
- refinement interval rewrite + refinement rehash + stale subject ID;
- refinement interval rewrite + recomputed subject ID + digest against original selected subject;
- source revision rewrite;
- attempt ID rewrite;
- time-domain rewrite;
- stream rewrite.

- [ ] **Step 2: Dispatch a fresh byte-authority lane**

Attack:
- valid refinement over alternate bytes;
- same-shaped bytes with different digest;
- alternate stream;
- deleted/changed named byte source after refinement production;
- malformed persisted measurement authority;
- tail authority mismatch.

- [ ] **Step 3: Dispatch a fresh composition/regression lane**

Re-run:
- M3-R1 attestation digest attacks;
- M3-R2 observed-evidence-ref attacks;
- M-R1 named-byte stream attacks;
- M-R2 endpoint-membership attacks;
- subject-set laundering;
- verifier-attempt mismatch;
- QC positive/negative matrix.

- [ ] **Step 4: Run honest-path lane**

At minimum:
- CFR source-PTS;
- VFR;
- audio-first sole-video stream ordinal 1;
- stream tail;
- B-frame/composition offsets;
- duplicate PTS;
- 30000/1001 rational timing;
- multi-subject attestation with one exact selected authoritative subject.

- [ ] **Step 5: Repair only confirmed load-bearing defects**

For each:
1. parent reproduces;
2. systematic-debugging;
3. RED regression;
4. smallest repair;
5. focused GREEN;
6. independent re-attack.

If a finding requires a new resolver/persistence architecture, shared attestation digest migration, or K-owned caller edit, stop and route it rather than widening Root M silently.

- [ ] **Step 6: Commit any bounded repairs separately**

One causal defect family per commit.

---

### Task 7: Final Root-M verification and durable handoff

**Files:**
- Modify: `.orchestration/software-architecture-completion-20260925-v1/goals/root-m/handoff.json`
- Update Root-M problem/falsification records.

**Interfaces:**
- Consumes: final Root-M product state.
- Produces: exact product SHA and N-ready contract delta.

- [ ] **Step 1: Run complete Gate-3 + Root-G compatibility suites**

Run the canonical Root-M Gate-3 suite plus the frozen Root-G compatibility subset.

Expected: no unexplained Gate-3/Root-G failure.

- [ ] **Step 2: Run complete `tests/gate3` and `tests/vip_fvs`**

Classify results exactly.

If `tests/vip_fvs` contains failures solely because the read-only coordinator has not yet supplied `authoritative_subject_record`, record them as the exact Root-N convergence delta rather than weakening the new gate.

Any unrelated regression is a Root-M blocker.

- [ ] **Step 3: Run whole repository tests**

Record:
- total passes;
- skips/xfails;
- exact failures.

No failure may be called “expected” unless its causal path is independently shown to be exactly the intentional unwired Root-N caller contract.

- [ ] **Step 4: Run final targeted threat locks**

Require PASS for:
- canonical subject-ID rederivation;
- refinement evidence digest;
- byte-binding revalidation;
- source/stream cross-binding;
- exact interval identity;
- missing-authority fail-closed;
- all accepted M3-R1/R2 and M-R1/R2 locks.

- [ ] **Step 5: Parse Root-M durable JSON and audit scope/secrets**

Use stdlib JSON for every Root-M `*.json`.

Confirm:
- no out-of-scope product path;
- no protected-media activity;
- no provider/model activity;
- no production render;
- no main mutation;
- no force push.

- [ ] **Step 6: Record SHA semantics**

`PRODUCT_TERMINAL_SHA` = last source/test-changing commit.

Final durable branch head may be a docs/state-only child and must be reported separately after push/fetch read-back.

- [ ] **Step 7: Update handoff success fields**

Require:

```
ROOT_M_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE

M3_R1_ATTESTATION_EVIDENCE_DIGEST=PASS
M3_R2_OBSERVED_EVIDENCE_REF=PASS

RECEIPT_AUTHORITATIVE_SUBJECT_INPUT=PASS
AUTHORITATIVE_REFINEMENT_EVIDENCE_IDENTITY=PASS
AUTHORITATIVE_REFINEMENT_CANONICAL_SUBJECT_ID=PASS
AUTHORITATIVE_REFINEMENT_BYTE_BINDING=PASS
RECEIPT_SUBJECT_IDENTITY_CROSS_BINDING=PASS
RECEIPT_INTERVAL_IDENTITY_CROSS_BINDING=PASS
RECEIPT_SOURCE_STREAM_CROSS_BINDING=PASS
MISSING_SUBJECT_AUTHORITY_FAIL_CLOSED=PASS

PRIOR_M_R1_STREAM_BINDING=PASS
PRIOR_M_R2_ENDPOINT_MEMBERSHIP=PASS
ROOT_G_COMPATIBILITY=PASS

ROOT_N_M_RECEIPT_AUTHORITY_WIRING=PENDING_EXACT_K_CALLER_PATCH

PROTECTED_MEDIA_ACTIVITY=NONE
PRODUCTION_RENDER_ACTIVITY=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
```

Root M may still be accepted for Root N with the exact caller-wiring delta pending **only if** omission is fail-closed and no false-positive claimability remains.

- [ ] **Step 8: Non-force push, fetch and read back**

Prove:
- local Root-M HEAD == remote Root-M HEAD;
- canonical main unchanged.

- [ ] **Step 9: Terminal response**

Return:

```
STATUS=
PROGRAM_ID=software-architecture-completion-20260925-v1
ROOT_ID=root-m-editorial-render-qc-software-closure

FINAL_A_PRIME_START_SHA=32a587a0e1e00ecedc213a4b51afb6a9629efb42
PRODUCT_TERMINAL_SHA=
FINAL_REMOTE_ROOT_M_SHA=
REMOTE_DURABILITY=

RECEIPT_AUTHORITATIVE_SUBJECT_INPUT=
AUTHORITATIVE_REFINEMENT_EVIDENCE_IDENTITY=
AUTHORITATIVE_REFINEMENT_CANONICAL_SUBJECT_ID=
AUTHORITATIVE_REFINEMENT_BYTE_BINDING=
RECEIPT_SUBJECT_IDENTITY_CROSS_BINDING=
RECEIPT_INTERVAL_IDENTITY_CROSS_BINDING=
RECEIPT_SOURCE_STREAM_CROSS_BINDING=
MISSING_SUBJECT_AUTHORITY_FAIL_CLOSED=

M3_R1_ATTESTATION_EVIDENCE_DIGEST=
M3_R2_OBSERVED_EVIDENCE_REF=
M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING=
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION=
ROOT_G_COMPATIBILITY=

TEST_SUMMARY=
WORKSPACE_VERIFIER=
FRESH_FALSIFICATION_RESULT=

OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS=
ROOT_N_M_RECEIPT_AUTHORITY_WIRING=
REMAINING_N_O_RESIDUALS=

PROTECTED_MEDIA_ACTIVITY=NONE
PRODUCTION_RENDER_ACTIVITY=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO

HANDOFF_PATH=.orchestration/software-architecture-completion-20260925-v1/goals/root-m/handoff.json

NEXT_SAFE_ACTION=OWNER_COORDINATOR_REVIEW_FINAL_ROOT_M; DO_NOT_MERGE_MAIN
```

## Execution Order

```
Task 1 RED threat locks
  ↓
Task 2 canonical refinement ID
  ↓
Task 3 neutral authoritative observation binding
  ↓
Task 4 receipt claimability gate
  ↓
Task 5 freeze exact Root-N caller delta
  ↓
Task 6 fresh falsification
  ↓
Task 7 final verification + handoff
```

Tasks 2–4 overlap shared Gate-3 product paths conceptually and should be integrated sequentially by one writer. Fresh read-only falsification lanes may run in parallel only after the candidate product state is frozen.
