# H3-B05 Source Trust and License Evidence Implementation Plan

> **For agentic workers:** Use the repository's PARALLEL_PORTFOLIO workflow for independent tasks and `executing-plans` for coupled tasks. TDD applies to verifier behavior. Follow the repository lane protocol; no child writes directly to `main`.

**Goal:** Implement the approved B+D source-trust and local-synthetic license evidence gates for B05 without making a 224 admission decision.

**Architecture:** Keep source trust and license disposition as candidate-specific immutable evidence records consumed by the existing B05 candidate-admission contract. Add only the minimal typed record schemas and a narrow admission verifier/aggregation layer; retain the existing protected-release manifest-v1 and its separately designed v2 evolution without conflating manifest validity with source trust or license/use.

**Tech Stack:** Python 3, JSON Schema Draft 2020-12, pytest, existing B05 candidate admission JSON and protected model release manifest contract.

**Spec:** `docs/superpowers/specs/2026-10-05-h3-b05-public-model-source-trust-license-design.md`; owner disposition: `docs/decisions/2026-10-05-h3-b05-local-synthetic-model-trust-license-owner-decision.md`.

## Global Constraints

- Scope is `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION` only.
- Trust basis is B + D; C is optional corroboration; A is optional higher assurance unless a separately approved higher-risk policy requires it.
- No cryptographic publisher attestation or legal conclusion may be claimed from platform identity, hashes, metadata, or owner disposition.
- Download/acquisition authority for absent bytes is `false`; protected-media authority, deployment authority, and redistribution authority are `false`.
- No model download, model execution, external evidence lookup, admission override, Atlas/controller mutation, provider call, protected-media work, production deployment, redistribution, or Gate promotion.
- Do not make the final 224 candidate-admission decision. Preserve independently unresolved processor and manifest-v2 gates.
- Unknown training-data provenance/terms alone are not a local-synthetic blocker unless a known restriction applies or governing policy explicitly requires the evidence.
- Immutable evidence records are append-only; corrections create a successor linked to the superseded record.

## Files and Boundaries

| Path | Responsibility |
|---|---|
| `docs/superpowers/specs/2026-10-05-h3-b05-model-selection-benchmark.md` | Normative local candidate trust/license sufficiency and independent gate aggregation rules. |
| `docs/agent-runs/run-20261005-h3-b05-model-benchmark-protocol/candidate-admission.json` | Versioned candidate-admission contract with distinct processor, manifest, source-trust, and license/use gate references/status. |
| `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/` | New trust-root and license-disposition record schemas, candidate-scoped evidence record templates/status, verifier outcomes, implementation receipt. No final 224 approval. |
| `scripts/verify_h3_b05_candidate_admission.py` | Narrow fail-closed validation of the four independent gate records and final aggregate admission status. |
| `tests/scripts/test_verify_h3_b05_candidate_admission.py` | TDD refusal and independent-closure regression tests for the verifier. |
| `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/independent-review.md` | Feature-level review of the implementation candidate after BUILD_GREEN. |

Do not modify `docs/agent-runs/run-20261004-h3-b05-model-artifact-admission/model-admission-manifest-schema.json` as part of trust/license work: it binds a closed protected artifact release and semantic identity. The H3-B05 protocol already has candidate-level trust and license fields. Do not implement protected manifest-v2 here. No standalone trust infrastructure is warranted by repository evidence.

## Review Focus

- Hashes and official platform namespace must never be accepted as cryptographic publisher attestation; tests reject trust records missing the explicit assumption/non-claim fields.
- Exact candidate/revision/artifact digest substitution must fail even when the evidence record itself is well-formed; tests bind all references to the same frozen candidate identity.
- Local scope must not grant download, protected-media, deployment, or redistribution authority; tests refuse any true authority value or wider purpose.
- Unknown training-data status must remain visible and nonblocking by itself, while known applicable prohibitions block; tests cover both cases.
- Processor and manifest-v2 failures must not be mislabeled as trust/license failures, and closing trust/license alone must not admit a candidate; tests cover the independent gate matrix and aggregator.

