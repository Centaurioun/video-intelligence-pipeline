# H3-E01 Scoped Locator Contract Impact Audit

**Status:** `E01_SCOPED_LOCATOR_IMPACT_AUDITED`
**Disposition:** `CONFORMS_WITHOUT_PRODUCT_CHANGE`
**Audit scope:** read-only review of the exact verified E01 candidate and the scoped locator-observation contract.

## Bound objects

- E01 candidate: `fe8bb575866522939d93a535ff1dab132bd25c4f`
- Candidate tree: `63688e31fb063509ad23c64551dee519e2997b14`
- Frozen core: `h3-e01-core-v1.0.1`, SHA-256 `1e35e72f5854b3d51f74c495f671c925207953c514f9c196fab992986fcc7ecc`
- Candidate `src/gate3/refinement.py` blob: `78d6c3b26ee877e11cfadc94a4ba0643a4ad8044`
- Scoped contract: `docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md`, blob `8dcbaaff709457652c9bc46ccf627f3854ae4f66`

The candidate and tree resolve to the supplied object IDs. The frozen core bytes at `origin/main` reproduce the supplied SHA-256. The contract object is a Git blob. The candidate refinement blob reproduces the supplied `gate3_refinement` fingerprint. No candidate source, core, Atlas, or contract file was changed for this audit.

## Findings by requested question

| Audit point | Exact-candidate finding | Assessment |
|---|---|---|
| Refinement request path identity | `RefinementRequest` carries `source_locator`. The adapter hashes the request locator as a no-follow regular file. C2 request validation requires the locator string to equal the `container_path`; the persisted-artifact route additionally resolves and compares locator and byte-source paths. | Bound as request/path identity; not treated as content identity. |
| Expected source SHA use | The adapter requires the pre-measurement file digest to equal `expected_source_sha256`. The parser returns a digest of its own input bytes; that digest must also equal the request digest. C2 compares its expected digest to the resolved measured digest. | Fail-closed content binding. |
| Pre-measurement source hashing | `_sha256_regular_file` opens the final path component with `O_NOFOLLOW`, requires a regular file using `fstat`, and hashes it before ingress validation and timing measurement. | Matches frozen-core order and local-file requirement. |
| Private/stable byte use | `parse_iso_bmff_timing` calls `read_bytes()` once, parses the resulting immutable in-memory `raw` buffer, and computes `source_bytes_sha256` over that same buffer. The parser does not hash one path read and ask another tool to reopen the mutable path for PTS. | PTS input and measured digest are the same consumed byte sequence. The byte buffer is process-local and does not confer future locator authority. |
| PTS parser input | The adapter builds `PtsTable` directly from the parser's measured `pts_ticks` and `media_timescale`; then `refine` independently remeasures the named container and checks the supplied table and timebase against those bytes. | Source-native PTS and timebase are bound to measured bytes. |
| Source rehash after refinement | After `refine` returns, the adapter hashes the source again and refuses if the digest changed. It then calls `is_binding_eligible`, which remeasures the byte source and compares digest, stream, PTS enumeration, and timebase before returning a binding-eligible MEASURED result. | Post-refinement change is rejected; eligibility is also rechecked against bytes at predicate time. |
| External-path TOCTOU boundary | Hash-before/hash-after and predicate-time remeasurement detect digest changes at those observations; they do not make the external path atomic, lock it, or establish a simultaneous path-to-database-commit binding. A replacement after the final observation is outside this result's content claim and requires fresh byte verification on later use. | Compatible with the contract's stated TOCTOU limitation. |
| MEASURED evidence binding | `refine` emits `MEASURED` only after expected source digest, selected stream, PTS enumeration, and timebase match parser facts. The C2 binding entry stores the digest and request identity; the evidence digest covers the record; `is_binding_eligible` remeasures the bound byte source. | Claim is tied to observed bytes and the exact request. |
| Locator row as continuing authority | The E01 refinement path consumes a request path string and byte digest; it does not query or promote a `source_locations` row into current-byte authority. Its C2 path reference is remeasured when eligibility is checked. | No continuous current-byte authority is granted to a locator row or path. |

