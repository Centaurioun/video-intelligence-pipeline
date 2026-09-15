# Gate-3 Selected-Candidate — Remediation Generation 2 Exit Matrix and Freeze

**Artifact status:** `GEN2_REMEDIATION_COMPLETE — FRESH SEALED CERTIFICATION DISPATCHED`
**Supersedes:** nothing. This artifact is **additive**. It does not rewrite the gen-1 freeze
(`SELECTED_CANDIDATE_REMEDIATION_GEN1_FREEZE_AND_RUNTIME_HANDOFF.md`) or the failed round-1 /
re-certification evidence, both of which remain byte-exact historical record.
**Run ID:** `run-20260914-gate3-selected-implementation-v1`, sub-directory `gen2`
**Epoch:** Root Epoch 1, remediation generation 2 (fresh DeepSeek Harness instance)
**Maturity:** `M1_CONTRACTED` (unchanged — this artifact does **not** promote maturity)
**Maturity ceiling under current authorization:** `M3_SYNTHETIC_READY`

> **Non-claim.** This is a *static* artifact. It is not runtime certification, not a Gate promotion,
> and not production or real-media authority. `RT-01`–`RT-04` have **not** been executed and are
> **not** authorized by this artifact. No final static closure is claimed here; the fresh sealed
> A/B/C certification result is recorded additively by the root adjudication that follows it.

## 1. Identity

