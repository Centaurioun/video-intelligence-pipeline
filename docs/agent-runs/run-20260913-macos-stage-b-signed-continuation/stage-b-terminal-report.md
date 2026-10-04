# Stage-B Signed Continuation Terminal Report

**Run:** `run-20260913-macos-stage-b-signed-continuation`  
**Disposition:** `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`

## Authority

- Continuation base: `a8e012a67cbe8484d955bdf4bfd921233453f2df`
- Historical Stage-B blocked head preserved unchanged.
- Signing diagnostic: `68c0683ac127ec5bf87cf2c1e1bb73612f803855`
- Stage-A certification closeout: `95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`
- Stage-A certified candidate: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`
- Preservation refs verified at the exact SHAs recorded in the run ledger.

## Signing and bundle

- Identity SHA-1: `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`
- Certificate SHA-256: `94C1D4ED57421E3CA9F4BA861F0610A84E0E25EB9210D83631EA04FA86A8D1C2`
- Team identifier: `VF4LJB772J`
- Fresh identity and `security verify-cert -p codeSign`: PASS.
- Entitlement-free signing preflight: PASS.
- App bundle: `/private/tmp/vip-stage-b-signed-build5/StageBSandboxRunner.app`
- Main executable SHA-256: `d33579ff6d6f933c6b9000ceceb3c15188b9ae57745df28036ef510b52f28840`
- Bundle identifier: `org.centaurioun.video-intelligence-pipeline.gate0.stageb`
- Strict/deep codesign verification: PASS.
- Effective entitlements: `com.apple.security.app-sandbox=true`; exact
  read-only exceptions for source, Python venv/Cellar dependencies, model,
  synthetic root, and FFmpeg dependencies; exact output read-write root only.
  Network client/server and inherit entitlements are absent.
- Designated requirement binds the bundle identifier, Apple Development leaf
  common name, and Apple anchor.

## Real signed synthetic execution

- Runner exit: `0`.
- Child inheritance: `APP_SANDBOX`, worker child exit `0`.
- Python: CPython `3.14.7`, native `arm64`; interpreter digest
  `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`.
- Dependency lock digest: `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`.
- Model: `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`.
- Model weights SHA-256: `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.
- SigLIP CPU smoke: image/text vectors dimension `768`, finite and non-zero.
- FFmpeg/ffprobe: `9.0.1`, native `arm64`; expected digests matched.
- PTS/time-base: stream `0`, time base `1/1000`, PTS `[0,200,400,600]`.
- Immutable input hashes matched before/after execution.

Filesystem OS evidence:

- ALLOW: repository/source read, model read, synthetic media read, runtime/tool
  execution, output write/read.
- DENY: repository write, model-root write, synthetic-root write, and
  deliberately non-entitled `/Users/yusuf/Desktop` read; each had
  `errno=1`/OS permission denial.

## Remaining blockers

The preserved controller/worker does not yet materialize the required five
network probe records (remote TCP, loopback TCP, DNS/UDP, proxy-shaped,
provider-shaped) into a complete Stage-B receipt, and it does not emit an
explicit lifecycle/no-orphan record. A second run using the identical signed app
and a receipt repeatability comparison was therefore not completed. These missing
required evidence fields prevent `PASS`; no claim is made for network denial,
repeatability, final receipt verification, review-wave closure, or three-certifier
PASS.

Focused tests: SwiftPM `8 passed`; Python Gate-0 suite `231 passed`; Python
compile, shell syntax, and `git diff --check` passed. No protected/archive media,
held-out/scored Gate-0, Issue #17, Gate promotion, provider/cloud inference,
MPS/CUDA, model mutation/download, private-key export, or destructive Git action
occurred.
