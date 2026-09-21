# Run ledger — local semantic pilot implementation v1

run_id=run-20260921-local-semantic-pilot-implementation
packet_commit=ea51260bce605ba23971e58a16eac80d931e27db
execution_branch=integration/local-semantic-pilot-v1
execution_base=48d8889e2bc36f808128250bc67e794ff49b43f3
start_main=ec2a223cb127852bc3f1f1e1841bc04a9a66e56f
start_origin_main=ec2a223cb127852bc3f1f1e1841bc04a9a66e56f
start_execution=48d8889e2bc36f808128250bc67e794ff49b43f3
start_origin_execution=48d8889e2bc36f808128250bc67e794ff49b43f3
preexisting_dirty_state=canonical-main-untracked-preserved
model_state=VERIFIED_PRESENT_MATCHING
runtime_state=READY

## Rulings

- Ruling: use the remote execution branch at 48d8889 as the frozen implementation base; the canonical main checkout is not modified.
- Ruling: missing `THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` on the synchronized tree is recorded as NOT_OBSERVED; available packet, AGENTS, sync, and lane contracts remain binding.

## Lane dispositions

| lane | status | disposition | head | memo |
|---|---|---|---|---|
| A-siglip | COMPLETE | INTEGRATED | d7450e4 | lanes/A-siglip.md |
| B-embedding | COMPLETE | INTEGRATED | 3c668db | lanes/B-embedding.md |
| C-embedding-tests | COMPLETE | INTEGRATED | 60870f4 | lanes/C-embedding-tests.md |
| D-local-model | COMPLETE | INTEGRATED | 011da33 | lanes/D-local-model.md |
| D-api-fix | COMPLETE | INTEGRATED | 1014f41 | lanes/D-api-fix.md |
| E-local-model-tests | COMPLETE | INTEGRATED | 03e06e5 | lanes/E-local-model-tests.md |
| F-persistent-cli | COMPLETE | INTEGRATED | d615b15 | lanes/F-persistent-cli.md |
| G-cli-tests | COMPLETE | INTEGRATED | ec3d7b6 | lanes/G-cli-tests.md |
| G-test-fix | COMPLETE | INTEGRATED | 2ac5828 | lanes/G-test-fix.md |
| H-local-semantic | COMPLETE | INTEGRATED | 6310965 | lanes/H-local-semantic.md |
| H-boundary-fix | COMPLETE | INTEGRATED | 35171d3 | lanes/H-boundary-fix.md |
| I-fvs-helpers | COMPLETE | INTEGRATED | 52e006a | lanes/I-fvs-helpers.md |
| J-local-semantic-tests | COMPLETE | INTEGRATED | 13896d8 | lanes/J-local-semantic-tests.md |
| K-authorization | COMPLETE | INTEGRATED | fea1388 | lanes/K-authorization.md |
| L-authorization-tests | COMPLETE | INTEGRATED | 583ad90 | lanes/L-authorization-tests.md |
| L-auth-tests-fix | COMPLETE | INTEGRATED | fc9433f | lanes/L-auth-tests-fix.md |
| M-pilot-report | COMPLETE | INTEGRATED | 2925c9e | lanes/M-pilot-report.md |
| M-report-fix | COMPLETE | INTEGRATED | eb12b43 | lanes/M-report-fix.md |
| N-pilot-report-tests | COMPLETE | INTEGRATED | 8319c4b | lanes/N-pilot-report-tests.md |
| O-identity-adversarial | COMPLETE | INTEGRATED | f4141b2 | lanes/O-identity-adversarial.md |
| O-fix | COMPLETE | INTEGRATED | c046668 | lanes/O-fix.md |
| P-synthetic-e2e | COMPLETE | INTEGRATED | e1a23dd | lanes/P-synthetic-e2e.md |
| Q-regression-map | COMPLETE | INTEGRATED | 467582f | lanes/Q-regression-map.md |
| R-offline-analysis | COMPLETE | INTEGRATED | 76100c9 | lanes/R-offline-analysis.md |
| S-fvs-integration | COMPLETE | INTEGRATED | 55415de | lanes/S-fvs-integration.md |
| T-compliance-watch | COMPLETE | INTEGRATED | fa4d1c8 | lanes/T-compliance-watch.md |
| final-fix | COMPLETE | INTEGRATED | ce5fb26 | lanes/final-fix.md |
| recert-a | COMPLETE | INTEGRATED | e0fd2bb | lanes/recert-a.md |
| recert-b | COMPLETE | INTEGRATED | ebf6622 | lanes/recert-b.md |
| recert-c | COMPLETE | INTEGRATED | 072d366 | lanes/recert-c.md |

## Final verification

- Aggregate authorized local/synthetic suites: 442 passed, 10 skipped.
- FVS suite: 83 passed; persistent-index suite: 179 passed, 10 skipped; Gate-0: 179 passed; Gate-3 synthetic: 1 passed.
- No model/media/provider/network execution or dependency installation performed.
