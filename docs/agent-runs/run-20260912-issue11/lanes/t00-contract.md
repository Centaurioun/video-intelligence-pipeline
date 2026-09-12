# T00 configuration-contract review

Run/lane: `run-20260912-issue11` / `t00-contract`  
Branch: `agent/run-20260912-issue11/t00-contract`  
Base SHA: `a79df90cf12f6e448c1e30ee1eeb29684a37cdaf`  
Mode: `REVIEW_ONLY`; write scope: this memo only; model: `gpt-5.6-luna`, medium

## Scope and evidence

Reviewed the recovered candidate T00 commit `d0d95a1` (the same T00 paths are
also present in `14f4e9e`) against:

- `docs/plans/2026-09-12-gate0-implementation.md`, especially T00, the closed
  config shape, and the digest/lock requirements;
- `docs/implementation-spec-v1.1.md` and
  `docs/implementation-spec-v1.1.1-erratum.md`;
- `docs/agent-runs/run-20260912-issue9/ledger.md` and the recovered Issue 9
  evidence.

The candidate paths are `src/gate0/config.py`,
`schemas/gate0/config.json`, `config/gate0/default.json`,
`requirements/gate0.lock`, `scripts/verify-gate0.py`,
`tests/gate0/unit/test_config.py`, and the golden config fixture. No candidate
files exist in this lane's working tree because the task is review-only; the
commit was inspected with `git show`.

## What is aligned

The candidate has the intended T00 path set and emits an immutable
`ConfigDigest` containing config and lock SHA-256 digests plus the declared
Python version. The schema is closed at the top level and nested objects,
requires the five retention classes, enforces the frozen query/threshold/window
constants, and includes the erratum-dependent `gate_owner_id` and
`review_input.authorized_root` fields in the concrete default. The verifier
has the requested `--config --digests` bootstrap and maps loader failures to
exit 30. The lock contains the approved `pytest==8.3.3` pin.

These are structural alignments only. Issue 9's ledger explicitly records that
the candidate was parked, not integrated, and that exact locked pytest/runtime
evidence was unavailable (`docs/agent-runs/run-20260912-issue9/ledger.md:31-47`).

## Blocking findings

### T00-C1 — digest fields are not validated as lowercase SHA-256 or bound to their payloads

The plan requires config digests to be lowercase 64-character SHA-256 strings
and says the blinding digest is the digest of the canonical ordered token map
(`docs/plans/2026-09-12-gate0-implementation.md:372-395`). The candidate schema
declares most digest fields as unconstrained strings, and the loader only checks
`len(processor_digest) == 64` and `len(egress_manifest_digest) == 64`; it does
not check hexadecimal/lowercase form, the other digest fields, or the
`blind_mapping_digest` against the canonical token map. A value such as 64
`z` characters therefore passes. This permits invalid identity/configuration
inputs into T01/T04/T10 and is a contract blocker.

Required disposition: add a reusable strict lowercase-hex SHA-256 schema/
validator (with the explicitly nullable `weights_digest` exception) and verify
the ordered token-map digest exactly as specified. Add negative tests for
non-hex, uppercase, wrong-length, and token-map mismatch values.

### T00-C2 — canonical lock-file requirements are not enforced

The plan requires `requirements/gate0.lock` to be canonical UTF-8 LF text and
the digest to cover its exact bytes (`docs/plans/2026-09-12-gate0-implementation.md:213`).
The candidate reads raw bytes and checks only that they end in `\\n`; invalid
UTF-8 and CRLF text are accepted. There is also no test proving that a byte
change changes the emitted lock digest or that noncanonical encoding/newline
forms are rejected. This is a reproducibility and runtime-identity blocker.

Required disposition: strict UTF-8 decode, reject CR bytes/noncanonical newline
forms, retain the exact-byte SHA-256, and add mutation/noncanonical lock tests.

### T00-C3 — secret-bearing configuration is not rejected

T00 explicitly requires malformed/secret-bearing config to fail with exit 30
(`docs/plans/2026-09-12-gate0-implementation.md:81-83`). The candidate has no
secret scan or endpoint/credential guard; all strings are accepted by the
schema, including secret-like values placed in paths, model identity, policy,
or retention fields. The default is harmless, but the loader contract is not
closed against a supplied config. Add a deterministic secret-bearing input
test and fail closed without printing the value.

### T00-C4 — required golden/negative coverage and acceptance evidence are incomplete

`tests/gate0/unit/test_config.py` exercises the live default and basic unknown,
required, enum, lock-missing, and schema-shape cases, but does not consume or
compare `tests/gate0/fixtures/golden/config.json`; it does not cover secret
rejection, digest binding/format, canonical lock bytes, or config/lock mutation
identity. The Issue 9 ledger records no exact locked pytest evidence and keeps
T00/T01 incomplete (`docs/agent-runs/run-20260912-issue9/ledger.md:38-47`).
Therefore the candidate cannot be certified GREEN under the task's RED/GREEN
contract even where the happy-path implementation appears plausible.

Required disposition: extend the named T00 test command with the missing
golden, secret, digest, and lock-oracle cases, then rerun in the authorized
exact environment before integration.

## Non-blocking observations

- `load_config` defaults the lock path relative to the process working
  directory rather than resolving it beside the repository/config; callers
  should pass the approved path explicitly or the implementation should make
  the path contract unambiguous.
- The custom schema validator is intentionally small but does not implement
  JSON Schema numeric bounds/formats beyond the currently declared const/enum/
  cardinality rules; any added config constraints must be represented in both
  the schema and validator rather than silently relying on one.
- The verifier's `parse_known_args`/boolean flags do not reject repeated
  `--config` or `--digests`; this is not independently a T00 blocker unless the
  CLI exact-option policy is made applicable to this bootstrap.

## Verdict and handoff

`T00_NEEDS_WORK` / `PARKED`: the candidate has useful structural groundwork,
but C1–C4 must be resolved and exact test evidence obtained before accepting
the paths on canonical `main`. No code was changed in this lane.

Compact handoff: status `COMPLETE`; lane `t00-contract`; base/head before memo
commit `a79df90cf12f6e448c1e30ee1eeb29684a37cdaf`; changed path: this memo;
verdict `T00_NEEDS_WORK`; blockers `C1 digest integrity/binding, C2 canonical
lock validation, C3 secret rejection, C4 missing golden/negative evidence`.
