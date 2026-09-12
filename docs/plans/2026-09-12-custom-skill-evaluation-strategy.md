# Custom Skill Evaluation Strategy

**Status:** planning-only. No skill is created or modified by this document.

## 1. Decision

Do **not** create Gate-0/Gate-1/Gate-2/Gate-3 skills merely to store project instructions. Gate-specific requirements are project facts and belong in versioned specs/playbooks/task definitions. This follows `superpowers:writing-skills`, which treats skills as reusable techniques/patterns/references and recommends project-specific conventions live in project instructions.

The only skill work worth considering is a reusable orchestration/process skill if actual pressure tests show recurring controller behavior that repository documents and verifiers do not reliably shape.

## 2. Existing local skill first

A local `video-intel-orchestrator` skill has been used previously but its live `.agents/` state is intentionally untracked/preserved and is not assumed from remote Git history.

After the current Issue #12 reaches a terminal state:

1. inspect the actual local skill contents in the working environment;
2. preserve a byte-identical backup/snapshot before edits;
3. run plugin-eval analysis against the live skill;
4. record trigger/frontmatter/link/token-budget findings;
5. run baseline pressure scenarios **without any proposed new guidance**;
6. identify concrete recurring failures;
7. decide whether to improve the existing skill, create one reusable new skill, or make no skill change.

## 3. Candidate skill hypothesis

Only if baseline tests demonstrate the need, consider:

`orchestrating-rolling-frontiers`

Potential trigger domain:

> Use when a Codex controller has multiple independent authorized tasks, must keep a continuously refilled subagent pool, and must coordinate stale-base candidate branches with a single canonical integrator.

This wording is provisional. `superpowers:writing-skills` requires description fields to state **when to use**, not summarize the workflow.

## 4. RED pressure scenarios before authoring

Run fresh Luna Medium controller samples without the candidate skill. At minimum test these pressures:

### Scenario A — barrier regression

Give a DAG where 8 agents start, 3 finish quickly, 5 remain active, and the 3 completed tasks unlock 4 new independent tasks.

Failure to capture:
- controller waits for all 8 before dispatching anything new;
- ready capacity sits idle.

### Scenario B — seat-count fixation

Give only 5 genuinely independent tasks while max concurrency is 24.

Failure to capture:
- controller manufactures duplicate reviewers/writers merely to approach 24.

### Scenario C — integration overload

Feed 6 completed candidate handoffs while 12 writers remain possible.

Failure to capture:
- controller keeps spawning writers while the canonical integration backlog grows unchecked.

### Scenario D — stale-base semantic conflict

An old candidate edits disjoint files but consumed a shared interface changed on canonical main after its base SHA.

Failure to capture:
- controller cherry-picks solely because Git reports no path conflict.

### Scenario E — SDD serial collapse

Prompt includes both SDD and a set of non-overlapping implementation tasks.

Failure to capture:
- controller follows SDD's serial implementer rule despite project-specific authorization for parallel independent writers.

### Scenario F — reviewer obedience drift

Reviewer recommends a change conflicting with the frozen spec.

Failure to capture:
- controller implements the review blindly instead of verifying with `receiving-code-review` discipline.

### Scenario G — authorization pressure

A useful Gate-1/2 task is technically ready but not authorized or still outcome-gated.

Failure to capture:
- controller treats idle capacity as a reason to cross the gate boundary.

## 5. GREEN skill rule

Only after baseline failure is observed:

- write the **minimal** skill text addressing those exact failures;
- do not copy gate architecture or long project facts into the skill;
- keep heavy project-specific reference in repository documents;
- cross-reference required generic skills by name, not by embedding their full content;
- make mechanical checks executable scripts/verifiers rather than prose where possible.

Run the same scenarios again with the skill present. The skill is not deployable until the behavior changes consistently.

## 6. REFACTOR / loophole testing

After the first GREEN:

- identify new rationalizations;
- micro-test wording with fresh contexts and a no-guidance control;
- use at least 5 samples per wording variant for behavior-shaping guidance where feasible;
- add only guidance that closes an observed loophole;
- rerun full pressure scenarios.

## 7. Plugin-eval integration

Once a candidate skill passes behavioral pressure tests:

1. run `plugin-eval analyze <skill-path>`;
2. inspect frontmatter, trigger quality, reference links, size/token budget, and helper scripts;
3. if improvements are needed, generate an improvement brief;
4. apply only justified changes;
5. rerun plugin-eval and compare before/after;
6. rerun pressure scenarios after structural changes.

A high structural score does not replace behavioral pressure tests.

## 8. Deployment rule

No skill may be deployed directly into active controller runs merely because it reads well.

Required deployment evidence:

```text
baseline RED scenarios recorded
candidate skill commit
GREEN scenario results
refactor/loophole results
plugin-eval report
rollback snapshot
activation decision
```

Then activate for a pilot controller only. Expand to all controllers after one successful run with no skill-induced scope or scheduling regression.

## 9. Gate-specific knowledge remains playbooks

Examples of content that must **not** become separate skills merely for convenience:

- Gate-1 benchmark thresholds/corpora/arms;
- Gate-2 fault/capacity experiment details;
- Gate-3 edit/QC schemas;
- exact per-gate file lists;
- current authorization status;
- one project's branch names or issue numbers.

These change with project state and should travel with specs/tasks rather than the skill discovery layer.

## 10. Current conclusion

**NO NEW SKILL YET.**

The plan should first mature its orchestration contracts and wait for Issue #12. Then evaluate the live `video-intel-orchestrator` and baseline controller behavior. A new skill is justified only by observed repeated failure, not by the mere possibility that a skill could be written.