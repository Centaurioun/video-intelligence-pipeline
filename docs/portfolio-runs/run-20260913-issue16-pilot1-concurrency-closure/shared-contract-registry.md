# Shared-contract registry binding

The continuation consumes the exact Pilot-1 contract epoch from
`PILOT_BASE_SHA=57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`:

| contract | SHA |
|---|---|
| canonical-contracts@pilot1 | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| gate0-experiment@pilot1 | `55a90e54580f116119103e4d8231f73dfc1d7f0d` |
| implementation-spec@v1.1.1 | `eec0e1cdc5de679863652b2de19863367b80998b` |
| gate0-config@pilot1 | `4b231f041883a6cf4d8c587d4f95e5e832faf40d` |
| gate0-schema@pilot1 | `7d1bf9065019b46c8290d00f9b9740f02989910a` |

All five were recomputed from the continuation and match. No shared contract,
schema, or production/runtime path is changed by Issue 16.
