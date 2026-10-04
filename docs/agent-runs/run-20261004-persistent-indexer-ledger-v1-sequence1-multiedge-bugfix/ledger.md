# Persistent Indexer Ledger v1 Sequence/Edge Coupling Bugfix

TASK: `TASK: PERSISTENT-INDEXER-LEDGER-V1-SEQUENCE1-MULTIEDGE-CONTRACT-BUGFIX`
STATUS: `IMPLEMENTED; INDEPENDENT_REVIEW_ACCEPTED; NON_FORCE_PUSHED`
BASE_HEAD: `afdced28b96844150d19bfb832f73f98ef09f0c0`
IMPLEMENTATION_HEAD: `0f09d20f015e31b3a2933bb978b4bb7671a5a9e2`

## Authority and root cause

- Approved plan/spec head: `d0693c8906b28213e9adff6028dc3ec59791df28`.
- The spec defines `sequence` as snapshot sequencing, requires sequence 1 to have
  a null `previous_snapshot`, and requires later snapshots to bind the exact
  prior committed snapshot and retain its edge prefix.
- Task 11 in the approved implementation plan explicitly materializes sequence
  1 with `previous_snapshot: null` and two ordered edges: V1 → V2 / H3-B01,
  then V2 → V3 / H3-B02.
- The implementation incorrectly capped sequence 1 at one edge in both the
  schema and validator. The schema also required at least two edges for later
  sequence numbers, although a later snapshot may preserve an unchanged
  one-edge prefix.

## Repair

- Removed sequence-conditional edge-count constraints from the schema.
- Removed the validator's sequence-to-expected-edge-count check.
- Kept the schema's approved-history ceiling and exact edge prefixes, plus
  validator checks for contiguous ordinals, chain continuity, immutable Git
  provenance, uniqueness, competing successors, digest, registry tip, and
  exact prior-snapshot digest/append-only prefix.
- No concrete ledger, registry, Atlas, C03, or historical producer evidence was
  changed. Task 11 was not executed.

## TDD and verification

- RED on the original implementation: sequence-1 two-edge schema case failed;
  the corresponding validator case returned `ledger_edge_missing`.
- RED on the later-snapshot schema condition: schema and repository-backed
  tests rejected a sequence-2 snapshot preserving the exact one-edge prefix.
- GREEN after repair: these cases pass. Sequence 1 with one edge remains valid;
  sequence 1 with two approved edges is valid and requires a null prior
  snapshot; later snapshots retain prior-snapshot and append-only checks.
- `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_contract_transition_ledger_schema.py`:
  12 passed.
- `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py`:
  54 passed.
- `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_verify_remaining_work_atlas.py`:
  62 passed.
- `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_preflight_remaining_work_launch.py`:
  57 passed.
- The Atlas and launch-preflight suites include Task10 legacy-compatibility and
  historical byte-immutability regressions.
- `git diff --check`: clean.

## Test environment

The known `.venv-gate0` had pytest 8.3.3 but lacked `jsonschema`, so collection
failed before tests ran. A goal-local environment was created at
`/tmp/vip-ledger-seq1-bugfix-venv` from the known project Python 3.11.9 runtime.
Installed with pip: pytest 8.3.3 and jsonschema 4.26.0 (resolved dependencies:
attrs 26.1.0, jsonschema-specifications 2025.9.1, referencing 0.37.0,
rpds-py 2026.6.3, typing-extensions 4.16.0, iniconfig 2.3.0, packaging 26.3,
pluggy 1.6.0). Public PyPI was used only for routine test prerequisites; other
packages were available from cache.

## Remaining gates

- Independent Code Reviewer review compared `afdced28..0f09d20` against the
  approved spec/plan and the Task 11 two-edge requirement. No code defects or
  in-scope findings were reported. Review memo commit: `acef648c3bb6c7af100c87f466d84b317d4616d7`,
  integrated as `f871f93c447cc4a38278415346c4366f9c97d115`. The reviewer could
  not run tests because its isolated runtime lacked pytest; the root reran all
  four required suites successfully after review.
- Review explicitly checked that duplicate identities, ordinal gaps/order,
  missing-middle history, competing successors/forks, digest, immutable Git
  provenance, registry-tip correspondence, and exact prior-snapshot/append-only
  refusal remain enforced.
- `bash scripts/verify-workspace.sh`: exit 1 with two unrelated environment
  findings: local branch is not `main`, and reference-pack source/map integrity
  is `INPUT_NOT_AVAILABLE`. The verifier's tracked-secret scan passed.
- Staged high-confidence secret scan: no tracked-file matches.
- Contract delta: sequence 1 still requires a null prior snapshot and accepts
  its approved one- or two-edge prefix; later snapshots require an exact prior
  commit/digest and preserve the prior edge prefix without inferring edge count
  from sequence. All approved B01/B02 evidence checks and the two-edge maximum
  remain. No other contract changed.
- Execution branch `codex/persistent-indexer-ledger-seq1-multiedge-20261004`
  was pushed non-force. Post-push fetch confirmed local execution HEAD equals
  its origin tracking HEAD at `92d940f4e729807fa450686cfe31af359235af38`;
  canonical `main` equals `origin/main` at
  `0f5b2c22965870578a4f57bd5fdcf84569c07a89`. The final response records the
  final closeout commit and tree after this receipt update.
- Next authorized action after this prerequisite repair: rerun Task 11
  separately.
