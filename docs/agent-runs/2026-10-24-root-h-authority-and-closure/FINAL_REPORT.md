# FINAL REPORT — Root-H Authority Resolution, Security Convergence, Gate-3 Source Admission

- Goal: `VIP-20261024-ROOT-H-AUTHORITY-AND-FINAL-CLOSURE`
- Instance: `VIP-RootH-Authority-and-Closure`
- Executed: 2026-10-24
- Executor: DeepSeek Root Orchestrator, DeepSeek v4.1 Flash, LOW reasoning
- Canonical main at start and end: `17edacbe64983ae284f09a8386377200bf538ec3`
- Administrative bootstrap ref BEFORE: `621385b48d55e3dde9e5d823d7fdb07afffdd8c1`
- Administrative bootstrap ref AFTER: `621385b48d55e3dde9e5d823d7fdb07afffdd8c1` (**unchanged — no administrative publication by the agent**)

## Overall disposition

**IMPLEMENTED_AND_PUBLISHED (candidate) + PROPOSED_NOT_PUBLISHED (administrative authority).**
No authority was fabricated, no Owner Witness was created, the bootstrap ref was not written by the agent, and
canonical main was not merged.

| Deliverable | State |
| --- | --- |
| Root-H implementation candidate on GitHub | **IMPLEMENTED_AND_PUBLISHED** — PR #143 (draft) |
| Root-H administrative admission packet | **PROPOSED_NOT_PUBLISHED** — PR #144 (draft), targets the bootstrap branch, Owner merge required |
| Effective Root-H source-write grant | **BLOCKED_OWNER_AUTHORITY** |
| Live cryptographic Owner Witness | **BLOCKED_SECURITY_DESIGN** (explicitly out of scope for this Goal) |
| PR #139 Gate-3 source admission | **BLOCKED_OWNER_AUTHORITY** — verdict DENY, exact mechanism proposed |
| Ruleset `protect-portfolio-trust-bootstrap` | **DISABLED** — Owner must re-enable |

## 1. What was actually built

PR #143 publishes the real Root-H product code and tests, not documentation:

- `scripts/verify-workspace.sh` — blob `9510ccbe7f27d58bccd0549250f179ac4f11d33b`
- `tests/scripts/test_verify_workspace_source_authorization.py` — blob `f7b48f26bfa02fc652ede96b2da5660865cb44b5`
- head `4ae2acf49d2d93d6fd9f47e9dd945943c049f900`, tree `f7bf8bfae73581f55f4ce8d5ad578a6ec736c7dc`
- diff vs authorized base `9715d57f`: 2 files, +1106 / −429
- diff vs `main`: 6 commits; only the two Root-H surfaces changed

Provenance: the published candidate patch on PR #138, digest
`c02d63f997b418358618ca6c7a199f13984445ac08b5bcac8e709d2f4c19acf2`, was digest-verified and its tree was
confirmed **bit-identical** to frozen candidate `5160bbee` at the pre-repair head `03af04ce8`.

## 2. Real defect found and fixed (test-efficacy)

The frozen candidate test file carried two identical `if __name__ == "__main__":` runner blocks — a stale one
inherited from the PR #131 baseline at line 3589 and the real one at end-of-file. Direct execution therefore stopped
after 162 of 174 tests and exited 0, silently skipping the 12 tests appended after the stale block. The stale block was
removed (`4ae2acf4`); directly executing the module now reports **174/174 passed, exit 0**. No assertion, verifier
behavior, or authorization semantic was changed. The previously reported "174 passed" number was reproducible only
under pytest collection, never under direct execution.

## 3. Administrative authority: what is and is not established

Established by this Goal:

- The current admin ref, its manifest (44 root slots), the authority schemas, the six overlapping Root-H grants, and
  the exact resolver contract were re-read from GitHub and reproduced locally.
- A **mechanically validated** prospective packet was authored (root slot, canonical-main observation pin, task packet,
  additive manifest patch, Owner packet, publish procedure).
- In a throwaway clone (deleted afterwards), pointing the canonical ref at the packet commit makes the resolver emit
  `RESOLVED:root-h-authorized-final-20261024` / `current-write-root=root-h-authorized-final-20261024`, and
  `current_authorized()` returns **True** for exactly the two granted paths and **False** for every control path
  (including `src/vip_fvs/source_snapshot.py`). With the real pre-packet admin ref the same code emits
  `NOT_OBSERVED` / `NONE` and returns **False** for both granted paths. This is the honest A/B proof that the packet
  is correctly scoped and would be sufficient, while nothing is effective today.

NOT established (and not claimed):

