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

