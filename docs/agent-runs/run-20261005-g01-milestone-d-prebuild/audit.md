# G01 Milestone D Selection-Validator Prebuild Audit

**Task:** `G01-MILESTONE-D-SELECTION-PREBUILD-AUDIT`
**Status:** `G01_D_PREBUILD_READY`
**Mode:** read-only prebuild; no Milestone D implementation
**Repository:** `Centaurioun/video-intelligence-pipeline`
**Execution branch:** `codex/g01-milestone-d-prebuild-20261005`
**Exact base:** `9a6923ee95ea9a455552108c6092a72d0529ef94` (accepted Milestone B final)
**Base tree:** `79eada40c3c24a47a85d2aa3be94b2293c34b1df`
**Authority plan:** `docs/superpowers/plans/2026-10-04-g01-root-candidate-handoff-v1-implementation-plan.md` at `e3385f99571590fe72319524775781e3df68c192`
**Design source:** `docs/agent-runs/run-20261004-g01-candidate-evidence-contract-reconciliation-design/proposal.md` at design head `de3b14b7a960595900216f35f309b6670b88e848`

## Disposition

The selection-validator oracle is prebuild-ready as a test and fixture design only. It requires six explicit root histories in Frozen-Core order, validates the entire immutable history/checkpoint snapshot for each root, and fails closed on selection ambiguity or integrity mismatch. This packet does not implement Milestone D and does not create a root handoff, selection-manifest instance, matrix, or runtime publication path.

Milestones A and B are the only accepted implementation evidence used here. The accepted B receipt at the exact base above reports validator green. No Milestone C candidate, result, output, or behavior was assumed or consumed. The synthetic records below are test-fixture designs and are expressly not evidence that any of the six real root closures exists.

## Governing contract and implications

- The approved plan freezes root order as `H3-A07`, `H3-B05`, `H3-C05`, `H3-D05`, `H3-E05`, `H3-F03`; it prohibits globs, branch-tip shortcuts, mutable Atlas “latest” values, partial selections, placeholders, and fabricated root evidence.
- Milestone D, separately authorized, owns selection-schema test refinement, the selector module/CLI, and its focused tests only. It depends on accepted A–C. Matrix writer/verifier, G02 preflight, product work, root handoffs, and runtime output paths are outside D.
- The committed manifest is a snapshot/linearization boundary. The selector must consume exact immutable refs, ledger heads, checkpoint refs/digests, and artifact revisions. It enumerates all handoffs at each pinned history cut, verifies complete ordinal/prior-head/checkpoint continuity and supersession, then accepts exactly one unsuperseded leaf per root.
- Generation IDs are explicit `g01-root-generation/<TASK_ID>/<8-digit-ordinal>` values. Validate identity/ordinal/root binding and global uniqueness across all six complete histories; never derive an ID from branch, SHA, tree, run name, or time.
- All selected roots must share the approved integration-target identity. Each root's recorded stale status is historical and must be consistent with exact SHA equality against its own recorded comparison head; selection does not recalculate by looking at mutable “current” pointers.
- After a selection is committed, a later root history advance must not rewrite or silently refresh the selected snapshot. Any newly selected generation requires a new immutable selection attempt. Currentness/supersession for G02 is a later consumer check, not permission for the D selector to substitute evidence.

## Oracle packet

`oracle-matrix.json` specifies positive exact-six/order (`POS-EXACT-SIX-ORDERED-ROOTS`), append-only leaf (`POS-APPEND-ONLY-SUPERSESSION-LEAF`), and internally consistent historical `STALE` (`POS-RECORDED-STALE-BASE`) oracles. Negative/invariant cases are `NEG-MISSING-ROOT`, `NEG-EXTRA-ROOT`, `NEG-DUPLICATE-ROOT`, `NEG-WRONG-ROOT`, `NEG-WRONG-ORDER`, `NEG-SUPERSEDED-SELECTION`, `NEG-AMBIGUOUS-HISTORY`, `NEG-CHECKPOINT-MISMATCH`, `NEG-LEDGER-MISMATCH`, `NEG-GENERATION-ID-COLLISION`, `NEG-TARGET-IDENTITY-MISMATCH`, `NEG-STALE-BASE-EQUALITY-MISMATCH`, `NEG-FEATURE-REVIEW-BINDING-MISMATCH`, `INV-POST-SELECTION-HISTORY-ADVANCEMENT`, `NEG-MUTABLE-LATEST-DISCOVERY`, `NEG-BRANCH-NAME-HISTORY-BOUNDARY`, and `NEG-HANDOFF-DIGEST-SUBSTITUTION`. Each case states its test operation and expected behavior.

