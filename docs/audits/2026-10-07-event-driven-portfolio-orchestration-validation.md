# Event-Driven Portfolio Orchestration — RED/GREEN/REFACTOR Validation

**Date:** 2026-10-07  
**Status:** live-pattern validation complete; reusable skill source created; global runtime installation remains a separate deployment step.

## RED — observed failure pattern

Before the event-driven portfolio pattern stabilized, execution showed two recurring coordination failures:

1. user-visible micro side quests required the owner to copy/paste terminal results into the next controller;
2. dependency watchers ran on approximately five-minute intervals and consumed tools/context even when no state transition occurred.

Observed consequences:

- unnecessary token/context rebilling;
- controller UI clutter;
- repeated WAITING turns;
- manual relay latency;
- confusion over which side quest should receive the next instruction.

This is real production-session baseline evidence, not a hypothetical test.

## GREEN — observed successful pattern

The later portfolio flow demonstrated the desired behavior without owner relay:

- Portfolio published authority `e969d430284422a322778888c64d36ad40aa17ca`.
- Area-E completed H3-E05 v1.0.1 requalification and published controller head `0d24ffba0d939c9ab7ee0187b9e29e5fdb49dcd7`.
- Source-authority admin advanced to `8bd7db6c03e0f65e8c6bae9386a673f0022d2431`.
- Portfolio directly instructed/resumed Area-G after the durable transition.
- Area-G fresh-fetched authority, refreshed G01, repaired a review finding, re-reviewed/reverified, and began G02 Gen2 preflight without owner copy/paste.
- Area-G durable checkpoint advanced to `1e109556a715c6bbde13804055fbe7a8a537df76`.

The pattern therefore satisfied the core behavioral requirement:

> a durable upstream state transition caused downstream controller work to resume without the owner acting as the transport layer.

## REFACTOR — loopholes discovered

### Historical watcher metadata can lie

Area-G durable state still contains fields such as:

- `watch_automation_id`;
- `watch_interval: every_5_minutes`;
- historical watcher health timestamps.

The owner had already removed the runtime scheduler.

Therefore:

- watcher metadata is not runtime authority;
- stale watcher fields must never recreate polling;
- future state should distinguish durable dependency status from ephemeral wake mechanics.

### Git is not the notification bus

Git is correct for durable truth but inefficient as a recurring notification channel.

The refined rule is:

**Messages wake; Git proves.**

A runtime event or direct follow-up triggers a controller turn. The receiving controller then fresh-fetches Git before acting.

### A long-lived controller is logical, not continuously busy

`WAITING_EXTERNAL_DEPENDENCY` means the Goal remains logically open. It does not require a CPU/token-consuming watcher.

## Skill deployment note

The reusable skill source is stored at:

`skills/event-driven-portfolio-orchestration/SKILL.md`

The current live RED/GREEN evidence validates the underlying pattern. Before installing the skill globally into a runtime skills directory, run at least one fresh-context pressure test in that runtime to confirm it does not regress into polling or owner relay.

## Acceptance criteria captured by the new protocol

- no recurring polling scheduler by default;
- no human relay for ordinary controller handoffs;
- fresh Git verification on every wake;
- direct resume/spawn when runtime supports it;
- single global authority writer;
- bounded owner escalation;
- durable recovery independent of chat history.
