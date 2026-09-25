# Root M — third narrow provenance remediation continuation (authority + plan)

Continuation of the existing Root-M session. Not a new Goal. Not a broad Gate-3 redesign.
M-R1 and M-R2 are ALREADY ACCEPTED and must not be reopened or weakened.

## Authority anchors (all independently verified at continuation start)

| anchor | value | verification |
|---|---|---|
| Continuation prompt | blob `4d03be8ca050d0d3193c728f842da73057bf1a6e` | `git rev-parse origin/planning/...:docs/handoffs/software-architecture-completion-20260925-v1/prompts/ROOT_M_THIRD_NARROW_PROVENANCE_REMEDIATION_CONTINUATION.md` == expected |
| Owner/coordinator adjudication | blob `1880a6f4d8fba5fa137a41a809da55167e8816be` | same tree under `reviews/ROOT_M_THIRD_OWNER_COORDINATOR_REVIEW_REMEDIATION_REQUIRED.md` |
| AUTHORIZED_CONTINUATION_START_SHA | `be2fdf1e9a4d293765578db5980d7a075a2ff4a6` | local Root-M HEAD == remote Root-M head |
| Canonical main | `72c71b7474968fa2dc88ecf9145489226a4cc986` | `git ls-remote origin refs/heads/main` |
| Master design blob | `bd82a8a878ff28771ff57f98ad617655869c1df7` | `git cat-file -t` = blob |
| Master execution-plan blob | `54a882314f2abcb3e9dacb18c0fd478837591373` | `git cat-file -t` = blob |
| Continuation-start baseline | `tests/gate3 tests/vip_fvs` 993 passed · full `tests` 1239 passed · Root-G 8-file subset 132 passed | run in the Root-M worktree before any change |

No fail-closed authorization condition triggered.

## Accepted prior families (do not reopen)

```
M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING        = ACCEPTED
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION = ACCEPTED
ROOT_G_COMPATIBILITY                          = ACCEPTED
```

Also preserved: exact source-native PTS/timebase authority, named-byte remeasurement, selector
discipline, the fail-closed parser behaviour repaired in the second continuation, and honest non-zero
video-track claimability.

## M3-R1 — attestation evidence-digest binding

The producer writes `att["evidence_digest"] = authority.evidence_digest(RECORD_KIND_ATTESTATION, att)`
(`src/gate3/verify.py`, ~line 135) over the evidence-bearing projection produced by
`authority.verifier_attestation_evidence_projection` (`subject_assertion_refs`, `named_inputs`,
`named_input_digest`, `method`, `configuration_digest`, `observed_result`, `agreement`,
`independent_of_producer`, `tool_and_runtime_identity`, and every observation projected over its
sorted keys). No receipt/QC consumer recomputes it, so a missing, malformed or forged digest — or a
post-persistence mutation of the evidence projection without rehashing — is still accepted.

Required property: every load-bearing Gate-3 attestation consumer in the Root-M declared chain must
independently recompute the attestation evidence identity and require the persisted declaration to be
present, exact 64-hex, and equal to the recomputation, before the attestation can support PASS or
claimability. Absent / malformed / mismatched each refuse closed with a named axis. Digest correctness
is an additional check and never substitutes for the named-byte, stream, PTS, attempt, subject or
reference bindings. It is a deterministic evidence identity, NOT a signature: no tamper-proof
authenticity is claimed.

**Sanctioned primitive**: `authority.assert_evidence_digest(RECORD_KIND_ATTESTATION, att)` (returns the
declared digest or a `Refusal(reason, detail)`); `authority.evidence_digest` is the same function the
producer calls, so the recomputation is delegated, never re-implemented.

## M3-R2 — observed_evidence_ref must BE the consumed support identity

`gate3.qc.may_consume_for_binding_origin` recomputes the support record's evidence identity but never
compares it to `observation.observed_evidence_ref`, so an attestation may claim it observed evidence A
while QC consumes evidence B for the same subject. The declared reference must equal
`authority.evidence_digest(kind, consumed_support_record)`. An arbitrary 64-hex value is not evidence
provenance.

Preserved by the fix: the support record's own declared `evidence_digest` cross-check when present, the
`source_content_digest` binding, subject identity, stream binding, named-byte authority, and
per-evidence uniqueness (no duplicate-evidence laundering).

