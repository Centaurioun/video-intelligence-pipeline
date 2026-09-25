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

## Ratified implementation adjudications (Tasks 1–4)

The Tasks 1–3 lane surfaced five implementation adjudications; the parent RATIFIED all five after
independent verification:

- **A-PRIME-2 (wording)** — the receipt record's accumulated list key is `evidence_errors`, not the
  plan's shorthand `errors`. The authority errors append to the existing key; no new key was invented.
- **A-PRIME-3 (LOAD-BEARING, ratified)** — an unconditional canonical-subject rederivation inside the
  shared binding implementation is mutually exclusive with the ACCEPTED lock
  `test_third_continuation_falsification.py::test_f3_qc_duplicate_evidence_two_subjects_one_identity_is_blocked`,
  which asserts `QCReport.status == "PASS"` for a NON-canonical alias subject key and must stay green
  with zero edits (prompt §9). Therefore the canonical-subject proof belongs to A-prime SUBJECT
  AUTHORITY, not to the QC consuming seam: `evidence.authoritative_observation_binding` enforces the
  full refinement-authority proof set, while `evidence.observed_support_origin` (the QC seam) preserves
  the accepted semantics. Both are thin entry points over ONE shared implementation
  (`evidence._observation_binding_identity`), so there is exactly one copy of each predicate and no
  divergent second implementation. MATCHED can never become receipt subject authority, because the
  receipt additionally requires `evidence_class == "MEASURED"`.
- **A-PRIME-4 (LOAD-BEARING, ratified)** — the accepted QC efficacy locks neutralize
  `gate3.qc._interval_identity_matches` / `gate3.qc._is_evidence_ref` to prove the consuming seam is
  load-bearing. Those module-level names are retained in `qc.py` as bindings imported from their single
  owner (`gate3.evidence`) and are injected into the shared implementation at call time, so the locks
  stay meaningful. The RECEIPT path uses the evidence-native defaults, so a QC monkeypatch cannot
  influence A-prime authority.
- **A-PRIME-5 (naming, ratified)** — the RED nodes assert the `SUBJECT_AUTHORITY` family prefix, with
  `SUBJECT_AUTHORITY_NOT_BOUND` and `SUBJECT_AUTHORITY_INTERVAL_MISMATCH` frozen verbatim; the Task-4
  lane installed the 12-axis admitted per-cause set.

Verified post-integration state (parent-run): `tests/gate3` 1214 passed / 0 failed; `tests/vip_fvs`
3 failed / 557 passed; `tests/gate3 tests/vip_fvs` 3 failed / 1771 passed; Root-G 8-file subset 132
passed; `src/vip_fvs/coordinator.py` byte-identical to base. The three `tests/vip_fvs` failures are the
frozen cross-root Root-N delta recorded in `root_n_receipt_authority_wiring.json`.

## Task 5 — frozen Root-N wiring (parent-executed)

Steps 1–3 are recorded in `root_n_receipt_authority_wiring.json`: the unmodified coordinator path was
probed and produced a VALID diagnostic receipt (`m3_would_be_claimable=False`,
`m3_blocked_by="SUBJECT_AUTHORITY_NOT_BOUND"`, `evidence_errors==["SUBJECT_AUTHORITY_NOT_BOUND"]`,
`advisory_errors==[]`, `maturity_claimed="M1_CONTRACTED"`, no exception); the AST keyword set of the
coordinator's `build_receipt` call was extracted (14 keywords, none of them the new one, with
`authoritative` already a local); and the exact patch was frozen as
`add: authoritative_subject_record=authoritative` with `no_new_resolver: true`. A SECOND unwired
read-only caller was found (`src/gate3/functional_prototype.py:867`, M-owned but outside the approved
plan's file list) and is recorded alongside, unedited.

## Fresh falsification cycle (Task 6) + bounded repair (Task 7)

Four independent non-author lanes ran read-only against the frozen candidate and committed their locks:
`test_aprime_subject_identity_falsification.py` (109), `test_aprime_byte_authority_falsification.py` (41),
`test_aprime_composition_falsification.py` (98), `test_aprime_honest_path.py` (112). A bounded repair lane
added `test_aprime_totality_and_evidence_identity.py` (54) with `src/gate3/{evidence,receipt}.py`.

- **No false claimability** from any of the ~36 attack families: stale canonical ID, recomputed
  canonical-looking ID, alternate-subject impersonation, non-canonical alias key, cross-byte-source
  subject reuse, MATCHED substitution, malformed shapes, `authoritative_subject_ref` mismatches,
  non-binding/byte-stripped/tampered/stale-artifact/cross-container/wrong-stream authority, and fuzz.
- **No honest false refusal**: every honest shape stayed correct, including the frozen Root-N call shape.
- **Composition/precedence**: across 20 rows (10 constructible pre-existing blockers × authority
  absent/present-valid) `m3_blocked_by` still names the PRE-EXISTING gate, proving the new gate was
  appended last and did not reorder diagnosis; the invariant "claimable only with present+valid authority
  AND every pre-existing axis passing" holds; the advisory-mode frozen pair always gates.
- **Two findings repaired** (TF1-F1 totality; TF1-F2 declared-evidence-identity requirement). Two
  pre-existing totality gaps were PROVED pre-existing at base and routed to N/O rather than bundled.
- **The cross-root delta is exactly 3 nodes**, each re-proven causal, fail-closed and one-line-fixable.

Final product state: `tests/gate3` 1628 passed / 0 failed; `tests/gate3 tests/vip_fvs` 3 failed / 2185
passed; full `tests` 3 failed / 2431 passed; Root-G 8-file subset 132 passed; `compileall` clean.
