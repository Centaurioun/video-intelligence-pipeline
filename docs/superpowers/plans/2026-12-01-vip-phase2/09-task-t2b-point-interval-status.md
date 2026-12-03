# T2b — Explicit interval availability for point candidates

## Scope and source evidence

Canonical `MultiSourceRetrievalCandidate` stores one `source_sample_pts` locator and its rational timebase; its docstring explicitly says it is not an interval. The verified multi-source fixture also asserts no `source_pts_interval` is present. No paired persisted/native boundaries are available from this hit contract, so this slice does not construct intervals.

## Change

Shared `DiscoveryCandidate` now carries `interval_availability="UNAVAILABLE"` by default, and the existing MCP candidate allowlist projects that state for search and candidate detail. Candidates remain `candidate_type="POINT"`; the status makes the missing interval capability explicit without weakening occurrence, revision, stream, or timebase attribution.

## Verification

- RED: the new discovery assertion failed because `DiscoveryCandidate` had no interval availability field.
- GREEN: 16 discovery-service tests and 10 MCP-handler tests pass in the partial verified source snapshot. Eight multi-query tests also pass. `py_compile` passed for the changed service, MCP handler, and focused tests.
- MCP projection tests cover both search and transient candidate detail; public fields remain allowlisted.

## Limits

This is only the explicit point/unavailable response state. It does not produce interval candidates. Paired native boundaries, rational timebase, verified revision/occurrence/stream provenance, and suitable source evidence remain prerequisites. Package-level integration is unverified; no model, media, protected index, or record was accessed.

