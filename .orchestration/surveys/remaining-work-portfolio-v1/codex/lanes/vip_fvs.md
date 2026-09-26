# VIP-FVS / real-source authorization and boundary survey

- `PORTFOLIO_ID=remaining-work-portfolio-v1`
- `GOAL_ID=codex-remaining-work-survey-v1`
- `LANE_ID=vip_fvs`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (survey source state; report file is the sole intended write)
- `STATUS=COMPLETE`
- `BLOCKER=NONE_FOR_READ_ONLY_SURVEY`
- `OPEN_PROBLEM_IDS=NONE_FOUND_IN_INSPECTED_GOVERNING_EVIDENCE`

## Question

What VIP-FVS and real-source work remains authorized, what is prohibited, and what does that imply for a candidate Goal and its dependencies?

## Inspected refs/files

All claims below are bounded to these checked-in sources at BASE_SHA:

- `AGENTS.md` (user-provided governing instructions; especially §§ 9–18, 20–22, 31–36, 42–58).
- `docs/INDEX.md` (current reading order and authority caveat).
- `docs/project/00_PROJECT_CHARTER.md`.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (especially §§ 0, 0A and current authorization boundaries).
- `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` (fresh execution and authorization boundary).
- `docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md`.
- `docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/ledger.md` and selected `lanes/final-certifier-b.md`, `lanes/final-certifier-c.md`, `lanes/adversarial-review.md`, `lanes/implementation-audit.md`.
- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/ledger.md`, `preview-auth-real-source-fvs-20260921-v4.json`, and selected `lanes/challenger.md`, `lanes/cert-b.md`, `lanes/receipt-fix.md`.
- `docs/agent-runs/run-20260921-real-source-fvs-acceptance/owner-authorization-envelope.json`, `preview-authorization-review-only.json`, `preview-authorization-preflight.md`, `editorial-acceptance-evidence.md`.
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`, `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`, `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`, `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`.
- `docs/portfolio/portfolio-v1/resource-policy-v4.yaml`.

## VERIFIED facts

- **[FACT] Completed bounded capability:** the 2026-09-22 reconciliation records `REAL_SOURCE_FVS_MAINLINE_INTEGRATION=VERIFIED_SUCCESS`: local real semantic retrieval, source-native exact refinement, explicit human ACCEPT and real plan lineage, local real non-production preview, verifier/QC/receipt revalidation PASS, and source immutability/stream/timebase/PTS authority. Its v4 evidence records source SHA `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`, stream 0, timebase `1/600`, interval `[35110,35120)`, output digest and receipt digest. The output is historical evidence and is not in the repo.
- **[FACT] Narrow authorization that was exercised:** v4 names scope `NON_PRODUCTION_PREVIEW`, policy `local-real-non-production-preview-v3`, one developer-local source revision/hash, sealed plan/mapping/placement/decision/tool configuration, fixed output root and size/timeout bounds, and `production_eligible=false` / `export_eligible=false`. This is a bounded historical attempt authorization, not blanket authority.
- **[FACT] That authorization is expired:** the checked-in v4 JSON says issued `2026-09-21T23:45:00Z`, expires `2026-09-22T00:45:00Z`. It is not current authorization for a rerun. The earlier acceptance envelope is also expired (`2026-09-21T18:00:00Z`) and is for preparation stages only.
- **[FACT] Current project handoff explicitly does not authorize protected/archive execution, production render/export, provider/cloud activity, model download, Gate promotion, or broad protected-media execution.** It keeps archive-wide quality, archive-scale end-to-end reliability, and OS/process-level egress denial `NOT_OBSERVED`.
- **[FACT] Egress evidence is limited:** records state provider/network/model activity `NO_OBSERVED`; no OS/process-level network-denial proof exists. This is not an egress control guarantee.
- **[FACT] Evidence boundaries:** source-native measured PTS/timebase is binding for technical refinement; semantic/model timestamps are candidate-only. Human editorial ACCEPT exists in the prior acceptance record and is distinct from technical preview. Visual/audio observation remains `NOT_OBSERVED`.
- **[FACT] Receipts and validators have historical closure evidence:** the integration ledger/reconciliation records remediation for malformed digests, output/artifact revalidation, authorized-root containment checks, selected-stream PTS/timebase checks, and successful receipt attestation. The accepted REAL receipt remains separate from synthetic/Gate-3/production claims.
- **[FACT] Known verification qualification:** workspace verifier reports accepted `src/vip_fvs/real_receipt.py` outside a legacy source allowlist; integration reconciliation leaves this as a known baseline qualification. Secret scans passed in the documented integration run. This is a verifier allowlist issue, not a current product authorization.
- **[FACT] Process/resource policy:** v4 permits routine public-registry retrieval only for ordinary development/test prerequisites. It explicitly denies provider/model activity, model checkpoint download, protected-media retrieval, private-registry credentials, unrelated network, system package-manager mutation, and automatic model download. It does not widen Gate-specific limits.
- **[FACT] The survey checkout is clean at the frozen base SHA.** No product files or real media were read or executed in this lane.

