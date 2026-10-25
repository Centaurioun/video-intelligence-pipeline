# F4 — determination: verifier dispatch matrix

- Lane: `lane/g0-f4-verifier-dispatch`, BASE `5439bfcc0624d3cb0ceba81bd54e923f0fe95075`
- Change surface: `scripts/verify-gate0.py` (+ new `tests/gate0/integration/test_verifier_dispatch.py`)
- No `src/gate0/**`, no schema, no fixture-payload edits. The semantic validator
  (`src/gate0/contracts/validator.py`) is untouched; `validate_artifact_set` is
  called by `--foreign-keys` exactly as before.

## Disposition

| Flag | Validation actually performed | Requires `--candidate-root` | Exit code |
|---|---|---|---|
| `--artifact-count N` | asserts exactly 13 artifact owners | no | 0 / 30 (`N != 13`) |
| `--foreign-keys` | `validate_artifact_set(candidate)` — semantic FK/closure layer | yes | 0 / 30 missing root or contract violation |
| `--manifest-closure` (**fixed**) | `validate_manifest_closure(candidate)` — run-manifest artifact-envelope dependency closure (13 envelopes, typed id+digest refs, resolvable `producer_attempt_id`, acyclic graph) | yes | 0 / 30 missing root or closure violation |
| `--schemas` | registry → exact 13 owners, schema files exist | no | 0 / 30 |
| `--schema-payloads` (**unchanged**) | per-artifact **JSON Schema** payload validation only | yes | 0 (`schema_payloads=PASS`) / 30 (`schema_payloads=FAIL:<artifact>`) |
| static flags (`--synthetic-only`, `--deny-network`, `--secrets`, `--redaction`, `--prohibited-artifacts`, `--no-provider`, `--repeatability`, …) | unchanged checked-in-evidence checks | no | 0 / 30 (`VERIFY_INVALID:`) |
| combined semantic flags | each requested validation runs in fixed order: `artifact_count → foreign_keys → manifest_closure → schemas → schema_payloads`; every requested line printed | root required iff a root-dependent flag is requested | 0 only if all requested validations pass |

Before the fix, `--manifest-closure` alone (or combined only with static flags)
returned **rc 0 with no output and no validation** because the branch predicate
omitted it. Missing-root now fails closed with
`T01_INVALID: --candidate-root is required for manifest closure validation` and
rc 30 (same convention as `--foreign-keys` / `--schema-payloads`).

## Layer separation (explicit)

**JSON Schema payload validation is not semantic FK closure.** The three
semantic/payload layers are distinct and are not substitutes:

1. `--schema-payloads` validates each artifact payload against
   `schemas/gate0/*.json` (structural shape/const/enum). It does not resolve
   cross-artifact references and therefore reports nothing about semantic
   foreign keys.
2. `--foreign-keys` runs `validate_artifact_set`: discovery-authorization /
   policy-decision FK, envelope references by id+type+digest, arm/representation
   joins, ledger/tombstone rules, sandbox attestation, egress sentinel joins.
3. `--manifest-closure` runs `validate_manifest_closure`: the run manifest's own
   envelope graph — exactly one envelope per owner, unique ids, SHA-256 digests,
   `producer_attempt_id` resolvable in `run_manifest.attempts`, typed dependency
   references resolving by id+type+digest, and acyclicity. These producer and
   DAG checks are **not** performed by the semantic validator, so the layer is
   additive rather than a renamed duplicate of `--foreign-keys`.

Evidence that the layers are independent (`repro-after.log` and
`SchemaPayloadsLayerBoundaryTest`): a candidate whose ranked-candidate
dependency digest is corrupted but whose payloads remain schema-valid yields
`--schema-payloads` rc 0 (`schema_payloads=PASS`, no `foreign_keys=` /
`manifest_closure=` lines) while `--foreign-keys` and `--manifest-closure` fail
rc 30; conversely a corrupt JSON-Schema payload fails `--schema-payloads` with
`schema_payloads=FAIL:<artifact>`.

## Verification

- TDD RED: `red.log` — 8 failed, 8 passed pre-fix; the 8 failures are exactly
  the defect assertions.
- GREEN: `green.log` — 16/16 new dispatch tests pass; 20/20 pre-existing
  verifier integration tests (`test_verifier.py`,
  `test_verifier_semantic_closure.py`, `test_verifier_payload_schema.py`) pass.
- Full suite: `full-suite.log`.
- Reproduction commands and before/after outputs: `reproduction.md`,
  `repro-before.log`, `repro-after.log`.

No Gate-0 PASS is claimed or implied; the real synthetic run still reports
`report` rc 20 (refuses a Gate-0 decision), as designed.
