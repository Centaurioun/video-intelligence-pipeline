# Audit Scope and Methodology

## 1. Mission

Independently challenge, inspect, verify, and assess the VIP Discovery operational product delivered at candidate `d63a8e726186c6ef757916504238bc42a481596e` (branch `codex/vip-operational-delivery-20261219`, PR #389), identify genuine defects and architectural weaknesses, evaluate known open limitations (`CP04-R06`, `CP05-R01`, `OP03-R01`, and 16 historical test exceptions), and publish a durable, evidence-backed technical audit to GitHub.

This campaign is **not** a continuation of implementation, **not** a remediation campaign, and **not** a Gate promotion or general production certification.

## 2. Prior Accepted Status Being Audited

- Operational closure reference: `VIP-RUL-436`
- Prior status: `PERSONAL_LOCAL_OPERATIONAL_ACCEPTED` (bounded personal-use acceptance on the Owner's tested Mac only)
- Does **not** establish: independent technical review, general production certification, semantic retrieval accuracy, large-archive (400-hour) reliability/performance, complete automatic recovery, general macOS distribution readiness, Gate promotion, or canonical-main integration.

## 3. Six-Cycle Iterative Refinement Stages

1. Establish candidate identity, scope, and governing invariants.
2. Inspect implementation and identify potential defects across four independent workstreams.
3. Challenge findings against existing safeguards, contracts, and tests.
4. Independently verify substantive findings and reject false positives.
5. Prioritize minimal, evidence-supported remediation.
6. Reconcile final conclusions, uncertainties, and remote publication evidence.

## 4. Workstream Partition (Exclusive Document Ownership)

- **Workstream A (`sec-audit`)** — Security and Data Integrity: `WORKSTREAM_A_SECURITY.md`
- **Workstream B (`conc-audit`)** — Concurrency, Ownership, and Recovery (`CP04-R06`, `CP05-R01`, `OP03-R01`): `WORKSTREAM_B_CONCURRENCY.md`
- **Workstream C (`ret-audit`)** — Retrieval, Media, and Performance Correctness: `WORKSTREAM_C_RETRIEVAL.md`
- **Workstream D (`prod-audit`)** — Native Product, Testing, Delivery, and 16 Historical Test Exceptions: `WORKSTREAM_D_PRODUCT_TESTS.md`, `HISTORICAL_TEST_EXCEPTIONS.md`
- **Independent Verifier (`verifier`)** — Adversarial challenge of substantive findings: `INDEPENDENT_VERIFICATION.md`, `REJECTED_FINDINGS.md`
- **Orchestrator** — Bootstrap, `LEDGER.md`, `CONSOLIDATED_FINDINGS.md`, `REMEDIATION_BACKLOG.md`, `FINAL_AUDIT_RECEIPT.md`, signed Git checkpoints, Draft PR maintenance.

## 5. Strict Safety & Read-Only Boundaries

- Zero edits to application code, tests, runtime files, installed app, operational workspace, real-library index, RC01, or original media.
- Zero real-media indexing, zero model downloads, zero model inference, zero dependency installs, zero unauthorized network egress.
- Narrowly targeted offline generated-fixture tests only when demonstrably independent of protected media, production runtime, model inference, and network access.
- All local user paths, credentials, tokens, private media names, and private queries are redacted (`<USER_HOME>`, etc.) before commit.
- No merges, no force-pushes, no branch/worktree destruction, no commit-signing bypasses.

## 6. Taxonomy

- **Severities:** `P0` (critical source/security/ownership/publication threat), `P1` (material correctness/reliability/recovery failure), `P2` (noncritical weakness/maintainability/bounded perf/usability), `P3` (optional improvement/future research).
- **Permitted Verification Dispositions:** `VERIFIED_DEFECT`, `REPRODUCED_DEFECT`, `VERIFIED_LIMITATION`, `PLAUSIBLE_UNVERIFIED_RISK`, `ALREADY_MITIGATED`, `FALSE_POSITIVE`, `HISTORICAL_ONLY`, `NOT_OBSERVED`, `BLOCKED`.
- **Canonical Evidence Classes:** `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`. (`NOT_OBSERVED` is an availability marker, not an evidence class.) Code inspection and independent review status are recorded separately from empirical evidence classes.
