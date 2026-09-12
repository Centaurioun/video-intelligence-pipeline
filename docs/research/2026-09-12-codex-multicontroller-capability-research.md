# Codex Multi-Controller Capability Research — 2026-09-12

**Status:** planning evidence only. Runtime behavior must still be verified on the user's actual Codex build/session before activation.

## Question

Can the project safely increase wall-clock parallelism by running multiple top-level Codex instances, each with its own subagent pool, rather than relying on one controller's subagent ceiling?

## Current primary-source evidence

### OpenAI Codex product guidance

OpenAI's Codex materials explicitly describe the Codex app as a command center for multiple agents, parallel work, and built-in worktree isolation. This supports the high-level premise that multiple agent threads can be active concurrently on the same project when isolated correctly.

Sources:

- OpenAI, **Introducing the Codex app**: https://openai.com/index/introducing-the-codex-app/
- OpenAI, **Codex**: https://openai.com/codex/

### Current open-source Codex configuration schema

The current `openai/codex` configuration schema exposes:

- `[agents].default_subagent_model`
- `[agents].default_subagent_reasoning_effort`
- `[agents].max_concurrent_threads_per_session`

and current Multi-Agent V2 configuration has its own concurrency behavior/precedence. The schema confirms configurability; it does **not** prove that any arbitrary number will be effective or beneficial on the user's machine/account.

Source:

- `openai/codex` current config schema: https://github.com/openai/codex/blob/main/codex-rs/core/config.schema.json

### Codex/Superpowers runtime guidance

Current Superpowers Codex reference guidance says:

- trust the actual spawn/tool surface over stale tables;
- isolated `fork_turns="none"` children are the context-hygiene default;
- V2 may evict completed children automatically rather than requiring explicit close;
- model/reasoning should be deliberately set/verified;
- short polling is counterproductive; bounded event waits are preferred.

This is compatible with a rolling-frontier scheduler but means project process language must be conditional on the active multi-agent backend rather than hard-coded to one historical lifecycle.

## What is NOT established

The sources do **not** establish any of the following as safe assumptions:

- that 24 spawned children is always effective in the user's current Codex App build;
- that two sessions configured for 24 each yield 48 usable concurrent children without account/session/global throttling;
- that four sessions can sustain ~96 children;
- that increasing configured concurrency decreases wall-clock time;
- that all children can run CPU/FFmpeg/Python-heavy test workloads concurrently without host contention;
- that per-session concurrency semantics/counting remain stable across future Multi-Agent V2 builds.

## Planning conclusion

Treat concurrency as an experimentally calibrated resource rather than a constant.

Required activation sequence:

1. freeze and back up the post-Issue-12 repository;
2. verify actual Codex App/CLI build and effective multi-agent mode;
3. verify effective child model/reasoning and concurrency settings in a fresh task;
4. run a two-controller bounded pilot with 16–24 total useful children;
5. measure ready-work saturation, throttling, test contention, stale-base rework, and integration latency;
6. raise to ~32–36 only if the pilot produces net wall-clock improvement;
7. raise toward ~48 only if the next level remains stable and enough independent ready work exists;
8. never raise to 50/96 merely because a config accepts the number.

## Additional resource-isolation finding

Git worktrees isolate repository files, but they do **not** isolate all resources. Multi-controller execution also needs explicit claims/leases for:

- output/run directories;
- temporary directories;
- fixed TCP ports, if any;
- shared caches;
- repository-local virtual environments/toolchains;
- CPU/RAM/IO-heavy test slots;
- FFmpeg-heavy test/extraction slots;
- any singleton external/local service used later.

Therefore each controller/task packet should declare both **path ownership** and **resource claims**. A controller may be Git-safe while still racing another controller through a shared output directory or exhausting the same machine.

## Rejected inference

`max_concurrent_threads_per_session` being configurable is **not** evidence that a larger configured number should be used. Capacity must be observed in the exact environment and compared against accepted-work throughput, not active-thread count.
