# P4-POINT interface candidate 094E

This record accompanies the signed P4-POINT production review candidate on branch `codex/vip07-p4-point-094`.

- Final production candidate under review: `397bd6c98fb7f0ba663c76d55555e02ade652c9a` (tree `207ff377cd7d712ef4cd406f4fe1cac68fd28cbe`).
- Implementation commit: `f9748ac9`; signature verifies.
- Engineering evidence advancement `19b155a48a5875152f78c4403a4538cc3ac60b18` is an ancestor of the candidate; signed merge commit is `397bd6c9` and verifies.
- Frozen AC94 test blob remains `aa0272ff602b81e77fbaec1ed240ae3dccb326e2`. The 094C P4 test-only checkpoint artifacts are retained in the final tree.
- Candidate implements the server-owned image-reference retrieval entrypoint across CLI, MCP and Bridge, bound to P2 without changing P2. The public CLI request contains only `--reference-id` and `--top-k`.

See [execution ledger](execution_ledger.md) for exact commands, results and environment boundaries. Raw captured outputs and exit codes are alongside this file and listed in `SHA256SUMS.txt`.

The Principal Architect has authorized signed publication for independent review. This is a review candidate, not P4 acceptance. Full dependency-lock reproducibility remains `NOT_ESTABLISHED`; prior network egress remains `NOT_OBSERVED`; MCP 1.30.0 compatibility remains `NOT_QUALIFIED`; real-model and protected-archive execution remain `NOT_AUTHORIZED`.
