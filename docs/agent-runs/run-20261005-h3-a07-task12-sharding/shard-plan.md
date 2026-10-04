# H3-A07 Task12 Verification Shard Plan

**Status:** `A07_TASK12_SHARD_PLAN_READY`
**Mode:** read-only planning; this plan defines future verification and does not execute it.
**Authority:** `h3-a07-core-v1.0.0`, SHA-256 `999d100bcb7f79e9f4f3d1335944cfe3ffad8f2b59bf9cfc1f65334560699ce7`.

## Intent and constraints

Task12 should produce short, independently attributable verification receipts against one candidate generation after Task11 and all product/test edits are complete. Shards A–D may run concurrently only after a controller establishes the immutable candidate boundary. The broad `tests/gate0/unit` regression runs once for that candidate. Shard E and the final `BUILD_GREEN` aggregator accept evidence only when all required receipts bind to the same unchanged candidate. There is no reviewer-after-every-shard loop; the frozen core's asynchronous feature-level review remains a later VERIFY-frontier action after `BUILD_GREEN`.

No shard writes product code or tests. Logs/receipts are written under `.orchestration/remaining-work/runs/H3-A07/task12-verification/` in distinct shard paths. Do not create concurrent writers to the same receipt or log.

## Candidate barrier

1. Task11 is `GREEN`; all implementation and test mutations are complete and committed. Capture `candidate_generation`, `candidate_head_sha`, `candidate_tree_sha`, and a deterministic product/test manifest of `path -> Git blob SHA-1 + SHA-256(bytes)` before dispatch. The commit and Git tree identify the full source snapshot; the path manifest makes the exact product/test surface explicit.
2. Require a clean worktree and index at dispatch, with no untracked candidate files. Bind changed paths to the H3-A07 write domain and verify consumed-contract fingerprints against the frozen core. Record the exact verification command/config/environment identity. If these checks fail, do not dispatch shards.
3. Mark product/test bytes read-only by execution contract for the duration of A–D. The orchestrator records start/end product/test manifests for every shard. Each shard runs against the same candidate checkout/worktree and does not checkout, patch, format, regenerate, or otherwise mutate it. Receipt artifacts and logs go to a separate evidence directory outside the candidate product/test surface.
4. Candidate identity is the pair `(candidate_head_sha, product_test_manifest_sha256)` plus the captured tree SHA. Receipt or handoff documentation can be committed later without changing candidate identity only if the exact product/test path manifest remains identical and `git diff candidate_head_sha..evidence_head_sha -- <product/test paths>` is empty. The candidate SHA is never rewritten to point at the later documentation commit.
5. Any product/test byte mutation, candidate checkout drift, consumed-contract delta, or candidate generation substitution marks every shard receipt for that generation `INVALIDATED`; no old green shard is reusable. Preserve old evidence as historical and create a new generation before rerunning A–D.

The initial candidate boundary does not claim success. The final candidate freeze/acceptance occurs only after A–E and the aggregator pass. Each candidate generation gets at most one accepted broad regression result (D); a new candidate generation is a new run and receives its own single D run.

## Shards

