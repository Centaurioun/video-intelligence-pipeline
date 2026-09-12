# Issue #8 review lane — repeat CLI

## Identity and scope

- Run/lane: `run-20260912-issue8-dispatch-repair/repeat-cli`
- Assignment: exact repeat-mode CLI, predecessor and frozen-digest bindings,
  and all current references.
- Model/reasoning: `gpt-5.6-luna`, medium (explicit native dispatch).
- Base/head at review start: `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`.
- Branch/worktree: `agent/run-20260912-issue8-dispatch-repair/repeat-cli`,
  `/Users/yusuf/Repos/video-intelligence-pipeline-repeat-cli`.
- Write mode: `REVIEW_ONLY`; this memo is the only assigned writable path.
- Isolation: verified with `git worktree list`; this worktree is distinct from
  the canonical `/Users/yusuf/Repos/video-intelligence-pipeline` worktree and
  sibling lanes. Working tree was clean before memo creation.

## Evidence inspected

- `docs/INDEX.md` and `AGENTS.md` for authority order, review-only scope, and
  lane isolation requirements.
- `docs/implementation-spec-v1.1.md` §§2, 6, and 9.4 for the baseline CLI
  lifecycle, repeatability boundary, exit classes, and repeat obligation.
- `docs/implementation-spec-v1.1.1-erratum.md` §§“Exact CLI contracts” and
  “Gate-decision ownership” for the Issue #8 normative overlay.
- `docs/plans/2026-09-12-gate0-implementation.md` §§2, interface map, lifecycle
  contract (around lines 529–576), run layout, and T10 task card.
- Historical Issue #7 lane/audit records only as provenance; they are not
  current authority and retain the previously open repeat-CLI finding.

## Verified closure

The current erratum and plan agree on the following exact contract:

1. `repeat` is a separate command after the legal
   `prepare → inventory → split → label → preflight → extract → embed → rank
   → evaluate → report` chain, and operates only on an existing reported run.
2. The complete required invocation is
   `python -m gate0.cli repeat --run <reported-run-dir> --config
   config/gate0/default.json --input-root <input-root> --output-root
   <output-root> --run-id <id> --mode frozen-index|full-pipeline
   --predecessor-run-id <id> --frozen-input-digest <64-hex-digest>`.
3. `--mode`, `--predecessor-run-id`, and `--frozen-input-digest` are required
   exactly once. `--mode` has exactly the two named values. Reviewer-input,
   stage-selection, label, gold, and output-file options are forbidden.
4. Missing, extra, or malformed options map to exit 40. Illegal mode,
   predecessor, run-directory, or digest binding maps to exit 20. The
   predecessor ID must resolve to the reported run named by `--run`; the
   normalized `run_dir` must equal `output_root/run_id`; and the supplied digest
   must equal the canonical frozen-input digest in the run manifest.
5. The repeat frozen-input digest is SHA-256 over canonical UTF-8 JSON for the
   ordered object `{mode, source_revision_ids, sample_manifest_digest,
   representation_digests, ranking_digest, metrics_digest, config_digest}`.
   Filesystem traversal, timestamps, host data, and mutable cache are excluded.
6. Both modes create one immutable `stage=repeat` attempt with predecessor
   status `REPORTED`, no output artifacts, and append-only attempt/transition/
   comparison/failure receipts. Frozen-index reads existing representations,
   rankings, and metrics; full-pipeline recomputes in memory under the same
   frozen inputs. Neither mode rewrites source, config, prior results, or
   primary result rows. A same-terminal digest returns the prior comparison
   without a duplicate attempt/transition.

These points close the previously reported missing mode/predecessor/path/digest
binding in the Issue #7 execution-review evidence. The historical finding in
`docs/agent-runs/run-20260912-gate0-execution-review/lanes/final2-interfaces.md`
is therefore correctly treated as superseded evidence, not a current defect.

## Finding — P1 implementation ambiguity remains

`docs/plans/2026-09-12-gate0-implementation.md:906-910` states in the T10
interface summary that “changed identity starts a new run.” That is compatible
with the generic lifecycle rule for ordinary stages, but it conflicts with the
repeat-specific rules immediately below and in the erratum: a supplied
`--frozen-input-digest` that differs from the reported run’s canonical digest
is an illegal digest binding and must exit 20, not start a new run. The T10
checklist at lines 912–915 also asks for changed source/target mapping,
representation/ranking identity, and configuration cases without saying that
these repeat attempts must be rejected as binding mismatches.

This is a real implementation ambiguity because a fresh implementer could
correctly follow the T10 interface summary and create a new run, violating the
erratum’s predecessor/frozen-run safety boundary. The plan should narrow the
T10 sentence to: “a changed repeat identity or supplied frozen digest is an
illegal binding (exit 20); changed inputs/configuration may start a new run
only through a separately invoked ordinary stage/run, never by `repeat`.” The
T10 table-driven cases should assert exit 20 and no new run for each changed
repeat identity, while retaining ordinary-stage changed-input coverage.

## Static checks and disposition

- `bash -n scripts/verify-workspace.sh`: passed.
- `bash scripts/verify-workspace.sh`: expected lane-local failures only:
  non-`main` branch, pre-existing reference-pack integrity failure, and absent
  prototype `.env.local` ignore condition. No repeat-contract-specific check
  exists in the current static verifier; runtime behavior remains
  `NOT_OBSERVED` under the task boundary.
- No canonical files or production implementation were changed.

**Verdict:** `NEEDS_WORK` — exact repeat CLI closure is otherwise present, but
the T10 generic “changed identity starts a new run” wording must be scoped away
from repeat before implementation approval.

