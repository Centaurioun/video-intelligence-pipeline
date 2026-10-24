# INDEPENDENT REVIEW

Reviewer: separate subagent (fresh context, no access to the Root's reasoning), spawned with readonly instructions.
Rationale the reviewer reported: DeepSeek v4.1 Flash, LOW, **inherited** from the enforced session configuration.
Direct observation of the child's effective runtime model/reasoning: **NOT_OBSERVED** — this harness exposes no per-child
readback surface and no model/reasoning parameter on spawn.

Reviewer run id: `f539c073-1598-4062-b1b8-68eb1a8c102f`. (An earlier reviewer subagent, `e7fec72f-ee9f-4d79-8b02-40144550464a`,
was spawned with a wider scope and returned no observable result; it is recorded as NOT_OBSERVED and its work is not used.)

## Claims challenged and verdicts

| # | Claim | Verdict | Key evidence |
| --- | --- | --- | --- |
| 1 | Only the two Root-H implementation files (plus the report directory) changed vs `main`; nothing under `src/` | PASS | `git diff --name-only 17edacbe… HEAD` → 9 paths, 2 implementation + 7 report files |
| 2 | The suite passes 174/174 by direct execution | PASS | `python3 tests/scripts/test_verify_workspace_source_authorization.py` → `174/174 passed`, exit 0 (ran to completion as a background job) |
| 3 | The administrative packet is additive only, zero deletions (including `manifest.json`) | PASS | `git diff --numstat 621385b4 HEAD` → deleted column `0` on all 8 files, including `78 0 …/manifest.json` |
| 4 | No new successful source class was introduced | PASS **with nuance** | single `AUTHORIZED_DEPENDENCY` match at `scripts/verify-workspace.sh:2395`; it is a latent class gated by `dependency_authorized()` (`:1102`), which needs `source_dependency_refs` that no `.orchestration` packet declares — currently unreachable, but it would bypass the `unauthorized` list if reachable |
| 5 | The grant is exactly two paths, with no main-integration or wildcard authority | PASS | `['scripts/verify-workspace.sh', 'tests/scripts/test_verify_workspace_source_authorization.py'] True False` (current-write True, canonical-main-integration False, wildcard False) |

## Reviewer judgement

No effective grant is claimed, no authenticated Owner signature is claimed, and no `src/**` authority is claimed. The
reviewer's citation set: `root-expansion-root-h-authorized-final-20261024-v1.json` (`effective_only_after_owner_merge_into_bootstrap_ref:
true`, `not_effective_on_feature_branches: true`, `effective_scope: "PROSPECTIVE_ONLY"`, `authenticated_owner_witness_present:
false`), `FINAL_REPORT.md` §3, `OWNER_APPROVAL_PACKET.md` ("PROPOSED — NOT EFFECTIVE"), and the manifest slot's
`wildcard_source_grants_authorized: false`.

## Finding accepted and repaired

Finding 4's nuance contradicted an earlier over-broad sentence in `FINAL_REPORT.md` §5 ("the candidate introduces no
fourth success state"). That was corrected: the fourth class exists in the **authorized base `9715d57f`**, is inherited
unchanged by this candidate, is currently unreachable, and is recorded as an **open finding** mapped to Owner decisions
D7 and D9. `P0_CLOSURE_MATRIX.md` was updated from `CLOSED` to `PARTIAL / OPEN FINDING` for that row.

## What this review does NOT cover

- Behavioural execution of PR #139's test suite (pytest unavailable; **NOT_OBSERVED**).
- Any cryptographic Owner verification (none exists; explicitly out of scope).
- Production security readiness (not claimed anywhere).

---

# Second independent review (adversarial) and dispositions

A second fresh-context read-only reviewer was asked to attack the same artifacts. Its verdict, findings and the
resulting repairs are recorded here in full because it caught real defects that the first review missed.

## Verified

- PR #143 code: `bash -n` exit 0; direct execution `174/174 passed`, exit 0; at the implementation commit `4ae2acf` exactly
  two paths differ from `17edacbe`; the duplicate-`__main__` repair is deletion-only (14 lines); the two code blobs match
  this report.
- PR #144 packet: `git diff 621385b4 HEAD` is additive with **zero deletions** on every file (manifest `78 0`); only
  `manifest.json` is touched among pre-existing files; the new slot is exactly the two paths with
  `canonical_main_integration_authorized=false`, `gate_promotion_authorized=false`,
  `wildcard_source_grants_authorized=false`; 45 unique root ids, no duplicate JSON keys; blob and tree SHAs match.
- Merging the packet admits nothing: no `src/**` write authority, no Gate promotion, no accepted-dependency record, no
  production Owner trust, no admission of PR #139.

## Findings and dispositions

- **F1 (MEDIUM-HIGH) — accepted and repaired.** The draft statement "no `.orchestration` packet declares
  `source_dependency_refs`" was **false**: `goals/goal-20261022-g1-b17-sample-plan-validation/task-packet.json` declares
  refs for `src/gate1/three_arm_compat.py` (blob `b16a7d4f…`), its branch carries that exact blob, and its dependency
  root holds current authority for that path. The inherited class is therefore data-gated, not dead code. Corrected in
  `FINAL_REPORT.md` §5, `P0_CLOSURE_MATRIX.md` and `OWNER_DECISIONS_REQUIRED.md` D7.
- **F2 (MEDIUM) — accepted.** The branch head moved after the code commit; "exactly two changed paths" is only true of the
  implementation commit, not of the live head. The PR body now reports the head, the full 10-path set and the code blobs
  separately.
- **F3 (MEDIUM) — repaired** in PR #144's `PUBLISH_PROCEDURE.md` (diff against `621385b4`, not `origin/main`).
- **F4 (MEDIUM) — repaired.** The `src/**` PR #139 admission proposal was removed from PR #144 and now lives in
  `proposals/` here as documentation, with an explicit statement that it creates no authority.
- **F5 (LOW) — repaired**: `initial_head_sha`/`root_initial_head_sha` corrected to `9715d57f`.
- **F6, F7, F8 (LOW) — recorded/disclosed**; F7's wording was also repaired.
- **F9 (INFO) — disclosed, deliberately not "fixed".** `positive_current_witness()` consumes the prospective expansion
  record like a real Owner witness and `_expansion_authorizes()` never inspects `authenticated_owner_witness_present`.
  The record type `OWNER_AUTHORIZED_ROOT_EXPANSION` therefore overstates what has occurred at machine level, even though
  the packet states the truth in prose. Tightening the verifier is an Owner architecture decision (D2), not a unilateral
  change available to this Goal; the Owner's merge remains the only authorizing act.