`synthetic-history-model.json` defines one explicit synthetic history per frozen root and deterministic mutations for those cases. Histories are abstract fixture recipes: tests must materialize bytes and Git objects in isolated temporary repositories, compute real digests/object IDs there, and provide immutable refs to the validator. They are not serialized as a runtime selection manifest and do not imply real handoffs.

## D implementation boundary for the future authorized milestone

1. Preserve the six-element manifest shape and exact root order already frozen by the schema/plan. Refine tests only within the authorized schema-test domain if a concrete schema gap is found.
2. Implement a selector that accepts six explicit immutable selections and resolves only object IDs/paths from caller-supplied local repositories. A branch/ref may locate a snapshot before pinning; it may not define history extent or replace the pinned commit SHA.
3. Validate the complete six-root snapshot before producing a manifest: object types and digests; all per-root records and predecessor links; checkpoint-to-record/head continuity; one unsuperseded leaf per root; task/generation/ordinal identity; cross-history generation-ID uniqueness; and common approved target identity.
4. Fail without publishing or writing runtime output when any history is missing, extra, duplicate, wrong-root, incomplete, superseded, ambiguous, checkpoint-inconsistent, ledger-inconsistent, colliding, or target-inconsistent.
5. Keep fixtures under test-only locations or temporary repositories. No real handoff and no manifest under `.orchestration/remaining-work/convergence/H3-G01/` in D.

## Scope and safety checks

- No production code, schemas, tests, real handoff, runtime manifest, matrix, or publication path was changed by this prebuild audit.
- No Milestone C candidate or result was assumed.
- Synthetic history fixtures are not root completion evidence and must not be copied into a runtime path.
- The task-provided authority permits preparation of this packet and the requested execution-branch push; Milestone D still requires its separate authorization gate.

## Verification and synchronization record

- Start fetch: `git fetch --prune origin` — exit 0.
- Start canonical observation: local `main` and `origin/main` both `0f5b2c22965870578a4f57bd5fdcf84569c07a89`.
- Authorized base ancestry: `e3385f99571590fe72319524775781e3df68c192` is an ancestor of accepted B final `9a6923ee95ea9a455552108c6092a72d0529ef94`.
- New execution branch created in an isolated clean worktree at accepted B final; base tree recorded above. Existing dirty/untracked state in the original worktree was preserved and not staged.
- Current task artifacts are limited to this run directory's four files.
- `python3 -m json.tool` parsed both JSON artifacts; targeted assertions confirmed all six ordered roots and required oracle cases; `git diff --cached --check` passed after removing Markdown trailing whitespace.
- `bash scripts/verify-workspace.sh` — exit 1. It reported exactly two repository-wide conditions: `local branch is not main` (this is the authorized execution branch) and reference-pack integrity `INPUT_NOT_AVAILABLE`. It otherwise completed its checks, including source authorization `unauthorized-count=0`.
- The verifier's tracked-file high-confidence secret scan passed: no matches. The source authorization audit also reports `current-write-root=NONE`.
- Final fetch, non-force push, and local/remote execution-branch comparison are recorded in the task completion message from fresh command output.

## Independent review

See `independent-review.md` for the separate read-only review record, including exact packet revision, reviewer identity/model, findings, and disposition.

## Final run receipt

Final branch verification and push state are reported at task completion from fresh command output. This packet does not claim Milestone D implementation or integration.
