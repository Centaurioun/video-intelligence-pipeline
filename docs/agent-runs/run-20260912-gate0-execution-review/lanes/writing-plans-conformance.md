# Writing-plans conformance review

## Lane identity and authority

- Run/lane: `run-20260912-gate0-execution-review/writing-plans-conformance`
- Assigned question: assess the canonical Gate-0 implementation plan against the current `writing-plans` contract and identify every justified normalization.
- Model/reasoning: `gpt-5.6-luna`, medium (explicit repository policy).
- Repository root/worktree: `/Users/yusuf/.codex/worktrees/ced1/video-intelligence-pipeline`
- Branch state: detached `HEAD` (not `main`); isolated Codex worktree.
- Required base SHA: `d99249c5e386b2c84014e1b7164b0e6661054648`
- Observed starting HEAD: `d99249c5e386b2c84014e1b7164b0e6661054648`
- Write mode: `REVIEW_ONLY`; only this memo is writable.
- Canonical plan is read-only. No production code, tests, fixtures, schemas, media, model, provider, or network work was performed.

## Evidence inspected

- `AGENTS.md` and `docs/INDEX.md`.
- `docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md` (the governing planning task contract; it identifies issue #6, while the assigned execution-review scope names issue #7).
- `docs/plans/2026-09-12-gate0-implementation.md` (canonical plan under review).
- `docs/implementation-spec-v1.1.md` and `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`.
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`, `docs/architecture/CANONICAL_CONTRACTS.md`, and `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`.
- `/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/writing-plans/SKILL.md` (current writing-plans contract).
- `/Users/yusuf/.codex/skills/implementation-planning/SKILL.md` and its `references/plan-template.md` as secondary local planning guidance.
- Prior six-cycle ledger and prior TDD/fixture lane memo under `docs/audits/` and `docs/agent-runs/run-20260912-gate0-plan/`.

The GitHub issue body was not available in the repository checkout, and this review did not use network access per the lane contract. The delegation envelope, governing task contract, and canonical local documents were used as the available issue scope. This is `NOT_OBSERVED`, not a claim about the remote issue body.

## Commands and observed results

1. Isolation/base gate:

   ```text
   git rev-parse --show-toplevel
   /Users/yusuf/.codex/worktrees/ced1/video-intelligence-pipeline
   pwd
   /Users/yusuf/.codex/worktrees/ced1/video-intelligence-pipeline
   git branch --show-current
   [empty: detached HEAD]
   git rev-parse HEAD
   d99249c5e386b2c84014e1b7164b0e6661054648
   git status --short --branch
   ## HEAD (no branch)
   ```

2. Skill discovery found the current contract at:

   ```text
   /Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/writing-plans/SKILL.md
   ```

3. Structural scans:

   ```text
   rg -n '^### T|^## |^### Required' docs/plans/2026-09-12-gate0-implementation.md
   # 11 task cards T00-T11, plus 7 numbered sections; no per-task checkbox steps

   rg -n 'Interfaces|Consumes|Produces|\- \[ \]' docs/plans/2026-09-12-gate0-implementation.md
   # no matches

   rg -n -i 'TBD|TODO|implement later|add appropriate|handle edge|write tests for|similar to task' docs/plans/2026-09-12-gate0-implementation.md
   # no matches
   ```

4. The plan ends at `## 7. Plan-to-spec traceability` (line 203 onward) and contains no dedicated `Self-Review` or `Execution Handoff` section. It does contain useful acceptance, stop, checkpoint, and traceability content.

## Findings

### WP-01 — Required plan header is absent (P1, justified normalization)

The current writing-plans contract requires the document to start with the exact feature-plan header containing `Goal`, `Architecture`, `Tech Stack`, `Spec`, and `Global Constraints`, followed by `---`. The canonical plan starts with `# Gate-0 Implementation Plan` and a status block, then numbered sections. Its content covers much of Goal/Architecture/constraints, but not in the required header form, and it has no explicit Tech Stack section. The planned Python 3.11.9, bwrap launcher, FFmpeg/ffprobe, pytest, canonical JSON, and lockfile are distributed through the body rather than declared as a single tech-stack contract.

Recommended normalization: replace the opening with the required header shape while preserving the existing status/authorization note immediately below the header. Use exact values already present in lines 17–24 and the governing spec. Add an explicit `Spec` path list and a `Global Constraints` block containing the planning-only boundary, local-only/no-provider boundary, source immutability, 13-artifact limit, evidence/status rules, timestamp-domain rule, and no-secret/no-model-weight rule.

### WP-02 — Required per-task file/interface blocks are absent (P1, justified normalization)

The writing-plans contract requires every task to state `Files` and `Interfaces` with exact consumes/produces signatures. The plan has an excellent repository-level ownership table at lines 30–44, but T00–T11 do not repeat task-local `Create/Modify/Test` paths and do not define neighboring interfaces, names, parameter types, return types, artifact records, or failure/exit result shapes. A fresh implementer working from one task cannot reliably implement the task without reading the whole plan and reopening architecture. The task matrix names tests but not the production module path per task in the task card.

Recommended normalization: add to each T00–T11 a `Files` block with exact create/modify/test/fixture/schema paths and an `Interfaces` block. Define concrete public seams at each boundary (for example config loader/digest result, artifact validator, inventory result, sampler input/output, representation record, ranking result, policy/egress event, repeatability projection, and verifier result). Reuse the existing ownership table and normative fields; do not invent new runtime capability or artifact.

### WP-03 — Task cards are not bite-sized writing-plans steps (P1, justified normalization)

The writing-plans contract defines each step as one 2–5 minute action with checkbox syntax: write failing test, run it and record expected failure, minimal implementation, run pass, then commit. The canonical plan compresses each card into prose `RED`, `GREEN`, `REFACTOR`, and `Check` paragraphs. This is useful architecture-level sequencing, but it is not an executable per-step plan under the current contract. In particular, it does not identify the exact failing test invocation and expected failure for each behavior, the minimal implementation action, the post-green command/result, or the commit boundary.

Recommended normalization: retain T00–T11 as component/task headings, but expand every behavior-changing task into checked micro-steps. Each RED step must include the exact matrix command and a concrete expected failure class/message; each GREEN step must name the smallest implementation files and interface; each verification step must include the exact command and expected result; each task must end with a small commit command/title. The existing authoritative matrix at lines 153–166 can supply commands, but its bare `command → same` notation needs the expected RED/GREEN semantics made literal.

### WP-04 — Exact test/fixture/schema paths are incomplete or inconsistent with the plan’s own ownership model (P1, justified normalization)

The plan gives broad directory ownership and matrix paths, but the fixture/oracle catalog is only a list of IDs and required contents. It does not name exact fixture files, catalog file, golden oracle paths, fake-seam paths, or schema filenames. The prior TDD lane proposed concrete paths such as `tests/gate0/fixtures/catalog.json`, `tests/gate0/fixtures/golden/*.json`, `tests/gate0/fakes/`, and focused test files, but the canonical plan instead uses a different and partly unspecified layout (`tests/gate0/oracles/`, `tests/gate0/media/`, and matrix files). This leaves two materially different implementation layouts possible.

Recommended normalization: choose one exact fixture/test/schema map and repeat it in the task cards. At minimum name the machine-readable catalog, each golden oracle family, fake seam modules, tiny media smoke fixture, schema directory/file naming, and every test file. Preserve the current ownership intent and make the matrix paths and task cards identical.

### WP-05 — No dedicated self-review record/checklist (P2, justified normalization)

The writing-plans contract requires a post-plan self-review covering spec coverage, placeholder scan, and type consistency, with inline fixes for gaps. The canonical plan has a `Plan-to-spec traceability` paragraph, but it does not record the three required checks, their results, or any type/interface consistency review. The separate six-cycle ledger and red-team history are valuable but are not a substitute for the current writing-plans self-review because they predate this execution-review conformance pass and do not inspect the mandatory writing-plans mechanics.

Recommended normalization: add a `## Self-Review` section with (1) a requirement-to-task map covering every spec section/annex, (2) a literal red-flag scan result, and (3) an interface/type/name consistency result. Record any corrections made. Keep runtime claims `NOT_OBSERVED`.

### WP-06 — Execution handoff is not expressed in the required form (P2, justified normalization)

The writing-plans contract requires the saved-plan handoff to offer subagent-driven versus inline execution, naming the required execution sub-skill for each option. The canonical plan has implementation checkpoint strategy and repeatedly states that implementation needs separate approval, but does not include the required handoff text or options. Because repository AGENTS rules constrain child agents to Luna Medium and isolated lanes, the handoff should also state that any later subagent-driven execution must preserve those repository rules and that no execution is authorized by the plan itself.

Recommended normalization: add a final `## Execution Handoff` section using the contract’s two-option wording, adapted to repository policy. The handoff must remain informational/conditional: no child dispatch, code, tests, media, model, provider, or push is authorized by adding the section.

### WP-07 — Plan location is a documented repository override, not a defect (P3 / disposition: accept as-is)

The writing-plans default save path is `docs/superpowers/plans/YYYY-MM-DD-<feature-name>.md`, but the repository task contract explicitly requires the normal convention `docs/plans/YYYY-MM-DD-<feature>.md`, and the existing canonical plan is at `docs/plans/2026-09-12-gate0-implementation.md`. This is an explicit user/repository location override and should not be moved as part of conformance normalization.

### WP-08 — Scope should be split or explicitly justified (P2, justified normalization)

The writing-plans contract says multiple independent subsystems should be broken into separate plans during brainstorming. The Gate-0 plan intentionally spans configuration, schemas, inventory, labels, temporal extraction, representations, ranking, evaluation, lifecycle/security, repeatability, and end-to-end acceptance. The repository planning contract and prior reviews deliberately treat this as one bounded Gate-0 handoff, so splitting it now could lose the approved cross-stage artifact and policy contracts. The plan should therefore add a short explicit scope rationale: one plan is retained because the 13-artifact, stage-order, no-egress, and repeatability contracts are cross-cutting and must be reviewed together; T00–T11 remain independently testable implementation units.

### WP-09 — “No placeholders” is mostly satisfied, but several vague planning phrases should be normalized (P2, justified normalization)

The literal banned-token scan found no `TBD`, `TODO`, “implement later,” “add appropriate,” “handle edge cases,” or “write tests for the above.” However, the plan still uses phrases that weaken executor specificity: “planned paths” (line 30), “future implementation” (lines 7 and 142), “Representative commands” (line 130), “if needed” in the fixture requirement (line 126), and “once the specification receives approval” framing. Most are valid authorization/status language, not placeholders. Normalize only the operationally vague ones: rename “Representative commands” to “Non-authoritative orientation commands” or remove it because the exact matrix follows; make the tiny media fixture mandatory without “if needed”; and label “planned paths” as the exact post-approval path map. Do not remove future/approval language because it is a required safety boundary.

### WP-10 — Issue identifier/provenance needs a local execution-review anchor (P2, justified normalization)

The governing local planning task says issue #6, while this delegated review envelope identifies issue #7. The plan itself does not name an issue. Since the remote issue body was not available under the no-network review boundary, the canonical plan should not guess at issue text. Recommended normalization is a short provenance line naming the local governing task and execution-review issue identifier as supplied by the main run, plus `NOT_OBSERVED` for unavailable remote issue body. This prevents future reviewers from treating the plan as silently belonging to the earlier planning issue.

## Positive conformance evidence

- The plan is in the repository-approved `docs/plans/` location and has a clear title.
- It states the planning-only/non-execution boundary prominently and repeatedly.
- It contains an exact repository surface/ownership table, dependency order T00–T11, concrete artifact inventory, policy/provenance/egress/retention obligations, temporal/ranking rules, fixture requirements, stop conditions, acceptance criteria, checkpoint strategy, and traceability.
- Every T00–T11 has a RED/GREEN/REFACTOR concept and a test/check reference; the matrix supplies exact test/verifier commands for all tasks.
- The plan explicitly avoids new architecture, later gates, provider/cloud use, source mutation, semantic-to-frame claims, and secret-bearing artifacts.
- No literal banned placeholder token was found in the plan.

## NOT_OBSERVED / blockers

- Remote GitHub issue #7 body and comments: `NOT_OBSERVED` because network was prohibited for this lane.
- Whether the main agent’s execution-review issue expects the plan itself to remain unchanged versus a normalization patch: `NOT_OBSERVED`; this review recommends the bounded changes above.
- Runtime behavior, test results, fixture hashes, schema validation, verifier behavior, bwrap availability, and provider/network behavior: all `NOT_OBSERVED` and outside scope.
- No blocker to producing this review memo. Canonical plan conformance is `NEEDS_WORK` until WP-01–WP-06 and WP-08–WP-10 are dispositioned; WP-07 is accepted as-is.

## Recommended disposition

`NEEDS_WORK` for strict conformance to the current `writing-plans` skill. The Gate-0 content and architecture boundary are strong and should be preserved. Apply a documentation-only normalization pass that adds the mandatory header/global constraints, exact per-task file/interface blocks, checkbox micro-steps with literal RED/GREEN commands and expected outcomes, exact fixture/schema map, self-review record, scope rationale, and execution handoff. Do not add capabilities, production files, tests, fixtures, dependencies, or runtime claims.

## Final handoff envelope

STATUS: COMPLETE
RUN/LANE: run-20260912-gate0-execution-review/writing-plans-conformance
BRANCH: detached HEAD at `d99249c5e386b2c84014e1b7164b0e6661054648`
BASE_SHA: d99249c5e386b2c84014e1b7164b0e6661054648
HEAD_SHA: e3ffb7ea871a9529e33dad21f97ff46f103d7471 (memo creation commit)
MEMO: docs/agent-runs/run-20260912-gate0-execution-review/lanes/writing-plans-conformance.md
MEMO_COMMIT: e3ffb7ea871a9529e33dad21f97ff46f103d7471
CHANGED_PATHS: memo only
VERDICT: NEEDS_WORK for strict current writing-plans conformance; preserve the substantive Gate-0 plan and apply WP-01–WP-06 and WP-08–WP-10.
BLOCKERS: remote issue #7 body not locally available; no blocker to memo completion
DETAILS_PERSISTED: YES
