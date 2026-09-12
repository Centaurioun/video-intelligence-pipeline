# Agent Run Records

This directory is the durable coordination surface for substantial multi-agent
Codex work governed by `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`.

For each orchestrated task, the main agent creates:

```text
docs/agent-runs/<run_id>/ledger.md
docs/agent-runs/<run_id>/lanes/<lane_id>.md
```

The main agent owns `ledger.md`. Each child owns only its unique lane memo and
explicitly assigned lane artifacts. Completed children return compact pointers to
these files/SHAs rather than pasting full findings into the main conversation.

Lane records may contain concise findings, evidence references, commands/results,
change summaries, blockers, and integration recommendations. Do not store secrets,
credentials, model weights, large media, caches, or raw hidden reasoning.

A lane branch/worktree may be deleted only after its required evidence and final
disposition are durably recorded. See the protocol for the complete lifecycle.
