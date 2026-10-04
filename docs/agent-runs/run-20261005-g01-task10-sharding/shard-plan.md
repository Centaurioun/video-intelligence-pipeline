# G01 Task10 Verification Shard Plan

**Status:** `G01_TASK10_SHARD_PLAN_READY`
**Mode:** read-only planning; Task10 was not executed.
**Approved plan:** commit `e3385f99571590fe72319524775781e3df68c192`; approved plan SHA-256 `f8ccda1cf0264ed4ed3c7f32e1fc0f60eeec5f82f6c4b3e0b72c5c056a7b313e`.
**Future execution boundary:** Milestone G / exact Task10 still requires its separate authorization under the approved plan.

## Purpose and invariants

Run the existing Task10 verification wall in five concurrent, read-only lanes to reduce elapsed time. Every lane consumes one frozen implementation candidate and records the same full commit SHA and Git tree SHA. The candidate is resolved once by the future Task10 controller after Milestones A–F are accepted; no lane resolves a branch tip, tag, or mutable ref independently. The controller's binding record is copied unchanged into each lane receipt.

No lane may edit implementation source, tests, schemas, fixtures, or any candidate input. Each lane may write only its own verification receipt/output in the separately authorized Task10 run directory. Use independent worktrees/checkouts at the frozen candidate SHA, with isolated temporary directories and test caches. Worktree contents and index must remain equal to the bound candidate for verification. The G01 matrix schema, generic receipt contract, Atlas inputs/schemas, Frozen Cores, product roots, and root evidence remain protected as specified by the approved plan.

The final aggregator is the only component that may produce the Task10 receipt. It accepts evidence only after checking every lane's candidate SHA/tree, run ID, command, exit status, receipt digest, and required coverage. It fails closed on any missing lane, mismatch, nonzero required check, unauthorized write, incomplete evidence, or code-review disposition other than `APPROVE`. It never merges candidate work or changes the candidate binding.

## Candidate freeze and launch order

1. The separately authorized Task10 controller verifies Milestones A–F are accepted and records the exact authorized implementation base SHA from the Task10 authority. It does not infer that base from the approved-plan commit.
2. The controller resolves the implementation candidate to a full commit SHA and its tree SHA, verifies the checkout/index are clean at that commit, and writes the frozen binding described in `exact-candidate-binding.json`. If no eligible candidate or exact authorized base exists, do not launch lanes.
3. Launch G-A through G-E concurrently against independent read-only checkouts of that same SHA/tree. G-E's reviewer must be independent of implementation authorship and must see the same frozen identity.
4. Each lane records complete command output, exit code, start/end, candidate identity, and a digest-bound evidence reference in its unique receipt. Lanes do not edit the common binding or one another's receipts.
5. After all lane receipts are terminal, the aggregator verifies them against `aggregation-schema.json` and the semantic checks above, then emits one compact Task10 receipt. A retry or repaired candidate follows `rerun-rules.json`.

The five lanes below partition the Task10 work. G-B owns the consumer/preflight modules, including the required movement and post-selection supersession refusal-before-mutation regressions. G-A owns the convergence writer/verifier and handoff/selection modules. No pytest module is assigned to both lanes.

## Lane assignments

### G-A — convergence, handoff, and selection tests

Run the following single pytest command from the candidate repository root:

```bash
pytest -q \
  tests/scripts/test_convergence_matrix_schema.py \
  tests/scripts/test_remaining_work_convergence_canonical.py \
  tests/scripts/test_remaining_work_convergence_git.py \
  tests/scripts/test_remaining_work_convergence.py \
  tests/scripts/test_remaining_work_convergence_pairs.py \
  tests/scripts/test_create_remaining_work_convergence.py \
  tests/scripts/test_verify_remaining_work_convergence_cli.py \
  tests/scripts/test_g01_root_candidate_handoff_schema.py \
  tests/scripts/test_g01_root_selection_manifest_schema.py \
  tests/scripts/test_g01_root_candidate_handoff.py \
  tests/scripts/test_g01_root_selection.py
```

This is the convergence, immutable handoff, and exact six-root selection slice of the approved Task10 pytest inventory. Record pytest's full output and exit code. Do not synthesize missing runtime roots, handoffs, or a selection manifest.

