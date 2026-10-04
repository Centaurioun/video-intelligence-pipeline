# G01 Convergence Matrix v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` or the repository-native Execution Portfolio with `superpowers:dispatching-parallel-agents` for independent H4 work. Use `superpowers:test-driven-development` for behavior changes, `superpowers:systematic-debugging` for unexpected failures, and `superpowers:verification-before-completion` before completion claims. Each task's steps use checkbox syntax.

**Goal:** Implement the approved G01 convergence matrix contract, fail-closed writer/verifier, and G02 generation-bound preflight without implementing or executing G01/G02/G03 product work.

**Architecture:** Keep the matrix as a compact canonical JSON artifact backed by a closed Draft 2020-12 schema and a semantic verifier for Git identity, evidence digests, exact root/pair coverage, and integration-order constraints. G01's writer requires six immutable candidate generations before it can emit an accepted matrix; G02 validates the matrix digest and exact candidate vector before any integration-surface mutation. Use isolated writers for the schema, Python interfaces, G01 artifact surface, and G02 preflight surface.

**Tech Stack:** Python 3; `pytest`; `jsonschema` Draft 2020-12 validation for tests/CLI; Git CLI object inspection; UTF-8 JSON; SHA-256.

**Spec:** `docs/superpowers/specs/2026-10-03-g01-convergence-matrix-v1.md`

## Global Constraints

- Preserve the exact root order `H3-A07`, `H3-B05`, `H3-C05`, `H3-D05`, `H3-E05`, `H3-F03` from the H3-G01 Frozen Core.
- Emit exactly six concrete candidates and exactly 15 unique unordered pair records before accepting a matrix.
- Use only `NO_OVERLAP`, `MECHANICAL_ORDER_ONLY`, `CONTRACT_RECONCILIATION_REQUIRED`, `VERIFY_BLOCKED`, `REPAIR_BLOCKED`, and `PARKED_AUTHORITY` as adjudication dispositions.
- Canonicalization is UTF-8 JSON, recursively sorted object keys, compact separators, and rejection of non-finite values; omit `matrix_digest` when hashing.
- G01 is analysis/artifact production only; G02 alone may mutate H1-G product integration surfaces, bound to the exact G01 matrix and six candidate SHAs; G03 remains `VERIFY_ONLY` with G02 `HARD_BUILD` and six root `HARD_VERIFY` dependencies.
- Do not fabricate candidate records, successful matrices, reviews, pair classifications, or contract compatibility.
- Do not mutate Atlas JSON, Frozen Cores, or product roots; do not integrate product candidates or merge canonical main.
- Preserve immutable Git/evidence identity and source media; do not introduce provider/model, protected/archive, Gate-promotion, production/export, or cloud authority.
- Do not copy large diffs into the matrix; store immutable evidence references and SHA-256 digests.
- Future implementation remains separately authorized work; this plan does not authorize implementation, real G01 execution, or G02/G03 execution.

## Review Focus

- A valid-looking but incomplete root vector or pair list must fail closed; Task 4 and Task 5 pin exact root/candidate equality and all 15 pairs.
- A candidate SHA/tree or evidence reference can be syntactically valid but forged/stale; Task 3 and Task 4 verify Git objects and immutable content digests.
- Canonical JSON and digest can diverge if key/array ordering or self-inclusion changes; Task 2 and Task 5 pin exact bytes and hash semantics.
- Git-clean merges and textual conflicts do not establish semantic compatibility; Task 5 and Task 9 test both false-positive directions.
- G02 can receive a valid matrix for a different root generation; Task 7 and Task 9 require exact digest/SHA/tree matching before mutation.

---

## Repository File Map

The following implementation paths are planned; they do not exist yet on the planning baseline unless noted as existing integration points.

