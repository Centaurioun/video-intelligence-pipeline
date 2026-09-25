# R01 — Root-J independent verification findings (pre-lane consolidation)

BASE_SHA=6afbbf24b4e685d95a726fe02afb11382ad2f233
AUTHOR=Root J (main orchestrator, direct verification)

This memo records Root-J-direct verification performed in parallel with falsification
lanes L01–L08. It exists so that lane findings can be deduplicated against already-known
evidence and so that no probe is repeated.

## Verified properties (no defect)

| # | Property | Evidence |
|---|---|---|
| V1 | Historical-E gate1 tree ports byte-identically | all 43 blobs `git hash-object` == `git rev-parse <E>:<path>` |
| V2 | Salvaged framework is green on current main | `tests/gate1` 269 passed; `tests/gate0` 179 passed |
| V3 | Combined suite green after ADAPT-1 | `pytest tests` 882 passed |
| V4 | `src/gate1` self-contained | 14 submodules import cleanly; zero non-gate1 product imports; zero provider/network/model imports |
| V5 | All 14 shipped schemas are valid draft 2020-12 | parsed + `$schema` checked |
| V6 | Registry graph is a valid DAG in pipeline order | 29 edges, 0 dangling, 0 order violations, 0 cycles, 3 roots |
| V7 | Run-root closure emits exactly the 14 declared artifacts | enumerated emitted files == registry spec paths |
| V8 | Cross-process determinism | 6 fresh interpreters, `PYTHONHASHSEED` 0–5, identical run-root digest `a9bbd28c…6921` |
| V9 | E-DELTA-1 closure is real | `ErrorCode` is a 116-member `StrEnum`; all 116 members are constructed somewhere in `src/gate1`; 0 dead codes; `Gate1Error.code` is typed, never always `INVALID_DOMAIN_VALUE` |
| V10 | Verifier does not import producer orchestration | `verify.py` imports no `control`/`ranking`/`evaluation`/`synthetic` symbol |
| V11 | Workspace verifier: `src/gate1/**` fully authorized | all 15 paths `AUTHORIZED_HISTORICAL`, `unauthorized-count=0`, failures stay at the pre-existing 3 |
| V12 | Secret scan clean | no credential material in the 43 changed paths |

## Falsified hypotheses (not defects)

| # | Hypothesis | Why falsified |
|---|---|---|
| F1 | `frozen_population` dataclass/schema mismatch is a real inconsistency | The dataclass holds internal derived denominators while the shipped document holds the authoritative ID lists; `_population_material` is the exact digest preimage and `frozen_population_document` projects the closed shape. `test_frozen_population_document_matches_closed_schema` pins key-set equality against `schema.required` and `schema.properties`. |
| F2 | Two string-only args to `_fail`/`_invalid` are non-vocabulary error codes | `control._invalid(detail)` legitimately has a *different* signature from the shared `_invalid(code, detail)`. False alarm of the AST probe. |
| F3 | 4 `ErrorCode` members are dead | Under a complete AST scan every one of the 116 members is constructed. The earlier "4 unused" came from a narrower literal-only definition. |

## Raw manifest-digest-layer rejections (defence-in-depth present)

Tampering `frozen_population.json` without also repairing `artifact_manifest.json` is
rejected at `ARTIFACT_DIGEST_MISMATCH` for all of: undeclared key, reversed ids,
duplicate ids, self-consistent forged membership.

## CONFIRMED FINDING R01-1 — artifact payload key closure is not enforced semantically

SEVERITY=IMPORTANT
FILE=`src/gate1/verify.py:205-216` (`_frozen_population`); schema `schemas/gate1/frozen_population.v1.json`
(`additionalProperties: false`)

- INVARIANT_AT_RISK: a sealed Gate-1 artifact must conform to its shipped closed schema.
  `frozen_population.v1.json` declares `"additionalProperties": false` and a `required`
  set equal to its `properties` set.
- REPRODUCTION (full attacker model — artifact rewritten AND its manifest entry digest
  repaired, the model the manifest exists to defend against):
  1. `run_synthetic(spec(), root)`
  2. read `root/frozen_population.json`, set `doc["surprise"] = 1`
  3. write it back canonically, then set `artifact_manifest.json`'s entry digest for
     `frozen_population.json` to `sha256` of the new bytes
  4. `verify_run(root)`
- OBSERVED: `verify_run` **ACCEPTED** the tampered run (`C1 undeclared key + manifest repaired: verify_run ACCEPTED`).
- ALSO OBSERVED: reversing `quality_unit_ids` (breaking the producer's documented sorted
  order) was likewise **ACCEPTED** (`C3`).
- WHY IT IS NOT CAUGHT: `_frozen_population` recomputes the digest only over the declared
  preimage keys, so extra keys are invisible to it, and it never rejects unknown keys.
  There is no JSON-Schema validation at load time for any `schemas/gate1/*.json`.
- EXPECTED: an undeclared key must be refused with a typed `Gate1Error`
  (`UNKNOWN_*`/`INVALID_ARTIFACT_PAYLOAD`), matching the shipped schema.
- IMPACT: bounded. `frozen_population` member lists and denominators are independently
  cross-checked against the sealed disposition rows, so this is not a conservation or
  scoring forgery vector. It is a genuine schema-contract conformance gap and a
  defence-in-depth erosion: the only thing refusing this tamper today is the manifest
  digest, not the artifact's own declared closure. Precedent that the project treats this
  as a real class already exists — the historical review's fix for `comparison.json`
  explicitly added "undeclared keys rejected with INVALID_COMPARISON_SPEC".
- SUGGESTED_BOUNDED_FIX: enforce a per-artifact declared key set in the verifier's payload
  loaders (for `frozen_population` at minimum, keyed off the shipped schema), failing
  closed with a typed code. No redesign; no change to the digest preimage.

## Status

CONFIRMED_COUNT=1 (R01-1)
PENDING: dedup against L01–L08 when their memos land; repair during Cycle 5.