## TOCTOU interpretation

The contract states that a locator is an occurrence observation, not content identity, lease, watcher, or proof of bytes currently present. The E01 implementation retains that boundary. Its source digests attest the bytes actually read by the parser and verified against the request. The pre/post pathname hashes are change guards at their respective observations; they do not prove that an external path stayed fixed between all observations or after return. The content-bound refinement remains historical evidence about the hashed bytes, and any later use of external media must verify the expected digest again.

This distinction is why the remaining pathname race does not require product repair for the scoped contract: the implementation does not claim that the path remains authoritative after the observed byte binding, and eligibility is not a persistent path lease.

## Minimum future repair

`NONE` for this scoped contract. No successor core or product patch is required before making a conformance claim about this exact candidate. Future consumers that need the media again must resolve the locator as an observation and verify the expected source digest on the bytes they consume. A database locator-row redesign is outside this E01 audit.

## Review and verification

An independent read-only review is recorded in [`independent-review.md`](independent-review.md). It found no counterevidence and accepted the scoped disposition. Exact object identity, core hash, contract blob, candidate source blobs, and authored JSON syntax were checked with local Git/hash/parser commands. No tests were run or source files changed.

The repository-wide `scripts/verify-workspace.sh` was run before push. Its high-confidence staged secret scan passed. The full verifier exited 1 on three checks outside this audit: this execution branch is not `main`, the reference-pack `--check` failed, and the isolated worktree does not contain the ignored local `prototypes/google-video-analyzer/.env.local`. The other listed verifier checks passed. These results do not alter the read-only source/contract finding; the verifier failures are reported as repository-level limitations, not E01 Problems.

The requested local branch name was concurrently advanced by a separate H3-E05 docs commit while this audit was in progress. That commit was preserved and excluded. The audit was finalized on isolated local branch `codex/h3-e01-scoped-locator-impact-audit-20261004-work` and pushed non-force to the exact requested remote branch `codex/h3-e01-scoped-locator-impact-audit-20261004`.

## Final receipt

```text
TASK=H3-E01-SCOPED-LOCATOR-EXACT-HEAD-IMPACT-AUDIT
STATUS=E01_SCOPED_LOCATOR_IMPACT_AUDITED
E01_CANDIDATE=fe8bb575866522939d93a535ff1dab132bd25c4f
E01_TREE=63688e31fb063509ad23c64551dee519e2997b14
SCOPED_CONTRACT=locator_source_observation_semantics_v1@8dcbaaff709457652c9bc46ccf627f3854ae4f66
SOURCE_BYTE_BINDING=EXPECTED_SHA_CHECKED_BEFORE_MEASUREMENT_AND_AGAINST_PARSER_BYTES; POST_REFINEMENT_REHASH_AND_PREDICATE_REMEASUREMENT
PTS_INPUT_BINDING=PARSER_PTS_AND_SHA256_DERIVED_FROM_SAME_READ_BYTES; TABLE_CROSSCHECKED_BY_REFINEMENT
TOCTOU_ANALYSIS=PRE_POST_AND_PREDICATE_OBSERVATIONS_DETECT_DIGEST_DRIFT_BUT_DO_NOT_LOCK_PATH_OR_PROVE_ATOMIC_DB_COMMIT
MEASURED_AUTHORITY=CONTENT_BOUND_TO_OBSERVED_DIGEST; NO_CONTINUOUS_LOCATOR_AUTHORITY
DISPOSITION=CONFORMS_WITHOUT_PRODUCT_CHANGE
MINIMUM_FUTURE_REPAIR=NONE
CODE_REVIEW=ACCEPTED_NO_FINDINGS; NO_PRODUCT_CHANGE_REVIEWED
PROBLEMS=NONE
PROBLEMS=NONE; REPOSITORY_VERIFIER=FAILED_3_UNRELATED_CHECKS; STAGED_SECRET_SCAN=PASS
PUSH_STATUS=NONFORCE_PUSHED_TO_REQUESTED_REMOTE_BRANCH
NEXT_ACTION=VERIFY_FINAL_REMOTE_HEAD_AND_REPORT
```
