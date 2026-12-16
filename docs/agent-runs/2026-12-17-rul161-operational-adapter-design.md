# VIP-RUL-161 — Concrete Operational Adapter Design and Six-Cycle Refinement

**Authority:** RUL-161 implementation authorization
**Status:** design frozen for implementation in the existing harness source/test files only
**Real Stage 2 dispatch:** `NOT_AUTHORIZED`

## Decision

Keep one shared typed operation sequence and inject its side-effect backend. The synthetic backend drives the same orchestration and validates outputs/events without opening real artifact, filesystem, network, or process targets. A separate operational backend maps the closed `Stage2OperationID` enum to fixed absolute tool paths, fixed argument builders, and typed evidence parsers. No descriptor string or manifest executable field becomes a process executable. Operational construction is internal to the harness and is gated by a denying-by-default authority verifier; the RUL-161 test runner exposes only synthetic execution.

The real durable marker is `apps/macos/VIPSandboxQualification/.build/stage2/attempt-rul156-20261216-b.consumed`. It is a sibling of the attempt directory and is written by `DescriptorRelativeWriter` rooted at the verified `.build/stage2` directory, using exclusive no-follow creation and durability before the global clock and first attempt fixture mutation. This matches `AttemptRegistry`'s `attempt-<id>.consumed` naming and preserves prior markers. The existing manifest's per-attempt root remains `.build/stage2/rul156-20261216-b/`. Neither real path is read or mutated in this task.

RUL-160's eight tool SHA-256 values become a fixed immutable identity table. Operational SHA operations use the existing in-process `CryptoKit` implementation over no-follow file descriptors, preserving the same canonical lowercase SHA-256 output without running `shasum`. The original RUL-156 manifest remains unchanged; a versioned companion records this implementation binding.

Code cannot independently authenticate a future Owner grant without a separately provisioned trust root or signed authorization artifact. A boolean, manifest field, CLI option, or caller-created Swift value is not Owner authority. The operational backend therefore remains unavailable in development mode; any future authorized activation must provide an externally authenticated grant bound to the reviewed source, compiled launcher, manifest, artifacts, tool identities, exact attempt, paths/endpoints, timing, preservation rules, and separately granted detach. RUL-161 does not provision that trust root.

## Six-Cycle refinement

1. **Scope and authority:** Keep the accepted App Sandbox design, Stage 1 identities, manifest semantics, evidence taxonomy, timing, and exclusions fixed. Reject any attempt ID other than `rul156-20261216-b`; permanently reject consumed `rul147-20261216-a`.
2. **Shared behavior:** Drive synthetic and operational backends through the same ordered operation enum and orchestration state machine. Synthetic events must prove order and expected evidence; no success-only rehearsal path is introduced.
3. **Authority and admission:** Complete read-only preflight, validate externally verified authorization, exclusively and durably create the sibling marker with a bounded admission deadline, mark the ID consumed, start one monotonic global clock, then permit the first fixture mutation. Any ambiguous marker durability fails closed with no retry.
4. **Side-effect map:** Use exhaustive typed builders for only the frozen codesign, in-process SHA-256, mkdir, hdiutil, diskutil, PlistBuddy, df, stat, app, helper/control operations. Bind every path, output, timeout, lifecycle and evidence predicate to frozen constants; reject unknown IDs, dynamic binding failures, incomplete output and late completion.
5. **Lifecycle and evidence:** Reuse existing bounded output, direct-child supervision, descriptor-relative writer and read-only evidence capture contracts. TERM/KILL/reap applies only to identified direct children. Descendants remain a separate observed/not-observed result. Optional detach requires a separate authority predicate after evidence capture.
6. **Verification and publication:** Add synthetic tests against the shared sequence for success, rejection/failure at every boundary, authority and identity mismatches, durable admission/restart, arguments/evidence, listener/control/process deadlines, partial evidence, detach, and operational-backend inaccessibility. Preserve all 42 existing checks. Require exact-candidate independent review and equivalent-source reproduction before the full suite; publish only reviewed source/docs in signed non-force commits.

## Verification boundary

No operational backend construction or invocation, Stage 2 process, restricted utility, app/helper/control, real marker, image, mount, sentinel, listener, network probe, MPS operation, runtime/model/media access, or detach is allowed under RUL-161. Compilation and synthetic tests may use only fresh uniquely named outputs and run directories under `apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/`. Historical RUL-155/RUL-156 outputs are preserved and not inspected.
