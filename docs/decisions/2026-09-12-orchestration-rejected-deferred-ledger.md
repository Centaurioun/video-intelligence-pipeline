# Orchestration Rejected / Deferred Decision Ledger

**Purpose:** durable memory for ideas considered during continuous-parallelism, multi-controller, Superpowers, and custom-skill planning. Rejected ideas remain recorded so future sessions do not repeatedly rediscover and debate the same paths without new evidence.

| ID | Idea | Status | Reason | Reconsideration trigger |
|---|---|---|---|---|
| O01 | Always keep exactly 24 children active | REJECTED | optimizes visible count, not useful throughput; encourages duplicate work | only if future harness semantics make idle seats directly costly and duplicate work can still be excluded |
| O02 | Increase one Codex session immediately to ~50 children | DEFERRED | integration, host resource, and session-level contention are unmeasured; multiple controllers provide safer aggregate scaling | telemetry shows one-session child scarcity is the dominant bottleneck and integration/resources remain healthy |
| O03 | Start four controllers and ~48+ children on the first experiment | DEFERRED | too many variables; failure diagnosis and rollback would be ambiguous | two-controller pilot meets success criteria, then three-controller stage also remains healthy |
| O04 | Allow every controller to push/merge canonical `main` | REJECTED | canonical race, semantic conflicts, stale tests, and contradictory ownership | none unless repository integration architecture is redesigned and formally re-approved |
| O05 | Treat branch separation alone as semantic isolation | REJECTED | disjoint files may still consume changed shared interfaces | never; dependency paths/shared-contract epochs remain required |
| O06 | Split one shared source file among many concurrent writers | REJECTED | merge conflict/rework overwhelms parallelism benefit | only after source architecture itself is explicitly refactored into independent ownership units |
| O07 | Coarse waves must finish entirely before new work starts | REJECTED as default | creates barrier idle time; rolling frontier is preferred | retain only for true ALL_OF/certification/shared-contract barriers |
| O08 | No barriers at all | REJECTED | final certification and some all-of dependencies require an immutable state | never; barriers are exceptional but necessary |
| O09 | Use `subagent-driven-development` as the top-level multi-writer controller scheduler | REJECTED | current skill explicitly serializes implementers | reconsider only if the upstream skill changes or a project-specific approved variant is pressure-tested |
| O10 | Ignore SDD and Superpowers entirely to maximize speed | REJECTED | loses proven task briefs, TDD/review/debug/verification discipline | none; route skills by trigger instead |
| O11 | Invoke brainstorming before every task | REJECTED | reopens approved decisions and adds serial design ceremony | use only on new architecture/interface/ambiguous behavior triggers |
| O12 | Create one custom skill per gate | REJECTED for now | gate facts are project-specific, volatile, and better expressed in playbooks/tasks; every skill needs TDD-style testing | a gate yields a genuinely reusable technique beyond this repository |
| O13 | Immediately rewrite the existing local `video-intel-orchestrator` skill | DEFERRED | live untracked contents have not been inspected/evaluated in current state | Issue #12 terminal; live skill snapshot + plugin-eval + baseline pressure tests complete |
| O14 | Create a new `rolling-frontier-controller` skill now | DEFERRED | writing-skills requires observed baseline failure before authoring | pressure scenarios show recurring failure that project instructions/scripts do not solve reliably |
| O15 | Store all project orchestration logic only in a skill | REJECTED | skills are discovery/process aids, not substitute for versioned project state and exact task contracts | none |
| O16 | Let controllers modify shared contracts independently and reconcile at merge time | REJECTED | semantic drift may not produce textual conflicts | none; one owner/epoch per shared contract |
| O17 | Auto-rebase/cherry-pick stale candidates when Git shows no conflict | REJECTED | dependency surfaces may have changed semantically | only after stale-base dependency/epoch validation passes |
| O18 | Gate completion must be strictly serial G0→G1→G2→G3 | REJECTED as project scheduling default | reversible preparation can overlap; Gate 3 is partly independent of archive scale | outcome-dependent execution remains serial where architecture requires it |
| O19 | Run outcome-gated Gate 1/2 work early to keep agents busy | REJECTED | violates evidence/promotion rules | only after prerequisite evidence + explicit authorization |
| O20 | Use percentages such as “85% complete” as machine execution dependencies | REJECTED | too ambiguous | use maturity states M0–M5 plus explicit task statuses |
| O21 | Treat child/controller report text as proof of completion | REJECTED | verification skill requires fresh evidence; agent claims can be wrong | never |
| O22 | Let review feedback automatically trigger fixes | REJECTED | reviewer may conflict with spec/context; receiving-code-review requires technical verification | never |
| O23 | Unlimited reviewer→fix→review loops | REJECTED | destroys throughput and can chase diminishing returns | new user authorization may raise a bounded remediation budget for a specific high-risk task |
| O24 | One giant project-wide prompt containing every gate's implementation detail | REJECTED | excessive context, poor ownership, hard recovery, low task focus | maintain controller goals + task files + shared contracts instead |
| O25 | Keep detailed child reasoning only in chat | REJECTED | context compaction/session loss destroys project memory | never; durable repo receipts/memos required |
| O26 | Use a normal movable branch as the only pre-experiment backup | REJECTED | branch ref can move/delete and does not protect against local/repo loss | use exact SHA + freeze tag + verified off-repo bundle + digest manifest |
| O27 | Take the final backup now while Issue #12 is still changing main | REJECTED | backup should freeze the exact stable state immediately before the multi-controller experiment | do after Issue #12 terminal and reconciliation, immediately before pilot |
| O28 | Assume Codex per-session concurrency configuration proves aggregate account capacity | REJECTED | config exposes session limits, not guaranteed total useful capacity/service behavior | measure pilot and expand adaptively |
| O29 | Add infrastructure/daemon solely to implement the concurrency governor | DEFERRED / YAGNI | a ledger/process contract is sufficient initially | measured coordination failures show a software scheduler is necessary |
| O30 | Merge planning branch into main while the running Codex task is active | REJECTED | could disturb current task's synchronized assumptions | reconcile after Issue #12 terminal |

## Rule for future entries

Never delete a row because the preferred design changed. Add a new row or mark an old row `SUPERSEDED` with a pointer to the replacing decision. Reconsider a rejected/deferred item only when its stated trigger is actually observed.
