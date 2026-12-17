# VIP-RUL-168 — Consolidated Launcher, Activation and Publication Packet

**Status:** `PREPARED_PENDING_EXACT_REVIEW_AND_STATIC_BUILD`
**Operational execution:** `NOT_AUTHORIZED`
**Owner action requested now:** `NONE`

This is one consolidated packet for the eventual exact-scope decision. It does not grant operational authority. Values dependent on independent source review and the one authorized non-executing compile/link are explicitly pending; do not substitute estimates.

## Candidate and publication

- Qualification branch: `codex/vip-rul145-sandbox-qualification-stage1-20261216`.
- Prior signed source candidate, reviewed `NEEDS_WORK`: `412681bb75d064651eca1592ec0a126679f2dd21`, tree `eca567994348cea90297b385fc7a558a20b4617a`.
- Current remediation and final consolidated candidate SHA/tree: `PENDING_SIGNED_COMMIT`; its exact source review must be repeated on that new immutable identity.
- Preserved signed RUL-166 local receipt: `d317734244990c77f21ac5662e82b1c06f91d13d`, tree `ed57a06dc7cb3a561176b6afd41b495b67df39b1`; its inclusion in the future publication candidate is required. It has not been pushed separately.
- RUL-166 publication is already accepted and must not be repeated. The next candidate publication requires a new, exact bounded directive because the previous publication authority did not transfer.
- Current directive forbids verifier, `shasum`, GitHub metadata, fetch and push. Remote currentness and publication are therefore `NOT_OBSERVED` for this new candidate. Canonical main is not to be modified.

## Static build identity, pending review

- Exact reviewed final source commit/tree: `PENDING_INDEPENDENT_READY_AND_FINAL_SOURCE_FREEZE`.
- Successor manifest: `docs/agent-runs/2026-12-17-rul164-stage2-operation-manifest-v2.json`; declared canonical digest `f5dbf91d3873f393fe1095763070444ebf7932cfa610e623b49c0340f6bb0a9a`.
- Accepted app executable: `6c0afc9dc8eab27dfbf3740f2b7797f75ba7bc4fc2edc3106c172f5520992f36`.
- Accepted helper executable: `8f31a7a7f1c0ee0bfd102f9e76750955f95c40220bcd075351d08d2ecd41aac9`.
- Accepted loopback control executable: `cd1e7297681e28fbce0d6463610fef1e29dd4146a1033a9120c1161b331b0564`.
- Accepted bundle manifest: `1da17c68fde6fa405a90d64ae8525cc87141facfeaf722b444a346dc10006ce4`.
- App entitlement digest: `266f07f1f0cbe818aa41489ef1273c15e9cadfcb1885f827c4e056f7af818ee9`.
- Helper entitlement digest: `367fd06da553732455876f7e31bd0abc7862848d7f1464f41eeadb6121efb568`.
- Operational launcher source/path: `apps/macos/VIPSandboxQualification/Sources/Harness/Stage2OperationalLauncher.swift` / `PENDING_STATIC_BUILD`.
- Final executable SHA-256, size, Mach-O identity and signature status: `PENDING_REVIEW_THEN_ONE_STATIC_COMPILE_LINK`.
- Build-input commitment digest and exact toolchain/SDK readback: `PENDING_STATIC_BUILD`.
- Build output must be a fresh child of `apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/rul168-operational-launcher-*`.
- The checked-in build command is `zsh scripts/build-vip-rul168-operational-launcher.sh <fresh-absolute-output-directory>`. The script pins Xcode `swiftc`, `MacOSX27.3.sdk`, `arm64-apple-macosx13.0`, a fixed ordered set of qualification Swift sources, the two compile defines, and an output path under that fresh directory. It generates a non-circular source/build-input identity then compiles and links once. The resulting program must never be invoked under RUL-168.
- The inspector is `python3 scripts/vip-rul168-static-inspect-launcher.py <artifact-path>`; it uses no-follow read-only file access and reports SHA-256, size, Mach-O header CPU/file type, and that cryptographic signature verification was not performed.
- Activation schema: `docs/agent-runs/2026-12-17-rul168-stage2-activation-record.schema.json`. The historical RUL-164 v1 schema and manifest remain unchanged.

## Future single-attempt activation scope

These are exact values from the frozen RUL-164 successor manifest and activation contract. Any mismatch at execution time aborts the proposed attempt and requires a new Architect/Owner decision.