---

## Implementation DAG

Parallel work below is permitted only in isolated lanes with non-overlapping paths, exact base SHA, and a parent-owned integration branch. T1 is the shared contract owner. T2 and T3 depend on T1 and can run concurrently because they own separate paths. T4 integrates and verifies all gates. Candidate freeze precedes final admission rerun.

### Task 1: Amend B05 candidate admission policy and contract

**Dependencies:** none.
**Write ownership:** one policy/contract writer owns exactly the two files listed below.
**Authority:** owner decision in `docs/decisions/2026-10-05-h3-b05-local-synthetic-model-trust-license-owner-decision.md`; approved design at Design HEAD `232989409126152fb076e9516b01be693607353f`.

**Files:**
- Modify: `docs/superpowers/specs/2026-10-05-h3-b05-model-selection-benchmark.md` §3.1 only.
- Modify: `docs/agent-runs/run-20261005-h3-b05-model-benchmark-protocol/candidate-admission.json`.

**Steps:**

- [ ] Add a normative B+D sufficiency rule: official canonical platform/repository identity, exact immutable revision, revision-bound retained metadata, receipt/chain of custody, and file digests; owner trust root binds exact candidate and local purpose; explicitly state non-cryptographic limitation.
- [ ] Replace ambiguous trust `expected_source_trust_channel` semantics with a reference to the immutable trust-root evidence record while retaining acquisition provenance as a separate fact.
- [ ] Define license/use evidence coverage for model bytes, applicable tokenizer/runtime assets, implementation actually used, dependencies actually used, restrictions, and required notices; preserve `NOT_OBSERVED` and the training-data exception verbatim in substance.
- [ ] Specify four independent gate identifiers (`PROCESSOR_BINDING`, `MANIFEST_V2`, `SOURCE_TRUST`, `LICENSE_USE`) and a final aggregate rule requiring all four to pass. No gate sets another gate's result.
- [ ] Version the candidate-admission JSON schema when fields change; preserve the prior JSON as historical evidence in Git rather than rewriting unrelated records.
- [ ] Run `python3 -m json.tool docs/agent-runs/run-20261005-h3-b05-model-benchmark-protocol/candidate-admission.json` and a focused `git diff --check`.

**Exit:** spec and JSON contract agree on names, statuses, scope, record references, and aggregation; no actual candidate is admitted.

### Task 2: Define immutable candidate-specific trust-root record and refusal tests

**Dependencies:** T1 contract frozen.
**Write ownership:** trust-record lane owns only `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/source-trust-root.schema.json` and `source-trust-root-record.json`. The verifier/test lane in T4 is the sole owner of `tests/scripts/test_verify_h3_b05_candidate_admission.py` and adds the trust refusal cases after T2/T3 freeze their schemas.
**Authority:** T1 contract plus owner decision; no new network fact.

**Record fields:** decision ID, immutable record ID, owner and decision time, purpose, platform host, repository, exact model identity, exact 40-hex revision, exact closed-manifest/file-list digests and artifact/semantic digests when established, evidence references with SHA-256, acquisition receipt reference/digest, explicit trust assumptions and non-claims, C/A supplemental evidence state, authority booleans, review state, revocation trigger vocabulary, supersedes/superseded-by references.

**Steps:**

- [ ] Create a strict schema with `additionalProperties: false`, exact local purpose enum, lowercase digest patterns, revision pattern, explicit false constants for absent-byte download, protected media, deployment, and redistribution, and no default/implicit permission.
- [ ] Create a candidate-specific record fixture marked `PENDING_CANDIDATE_EVIDENCE`, not owner-approved for 224; put only known historical facts in historical-evidence slots and keep current-byte verification `NOT_OBSERVED`.
- [ ] Define the T4 acceptance cases in the schema notes: valid structure; repository/revision/digest mismatch; broader authority; absent receipt/metadata/byte evidence; and any claim that B+D is a publisher signature. T4 owns and executes these behavior tests.

