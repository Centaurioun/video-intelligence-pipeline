# Schema certification — run-20260912-issue11-cert

**Lane:** `schema-cert`  
**Mode:** `REVIEW_ONLY` (no implementation edits)  
**Base:** `496551c04c2c5fcd64f740f88de28ff3aea1fe7c`  
**Verdict:** `BLOCKED`

## Evidence

- Focused T01 command, with the repository's available interpreter and explicit
  source path:

  `PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_identity.py tests/gate0/unit/test_canonical_json.py tests/gate0/unit/test_schemas.py -q`

  Result: `35 passed in 0.06s`.
- Exact verifier command:

  `.venv-gate0/bin/python scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13`

  Result: `artifact_count=13`, `foreign_keys=PASS (structural gate)`,
  `schemas=PASS`.
- `schemas/gate0/registry.json` contains exactly the 13 filenames and every
  registry target exists. The focused tests recursively confirm
  `additionalProperties: false` for object nodes and top-level/payload
  required arrays where present.
- Direct type-level checks passed for `ArtifactRef` registration and ID/digest
  validation, `ArtifactEnvelope` SHA-256/schema/status/timestamp validation,
  deterministic payload binding (`binds(payload) == True`, changed payload is
  `False`), and rejection of non-finite canonical JSON values and timezone-less
  timestamps.

## Blocking finding: registry field contract is not synchronized with schemas

The registry's `required_payload_fields` is materially inconsistent with the
executable schema required fields. A deterministic comparison of each JSON
schema's required set against that registry metadata produced:

```text
discovery_authorizations.jsonl: schema-only policy_decision_id
gold_events.jsonl: schema-only end, endpoint_semantics, evidence_class, origin, precision, producer_attempt_id, refinement_eligibility, start, stream_index, time_base, time_domain
run_manifest.json: schema-only artifact_envelopes, schema_version
ranked_candidates.jsonl: registry-only candidate_id, query_id, rank, representation_id, score; schema-only payload, record_digest, record_id, record_schema_version, record_type
runtime_and_failure_ledger.json: registry-only attempt_id, event_id, event_status, event_type; schema-only events, schema_version
metrics.json: registry-only denominator, metric_id, metric_type, numerator, population_id, status; schema-only metrics, schema_version
```

The first three schema-only differences are additional required fields omitted
from the registry metadata; the final three are direct shape/field-name
contradictions (including nullable `score`/`rank` in the ranked-candidate
payload and the newer event/metric structures). Therefore the 13-entry count,
closed-object checks, identity/digest helpers, and envelope binding are green,
but the requested all-entry required/optional/null field contract cannot be
certified as internally coherent. The verifier's `schemas=PASS` is only a
registry/file-existence structural check and does not detect this mismatch.

## Scope notes

- No implementation, schema, registry, or test file was changed in this lane.
- The working tree had a pre-existing untracked `.venv-gate0` symlink; it was
  not touched.
- Recommended disposition: reconcile `registry.json.required_payload_fields`
  with the authoritative schema payload/top-level shapes (including explicit
  optional-vs-null semantics), add a consistency oracle, then rerun this exact
  certification.