| Path | Responsibility |
|---|---|
| `schemas/orchestration/convergence-matrix.v1.schema.json` | Closed Draft 2020-12 structural contract |
| `requirements/convergence-validation.txt` | Declarative bounded test/CLI dependency range for Draft 2020-12 schema validation (`jsonschema>=4.18,<5`); listing it does not authorize installation or network access |
| `scripts/remaining_work_convergence_canonical.py` | Canonical JSON bytes and matrix SHA-256 |
| `scripts/remaining_work_convergence_git.py` | Candidate commit/tree identity and Git blob resolution |
| `scripts/remaining_work_convergence_evidence.py` | Typed immutable references and digest verification |
| `scripts/remaining_work_convergence.py` | Semantic invariants, pair coverage, adjudication, DAG checks, result/error types |
| `scripts/verify-remaining-work-convergence.py` | Read-only matrix validation CLI |
| `scripts/create-remaining-work-convergence.py` | G01 writer CLI, gated on six exact candidates |
| `scripts/preflight-remaining-work-launch.py` | Existing G02 launch preflight hook; validate matrix before G02 launch/mutation |
| `tests/scripts/test_convergence_matrix_schema.py` | Schema positive/negative fixtures |
| `tests/scripts/test_remaining_work_convergence_canonical.py` | Byte serialization/digest tests |
| `tests/scripts/test_remaining_work_convergence_git.py` | Commit/tree/blob identity tests |
| `tests/scripts/test_remaining_work_convergence.py` | Semantic, pair, adjudication, evidence, and order tests |
| `tests/scripts/test_create_remaining_work_convergence.py` | G01 writer gating and artifact tests |
| `tests/scripts/test_preflight_remaining_work_launch.py` | Existing G02 mismatch-refusal regressions |
| `.orchestration/remaining-work/convergence/H3-G01/convergence-matrix.json` | Runtime G01 output only when all six candidates and evidence exist |

The artifact path is within the frozen G01 `write_domain` (`.orchestration/remaining-work/convergence/`) and follows the existing convergence subtree. The schema follows the repository's kebab-case `*.schema.json` convention. Do not edit `.orchestration/remaining-work/atlas/atlas.json`, Atlas schemas/data, Frozen Cores, or product roots.

## Interfaces Frozen by This Plan

- `canonical_json_bytes(value: Mapping[str, object]) -> bytes`
- `compute_matrix_digest(document: Mapping[str, object]) -> str`
- `resolve_candidate_identity(repo_root: Path, candidate: Mapping[str, object]) -> CandidateIdentity`
- `verify_evidence_ref(repo_root: Path, evidence_ref: Mapping[str, object]) -> None`
- `verify_matrix_identity_and_evidence(document: Mapping[str, object], raw_bytes: bytes, repo_root: Path) -> None` — Task 4's root/candidate/evidence/digest/canonical-byte validator.
- `verify_complete_matrix(document: Mapping[str, object], raw_bytes: bytes, repo_root: Path) -> None` — Task 5's public semantic verifier; calls Task 4 and validates all pair/adjudication/order invariants, raising `ConvergenceMatrixError` on failure.
- `build_matrix_document(candidate_records: Sequence[Mapping[str, object]], pair_records: Sequence[Mapping[str, object]], adjudications: Sequence[Mapping[str, object]], constraints: Sequence[Mapping[str, object]], frozen_core_ref: Mapping[str, object], repo_root: Path) -> dict` — accepts concrete evidence only; refuses any root gap or identity mismatch.
- `validate_g02_candidate_binding(matrix_path: Path, requested_candidates: Mapping[str, Mapping[str, str]], repo_root: Path) -> ValidatedMatrix` — verifies matrix and requires exact task-to-commit/tree equality before returning; it does not perform integration.

`allowed_mechanical_action` is either `NONE` or a closed record containing `action_id`, a narrow operation description, exact repository-relative paths, immutable input references, expected output digests, and supporting evidence. It is a bounded instruction, not arbitrary executable code. G02 must stop on an operation it does not explicitly implement or whose preconditions/result digests differ.

`CandidateIdentity` contains `task_id`, `candidate_sha`, and `tree_sha`. `ValidatedMatrix` contains the verified `matrix_digest`, exact ordered candidate vector, validated precedence constraints, and per-pair allowed mechanical actions. Callers must not reconstruct or widen those values after validation.

---

## Dependency DAG and Safe Parallelism