- No effective grant. The bootstrap ref is unchanged.
- No authenticated Owner Witness, no signature, no trust anchor, no replay protection.
- No exclusivity over the two paths; six pre-existing Root-H grants remain live.
- The known trust-anchor weakness (a locally rewritten canonical ref can forge `AUTHORIZED_CURRENT`) remains open and
  was **not** used as authority evidence.

## 4. Gate-3 / PR #139

Measured: head `8a6e7a7ba5191f40380205928ed35821983bebe3`, tree `eb03dad3ca9ec46ab6c6d91e39e4c5971d95df53`,
base/merge-base `17edacbe`, 37 changed paths (30 non-docs), source `src/vip_fvs/source_snapshot.py` blob
`946e20314f3868c8f651656289f60befac7eefb1`, 32544 bytes — all re-verified, unchanged from the historical report.

Verdict: **DENY**. The branch is not a manifest root slot; the only record naming the source path is bound to a
different, non-ancestor branch; historical presence does not confer write authority; and the canonical verifier does
not consume `candidate_scoped_source_authorizations` at all. Two exact mechanisms are proposed in PR #144 (branch-scoped
exact-path grant = Mechanism A, no witness needed; head-pinned candidate record = Mechanism B, requires an Owner
witness). Retroactive ratification is labelled `RETROACTIVE_RATIFICATION` and is not implied anywhere.

Syntax-level evidence for the candidate: 27 changed Python files parse with zero syntax errors, 3 changed JSON files
parse with zero errors. Its behavioural test suite was **NOT_OBSERVED** in this environment (no pytest installed;
installing it is permitted ENABLE work but was not performed because PR #139's tests are outside the granted
implementation scope).

## 5. Cross-root contract status

The frozen three-state source vocabulary (`AUTHORIZED_HISTORICAL` / `AUTHORIZED_CURRENT` / `UNAUTHORIZED`, overall
PASS/FAIL) is preserved for everything this candidate added: it introduces no new success class of its own. However, an
independent review caught an imprecision in an earlier draft of this report, now corrected: the **authorized v2 base
branch `9715d57f` (PR #131) already carries a latent fourth class**, `classification = "AUTHORIZED_DEPENDENCY"` at
`scripts/verify-workspace.sh:2395`, assigned when `dependency_authorized()` (`:1102`) returns True. The candidate neither
introduced nor widened it (`git diff 9715d57f HEAD` contains zero `dependency_authorized` changes).
A second independent review refuted an earlier draft's claim that the class is unreachable because "no packet declares
`source_dependency_refs`". That claim was **false and is corrected here**: the packet at
`.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20261022-g1-b17-sample-plan-validation/task-packet.json`
does declare `source_dependency_refs` (for `src/gate1/three_arm_compat.py`, blob `b16a7d4f…`), its branch contains that
exact blob, and its dependency root holds current-write authority for that exact path — so the class is **data-gated**,
not dead code, and would classify such a path as a success instead of listing it as `unauthorized`. It remains
unreachable only for *this* Root-H root, whose own packet declares no dependency refs, and
`manifest.root_h_mutation_base_v2.accepted_mutation_bases` is empty with `no_real_dependency_acceptance_issued: true`.
That makes it an **open finding** requiring an Owner decision, not a settled non-issue: Owner decisions D7 (vocabulary)
and D9 (accepted-dependency admission stays DENY). PR #121 (`AUTHORIZED_CANDIDATE`) and
PR #128 (`AUTHORIZED_DEPENDENCY`) still conflict with the frozen three-state contract; neither was adopted, merged, or
absorbed.

## 6. Hard constraints respected

No canonical-main merge, no merge of any PR, no force push, no hard reset, no `git clean`, no worktree destruction, no
protected ref rewrite, no Owner Witness fabrication, no fake authority record, no historical security-decision
overwrite, no accepted-dependency admission, no production trust activation, no protected media, no model weights, no
provider calls, no real-media editing, no Gate promotion, no silent source-scope expansion.

## 7. Model, reasoning and delegation evidence

- Root model: `deepseek-flash` (DeepSeek v4.1 Flash) — **directly observed** via the runtime agent listing.
- Root reasoning: LOW — **inherited enforced configuration** from the Owner's Goal policy. No environment variable or
  per-agent readback exposes the effective reasoning level, so this is not independently observable.
- Spawned reviewers: two independent subagent lanes. The second (`f539c073-1598-4062-b1b8-68eb1a8c102f`) returned a full
  read-only verification report; the first (`e7fec72f-ee9f-4d79-8b02-40144550464a`) returned no observable result and is
  recorded as NOT_OBSERVED with its work unused. Both inherited the enforced FAIL-LOW session configuration; neither has
  an independently observed per-child model/reasoning readback in this harness.
- No HIGH/MEDIUM/MAX/OFF/automatic-escalation or alternate model was selected at any point.
