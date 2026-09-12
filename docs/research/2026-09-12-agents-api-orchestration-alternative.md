# Agents API as a Future Portfolio-Orchestration Alternative

**Status:** DEFERRED research note; not part of current execution plan.

## Why considered

The manual multi-Codex design has a practical limitation: several independent Codex App threads do not automatically share one live global scheduler. A Portfolio Integrator can coordinate through GitHub manifests and milestone handoffs, but global child-budget reallocation is naturally milestone-based rather than continuously centralized.

## Current primary-source signal

OpenAI's Agents API (public beta announced 2026-09-10) exposes reusable agents and explicit multi-agent configuration, including a `max_concurrent_subagents` field. OpenAI describes the hosted harness as supporting subagent coordination and long-running agents.

Sources:

- OpenAI, **Introducing the Agents API**: https://openai.com/index/introducing-the-agents-api/
- OpenAI API reference, **Create an agent**: https://developers.openai.com/api/reference/typescript/resources/beta/subresources/agents/methods/create

## Potential benefit

A later programmatic portfolio orchestrator could centrally own:

- global ready frontier;
- controller/subagent capacity allocation;
- event-driven completion handling;
- global resource semaphores;
- portfolio milestone queue;
- metrics collection.

This could implement the user's desired continuous pool more literally than manually launched independent Codex App controllers.

## Why deferred

Do not introduce this now because:

- it creates a new API/tooling dependency unrelated to proving the current execution topology;
- manual Codex controllers already support the user's immediate workflow;
- it could require API/account/billing/security choices that are outside current project authorization;
- the repository should first measure whether the simpler two-controller pilot is already sufficient;
- YAGNI: no need to build an orchestration service before observing a real coordination bottleneck.

## Reconsideration trigger

Revisit only if a successful multi-controller pilot is demonstrably limited by the lack of a live global scheduler rather than by project dependencies, integration throughput, or host resources.

If reconsidered, treat it as a new architectural sub-project requiring `superpowers:brainstorming` and a separate user approval before implementation.
