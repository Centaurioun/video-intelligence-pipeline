---
title: Keep shared runtime resolution safe for synthetic-only commands
author: Centaurioun
date: 2026-11-15
branch: codex/multi-video-semantic-workflow-20261115
id: l-814100c4
scope: repo
status: active
src: agent
---

## Decided
Synthetic-only CLI commands should not require real-model parser fields merely because they share a runtime resolver with real commands.

## Tried and ruled out
The multi-source indexing integration initially raised AttributeError before indexing because the resolver read model-root, model-identity, revision, and weights arguments directly, while the synthetic-only command intentionally had no such options. Adding fake real-model CLI options would blur the security boundary and was unnecessary.

## Watch out
When adding a synthetic-only CLI route, run its real module entrypoint in a fresh process with the actual parser namespace. Unit dispatch tests alone can miss missing optional attributes.

In the code: `_product_runtime` uses `getattr(..., None)` for optional real-model values in fake mode; the generated three-video integration invokes `python -m vip_fvs.cli index-multi` with synthetic admission files.