| Group | Tasks | Parallelism |
|---|---|---|
| A — contract/test scaffolding | 1 schema; 2 canonicalization | Independent writers and tests; freeze field names with Task 1 before consumers merge |
| B — evidence interfaces | 3 Git/evidence helpers | Starts after interface review; separate files from A |
| C — semantic core | 4 root/candidate/evidence; 5 pairs/adjudication/order | Task 5 depends on Task 4's stable exception/root interfaces; each owns separate module and test files |
| D — consumers | 6 G01 writer; 7 G02 preflight | Separate CLI/test files; may proceed in parallel after Task 4/5 APIs are frozen |
| E — orchestration and adversarial coverage | 8 integration wiring; 9 negative/regression suite | Task 8 waits for Task 6/7; Task 9 can begin with fixtures after APIs freeze, then complete against all consumers |
| F — final verification | 10 | Serial after all accepted task commits; one final integrator owns the required aggregate checks |

Only one writer owns each shared file. If a task discovers a required shared API/schema change, stop that path, record the exact delta, update the plan/API contract through an authorized decision, and rebase dependent work. Do not create duplicate work to fill agent capacity.

## Task 1: Define and test the closed matrix schema

**Files:**
- Create: `schemas/orchestration/convergence-matrix.v1.schema.json`
- Create: `requirements/convergence-validation.txt`
- Create: `tests/scripts/test_convergence_matrix_schema.py`

**Interfaces:** Consumes the field/enumeration contract in the spec. Produces the structural contract used by Tasks 4–9. Exclusive writer: schema lane owns the schema; its test lane owns only its test file.

- [ ] **Step 1: Write failing schema tests.** Add a schema loader using the repository's existing JSON Schema library. Assert a complete synthetic-valid shape is accepted; unknown top-level and nested fields, wrong constants/types, malformed digest, invalid disposition, duplicate-required omissions, wrong array shapes, and non-hex Git/SHA-256 fields are rejected. Keep semantic conditions (root set, pair completeness, Git existence) for later tasks.
- [ ] **Step 2: Check whether the schema test dependency is already available.** Reuse an already-present compatible `jsonschema` installation and environment. Confirm that its version satisfies `jsonschema>=4.18,<5`, then record the exact version and environment used before continuing. Do not provision dependencies automatically. If no compatible installation is already present, stop this implementation lane with `BLOCKED_DEPENDENCY_NOT_AUTHORIZED`, report the exact missing prerequisite, and require separate explicit owner authorization before any `pip`/public-registry installation or network egress. The declarative entry in `requirements/convergence-validation.txt` does not authorize installation. Do not modify `requirements/gate0.lock`.
- [ ] **Step 3: Run the RED tests.** Run `pytest -q tests/scripts/test_convergence_matrix_schema.py`; expected initial failure is missing schema file or schema validation failure for the valid fixture.
- [ ] **Step 4: Write the schema.** Use `$schema: https://json-schema.org/draft/2020-12/schema`, an exact `$id`, `additionalProperties: false` on every object, `$defs` for evidence refs, candidate, contract fingerprint, pair, adjudication, mechanical action, and order constraint; constrain `root_task_ids` to the six Frozen Core IDs/order, candidates to exactly six items, pairs to exactly 15 items, digests to lowercase 64-hex, and Git object IDs to full 40- or 64-hex values. Encode only the six approved dispositions.
- [ ] **Step 5: Run the focused tests.** Run `pytest -q tests/scripts/test_convergence_matrix_schema.py`; expected result is all structural fixtures pass.
- [ ] **Step 6: Commit the schema contract.** Commit only the requirements file, schema, and schema tests as `feat: define convergence matrix schema`.

**Handoff:** schema `$defs` and exact property names are frozen for downstream tasks; include commit SHA, changed paths, and test command/result.

## Task 2: Implement canonical serialization and digest helpers

**Files:**
- Create: `scripts/remaining_work_convergence_canonical.py`
- Create: `tests/scripts/test_remaining_work_convergence_canonical.py`

**Interfaces:** Implements `canonical_json_bytes` and `compute_matrix_digest` exactly as frozen above. Exclusive writer owns both files.

