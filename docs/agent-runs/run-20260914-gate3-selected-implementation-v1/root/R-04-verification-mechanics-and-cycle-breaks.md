# Root Ruling R-04 — Task-16 verification mechanics, §6 cycle breaks, FR-05 identity interface

**Owner:** Gate-3 root controller (Root Epoch 1)
**Status:** BINDING on all lanes and on the root's own Task 16/17/18 execution.

---

## R-04.a — `scripts/verify-gate3.py` is a FALSE GREEN and must be fixed

L12 measured, and the root reproduces in Task 16, that:

```
python3 scripts/verify-gate3.py     # EXIT 0
```

exits **0** while **2 of its 3 mandatory checks report `FAIL`**. Causes, all confirmed by reading
`src/gate3/verify.py` `run_verification` (lines 38-48):

1. `scripts/verify-gate3.py` `main()` returns `0` unconditionally and never calls
   `mandatory_checks_passed`;
2. its CLI accepts only `--evidence-dir`, so it always takes the **no-subject** branch where
   `rederived=False` and `identity=False`, which is exactly why 2 checks FAIL;
3. `run_verification` writes `verification-report.json` but no
   `mandatory_checks_passed`/overall-verdict field, so a consumer has nothing to read.

Therefore the implementation plan's Task 16 instruction *"Run `python3 scripts/verify-gate3.py` and
require exit 0 before any PASS claim"* is **unsatisfiable as a gate** — it would certify a run whose
own verifier reports failure.

**Rulings:**

1. **FR-06 owns the fix.** Its authorized affected list already includes `scripts/verify-gate3.py`.
   FR-06's GREEN must make the CLI (a) reach a subject-bearing verification path, and (b) exit
   **non-zero** when the verifier's mandatory checks are not all PASS or agreement is not AGREE.
   L05's RED design `R9 (wrapper nonzero exit)` is the corresponding RED and must be part of FR-06's
   integrated RED set.
2. **Task 16 does not trust an exit code alone.** The authoritative check is: run the verifier,
   parse the emitted JSON, and require `attestation.agreement == "AGREE"` **and** every entry of
   `checks` to have `result == "PASS"` **and** the process exit code to be `0`. The root records all
   three observations. A non-zero exit with all checks PASS, or a zero exit with any check FAIL, is
   itself a finding.
3. Until FR-06 is integrated, Task 16 records the wrapper's behaviour as an **observed defect**, not
   as a green gate. It is not acceptable to report Task 16 green on the current wrapper.

---

## R-04.b — `scripts/verify-workspace.sh` cannot gate Gate-3

L12 measured that `scripts/verify-workspace.sh` (280 lines) hard-asserts `branch == main` (L70) and
forbids **all** of `src/gate3/**` (L244-255 requires `src/README.md` or `src/gate0/*`), reporting
`unexpected source file exists outside authorized paths: src/gate3/plan.py`. It also has two
environmental dependencies that are absent here (`external/` for
`build-reference-pack.py --check`; a prototype `.env.local`).

**Rulings:**

1. Task 16 runs only the **Gate-3-applicable offline subset** L12 identified in its memo §6.3, and
   records the remainder as `NOT_APPLICABLE`. Specifically: the secret-audit regex pass and the
   `AUTHORITATIVE_REPORT_INTEGRITY.sha256` check are in scope and must be reported with observed
   output; the two environmental failures are recorded as `NOT_OBSERVED` with their exact reason.
2. The `src/gate3/**` boundary failure is `NOT_APPLICABLE` for this run: the selected branch is
   `experiment/gate3-selected-candidate-v1`, not `main`, and Gate-3 source is the authorized
   payload — not an out-of-scope path. The root records this reasoning explicitly rather than
   passing the script and calling it green.
3. The root writes a **replacement Gate-3 src-boundary check** limited to the selected branch's
   authorized scope, so "no unauthorized scope widening" is still mechanically verified.

---

## R-04.c — The two dependency cycles in contract §6 are broken by phase-splitting

