---
name: event-driven-portfolio-orchestration
description: Use when coordinating multiple long-lived coding controllers or agents across dependency-gated work where manual relay, recurring polling, duplicated execution, or idle coordination is wasting time or tokens.
---

# Event-Driven Portfolio Orchestration

## Overview

**Core principle: Messages wake; Git proves.**

Use runtime events/direct follow-up to resume work. Use durable Git handoffs to prove state. Do not make the human a message bus and do not use recurring polling as the normal dependency mechanism.

**REQUIRED SUB-SKILL:** Use `dispatching-parallel-agents` for genuinely independent work.  
**REQUIRED SUB-SKILL:** Use `verification-before-completion` for success claims.

## When to Use

Use this pattern when:

- multiple controller/area agents have dependency-gated work;
- one controller must coordinate global authority;
- child completion should unlock another controller automatically;
- five-minute watchers, cron polling, or owner copy/paste relay are appearing;
- durable Git state already exists or can be created.

Do not use it to widen product authority or bypass hard owner gates.

## Core Pattern

1. One **Portfolio Controller** owns global dependency/authority state.
2. Each **Area Controller** owns one area ref/frontier.
3. Area commits a compact handoff and emits a runtime completion event.
4. Portfolio wakes, fresh-fetches Git, validates, updates authority, derives READY work.
5. Portfolio directly resumes/spawns the responsible Area Controller.
6. Receiver fresh-fetches before mutation.
7. Return to the owner only for a true hard boundary.

The human never relays ordinary handoffs.

## Waiting Rule

**No recurring scheduler by default.**

- Useful local work exists -> continue it.
- Known child active -> use the runtime event/mailbox wait primitive.
- Only external dependency remains -> persist `WAITING_EXTERNAL_DEPENDENCY` and yield.
- Direct resume supported -> use follow-up/resume.
- Direct resume unavailable -> surface the runtime limitation; do not invent a polling loop.

In Codex, `wait_agent` is an event subscription. Short-timeout polling wastes calls/context and provides no faster wake-up.

## Durable vs Ephemeral

| Durable Git truth | Ephemeral runtime |
| --- | --- |
| controller/authority ref | thread/agent handle |
| candidate SHA/tree | mailbox event |
| handoff receipt | active slot |
| Problem state | wait state |
| dependency disposition | local queue |

**Runtime handle = wake-up address. Git = memory and evidence.**

## Ownership

- Portfolio: sole global authority writer.
- Area controller: sole area-ref writer.
- Worker: exclusive write domain.
- No sibling controller writes another controller's state.
- No acceptance from prose alone.

## Red Flags

Stop and redesign coordination if you see:

- recurring five-minute Git-ref watcher;
- owner copying one controller result into another;
- repeated short waits/polls;
- one H3 completion terminating a milestone controller;
- duplicate controller instances for the same durable frontier;
- chat history treated as project memory;
- stale watcher metadata treated as runtime truth.

## Quick Verification

Before calling the orchestration healthy, prove:

- downstream work starts without owner relay;
- no recurring polling scheduler is required;
- wake-up is followed by fresh Git validation;
- global authority has one writer;
- duplicate work is prevented;
- hard owner boundaries still fail closed.
