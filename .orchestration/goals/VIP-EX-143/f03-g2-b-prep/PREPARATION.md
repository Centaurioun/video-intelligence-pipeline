# VIP-F03-G2-B-PREP-001 — Aggregate Library over stdio

**Disposition:** Architect accepted the preparation with binding amendments under VIP-EX-150. The six amendments below are incorporated in `f03_g2_b_stdio_harness.py`; the amended artifact and exact attempt are preregistered here and in the Goal records. Conditional operational release is effective only after the stated preflight succeeds.

**Frozen candidate:** `684ae454e1c036730cb6dd863f03672edad2738c` / tree `31751929dc54881dfc1cf85172c0a389f2148114`.
**Attempt:** `VIP-F03-G2-B-001`.
**Original submitted harness SHA-256:** `eb75569411124faed75b329c57f2d1b3727d58a8341dca45922763165628f7f9` (preserved in parent commit `650c620ffc6aa8771bf199f193ab0b6e90294d75`).
**Amended harness SHA-256:** `66c99d7a0b774e7a58d6d3e8eb33ff752ea93f0c9eb6e02530ac131d59e6def0`.

## Six binding corrections

1. **Canonical scratch:** `/tmp` resolves on this host to `/private/tmp`. Create the owner-only attempt root beneath `/private/tmp`, verify owner UID and mode `0700`, and bind the authorization/session identity to this canonical path.
2. **Exact artifact execution:** materialize the approved harness artifact into the attempt scratch directory, verify its hash against this preregistration, and invoke the resulting absolute path. Keep `cwd`, imports and product code bound to the frozen E03 source worktree. Never merge governance files into that candidate.
3. **Authorized member identity:** the synthetic executor copies generation, revision, occurrence, source revision, source digest and temporal-binding identity from the existing authorization fixture's one declared synthetic member. The client independently derives expected fields from that same fixture and checks exact equality. PTS interval `45..90` and `1/30` timebase are synthetic protocol values, not observations of source media.
4. **Refusal/accounting:** the second valid query is issued while the authorization remains unexpired. The receiving side requires one successful response and one exhausted-budget refusal. The child receipt records exactly one executor invocation; the durable debit ledger must have exactly `RESERVED`, `CONSTRUCTOR_CLAIMED`, `CONSTRUCTOR_COMPLETED`, `OUTCOME` in that order, with no additional debit/constructor event caused by the refusal.
5. **Normal lifespan and retirement:** before any fallback `close()`, capture whether `_serve()` returned normally and whether the server lifespan had already closed the session. Record executor count, PID and ledger events. Retain fallback cleanup solely for safety, require normal closure before fallback, and verify that the named child PID is no longer live after stdio context exit. Transport does not expose a child return code here, so that remains `NOT_OBSERVED`.
6. **Client response contract:** use the installed client model's `is_error` accessor, verify the exact sole tool schema, one successful typed hit, exact query/snapshot/compatibility commitments, fixture source identities, `binding_eligible=false`, and no scratch-path disclosure.

The harness source and all records are governance artifacts. No product source or tracked test source is modified.

## Exact bounded attempt

Use the existing verified candidate checkout and offline runtime:

```sh
SOURCE=/Users/yusuf/.codex/worktrees/vip-f03-g2-a-001/video-intelligence-pipeline
RUNTIME=/private/tmp/vip-f03-g2-a-001/runtime
ROOT=/private/tmp/vip-f03-g2-b-001
SCRATCH="$ROOT/scratch"
HOME_DIR="$ROOT/home"
HARNESS="$SCRATCH/f03_g2_b_stdio_harness.py"
```

Preflight must verify the source HEAD/tree/clean state, Python and installed MCP client response accessor/schema representation, runtime import/lock integrity, canonical scratch-parent owner/mode, absence of an existing G2-B attempt/process, attempt-path absence, and available space under the approved 256 MiB cap. Create `ROOT`, `SCRATCH`, and `HOME_DIR` with owner-only permissions; materialize the exact artifact and check the preregistered hash. Set the harness environment expectations from the fixture in-process; never supply ambient VIP trust/activation variables.

The one allowed launch is the absolute-path equivalent of:

```sh
env -i HOME="$HOME_DIR" TMPDIR="$SCRATCH" \
  PATH="$RUNTIME/bin:/usr/bin:/bin:/usr/sbin:/sbin" \
  PYTHONPATH="$SOURCE/src:$SOURCE/experiments:$SOURCE/tests/vip_fvs/unit" \
  PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 \
  VIP_G2B_SOURCE="$SOURCE" VIP_G2B_SCRATCH="$SCRATCH" \
  "$RUNTIME/bin/python" "$HARNESS"
```

The harness internally starts one independent MCP stdio child and makes exactly two tool calls: one authorized synthetic success and one exhausted-budget refusal. The executor is synthetic; no real model, provider, media, archive or network activity is involved. Ceiling: one harness invocation, one MCP child start, one synthetic executor call, two tool calls, 120 seconds, 256 MiB aggregate scratch, zero retries. The external supervisor must terminate the attempt on deadline; preserve the process census and observed return/retirement status. If any preflight predicate fails, stop before launch. If the attempt fails after launch, preserve all evidence and stop; no retry is authorized.

## Acceptance ceiling

`F03_G2_B_ACCEPTANCE_READY` can establish aggregate-library handler success, refusal, debit accounting and lifecycle over actual interprocess stdio with an explicitly synthetic executor. It cannot establish ordinary model-backed aggregate-library CLI startup, semantic retrieval quality or real-source usefulness. No G2-A rerun, extra startup test, product/test edit, model, source media or external provider is in scope.