### G-B — consumer, preflight, movement, and supersession regressions

Run:

```bash
pytest -q \
  tests/scripts/test_remaining_work_convergence_consumer.py \
  tests/scripts/test_preflight_remaining_work_launch.py
```

The lane receipt must identify the collected test node IDs that exercise target movement and post-selection handoff supersession, and show that each refuses before mutation. If the candidate's test names do not make that coverage evident, inspect the assertions and cite the exact node IDs and assertion locations in the receipt. Do not rerun G-A's modules here.

### G-C — compile, changed paths, and schema immutability

Run the approved Task10 compile command unchanged:

```bash
python -m compileall -q \
  scripts/remaining_work_convergence_canonical.py \
  scripts/remaining_work_convergence_git.py \
  scripts/remaining_work_convergence_evidence.py \
  scripts/remaining_work_convergence.py \
  scripts/remaining_work_convergence_pairs.py \
  scripts/remaining_work_convergence_consumer.py \
  scripts/verify-remaining-work-convergence.py \
  scripts/create-remaining-work-convergence.py \
  scripts/preflight-remaining-work-launch.py \
  scripts/g01_root_candidate_handoff.py \
  scripts/g01_root_selection.py \
  scripts/create-g01-root-candidate-handoff.py \
  scripts/create-g01-root-selection-manifest.py
```

Also run `git diff --check <authorized-base-sha> <candidate-sha>` and inspect `git diff --name-status <authorized-base-sha>...<candidate-sha>`. Compare protected paths against the exact authorized base and require no changes to `schemas/orchestration/convergence-matrix.v1.schema.json`, generic terminal receipt templates, Atlas data/schemas, Frozen Cores, product roots, credentials, caches, or generated media. Verify any root handoff/runtime selection in the candidate is backed by all six exact closures; otherwise it must be absent. Record the exact base, candidate, tree, command outputs, and path disposition. This is a static review of the candidate diff, not an implementation edit.

### G-D — Atlas verifier, workspace verifier, and secret audit

Run:

```bash
python3 scripts/verify-remaining-work-atlas.py --require-prompt-metadata
bash scripts/verify-workspace.sh
```

Require the Atlas output to contain `ATLAS-VERIFY status=PASS`. Preserve the workspace verifier's complete output and distinguish the high-confidence secret scan from any independent baseline failures. The approved Task10 plan identifies that scan as `git grep --cached`; the lane must first prove the checkout and index represent the frozen candidate and are otherwise clean, then record the scan result. Do not stage unrelated or untracked workspace files to change the scan scope. Any baseline failure is reported with its exact output and is not repaired by this read-only lane.

### G-E — independent exact-candidate code review

An independent reviewer reads the approved implementation plan and the complete candidate diff from the authorized base to the frozen candidate SHA/tree. The reviewer does not edit code, tests, schemas, fixtures, or candidate artifacts. For a Codex reviewer, request the repository-required LUNA family at medium reasoning and verify effective values when supported. The review records candidate identity, reviewed paths, concrete findings with severity and evidence, and one disposition: `APPROVE` or `NEEDS_CHANGES`. The review must check candidate binding, source/schema ownership limits, immutable six-root selection and supersession behavior, Task8/G02 refusal-before-mutation behavior, and preservation of the unchanged matrix-v1 contract. Any required change is a failure for this Task10 generation and enters the separately authorized repair path.

## Aggregation gate

The aggregator may set `PASS` only if G-A through G-E each have one complete receipt with the same full candidate commit SHA and tree SHA, all required commands/coverage have passing outcomes, G-D's Atlas and secret-scan requirements pass, G-C's path and immutability checks pass, no lane wrote to candidate paths, and G-E disposition is `APPROVE`. It verifies receipt hashes and all SHA bindings before producing the receipt. It must not infer a missing result from another lane or from prior runs. See `aggregation-schema.json` for the machine shape and `rerun-rules.json` for invalidation decisions.

## Planning boundary

This document, its companion JSON contracts, and its review charter are planning artifacts only. No Task10 command, Atlas/workspace verifier, secret audit, or candidate code review was run for this task. No G01 implementation milestone or root evidence was executed or created.
