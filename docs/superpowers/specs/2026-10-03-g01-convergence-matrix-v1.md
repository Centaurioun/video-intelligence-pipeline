# G01 Convergence Matrix v1 — Approved Design Specification

**Status:** OWNER-APPROVED DESIGN; implementation plan authorized; implementation is not authorized by this document.
**Date:** 2026-10-03
**Repository:** `Centaurioun/video-intelligence-pipeline`
**Design baseline:** `origin/main` at `0f5b2c22965870578a4f57bd5fdcf84569c07a89`
**Frozen orchestration inputs:** refs and blob IDs listed below. These source files are not present in the `origin/main` planning baseline; they were read from the freshly fetched named origin branches and are treated as exact external-to-this-branch contracts, not copied or changed here.
**Artifact:** `.orchestration/remaining-work/convergence/H3-G01/convergence-matrix.json`
**Schema:** `schemas/orchestration/convergence-matrix.v1.schema.json`

| Input | Fetched ref SHA | Exact blob SHA |
|---|---|---|
| H3-G01 Frozen Core `core.md` | `9dd524886ec482a02bba6b98a92aec72f6ee0f27` | `c58b115bf876077462178c970cdfdd1bd496f7ec` |
| H3-G01 Frozen Core `core.json` | `9dd524886ec482a02bba6b98a92aec72f6ee0f27` | `425dfaba84f6e20916c698ebc0d7ff2254602924` |
| H3-G02 Frozen Core `core.md` | `9dd524886ec482a02bba6b98a92aec72f6ee0f27` | `78963c9da70e69904d36f819761b7affc492cea0` |
| H3-G02 Frozen Core `core.json` | `9dd524886ec482a02bba6b98a92aec72f6ee0f27` | `62460d59e208da80ccb9fc3376071b7b95d9f6a7` |
| H3-G03 Frozen Core `core.md` | `9dd524886ec482a02bba6b98a92aec72f6ee0f27` | `16a781e0a23adf7817d92306742630e560dfdd62` |
| H3-G03 Frozen Core `core.json` | `9dd524886ec482a02bba6b98a92aec72f6ee0f27` | `b18704005e14a0826e086325ec17caa14e901960` |
| Remaining Work Atlas | `35585a13f1f51ac106ec67902ef6df067423c73f` | `f34223161702dfa9fcf3481c2e92cc2138235444` |
| Resource-policy v5 | `2da4fa9d1fa7a49241345764ee54cbbc2f56ebaa` | `4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9` |
| Canonical contracts | `2da4fa9d1fa7a49241345764ee54cbbc2f56ebaa` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |

## 1. Purpose and consumers

G01 produces one deterministic JSON convergence matrix from the six exact, completed root candidates and their immutable evidence. The matrix is the sole machine-readable authorization envelope G02 consumes to bind candidate generations, classify all root-pair interactions, and constrain integration order and mechanical actions. It is an analysis/control-plane artifact. It does not merge candidates, change product code, or claim verification or readiness.

The matrix does not exist as an accepted G01 output until every root has one concrete, evidence-backed candidate. An absent candidate is a precondition failure; no synthetic, placeholder, branch-name-only, or inferred record may make the matrix pass.

## 2. Frozen root set and authority compatibility

The frozen order is taken from the H3-G01 Frozen Core dependency array and is part of the matrix contract:

1. `H3-A07`
2. `H3-B05`
3. `H3-C05`
4. `H3-D05`
5. `H3-E05`
6. `H3-F03`

G01 has `HARD_BUILD_DEPENDENCY` on each of these six roots. G02 has a `HARD_BUILD_DEPENDENCY` on G01. G03 has a `HARD_BUILD_DEPENDENCY` on G02 and `HARD_VERIFY_DEPENDENCY` on all six roots. A feature review may remain explicitly pending in a G01 matrix when the core permits analysis of BUILD overlap; it cannot satisfy G03 verification.

Authority boundaries remain those in the Frozen Cores and this approved task: G01 analyzes and writes the matrix only; G02 alone among H1-G tasks may mutate product integration surfaces and may integrate only the exact matrix-authorized candidate generations and mechanical actions; G03 is `VERIFY_ONLY`. A new semantic/shared-contract issue stops G02 and routes a bounded Problem to its owning root. None of these tasks authorizes canonical-main product integration, Gate promotion, protected/archive execution, provider/model execution, or production/export activity. Narrower task authority governs over general policy wording.

## 3. Artifact envelope

The top-level object has exactly these fields (`additionalProperties: false`):

| Field | Type / rule |
|---|---|
| `schema_version` | Constant `convergence-matrix.v1` |
| `artifact_kind` | Constant `G01_CONVERGENCE_MATRIX` |
| `frozen_core` | Immutable core reference plus SHA-256 digest |
| `root_task_ids` | The exact six IDs in Frozen Core order |
| `candidates` | Exactly one candidate per root, in `root_task_ids` order |
| `pairwise` | Exactly 15 unordered pair records, in canonical pair order |
| `adjudications` | Non-empty set of scoped, evidence-backed decisions using the approved vocabulary |
| `integration_order` | Explicit precedence constraints with immutable evidence references |
| `matrix_digest` | Lowercase SHA-256 hex digest of the canonical document with this field omitted |