- [ ] **Step 1: Write RED tests.** Cover recursive key ordering, compact separators, UTF-8 output, stable bytes for nested objects, rejection of NaN and positive/negative infinity, omission of only the top-level `matrix_digest` for hashing, lowercase SHA-256 output, digest change when any non-digest field changes, and failure when hashing includes its own field by using the public helper's documented behavior.
- [ ] **Step 2: Run RED.** Run `pytest -q tests/scripts/test_remaining_work_convergence_canonical.py`; expected failure is absent helper/import.
- [ ] **Step 3: Implement.** Use `json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")`. For the digest, copy the mapping, remove only `matrix_digest`, canonicalize, and hash those bytes with SHA-256. Never mutate caller data.
- [ ] **Step 4: Run GREEN.** Run the same focused test command; verify exact byte literals and digest vectors.
- [ ] **Step 5: Commit.** Commit only helper and tests as `feat: add canonical convergence matrix digest`.

**Handoff:** publish the function signatures, byte examples, and commit SHA for Tasks 4–9.

## Task 3: Bind candidates and evidence to immutable Git objects

**Files:**
- Create: `scripts/remaining_work_convergence_git.py`
- Create: `scripts/remaining_work_convergence_evidence.py`
- Create: `tests/scripts/test_remaining_work_convergence_git.py`

**Interfaces:** Implements `resolve_candidate_identity` and `verify_evidence_ref`; uses only Git CLI and Python stdlib. Exclusive writer owns the helper modules/test file. This task must not depend on worktree branch names.

- [ ] **Step 1: Write RED Git fixtures/tests.** Create a temporary Git repository with a committed candidate, then assert exact commit and tree IDs resolve; reject nonexistent objects, a blob/tag supplied as commit, wrong tree SHA, branch-only identity, and a candidate whose commit was amended after the claimed identity. Exercise full 40-hex IDs and the repository's supported 64-hex object format when the installed Git supports it.
- [ ] **Step 2: Write RED evidence tests.** Create committed evidence blobs; accept a matching typed Git blob reference and SHA-256; reject absent path, missing blob, wrong source revision, stale SHA-256, mutable path without object identity, and an unsupported locator type.
- [ ] **Step 3: Run RED.** Run `pytest -q tests/scripts/test_remaining_work_convergence_git.py`; expected failure is missing helpers.
- [ ] **Step 4: Implement.** Resolve commit and tree with `git cat-file -e <sha>^{commit}` and `git rev-parse <sha>^{tree}`; compare exact supplied IDs. For evidence, resolve the typed immutable object/ref, read exact bytes, recompute SHA-256, and compare; prohibit fallback to a current path revision when the bound object cannot be read.
- [ ] **Step 5: Run GREEN and commit.** Run the focused test command and commit only these helper/test files as `feat: bind convergence evidence to git objects`.

**Handoff:** document supported typed locator forms and exact failure behavior; provide commit SHA and test result.

## Task 4: Add root-set, candidate, and evidence semantic validation

**Files:**
- Create: `scripts/remaining_work_convergence.py`
- Create: `tests/scripts/test_remaining_work_convergence.py`
- Consumes: schema, canonical helper, and Git/evidence helper interfaces from Tasks 1–3.

**Interfaces:** Implements `verify_matrix_identity_and_evidence(document, raw_bytes, repo_root)` and stable `ConvergenceMatrixError`. This task owns root/candidate/evidence/digest/canonical-byte checks. Task 5 consumes this exception and the Git/evidence interface and exposes the full semantic verifier after pair/order checks are added.

- [ ] **Step 1: Write RED candidate/root tests.** Cover missing root, duplicate root, wrong root order, candidate/root-set inequality, candidate task mismatch, missing tree SHA, malformed candidate SHA, branch-only candidate, forged candidate commit/tree, candidate-generation mismatch with receipt, stale base/compared-head mismatch, and a feature review bound to another candidate generation.
- [ ] **Step 2: Write RED evidence/digest tests.** Cover missing/stale evidence digest, mutable-only evidence, changed candidate after matrix creation, changed review, changed Problem/delta, changed contract fingerprint, bad frozen-core reference/digest, missing candidate never accepted as concrete evidence, and matrix digest mismatch/self-inclusion.
- [ ] **Step 3: Run RED.** Run `pytest -q tests/scripts/test_remaining_work_convergence.py`; expected initial failure is missing verifier API or specific validation errors.
- [ ] **Step 4: Implement root/candidate/evidence checks.** Load schema validation before semantics. Compare `root_task_ids` byte-for-byte/order-for-order to the six-ID constant copied from the Frozen Core. Require exactly one matching candidate at each position. Resolve commit/tree and every evidence reference against immutable objects. Cross-check each review/receipt/Problem/delta/contract fingerprint against its bound generation. Require complete evidence and reject branch-only or missing candidates.
- [ ] **Step 5: Verify digest and raw bytes.** Recompute digest using Task 2; compare `matrix_digest`; require the incoming raw bytes equal canonical serialization of the document including its digest. This enforces canonical ordering/compact representation and rejects extra whitespace, key order drift, and trailing newline.
- [ ] **Step 6: Run GREEN and commit.** Run the focused test file and commit only the semantic core/tests as `feat: verify convergence matrix root evidence`.

