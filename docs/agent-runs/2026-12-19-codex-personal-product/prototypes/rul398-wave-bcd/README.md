# RUL-398 Waves B/C/D — Generated Model-Free Evidence

Environment is the qualified Python 3.13.18 arm64 interpreter in the parent ruling packet. `wave_bcd.py` and `client_semantics.py` are generated fixtures; no model, media, external service, package download, persistent process or production application is used.

## Observations

- **B global resource lock:** two release-specific runtime directories contend on a single shared lock path; exactly one of two simultaneous contenders was admitted. Matching release identity is accepted and mismatched release identity rejected in a simple negotiation record. This is not a full Desktop/MCP IPC integration.
- **P09 worker crash:** a direct child acquired the resource lock and exited with status 77; its parent reaped it and then acquired the now-free lock. This only establishes child-process wait/reap behavior in the fixture.
- **C scheduling:** original P03–P08 asyncio fixture reran with zero assertions failing. The sustained fairness fixture scheduled 60 always-eligible generated requests, 30 per client, alternating with at most one intervening other-client request. Capacity bookkeeping records queued cancellation and disconnect cleanup; it does not model real socket disconnects in this added sustained trace.
- **D protocol:** a generated AF_UNIX asyncio reader handled partial/malformed/oversized/stalled inputs; a separate lifecycle coroutine ticked while the stalled client timed out. Oversize input was rejected. The compact probe does not establish production framing behavior or broad malformed corpus coverage.
- **D resource:** a touched 24 MiB allocation produced a 52,887,552-byte `ru_maxrss` reading in platform units. The limit was not calibrated as a product threshold and is not a memory ceiling qualification.
- **P15 emergency stop:** the three phase rows are contract-state assertions (construction, inference, idle), not process-level injected stop experiments. Mark P15 runtime qualification incomplete.

## Explicit limits

This wave does not establish integrated behavior, actual application service behavior, native model teardown, system-wide memory pressure safety, independent process monitoring against blocked production inference, or production process identity. The emergency-stop matrix is descriptive contract modeling and must not be counted as an executed lifecycle test. Continue Wave E and improve P14/P15/P17 before assembling the final CP04 packet.
