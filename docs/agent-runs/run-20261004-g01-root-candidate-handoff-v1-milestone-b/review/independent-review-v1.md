# G01 Milestone B Independent Review

- Run/lane: `run-20261004-g01-root-candidate-handoff-v1-milestone-b` / `verify-independent-review`
- Candidate: `e8c8a583def0daca5c98bd975c337cf440a1ef94`
- Candidate tree: `152224f68f03504e050e8b608d50c755c03dc2c5`
- Review base: `e8c8a583def0daca5c98bd975c337cf440a1ef94`
- Review scope: `scripts/g01_root_candidate_handoff.py`, its focused test module, the Milestone-A schemas/handoff, and the authorized implementation plan.
- Disposition: **NEEDS_WORK**. Correctness blockers remain in candidate ancestry/history authentication and idempotency validation.

## Findings

### P1 — Candidate is not required to descend from its declared base

`scripts/g01_root_candidate_handoff.py:271-289` verifies that `base_sha` and `candidate_sha` are commits, compares their trees, and checks the resulting path list. It never proves that `base_sha` is an ancestor of `candidate_sha`. Git's two-commit diff accepts unrelated commits, so an otherwise well-formed handoff can label an unrelated commit as the candidate for a base it never incorporated. This breaks the candidate/base relation and makes changed paths misleading for the intended root work.

Minimal repro: construct two unrelated root commits with different trees, declare one as `base_sha` and the other as `candidate_sha`, set `tree_sha` and `changed_paths` to the latter tree and `git diff base candidate`, then call `verify_candidate_identity`; it accepts the relationship. Require and test `git merge-base --is-ancestor base candidate` (or an explicitly approved equivalent) before accepting the diff.

### P1 — Supplied history/checkpoints are not authenticated as a complete accepted Git ledger chain

`validate_history` at `scripts/g01_root_candidate_handoff.py:471-593` checks record ordering and canonical bytes, but it accepts caller-constructed `{handoff, bytes, ledger_head_sha, handoff_ref}` records. It does not establish that `ledger_head_sha` is the commit containing those handoff bytes, that each resulting ledger head descends from its predecessor, or that the genesis/tail `handoff_ref` resolves to the corresponding `bytes`. The optional `candidate_repository` ancestry test only checks that a later *candidate commit* descends from the prior claimed head (`:552-556`); it does not authenticate the ledger records themselves. Also, with `repositories=None`, checkpoint refs are only compared as supplied objects and their source bytes are not resolved (`:513-525`, `:580-586`).

Consequently a caller can replace the complete-history input with fabricated records and a matching fabricated checkpoint chain while retaining syntactically valid immutable-looking refs; this function can then report success without proving the accepted checkpoint chain belongs to the accepted append-only root ledger. The plan explicitly requires complete ledger enumeration, exact accepted checkpoints, rollback resistance, and predecessor ancestry. The validator needs an authenticated ledger/history boundary (or must require repositories and prove each record/ref/head/checkpoint relation from Git objects), and tests must tamper with the supplied head/ref/chain independently.

### P1 — Idempotent retry returns before validating the proposed handoff

`validate_next_generation` at `scripts/g01_root_candidate_handoff.py:634-642` compares only `idempotency_tuple` first and immediately returns `IDEMPOTENT_RETRY` at line 636. The tuple omits generation identity/history/checkpoint fields (`:596-605`), and the proposal is not schema-validated or semantically validated before this return. Thus a proposal with the same task/candidate/tree/base/disposition/evidence but a wrong or reused ordinal, mismatched `generation_id`, forged predecessor/checkpoint fields, or additional malformed non-tuple fields is accepted as an idempotent retry.

Minimal repro: take the exact accepted latest handoff, change only `generation_ordinal` to `True` or change `generation_id` to another value while leaving the tuple fields untouched; `validate_next_generation(history, proposal, accepted_checkpoint, checkpoint_chain)` returns `IDEMPOTENT_RETRY` without reaching `validate_generation_identity`. Validate the full canonical/schema/semantic proposal and its equality to the accepted record before the idempotency shortcut; add these mutations as negative tests.

## Requested attack surface summary

- Canonical byte parsing rejects duplicate keys, invalid UTF-8, non-finite constants, and noncanonical serialization; semantic ordinal validation uses `type(x) is int`, so booleans are rejected on the normal validation path.
- Generation/task equality, stale-base exact SHA equality, candidate tree equality, declared changed paths, contract snapshot equality, feature-review identity, Problem/delta embedded IDs and digests, explicit empty inventory, sequential ordinals, and history predecessor IDs are checked in the ordinary full-validation path.
- No Milestone-C publisher, lock, ref mutation, push, or write orchestration appears in the reviewed core.
- Blocking gaps are the missing base ancestry proof, incomplete authentication of supplied ledger/history/checkpoint records, and the unvalidated idempotency fast path above. Those gaps prevent approval despite the checks that are present.

## Verification

- `git rev-parse HEAD`: `e8c8a583def0daca5c98bd975c337cf440a1ef94`
- `git rev-parse HEAD^{tree}`: `152224f68f03504e050e8b608d50c755c03dc2c5`
- `python -m pytest -q tests/scripts/test_g01_root_candidate_handoff.py tests/scripts/test_g01_root_candidate_handoff_schema.py`: not run; `python` is not on PATH.
- `python3 -m pytest -q tests/scripts/test_g01_root_candidate_handoff.py tests/scripts/test_g01_root_candidate_handoff_schema.py`: not run; installed Python 3.14 has no `pytest` module. `jsonschema` is also unavailable in that interpreter, so behavioral repro execution was unavailable. Findings above are from direct control-flow/source inspection and concrete call-shape analysis.
- No implementation or test files were modified.

## Handoff

- Review branch: `review/g01-root-candidate-handoff-v1-milestone-b-20261004`
- Review artifact: `docs/agent-runs/run-20261004-g01-root-candidate-handoff-v1-milestone-b/review/independent-review.md`
- Problem IDs: not assigned in the provided review scope.
- Blocker: three P1 findings; disposition `NEEDS_WORK`.