**Exit:** record schema makes the owner decision candidate/revision/purpose bound and immutable-by-successor; fixture cannot be mistaken for the 224 final trust-root approval.

### Task 3: Define license disposition record and behavior tests

**Dependencies:** T1 contract frozen.
**Write ownership:** license lane owns only `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/license-disposition.schema.json` and `license-disposition-record.json`; it does not edit tests. T4 owns all verifier behavior tests.

**Record fields:** exact candidate/revision and local purpose; evidence entries keyed by component (`model_artifact`, `repository_metadata`, `tokenizer_runtime_assets`, conditional `implementation_code`, `runtime_dependencies`, `training_data`); observed terms/text references and digests; coverage/path map; unresolved evidence; known restrictions; required notices and fulfillment; training-data status; owner scope disposition; owner/time; immutable record ID and supersession link. No global license-name clearance field.

**Steps:**

- [ ] Create strict schema distinguishing `OBSERVED`, `NOT_OBSERVED`, `NOT_APPLICABLE`, and `UNRESOLVED`; model implementation/code evidence as conditional on code actually used.
- [ ] Encode training-data unknown as visible but not independently blocking; encode known prohibitive restriction or explicit governing-policy requirement as blocking.
- [ ] Create the 224 scoped evidence record using only current repository evidence references: historical model-card digest, Big Vision license digest and integrity-reconciliation reference, and known unresolved runtime/acceptable-use/training-data facts. Mark present-byte coverage, current exact applicable terms, runtime dependency inventory, and final owner disposition honestly pending; do not claim a completed candidate disposition.
- [ ] Verify that `Apache-2.0` is recorded only as an observed declaration/retained text classification, never as a global allow/clearance.
- [ ] Run `python3 -m json.tool` on both new JSON artifacts and validate the schema with the repository's pinned Draft 2020-12 validator (use existing dependency only; do not add an unrelated dependency).

**Exit:** one scope-specific record cleanly separates evidence, unknowns, restrictions, notices, components and owner disposition; no external lookup performed.

### Task 4: Implement the independent-gate admission verifier with TDD

**Dependencies:** T1, T2 and T3 contract/record formats agreed.
**Write ownership:** verifier lane exclusively owns `scripts/verify_h3_b05_candidate_admission.py` and the shared `tests/scripts/test_verify_h3_b05_candidate_admission.py`. No other writer touches these paths.
**Authority:** local synthetic candidate admission only; no mutation or model load.

**Interface:** `verify_candidate(candidate_record: dict, trust_root: dict, license_record: dict, processor_result: dict, manifest_result: dict) -> dict`; return stable JSON fields `candidate_id`, each of the four independent gate statuses, `admission_status`, `refusal_codes`, and consumed record digests. CLI: `python3 scripts/verify_h3_b05_candidate_admission.py --candidate PATH --trust-root PATH --license-disposition PATH --processor-result PATH --manifest-result PATH --json`.

**Steps:**

- [ ] Add failing tests first for absent/malformed trust root, candidate identity mismatch, false authority requirements, incomplete source evidence, absent license owner disposition, known prohibition, unfulfilled required notice, and `Apache-2.0`-only pseudo-clearance.
- [ ] Prove license gate behavior for unknown training-data terms with all other required evidence/disposition complete (license gate may pass with explicit residual unknown) and for an applicable known prohibition (license gate fails).
- [ ] Prove independent closure: processor failure leaves processor gate failed while valid trust/license results can pass; manifest-v2 failure leaves manifest gate failed while trust/license can pass; trust failure does not alter license/processor/manifest results; license failure does not alter the other three.
- [ ] Prove aggregation refuses final admission unless all four independently verified gates pass and the same frozen candidate identity is used by every record.
- [ ] Implement only the code required for those tests; reject missing fields, duplicate/unknown gate states, digest or identity substitution, and any extra authority scope. Do not inspect or open model files.
- [ ] Run focused tests: `pytest -q tests/scripts/test_verify_h3_b05_candidate_admission.py`.
- [ ] Run `python3 scripts/verify_h3_b05_candidate_admission.py --help` and a fixture-only invocation; expect the 224 fixture to remain `NOT_ADMITTED` because independent processor, manifest, and candidate-specific owner disposition evidence is pending.

