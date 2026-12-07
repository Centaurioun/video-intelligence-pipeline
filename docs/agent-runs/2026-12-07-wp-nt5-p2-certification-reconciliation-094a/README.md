# P2 Regression Evidence Reconciliation — 094A

This append-only successor records the two regression inventories that were absent from the first P2 evidence package and requested by Rulings 094.1 and 094.2. Both were reproduced against the exact accepted P2 implementation SHA, not against the current P4 branch.

## Newly reproduced checks

- P1/runtime: 12 modules, 153 nodes; 153 passed in 0.46s; exit 0. See `p1-runtime-153/`.
- P6 compatibility: 8 modules, 194 nodes; 194 passed in 0.21s; exit 0. See `p6-compat-194/`.

The precise file-to-node mappings and complete outputs are retained in each subdirectory along with commands, environment, immutable candidate identity, initial failed-attempt disclosures, and SHA-256 manifests. The 153 and 194 runs are newly reproduced Controller evidence. They remain separate from the earlier 159-node P2 subset and the historical Controller-reported 464 total; no new 464-run claim is made.

## Identities and boundaries

- P2 accepted candidate: `fa8eb3dcbf14f9107fd603d3be541a4bd1410803`, tree `6f3565b2c2f328b420faa09cb79714e1dbc7fe44`.
- P2 technical disposition: `QUALIFIED — SYNTHETIC / MODEL-FREE SCOPE` (Ruling 094; unchanged).
- Established engineering branch: `antigravity/vip07-shared-product-retrieval-recovery-20261206`.
- Evidence successor already verified by the Architect: `87e9d1df757d5fdbaa680968157812759e650c5d`.
- Canonical main remains `92788977033515770c58444592dbcc65fde31ae6`.

The P2 plan addendum records the publication-path correction and the new evidence event. Historical 093A/094A records are not rewritten. The detailed execution ledger is `execution_ledger.md`.
