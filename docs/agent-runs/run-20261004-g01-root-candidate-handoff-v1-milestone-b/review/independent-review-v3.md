# Independent Review V3 — G01 Milestone-B Validator

- Run/lane: `G01-ROOT-CANDIDATE-HANDOFF-V1-MILESTONE-B-REVIEW-V3`
- Disposition: **NEEDS_WORK**
- Reviewed implementation candidate: `9c64f2dc0e21d62cb923b138dd4f79b72c21e266`
- Reviewed tree: `6322d5a01a7ca43b86da7825ab02e04a957806d4`
- Scope: read-only review of `scripts/g01_root_candidate_handoff.py` and `tests/scripts/test_g01_root_candidate_handoff.py`; frozen schemas used as contract context.

## Findings (ordered)

### P1 — A new proposal is not bound to the exact accepted history tail

**Location:** `scripts/g01_root_candidate_handoff.py:327-404`, `416-441`, `671-690`.

`validate_next_generation` calls `validate_handoff`, which verifies the proposal's candidate, evidence refs, embedded checkpoint, and the supplied accepted history. However, it never compares the proposal's `prior_publication_checkpoint_ref`, `prior_ledger_head_sha`, `history.prior_handoff_ref`, or `supersedes` to the exact accepted tail in `checkpoint_chain` and `history`. `_validate_embedded_evidence` validates that the proposal's checkpoint and resolved prior handoff agree with one another; it does not require that checkpoint/ref to equal the independently pinned accepted checkpoint and accepted latest handoff ref. A duplicate immutable copy of a checkpoint or predecessor handoff can therefore satisfy these semantic checks while changing the exact accepted-state reference.

The proposal path also calls `verify_candidate_identity`, which only proves `base_sha` is an ancestor of `candidate_sha`. The accepted-history path separately requires the previous ledger head in the successor candidate ancestry (`validate_history`, lines 584-589), but this relation is not applied to the proposed successor. Consequently a proposal can validate as the next ordinal while its candidate omits the accepted prior ledger head or uses a stale base. This can admit a closure against a candidate that does not continue the accepted root ledger state.

**Suggested fix:** validate a proposed generation against the exact accepted tail before returning: require its prior checkpoint ref to equal the pinned checkpoint ref, prior ledger head to equal the accepted ledger head, predecessor/supersedes refs to equal the last accepted handoff ref, and accepted ledger head to be an ancestor of the proposed candidate. Add adversarial tests using semantically identical but differently located checkpoint/handoff blobs and a candidate branching from before the accepted ledger head.

### P2 — The race helper can label unvalidated duplicate content idempotent

**Location:** `scripts/g01_root_candidate_handoff.py:639-668`.

`validate_competing_closures` schema-validates and performs cross-field semantic checks, then may return `IDEMPOTENT_RETRY` based on the tuple. It does not accept repositories/source bytes or resolve immutable refs, verify candidate/tree/base Git identity, or authenticate `history` before that return. This helper can therefore identify a malformed/unresolvable exact-tuple proposal as an idempotent retry if called independently. The publication-oriented `validate_next_generation` has a fuller validation path, but the race helper's return is weaker than its name and required state-boundary semantics imply.

**Suggested fix:** either make the helper explicitly accept only already-validated typed inputs and enforce/encode that precondition, or route it through the same immutable evidence, candidate, and accepted-history validation before returning an idempotency disposition. Add a test where an exact tuple contains a missing immutable ref or false candidate tree and ensure it cannot return `IDEMPOTENT_RETRY`.

## Prior-review attack checklist

- Canonical JSON bytes: code rejects key-order/whitespace/newline changes, duplicate object keys, invalid UTF-8, NaN/Infinity, and non-JSON values; canonical digest hashes complete bytes.
- Boolean ordinals and generation/task binding: exact type check rejects booleans; regex/task/ordinal equality is enforced. Both retry APIs reject altered generation identity on tuple equality.
- Candidate/tree/base and mutable refs: full commit IDs/types are required; tree and changed-path set are verified; declared base must be candidate ancestor. Branch/ref names cannot pass the full object-ID check.
- Stale-base: status is exact SHA equality only; embedded evidence binds target, compared head, base, procedure, and status.
- Problem/delta: exact ref digest, embedded ID and task/generation scope, complete inventory equality, sorting/uniqueness are checked.
- Contracts: sorted unique arrays, exact snapshot equality, immutable snapshot bytes and task/generation scope, including explicit empty arrays, are checked.
- Feature review: exact candidate/tree/generation/status and content digest are checked.
- Accepted history/checkpoints: complete record sequence, genesis, contiguous ordinals, predecessor refs, ledger-head ancestry, exact immutable bytes, checkpoint chain commit ancestry, pinned tail reference, and rollback rejection are checked when validating accepted history. The remaining issue is binding a *new proposal* to that exact tail (P1 above).
- Idempotency: tuple includes task/candidate/tree/base/disposition/evidence-set digest, and exact accepted-generation bytes are compared by `validate_next_generation`. The race helper remains weaker (P2).
- Milestone-C publication: no filesystem/Git locks, publication commits, push/fetch CAS, checkpoint writing, or publisher CLI found in the reviewed module.

## Checks run

- Focused suite: `/private/tmp/vip-ledger-seq1-bugfix-venv/bin/python -m pytest -q tests/scripts/test_g01_root_candidate_handoff.py` — **57 passed** in 109.98s.
- Source/test/schema inspection only; no files other than this review memo were edited.
