# Adversarial review findings and dispositions — 2026-10-24

Two independent read-only reviewers examined this packet and PR #143. Every finding is recorded here with its
disposition. None of these findings blocks the Owner's merge decision; several were repaired before this packet was
re-published.

| ID | Severity | Finding | Disposition |
| --- | --- | --- | --- |
| F1 | MEDIUM-HIGH | The claim "no `.orchestration` packet declares `source_dependency_refs`" was **false**. `goals/goal-20261022-g1-b17-sample-plan-validation/task-packet.json` declares refs for `src/gate1/three_arm_compat.py` (blob `b16a7d4f…`), whose branch and dependency root satisfy the inherited `AUTHORIZED_DEPENDENCY` preconditions. The class is data-gated, not dead code. | **Accepted and repaired** in PR #143 (`FINAL_REPORT.md` §5, `P0_CLOSURE_MATRIX.md`, `INDEPENDENT_REVIEW.md`). Owner decision D7 now describes the class as reachable for a packet that declares refs, not as unreachable. |
| F2 | MEDIUM | PR #143's branch head moved during review, so "exactly two changed paths" was true only of the implementation commit, not of the live head (10 paths: 2 code + 8 reports). | **Accepted**; PR #143 body now states the head, the path count, and the code blobs separately. |
| F3 | MEDIUM | `PUBLISH_PROCEDURE.md` step 1 diffed against `origin/main`, which reports the whole bootstrap divergence (441 files, ±25k lines) instead of this packet. | **Repaired**: the step now diffs `621385b4…HEAD` and expects 6 files, 0 deletions. |
| F4 | MEDIUM | This PR bundled `authority/proposed-not-effective/pr139-source-snapshot-admission-proposal.json`, a 30-path `src/**` admission proposal with `requires_owner_signature_or_witness: false`, inside the PR that states it authorizes no `src/**`. Inert (no manifest reference) but confusing and easy to over-read. | **Removed from this PR.** The proposal and its witness template now live in PR #143 under `docs/agent-runs/2026-10-24-root-h-authority-and-closure/proposals/` as clearly-labelled documentation, not administrative authority. |
| F5 | LOW | Task packet `initial_head_sha` / `root_initial_head_sha` said `17edacbe` (the root base) instead of `9715d57f` (the branch's actual initial head, PR #131's head). | **Repaired** in the task packet and in the manifest slot. |
| F6 | LOW | "Six pre-existing Root-H grants" was imprecise: six slots grant both paths, but only five are Root-H-named, and `root-o-source-auth-contract-ordinal-remediation` also grants the test path. | **Recorded** here; the packet claims no exclusivity and revokes nothing, so the imprecision is documentary. |
| F7 | LOW | `OWNER_APPROVAL_PACKET.md` §1 said "no existing record is edited" while `manifest.json` is edited. | **Repaired** wording: only `manifest.json` is modified, additively, 0 deletions. |
| F8 | LOW | The writer identity is a DSH session UUID, not an authenticated identity. | **Accepted and disclosed**: no identity was invented; the schema cannot authenticate it. |
| F9 | INFO | The record carries `record_type: OWNER_AUTHORIZED_ROOT_EXPANSION` and is consumed by `positive_current_witness()` as a positive witness, while `authenticated_owner_witness_present: false`; `_expansion_authorizes()` never inspects that flag, so the verifier cannot distinguish a real Owner witness from a self-declared prospective proposal. The only gate is the Owner's merge. | **Disclosed, not "fixed"**: changing the verifier to inspect that flag is an Owner architecture decision (D2), not something this packet may do unilaterally. |

## What merging this packet still does not do

No `src/**` write authority, no Gate promotion, no accepted-dependency acceptance record, no production Owner trust
activation, no admission of PR #139, no authenticated Owner witness.