**Handoff:** publish verifier API/error contract and pass the validated document shape to Task 5. Do not add writer behavior in this task.

## Task 5: Validate pair completeness, adjudications, and integration-order DAG

**Files:**
- Create: `scripts/remaining_work_convergence_pairs.py`
- Create: `tests/scripts/test_remaining_work_convergence_pairs.py`

**Interfaces:** `validate_pairwise_and_adjudications(document) -> None`, `validate_integration_order(document) -> None`, and `verify_complete_matrix(document, raw_bytes, repo_root) -> None`, raising Task 4's `ConvergenceMatrixError`; pair validator may use only schema/core helper interfaces. One writer owns the pair module/test file.

- [ ] **Step 1: Write RED pair tests.** Cover missing pair, duplicate pair, reversed pair endpoints, wrong canonical pair ordering, all 15 pairs in nonlexical order, extra non-root pair, duplicated task IDs, and pair fields reporting `NOT_OBSERVED` without a reason/evidence reference.
- [ ] **Step 2: Write RED adjudication tests.** Cover unsupported disposition, absent adjudication, duplicate adjudication ID, pair pointing to unknown adjudication, adjudication referencing unknown root, scope not matching its pair, missing owner/action/evidence, duplicate Problem/delta IDs, and a purported `NO_OVERLAP` contradicted by recorded overlap evidence.
- [ ] **Step 3: Write RED precedence tests.** Cover unknown endpoint, self-edge, duplicate constraint, unsorted constraints, missing evidence, cycle, and valid partial order with unrelated roots.
- [ ] **Step 4: Run RED.** Run `pytest -q tests/scripts/test_remaining_work_convergence_pairs.py`; expected failure is missing pair validators.
- [ ] **Step 5: Implement.** Construct the 15 lexicographic combinations from the exact six roots; require exact equality and order with supplied rows. Require normalized pair endpoints, exactly one pair-scoped adjudication per row, only approved disposition values, stable set ordering, evidence resolution, and acyclic integration constraints. Do not infer a semantic conflict from Git text conflict status or infer compatibility from a clean merge.
- [ ] **Step 6: Run GREEN.** Run `pytest -q tests/scripts/test_remaining_work_convergence_pairs.py`; expected result is all pair/order invariants pass against Task 4's stable error interface.
- [ ] **Step 7: Commit.** Commit only the pair validator and test file as `feat: validate convergence pairs and order`.

**Handoff:** record pair enumeration/order algorithm, API names, commit SHA, and test result for G01/G02 workers.

## Task 6: Implement the G01 matrix writer and read-only verifier CLI

**Files:**
- Create: `scripts/verify-remaining-work-convergence.py`
- Create: `scripts/create-remaining-work-convergence.py`
- Create: `tests/scripts/test_create_remaining_work_convergence.py`
- Create: `tests/scripts/test_verify_remaining_work_convergence_cli.py`
- Runtime output only after all preconditions: `.orchestration/remaining-work/convergence/H3-G01/convergence-matrix.json`

**Interfaces:** Writer uses `build_matrix_document(...)`, invoking the schema and semantic validators before writing. Verifier CLI accepts `--matrix PATH --repo-root PATH` and exits nonzero with a stable invariant code/message on failure; successful output reports only matrix digest and six ordered commit/tree identities.

