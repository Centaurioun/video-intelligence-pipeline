# Reconciliation strategy

Selected strategy: bounded accepted-tree/hybrid reconciliation from current
main. A wholesale historical merge and blind selective replay were rejected
because they would either overwrite current-main governance/handoff work or
promote unrelated experimental history. Product paths were imported as the
minimum coherent verified surface; the three governance-document conflicts
were resolved semantically while preserving current-main content.

Critical product paths are blob-equivalent to the accepted remediation surface
where unchanged. Governance documents intentionally require semantic rather
than byte identity; the policy audit and current-main conflict memo record why.

Evidence: `docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/lanes/graph-reconciliation.md`,
`main-conflicts.md`, `surface-selection.md`, and `implementation-audit.md`.