**Exit:** deterministic verifier distinguishes gate outcomes, emits fail-closed aggregate, and accepts no 224 admission from historical evidence alone.

### Task 5: Freeze candidate records, rerun admission aggregation, and reconcile

**Dependencies:** T1–T4 integrated on a single implementation candidate.
**Write ownership:** parent integrator owns only the final implementation run receipt and candidate-freeze/admission-result records in `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/`.
**Authority:** frozen local synthetic candidate-evidence check; this task still makes no 224 admission decision.

**Steps:**

- [ ] Freeze exact implementation commit, policy JSON digest, record schema digests, candidate-record digest, verifier version, and all independent gate input digests in `candidate-freeze.json`.
- [ ] Rerun the verifier from frozen inputs and preserve stdout, stderr, exit code, and JSON output in a machine-readable result record. The expected 224 aggregate remains not admitted wherever its independent processor, manifest-v2, current-byte, or owner-disposition evidence is unresolved.
- [ ] Run `pytest -q tests/scripts/test_verify_h3_b05_candidate_admission.py`, `python3 -m json.tool` on all run JSON, repository workspace verifier, and secret audit as required before any authorized branch checkpoint.
- [ ] Request one feature-level review against the frozen implementation candidate; record findings and disposition in `independent-review.md`. Review does not mutate Atlas/controller state.
- [ ] Write `receipt.json` with base/head SHAs, changed paths, test/verifier results, gate states, open Problems, no-network/model-execution assertions, and `224_final_admission_decision: NOT_MADE`.
- [ ] Re-run the final verifier after review fixes, if any; no unverified patch may enter the candidate.

**Exit:** bounded implementation is reviewable, independently verified, and the 224 admission question remains explicitly open.

## DAG, Parallelization, and Serial Constraints

| Node | Depends on | Parallelizable | Exclusive writes |
|---|---|---|---|
| T1 Policy/contract | — | No | benchmark spec; candidate-admission JSON |
| T2 Trust-root record | T1 | Yes with T3 | trust schema/record |
| T3 License disposition | T1 | Yes with T2 | license schema/record |
| T4 Verifier/TDD | T1, T2, T3 | No | verifier; sole owner of verifier tests |
| T5 Freeze/review/final rerun | T4 | No | freeze/result/receipt/review artifacts |

Serial gates: freeze T1's shared contract before T2/T3; agree both record interfaces before T4; integrate all outputs before candidate freeze; rerun all tests/verifier after freeze; final candidate-admission aggregation occurs only after four independent gate results are available. Do not serially block one gate's evidence work on another gate's substantive closure.

## Explicitly Deferred Inputs and External Evidence

No new external evidence is fetched in this plan. For the 224 case, historical receipt, exact historical hashes, model-card evidence, Big Vision license bytes/digest and integrity reconciliation are already evidenced in retained records. Current platform revision semantics, current publisher/account controls, current bytes, full applicable terms coverage, implementation/runtime dependency license closure, acceptable-use terms, and any current training-data terms remain candidate review inputs where applicable. A signed-release fact is not required under B+D; C evidence is optional; unknown training-data provenance alone is not required for local synthetic scope. Any new external fact must be explicitly listed and gathered only under separately authorized candidate review.

## Verification and Completion Gate

Implementation is not complete until: (1) static policy-to-schema names match; (2) all TDD refusal/independence tests pass; (3) the frozen 224 fixture remains not admitted; (4) workspace verifier and secret audit pass before any branch checkpoint; (5) a feature-level review is recorded; and (6) the final admission verifier is rerun against frozen inputs with exact output retained. None of these conditions makes production or redistribution permissible.
