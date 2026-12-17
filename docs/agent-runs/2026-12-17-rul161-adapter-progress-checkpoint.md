# VIP-RUL-161 Adapter Progress Checkpoint

**State:** `ACTIVE_CONSOLIDATION`
**Architect direction:** RUL-163
**Stage 2 dispatch:** `NOT_AUTHORIZED`
**Publication:** `DEFERRED`

## Candidate workspace

- Worktree: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline`
- Branch: `codex/vip-rul145-sandbox-qualification-stage1-20261216`
- Local HEAD/tree: `07f0a6b1b475c764019139230d3b5a183d07f8cb` / `f019a0c8366b502bcf100aa68cfee8409d80423e`; work remains uncommitted.
- Qualification remote after `git fetch --prune origin`: `aea21c80365b2c0576dbe278f8c77058a4d55230`.
- Local `main` and `origin/main`: both `8b726fdb38835b808deddf6a654b22575abb3889`.
- Fetched engineering branch ref: `9be8dfe6eb1f2346290d889a79c28e45b3fb9d45`, which still differs from the Architect's independently observed GitHub value `f0f2238a063a93f9da214907b0abcf28aef00896`; neither branch was changed.
- Existing signed RUL-160 chain ending at `a2d5f879175319212fde20bf9ec51659039552d2` remains preserved locally and unpublished.
- Pre-existing untracked `docs/agent-runs/2026-12-17-rul157-final-activation-boundary-plan.md` was left untouched.

## Implemented in the working tree

- Added a closed `Stage2OperationID` to expected-output mapping and fixed the stop/reap contract to account for the manifest's `descendant-NOT_OBSERVED-unless-measured` output.
- Added typed result failures, explicit unavailable-output accounting, and shared sequence validation for output ownership, failure classification, preflight order and admission placement.
- Added a typed, exhaustive `Stage2OperationalPlanBuilder` for the 25 frozen operation identifiers. Process actions use fixed executable paths and fixed arguments; manifest executable/argv fields are not copied into a plan. The planner emits inert plan values only. It does not launch processes, inspect Stage 1 artifacts, touch fixtures, or dispatch the Stage 2 sequence.
- The planner rejects optional detach unconditionally. No boolean option is treated as Owner authorization.
- Added bounded no-follow static system-tool identity inspection code for the eight RUL-160 commitments. This code was not invoked; accepted identity acquisition was not repeated.
- Added synthetic coverage for descriptor executable/argv isolation, closed operation planning, detach rejection, result completeness and admission deadline behavior.

## Verification performed

`/usr/bin/xcrun swiftc -parse` and `/usr/bin/xcrun swiftc -typecheck` succeeded for the harness, static identity source and synthetic test source at intermediate checkpoints.

The final focused binary was compiled using the existing Xcode 27.3 SDK for `arm64-apple-macosx13.0` to:

`apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul161-20261217-09`

Two isolated synthetic checks passed, each with a new `rul159-run-*` child beneath the authorized RUL-157 root:

1. `VIP_SYNTHETIC_TEST_FILTER='operational planner ignores descriptor executable and argv' ... --test-root <authorized-root> --run-id rul159-run-a40f9a00eae74c809a0493358e870009` — `SYNTHETIC_TESTS_PASSED=1`.
2. `VIP_SYNTHETIC_TEST_FILTER='is typed, ordered, and omits separately authorized detach' ... --test-root <authorized-root> --run-id rul159-run-3c821667c0914aa6b88cc25793ff0009` — `SYNTHETIC_TESTS_PASSED=1`.

An earlier focused run failed with `invalidManifest`. Debugging exposed that the manifest declares a descendant-observation output which the typed output map had omitted. The map and synthetic evidence were corrected; the final focused runs passed. No full regression suite has run.

## Blockers to completion

1. **Operational dispatch is not implemented.** The new builder produces inert plans, but there is no concrete operation executor/backend that invokes them. This is deliberate fail-closed progress; RUL-163 prohibits operational dispatch, and RUL-161 design requires a separately authenticated Owner grant. No trusted grant verifier/root exists in this worktree.
2. **Sentinel identity data is underspecified in the frozen manifest.** The app command declares references to user/tmp directory and sentinel device/inode values, but `capture-sentinel-identities-before` declares no outputs. The typed plan therefore represents these as unresolved evidence references; a runnable adapter needs a versioned, reviewed evidence binding. The original RUL-156 manifest was not modified.
3. **Independent review is unavailable so far.** Two attempts to create a read-only native Codex review thread returned `create_thread received invalid arguments`. No subagent review was substituted. Per the accepted workflow, the full regression suite remains held until exact-source review and equivalent-source reproduction are completed.
4. **Final publication verification remains unused.** The RUL-162 single-use verifier grant was withdrawn by RUL-163. No full verifier, additional shasum check, GitHub metadata request, push, or remote readback occurred.

No operational Stage 2 utility, app/helper/control executable, real attempt marker, image, mount, sentinel, listener, network probe, MPS operation, protected runtime, model, media, provider or detach was accessed or executed during this checkpoint.

## Disposition

RUL-161 remains `INCOMPLETE`. Continue only after the exact-source independent review lane is available and the missing authenticated dispatch contract and sentinel evidence binding are resolved within Architect authority. Keep RUL-160 unpublished; do not run the full verifier or push until a fresh exact-candidate authorization is issued.

## RUL-164 additive progress (2026-12-17)

RUL-164 supersedes the open implementation blockers above as follows: F34 is confirmed; a versioned successor manifest and external-owner-authorization/local-contract-binding trust model are approved. The original RUL-156 manifest remains byte-for-byte unchanged. This section supplements the earlier checkpoint and does not rewrite its contemporaneous status.

Implemented since that checkpoint:

- Added `docs/agent-runs/2026-12-17-rul164-stage2-operation-manifest-v2.json` with eight typed sentinel device/inode outputs, exact path/type/content contract, explicit in-process no-follow identity capture, predecessor reference, changed-contract list, unchanged authority boundary and canonical SHA-256.
- Added the strict `docs/agent-runs/2026-12-17-rul164-stage2-activation-record.schema.json` and a Swift local contract validator. The validator records a canonical activation-record digest and explicitly does not authenticate the Owner.
- Added descriptor-relative no-follow synthetic sentinel capture, paired typed evidence validation, exact path/type/content checks, and decimal UInt64 argument binding for the sandbox app.
- Added synthetic activation digest binding to durable test marker contents. Only fresh run-root synthetic markers were used; the real RUL-164 marker was not inspected or created.
- Added v2 manifest closure regressions for the F34 outputs, the descendant output correction, missing producers and missing app dependency paths.
- Added a typed dispatcher/backend boundary behind `VIP_STAGE2_OPERATIONAL_BUILD`, plus a separate exact-detach planner that requires a validated activation and successful post-attempt evidence. The development/test build exposes a compile-time `operationalDispatchAvailable == false`; it has no runtime enable switch.

Current focused evidence:

- Swift typecheck passed for default development mode and with `VIP_STAGE2_OPERATIONAL_BUILD` defined.
- The current development test binary is `.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul164-20261217-07`.
- Four fresh-run focused selections passed: successor manifest digest/closure/builder binding; strict activation record plus synthetic digest-carrying admission marker; no-follow synthetic sentinel capture; development/test dispatch exclusion. Each selected one test and reported `SYNTHETIC_TESTS_PASSED=1`.
- The two RUL-161 focused checks and the earlier failure/fix chronology above remain retained. The full regression is still held.

Still incomplete:

- The typed dispatcher/backend is not yet an end-to-end concrete effects implementation: the per-operation effects implementation (system process handling, listeners, filesystem mutation and evidence readers) remains incomplete. Operational dispatch remains inaccessible in the default development/test binary.
- No genuine independent review has run. The required final source snapshot packet and final candidate identity are pending because source work is still changing.
- No source commit, full suite, verifier, `shasum`, GitHub metadata request or push has occurred. The final candidate remains unpublished.

RUL-164 operational restrictions remain in force: no actual activation record, real marker, operation target, app/helper/control launch, image/mount, live sentinel, listener/network probe, MPS operation, detach, protected runtime/model/media/provider access, or host configuration change.


## RUL-164 exact-candidate review and regression completion (2026-12-17)

The immutable implementation candidate is signed commit `4897a17fbaa35c93c00fee25e6e9b516d8000d20` / tree `5c240a3f10ed314c080fe4ef8df397a5d6d79dd4`. An independent static review of that exact candidate returned `READY`. Its first complete synthetic regression returned exit 1: six passed and the RUL-161 planner fixture failed because it expected the v2-only app operation to plan against the legacy v1 manifest.

The fixture correction is a separate signed commit `c50f591454ec3317aa26b530921d74549950874c` / tree `90da1c21b0122227bceb0dc73ef409c884b3e882`, changing only `Stage2ExecutionHarnessTests.swift`. It asserts the v1 manifest cannot create the v2 evidence-bound app plan and excludes that operation from the remaining v1 planning loop. The exact changed selection passed using binary `.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul164-20261217-14`, run ID `rul159-run-68e2fa4b945f42979d8a50c95b6658d1`, exit 0, `SYNTHETIC_TESTS_PASSED=1`.

An independent follow-up static review of exact candidate `c50f591454ec3317aa26b530921d74549950874c` / tree `90da1c21b0122227bceb0dc73ef409c884b3e882` returned `READY`. It confirmed the delta was test-only and that valid v2 app-plan evidence cases remain covered.

The complete synthetic regression then passed at exact candidate `c50f591454ec3317aa26b530921d74549950874c` / tree `90da1c21b0122227bceb0dc73ef409c884b3e882`: binary `Stage2ExecutionHarnessTests-rul164-20261217-15`, run ID `rul159-run-9148d8d90d164ceca7a21c67f85240ba`, test exit 0, 59 passed, 0 failed (`SYNTHETIC_TESTS_PASSED=59`).

An independent fresh worktree at the same exact candidate reproduced the full suite: worktree `/Users/yusuf/.codex/worktrees/1565/video-intelligence-pipeline`, binary `vip-rul164-rul159-run-797a353c9f84482bba131df5c8662189`, run ID `rul159-run-8b960a886e2a4c7a875986f63f6f218a`, test exit 0, 59 passed, 0 failed. The runner emits the passed total but not a separate collected count. One earlier invocation omitted its required run ID and exited before executing tests; the subsequent compliant invocation used a fresh run ID and is the independent reproduction result.

Both regression executions used the default build with no `VIP_STAGE2_OPERATIONAL_BUILD`; the compile-gated operational backend remained absent. These results establish synthetic regression only. No Stage 2 operation, actual app/helper/control launch, real operational tool, protected runtime/model/media/provider access, verifier, `shasum`, GitHub request, push, remote readback, publication, product acceptance or Gate promotion occurred. Interruption cause remains `NOT_OBSERVED`. The source/review/regression receipt is in `docs/agent-runs/2026-12-17-rul164-source-review-packet.md`.

Publication and final Owner authorization remain pending; this evidence does not authorize them.

## RUL-164 resume and effects-driver completion work (2026-12-17)

`INTERRUPTION_CAUSE: NOT_OBSERVED`. Existing worktree changes were recovered intact; no unfinished source or historical record was reset, cleaned, or overwritten.

The compile-gated `Stage2DarwinOperationalEffects` now has a concrete handler for every operation action emitted by the closed `Stage2OperationalPlanBuilder`: fixed process actions, artifact digests, no-follow path inspection, sentinel identity capture and exclusive creation, loopback-control lifecycle/readiness/positive control, the single qualification-app launch, direct-child stop/reap, bounded evidence capture, and separately authorized exact detach. The app handler reports failure unless the child exits within budget with status zero; stop/reap now requires that same observed zero status. Utility-process timeout cleanup is included in the operation budget, and cleanup applies the single global stop/reap deadline across the identified direct children. Final no-follow leaf opens are nonblocking to avoid hanging on an unexpected FIFO replacement.

The development/test build still compiles out all operational effects and backend code unless `VIP_STAGE2_OPERATIONAL_BUILD` is explicitly defined. No operational effect method was invoked.

Latest verification after these source edits:

- Default development Swift typecheck: `PASS`.
- `VIP_STAGE2_OPERATIONAL_BUILD` Swift typecheck: `PASS` (compile-only; not a launch or behavioral qualification).
- `git diff --check`: `PASS`.
- No test suite was repeated; the four previously accepted focused synthetic selections remain interim evidence. Full regression remains held until the exact integrated candidate receives an independent `READY` review.

The current source candidate is not yet committed or frozen. Independent review, full regression, independent regression reproduction, publication, and Owner authorization remain pending. No full workspace verifier, `shasum` invocation, GitHub request, push, or Stage 2 operation was run during this continuation.

## RUL-168 executable launcher continuation (2026-12-17)

Interruption cause remains `NOT_OBSERVED`. The RUL-168 implementation has been recovered in the authorized qualification worktree without discarding edits. Existing RUL-164 tests and accepted 59/59 synthetic regression/reproduction evidence were not repeated.

Added a compile-gated closed-invocation launcher, bounded no-follow activation/manifest reader, source/build-input/actual-executable digest binding, shared sequence entrypoint, and separately activation-gated detach handling. Development/test builds continue to compile this operational launcher out unless `VIP_STAGE2_OPERATIONAL_BUILD` is supplied; the executable `@main` requires the additional `VIP_STAGE2_OPERATIONAL_LAUNCHER_ENTRYPOINT` define. The source also adds focused synthetic tests for invocation parsing, bounded input, identity mismatches, preflight-before-admission, consumed attempt rejection, and detach denial. A separate additive activation-record v2 schema preserves the historical RUL-164 schema unchanged.

Added a direct local Xcode compiler/link script, deterministic build-input commitment generator, and bounded no-follow static Mach-O identity inspector. The build commitment avoids circularity: it binds source commit/tree, manifest, toolchain link/terminal identity, SDK, target, ordered sources and flags; the final executable digest is measured after link and later bound by an externally supplied activation record. The generator reads only the approved fixed Xcode compiler symlink target (`swift-frontend`), whose link and terminal file types were inspected without executing the runtime. The static inspector reports that signature verification is not performed. No operational launcher was built or executed, no source/test suite has yet run on this new candidate, and no actual activation record or marker was created or inspected.

RUL-164 F35 wrapper failure was reproduced using inert shell commands: zsh rejected a variable named `status` as read-only (exit 1). A corrected capture wrapper propagated `/usr/bin/true`, `/usr/bin/false` and a synthetic exit 42 exactly (`3/3` checks passed). The original F35 direct verifier process exit remains `NOT_CAPTURED`; its wrapper exit 1 and reference-pack skip remain unchanged. The full verifier was not rerun.

RUL-168 exact-source independent review is now the next hard dependency. A first native thread creation request used an invalid argument shape and was not treated as a tool outage; a corrected request is queued as native thread `client-new-thread:c853409d-5692-4450-974c-1123242f089e` for current candidate `412681bb75d064651eca1592ec0a126679f2dd21` / tree `eca567994348cea90297b385fc7a558a20b4617a`. The consolidated future publication/Owner authorization packet is [here](2026-12-17-rul168-final-authorization-and-publication-packet.md). It preserves the exact currently known Stage 1 identities and RUL-164 operation scope while marking final source and launcher hashes pending; it requests no action now.

The 59-case full regression and operational compile/link remain held until the exact frozen source candidate receives `READY`; after that, the launcher may be compiled/linked once and statically inspected only. No actual launcher execution, Stage 2 operation, verifier, `shasum`, GitHub metadata request, fetch, push, network/provider, protected runtime/model/media action, production integration, or Gate promotion occurred.

The independent native source review completed on exact `412681bb75d064651eca1592ec0a126679f2dd21` / tree `eca567994348cea90297b385fc7a558a20b4617a` with `NEEDS_WORK`. Reviewer worktree `/Users/yusuf/.codex/worktrees/994d/video-intelligence-pipeline` verified exact HEAD/tree but was detached, so branch attachment was `NOT_OBSERVED`. Findings: (1) high severity, build scripts compiled the working-tree inputs while embedding `git rev-parse HEAD/tree` without proving those inputs matched that committed identity; (2) medium severity, a failed sequence plus requested detach threw a generic error and hid the operation/failure attribution.

The current remediation generation adds an explicit committed-input guard across ordered Swift sources, manifest and both build scripts, independently checks exact HEAD/tree in the generator, and binds compiler link/terminal path, SDK settings digest and build command digest into the commitment. Both build preparation and static inspection now reject symlinked directory components and require the exact fresh output parent. Failed sequences now return their typed result even when detach was requested, skip detach, and retain attributable operation/failure exit reporting; a synthetic launcher test asserts this behavior. These changes have only diff/syntax/schema static checks; no compiler/test has run. They require a new signed candidate and an independent review against the new exact SHA/tree.

The reviewer returned `READY` for `8e94e0a08eb8fc5add5cfa6512d54258910c07b4` / tree `fa49f0076e04f9b2acf61390f58929a86449aaf7`, source-only; worktree `/Users/yusuf/.codex/worktrees/9663/video-intelligence-pipeline` matched exact SHA/tree, while branch attachment was detached/`NOT_OBSERVED`. At that exact candidate, the default full synthetic suite passed 59/59 and the operational-flag-only focused RUL-168 selection passed 5/5. First test harness launches using malformed run IDs failed before test execution; fresh valid 32-hex run IDs were used for the passing runs.

The authorized one-time operational compile/link attempt at that candidate stopped in the preparation script before `swiftc` invocation: local Python's `Path.write_text` does not accept the `newline` keyword, raising `TypeError`. No launcher artifact was linked or executed. The partial fresh build directory `.../.build/rul157-activation-tests/rul168-operational-launcher-8e94e0a-01` is preserved and will not be reused or cleaned. The preparation script was corrected to use `Path.open(..., newline="\\n")`; this changes the source candidate and requires a new independent READY review and exact-source regressions before one subsequent compile/link. This was not a product/runtime failure and no attempt was made to bypass the review gate.

The corrected helper was independently reviewed `READY` at exact candidate `c276079a5a3db73e2ac95b40251647b31a4b404d` / tree `71a09a96dc1b3eff786dfcff6e3558686085d8d7` (worktree `/Users/yusuf/.codex/worktrees/5683/video-intelligence-pipeline`, attached to the qualification branch). A final test audit found the consumed-attempt regression changed the manifest proposal without recomputing its canonical digest, so it only proved digest-tamper rejection. The synthetic fixture now recomputes and validates a matching canonical digest before asserting rejection of the permanently consumed attempt. This test-only strengthening is in the next source candidate and must receive its own exact-source review before any additional full regression or launcher compile/link.

At candidate `85f64f805882b579682f4084cf12168c41cf028d` / tree `b784a7e34d0cdc5901559d728cc76e42f0c11dcb`, the retained default regression passed 59/59. The five RUL-168 focused tests then produced 4 passes and one failure: the strengthened consumed-attempt fixture raised `invalidManifest` while checking its recomputed digest. The canonicalizer decodes into a typed canonical JSON representation before sorted-key encoding; a raw `JSONSerialization` hash did not reproduce those canonical bytes. Root cause is recorded, not hidden. The code now factors `Stage2SuccessorManifestIntegrity.canonicalPayloadDigest` out of the validator so the fixture and validator use the identical canonical algorithm. This is a new source candidate requiring review and rerun of the exact regressions; no operational handler was invoked.

At exact source candidate `49c07b5c04f37f29c2b21b476a16c82c98759863` / tree `1c0a63e2c916be8308019ae507b986f011b64f6a`, independent review returned `READY`; full default synthetic regression passed 59/59 and compile-gated RUL-168 focused tests passed 5/5. The authorized standalone launcher compile/link then succeeded at fresh output `.../.build/rul157-activation-tests/rul168-operational-launcher-49c07b5-02` with exit 0 and build-input commitment `eff21984a63491a6be56b45550a1e0e8391d202c1c4fdd78e08d742ce6c8886a`. The resulting executable was not run. The first static-inspector invocation stopped before opening the binary because its path guard required the artifact parent to equal the build root, although the authorized layout is one fresh named child beneath that root. The inspector is corrected to accept only a regular artifact inside that exact child, while rejecting symlinked path components. A new exact-source review is required before rerunning static inspection; the existing binary is preserved. No system-tool inventory, app/helper/control, activation record/marker, fixtures, listeners, Stage 2, runtime/model/media/provider, verifier, `shasum`, fetch, push or GitHub request occurred.
