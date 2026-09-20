# FVS milestone ledger

- Run: `run-20260921-functional-vertical-slice-milestone`
- Base: `c3c7420dd14004451ef6d827369ad72176065972`
- Branch: `integration/functional-vertical-slice-v1`
- Main start sync: canonical `main` and `origin/main` equal at `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`; pre-existing untracked state preserved.
- Execution worktree: `/Users/yusuf/.codex/worktrees/fvs-integration/video-intelligence-pipeline`

## Lane states

| Lane | State | Commit | Tests | Disposition |
|---|---|---|---|---|
| A source adapter | INTEGRATED | `725cd73f` (from lane `753b4ac2`) | 24 passed incl Gate-0 subset | INTEGRATED |
| B persistent-index closure | INTEGRATED | `65267f31` + `b6f05216` (lane source `86b98c2e` + `335ad40f`) | byte-match/AST/compileall/exact-top-k smoke PASS; pytest/Pillow unavailable | INTEGRATED; expose `experiments` on import path and rerun regressions |
| C retrieval adapter | INTEGRATED | `23041610` (from lane `aed06a1b`) | py_compile + diff check PASS; pytest deferred | INTEGRATED; validate after persistent-index closure |
| D Gate-3 closure | INTEGRATED | `b8e73b47` (from lane `277240c6`) | import smoke PASS; pytest unavailable in lane | INTEGRATED; rerun focused pytest after environment setup |
| E refinement adapter | INTEGRATED | `e722a782` (from lane `eaa5b8e1`) | 3 passed via uv; py_compile + diff check PASS | INTEGRATED; run Gate-3 regression subset |
| F editorial/edit-plan bridge | INTEGRATED | `45da2923` (from lane `a74426d3`) | py_compile + diff check PASS; pytest unavailable | INTEGRATED; rerun focused tests after pytest setup |
| G synthetic fixtures | INTEGRATED | `e34c473e` + `47cff03c` (source `9c60b6aa` + memo) | recipe materialization smoke + diff check PASS | INTEGRATED |
| H coordinator/CLI skeleton | INTEGRATED | `fe9af303` (from lane `c13ef6f9`) | compileall + CLI fail-closed smoke PASS | INTEGRATED; concrete wiring remains later frontier |

## Main rulings

- Ruling: use the owner-approved hybrid rolling-frontier schedule; independent lanes work in isolated child worktrees and main integrates commits in dependency order.

## Second frontier

| Lane | State | Commit | Tests | Disposition |
|---|---|---|---|---|
| I coordinator completion | INTEGRATED | `6b966be9` (from `65588abd`) | compile/smoke; full FVS later PASS | INTEGRATED; main added default synthetic service wiring |
| J end-to-end integration | INTEGRATED | `6bd4ba52` (from `4767045a`) | compile/diff; full FVS PASS | INTEGRATED |
| K CLI acceptance | INTEGRATED | `0b93fd45` (from `e4da60ef`) | compile/diff; actual CFR/VFR CLI PASS | INTEGRATED |
| L provenance adversarial | INTEGRATED | `2b7c04b4` (from `16b1c006`) | full FVS PASS after main validation fix | INTEGRATED; digest-shaped logical revision now rejected |
| M temporal adversarial | INTEGRATED | `6999a25d` (from `992b4dc4`) | full FVS PASS | INTEGRATED |
| N editorial adversarial | INTEGRATED | `8b3a62da` + `f7276ccd` (from `d34ae86b` + memo) | full FVS PASS | INTEGRATED; fixture-addressed authority downgraded fail-closed |
| O receipt/QC adversarial | INTEGRATED | `3fa86c12` (from `2b31224a`) | full FVS PASS | INTEGRATED |
| P cross-subsystem regressions | COMPLETE | `c7ac638e` (from `2405d95a`) | Gate-0 22; persistent 76; FVS 40 | COMPLETE; planned focused subsets pass |

## Main remediation

- Fixed fixture import path in the integration test, added concrete local/synthetic coordinator services, preserved VFR stream time-base metadata, rejected digest-shaped logical revision IDs, and kept fixture-addressed human decisions non-export-authoritative.

## Whole-branch review

- Initial review memo: `docs/agent-runs/run-20260921-functional-vertical-slice-milestone/lanes/WHOLE_REVIEW.md` — two blockers fixed (Gate-0 invocation and no-fake fail-closed).
- Scoped rereview memo: `docs/agent-runs/run-20260921-functional-vertical-slice-milestone/lanes/WHOLE_REREVIEW.md` — one load-bearing blocker remains: the synthetic coordinator still fabricates retrieval/refinement/editorial/render/verification/QC/receipt records instead of invoking the implemented adapter/Gate-3 owners.
- Ruling: stop with `*_NEEDS_WORK` after the bounded remediation/review budget; preserve the passing tests and all evidence, and require a follow-up implementation pass to replace synthetic record fabrication with real adapter/Gate-3 calls.

## Closure continuation

- Frozen continuation base: `3cbf7d89`; execution branch was pushed before new work.
- Source-chain diagnostic: `887d610d`; receipt diagnostic: `f9bb23d4`; both root causes confirmed.
- Source-native refinement and persisted verifier path integrated: `d33b5829`.
- Authoritative Gate-3 receipt evidence chain integrated: `bcc773aa`; concrete inventory and standalone probe integrated: `0b7fecc3`, `07817bc`, `221b5a96`.
- Final whole-branch review: `b1a9fd53` lineage, PASS with no blockers; deferred only historical persistent-index full-suite collection references absent `cli`/`embedding` modules.
- Fresh checks: FVS 42 passed; Gate-0 179 passed; persistent focused 138 passed / 10 skipped; Gate-3 synthetic 1 passed; CFR/VFR CLI 2 passed.
- Final execution sync: local `b1a9fd530994b6fa2839ee45314b2465e6a5b926` equals `origin/integration/functional-vertical-slice-v1`; canonical `main` remains `483aa6737df128486d1592b9d7334fce9506fb23` and equals `origin/main`.
