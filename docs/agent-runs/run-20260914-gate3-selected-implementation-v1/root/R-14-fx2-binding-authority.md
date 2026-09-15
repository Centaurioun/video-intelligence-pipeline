# R-14 (corrected) — FX-2: structural eligibility vs authoritative binding eligibility

**Run:** `run-20260914-gate3-selected-implementation-v1`
**Lane:** R4-fx2-binding (`rem/R4-fx2-binding`, worktree `lanes/R4-fx2-binding`)
**Base:** `ec59280d9699c33c11e449a9d272fa2732f391a3`
**Scope of this note:** correction of the lower-level **R-14** ruling, as ordered by the owner ruling
for remediation generation 1 (ledger sec.16, FX-2). It changes no frozen invariant (T1–T11), no
evidence class, no schema, and no canonical contract.

---

## 1. What R-14 said, and exactly what is superseded

R-14 (W2's canonical fixture correction; ledger sec.10d/10e) established that
`gate3.refinement.is_binding_eligible` is **"deliberately a record-shape predicate"**, and on that
basis gave three plan-level fixtures a *self-consistent, hand-written*
`C2_named_byte_binding` entry — e.g. digest `"d"*64`, `pts_ticks [0,13,25,38,50]` — as sufficient
evidence of binding authority:

* `tests/gate3/test_fr11_plan_chain.py` (the comment now removed: *"R-14: this plan-level fixture
  carries a self-consistent named-byte binding entry ... `is_binding_eligible` is deliberately a
  record-shape predicate, so a synthetic plan fixture states the entry"*),
* `tests/gate3/test_plan.py` (`REF`),
* `tests/gate3/test_fr13_no_overlap_invariant.py` (`REFINEMENT`, comment: *"R-14 fixture correction:
  FR-01 requires binding authority to derive from named bytes ... so this fixture carries a
  self-consistent C2 named-byte binding entry"*).

**Superseded, precisely:** R-14's position that a self-consistent *declaration* is sufficient for
**binding** authority, and the fixture corrections that implemented it. R-14's *scope* (a
cross-cutting, assertion-preserving fixture correction under the FR-01 change, made by the root or by
an authorised lane) is **not** superseded and is the authority under which the correction below was
applied. Nothing else in R-14 is affected.

## 2. Governing authority for the correction

* FR-01 (`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` sec.4, verbatim): *"Required
  result: binding-eligible C2 source coordinates/digest/stream derive from named bytes or a verified
  persisted measurement artifact. Caller-provided tables alone cannot create authority. Acceptance:
  forged table/digest/stream against named bytes cannot bind; honest derivation can."*
* FR-11 (same file, verbatim): *"Required result: ... binding-eligible refinement consumption; exact
  decision/refinement/source links; valid supersession identity; structural scope never implies
  production authorization."*
* Owner ruling, ledger sec.16 (FX-2, verbatim): *"Therefore a **shape-only predicate must not by
  itself establish Gate-3 binding authority**. The prior lower-level R-14 ruling is **superseded to the
  extent it permitted forged/unverified refinement authority**."*
* Lane B's preserved exploit: `certification-round-1/lane-b-probes/probe2_binding.py`; confirmed by the
  root at ledger sec.17 (`FX-2 | plan_pins_fabricated_refinement: plan_constructed: true`).

## 3. New split semantics (`src/gate3/refinement.py`)

| Predicate | Meaning | May it grant binding? |
| --- | --- | --- |
| `is_structurally_eligible(record)` | **Shape only.** `produced_by_gate3_refinement_attempt`, `evidence_class == "MEASURED"`, `time_domain ∈ {source_pts, source_frame}`, the C2 entry's self-consistency (`_binding_covers`: byte-binding derivation, entry digest/stream equal to the record's declarations, non-empty non-decreasing integer enumeration with `nb_frames == len(...)`, endpoints members where applicable), the FR-03 tail-evidence shape, and for `source_frame` the retained-enumeration / ordinal-basis / T8 DTS-evidence shape. **Reads no bytes.** | **No.** Documented as shape-only; no production consumer may use it for binding. |
| `is_binding_eligible(record)` | **Authoritative.** `is_structurally_eligible(record)` **and** the FR-01 byte-bound step `_byte_authority_covers`: the C2 entry must carry a `byte_authority` reference, the referenced byte source must be resolved from disk (container path) or from a **persisted** measurement artifact (`verified_measurement_artifact`), and the record's digest, stream, time base and enumeration are matched against the **re-measured** facts. | **Yes** — this is the binding authority surface. |

Facts about the split that make it non-vacuous (all observed, see the lane memo sec.4):

* probe2's fabricated-digest record is `is_structurally_eligible == True` and
  `is_binding_eligible == False`; the split keeps a structural surface for shape consumers while
  denying it authority.
* probe2's *honest-digest / contradicting-enumeration* record is refused because the named bytes
  enumerate `(0,13,25,38,50,63,75,88)`, not `[0,10,20]`.
* A record naming bytes that do not exist, or bytes whose digest is not the declared one, is refused.
* A persisted measurement artifact is admitted only when it is resolvable on disk and internally
  consistent; an **inline** caller-supplied artifact yields a structural record only, because it is
  not persisted and therefore cannot be the FR-01 "verified persisted byte-bound measurement
  artifact".
* Honest `refine(..., container_path=<measured bytes>)` output stays authoritative (FR-01's
  acceptance clause *"honest derivation can"*), including after `EditPlanRevision` deep-freezes it
  (R-13 tolerance).

**Downstream consumption.** `src/gate3/plan.py` (`EditPlanRevision.__post_init__`, FR-11) and
`src/gate3/evidence.py` (`may_consume_for_binding`, FR-01) both consume the **authoritative**
predicate. `plan.py` deliberately does **not** import `is_structurally_eligible`. `src/gate3/
editorial.py` contains **no** binding predicate call at this base (`grep -n "binding"
src/gate3/editorial.py` → no match), so the owner's item 3 required no `ROOT_RESERVED_EDIT_REQUEST`
for it.

## 4. Fixture consequences (assertions byte-identical throughout)

Five existing test modules carried plan-level fixtures whose *only* basis for binding authority was a
declaration. They were re-shaped to carry genuine byte-bound evidence, because FR-01 must not be
weakened to preserve a fixture:

| Fixture | Change | Why |
| --- | --- | --- |
| `test_fr11_plan_chain.binding_ref()` | now calls `refine(..., container_path=<generated cfr_4s_shape bytes>)`; the same identity/link overrides are still applied on top | the fixture's declared digest `"d"*64` names no bytes |
| `test_plan.REF` | same, module-level byte-bound record | same |
| `test_fr13_no_overlap_invariant.REFINEMENT` | same | same |
| `test_fr10_appendix_a_conformance` (A.13 conformance fixture) | the A.13 fixture directory is now durable for the test instead of a `TemporaryDirectory` | this record *was* honest, but the module constructs its plan **after** the fixture block closes, so the re-measured bytes were already deleted |
| `test_schemas` (same A.13 fixture) | same | same |

No assertion was weakened, skipped or deleted: assertion-line counts are 92→92
(`test_fr10_appendix_a_conformance`), 39→40 (`test_fr11_plan_chain`; the +1 is a `raise
AssertionError` inside the new fixture helper, not a test assertion), 15→15
(`test_fr13_no_overlap_invariant`), 1→2 (`test_plan`; the +1 is the word "assertion" in a comment),
40→40 (`test_schemas`).

## 5. Not observed / residual

* **NOT_OBSERVED:** no test drives the persisted-artifact route end to end in the suite; it was
  verified by a throwaway probe only (lane memo sec.4). Adding a permanent test for it was outside
  the packet's named regression list and is left to the owning FR.
* **Residual (liveness):** authoritative eligibility requires the named bytes to be resolvable **at
  predicate time**. A refinement whose container has been deleted is structural only. This is the
  fail-closed reading of FR-01 (authority *derives from* bytes); it is recorded here so downstream
  consumers do not assume a persisted plan re-validates after its source is gone.
