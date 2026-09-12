# Issue #11 T01 test-oracles lane memo

## Preflight

| Field | Observed |
|---|---|
| Run/lane | `run-20260912-issue11` / `test-oracles` |
| Branch/worktree | `agent/run-20260912-issue11/test-oracles` / `.worktrees/issue11/test-oracles` |
| Base/head before memo | `a79df90cf12f6e448c1e30ee1eeb29684a37cdaf` |
| Model/reasoning | VERIFIED `gpt-5.6-luna` / `medium` |
| Mode/write scope | `REVIEW_ONLY`; this memo only |
| Network/package/provider activity | None |

Reviewed the Issue #10 recovery oracle memo (`docs/agent-runs/run-20260912-issue9-recovery/lanes/t01-test-oracles.md`), its companion schema/envelope/FK reviews, the T01 plan matrix, v1.1 §9, and the v1.1.1 erratum. The canonical base has no `tests/gate0/`, `src/gate0/`, `schemas/gate0/`, or verifier surface. The recoverable candidate is `codex/issue9-gate0` (latest candidate commit `332532e`); observations below are from that branch and are not acceptance evidence.

## Candidate test/oracle assessment

The candidate has only three focused unit files and two tiny golden JSON files:

- `test_identity.py`: stable opaque ID/digest separation, path-like rejection, and canonical JSON digest. It correctly accepts `run_not-hex` under the normative opaque-ID regex, but does not test the full boundary matrix (empty/uppercase/unicode/path/129-character IDs, legal hyphen/underscore cases, or all ID-bearing fields).
- `test_canonical_json.py`: UTF-8/key ordering, LF count, and NaN rejection. It lacks positive/negative infinity, nested non-finite values, integer-vs-float rules, CRLF/blank-line/unsorted JSONL rejection, canonical number checks, and byte-exact JSONL/file-digest scope tests.
- `test_schemas.py`: registry count/path existence, a minimal envelope unknown-key check, a fourteenth-artifact check, one ad-hoc policy-ID check, and one minimal source record. It does not exercise the required 13 artifact-specific closed schemas, nested unknown fields, required/optional/null rules, enum/type/finite/integer constraints, schema-version/timestamp validation, typed `ArtifactRef`, record-envelope ownership, payload/file/record digest binding, or executable cross-file discovery-policy rules.
- `fixtures/golden/schemas.json`: records only schema version, count, and names. It is not a valid-record corpus and contains no invalid golden cases, per-artifact payloads, envelope/ref graph, digest bytes, or expected error categories.

The candidate schemas were previously identified as `additionalProperties: true` placeholders, and the verifier's foreign-key path uses an ad-hoc `policy_decision_ids` fixture rather than inspecting candidate artifact payloads. The Issue #10 memo's conclusion remains applicable: manual/compile checks or a verifier that merely checks registry names cannot substitute for pytest RED/GREEN evidence.

## Required RED/GREEN oracle closure

The owning focused command is exactly:

```bash
python -m pytest tests/gate0/unit/test_identity.py tests/gate0/unit/test_canonical_json.py tests/gate0/unit/test_schemas.py -q
```

RED must be observed after test collection/import succeeds and before the owning behavior exists. It must fail on intended assertions, including at least: identity boundary, non-finite/canonical JSON, closed field/type/enum schemas, unknown nested fields, record/envelope digest binding, typed refs, discovery FK/scope/purpose/cardinality, and 13-file/unknown-artifact count. Import/collection failure is an environment or test defect, not valid RED.

GREEN reruns the identical command after the smallest T01 implementation and requires every valid golden to validate and round-trip byte-identically, while every invalid golden fails at a stable contract error/category. REFACTOR reruns the same command after helper extraction and then the exact verifier:

```bash
python scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13
```

The parent must preserve command output and interpreter/pytest versions in the Issue #11 ledger/receipt. A different executable path may establish the environment, but the recorded task command remains the plan-authoritative command; do not report GREEN from a substitute framework or unrecorded manual assertions.

## Minimum test-owned golden matrix

