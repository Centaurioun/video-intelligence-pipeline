# Stage-B signed continuation ledger

**Run:** `run-20260913-macos-stage-b-signed-continuation`
**Continuation branch:** `implementation/macos-stage-b-signed-continuation-20260913`
**Base:** `a8e012a67cbe8484d955bdf4bfd921233453f2df`

## Predecessor linkage

- `HISTORICAL_STAGE_B_BLOCKED_HEAD = a8e012a67cbe8484d955bdf4bfd921233453f2df`
- `SIGNING_DIAGNOSTIC = 68c0683ac127ec5bf87cf2c1e1bb73612f803855`
- `STAGE_A_CERTIFICATION = 95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`
- `STAGE_A_CERTIFIED_CANDIDATE = 8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

## Preservation refs verified

- `archive/linux-bwrap-pre-macos-pivot-20260913 = e29af835563bee9a1ca759a2fbeb7d4f1d62f508`
- `archive/macos-native-pivot-base-20260913 = 755f5b2776921d02332fce55b2c1562dce982969`
- `implementation/macos-stage-a-20260913 = 5cf695b47ba03f96984ac955950d57c012b9cef6`
- `implementation/macos-stage-b-app-sandbox-feasibility-20260913 = a8e012a67cbe8484d955bdf4bfd921233453f2df`

## Fresh signing gate

- Exact identity `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`: valid.
- Certificate SHA-256 `94C1D4ED57421E3CA9F4BA861F0610A84E0E25EB9210D83631EA04FA86A8D1C2`.
- Team identifier `VF4LJB772J`.
- `security verify-cert -p codeSign`: PASS.
- Fresh entitlement-free temporary signing probe: PASS (`codesign_exit=0`, strict verify exit 0).

## First execution finding

The preserved shell wrapper’s first build attempt measured a SwiftPM output-path/product-name mismatch: Swift 6.3.3 produced `macos/stage_b/.build/arm64-apple-macosx/release/stage-b-sandbox-runner`, while the wrapper attempted to copy `macos/stage_b/.build/release/StageBSandboxRunner`. This is a bounded wrapper defect; no App Sandbox execution was claimed from that attempt.

## Bounded fixes and measured signed run

- Added SwiftPM `--show-bin-path`/product validation to the build wrapper.
- Added file-URL decoding, Python bytecode suppression, expected model digest
  transport, venv/tool dependency entitlement roots, and denied-ffprobe handling;
  each was covered by focused tests.
- Final signed app executable SHA-256: `d33579ff6d6f933c6b9000ceceb3c15188b9ae57745df28036ef510b52f28840`.
- App Sandbox signed and strict-verified with identity
  `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`, team `VF4LJB772J`.
- Real signed synthetic run exited 0. Python 3.14.7 arm64, SigLIP pooled
  image/text representations dimension 768 finite/non-zero, FFmpeg/ffprobe
  9.0.1, source-native PTS `[0,200,400,600]` with time base `1/1000`, and
  immutable identities before/after matched.
- OS filesystem evidence: declared reads and output write allowed; repository
  write, model write, synthetic-root write, and non-entitled deny-root read
  denied with `errno=1`.
- Remaining terminal gaps: the controller does not materialize the five required
  network probes or an explicit lifecycle record into a Stage-B receipt, and no
  same-signed repeat receipt was produced. Strict terminal disposition:
  `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`.

## Independent certification wave

All three certifiers reviewed the same frozen substantive SHA
`b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3` using Luna Medium in isolated lanes.
Their review-only memos were integrated without production-code changes:

- Authority/safety/preservation: `NEEDS_WORK`; memo
  `lanes/cert-authority.md`, source commit
  `40bdc929dd225f8229bbbd6889147a016e2de757`.
- App Sandbox/security: `NEEDS_WORK`; memo `lanes/cert-security.md`, source
  commit `55c1e3769383afd2db5ed37fc8ad2cf587973fd7`.
- Runtime/science/evidence: `NEEDS_WORK`; memo `lanes/cert-runtime.md`, source
  commit `3d67da83632cc4c4b1022b7b165813115c3940b3`.

The disposition remains `NEEDS_WORK` because required network-probe records,
explicit lifecycle/no-orphan evidence, same-signed-app repeatability, and
schema-complete Stage-B receipt/verifier closure remain unmaterialized. No
`CERTIFIED_CANDIDATE_SHA` is issued.