- [ ] **Step 1: Write RED writer tests.** Cover one missing root, duplicate root, branch name without immutable candidate, no accepted output path created on failure, and no output overwrite when an existing artifact has another digest unless an explicit new attempt path is used. Include all six candidates with temporary committed Git fixtures and evidence.
- [ ] **Step 2: Write RED CLI tests.** Cover a valid artifact, malformed JSON, schema failure, semantic failure, invalid digest, and canonical-byte mismatch. Assert CLI does not rewrite/fix an input artifact.
- [ ] **Step 3: Run RED.** Run `pytest -q tests/scripts/test_create_remaining_work_convergence.py tests/scripts/test_verify_remaining_work_convergence_cli.py`.
- [ ] **Step 4: Implement fail-closed writer.** Build the top-level fields from exact committed evidence, enforce six candidates before creating directories/output, derive every pair record from collected evidence (never from absent future candidates), require an explicit scoped adjudication and evidence for every pair, compute digest, canonicalize, call `verify_complete_matrix` over the exact output bytes, then atomically create the output with exclusive-create semantics. A blocked precondition produces a failure receipt/exit status, never a successful partial matrix.
- [ ] **Step 5: Implement read-only verifier CLI.** Read raw bytes once, parse, validate schema and semantics, and print stable machine-readable success fields. Do not mutate input or repository state.
- [ ] **Step 6: Run GREEN and commit.** Run both focused test files. Commit scripts/tests only as `feat: add gated G01 convergence matrix writer`.

**Handoff:** include exact CLI examples, exit behavior, commit SHA, and test result. No real root candidate collection or matrix generation is part of this task.

## Task 7: Add G02 exact-matrix consumer validation

**Files:**
- Create: `scripts/remaining_work_convergence_consumer.py`
- Create: `tests/scripts/test_remaining_work_convergence_consumer.py`
- Exports: `validate_g02_candidate_binding(matrix_path, requested_candidates, repo_root) -> ValidatedMatrix`.

**Ownership:** one G02-preflight writer owns the new consumer and test files. This task may edit only its assigned files; it must not touch product source or Atlas data.

- [ ] **Step 1: Write RED tests.** Cover a different matrix digest, one different root commit SHA, one different tree SHA, reordered root vector, newer candidate generation with same task ID, changed candidate object, unlicensed action, and missing matrix; all must refuse before an integration callback/mutation hook is invoked. Cover a valid exact six-root request that returns the immutable validated binding.
- [ ] **Step 2: Run RED.** Run `pytest -q tests/scripts/test_remaining_work_convergence_consumer.py`; expected failure is absent consumer function.
- [ ] **Step 3: Implement binding check.** Run `verify_complete_matrix`; require the caller's expected matrix digest and six task-to-commit/tree identities to equal the verified artifact exactly and in root order. Expose only the matrix's allowed actions and order constraints in `ValidatedMatrix`. Reject stale or changed inputs. This helper must not merge, cherry-pick, resolve conflicts, or edit product paths.
- [ ] **Step 4: Run GREEN.** Run the focused tests and verify the mutation-hook spy remains uncalled for every negative case.
- [ ] **Step 5: Commit.** Commit only the consumer/test files as `feat: bind G02 preflight to convergence digest`.

**Handoff:** exact preflight signature, refusal codes, and commit SHA for Task 8.

## Task 8: Wire current launch preflight and preserve orchestration boundaries

**Files:**
- Modify: `scripts/preflight-remaining-work-launch.py`
- Modify: `tests/scripts/test_preflight_remaining_work_launch.py`
- Modify: `.orchestration/remaining-work/CONTROLLER_START_HERE.md` only for a short pointer to the verifier/preflight commands, after the commands are stable

**Interfaces:** Existing generic launch behavior stays unchanged for other task IDs. For `H3-G02`, the launch/pre-mutation preflight requires a matrix path, expected matrix digest, and exact six candidate commit/tree identities, then calls Task 7. Do not update or regenerate `atlas.json`, Atlas schema, Frozen Core, or task IDs.