| Field | Value |
| --- | --- |
| Branch (integration) | `gen2/integration` |
| **GEN2_CANDIDATE_SHA** | `9f26d3cbf0be473c64f9049ae79c7087249d3a86` |
| Gen-2 base (gen-1 certification SHA) | `6a38c5522ccac6c385bbcd567aa08633c4d94f26` |
| Superseded production-code SHA | `32eb36438149ed307f8044425005838bf0c2c1f3` (**not reused**) |
| Substrate base (Candidate A) | `b8af3378da7c9b84a07573f5c71ca03ae86f1087` |
| Canonical contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` — **unchanged** |
| Candidate-B namespace | absent from `src/`, `tests/`, `schemas/` |
| Authorization | `SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md` §2 |

Changed non-test paths vs the gen-2 base (all inside the authorized write scope):
`src/gate3/{refinement,container,evidence,qc,receipt,plan,relations,render_adapter,verify}.py`,
`schemas/gate3/refinement.json`.

## 2. BLOCKER disposition

| ID | FR | Disposition | Evidence |
| --- | --- | --- | --- |
| BLOCKER-1 | FR-01 | **CLOSED**. A persisted measurement artifact no longer creates authority by declaration: the artifact must name resolvable bytes whose real digest matches the declared digest AND whose re-measurement matches the declared facts. `_resolved_byte_source_path` opens and re-hashes; no digest trust, no directory search. All three binding consumers request resolution. | R1 module 18/18; root probe: fabricated `"b"*64` artifact refused |
| BLOCKER-2 | FR-02 / T8 | **CLOSED**. The reorder requirement is re-derived from the measured bytes via `ordinal.dts_evidence_required` in both the structural and the authoritative predicate; a masked self-declared flag is refused; declared reorder facts must match measurement; `dts_ticks` must be exact ints. | R1 module; reordered-bytes fixture |
| BLOCKER-3 | FR-02 / T2 | **CLOSED**. `_binding_covers` bounds `source_frame` endpoints `0 <= start < end <= retained`, preserving `end_is_stream_tail` semantics; enforced in the **authoritative predicate**, not only in `refine()`. No nominal-FPS inference. | R1 module; `10**9` / `-5` / off-by-one / bool-float refused |
| BLOCKER-4 | FR-06 / FR-14 | **CLOSED**. Technical PASS requires the record's own `source_content_digest` to equal the attestation's resolved digest, and `MEASURED` support additionally to hold byte authority; the `refinement_id` preimage is content-addressed with the resolved source digest so different byte sources cannot share a coverage key. | R2 module 14/14; 5 coercion PASS→BLOCKED paths |
| BLOCKER-5 | FR-07 | **CLOSED for the reachable exploit** — self-reported pass counts must satisfy int/not-bool, `modules_executed >= 1`, and `tests_passed <= modules_executed`, cross-checked against `expected_total_tests`. **Characterised residual, NOT closed:** a wholly fabricated but internally consistent manifest (e.g. 47/47) cannot be defeated inside `receipt.py` because the authoritative runner persists no per-module execution record and `scripts/run-gate3-suite.sh` is root-reserved (ledger D5). | R3 module; residual stated, not claimed |
| BLOCKER-6 | FR-07 / FR-08 | **CLOSED**. The receipt re-derives the persisted manifest's load-bearing inventory: present, non-empty, every declared digest recompute-verified, and complete against the actual load-bearing surface. Forged digest, absent key, empty key, and unresolvable path all block. | R3 module; verified against the real runner manifest |
| BLOCKER-7 | FR-07 | **CLOSED**. Candidate identity binds only to the manifest's REVISION identity (`input_revision_refs`); `idempotency_key` and `attempt_id` are **reclassified** under their own distinct typed checks (not deleted, not weakened), and the manifest run attempt is cross-bound to the expected verifier attempt. | R3 module incl. 3 shipped-CLI reproductions |
| BLOCKER-8 | FR-03 / FR-10 | **CLOSED schema-side** per binding ruling `R-07.b`: `extent_state`, `last_frame_extent`, `tail_measurement_ref` added as **optional properties only**, typed `string` / `["integer","null"]` / `string`, with **no** `enum`/`const` per `R-07.a`; `required` and `additionalProperties: false` unchanged. | R4 module; static `schemas` + `properties` PASS |
| BLOCKER-9 | FR-12 | **CLOSED**. Cross-space Match requires a mapping whose FR-04 status is **recomputed** to `exact`/`quantized` via `validate_hop` **and** whose declared domain pair connects the two compared, differing domains; fully fail-closed and never calls a caller-supplied method. | R5 module 21/21 incl. 7 positive controls |

## 3. MAJOR disposition

| ID | FR | Disposition |
| --- | --- | --- |
| MAJOR-A | FR-09 | **CLOSED**. `RESOURCE_EVIDENCE_NOT_SUBSTANTIVE` requires the ceilings-vs-observed recomputation basis before the resource axis may be acceptable; `lease.py` semantics untouched. |
| MAJOR-B | FR-02 / FR-10 | **CLOSED producer-side and consumer-side**. Type-aware exact-integer identity at every enumerated authority site in `refinement.py`/`container.py` (incl. the previously unguarded `nb_frames`), plus `evidence.py`, `qc.py`, `verify.py` and `receipt.py`. `schema_subset.py` was already type-aware and is unchanged. |
| MAJOR-C | FR-11 | **CLOSED**. For `plan_scope == "REAL"` a non-empty declared `source_revision_id` must be listed; a missing/`None`/empty value no longer exempts the link. `SYNTHETIC_FIXTURE` structural states preserved (measured: an unconditional reject breaks three frozen tests). |
| MAJOR-D | FR-10 / FR-15 | **CLOSED producer + consumer, schema unchanged.** A.6 (`implementation plan:7957`) is authoritative, so `edit_plan_revision.json` is byte-identical; `to_record()` projects placement-id strings while FR-13 validates the full internal records; `render_adapter` resolves ids with strict A.7 admission and plan cross-binding. |

## 4. Root adjudications that changed a reported finding

* **BLOCKER-1**: the certifier's literal claim (inline `measurement_artifact` dict binds) is
  **REFUTED**; the real defect is the persisted-artifact path seam. The regression is anchored on the
  reproduced behaviour.
* **MAJOR-D**: the root initially leaned toward loosening A.6 and **corrected against primary text** —
  A.6 is correct, so the schema was left untouched and the producer/consumer repaired instead.
* **MINOR-1 / MINOR-3**: explicitly out of the bounded scope. Recorded, not patched; MINOR-1's
  artifact-refusal assertion was inverted because it asserted the wrong expectation, and the two
  genuinely-open findings carry `expectedFailure` markers with an owner-decision note. An XPASS will
  force their removal.
* **Root fixes applied as integrator** (`verify.py`, `receipt.py` type seams; a domain-correct
  stream-tail end comparison in `refinement.py`) and one regression the root introduced and then
  repaired (two R2 setup assertions that asserted the now-eliminated collision were re-anchored on
  strictly stronger assertions).

## 5. Verification evidence at `GEN2_CANDIDATE_SHA`

| Command | Observed |
| --- | --- |
| `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | **exit 0** — `Ran 667 tests … OK (expected failures=2)` |
| `bash scripts/run-gate3-suite.sh` | **exit 0** — `modules_executed 73/73`, `failures []` |
| `python3 scripts/verify-gate3.py` | **exit 0** — `verification_verdict PASS`, `mandatory_checks_passed true`, `agreement AGREE` |
| `gate3_static_checks.py --check placeholders,scope,blob,schemas,properties,inventory` | **OVERALL: PASS**, `integrated paths checked: 183` |
| `gate3_static_checks.py --check suite` | **PASS** (correct `PYTHONPATH=src` invocation, runner exit 0) |

Inventory at the frozen SHA: **73 test modules**, 667 discovered tests, 2 documented expected
failures (MINOR-1, MINOR-3), 1 conditional `test_suite_budget` skip when the runner artifact is
absent.

## 6. Non-authorizations respected

No `RT-01`–`RT-04` execution; no runtime evidence of any kind exists in Git history. No
protected/archive media, no real-media editing or export, no provider/cloud/model call or download,
no model change, no production promotion, no Gate promotion, no maturity promotion, no write to
canonical `main` (`main = d7ad5a6`, `origin/main = bcdffb5`, untouched), no destructive Git, no
`T1`–`T11` redesign, no change to the five canonical evidence classes, no source-media mutation.

## 7. Next step (dispatched, not performed here)

Three fresh, independent, sealed certifier lanes (A authority/spec, B adversarial false-green,
C integration/completeness) dispatched from exactly `GEN2_CANDIDATE_SHA`, forbidden from reading one
another's reports or the prior certifier memos before handoff. Their union is adjudicated by the root
in the follow-up adjudication artifact. Per the generation-2 convergence rule, any justified
load-bearing blocker in that result **stops** Root Epoch 1 with `STATIC_RE_CERTIFICATION_BLOCKED_AFTER_GEN2`;
generation 3 is not authorized.
