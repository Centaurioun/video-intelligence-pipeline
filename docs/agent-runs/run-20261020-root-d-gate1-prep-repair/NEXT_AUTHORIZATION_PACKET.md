# Next Narrow Owner Authorization Packet — Gate-1 Synthetic Three-Arm Implementation Slice

**Prepared by:** ROOT D (Gate 1)
**Depends on:** acceptance of the documentation-repair candidate produced by `run-20261020-root-d-gate1-prep-repair`
**Requested in this packet:** **one** new exact authorization — nothing is currently authorized beyond documentation.

**Current state (r7, `G1-DOCS-CONTRACT-CLOSE`):** the bounded documentation repair of `R5-M1` and
`R5-m1`…`R5-m4` is applied and was independently reviewed in r6 (`91a19397a…`, tree `9e1663e81…`, pack tree
`48dd00a04…`) with verdict `ACCEPT_WITH_ISSUES` from two read-only reviews (contract: no BLOCKING/MATERIAL, 3 MINOR;
ledger: 2 MATERIAL + 4 MINOR). The in-scope corrections are applied in r7 (`b3321a3220831c671041442197e97353f117880a` / tree `06653f3785b7f8935590c24f88d5790bbc20be99` / pack
`641ed5b10af61c8cdf0c6316ecc5bd575a3b1b79`); the r7 delta review returned `ACCEPT_WITH_ISSUES` (B13 delta
contract-clean; one MATERIAL evidence-text defect and three MINOR ledger inconsistencies repaired in the following
ledger commit), recorded in `R6_REVIEW_EVIDENCE.md` §5. Until the Owner acts, this packet requests nothing and no
source/execution authority exists.
---

## 1. What is being requested

Authorize a **model-free, synthetic-only implementation slice** that makes the repaired three-arm protocol
mechanically exercisable with fake vectors at 768-D and 1152-D:

- arm cardinality 2 → 3 (`VIP_V1_BASE`, `VIP_V2_BASE`, `VIP_V2_SO400M`) with an explicit n-arm comparison contract
  and the frozen pairwise hierarchy (`Success@5`, `nDCG@10`);
- profile-derived embedding geometry (768 / 1152) with **distinct synthetic semantic-space identities** per arm;
- seeded deterministic fake-vector generation replacing 2-D literal fixtures;
- `B10` v3-conformant result artifact emission (or a documented mapping layer) including identity, join,
  frame-extraction, digest and reporting fields;
- a subset of the `B07` metric definitions required for protocol proof (`Success@1/5/10`, `nDCG@10` with an explicit
  estimator flag, Recall eligibility, Irrelevant@K), deterministically computed;
- `B18` digest implementation (domain-separated canonical JSON) with fail-closed unknown-domain/float handling;
- verifiers for the model-free subset of `B15`/`B16` predicates (identity equality, join completeness, digest
  equality, determinism rerun, dimension/space fail-closed);
- TDD RED→GREEN evidence, determinism/rebuildability evidence, 10-artifact closure integrity.

This proves the **protocol machinery**, not any model. It cannot and must not select a representation.

---

## 2. Preconditions the Owner must satisfy first

1. **Accept the reviewed r7 documentation-repair candidate** (`b3321a322…`, tree `06653f378…`, pack
   `641ed5b10…`) once its delta review is recorded — or accept it with named amendments.
2. **Decide the provisional design rows required by the slice**:
   - `DG1` digest algorithm/canonicalization (`sha256` + `vip-c14n-v1`) — required for any digest implementation;
   - `M1` primary nDCG estimator (`J_q_v1` recommended, or per-mode weighted) — required for primary-metric claims;
   - `N1`/`NF1` frame-pixel digest definition and canonical resolution — required only if the slice emits frame
     digests (it may stub them as `NOT_OBSERVED` instead);
   - `N2` `selected_stream` value domain — required for identity fixtures;
   - `A4`,`A5`,`A6`,`A9`,`H1`,`E2`,`V2`,`B1`,`B2`,`N3` are **not** required by the synthetic slice; they may remain
     `OWNER_DECISION_PENDING` because the slice uses synthetic fixtures and must fail closed on adequacy claims.
3. **Record a source-authorization amendment**: the repository's `SOURCE-AUTH` resolver currently reports
   `current-write-root = NONE`, so any new file under `src/gate1/**` would classify `UNAUTHORIZED`. A root/slot with
   a validated task packet and an authority-normalization amendment covering the exact new paths is required.
4. **Fresh isolated worktree** from the accepted repaired candidate; canonical `main` untouched.

---

## 3. Exact binding fields for the grant

| Field | Required value |
| --- | --- |
| Grant ID / record path | new owner-recorded authority file |
| Task ID | `G1-SYN3-01` |
| Accepted design input | repaired candidate commit/tree + `BQ` register + `B10` v3 + `B18` + `B11` schema |
| Base | exact repaired-candidate SHA (successor of the r2 base) |
| Branch / worktree | isolated `root-d/gate1-syn3-…` branch and worktree |
| Allowed paths | `src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**`, `scripts/verify-gate1.py`, `requirements/gate1.lock`, this run's ledger |
| Forbidden paths | `docs/benchmarks/**` (frozen candidate), `src/gate0|gate2|gate3/**`, `src/vip_fvs/**`, `docs/architecture/**`, `docs/migrations/**`, shared contracts, admin refs, canonical `main` |
| Allowed operations | source/test/schema edits, offline `pytest`, local verifier, deterministic digest computation |
| Forbidden operations | model/tokenizer/processor/checkpoint access or download, inference/MPS, network/provider/cloud, real or protected media, corpus construction, benchmark execution producing a winner, Gate promotion, canonical-main write, destructive Git |
| Required evidence | TDD RED→GREEN, determinism/rebuildability, exact pass counts and exit codes, 10-artifact closure, digest self-tests, negative controls (dimension/space/identity), independent review |
| Acceptance gate | the slice may be called `SYNTHETIC_THREE_ARM_PROTOCOL_READY`, **not** benchmark-ready and **not** a winner |
| Expiry / supersession | explicit; superseded by any repaired-candidate amendment or successor grant |

---

## 4. What this grant does **not** authorize

No authentic SigLIP2 Base or So400M use, no acquisition, no MPS/CPU inference, no real corpus/media, no provider
calls, no benchmark run, no winner, no Gate promotion, no canonical-main merge, no PR publication. The absolute hard
stop before authentic V2 SigLIP2 Base validation remains in force.

---

## 5. Minimal alternative if the Owner prefers a narrower step

If the Owner does not want a source slice yet, the narrowest useful authorization is:

> **Accept the 17 grounded decisions and the reviewed r7 candidate as the Gate-1 documentation baseline, keep all 15
> provisional rows `OWNER_DECISION_PENDING` — no source work.**

That yields a consistent, reviewable documentation baseline without any implementation authority.