- [ ] **Step 1: Add RED G02 preflight cases to existing tests.** Build isolated fixtures for valid G02 binding and each of digest/SHA/tree/order/generation mismatch. Assert status is `FAIL`, recommended state is blocked/stale as defined by existing preflight vocabulary, and no writer/integration hook ran. Assert non-G02 fixtures keep their prior outcomes.
- [ ] **Step 2: Run RED.** Run `pytest -q tests/scripts/test_preflight_remaining_work_launch.py`; expected failure is G02 accepted without the matrix or mismatch guard absent.
- [ ] **Step 3: Implement a narrow task-specific hook.** Add the G02 matrix arguments and call Task 7 only after current task/core identity is confirmed and before any integration callback can run. Return a fail-closed preflight result using existing launch-state vocabulary; do not create a new convergence status taxonomy.
- [ ] **Step 4: Document only the command pointer.** Add verifier/preflight invocation and state that G01 requires six actual candidate generations; do not edit Atlas content or imply current candidates exist.
- [ ] **Step 5: Run GREEN and commit.** Run the existing preflight test file and the consumer test file; commit only script, tests, and the short controller pointer as `feat: require matrix at G02 preflight`.

**Handoff:** identify changed launch behavior, demonstrate non-G02 regression coverage, and provide commit SHA/test results.

## Task 9: Complete adversarial and historical/current orchestration regressions

**Files:**
- Modify: `tests/scripts/test_remaining_work_convergence.py`
- Modify: `tests/scripts/test_remaining_work_convergence_pairs.py`
- Modify: `tests/scripts/test_create_remaining_work_convergence.py`
- Modify: `tests/scripts/test_remaining_work_convergence_consumer.py`
- Modify: `tests/scripts/test_verify_remaining_work_atlas.py` only if the Atlas command invocation is part of the accepted aggregate check; do not alter Atlas semantics/data

**Ownership:** one adversarial test writer owns these test files for this task. The tests must use temporary synthetic Git repositories/evidence only.

- [ ] **Step 1: Add cross-boundary negative cases.** Test every requested adversarial vector not already explicit in Tasks 1–8: only branch name supplied; stale evidence digest; candidate changed after matrix creation; changed review/Problem/delta/contract fingerprint/order; matrix digest changed or self-included; noncanonical key/array/whitespace serialization; G02 receives another root generation; clean Git merge with recorded semantic conflict omitted; textual Git conflict without an automatic architecture-conflict classification.
- [ ] **Step 2: Run RED against the faulty fixture variants.** Run the focused new test names individually and confirm each fails on the relevant weakened behavior before applying any implementation repair. Preserve exact error output in the task receipt; environmental failures do not count as behavioral RED.
- [ ] **Step 3: Run all convergence tests.** Run `pytest -q tests/scripts/test_convergence_matrix_schema.py tests/scripts/test_remaining_work_convergence_canonical.py tests/scripts/test_remaining_work_convergence_git.py tests/scripts/test_remaining_work_convergence.py tests/scripts/test_remaining_work_convergence_pairs.py tests/scripts/test_create_remaining_work_convergence.py tests/scripts/test_verify_remaining_work_convergence_cli.py tests/scripts/test_remaining_work_convergence_consumer.py tests/scripts/test_preflight_remaining_work_launch.py`.
- [ ] **Step 4: Run current Atlas regression.** Run `pytest -q tests/scripts/test_verify_remaining_work_atlas.py`; ensure no Atlas data/schema/core mutation was needed to pass.
- [ ] **Step 5: Commit adversarial coverage.** Commit only tests as `test: harden convergence matrix boundaries`.

**Handoff:** list the tested adversarial vectors, focused commands, outcomes, and commit SHA.

## Task 10: Final integration verification and implementation handoff

**Files:**
- Read-only verification over the accepted implementation branch; no product/Atlas scope expansion.
- Optional compact task receipt in the authorized run ledger only if the future implementation Goal assigns that path.

**Owner:** a single final integrator; no parallel writers. Independent code review is a distinct requested check after the implementation candidate is concrete and does not authorize integration.

