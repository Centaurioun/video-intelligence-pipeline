# VIP07 P6 Task8 R151 Independent Review

## Disposition

**NEEDS WORK — bounded review of the exact Task8 checkpoint.** The focused P6 suite passes, and the receipt preserves the required synthetic-only limits and held status. The acceptance evidence does not yet establish independent caller-held report commitments or the claimed pre-metric refusal for partition-membership mutation.

## Binding and scope

- Candidate: `fb3800f037d0249b958fbde4eb955cc22783d746` (tree `1b11ef13e0dda14ae50c3ba99ecd0407bd17a244`), parent `d8b43ca806fe3d0a2211763c7a93fe03046b605f`.
- Candidate signature: `git show --show-signature` reports a good RSA signature for `86323645+Centaurioun@users.noreply.github.com`.
- Candidate branch ref `origin/codex/vip07-p6-task8-r146-20261208` resolved to the same candidate SHA after fetch.
- Review branch: `codex/vip07-p6-task8-review-r151-20261208`, initially clean at the exact candidate checkpoint.
- Candidate diff from accepted Task7 base `179f2c7e9ee51ffdda773ae008b4f9c89ae29e0c`: only `tests/vip_fvs/integration/test_eval_p6_contract_integration.py` and `docs/agent-runs/2026-12-08-p6-task8-r146/RECEIPT.md`.
- Review scope was limited to those changes, the receipt, the accepted plan at `af183bb5f9bde03a5c09452488fd36bb90a602af`, and prior Task6/Task7 receipts. No candidate changes were made.

## Findings

### R151-01 — Report commitments are self-derived, not independently caller-held

**Severity: High.** In `test_task7_trusted_caller_composes_authority_and_verifiable_reports`, lines 271–278 pass each report's own `report_commitment` as the expected commitment. In particular, `expected_aggregate_commitment = aggregate.report_commitment` is assigned after aggregation. This proves a report verifies against its embedded/current digest and that a simple field mutation invalidates that digest; it does not prove the trusted caller independently committed to the expected paired, bootstrap, or aggregate output. A replacement report that changes content and recomputes its own digest is not challenged against a caller-held report root. The receipt's statement that the aggregate is checked against a separately retained commitment is therefore inaccurate.

The accepted plan's Task 7 calls for independent authorities and output commitments. Freeze expected report roots independently at the trusted caller boundary, pass those roots to the verifiers, and add a replacement/recommitment negative case for each applicable report before describing this obligation as closed.

### R151-02 — Partition membership mutation is not shown to stop before metrics

**Severity: Medium.** The Task8 test mutates `primary_query_ids` and asserts `verify_partition_manifest_commitment(...)` returns false (lines 356–362). It does not pass the mutated partition through the trusted caller or assert that metric/aggregate production is unreachable. Thus it establishes digest tamper detection in isolation, not the receipt's stronger claim that partition membership tampering is refused before metrics. Add a caller-boundary case that attempts the mutated partition and verifies refusal before a metric result or aggregate report is returned.

The judgment relevance and movement-instance mutations do call `compute_query_metrics` against the original input commitment and expect `ValueError`, which is useful pre-metric evidence. The unsupported-prefix case returns `NOT_OBSERVED` at cutoff 5, and the paired delta is nonzero (`0.5`), as claimed.

## Verification and limits

- Exact four-module command from the Task8 receipt, using the existing cached Python environment: **233 passed** (`0.74s`, exit 0).
- Candidate commit signature verified by `git show --show-signature`; exact remote candidate ref matched the signed checkpoint.
- The review-only worktree was clean before this review. The review write scope is only this file.
- The referenced Ruling150/151 text was not present in the candidate repository search. This review applied the obligations stated in the Task8 packet and accepted-plan/receipt traceability; controller should reconcile these findings with the authoritative ruling text if it is maintained outside the repository.
- Evidence remains synthetic, model-free contract/control-flow evidence. P6 integration qualification remains **HELD**; P6-T4 remains **NOT ACTIVATED**. No route, model, provider, media, production, Gate, or canonical-main activity was performed.
