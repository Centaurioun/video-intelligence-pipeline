# Research Notes — Codex Multi-Agent Configuration and Agent Skills

**Status:** research record for future orchestration planning.  
**Date:** 2026-09-12  
**Branch:** `planning/superpowers-orchestration-v2`

This file preserves source-derived observations used by the orchestration design. It is not execution authorization and does not replace runtime verification.

---

## 1. Codex multi-agent configuration surface

Primary current source inspected:

- OpenAI Codex repository config schema: `https://github.com/openai/codex/blob/main/codex-rs/core/config.schema.json`

The current schema exposes under `[agents]`:

- `enabled`
- `default_subagent_model`
- `default_subagent_reasoning_effort`
- `max_concurrent_threads_per_session`
- `max_depth` (documented as V1-only / ignored by V2 in the schema description)

It also exposes a `features.multi_agent_v2` configuration object with fields including:

- `enabled`
- `expose_spawn_agent_model_overrides`
- `hide_spawn_agent_metadata`
- `max_concurrent_threads_per_session`
- wait-related settings
- subagent developer/use-hint fields

### Planning implication

The repository can legitimately plan around a configurable per-session multi-agent ceiling and explicit default subagent model/reasoning policy.

However, configuration syntax alone is **not evidence of effective runtime capacity**. The multi-controller plan therefore requires a read-only capacity characterization before changing limits.

---

## 2. Public-documentation ambiguity around Multi-Agent V2 counting

A current open Codex GitHub issue reports ambiguity between the public/global `[agents].max_concurrent_threads_per_session` setting and `features.multi_agent_v2.max_concurrent_threads_per_session`, including different apparent root-thread counting semantics in one tested runtime:

- `https://github.com/openai/codex/issues/40211`

This is an issue report, not an authoritative contract. It is useful only as evidence that an off-by-one/precedence ambiguity may exist in current public documentation.

### Planning implication

Do not hard-code an assumed total child count from config text alone. Before increasing limits:

1. read effective configuration;
2. run a read-only spawn canary;
3. record actual available/active child count;
4. repeat with two concurrent top-level Codex sessions;
5. record throttling or precedence behavior.

The runtime observation becomes the local execution authority for the pilot budget.

---

## 3. Distinguish Codex Desktop/CLI multi-agent config from OpenAI API Agents

Current OpenAI API documentation also exposes reusable Agents with a `multi_agent` configuration and `max_concurrent_subagents`.

Example source:

- `https://developers.openai.com/api/reference/typescript/resources/beta/subresources/agents/methods/create`

This API surface is **not** the same thing as the user's local Codex Desktop/CLI multi-agent configuration.

### Planning implication

Do not use API Agents documentation to infer Codex Desktop thread limits, model inheritance, or controller behavior. The project currently depends on the observed Codex local multi-agent harness.

---

## 4. Agent Skills specification

Primary source:

- `https://agentskills.io/specification`

The current Agent Skills specification defines a skill as a directory containing at minimum `SKILL.md`, with required frontmatter fields:

- `name`
- `description`

Optional content can include:

- `scripts/`
- `references/`
- `assets/`
- optional frontmatter such as `compatibility`, `metadata`, and experimental `allowed-tools`

The standard recommends progressive disclosure:

1. metadata/name/description available for discovery;
2. `SKILL.md` body loaded when activated;
3. supporting resources loaded only when needed.

### Planning implication

If the project eventually creates one reusable orchestration skill, its main `SKILL.md` should remain concise and move large task templates/reference contracts to supporting files. This avoids loading the entire project architecture whenever the skill triggers.

---

## 5. Superpowers writing-skills constraints

Current installed Superpowers `writing-skills` guidance materially limits what should become a skill:

- skills should be reusable techniques/patterns/reference guides;
- one-off/project-specific conventions belong in project instructions;
- mechanical constraints should be automated/validated rather than documented as a skill when possible;
- a new skill requires TDD-style baseline pressure testing before authoring;
- do not create several untested skills in a batch.

### Planning implication

Current disposition:

- Gate-specific skills: not justified.
- Controller task format: repository template/validator, not skill.
- Backup/freeze procedure: script/checklist, not skill.
- Rolling-frontier orchestration: possible reusable skill candidate, pending pressure-test evidence.

---

## 6. Skill description/discovery considerations

Additional Agent Skills source:

- `https://agentskills.io/skill-creation/optimizing-descriptions`

A skill's description is a primary trigger for activation. Over-broad descriptions cause unnecessary activation; under-broad descriptions cause missed use.

### Planning implication

If a rolling-frontier skill is later created, its trigger should describe the **problem condition**, for example:

> Use when coordinating multiple independent implementation/review tasks across isolated Git branches or worktrees where continuous parallel scheduling, stale-base detection, and integration backpressure are required.

Do not summarize the full workflow in the description; keep process details in the body.

---

## 7. Concurrency is multi-dimensional

Research plus project history suggests separate budgets must be measured rather than collapsed into “agent count”:

- remote agent/thread capacity;
- top-level controller capacity;
- candidate writer concurrency;
- local CPU/RAM/IO-heavy process concurrency;
- FFmpeg/test-process concurrency;
- Git/worktree/ref mutation concurrency;
- canonical integration throughput.

### Planning implication

The project should prefer a high number of read-only/review/planning lanes while independently throttling heavy local test/media processes and serialized canonical integration.

---

## 8. Open research questions to resolve during pilot

Do not answer these from documentation alone:

1. What is the actual effective child capacity of one current Codex session with the user's config?
2. Are two simultaneous top-level Codex sessions each granted the same child budget, or is there an account/harness aggregate ceiling?
3. What failure/throttle behavior appears near the ceiling?
4. Does increasing child capacity improve accepted-milestone wall-clock time after local test contention and integration latency are included?
5. How many simultaneous heavy local test/FFmpeg processes can the target machine sustain before p95 runtime materially degrades?
6. Does multi-controller worktree churn cause measurable Git lock/contention failures?
7. How often do controller candidates become stale because a shared contract changed?

These become measured pilot evidence, not assumptions.

---

## 9. Research disposition

The available sources support **planning for configurable multi-agent concurrency and portable skills**, but they do not justify blindly increasing agent count or creating project-specific skills.

The safest high-throughput path remains:

`existing Superpowers + project protocols → two-controller measured pilot → characterize actual capacity → only then raise budgets and decide whether a reusable custom orchestration skill is warranted.`
