# NT5-P5 POINT Model-Free Qualification Freeze

- Authority: Principal Architect Ruling 098.1, as relayed in the parent task and its subsequent binding coverage audit.
- Candidate base: `f72a953ff0db05c9420380d7407314ef320a6b0a` (accepted P4).
- Scope: AC98-01..10 acceptance suite; persisted synthetic schema-v2 POINT index; deterministic test encoder only; no production changes.
- Fixture commitment: reuse the P2 attested persisted-index fixture builder, which writes a real SQLite/vector generation, immutable source bytes, reference registry/image, metadata snapshot and fixture attestation into `tmp_path`; it never reads archive media or loads model weights. Encoder behavior is deterministic and instrumented.
- Formal command: `pytest -q tests/vip_fvs/integration/test_reference_e2e_qualification.py` using the existing cached CPython 3.13.18/MCP 2.3.0 environment.
- The first 10-test pass is retained as a **pilot coverage iteration**, not as formal qualification (`pilot_ac98_initial.log`, `.exit`). The next run is the first formal run after this expanded freeze.

## Frozen acceptance matrix

| AC | Frozen obligation | Planned proof |
|---|---|---|
| AC98-01 | Positive persisted POINT retrieval | Real P2 engine ranks attested persisted vectors; deterministic encoder invoked once. |
| AC98-02 | Deterministic ranking, commitments and complete result shape | Stable ranking, target attestation/snapshot commitments and canonical payload parity. |
| AC98-03 | CLI/MCP/Bridge exact result parity | For one persisted fixture and shared product handler, compare canonical serialized result from CLI, MCP adapter and Bridge dispatch byte-for-byte after documented CLI-only runtime field removal. |
| AC98-04 | Candidate-bound visual inspection and verified query provenance | Pass actual P2 candidate identity into visual evidence tool; reconcile exact session history to reference digest and candidate identity; verify `MATCHED` evidence and source PTS/timebase. |
| AC98-05 | No synthetic user query or fusion claim is invented | Retained history has `original_query=None`, `rrf_score=None`, dense-only score, and no query text. |
| AC98-06 | Metadata-only disclosure is denied | Metadata-only scope must fail before reference bytes are read or encoder executes. |
| AC98-07 | Symlink and unauthorized-reference refusal | Symlinked reference and unregistered opaque reference both fail closed before encoder execution; malformed persisted binding also refuses. |
| AC98-08 | Empty retrieval is distinct from integrity failure | Valid empty index returns `NO_MATCH`; invalid generation attestation raises a refusal. |
| AC98-09 | Stateless CLI abstention and ambiguous-session provenance | CLI remains stateless (its result cannot be matched to history without a retained session); empty history yields `NOT_OBSERVED`; conflicting session rows yield `AMBIGUOUS` with no fabricated query. MCP startup registers and invokes tool. |
| AC98-10 | Normal Bridge startup, retained trace and source immutability | Construct through `_build_server`, invoke JSONL request, reconcile trace, and hash immutable fixture source before/after. |

## Frozen test inventory

The module is `tests/vip_fvs/integration/test_reference_e2e_qualification.py`. It contains one or more focused tests mapped to each AC; exact node inventory is frozen before formal execution in `collected_test_inventory.txt`. No expected failure is seeded and no RED is manufactured. Any genuine production defect is reported as a finding; no production edits are authorized.
