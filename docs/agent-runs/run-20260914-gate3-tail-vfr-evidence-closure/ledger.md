# Run `run-20260914-gate3-tail-vfr-evidence-closure`

Bounded Gate-3 repair generation authorized by a direct human turn to close **B1**, **B2** and the
**8 VERIFIED MATERIAL** findings adjudicated in
`docs/agent-runs/run-20260914-gate3-evidence-integrity-closure/CERTIFICATION_OUTCOME.md`.

**This run does not resume, rewrite or reinterpret the closed evidence-integrity certification.** The
prior failure is treated as historical evidence, including its own false "M4 FIXED / GATE B GREEN"
claim, which is retained verbatim in the predecessor ledger.

## Binding identifiers

| Item | Value |
| --- | --- |
| Starting HEAD | `81a752e5c453d4602b1e0cf9a1a9b62a1e70be84` |
| Starting plan blob | `ef3ccbc08e751fce5281b1873fafe8eec11fbc5b` |
| `CANONICAL_CONTRACTS.md` blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (unchanged) |
| Approved design blob | `0e2a5a2b9669cd362360de7b936a458e214838fe` |
| Historical proposal blob | `351a03d896d1b0171b6c66b3e6713d4791e62de3` |
| `origin/main` | `d7ad5a66dec14524de330384fba981b90d62e069` |
| `G3_PLAN_EXECUTION_SHA` | NOT BOUND |
| `G3_TAIL_VFR_EVIDENCE_CERTIFICATION_SHA` | NOT YET BOUND |
| Gate-3 maturity | `M1_CONTRACTED` |

## Preflight (all verified before any edit)

Controller local HEAD == `origin/controller/gate3/portfolio-v1` at the expected starting SHA. Plan,
canonical-contract, approved-design and historical-proposal blobs all match their expected values.
`G3_PLAN_EXECUTION_SHA` is unbound (every occurrence in `docs/agent-runs/` is a statement that it was
*not* bound). No `src/gate3`, `tests/gate3`, `schemas/gate3` or `docs/gate3` path exists — the plan is
still a document and no Gate-3 implementation has been created. No concurrent Gate-3 writer: the
Gate-3 worktree is this one, and the other registered worktrees belong to Gate-0/1/2 and historical
lanes. All failed historical generations preserved.

## Model-policy status (recorded honestly)

AGENTS.md §21 normally requires VERIFIED EFFECTIVE `gpt-5.6-luna` / `medium`. **This human turn
explicitly overrides §21 for this task's repair-review and certification children only.** The harness
runs children on `deepseek-v4-flash` / `high`; no per-call override exists. This is **not** claimed as
Luna Medium compliance and does **not** amend repository-wide policy. Every BLOCKING or MATERIAL
finding used for the final verdict must be independently re-derived by the main controller from
repository bytes or executable probes; child agreement alone is never sufficient.

## Owner rulings driving the repair

- **B1 — tail authority must come from source bytes.** The forbidden pattern is any caller-owned
  dictionary carrying tail authority, including the previous repair's
  `container_measurement={"duration_ts": ...}`. `refine()` must MEASURE the named container bytes
  itself. A caller-supplied `duration_ts`, `nb_frames`, `binding_eligible`, `end_ticks`,
  `container_source_digest`, `extent_state` or `derivation` must have no authority.
- **B2 — discriminating VFR must be persisted, verified evidence.** The receipt gate must consume a
  persisted report produced by real deterministic measurement of a CFR control and the
  non-uniform fixture, not a caller boolean. The decisive property is real
  (`control -> vfr false`, `fixture -> vfr true`), not `basis == measured_span`.

## Repair matrix and current state

