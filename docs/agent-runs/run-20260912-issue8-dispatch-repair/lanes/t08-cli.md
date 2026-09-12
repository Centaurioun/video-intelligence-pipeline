# Issue #8 T08 CLI review lane

## Identity and preflight

- run_id: `run-20260912-issue8-dispatch-repair`
- lane_id: `t08-cli`
- task: review exact `evaluate --review-input` invocation, denial/error behavior, and cross-document consistency
- model/reasoning: `gpt-5.6-luna` / `medium`
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline`
- worktree_path: `/Users/yusuf/Repos/video-intelligence-pipeline-t08-cli`
- branch: `agent/run-20260912-issue8-dispatch-repair/t08-cli`
- base_sha: `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- head_sha (observed starting SHA): `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260912-issue8-dispatch-repair/lanes/t08-cli.md`

Preflight passed: this is the assigned non-main worktree and branch, the
starting SHA equals the expected base, and the worktree was clean. No
production, test, fixture, schema, or canonical-document files were changed.

## Files inspected

- `docs/implementation-spec-v1.1.1-erratum.md`, especially the exact T08 CLI
  and exit behavior (lines 76–91).
- `docs/plans/2026-09-12-gate0-implementation.md`, T08 interface/checklist,
  task matrix, and CLI/repeat handoff (lines 127–135, 185–193, 827–877,
  548–552).
- `docs/implementation-spec-v1.1.md`, generic CLI required options/exit
  classes, artifact ownership, and precedence (lines 30–45, 80–90,
  214–228).
- `docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md` and
  `docs/audits/GATE0_V1_1_1_ERRATUM_TASK.md` for scope and claimed closure.
- `docs/architecture/CANONICAL_CONTRACTS.md` for policy dispatch denial.

## Findings

### T08-CLI-1 — P1: authorized review-input root and its binding are undefined

The erratum and plan require `<path>` to be an existing regular file “beneath
the authorized review-input root,” but neither document defines the root's
canonical field, how it is authorized, or the equality/binding between the
root, `--run`, `--output-root`, `--run-id`, and the policy decision. The plan
does define the reviewer envelope and its digest, but that does not define a
filesystem authorization root. A worker therefore has to invent whether the
root is a config field, a run-manifest field, a fixed fixture directory, or a
policy decision's allowed-artifact locator. This leaves traversal/symlink
handling and cross-run input binding under-specified despite the stated
outside-root and policy-denial cases.

Recommended disposition: add one normative binding (prefer a run/config
field with an exact canonical absolute-root rule, or an explicitly named
policy artifact field), require normalized path containment plus regular-file
and symlink policy, and require the run/config/policy digest to be checked
before accepting the envelope. State that the evaluate `run_dir` is exactly
`output_root/run_id` and is the run whose manifest supplies the binding; the
erratum currently states that equality only for `repeat`.

### T08-CLI-2 — P1: path rejection versus policy denial has overlapping,
unpartitioned exit semantics

The erratum lists `policy-unauthorized` among exit-30 conditions, then says “a
denied policy is exit 20.” The plan similarly says outside-root/unreadable/
wrong-digest/gold/label/output-root paths are exit 30 and “policy denial is
exit 20,” but gives no rule for a path that is outside the policy-authorized
root or for an otherwise valid local file whose policy decision is DENY,
EXPIRED, REVOKED, or missing. These are materially different states under the
generic CLI (invalid protocol=30 versus blocked prerequisite=20), but the
current text permits both classifications for the same input.

Recommended disposition: make the split explicit: syntactic/normalization/
containment/regular-file/readability/digest/forbidden-role failures are exit
30; a valid, correctly bound reviewer-input artifact blocked by absent,
unknown, expired, revoked, or DENY policy is exit 20. Reserve “policy-
unauthorized” for the latter and remove it from the exit-30 list (or define a
separate precise meaning).

### T08-CLI-3 — P2: malformed-option handling is not closed for evaluate

The generic CLI defines exit classes but does not specify parser behavior. The
repeat contract explicitly assigns missing/extra/malformed options to exit 40,
whereas the evaluate contract says `--review-input` is required exactly once
and lists repeated/extra reviewer-input options as exit 30 without saying
whether a missing argument, unknown option, or malformed path is protocol
error 30 or operational failure 40. The plan's verifier invocation uses an
equals form (`--review-input=...`) while the exact stage command uses the
space-separated form; the accepted spelling should be stated as one parser
contract (or both explicitly).

Recommended disposition: specify evaluate's complete parser partition (e.g.,
missing/repeated/unknown/malformed options = exit 30, filesystem/policy
checks as above), and state whether `--review-input=<path>` is equivalent to
the required `--review-input <path>` form. Keep this separate from runtime
I/O failures (exit 40).

## Cross-document consistency

Positive alignment: the erratum and plan contain the same ordered command and
the same required `--review-input` cardinality; both prohibit gold/label and
output-root input paths; both assign policy denial to exit 20; the plan's
T08 verifier row uses the same reviewer-input fixture; and both assign
`metrics.json` to T08 with `report` as the sole `gate_decision.md` publisher.
The generic spec's four exit classes and the canonical policy contract support
the intended distinction, but do not supply the missing T08 path-root and
parser details.

No implementation or runtime behavior was observed; all such claims remain
`NOT_OBSERVED` under repository guidance.

## Checks run

```text
git status --short --branch
git rev-parse HEAD
git diff --name-only 13204e2b1bbca8e284dc148d344bb98f3fc5d3fe...HEAD
rg -n -i 'python -m gate0.cli evaluate|--review-input|reviewer-input|gate_decision.md|metrics.json' docs scripts src tests
```

The repository currently has no Gate-0 implementation, CLI parser, tests, or
runtime verifier to execute. The review is documentation/static only.

## Verdict

`NEEDS_WORK` — the exact invocation is present and cross-documentally aligned
at the surface level, but the review-input root/policy binding and evaluate
exit-code/parser partition must be made single-valued before implementation
planning is implementation-ready.

Candidate files changed: this lane memo only.
