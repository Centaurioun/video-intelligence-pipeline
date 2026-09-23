# Task 4 re-review after remediation

- Run: `run-20260921-real-source-fvs-integration-implementation`
- Lane: `rereview-task4`
- Worktree: `/Users/yusuf/.codex/worktrees/real-fvs-rereview-task4/video-intelligence-pipeline`
- Prior reviewed head: `51fb24aa`
- Remediation under review: `2896c665`
- Reviewed head: `777db4528c7c099b286d2c25437b5c4802d6d744`
- Effective executor: Codex `gpt-5.6-luna`, reasoning `medium`
- Scope: review-only; no product or test-source edits

## Summary

The prior accepted-sub-interval blocker is fixed. `create_human_decision()` now
derives the reviewed refinement ID from the sealed `ReviewBundle` and rejects
raw source-PTS strings, semantic intervals, and other refinement references;
bundle-bound readback repeats the same binding check. The focused Task 4 suite
passes (`27 passed`), and the implementation still does not import or construct
a real plan.

**Verdict: `NEEDS_WORK` pending the two supersession integrity issues below.**
The existing-path check is an improvement, but it does not fully establish the
immutable supersession contract for a new path, and its check-then-replace
publication can silently clobber a concurrently-created artifact.

## Fixed findings verified

### Accepted sub-interval binding — closed

`src/vip_fvs/human_decision.py:91-96` validates a non-null
`accepted_sub_interval_ref` against the exact sealed
`bundle.payload["refinement"]["refinement_id"]` during construction. Lines
197-198 apply the same rule when a bundle path is supplied on readback. The
added test at `tests/vip_fvs/unit/test_human_decision.py:124-135` accepts the
reviewed ID and rejects `source_pts:40-80`, `semantic_seconds:1.0-2.0`, and
`refinement:other`.

This prevents an ACCEPT artifact from introducing an unreviewed timing choice;
the old 🔴 blocker is therefore resolved.

### Existing-path supersession guard — partially closed

`save_human_decision()` lines 162-168 remains idempotent for the same digest and
rejects a changed artifact at an existing path unless its `supersedes` value is
the existing record digest. The new tests at lines 138-165 cover immutable
new-path persistence and replacement-path refusal. The original artifact and
the sealed bundle remain readable/unchanged in the 27-test run.

## Residual findings

### 🔴 Supersession can name an unrelated/nonexistent artifact on a new path

`src/vip_fvs/human_decision.py:97-98` validates `supersedes` only as a 64-character
lowercase digest. When the destination path does not yet exist, lines 168-181
persist any such digest without resolving it to a prior HumanDecisionArtifact or
checking that the prior record has the same bundle/refinement/source lineage.
For example, a valid ACCEPT can be created and persisted with
`supersedes="f" * 64` even though no such decision exists; this was reproduced
with the approved runtime. That leaves a false supersession edge and does not
meet the Task 4 requirement that a changed decision explicitly supersede the
prior decision.

**Suggestion:** expose a superseding-save operation that takes/loads the prior
artifact, verifies its digest and same bundle lineage, and requires the new
artifact's `supersedes` to equal that loaded digest. Alternatively, make the
artifact store/resolve a prior-artifact reference in the persistence layer and
reject unresolved or cross-bundle links. Add a regression for nonexistent,
unrelated-bundle, and valid same-bundle supersession.

### 🔴 Concurrent publication can silently replace an artifact

`save_human_decision()` checks `target.exists()` and then writes a temporary
file followed by `os.replace()` (lines 162-174). Two writers can both observe a
missing path, then the later `os.replace()` overwrites the first decision
without passing through the existing-digest/supersedes guard. That violates
the stated immutable/no-silent-replacement contract even though the serial
tests pass.

**Suggestion:** publish with an exclusive-create/no-clobber primitive (for
example, an `O_CREAT|O_EXCL` finalization strategy or an atomic link of the
temporary inode), then on `FileExistsError` load the winner and apply the
same-digest/supersession policy. Add a two-writer regression or deterministic
publication test.

### 🟡 Bundle resolution remains caller-optional

`load_human_decision()` only validates bundle pins when `bundle_path` is passed
(lines 184-200). A caller can load an artifact without resolving its sealed
bundle, so the duplicated bundle/refinement/source fields are trusted in that
mode. This is not a new regression from the prior review and the focused
bundle-bound path is correct, but the public API should either require a bundle
path/loader for authoritative readback or document the no-bundle mode as
untrusted inspection only.

## Verification

- `PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_human_decision.py tests/vip_fvs/integration/test_editorial_resume.py -q` — **27 passed in 0.13s**
- `PYTHONPATH=src:experiments:. ... -m py_compile src/vip_fvs/human_decision.py tests/vip_fvs/unit/test_human_decision.py` — **PASS**
- `git diff --check 51fb24aa HEAD --` on reviewed product/test paths — **PASS**
- Static scan of `src/vip_fvs/human_decision.py` for `real_plan`, `build_edit_plan`, and `editorial_plan` — **no matches**
- No real media, provider/model, network, or plan execution performed.

## Compact handoff

`status=COMPLETE`; `lane=rereview-task4`; `base=51fb24aa`; `head=777db452`;
`memo=docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/rereview-task4.md`;
`changed_paths=1 memo`; `verdict=NEEDS_WORK`;
`blockers=unresolved supersession lineage and concurrent no-clobber publication`.
