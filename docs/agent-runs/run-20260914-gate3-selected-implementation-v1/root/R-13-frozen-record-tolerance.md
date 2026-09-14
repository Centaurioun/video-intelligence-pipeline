# Root Ruling R-13 — frozen-record tolerance for the byte-binding predicates

**Owner:** Gate-3 root controller (Root Epoch 1)
**Status:** BINDING. Directs W2 (FR-01/02/03) to fix `src/gate3/refinement.py`; confirms W4's
`plan.py` deep-freeze is correct and must not be weakened.
**Trigger:** the ROOT pre-tested W2's integration in a scratch worktree **before** committing it, and
found it breaks three already-green modules with one shared root cause.

## R-13.a — The cross-FR defect

W2's FR-01/02/03 branch was green on its own three RED modules (`test_fr01_source_authority`,
`test_fr02_presentation_ordinal`, `test_fr03_tail_state` — all `OK`, verified by the root). But
integrating its 8 files onto the selected branch produced:

| Module | Result with W2 integrated | Cause |
| --- | --- | --- |
| `test_fr11_plan_chain` | `FAILED (failures=10)` | `ValueError: not a binding-eligible gate3 refinement` |
| `test_schemas` (A.13) | `FAILED (errors=1)` | same |
| `test_fr10_appendix_a_conformance` | `FAILED (errors=1)` | same |
| `test_m3_end_to_end` | `FAILED (errors=1)` | same |

All four originate at `src/gate3/plan.py:42` — W4's FR-11 validation calling
`is_binding_eligible(dict(ref))`.

**Root cause, established by direct experiment (not inference).** W4's `plan.py:_freeze` (lines 16-20)
implements FR-11's *"deep immutable/versioned records"* by converting dicts →
`MappingProxyType` and lists/tuples → `tuple`. W2's byte-binding predicates use **concrete** type
checks, so they cannot see a frozen record:

```
plain dict record:   is_binding_eligible -> True
deep-frozen record:  is_binding_eligible -> False
```

Specifically `_binding_entry` (`refinement.py:111,113`) requires `isinstance(results, list)` and
`isinstance(entry, dict)`, and `_binding_covers` (`:123`) requires `isinstance(enumerated, list)`. A
frozen record presents a `tuple` and a `MappingProxyType`, so the lookup silently returns `None` and
the record is judged non-binding.

## R-13.b — Ruling: the predicates must be immutability-tolerant

FR-11 mandates deep-immutable plan records, and FR-01/FR-03 mandate the byte-binding predicates over
those *same* records. Both requirements are frozen authority, so the predicates must accept any
`Mapping`/`Sequence` rather than concrete `dict`/`list`.

**Explicitly rejected alternatives:**

- thawing the record before checking (`is_binding_eligible(dict(ref))` already shallow-copies; deep
  thawing would defeat FR-11's guarantee and re-introduce the aliasing defect W4 repaired);
- weakening `_freeze` to keep `dict` (same objection);
- relaxing FR-11's requirement to consume `is_binding_eligible` (undoes R-02.h/R11's repair).

**Complete site list the root identified in `src/gate3/refinement.py`** — W2 fixes every one that
inspects a record or a record field:

| Line | Current | Required |
| --- | --- | --- |
| 111 | `isinstance(results, list)` | `(list, tuple)` |
| 113 | `isinstance(entry, dict)` | `Mapping` |
| 123 | `isinstance(enumerated, list)` | `(list, tuple)` |
| 137 | `isinstance(dts, list)` | `(list, tuple)` |
| 146 | `isinstance(uncertainty, list)` | `(list, tuple)` |
| 148 | `isinstance(item, dict)` | `Mapping` |
| 151 | `isinstance(facts, dict)` | `Mapping` |
| 157 | `isinstance(record, dict)` | `Mapping` |
| 166 | `isinstance(record.get("frame_ordinal_basis"), dict)` | `Mapping` |

`refinement.py:177`'s `isinstance(tool_identity, dict)` inspects `refine()`'s **input**, not a frozen
record, so it is acceptable either way.

## R-13.c — Why this was caught before integration

This is the concrete payoff of the root's practice of pre-testing a wave in a scratch worktree before
committing it. W2's own verification was honest and complete *within its own scope* — its three RED
modules were genuinely green — but its lane could not see the interaction with W4's already-integrated
freeze. Had the root integrated on the strength of the lane's self-report, the selected branch would
have carried four regressed modules and the FR-11/FR-10 closures would have appeared to unravel.

## R-13.d — Process consequence (recorded, no authority change)

Every remaining GREEN wave whose FR runs predicates or consumers over plan-owned records must be
checked for the same frozen-record tolerance. The waves at risk and their owners:

| Wave | FR | Frozen-record surface |
| --- | --- | --- |
| W9 | FR-12 | `relations.py` consumes refinement/interval records — must not use concrete `dict`/`list` checks |
| W10 | FR-14 | `qc.py`/`evidence.py` consume attested records |
| W13 | FR-15 | consumes plan, placement, mapping and QC records |
| W14 | FR-10 tail / FR-07-B | consumes the union |

The root's Task 16 gate (`test_fr11_plan_chain` + `test_m3_end_to_end` + A.13 green) is the mechanical
detector for a recurrence.

## R-13.e — Non-claims

No authority added. The ruling applies frozen invariants already in force (FR-01/FR-11 required
results) and closes no FR by itself: FR-01/02/03 remain open until W2's fixed branch is re-verified by
the root on the integrated SHA.

---

## R-13.f — Pre-emptive frozen-record audit of the remaining FR-owned modules (root-completed)

R-13.d flagged W9/W10/W13/W14 as at risk. The root audited every module those waves own for concrete
`isinstance(x, dict)` / `isinstance(x, list)` checks that would silently mis-handle a
`MappingProxyType`/`tuple` record:

| Module | Owner wave | Concrete checks | Risk |
| --- | --- | --- | --- |
| `relations.py` | W9 (FR-12) | 0 | **none** |
| `qc.py` | W10 (FR-14) | 0 | **none** |
| `render_adapter.py` | W13 (FR-15) | 0 | **none** |
| `mapping.py` | W5 (FR-04) | 0 | **none** |
| `timeline.py`, `editorial.py` | — | 0 | **none** |
| `evidence.py` | W8 (FR-06) / W10 | 2 (`isinstance(a, dict)`, `isinstance(a["observations"], list)`) | **low** — `a` is a verifier **attestation**, never a plan-frozen record; attestations are loaded from JSON or built by `verify.py`, and `plan.py:_freeze` is applied only to plan-owned state |
| `receipt.py` | W12 (FR-07-A) | 6 (all guard `report`/`meas`/`res`/`disc`) | **low** — those are **persisted JSON documents** read by `load_persisted_json`, hence real dicts |

**Conclusion:** the R-13 defect class is currently **contained to W2's `refinement.py`**, where the
byte-binding predicates walk a record that `plan.py` genuinely freezes. No repeat is expected in the
remaining waves, and the two low-risk surfaces (`evidence.py`, `receipt.py`) consume JSON documents
rather than frozen plan state.

The root will nevertheless re-run this audit at each integration, because W10 and W13 will *newly*
thread plan-owned records into QC and the render chain, which is exactly where an unseen concrete-type
check could appear. FR-11 + FR-13 + `test_m3_end_to_end` + A.13 remaining green is the mechanical
detector.