The test lane should add valid and invalid fixtures without adding runtime artifacts or weakening schemas. At minimum, each of the 13 registered files needs one valid closed payload and targeted negatives for required-field omission, wrong scalar/array/object type, unknown field (including nested), invalid enum, non-finite/negative integer where prohibited, invalid ID/digest/timestamp/schema version, and optional-null/omission rules. Cross-artifact goldens must include:

1. one ALLOW/DISCOVER decision covering one revision (valid);
2. one decision covering multiple ordered revisions, including excluded-after-probe (valid);
3. per-row/multiple discovery decisions, missing/unknown/duplicate FK, scope/order mismatch, wrong allowed types, expired/revoked/deny, and purpose mismatch (invalid);
4. embedded/copied `PolicyDecision` in an authorization row (invalid);
5. same-candidate payload and envelope scalar-ID equality, typed ref ID/type/digest resolution, duplicate/unsorted refs (valid/invalid as applicable);
6. record digest mutation, payload mutation, line reorder/CRLF/blank-line/whitespace mutation, and envelope-only mutation proving the declared digest scope;
7. exactly 13 registry names/files, duplicate/missing/renamed/fourteenth result artifact, with `config` and schema files excluded from result count.

The 13 runtime names remain exactly those in the plan: `source_manifest.json`, `discovery_authorizations.jsonl`, `policy_decisions.jsonl`, `split_manifest.json`, `queries.jsonl`, `gold_events.jsonl`, `window_judgments.jsonl`, `window_sample_manifest.jsonl`, `run_manifest.json`, `ranked_candidates.jsonl`, `runtime_and_failure_ledger.json`, `metrics.json`, and `gate_decision.md`.

## Test-only constraints

- Own only `tests/gate0/**` and `tests/gate0/fixtures/**` in the implementation wave; do not modify production code, schemas, verifier, lockfile, config, or real/archive media from this lane.
- Fixtures are checked-in, test-owned, tiny, deterministic, stable-ID artifacts only. Use the required catalog IDs where relevant (`cfr_4s`, `vfr_nonunit`, `vfr_negative`, `duplicate_pts`, `missing_pts`, `boundary_end`, `tie_oracle`); T01 must not add media or generated runtime outputs. The tiny FFmpeg/ffprobe smoke fixture belongs to the later media/T05 surface, not T01.
- Keep golden payloads separate from labels/judgments used by later ranking/evaluation; T01 tests must not read gold to validate ranking behavior or introduce provider/model/network dependencies.
- Do not encode unresolved contract gaps as permissive assertions. Timestamp grammar and registered schema-version values must be frozen by the implementation's explicit bounded contract/ruling and tested consistently; arbitrary non-empty strings are not acceptable.
- Test failures must assert stable public contract categories/messages without coupling to private implementation line numbers. Unknown fields must be rejected recursively, and `None` must not be used as a generic missing-value sentinel where the contract requires omission or `NOT_OBSERVED`.
- Preserve source immutability and no-egress scope; no test may delete, rewrite, canonicalize, demote, or scheduler-skip source media, contact providers, download weights, or use cloud services.

## Verdict / handoff

`T01_TEST_ORACLES_NEEDS_IMPLEMENTATION`: the recoverable candidate tests and goldens are materially incomplete and cannot provide RED/GREEN acceptance. Implement the missing test-owned oracle matrix under the exact focused command, capture genuine RED then GREEN then REFACTOR output in the Issue #11 ledger, and run the exact schema/FK/count verifier. No T01 acceptance follows from the candidate's current six tests, placeholder schemas, ad-hoc FK fixture, or prior manual checks.

Compact handoff: `status=COMPLETE`; `lane=test-oracles`; `base=a79df90cf12f6e448c1e30ee1eeb29684a37cdaf`; `memo=docs/agent-runs/run-20260912-issue11/lanes/test-oracles.md`; `changed_paths=1 memo`; `verdict=T01_TEST_ORACLES_NEEDS_IMPLEMENTATION`; `blockers=missing field-level/cross-file goldens and durable pytest RED/GREEN/REFACTOR evidence`.
