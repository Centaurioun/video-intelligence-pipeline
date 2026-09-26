# Remaining-work dependency DAG (Codex)

```mermaid
flowchart TD
  A[Refresh exact branch refs and owner authority] --> B[Gate-0 V7: reconcile Task 3 at 84117b68]
  A --> C[Root-O RECERT-001: reconstruct evidence at 13e42a16]
  B --> B2[Continue next authorized Gate-0 task]
  C --> C2[Separate Root-O recertification]
  D[Read-only convergence of completed/deferred candidates] -. informs .-> E[Owner disposition for future convergence/integration]
  C2 --> F[Real-source/software-complete closure]
  G[Gate-0 accepted receipt + protocol + authority] --> H[Gate-1 real benchmark]
  I[Selected workload + authorized reliability study] --> J[Gate-2 reliability evidence]
  K[Owner direction] --> L[Gate-3]
```

## Edges and parallelism

- **Hard:** A precedes any continuation because historical handoffs are stale. Gate-0 Task 3 follows its documented Task 1/2 acceptance, but current Task-3 status must first be reconciled. Root-O evidence closure precedes separate recertification; Root-O recertification precedes claiming real-source/software-complete closure.
- **Hard for the named scope only:** Gate-1 real benchmark requires an accepted exact Gate-0 receipt, benchmark protocol, and authority. This does not block synthetic Gate-1 preparation already within its approved scope.
- **Conditional:** Gate-2 requires a selected workload and authorized reliability study; no evidence supports treating all Gate-2 work as dependent on semantic-core completion.
- **Convergence:** semantic-core and multi-source candidates share semantic APIs/lifecycle. Reconcile deltas together. Editorial work on frozen synthetic interfaces may be separable, while real-source acceptance depends on current Root-O authority/closure.
- **Independent now:** C3 read-only branch convergence can run beside C1/C2. C1 and C2 have disjoint product path sets but local test/runtime use must be serialized. No integration edge authorizes canonical-main writes.
