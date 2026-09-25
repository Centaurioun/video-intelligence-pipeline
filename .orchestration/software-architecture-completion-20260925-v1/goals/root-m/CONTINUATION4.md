# Root M — FINAL A-prime authoritative subject-binding continuation (authority + plan)

Continuation of the existing Root-M session. Not a new Goal. Not Root N. Not empirical/protected-media execution.
The owner-approved architecture is FINAL and is not to be re-brainstormed:

```
A_PRIME = CANONICALLY_REVALIDATED · BYTE_BOUND · AUTHORITATIVE_REFINEMENT · CROSS_BOUND_TO_ATTESTATION
```

## Authority anchors (all independently verified at continuation start)

| anchor | value | verification |
|---|---|---|
| Continuation prompt | blob `00d3de2c3233f76d2271dab84ae990fef70ff7fb` | `git rev-parse origin/planning/…:docs/handoffs/software-architecture-completion-20260925-v1/prompts/ROOT_M_FINAL_A_PRIME_AUTHORITATIVE_SUBJECT_BINDING_CONTINUATION.md` == expected |
| Owner-approved design | blob `1b09a5361ca4efc18654d4a22e3045d64a01177c` | `docs/superpowers/specs/2026-09-25-root-m-authoritative-subject-binding-final-closure-design.md` |
| Owner-approved plan | blob `829dce4682cf2eb4abf92ae96057f1556a305068` | `docs/superpowers/plans/2026-09-25-root-m-authoritative-subject-binding-final-closure-plan.md` |
| AUTHORIZED_CONTINUATION_START_SHA | `32a587a0e1e00ecedc213a4b51afb6a9629efb42` | local Root-M HEAD == remote Root-M head |
| Canonical main | `72c71b7474968fa2dc88ecf9145489226a4cc986` | `git ls-remote origin refs/heads/main` |
| Master design blob | `bd82a8a878ff28771ff57f98ad617655869c1df7` | `git cat-file -t` = blob |
| Master plan blob | `54a882314f2abcb3e9dacb18c0fd478837591373` | `git cat-file -t` = blob |
| Start baseline | `tests/gate3 tests/vip_fvs` 1653 passed · full `tests` 1899 passed · Root-G 8-file subset 132 passed | run in the Root-M worktree |

Authority order: this continuation prompt > approved A-prime design > approved plan > master design/plan >
prior Root-M records > implementation choices.

## Scope rulings (owner, binding)

- **M3-OPEN-2 is INSIDE final closure and may not be deferred.**
- **M3-OPEN-3 remains** `NON_LOAD_BEARING_SHARED_IDENTITY_CONTRACT_DEBT` routed to N/O cold review; it is not
  bundled unless fresh evidence proves it load-bearing. Do not enlarge
  `authority._ATTESTATION_EVIDENCE_FIELDS`, do not migrate attestation digests.
- **`src/vip_fvs/coordinator.py` is read-only.** The exact Root-N convergence delta is FROZEN as a record
  (see `ROOT_N_M_RECEIPT_AUTHORITY_WIRING` in `handoff.json`), not implemented.
- No resolver, no persisted-path readback, no receipt-claimability-from-QC, no deprecation of
  `m3_would_be_claimable`, no attestation-projection migration.

## Parent adjudication A-prime-1 (the one genuine plan ambiguity)

**Ambiguity.** Prompt §8 item 1 requires the neutral primitive to prove "record is a MEASURED refinement-like
support record", which read literally makes MATCHED support unconsumable. Prompt §9/plan Task-3 Step 3/Step 4
require `gate3.qc.may_consume_for_binding_origin` to become a thin wrapper over that primitive while
"all accepted QC positive and negative semantics must remain unchanged" and the existing QC locks stay GREEN.
Those two readings are mutually exclusive, because `tests/gate3/test_qc_observed_evidence_ref_binding.py`
contains an ACCEPTED MATCHED positive control asserted through BOTH `may_consume_for_binding_origin` AND
`QCReport.status == "PASS"`, and `evidence.may_consume_for_pass` explicitly admits
`evidence_class in ("MEASURED","MATCHED")`.

**Ruling (final).** The primitive performs KIND-SPECIFIC proofs:
- `MEASURED` (refinement authority): all of prompt §8 items 1–9 — kind admission, source-digest equality,
  evidence-identity recomputation and declared cross-check, `expected_subject_ref` equality,
  `canonical_refinement_id` equality with the stored `refinement_id`, `may_consume_for_binding` /
  `is_binding_eligible` byte-authority revalidation, exactly-one matching observation, exact
  interval/time-domain/tail identity, exact 64-lowercase-hex `observed_evidence_ref` equal to the recomputed
  identity.
- `MATCHED`: the existing MATCHED semantics preserved exactly (kind admission, source-digest equality,
  evidence-identity recomputation under `RECORD_KIND_MATCHED` and declared cross-check,
  `expected_subject_ref` equality when supplied, exactly-one matching observation, evidence-ref shape +
  equality) and NO interval/canonical-ID/byte-binding proofs, because a MATCHED record carries no byte-bound
  interval.

**Why this satisfies every explicit constraint.** "MATCHED support is not refinement interval authority under
A-prime" holds, because MATCHED can never satisfy the refinement-authority proofs, so it can never become
receipt subject authority — and the receipt lane additionally requires the supplied record to be
`evidence_class == "MEASURED"` before treating it as authority. QC's accepted positive and negative semantics
are byte-for-byte unchanged, so `tests/gate3/test_qc_observed_evidence_ref_binding.py` and
`test_interval_and_subject_set_binding.py` stay GREEN with ZERO edits. There is exactly ONE implementation of
the interval/evidence-ref binding, so no divergent second implementation is retained.

## Task order (owner-frozen)

```
Task 1 RED threat locks            (tests/gate3/test_receipt_authoritative_subject_binding.py)
  ↓
Task 2 canonical refinement ID     (src/gate3/refinement.py::canonical_refinement_id)
  ↓
Task 3 neutral observation binding (src/gate3/evidence.py::authoritative_observation_binding + qc delegation)
  ↓
Task 4 receipt claimability gate   (src/gate3/receipt.py::build_receipt(authoritative_subject_record=…))
  ↓
Task 5 freeze exact Root-N caller delta (durable record + direct-call positive integration test)
  ↓
Task 6 fresh non-author threat-cycle falsification (4 read-only lanes)
  ↓
Task 7 final verification + durable handoff
```

Lane plan: one writer lane carries Tasks 1–3 (overlapping Gate-3 product paths, sequential, one commit per
task), a successor writer lane carries Task 4 plus Task 5 Step 4 (it owns `src/gate3/receipt.py` and the
honest-path receipt test adaptations), the parent owns Task 5 Steps 1–3 durable records and Task 7, and four
fresh read-only lanes carry Task 6 after the candidate product state is frozen.

## Known intentional cross-root delta (must be classified, never "fixed")

`src/vip_fvs/coordinator.py:330-338` derives `local_slice_passed`, `receipt_status` and
`gate3_claimability_status="CLAIMABLE"` directly from `gate3_receipt["m3_would_be_claimable"]`. After Task 4
that caller omits `authoritative_subject_record`, so its receipt becomes diagnostic and NON-claimable by
construction. Prompt §17 and plan Task-7 Step 2 require exactly that outcome to be proven causal,
fail-closed, and recorded by exact test name — together with the frozen patch
(`add: authoritative_subject_record=authoritative`, `no_new_resolver: true`) — rather than weakening A-prime
or editing the K-owned caller.
