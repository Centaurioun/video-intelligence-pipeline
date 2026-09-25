# Root M — bounded receipt remediation continuation (authority + plan)

This is a CONTINUATION of the existing Root-M session, not a new Goal and not a redesign.

## Authority anchors (all independently verified at continuation start)

| anchor | value | verification |
|---|---|---|
| Continuation prompt | blob `796e8f8690ca09168106fd7951ce4bc8d6d785d0` | `git rev-parse origin/planning/software-architecture-torrent-completion-v1:docs/handoffs/software-architecture-completion-20260925-v1/prompts/ROOT_M_BOUNDED_RECEIPT_REMEDIATION_CONTINUATION.md` == expected |
| Owner/coordinator adjudication | blob `7ac57b739fd8f9ed8f433da95090b9668d7b4feb` | same file path under `reviews/`; matches expected |
| AUTHORIZED_CONTINUATION_START_SHA | `ab113cb9b70e97147a2689df786ecea3094c1522` | local Root-M HEAD == remote Root-M head at turn start |
| Canonical main | `72c71b7474968fa2dc88ecf9145489226a4cc986` | `git ls-remote origin refs/heads/main` |
| Master design blob | `bd82a8a878ff28771ff57f98ad617655869c1df7` | `git cat-file -t` = blob |
| Master execution-plan blob | `54a882314f2abcb3e9dacb18c0fd478837591373` | `git cat-file -t` = blob |
| Continuation-start suite baseline | `tests/gate3 tests/vip_fvs` → 825 passed | run in the Root-M worktree before any change |

No fail-closed authorization condition triggered: the branch was exactly at the authorized SHA and every
binding blob matched.

## Adjudication that changes Root-M's own prior ruling

The owner/coordinator review explicitly overrules the self-imposed read-only classification of
`src/gate3/receipt.py` recorded in Root-M `PARTITION.json` (adjudication A5):

> Root M may not use a self-imposed narrower survey classification to defer a load-bearing defect in its
> own declared mission when current explicit owner authorization grants the relevant path and the defect
> directly violates the Root-M terminal capability.

Therefore `M-DELTA-04` (W8-F01) and `M-DELTA-07` (W8-F02) are promoted from
"PRODUCED_CONTRACT_DELTA routed to N/O" to:

```
M-R1 RECEIPT_NAMED_BYTE_STREAM_BINDING        = CONFIRMED_LOAD_BEARING_ROOT_M_BLOCKER
M-R2 RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION = CONFIRMED_LOAD_BEARING_ROOT_M_BLOCKER
```

The prior Root-G design's `src/gate3/** = NO DELTA` row described Root G's own closure design, not a
permanent prohibition on a later owner-authorized Root-M repair.

## Scope discipline

Writable for this continuation, minimum necessary:

- `src/gate3/receipt.py` (primary)
- receipt/verifier-focused tests under `tests/gate3/**`
- `.orchestration/software-architecture-completion-20260925-v1/goals/root-m/**`
- one already-authorized Root-M surface ONLY if the reproduced root cause proves it genuinely necessary.

Explicitly NOT modified: `src/vip_fvs/real_source_service.py`, `src/vip_fvs/real_plan.py`, K-owned
semantic/multisource surfaces (including `src/vip_fvs/cli.py` and `src/vip_fvs/coordinator.py`),
Root-H verifier, canonical main, sibling branches.

Not reopened (may stay routed to N/O): M-DELTA-01/08, M-DELTA-05, M-DELTA-06, M-OPEN-01/02/03,
low/info hygiene, K-owned revision-resume caller work — unless remediation proves one is causally
required, in which case it is promoted honestly to a blocker.

## Reproduced root cause (parent read of the authoritative surfaces)

`gate3.receipt.verify_verifier_report` (receipt.py:101-117) validates internally self-consistent
attestation fields and compares them to the CALLER-AUTHORED persisted measurement record
(`receipt.py:110` compares `att["named_input_digest"]` to the caller-supplied `source_content_digest`,
which `build_receipt` reads from that same measurement record at `receipt.py:298-299`). It never
re-measures the attestation's named bytes.