The matrix contains summaries, identities, fingerprints, and immutable references only. Do not embed diffs, full reviews, full Problem records, or other large source artifacts.

## 4. Candidate record

Each closed candidate object has exactly:

| Field | Meaning and validation |
|---|---|
| `task_id` | Exact root task ID; must equal its position in `root_task_ids` |
| `candidate_sha` | Full Git commit object ID; object must exist and resolve to the recorded commit |
| `tree_sha` | Full Git tree object ID; must equal `git rev-parse <candidate_sha>^{tree}` |
| `candidate_generation` | Non-empty generation identifier from the terminal receipt/Atlas handoff; never inferred from a branch name |
| `base_sha` | Full base commit ID bound by the candidate receipt |
| `feature_review` | Closed object with status, immutable reference, and SHA-256 digest; use the recorded explicit pending/not-observed value where review evidence is absent, not an inferred approval |
| `changed_paths` | Set-like normalized repository-relative paths, sorted lexically and unique |
| `consumed_contracts` | Set-like contract IDs and exact fingerprints, sorted by stable contract ID |
| `produced_contracts` | Set-like contract IDs and exact fingerprints, sorted by stable contract ID; empty only when evidence says none |
| `stale_base` | Explicit status plus compared integration-head SHA and supporting evidence; never omitted or guessed |
| `compared_integration_head_sha` | Full Git commit ID against which freshness was evaluated |
| `problems` | Set-like Problem IDs and immutable references/digests, sorted by stable Problem ID; empty only when the receipt supports none |
| `deltas` | Set-like contract-delta IDs and immutable references/digests, sorted by stable delta ID; empty only when evidence supports none |
| `evidence_refs` | Non-empty set of immutable source references with SHA-256 digests, including the terminal receipt/handoff and evidence needed to establish the fields above |
| `owner` | Exact owner identity from the root handoff |
| `allowed_mechanical_action` | Either the closed value `NONE` or one bounded action object defined below; no implicit permission |

Branch names may appear inside a reference as discovery metadata, but never substitute for `task_id`, candidate SHA, tree SHA, or generation identity. A review reference must bind the exact candidate generation it reviewed. A status such as `NOT_OBSERVED` is an availability state, not a disposition or evidence class.

## 5. Pairwise record and adjudication

For each unordered pair, normalize the two root IDs so `task_id_a < task_id_b` lexicographically. The closed pair object records:

- `task_id_a`, `task_id_b`;
- `path_overlap` with the exact overlapping paths or an evidence-backed empty set;
- `shared_contract_overlap` with contract IDs/fingerprints or an evidence-backed empty set;
- `git_ancestry_relation` for the two candidate commits;
- `dependency_generation_relationship` derived from Atlas dependencies, candidate bases, and generation evidence;
- `git_conflict_status` from an actual merge-base/tree comparison or explicit `NOT_OBSERVED` with reason;
- `semantic_contract_conflict_status` from recorded contract comparison/evidence or explicit `NOT_OBSERVED` with reason;
- `supporting_evidence_refs`, each immutable and digest-bound;
- `adjudication_id`, resolving to exactly one adjudication scoped to this pair.

Every pair receives exactly one scoped adjudication. Its closed object contains `adjudication_id`, sorted unique `subject_task_ids` equal to the pair, `disposition`, `owner_id`, `allowed_mechanical_action`, sorted unique `problem_ids`, sorted unique `delta_ids`, and non-empty immutable `evidence_refs`. The only valid dispositions are:

- `NO_OVERLAP`
- `MECHANICAL_ORDER_ONLY`
- `CONTRACT_RECONCILIATION_REQUIRED`
- `VERIFY_BLOCKED`
- `REPAIR_BLOCKED`
- `PARKED_AUTHORITY`

No new convergence-status or disposition vocabulary is permitted. A clean textual/Git merge does not prove semantic compatibility. Conversely, a textual conflict alone is not an architecture/contract conflict. Unresolved ambiguity is represented by a supported blocked disposition and explicit evidence/Problem ownership, never a guessed resolution.

A mechanical action is either `NONE` or a closed object containing `action_id`, a narrowly scoped `operation` description, sorted unique repository-relative `paths`, exact immutable `input_refs`, exact expected `output_digests`, and supporting evidence. This is a recorded instruction, not arbitrary executable code. G02 may execute only an operation it explicitly implements and whose preconditions, paths, and resulting digests match the record; an unknown operation or mismatch stops integration. The design deliberately does not preselect a list of future merge operations without candidate evidence.

## 6. Integration-order constraints

`integration_order` contains a closed `constraints` array. Each constraint has a stable ID, `before_task_id`, `after_task_id`, a reason, the related pair/adjudication IDs, and non-empty immutable evidence references with digests. Endpoints must belong to the six roots; self-edges, duplicate constraints, and cycles fail validation. Constraints express precedence only and cannot grant product-editing authority. G02 must honor this partial order and the exact candidates/actions in the matrix; absent a constraint, use the deterministic candidate order from the matrix when a total order is required.