## Remaining authorized work

- **[FACT]** Ordinary local/synthetic BUILD, ENABLE, REPAIR, tests, fixtures, schemas, verifier wiring, config, and receipts are within the current execution process only where a governing product contract/Goal separately bounds the work. The execution-process policy does not itself grant product-scope expansion.
- **[INFERENCE]** A future Goal can safely do read-only review, static boundary analysis, synthetic/adversarial regression work, or local implementation within already accepted VIP-FVS contracts, provided its packet freezes paths/contracts and forbids real-source execution. This follows from current process authorization for ordinary repository work plus the explicit real-source/protected-media limits.
- **[RECOMMENDATION]** If the portfolio needs another real-source run, first obtain a fresh explicit owner authorization bound to exact source identity/hash, stages, model/runtime identity and availability, query/index inputs, output root, tool digests, time/resource limits, attempt ID, policy, receipt and revocation/expiry. Do not reuse v4 or infer authorization from historical success, an implementation receipt, or this survey.

## PENDING / NOT_OBSERVED

- **[FACT]** Whether the formerly used local source, model, runtime, output tree, authorization files, or tools still exist at the recorded absolute paths is `NOT_OBSERVED` in this survey. Their presence would not renew authorization.
- **[FACT]** Current user authorization for a new local-real run is not present in inspected current contracts; the historical authorization documents are expired.
- **[FACT]** OS/process egress denial, archive-wide semantic quality, archive-scale reliability, production/export capability, and audiovisual review are not established.
- **[FACT]** No active structured Problem ID tied to VIP-FVS was found in the inspected reconciliations/run ledgers. The verifier allowlist qualification is a recorded known issue without an inspected Problem ID.
- **[INFERENCE]** No fresh authorization means real-source execution is currently outside this candidate Goal's authority, even for the same developer-local source and same preview interval.

## Stale / superseded evidence

- `docs/agent-runs/run-20260921-real-source-fvs-acceptance/owner-authorization-envelope.json`: expired preparation authorization; not a rerun grant.
- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/preview-auth-real-source-fvs-20260921-v3.json` and older failed v1/v2 attempts: superseded failure/remediation lineage.
- v4 authorization/receipt: terminal historical successful bounded preview evidence, but expired and non-production; does not authorize repetition or broaden media scope.
- Older architecture/report or Gate-plan language cannot supersede the current handoff and explicit authority limits. A design target in `01_CURRENT_STATE_AND_HANDOFF.md` is not execution permission.

## Remaining-work, contracts, dependency, parallelism, candidate-Goal implications

- **[INFERENCE]** The real-source FVS capability described in the integration reconciliation is already complete at its bounded non-production preview milestone. Repeating that same milestone is not a distinct remaining capability unless the owner defines a new acceptance question.
- **[RECOMMENDATION]** A candidate product Goal should target an explicit remaining local/synthetic capability or contract gap. Treat any newly discovered shared receipt, authorization, provenance, CLI, schema, or evidence-type change as a shared-contract delta with consumers and compatibility tests; do not make branch-local policy globally authoritative.
- **[RECOMMENDATION]** Keep static/synthetic security regression and any verifier allowlist maintenance in separate, exclusive ownership paths if both are selected. The allowlist fix is useful but does not by itself warrant a real-source run.
- **[INFERENCE]** Real-source execution is a hard dependency behind fresh owner authorization and exact attempt configuration; it must not be parallelized speculatively with implementation or assumed-ready merely because v4 succeeded. Heavy local/model/FFmpeg execution remains serialized/max one absent a new accepted measurement/lease.
- **[RECOMMENDATION]** If owner authorization arrives, split safe independent synthetic contract/test work from the serialized real-source execution lane. Freeze source and artifact identities first, preserve immutable input, keep output under a sealed attempt root, and require digest-bound verifier/QC/receipt validation. No production export, publication, protected/archive expansion, provider/cloud egress, or model acquisition is implied.

## Follow-up questions for portfolio owner

1. What is the next concrete VIP-FVS acceptance outcome beyond the completed one-file non-production preview, if any?
2. Is a fresh, exact-source local-real attempt intended, or should remaining work stop at synthetic contracts and tests until separately authorized?
3. Should the known legacy verifier allowlist qualification be its own small ENABLE node, and which manifest/test path owns that contract?
4. If a new run is desired, who supplies its bounded authorization and what exact source, model/runtime, output, tool, expiry, and egress boundaries apply?

## Problem records

`OPEN_PROBLEM_IDS=NONE_FOUND_IN_INSPECTED_GOVERNING_EVIDENCE`.

The verifier allowlist qualification is recorded as a known baseline item in the 2026-09-21/22 reconciliation ledgers, but no durable Problem ID or explicit open/closed disposition was present in the inspected sources. Do not mint a Problem ID from inference alone.
