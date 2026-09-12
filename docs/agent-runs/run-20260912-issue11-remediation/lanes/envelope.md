# Issue 11 remediation — envelope lane

## Handoff

| Field | Value |
|---|---|
| Run/lane | `run-20260912-issue11-remediation` / `envelope` |
| Branch | `agent/run-20260912-issue11-remediation/envelope` |
| Base | `c4aa220ba1b56e976771059d725f7ffedc963410` |
| Effective model | VERIFIED `gpt-5.6-luna` / `medium` |
| Mode | `CANDIDATE_WRITE` |
| Owned paths | `src/gate0/identity.py`, `src/gate0/canonical_json.py`, `src/gate0/contracts/types.py`, this memo |

## Implementation

Implemented the frozen T01 identity/envelope surface without importing the
rejected Issue 9 candidate wholesale:

- `identity.py` is the single opaque-ID authority (`^[a-z0-9][a-z0-9_-]{0,127}$`),
  with lowercase SHA-256 validation and byte/JSON digest helpers.
- `canonical_json.py` emits deterministic UTF-8 JSON without an implicit object
  terminator, LF-terminates canonical JSONL, rejects non-finite values,
  non-string object keys, duplicate/unsorted record IDs, non-canonical JSONL,
  CRLF, blank lines, invalid UTF-8, and normalizes the Markdown exception.
- `contracts/types.py` defines closed typed `ArtifactRef` and
  `ArtifactEnvelope` dataclasses, the 13-artifact registry, exact
  `gate0.v1` schema-version registry, strict RFC-3339 timestamp parser,
  retention/availability enums, payload digest scopes, envelope binding, and
  the five-field JSONL record digest helper.

The convenience `ArtifactEnvelope.create()` remains available for deterministic
synthetic fixtures, but constructed envelopes are strict and reject unknown
artifact/version, digest, ID, timestamp, enum, ref type/order, or algorithm
values. JSONL record/file and Markdown digest scopes deliberately exclude
envelope fields and use the frozen byte boundaries.

## Verification

The repository base has no T01 focused tests or exact `python` executable in
this lane (`python` and `.venv-gate0/bin/python` were unavailable), so a pytest
RED/GREEN run is `NOT_OBSERVED`. A direct `python3` smoke check passed for
canonical key ordering, strict envelope creation, and payload binding. The
parent integrator must run the authoritative focused pytest command in the
exact environment after integrating this lane.

## Integration expectations

The parent validator/schema lane should consume `ARTIFACT_TYPES`,
`SCHEMA_VERSIONS`, `RECORD_TYPES`, `ArtifactRef`, `ArtifactEnvelope`,
`record_digest`, and `payload_digest`. It should retain the exact envelope
field set, resolve typed refs and policy IDs against candidate artifacts, and
apply artifact-specific payload schemas; these files intentionally do not
attempt to implement cross-artifact FK/cardinality validation or mutate
schemas/tests/verifier-owned paths.

Status: `COMPLETE`; verdict: `CANDIDATE_IMPLEMENTATION_READY_FOR_INTEGRATION`;
blocker: exact T01 environment/tests unavailable in this isolated lane.