| ID | Lane | Exact scope / entrypoint | Required result |
|---|---|---|---|
| A | Focused evidence behavior | `PYTHONPATH=.:src .venv-gate0/bin/pytest -q -ra tests/gate0/unit/test_evidence_boundary.py tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py` | Exit 0; record collected/passed/skipped/failed counts and complete output digest. |
| B | Interface manifest and constants | `PYTHONPATH=.:src .venv-gate0/bin/pytest -q -ra tests/gate0/unit/test_evidence_constants.py tests/gate0/unit/test_evidence_boundary.py::test_successor_interface_manifest_matches_frozen_spec` | Exit 0; this includes `test_plan_owned_interface_manifest_is_unique_and_complete` from the constants module and the frozen-spec boundary assertion. Record collection and result counts. |
| C | Changed-path, diff, static, prohibited scope | Run `git diff --check <task-base-sha> <candidate-head-sha>` and `git diff --name-only --no-renames <task-base-sha> <candidate-head-sha>`. Check the resulting paths against the exact H3-A07 write-domain prefixes and explicitly reject frozen-core prohibited paths/actions. Run this read-only Python syntax parse: `python3 -B -c 'import ast,pathlib; roots=(pathlib.Path("src/gate0/feasibility"),pathlib.Path("tests/gate0/unit")); files=sorted(p for root in roots for p in root.rglob("*.py")); [ast.parse(p.read_text(encoding="utf-8"),filename=str(p)) for p in files]; print(f"parsed={len(files)}")'`. Record each check separately with argv, exit code, changed-path output, and output digest. No network or file generation. |
| D | Broad Gate-0 unit regression | `PYTHONPATH=.:src .venv-gate0/bin/pytest -q -ra tests/gate0/unit` | Run exactly once for the candidate generation, after its immutable barrier, with no parallel duplicate. Record test inventory, counts, duration, exit code, and output digest. |
| E | Candidate hygiene and evidence/handoff binding | Aggregator-owned deterministic checks after A–D receipts close: re-hash candidate tree and product/test manifest; require clean candidate checkout; validate all receipt schemas, digests, argv, exit statuses, common generation/SHA/tree/manifest, one D invocation, contract fingerprints, allowed paths/prohibited-scope result, durable evidence refs, and eventual compact handoff binding. | `PASS` only if every invariant holds and A–D pass. Otherwise emit a structured failure disposition; never infer green from missing evidence. |

Shard C does not claim broad unit coverage; shard D does not substitute for C's path/scope checks. Shard B's manifest checks complement, and do not replace, the full focused suite in A.

## Run order and final aggregation

```text
Task11 GREEN + all edits committed
               |
     immutable candidate barrier
       /       |       |       \
      A        B       C        D   (same generation; in parallel)
       \       |       |       /
          receipts closed
               |
       E hygiene/binding checks
               |
       BUILD_GREEN aggregator
```

The aggregator waits for terminal receipts from A, B, C, and D; early success never unlocks final aggregation. It verifies E, checks for mutations/races since each receipt, and emits one final receipt. `BUILD_GREEN` requires A–E all `PASS`, common candidate binding, all required checks completed, no contract delta or open blocking Problem, and exact candidate/handoff linkage. Any missing, malformed, stale, mismatched, duplicate, or invalidated receipt prevents green. Queue the frozen core's one asynchronous feature-level review on VERIFY only after `BUILD_GREEN`; this plan introduces no inner-shard reviewer loop.

## Failure routing

- **A, B, D test failure:** preserve complete output and a failed receipt; systematically diagnose before repair. A product/test repair creates a new candidate generation and invalidates every A–D receipt from the previous generation. Rerun the three parallelizable shards and run D once on the new candidate. D is never rerun on the same unchanged candidate as a second purported broad result.
- **C path/diff/static/prohibited-scope failure:** preserve exact offending path/check/output. Route a real product/test issue to bounded REPAIR and a new candidate. An unauthorized/prohibited action, uncertain scope, or unexplained path is `BLOCKED` pending adjudication; do not waive the check to make green.
- **E or aggregator binding/hygiene failure:** final status is not green. Preserve the mismatch evidence; repair the receipt/artifact process if candidate bytes are unchanged, then re-run only deterministic E/aggregation checks. If product/test bytes or any consumed contract changed, invalidate the generation and restart A–D.
- **Environment/collection/tool failure:** record as `INFRA_BLOCKED`, including exact command, executable/runtime, environment, and error. This is not a behavioral test failure and not TDD RED. Follow the frozen core's narrower no-install/no-download rule; do not change candidate bytes to mask it. Resume only after an authorized environment recovery, preserving the original failure and the rerun link.
- **Consumed contract fingerprint changed:** `DIRTY_BY_CONTRACT_DELTA`; preserve receipts as historical, reconcile against authority, and do not reinterpret them against the new contract.
- **Repeated repair:** use systematic debugging and the frozen core's maximum of three failed generations per root-cause family. Preserve the Problem and park affected work after exhaustion; independent READY work is not part of this sharding task.

Full machine-readable fields, gates, validity rules, and dispositions are specified in `shard-contracts.json` and `aggregation-rules.json`.