- **M-R1**: `gate3.evidence.is_verifier_produced` DOES already re-hash the named input bytes
  (`evidence.py:57-67`, `_named_inputs_digest_ok`), so the byte DIGEST binding exists — but nothing
  establishes the STREAM IDENTITY of those bytes. The existing in-repo normative pattern for exactly
  this is `gate3.qc._named_bytes_stream_index` (`qc.py:5-21`): `parse_iso_bmff_timing(inputs[0])` and
  take the module's own measured `stream_index` as the authority.
- **M-R2**: `endpoints_are_pts_members` is consumed as a self-declared boolean (`receipt.py:82-83`).
  The honest observation produced by `gate3.verify._re_derive` (verify.py:30-61) records
  `endpoints_are_pts_members`, `derived_tail_end_ticks` and the stream/source digests, but NOT the
  subject endpoints themselves — so membership cannot be rederived from the persisted attestation
  today. That is why the adjudication permits the smallest compatible contract strengthening.

Exact fix shape, falsification results and verification evidence are recorded in
`continuation/` and in `handoff.json` under the M_R1_*/M_R2_* fields.

## Frozen fix contract (parent adjudication of the Root-G analysis questions)

The read-only Root-G analysis lane (`continuation/GM_root_g_regression_surface.json`) proved that NO
Root-G surface consumes `gate3.verify` or `gate3.receipt`, that all eight Root-G invariants
(G-I1/G-I3/G-I4/G-I5/G-I6/G-I7-D6/G-I8-D7/G-I9) are CANNOT-be-affected by this fix, and that adding
observation fields is safe (the only key-iterating site is `authority.py:240-241`, whose attestation
digest is consumed by nobody). It raised three questions; the parent froze these answers:

- **GM-Q1 — the additive observation field set is FOUR**: `time_domain`, `start_ticks`, `end_ticks`,
  `end_is_stream_tail`. `endpoint_semantics` (R2's fifth field) is deliberately NOT added: the M-R2
  predicate is semantics-independent for non-tail intervals and the half-open shape is already
  enforced by the interval model that produces the endpoints. Minimality wins.
- **GM-Q2 — SELECTOR DISCIPLINE**: exactly ONE
  `gate3.container.parse_iso_bmff_timing(att["named_inputs"][0])` with **NO** `selected_stream_index`
  is the single authority for BOTH the M-R1 actual stream identity and the M-R2 presentation-PTS
  evidence. The caller-supplied or claimed stream index is NEVER the parse selector — otherwise the
  endpoint rederivation would inherit M-R1's fail-open. A container with zero or multiple
  timing-bearing video traks therefore fails closed as ambiguous/unresolvable, which is the
  adjudicated behaviour.
- **GM-Q5 — the attestation `evidence_digest` recomputation is NOT implemented.** An attestation with
  a forged `'0'*64` digest (and one with the key deleted) is still accepted; that is a real but
  SEPARATE defect, not M-R1 and not M-R2. The continuation authority closes exactly two load-bearing
  defects and forbids a broad Gate-3 refactor, and the post-persist endpoint-tampering vector R2
  demonstrated is already defeated by the M-R2 rederivation. It is recorded as an OPEN problem with
  R1/R2/G-M evidence, routed to N/O.

Two further constraints the fix must respect (both verified in the writer lane):

1. the `parse_iso_bmff_timing` import inside the receipt code is function-local, so
   `monkeypatch.setattr("gate3.container.parse_iso_bmff_timing", ...)` stays effective;
2. the new measurement FAILS CLOSED by APPENDING errors — never raising — after the
   `is_verifier_produced` early return and after `verifier_observation_errors`; the gate list at
   `receipt.py:337` and the `verify_verifier_report`/`build_receipt` signatures are unchanged, and
   `gate3.qc._named_bytes_stream_index` is not imported (a test monkeypatches that symbol).

## Reporting de-duplication (parent-found, bounded repair)

The parent reproduced that the four M-R2 absent axes were reported TWICE (once through
`absent_typed_field_names` inside `verifier_observation_errors`, once from
`endpoint_membership_errors`) because the parent's own frozen spec had asked for the four endpoint
fields to join `absent_typed_field_names`. The M-R2 axes are single-sourced in
`endpoint_membership_errors`; `absent_typed_field_names` iterates only the original six FX-1 fields
again, so `verifier_observation_errors` is byte-behaviour-identical to its pre-continuation form.
Every refusal still fires exactly once per axis per observation per cause.
