# Independent Milestone-B Candidate Review V5

- Run/lane: `G01-ROOT-CANDIDATE-HANDOFF-V1-MILESTONE-B-REVIEW-V5`
- Disposition: **APPROVE**
- Exact implementation candidate: `6558fd12417cff125cf8da4926629ca77550b7b7`
- Candidate tree: `576698770cdf7ca0f2bb8c1bdde25d227a882618`
- Review scope: read-only review of `scripts/g01_root_candidate_handoff.py` and `tests/scripts/test_g01_root_candidate_handoff.py`; frozen handoff and selection schemas used as context.
- Findings: none.

## Review checks

- Canonical bytes use UTF-8, recursive key sorting, compact separators, and no newline; canonical parsing rejects duplicate keys, noncanonical source bytes, and non-finite constants. Digest is SHA-256 over those bytes (`scripts/g01_root_candidate_handoff.py:32-99`).
- Exact object IDs and evidence refs resolve only from caller-supplied local repositories. Full commit/blob types, exact object IDs, repository-relative paths, source revisions, exact blob paths, and SHA-256 are checked; branch/tag/network lookup is not used (`:102-166`).
- Frozen Draft 2020-12 schema validation precedes cross-field checks. Root/task/generation ordinal and feature-review candidate/tree/generation bindings are checked; bool ordinals are rejected by exact type (`:169-197`, `:225-268`).
- Candidate and base must be exact commit objects; the base must be an ancestor of the candidate, the candidate tree must match, and declared changed paths must equal the verified Git diff (`:271-293`).
- Contract arrays and snapshots must have sorted unique IDs and match exactly. Review, stale-base, Problem, delta, inventory, and checkpoint evidence are resolved and checked against exact embedded values, digests, IDs, and root/generation scope (`:215-224`, `:327-390`).
- Full history requires repositories, candidate repository, an external immutable checkpoint pin, and a complete checkpoint chain. It checks exact canonical handoff bytes against immutable refs, source revision against ledger head, every historical generation's schema/semantics/evidence, candidate identity, no gaps/reuse/forks, exact predecessor and ledger-head continuity, checkpoint chain ancestry/content, and accepted tail (`:487-627`). This closes the v4 concern that malformed earlier evidence could survive while a later closure was validated.
- Idempotency compares the full specified tuple; accepted retries also require the complete canonical bytes to equal the accepted bytes. Race validation authenticates accepted history before deciding the retry result, while distinct closures cannot both claim the same next ordinal. Changed proposals are fully validated before a next-generation result (`:630-726`).
- No publisher, publication lock, Git ref mutation, push/fetch CAS, checkpoint writer, or other Milestone-C publication implementation was found in the reviewed module (`:1-5`, `:652-687`).

## Checks executed

- Inspected the exact candidate commit and tree; the only candidate commit paths are the authorized implementation and test modules. Schema diff against the milestone base was empty.
- Attempted focused pytest using the named gate1 environment; collection failed because that environment lacks `jsonschema`, so it was not treated as behavioral evidence. Confirmed `/private/tmp/vip-ledger-seq1-bugfix-venv/bin/python` imports pytest 8.3.3 and jsonschema 4.26.0.
- Focused pytest with that compatible environment reached 32 passing tests but stalled during the remaining run; it was interrupted and is recorded as incomplete. The parent reports the full 154-test regression suite completed on this exact candidate; that result was not independently rerun in this review lane.
- No implementation, test, or schema files were changed in the review lane.
