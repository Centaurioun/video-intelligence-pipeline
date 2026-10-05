# Area Controller Role Sources

These TOML files are **repository-source role profiles** for the Area-Controller Portfolio Orchestration v1 system.

They are not a claim that Codex automatically loads this repository path.

At Main Controller startup:

1. inspect the actual Codex build and multi-agent tool list;
2. inspect the active spawn allowlist and supported custom-agent configuration;
3. map the relevant repository role source to the supported runtime agent configuration;
4. set worker roles to the actual supported Luna model identifier with Medium reasoning;
5. record unsupported fields or routing limitations;
6. do not guess a model slug or silently widen permissions.

The Main Controller itself is Luna High.

Repository role sources remain the versioned policy reference even if runtime installation requires machine-level files such as `~/.codex/agents/*.toml`.

## Roles

- `orchestrator` — Luna High area scheduler/reconciler; no ordinary product writes.
- `explorer` — Luna Medium read-only discovery.
- `implementer` — Luna Medium exclusive bounded writer.
- `verifier` — Luna Medium exact-candidate verifier.
- `reviewer` — Luna Medium independent review.
- `reconciler` — Luna Medium read-only current-state reconciliation.

Nested helpers are read-only by default. Nested writer trees are not part of v1.
