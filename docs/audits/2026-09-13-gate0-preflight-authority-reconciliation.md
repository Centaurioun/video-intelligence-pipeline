# Gate-0 Prerequisite Preflight — Authority Reconciliation

**Date:** 2026-09-13  
**Canonical authority checked:** `main@2dcea7bed61c81657e8d6372b7b7a79a8fcbf9d1`  
**Planning preflight evidence checked:** `planning/superpowers-orchestration-v2@aba43be1b9462656575c8450ee2b910ace5290df`  
**Scope:** independent reconciliation of the non-invasive prerequisite preflight; no Gate-0 execution, protected-media access, model/runtime installation, provider/cloud call, or Gate promotion.

## Conclusion

The planning preflight correctly identified the current macOS host and semantic-model prerequisites as blocked/not established, but its additional claim that the executable Gate-0 T00–T11 runtime surface is absent is invalid because it inspected the historical planning-branch code tree rather than canonical `main`, which is the technical source of truth for current implementation state.

Therefore the preflight verdict must not be carried forward as `BLOCKED_HOST_AND_MODEL_AND_IMPLEMENTATION`.

The independently reconciled state is:

- **host/sandbox:** blocked on the current macOS host for the frozen literal Linux `/usr/bin/bwrap` + `/usr/bin/python3.11` boundary;
- **semantic model/runtime:** blocked/not established; canonical config still carries placeholder model identity, weights/processor provenance, space ID, and dimension;
- **Gate-0 executable implementation:** present on canonical `main`; synthetic maturity remains `M3_SYNTHETIC_READY`;
- **real host execution, real decoder/media behavior, real model feasibility, and scored retrieval:** still `NOT_OBSERVED`;
- **Issue #17:** remains inactive.

## Canonical implementation evidence

At canonical `main@2dcea7bed61c81657e8d6372b7b7a79a8fcbf9d1`:

- `scripts/gate0-run.sh` exists and enforces the configured literal `/usr/bin/bwrap` and `/usr/bin/python3.11` boundary before dispatching through the launcher-attestation path;
- `src/gate0/cli.py` exists and exposes the ordered Gate-0 command surface including prepare, inventory, split, label, preflight, extract, embed, rank, evaluate, report, and repeat;
- `docs/gate0/implementation-receipt.md` exists and records the bounded T00–T11 synthetic implementation, cumulative synthetic test/verifier evidence, and the later Issue #14 launcher-evidence closure;
- `config/gate0/default.json` remains intentionally placeholder-bound for the real semantic model and literal host/runtime identity until real prerequisites are established.

These files contradict the planning-audit sentence that the repository contains only a T01 structural scaffold. That sentence is a branch-authority error, not a current implementation fact.

## Planning preflight evidence retained

The following planning-host observations remain useful and are not invalidated by the branch-authority correction:

- current planning host is macOS/arm64 and does not have literal `/usr/bin/bwrap` or `/usr/bin/python3.11`;
- no eligible already-existing Linux environment was observed during that bounded preflight;
- canonical config still has `model_identity=NOT_OBSERVED`, null weights digest, zero processor digest, `space_id=NOT_OBSERVED`, and dimension `0`;
- no complete locally verifiable Gate-0 text-to-image embedding model/runtime/license package was established;
- corpus identity, corpus-processing authority, split feasibility, human labelers/adjudicator, frozen query sets, real source-native probing, real network-deny observation, and real resource behavior remain unresolved as classified in the preflight.

## Corrected prerequisite interpretation

| Prerequisite | Reconciled state |
|---|---|
| Canonical Gate-0 executable runtime surface | `READY` at synthetic implementation level / real execution still `NOT_OBSERVED` |
| Exact Linux bwrap/Python boundary on current planning host | `BLOCKED_PREREQUISITE` |
| Local semantic model identity/license/weights/runtime | `BLOCKED_PREREQUISITE` |
| Real model smoke feasibility | `BLOCKED_PREREQUISITE` |
| Exact real execution Python/dependency environment | `BLOCKED_PREREQUISITE` until eligible host/runtime is identified |
| Network-deny host observation | `BLOCKED_PREREQUISITE` on current host |
| Source-native PTS/time-base real-media observation | `NOT_OBSERVED` and authorization-dependent |
| Corpus identity/split/query/labeling inputs | user input/authorization dependent |
| Synthetic artifact/verifier/CLI paths | `READY` on canonical `main` |
| Real-run artifact production/verifier closure | `NOT_OBSERVED` until valid real execution |

## Immediate next action

Do not activate Issue #17 yet.

First run a corrected, canonical-main-aware prerequisite reconciliation/preflight that:

1. treats canonical `main` as implementation authority and the planning branch only as the home of planning/audit artifacts;
2. removes the false implementation-missing blocker;
3. preserves the real host and model blockers unless new evidence clears them;
4. does not access protected media, download/install anything, or execute a scored Gate-0 run;
5. produces a corrected prerequisite matrix and states the smallest next authorization/input set required from the user.

No architecture or frozen Gate-0 contract change is implied by this reconciliation.

`GATE0_PREFLIGHT_AUTHORITY_RECONCILIATION_REQUIRES_CORRECTED_MATRIX`