- [ ] **Step 1: Verify schema and semantic suite.** Run the complete command from Task 9 and retain each exit code.
- [ ] **Step 2: Verify Python syntax.** Run `python -m compileall -q scripts/remaining_work_convergence_canonical.py scripts/remaining_work_convergence_git.py scripts/remaining_work_convergence_evidence.py scripts/remaining_work_convergence.py scripts/remaining_work_convergence_pairs.py scripts/remaining_work_convergence_consumer.py scripts/verify-remaining-work-convergence.py scripts/create-remaining-work-convergence.py scripts/preflight-remaining-work-launch.py`.
- [ ] **Step 3: Verify Atlas invariants.** From the repository root run `python3 scripts/verify-remaining-work-atlas.py --require-prompt-metadata`; this uses the verifier's documented default `.orchestration/remaining-work/atlas/atlas.json` and prompt metadata paths. Require `ATLAS-VERIFY status=PASS`. If those committed current Atlas inputs are absent in the implementation candidate, record the check as blocked and do not copy, synthesize, or mutate Atlas data to make it pass.
- [ ] **Step 4: Run diff and secret checks.** Run `git diff --check` and `bash scripts/verify-workspace.sh`; the workspace verifier includes the tracked high-confidence secret scan. Record the full exit/result and any independent baseline failure; require the secret-scan result itself to be clean.
- [ ] **Step 5: Run current orchestration regressions.** Run `pytest -q tests/scripts/test_preflight_remaining_work_launch.py tests/scripts/test_render_remaining_work_launch_pack.py tests/scripts/test_verify_remaining_work_atlas.py`.
- [ ] **Step 6: Check path/authority boundaries.** Confirm changed paths are limited to schema/scripts/tests/controller pointer; no product roots, `atlas.json`, Frozen Cores, real matrix artifact, generated candidate, credential, cache, or media file appears in the diff.
- [ ] **Step 7: Request independent code review.** Review the concrete candidate for design fidelity, exact Frozen Core compatibility, deterministic artifact semantics, fail-closed behavior, G01/G02/G03 authority separation, and execution-plan completeness. Record findings and disposition; do not turn review into canonical-main authorization.
- [ ] **Step 8: Prepare durable handoff.** Record candidate/base/head/tree, changed paths, schema/API versions, all command outputs/exit codes, review disposition, open Problems, and the fact that no G01 matrix was generated until six exact roots existed.

**Completion condition:** implementation candidate passes these checks and is durably handed off on its authorized execution branch. This is not G01 execution, G02 integration, G03 final verification, Gate promotion, or canonical-main integration.

---

## Required Negative Test Matrix

| Failure input | Expected refusal point |
|---|---|
| Missing or duplicate root; wrong root order | Semantic root-set validator |
| Candidate task mismatch; missing tree SHA; branch-only input | Schema/semantic candidate validator |
| Forged candidate SHA/tree or candidate changed after artifact | Git identity/evidence validator |
| Missing pair; duplicate pair; reversed/noncanonical pair | Pair completeness validator |
| Unsupported disposition; unknown-root adjudication | Adjudication validator |
| Missing/stale evidence digest; changed review/Problem/delta/contract fingerprint | Immutable evidence validator |
| Changed integration order, dangling endpoint, cycle | Order validator |
| Changed matrix digest; digest includes itself | Canonical digest validator |
| Noncanonical key/array/whitespace serialization | Raw-byte canonicality validator |
| G02 matrix or root-generation mismatch | G02 preflight before integration mutation |
| Clean Git merge while semantic conflict evidence is missing | Pair/evidence validator blocks unsupported inference |
| Textual Git conflict treated as architecture conflict automatically | Tests require no automatic semantic classification from Git conflict alone |

## Commit Boundaries and Ownership

Commit boundaries are the task commits above. The schema and schema tests have one writer. Canonicalization, Git identity, evidence binding, pair validation, G01 writer, and G02 consumer each have distinct source/test ownership. The only shared-file modifications are serial: Task 5's verifier wiring after Task 4; Task 8's existing launch preflight after Task 7; Task 10 is read-only. Each task handoff names exact base/head SHAs, changed paths, exported API, focused command/result, open Problem IDs, and durable state path. No child may edit another task's owned files or Atlas/Frozen Core artifacts.

## Explicit Non-Goals

- No real G01 root candidate matrix now.
- No G02 product integration and no G03 final verification.
- No Gate promotion, protected/archive execution, provider/model execution, production/export, cloud activity, or canonical-main product merge.
- No Atlas mutation, product-root merge, Frozen Core rewrite, or historical-evidence rewrite.
- No fabricated candidates, reviews, pair findings, compatibility claims, or placeholders accepted as evidence.
