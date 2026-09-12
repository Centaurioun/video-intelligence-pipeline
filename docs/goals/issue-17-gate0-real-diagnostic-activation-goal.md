# Goal — Issue #17 (tentative): Activate Frozen Real Gate-0 Diagnostic Retrieval

**STATUS: INACTIVE — PREPARED ONLY; DO NOT EXECUTE.**

No tracker Issue #17 is assumed and none may be created without separate authorization. This repository Markdown file is an inactive activation contract only.

## Approved plan

Use exactly:

`docs/superpowers/plans/2026-09-13-gate0-real-diagnostic-activation-readiness.md`

The plan is bounded to the frozen Gate-0 contract at blob `55a90e54580f116119103e4d8231f73dfc1d7f0d`, overlaid by the v1.1.1 erratum. It starts from the reconciled canonical state `main@2dcea7bed61c81657e8d6372b7b7a79a8fcbf9d1`, where maturity is `M3_SYNTHETIC_READY` and Pilot-1 is terminal `PILOT_1_COMPLETE` / `KEEP_2_CONTROLLERS`.

## Mission

Prepare, preflight, and—only after every prerequisite is explicitly `READY` and owner authorization is effective—execute one valid real Gate-0 diagnostic retrieval experiment answering exactly:

> Can one locally executed sampled visual semantic retrieval arm improve an editor's chance of finding a useful visual moment within the first ten ranked candidates over the declared transparent metadata floor?

## Activation gates

Before any scored run, verify: an owner-approved already-local 60–120 minute corpus spanning at least three recording sessions and six source revisions; immutable source/provenance/policy evidence; pre-allocation group relations and a source-disjoint optional 10–15 minute development subset; exactly 24 positive + 8 plausible absent evaluation queries and exactly 8 development queries in the editor's actual language; two independent labelers with 0/1/2 judgments, adjudication, interval uncertainty, and blinded union-of-top-ten review; one already-local offline text-to-image model with license, weights/processor/runtime digests, and development-only smoke; exact Python/lock/decoder/runtime evidence; actual `/usr/bin/bwrap` plus required Python child process-boundary and network-deny observation; storage/RAM/compute budgets; deterministic source PTS/time-base probing; and the complete artifact/verifier path.

If any gate is absent, stop before held-out ranking with `BLOCKED_PREREQUISITE`, `REQUIRES_USER_AUTHORIZATION`, or `NOT_OBSERVED` as applicable. Do not install, download, inspect protected media, or fall back to an unsandboxed/provider path to clear a gate.

## Required execution

When activated and only then:

1. Freeze contract/config/lock/model/query/gold/policy digests and run the actual sandbox preflight.
2. Inventory the authorized immutable corpus and publish the v1.1.1 discovery and processing policy records.
3. Allocate development/evaluation without crossing known source groups.
4. Use fixed four-second non-overlapping half-open windows and declared 2 FPS target sampling from decoded source PTS/time-base evidence; never infer frames from nominal FPS.
5. Run exactly the transparent metadata floor and one offline local normalized text-to-image embedding arm with exact local cosine/tie scoring.
6. Produce exactly the 13 Gate-0 artifacts, preserving failures, missing coverage, provenance, retention, and source immutability.
7. Compute query-macro grade-2 `Hit@10` over 24 positives, paired lift, six-query family diagnostics, secondary diagnostics, absent-query results, p50/p95 timings, resource measurements, and coverage failures.
8. Repeat the index twice from identical frozen inputs/configuration and require identical identities/coverage/hit count/top-ten order.
9. Publish `gate_decision.md` only through the owner-bound report path after validity, labels/blinding, policy/preflight, and repeat comparison are complete.

## Frozen thresholds

The run freezes the provisional diagnostics before held-out labels are accessed: semantic Hit@10 ≥20/24, paired lift over the metadata floor ≥5/24, and ≥3/6 in every positive family. Provisional resource gates are warm p95 ≤5 seconds, indexing ≤4 hours, and peak RSS <80% installed RAM. These are diagnostic thresholds, not production SLAs, recall/tIoU/frame-accuracy claims, or editor-time-savings estimates.

## Terminal outcomes and promotion boundary

- `INVALID_PROTOCOL`: identity, policy, provenance, label/leakage, coverage, or sandbox failure; no promotion and no quality interpretation.
- Valid `FAIL`: quality/resource threshold failure retained as negative diagnostic evidence; at most one preregistered Gate-1 comparison after attribution.
- Valid `PASS`: bounded Gate-1 benchmark proposal on fresh stratified data for one named capability only.
- `NOT_RUN` / `BLOCKED_PREREQUISITE`: any missing authorization or observation before scoring.

No outcome authorizes cloud/provider dispatch, model download, full-archive indexing, ASR, VDF, fusion, vector infrastructure, UI, editing/render/export, Gate 1–3 execution, production deployment, or source deletion. Pilot-1 orchestration remains outside the experiment and cannot be used as retrieval evidence.

## User decisions required before activation

1. Explicit authorization to process the owner-selected protected/already-local corpus for this local-only Gate-0 purpose, including retention and no-egress policy.
2. The exact local corpus root and owner-approved source/session/revision inventory, or confirmation that the future executor may perform the narrowly scoped discovery read needed to create it.
3. Names and availability of two independent human labelers and the adjudicator.
4. The frozen 24+8 evaluation and 8 development query set in the editor's actual language, or authorization for the named label owners to freeze it before held-out ranking.
5. Confirmation of an already-local licensed semantic model/runtime/weights and intended execution host, or a separate explicit authorization to download/install them. This Goal never authorizes download/install implicitly.
6. Confirmation that the intended host has the required `/usr/bin/bwrap` and `/usr/bin/python3.11` child boundary and capacity for the provisional resource gates.
7. A separate explicit activation instruction equivalent to: “Activate and execute the prepared Issue-17 Gate-0 real diagnostic activation Goal under its plan.”

## Strict boundary

Do not execute this Goal from its file alone. Do not create tracker Issue #17, modify canonical `main`, run a real corpus experiment during planning, process protected/archive media without the owner decision, download/install a model/runtime, make provider/cloud/network calls, or use multi-agent orchestration inside the diagnostic runtime.
