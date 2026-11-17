# M1 Final Review

**Disposition:** NEEDS_REPAIR  
**Base:** `a3b3509378f965ec8e6e6978a99a95506b4428bc`  
**Head:** `b0392befec70a62cb294629d983c81125f13e197`

## Strengths

- The revised candidate removes the out-of-scope `status-local` command and its coordinator helper/test. `index-local` and `query-local` remain in the parser and are the tested supported entrypoints.
- The integration test builds a generated decodable fixture, invokes indexing and querying in separate OS processes, removes the source before query, checks the persistent generation/space identity, rank, source digest, integer PTS and rational timebase, then checks profile-mismatch refusal.
- The mismatch path fails closed; the query process succeeds after the source is removed, providing evidence that it does not decode or reindex that source.

## Issues

### P1 — Query output does not type the returned point

`src/vip_fvs/coordinator.py` returns serialized `SearchHit` fields (rank, score, PTS, timebase, and provenance), but no `location_kind: "POINT"` or equivalent typed point projection. The new CLI acceptance test likewise checks numeric PTS/timebase without asserting the required POINT classification. M1 explicitly requires clear ranked POINT/provenance output, and typed location evidence prevents a point match from being mistaken for an edit interval. Add the existing POINT representation to the query hit projection and assert it in the fresh-process CLI test; keep interval width `NOT_OBSERVED` and preserve source-native PTS/timebase provenance.

The earlier P1 about unscoped `status-local` inspection is resolved by this exact candidate: no `status-local` reference remains in the reviewed CLI, coordinator, or test files.

## Declined to judge

- Authentic model quality, protected media behavior, and hosted CI were outside the authorized generated-fixture scope and were not run.
- The 37 focused tests were run on the pre-removal candidate; the repair removes only `status-local` code/test and leaves the cross-process acceptance test unchanged. The fresh-process generated-media test was therefore not rerun in this review lane.

## Verification

- `git diff --check a3b3509378f965ec8e6e6978a99a95506b4428bc..b0392befec70a62cb294629d983c81125f13e197` — clean.
- `rg -n "status-local|status_local" src/vip_fvs/cli.py src/vip_fvs/coordinator.py tests/vip_fvs/integration/test_product_index_query.py` — no matches.
- Inspected full base-to-head diff and confirmed the original two-process CLI test remains in the repaired candidate.

**Limit:** This review confirms only generated-media, synthetic-profile behavior; no authentic media or model was exercised.
