# Independent Review V2 — G01 Root Candidate Handoff Milestone B

**Disposition: NEEDS_WORK**

Reviewed implementation candidate `b7efed7681649ce8f91be240170e0834710f5992` (tree `1406c2016add7caf3e8f86d15a1aadd917b583bf`). Scope reviewed: `scripts/g01_root_candidate_handoff.py`, `tests/scripts/test_g01_root_candidate_handoff.py`, and the frozen handoff schema as context. No code or test changes were made.

## Findings (highest severity first)

### P1 — The complete-history check has no externally pinned accepted checkpoint tip

At `scripts/g01_root_candidate_handoff.py:474-508`, `validate_history` receives an `accepted_checkpoint` object and a caller-selected `checkpoint_chain`, then authenticates only the chain's internal refs and consistency. There is no required immutable ref or expected source revision for the accepted controller checkpoint supplied independently of that chain. Consequently, after generations have been accepted, a caller can present a newly committed explicit empty checkpoint as both `accepted_checkpoint` and the sole chain entry with `records=[]`; the empty-history path accepts it if its bytes resolve at lines 498-508. This makes rollback to an internally valid shorter history indistinguishable from a true initial genesis and permits reuse of ordinal 1. The requested rollback/shorter-history guarantee needs an externally pinned controller checkpoint identity/tip against which the supplied chain tail is checked.

### P1 — Race/idempotency shortcut accepts altered generation identity as an exact retry

`scripts/g01_root_candidate_handoff.py:632-655` computes idempotency tuples before validating proposal schema or generation identity. If all tuples match the latest accepted handoff, lines 644-646 return `IDEMPOTENT_RETRY` immediately. The tuple at lines 628-629 omits `generation_id` and `generation_ordinal` (the closure evidence digest also excludes non-ref metadata), so copying an accepted closure and changing its generation ID/ordinal to a different syntactically valid generation still hits this branch. `validate_competing_closures` therefore does not uphold the requirement that every proposed closure's task/generation/ordinal binding be validated, and can report malformed retry state as accepted. Validate each proposal against schema and generation identity before the retry shortcut and ensure the retry is the same accepted generation.

### P2 — New-generation validation does not validate proposal candidate or evidence

`scripts/g01_root_candidate_handoff.py:658-677` schema-checks and applies semantic-only checks, then validates the accepted history. For a changed closure it returns the proposed generation ID at lines 674-677 without calling `verify_candidate_identity`, resolving the proposal's immutable refs, or applying `_validate_embedded_evidence`/`validate_handoff`. As a result this API can report a new generation as valid even when its candidate/tree/base relationship is false or its evidence refs are unresolved/substituted. The idempotent branch does resolve refs and candidate identity (lines 668-672), making the gap specific to non-idempotent proposals. This is a concern if the function is intended as the publisher's proposal acceptance gate; otherwise its contract should make clear that callers must first run full handoff validation.

## Requested attack coverage

- Canonical serialization rejects noncanonical bytes (including key order/whitespace/newline), duplicate keys, NaN/Infinity, and non-JSON values. Real canonical round-trip/digest paths are present.
- Generation integer validation uses `type(ordinal) is int`, so booleans are refused; task/generation binding is checked in `validate_generation_identity`.
- Candidate/tree/base SHA objects and base ancestry are checked; exact changed paths are derived from Git diff and compared.
- Immutable refs resolve only local full commit revisions and exact blob IDs/digests; there is no branch/network fallback.
- Stale status is derived solely from exact SHA equality; review candidate/tree/generation and evidence digest are cross-checked.
- Problem/delta IDs, scope, exact bytes/digests, and complete inventory are checked; contracts and immutable snapshots are cross-compared.
- History checks contiguous ordinals, immediate predecessor refs, ledger head identity/ancestry, and checkpoint chain bytes/source/ancestry. The externally pinned-tip rollback gap above remains.
- Idempotency includes disposition and a ref-set digest, and does not use candidate SHA alone. However, accepted-retry generation metadata is omitted from the shortcut, as noted above.
- No publisher, filesystem/Git lock, commit publication, push/fetch CAS, or checkpoint-writing implementation was found in the reviewed module. The module describes itself as pure validation at lines 1-5.

## Checks run

- `/private/tmp/vip-ledger-seq1-bugfix-venv/bin/python -m pytest -q tests/scripts/test_g01_root_candidate_handoff.py` — **53 passed** (71.70s).
- Static line-by-line review of the implementation and targeted tests. No installation or network access used.