| # | Finding | Status | Where |
| --- | --- | --- | --- |
| M-4 | A.8 method/exactness drift | **CODE APPLIED** | `mapping.py`: `METHOD_TOKENS` narrowed to A.8's method enum; new `EXACTNESS_TOKENS`; new `exactness` field (declared last, so positional construction is unaffected); `exactness` emitted by `to_record()` |
| M-5 | A.6 projection not JSON-serialisable | **CODE APPLIED** | `plan.py`: new `_decision_projection`; `to_record()` emits pinned decisions as A.4 records |
| M-7 | ownership guard non-recursive / fail-open | **CODE APPLIED** | `gate_guard.py`: `scan_gate_sources()` with `rglob`, explicit `GATE3_SOURCE_ROOT_MISSING` / `GATE3_SOURCE_SCAN_EMPTY` problems |
| M-8 | ingress admits A.1-invalid enums | **CODE APPLIED** | `ingress.py`: closed-vocabulary enforcement for `assertion_status`, `refinement_eligibility`, `provider_status`; raw claim still preserved in `original_claim` |
| M-1 | `scripts/verify-gate3.py` declared but unspecified | **OPEN** | Task 30 |
| M-2 | `docs/gate3/implementation-receipt.md` staged but never produced | **OPEN** | Task 37 |
| M-3 | Task 30 claims 8 tests, defines 3 | **OPEN** | Task 30 (recount after B1/B2 changes) |
| M-6 | stream identity unbound | **OPEN** | `container.py` (Task 31) + `verify.py` (Task 30) + `receipt.py` (Task 37) |
| B1 | fabricated stream-tail binding | **OPEN** | Tasks 17 / 30 / 31 / 37 |
| B2 | discriminating-VFR caller boolean | **OPEN** | Task 32 (new persisted report) + Task 37 + Task 36 |

**Patch 1 (M-4, M-5, M-7, M-8)** applied via `/tmp/g3v2/patch1.py`; all nine anchors matched exactly
once and `apply.validate` (fences, tables, JSON, Python AST) passed afterwards. Plan grew to 8,003
lines. These four fixes are code-only so far: their **tests are not yet added**, so they are
**NOT yet closed** — closure requires executable evidence per the standing rule.

## Established design decisions for the remaining work

1. **Task ordering.** Task 17 (refinement) precedes Task 27 (fixturegen) and Task 31 (container), so
   Task 17 cannot exercise the tail path with real bytes. The positive/negative **real-byte tail
   binding tests move to Task 31** (the first task where both `container.py` and `fixturegen` exist).
   Task 17 keeps the ordinary-endpoint cases plus the fail-closed cases that need no container:
   missing container path, unmeasurable path, and the two legacy-kwarg `TypeError` proofs
   (`tail=` and `container_measurement=`), which is exactly the "a caller dictionary changed shape"
   guard the owner ruling demands.
2. **B1 API.** `refine(..., container_path: str | None = None)` replaces
   `container_measurement: dict | None`. `recompute_tail` calls
   `parse_iso_bmff_timing(container_path)` itself, requires the measured digest to equal
   `source_content_digest`, requires the measured stream identity to equal `stream_index`, derives the
   tail from MEASURED facts via `tail_end`, and requires the recomputed end to equal the requested end.
3. **M-6.** `parse_iso_bmff_timing` gains `stream_index` and `stream_count` (count of timing-bearing
   `trak` boxes). The verifier requires `subject.stream_index == measured stream_index`; the receipt
   inherits it through the persisted measurement plus the mandatory verifier checks.
4. **B2.** New Gate-3-local `src/gate3/discriminating.py` in Task 32 producing and verifying a
   persisted discriminating-VFR report; `build_receipt` takes a report **path** and opens it.
   `discriminating_vfr_passed` is removed from the production receipt path.

## Next actions (in order)

1. Add the M-4 / M-5 / M-7 / M-8 tests and update affected test counts.
2. B1: rewrite Task 17 refinement block + tests; Task 31 container stream identity + real-byte tail
   tests; Task 30 verifier re-derivation; Task 37 receipt consumption.
3. B2: Task 32 discriminating module; Task 37 receipt gate + script; Task 36 call sites.
4. M-1 (`scripts/verify-gate3.py` producing block), M-2 (receipt writer emits the Markdown receipt),
   M-3 (recount Task 30).
5. Structural validation, then normal system rehearsal, then the falsification-oriented adversarial
   matrix.
6. Freeze `G3_TAIL_VFR_EVIDENCE_CERTIFICATION_SHA` only if every gate is GREEN; then one three-lane
   read-only certification wave; main-controller adjudication with independent re-derivation.