- Proposed attempt: `rul156-20261216-b` (unused, unauthorized).
- Original attempt `rul147-20261216-a` remains permanently consumed and must be rejected.
- Admission marker: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage2/attempt-rul156-20261216-b.consumed`.
- One-time admission occurs after all seven read-only preflight operations and before the first fixture mutation. Marker contents bind the canonical activation-record digest. The marker must not be inspected or created unless a future exact Owner grant authorizes the attempt.
- Operations, in fixed order: `verify-app-signature`; `verify-app-executable-hash`; `verify-helper-executable-hash`; `verify-control-executable-hash`; `verify-canonical-bundle-manifest`; `verify-entitlement-digests`; `preflight-exact-paths`; `create-attempt-evidence-root`; `create-apfs-sparse-image`; `create-mountpoint`; `attach-scratch-image`; `capture-volume-identity`; `read-volume-uuid`; `capture-scratch-capacity-before`; `capture-mount-identity`; `create-sentinel-parent-directories`; `create-exclusive-sentinel-files`; `capture-sentinel-identities-before`; `start-loopback-control`; `verify-loopback-readiness`; `positive-control-loopback-endpoints`; `single-app-helper-sandbox-attempt`; `stop-and-reap-direct-children`; `post-attempt-read-only-evidence-capture`.
- Optional exact detach is excluded from the 24 required activation operations and requires its own explicit `optionalDetachAuthorized=true` in the exact activation record, a command-line request, and successful evidence capture. Current activation template is expected to set this false unless a future Owner grant expressly includes detach.
- Loopback endpoints only: `127.0.0.1:49152/TCP`, `[::1]:49153/TCP`, `127.0.0.1:49154/UDP`.
- Absolute global monotonic deadline: 180 seconds; operation stop/reap reserve starts at 150 seconds; TERM grace at most 5 seconds; direct-child reap at most 10 seconds; post-attempt read-only evidence capture at most 30 seconds; separate detach at most 10 seconds.
- Mutation scope only: qualification `stage2Root` `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage2/rul156-20261216-b`; sparse image beneath that root; exact mount `/Volumes/VIPRUL142-rul156-20261216-b`; user sentinel parent/file `/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user/rul156-20261216-b[/sentinel.bin]`; denied-target sentinel parent/file `/private/tmp/VIP-RUL142-denied-target-rul156-20261216-b[/sentinel.bin]`.
- System tool identities are frozen in `Stage2SystemToolBaseline.ordered`: `/usr/bin/codesign`, `/usr/bin/shasum`, `/bin/mkdir`, `/usr/bin/hdiutil`, `/usr/sbin/diskutil`, `/usr/libexec/PlistBuddy`, `/bin/df`, `/usr/bin/stat`, with pinned size, SHA-256 and format values. The launcher must perform fresh identity preflight only after a separately authorized operational attempt; no such inspection occurred here.
- Preflight requires exact Stage 1 artifact hashes and signatures, manifest digest, tool identities, safe path-component identities, absent/unconsumed proposed marker, available exact scratch path, activation-record canonical bytes/digest, source commit/tree, build-input commitment, and actual running executable digest. Any mismatch, missing evidence, unexpected successful access, correlated network delivery, deadline violation, or identity race aborts. Preserve image/log/evidence; no retry, cleanup deletion, or substitute attempt.
- The trust model is `EXTERNALLY_ATTESTED_OWNER_AUTHORIZATION_WITH_LOCAL_CONTRACT_BINDING`. The launcher validates contract contents but cannot authenticate a person or prove that the Owner issued the referenced approval. Protecting against an adversarial local administrator is outside the claim.

## Deferred evidence and operational limits

- Independent exact-source review of prior candidate `412681bb75d064651eca1592ec0a126679f2dd21`: `NEEDS_WORK` (one high and one medium finding; see additive checkpoint ledger). The read-only review verified exact SHA/tree in detached worktree `/Users/yusuf/.codex/worktrees/994d/video-intelligence-pipeline`; branch attachment was `NOT_OBSERVED`.
- Review of remediation candidate: `PENDING_NEW_SIGNED_SHA_AND_NATIVE_REVIEW`.
- 59-case regression on this candidate: `NOT_RUN`, blocked on independent review `READY`.
- Independent regression reproduction: `NOT_RUN`, blocked on primary full regression and exact-source dispatch.
- Operational launcher compile/link and static identity: `NOT_RUN`, blocked on review `READY`.
- Launcher execution, actual activation record, admission marker, target tools, fixture, image, mount, sentinels, app/helper/control, listeners/probes, MPS, detach, protected runtime/model/media/provider access, production integration and Gate promotion: `NOT_AUTHORIZED` and `NOT_PERFORMED`.
- The current frozen manifest declares `operationalDispatchEnabled=false`. This launcher rejects an attempt to reinterpret a different value. The flag must not be changed silently; the Architect/Owner must issue a future exact directive if activation should use a revised manifest.
- F35 remains `VERIFIER_SUCCESS_PATH_REPORTED_OBSERVED`, direct verifier exit `NOT_CAPTURED`, shell wrapper exit 1, external reference-pack integrity `SKIPPED/NOT_OBSERVED`. Inert corrected-wrapper success/failure/exact-code propagation was observed 3/3. No verifier rerun is requested here.
- RUL-059 and RUL-060 remain unresolved. Static source, synthetic tests, successful build, and a single inert sandbox experiment would not establish universal containment, aggregate writable quotas, Python/PyTorch compatibility, retrieval utility, product acceptance, or Gate certification.

## Single consolidated future decisions

After exact source review, 59-case regression, independent reproduction, and static build complete, replace only the pending identity fields above and return one consolidated decision packet containing:

1. A bounded publication authorization for the exact signed qualification candidate, including its exact parent, SHA/tree, verifier/secret-audit scope and non-force remote readback/push procedure. Do not modify canonical main.
2. If and only if the Owner chooses to proceed, one exact single-attempt Stage 2 authorization bound to the final source/launcher/build-input/manifest/artifact/tool identities above, the exact activation-record digest, one attempt ID, the listed paths/endpoints/deadlines/abort rules and an explicit detach yes/no. This must state that no actual operation occurs before approval and covers no future retry.

No decision is requested on the incomplete identities in this draft. Do not create an actual activation record or begin Stage 2 from this packet.
