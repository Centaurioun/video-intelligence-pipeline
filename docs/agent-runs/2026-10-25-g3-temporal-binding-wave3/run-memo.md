# Wave-3 run memo — Gate-3 temporal evidence (A-3 / IT-1 / IT-2 / IT-8)

Durable state for `VIP-20261025-G3-WAVE3-TEMPORAL-EVIDENCE` / `GATE3-A3-IT1-TEMPORAL-BINDING`.
Everything below is a measured command result or a file on disk; nothing is a projection.

## Identity

| Field | Value |
|---|---|
| Base SHA (`origin/main`) | `5439bfcc0624d3cb0ceba81bd54e923f0fe95075` |
| Integration branch | `implementation/g3-temporal-binding-wave3-20261025` |
| PR-A branch / head | `implementation/g3-a9-origin-enforcement-20261025` / `3779cad05` — PR #176 |
| PR-B branch / head | `implementation/g3-temporal-binding-evidence-20261025` / `2518f09cc` — PR #177 |
| Worktree | `.worktrees/g3-temporal-binding-wave3` (+ split worktrees for per-PR verification) |
| Baseline suite at base | `1109 passed` (`tests/gate3 tests/vip_fvs`) |

PR-A and PR-B are **independent**: PR-A is the only `src/` change, PR-B is docs + tests only, and neither
depends on the other (verified by running the suite standalone on each branch).

## WBS / task-level status

| Task | Status | Evidence |
|---|---|---|
| IT-0 FFprobe 9.x `packets_and_frames` normalization | already merged | base |
| IT-7 presentation PTS multiplicity + stream admission | already merged | base |
| **A-3** snapshot temporal evidence schema | **PENDING — decision published** | `a3-decision-proposal.md` (PR #177) |
| **IT-1** versioned evidence | **BLOCKED on A-3** — not implemented | no v2 field exists anywhere on the branch |
| **A-9** strict-V1 origin-zero enforcement | **IMPLEMENTED, GREEN** | `3779cad05`, PR #176 |
| **IT-2** presentation-basis VFR | **RED CAPTURED, PENDING A-3** | `test_temporal_vfr_basis_divergence.py`, PR #177 |
| **IT-6** duration/tail policy | **RED CAPTURED, PENDING A-12** | matrix case 10 strict xfail |
| **IT-8** provenance | **STILL PARKED_BLOCKED — A-3 does not unblock it** | `it8-provenance-handoff.md` |
| 12-case test matrix | **V1-authorized subset complete** | 28 passed + 1 strict xfail |
| Independent review | see `independent-review.md` | PR #177 |

## Authority ledger (unchanged by this wave)

- **A-9** `(b)` — resolved and now enforced. Nonzero `elst` origin is refused, never normalized.
- **A-3** `(c)` — the five decisions in `a3-decision-proposal.md` need the contract owner. A-3 is **not**
  approved by this wave, and the wave brief is explicitly not an approval.
- **A-2/IT-2** `(a)` — authorized, but the matrix pins it to v2, so it cannot ship by editing v1.
- **A-7 / A-11** `(c)` — the real IT-8 blockers.
- **A-12/IT-6**, **A-1**, **A-5**, **A-6** `(c)` — untouched.

## Six-cycle status

1. **Verify repository truth** — done: base SHA matched the expected checkpoint; unrelated dirty state in the
   primary checkout was preserved untouched; no `backup/OWNER-DO-NOT-MODIFY-*` directory exists in this
   checkout (`NOT_OBSERVED`).
2. **Reproduce missing evidence** — done: nonzero-origin bind issued valid v1 evidence (the A-9 defect);
   decode/presentation VFR divergence measured in both directions; `duration_consistency` ignored; IT-8's three
   facts already persisted while the verifier reads the wrong source.
3. **Compare contract alternatives** — done: three options against twelve axes, per-field measurability table.
4. **Implement approved work with TDD** — done for the one authorized behavior change (A-9, RED 4 failed / 7
   passed before, GREEN after). Blocked item left unimplemented by instruction, not by omission.
5. **Adversarial verification** — done: 12-case matrix with measured refusal codes, tampered digest/source/
   revision, wrong stream, bad timescale, serialization round-trip, and tripwire proofs both ways.
6. **Independent review and certification** — `independent-review.md`; disposition recorded there and not
   restated here.

## Next READY implementation frontier (no further decisions required)

1. **A-9 follow-through (small):** assert the refusal on the *fixture* and *REAL* consumer routes if they
   currently bypass the binding — measured today as `NOT_OBSERVED` because no product caller of
   `bind_temporal_authority` exists in `src/`.
2. **Stream-identity refusal branch (A-7 partial):** the matrix's `SNAPSHOT_TEMPORAL_STREAM_MISMATCH` path can
   be hardened to refuse when the derivation cannot distinguish sole-video fallback from ordinal resolution,
   without deciding A-7's namespace question.
3. **IT-8 refusal-only hardening** (`(b)` authorized): make the existing provenance guards non-vacuous on the
   REAL chain, which already carries `snapshot_evidence`, while leaving the four fixture-chain tests untouched.
   This is the only IT-8 movement available before A-7/A-11.
4. **Evidence-retention check:** confirm no receipt-consuming path assumes the v1 key set (grep for
   `SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID` callers outside tests).

## Explicit non-claims

No A-3 approval, no v2 evidence, no full C′ composition, no Gate-3 completion, no Gate promotion, no IT-8
unblock, no real/protected media, no provider or model calls, no production export.
