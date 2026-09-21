# REAL-SOURCE FVS ACCEPTANCE — MAX-PARALLEL FRESH-CODEX BOOTSTRAP

**Status:** PREPARE_ACCEPTANCE_OWNER_GATE_PENDING  
**Executor:** fresh Codex orchestrator  
**Execution branch:** `integration/real-source-fvs-integration-v1`  
**Verified terminal HEAD:** `63551cd23bf507338256f3af8f01435fa8757769`  
**Verified product HEAD:** `150cfa60e77aaca3ccd0c705275f9938d281fbde`  
**Canonical main:** `aed09ca6404c20609d6d14bd11e46e8392254fb9`  
**V5 control packet:** `d2cdb7ab5d7f2a91d7be77deb0e8fe3a6c40b570`

## Purpose

Transition from the now-verified generated-fixture Real-Source FVS implementation into the separately owner-gated **developer-local real-source prepare acceptance** milestone.

This packet does **not** itself authorize real-media access.

The first real-media operation remains blocked until the owner explicitly authorizes the exact source/query/model/index/output/operation envelope.

Preview, render, export, production, Gate promotion, provider/cloud/network, and model download remain unauthorized.

## Orchestration policy — maximize useful parallelism

The fresh Codex orchestrator should optimize wall-clock time through aggressive **useful dependency-safe parallelism**.

- Immediately decompose all safe preflight and post-run verification work into narrow independent lanes.
- Prefer a rolling frontier rather than a fixed batch.
- Target roughly **12–24 active subagents** whenever that many genuinely independent tasks exist.
- If the harness permits and the dependency graph genuinely supports it, scale toward **30–50 concurrent subagents**.
- Do not create duplicate/redundant work simply to fill slots.
- Refill the frontier as lanes complete.
- Use read-only lanes heavily for audits, contract verification, negative-case review, test partitioning, provenance checks, stale-state detection, and independent certification.
- Use isolated writer ownership for any writable lane.
- No two agents may concurrently own the same mutable file/path contract.
- Shared-contract changes require a single designated owner.
- Every child receives exact base SHA, narrow scope, allowed paths/actions, forbidden actions, and durable handoff location.
- Children may not recursively delegate unless explicitly authorized by the orchestrator.
- Child success messages are not terminal evidence.
- Integrator independently inspects diffs/artifacts/tests before accepting a lane.
- Stop spawning when available work becomes dependency-bound; never manufacture busywork.

## Phase A — safe parallel preflight, no real-media access

Before owner authorization, the orchestrator may parallelize repository-only/read-only work such as:

1. current branch/main/ref verification;
2. V5 terminal product integrity;
3. approved design/plan/V1–V5 compliance reconciliation;
4. exact prepare CLI contract audit;
5. RealSourceAuthorization schema/record-digest construction audit;
6. semantic-space/model identity derivation audit from repository/local model metadata that does not require real-media access;
7. existing local-model contract/path readiness review;
8. index/output/run-directory policy and collision-safety review;
9. ffprobe executable/tool-identity readiness review;
10. no-network/no-provider guard review;
11. source immutability/checksum procedure review without touching the source;
12. prepare-only operation-scope review;
13. stop-at-AWAITING_EDITORIAL_DECISION review;
14. receipt/ReviewBundle verifier plan;
15. stale-artifact/idempotency/restart review;
16. test-matrix partitioning;
17. regression-suite partitioning;
18. secret/forbidden-artifact scan plan;
19. independent post-run certification plan;
20. Git durability/recovery/checkpoint plan;
21. state-maintenance/handoff reconciliation plan after acceptance;
22. adversarial failure-mode review;
23. exact owner-authorization-envelope checklist;
24. any other genuinely independent safe lane discovered from current repo state.

These lanes must NOT open/read/hash/stat/probe the real source unless current explicit owner authorization already grants it.

## Exact historical candidate recorded in repository

The repository records the prior authorized pilot source as:

`/Users/yusuf/Movies/kolaj-1-uzun.mp4`

Historical recorded source SHA-256:

`3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`

Historical frozen representation:

- model identity: `google/siglip-base-patch16-224`
- revision: `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- weights SHA-256: `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`
- historical semantic-space ID: `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a`
- historical generation ID: `648dd7391ec2a92e51aacdd20d11c4bd5c1a5c3ce88755066c819e0faa852508`
- device: Apple MPS.

These are historical repository facts, **not current authorization** and not permission to access the file.

## Owner hard gate

After all useful no-media preflight is complete, the orchestrator must present one exact authorization envelope requiring owner approval.

It must name at least:

- exact source path;
- expected source SHA-256;
- exact query text;
- exact model root;
- model identity;
- model revision;
- weights SHA-256;
- canonical semantic-space ID;
- exact index root;
- exact output root;
- exact run directory;
- selected stream policy/index if fixed;
- allowed operations/stages;
- local-only requirement;
- expiry;
- prohibition of provider/network/model download;
- explicit stop condition: `AWAITING_EDITORIAL_DECISION`;
- explicit exclusions: no human decision fabrication, no REAL plan, no preview, no render, no export, no production, no Gate promotion.

If any of those exact values are not known from authorized repository/local configuration without reading real media, the orchestrator should resolve all safe values it can and ask the owner only for the irreducible missing authorization fields.

## Phase B — only after explicit owner authorization

After the owner explicitly approves the exact envelope:

1. materialize/validate the exact owner authorization artifact;
2. perform the prepare-only real-source acceptance run;
3. hash and verify the exact source under the approved path;
4. run measured source probe;
5. execute local-only semantic retrieval;
6. perform source-native Gate-3 refinement;
7. rehash source and prove immutability;
8. persist full authoritative refinement;
9. seal ReviewBundle;
10. write preparation receipt;
11. stop exactly at `AWAITING_EDITORIAL_DECISION`.

Do not auto-ACCEPT/REJECT/MODIFY.
Do not build a REAL plan.
Do not execute preview.

## Parallelism during authorized Phase B

The source-touching critical path may be serial where authority requires it, but all independent surrounding work should run concurrently.

Examples:

- authorization artifact verifier;
- source identity observer;
- tool identity observer;
- no-network observer;
- run ledger writer;
- receipt verifier;
- ReviewBundle schema verifier;
- semantic-space verifier;
- index provenance verifier;
- source immutability verifier;
- temporal/refinement verifier;
- independent artifact-digest verifier;
- negative-case/adversarial reviewer;
- regression test shards;
- Gate-0 regression shard;
- persistent-index regression shards;
- Gate-3 authority/temporal/plan regression shards;
- synthetic vertical-slice regression;
- secret/forbidden-artifact scanner;
- Git diff/repository-scope reviewer;
- independent code/product certifiers.

Use as many independent lanes as useful; target 12–24 and scale upward only when the graph supports it.

## Acceptance outcome

A successful prepare acceptance run is not project completion and not permission for preview.

Expected terminal state:

`REAL_SOURCE_FVS_PREPARE_ACCEPTANCE=AWAITING_EDITORIAL_DECISION`

The owner must then inspect the resulting ReviewBundle/candidate evidence and separately choose ACCEPT, REJECT, or MODIFY.

A later preview remains another explicit owner authorization gate.

## Safety

Never infer authorization from:

- this packet;
- prior pilot authorization;
- repository paths;
- historical hashes;
- prior conversation history;
- a successful generated fixture test.

Only a current explicit owner authorization for the exact envelope enables Phase B.