## 7. Immutable evidence and source rules

Every evidence reference identifies an immutable source using a typed locator (Git blob/object or repository artifact bound to an exact committed blob), source identity/revision, and SHA-256 digest of exact bytes. The verifier resolves the object, recomputes the digest, and checks that the referenced content is unchanged. A mutable path alone, URL, branch name, chat assertion, or digest without a resolvable immutable source is insufficient. References to candidate data also bind task ID, candidate SHA/tree, and generation. Large artifacts remain external to the matrix.

The verifier must reject changed/missing receipt, review, Problem/delta, contract fingerprint, integration-order evidence, or candidate content. It must not silently refresh a reference to a newer path revision.

## 8. Canonical ordering, JSON, and digest

The writer emits UTF-8 JSON with recursively sorted object keys, compact separators, and non-finite numeric values rejected. It writes the canonical bytes exactly, without a trailing newline. The verifier rejects a parseable document whose original bytes differ from its canonical serialization.

Array ordering rules:

- `root_task_ids`: exact Frozen Core order;
- `candidates`: same order as `root_task_ids`;
- `pairwise`: lexicographically ordered normalized unordered pairs (`task_id_a`, then `task_id_b`);
- set-like collections: sorted by the specified stable identifier, with duplicates rejected;
- constraints: sorted by stable constraint ID; adjudications: sorted by stable `adjudication_id`.

Compute `matrix_digest` as SHA-256 of canonical UTF-8 serialization of the complete document with only the `matrix_digest` field omitted. The digest is lowercase hexadecimal. Computing over a document that includes its own digest is invalid.

## 9. Missing evidence and fail-closed invariants

Before all six exact candidates and required evidence exist, G01 may report blocked preconditions in its normal receipt/handoff, but it must not emit an accepted matrix. The writer requires candidate/root-set equality, all 15 unique pairs, all pair adjudications, resolvable immutable evidence, Git object identity, valid integration-order references, canonical bytes, and a valid digest. Missing evidence is never filled from branch names, current workspace state without immutable binding, reviews assumed to have happened, or inferred contract compatibility.

The semantic verifier supplements the closed Draft 2020-12 schema. It checks root and candidate equality/order, pair completeness/uniqueness/order, approved dispositions, adjudication scope, evidence resolution/digests, candidate Git commit/tree identity, matrix digest and raw canonical-byte form, integration-order endpoints/order/DAG, and the absence of accepted missing candidates. Errors are fail-closed and name the violated invariant.

## 10. G01, G02, and G03 interfaces

**G01:** read-only analysis of immutable candidate/handoff/review/Problem/contract evidence; produce the matrix under `.orchestration/remaining-work/convergence/`. No product integration. The writer cannot create an accepted output until all six exact candidates and evidence are available.

**G02:** before any integration-surface mutation, validate the matrix schema and semantic invariants, bind the exact `matrix_digest`, and verify the exact six candidate SHAs and tree SHAs against the requested generation vector. Any changed root generation, stale evidence, matrix byte/digest mismatch, or unlicensed action invalidates the attempt. G02 consumes only G01-authorized generations and explicitly licensed mechanical resolutions. A new semantic/shared-contract issue stops and routes a bounded Problem to its owner.

**G03:** remains `VERIFY_ONLY`; requires the exact G02 candidate and all six root `HARD_VERIFY` dispositions. Matrix existence or G01/G02 success does not satisfy G03 review/verification requirements.

## 11. Rejected alternatives

- **Branch names as identities:** mutable and do not identify the tested commit/tree or root task.
- **Only recording overlapping pairs:** leaves no evidence that omitted pairs were checked; all 15 unordered pairs are required, including evidence-backed no-overlap decisions.
- **One global conflict flag/status taxonomy:** loses scope and would add unapproved vocabulary; use pair-scoped approved dispositions and bounded owners/Problems.
- **Embedding patches/reviews:** duplicates large, mutable artifacts and obscures provenance; bind immutable references and digests.
- **Generating a successful partial matrix:** could authorize G02 on an incomplete root set; missing candidates must block acceptance.
- **Treating Git mergeability as contract compatibility:** Git cannot establish semantic or shared-contract safety.
- **Inferring semantic conflict from text conflicts:** a merge conflict can be mechanically resolvable and does not itself prove architecture conflict.
- **Moving the matrix into a run directory outside the frozen G01 write domain:** the proposed `runs/H3-G01` path is replaced by a path inside the existing `convergence/` write domain.

## 12. Reconsideration triggers

Reconsider this v1 design only if an owner-approved contract revision changes the frozen six-root set/order, G01 write authority, evidence immutability requirements, approved disposition vocabulary, G02 consumption authority, G03 verification boundary, or canonicalization/digest rule. An actual root candidate may reveal a concrete schema gap; record that gap as a bounded Problem and preserve current authority while awaiting a separately authorized revision. Do not reopen broad architecture or classify future root pairs without evidence.