## Why `evidence.is_verifier_produced` is deliberately NOT the fix site

`receipt.verify_verifier_report` early-returns `ATTESTATION_INVALID` at
`src/gate3/receipt.py:108` when `is_verifier_produced` is false. Adding the digest requirement to that
shared admission point would therefore suppress the ACCEPTED M-R1/M-R2 axes for exactly the hand-built
attestations the accepted falsification locks rely on — a weakening of accepted work. The digest check is
instead a per-consumer APPENDED check (receipt) and a PASS-path gate (QC), so every existing axis keeps
co-reporting.

## Exit-gate / verifier-verdict path

`src/gate3/verify.py` is NOT in this continuation's expected writable surfaces, and the prompt requires
restricting writes to the minimum genuinely required. The harness exit gate consumes the verifier verdict,
which is the verifier's own in-process self-check; the honest producer always sets a valid digest there.
The forged-digest exit-gate path is nevertheless covered transitively: `BASE_CHECKS` includes
`technical_qc_pass`, and `technical_qc` is built from the attestation via `build_technical_qc_report`, so
once `QCReport.status` gains the digest gate a forged-digest attestation can no longer yield
`technical_qc_pass`. This is verified empirically (see the third-continuation section of `handoff.json`).

## Out of scope (remain routed to N/O)

M-OPEN-13 (source_frame/tick-domain verifier asymmetry — adjudicated NON_LOAD_BEARING), M-OPEN-14
(persisted measurement-record byte-source naming redesign — NON_LOAD_BEARING_CONTRACT_DEBT), M-OPEN-15
(malformed discriminating-control exception normalization — NON_LOAD_BEARING_FAIL_CLOSED_ROBUSTNESS_DEBT),
prior M-DELTA-01/02/03/05/06/08/09/10, prior M-OPEN-01..11, generalized output-root architecture, and
cross-root revision-resume caller integration. If any becomes causally necessary it is promoted
explicitly rather than silently modified.

## Lanes

| lane | kind | paths |
|---|---|---|
| R-A | read-only reproduction of M3-R1 + consumer inventory + exit-gate transitivity probe | `continuation3/RA_m3r1_reproduction.json` |
| R-B | read-only reproduction of M3-R2 + kind/exact-type/impact analysis | `continuation3/RB_m3r2_reproduction.json` |
| W-A | writer: M3-R1 on the receipt consumption path | `src/gate3/receipt.py`, `tests/gate3/test_receipt_attestation_digest_binding.py` |
| W-B | writer: M3-R1 on the QC PASS path + M3-R2 | `src/gate3/qc.py`, `tests/gate3/test_qc_observed_evidence_ref_binding.py` |
| W-LU | lock update: pre-M3-R1 hand-authored fixtures become producer-faithful | 3 receipt lock files |
| W-B2 | repair: the QC digest gate fails closed instead of raising | `src/gate3/qc.py` |
| F3 | fresh forgery falsification after repair | `tests/gate3/test_third_continuation_falsification.py` |
| H3 | fresh honest-path / Root-G regression after repair | `tests/gate3/test_third_continuation_honest_path.py` |
| W-C | repair: closed the two §5 case-B seams whose counterpart was already in hand | `src/gate3/qc.py`, `src/gate3/receipt.py`, `tests/gate3/test_interval_and_subject_set_binding.py` |

## Outcome

Baseline at the authorized start `be2fdf1e`: `tests/gate3 tests/vip_fvs` 993 passed, full `tests` 1239.
Final product state: `tests/gate3 tests/vip_fvs` **1653 passed**, full `tests` **1899 passed**, 0
failures in both (+660 locks), Root-G 8-file subset **132 passed** (unchanged), workspace verifier's 3
failures identical to a pristine worktree (pre-existing worktree/environment conditions).

Two residual provenance-composition gaps are PROMOTED and disclosed rather than silently deferred:
`M3-OPEN-2` (receipt-seam endpoint-interval identity — needs the subject refinement or an origin
resolver, i.e. the `M-OPEN-01`/`M-OPEN-02` external readback family) and `M3-OPEN-3` (attestation
metadata outside the shared evidence projection — a shared-contract change). The attestation digest is
content-addressed tamper-EVIDENCE, not authenticity: the security property is the composition of the
independent bindings verified above, and Root M does not claim otherwise.