L12 found, correctly, that `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §6 contains two cycles. Both
are resolved by splitting an FR into an earlier and a later closure phase, which the contract's own
wording already implies ("**final** FR-07 claimability closure"). No authority is contradicted.

### Cycle 1 — {FR-07, FR-15}

§6 contains both *"FR-06/08/09/10/14/15 precede final FR-07 claimability closure"* and
*"FR-01/02/04/06/07/11/13/14 precede FR-15"*.

**Ruling — split FR-07:**

| Phase | Scope | Depends on | Position |
| --- | --- | --- | --- |
| **FR-07-A** | source-side receipt binding: exact persisted run manifest, exact selected candidate/attempt, source measurement digest, verifier attestation/subject/stream binding | FR-06, FR-08, FR-09, FR-10-front | **before FR-15** |
| **FR-15** | rendered-output attribution, reverse resolution, full chain | FR-01/02/04/06/07-A/11/13/14 | — |
| **FR-07-B** | final claimability closure including rendered/technical-QC inputs and the full evidence chain | FR-07-A, FR-15, FR-14, FR-10-tail | **last** |

The R07 RED lane's "immediately authorable" cases are FR-07-A; L07's six dependency-blocked cases
are FR-07-B. The contract's §4 FR-07 acceptance list is satisfied cumulatively across A and B, and
§10's "durable manifest/receipt/provenance artifacts exist" is satisfied at B.

### Cycle 2 — {FR-10, FR-14}

§6 contains both *"FR-10 must reflect repaired record shapes from FR-03/04/06/08/11/14"* and
*"FR-06 and FR-10 precede FR-14"*. R-03 already resolved this by making FR-10 two-phase; R-04.c makes
the FR-14 edge explicit:

| Phase | Scope | Position |
| --- | --- | --- |
| **FR-10-front** | restore the twelve frozen Appendix A.1–A.12 bodies verbatim; adopt A.13; extend `schema_subset.py` | before FR-14 |
| **FR-14** | per-item technical-QC admissibility (R-02.b) | after FR-10-front |
| **FR-10-tail** | reconcile producer deltas, confirm A.13 exactness and the canonical blob | after FR-03/04/06/08/11/14 |

---

## R-04.d — FR-05 Stage idempotency identity is a keyword-only parameter

L03 measured that adding the Stage-attempt idempotency identity as an **in-record** field is blocked:
`schemas/gate3/ingress_candidate.json` sets `additionalProperties: false`, a new field breaks
`tests/gate3/test_schemas.py`'s zero-error requirement, and the schema is FR-10-owned.

**Ruling (option a):** the identity is passed as a **keyword-only parameter** to
`observation_group_key(...)` — e.g. `stage_idempotency_key: str | None = None` — threaded from the
caller at the single call site `src/gate3/ingress.py:93`. It is **not** persisted into the A.1
record. The canonical logical identity is `attempt.idempotency_key`
(`schemas/gate3/run_manifest.json:23`) — **not** `producer_attempt_id`, because genuine retries of one
logical Stage attempt must collapse to a single observation group.

Consequence recorded: `scripts/run-gate3-suite.sh:34` currently hard-codes
`attempt_id='sandbox-linux'`/`idempotency_key='sandbox-linux'`, so the canonical source of that
identity is presently a literal. **FR-08 owns fixing that**; FR-05 defines its input contract.

---

## R-04.e — Unlisted critical-path modules

L12 flagged that `src/gate3/attestation.py` (FR-06) and `src/gate3/discriminating.py`
(FR-07/FR-15, reached through `receipt.py`) appear in **no** FR's "Affected" list in contract §4, yet
are on the critical path.

**Ruling:** both are inside the authorization's `src/gate3/**` grant and inside the FRs' required
results (FR-06 requires a complete attestation representation; FR-07 requires the exact B2 wrong-byte
attack to block claimability). They are **in scope**, but a change to either must be reported
explicitly in the owning lane's memo under a `UNLISTED-SCOPE-TOUCHED` heading so the root can record
it as authorized. This is a reporting requirement, not a scope widening.

---

## R-04.f — Root-authored deterministic checks before Task 17

L12 established that **no** placeholder/stale-reference tool and **no** Gate-3 digest-inventory
verifier exist anywhere in the repository. Per repository guidance (AGENTS.md rule 43: use
deterministic/static tooling before spending another reviewer wave), the **root** writes these before
dispatching certifiers:

1. a placeholder/stale-reference scan over the changed Gate-3 surface;
2. the replacement Gate-3 src-boundary/unauthorized-scope check (R-04.b.3);
3. the digest-inventory consistency check required by FR-08's acceptance.

These are root-owned Task 16 artifacts, not lane deliverables.
