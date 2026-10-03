# Cert-security lane memo

Run: `run-20260913-macos-stage-b-signed-continuation`

Lane: `cert-security`

Reviewed commit: `b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3`

## Preflight tuple

- Continuation base / preserved historical Stage-B head: `a8e012a67cbe8484d955bdf4bfd921233453f2df`
- Signing diagnostic: `68c0683ac127ec5bf87cf2c1e1bb73612f803855`
- Exact identity SHA-1: `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`
- Certificate SHA-256: `94C1D4ED57421E3CA9F4BA861F0610A84E0E25EB9210D83631EA04FA86A8D1C2`
- Team identifier: `VF4LJB772J`
- Expected Stage-A candidate: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`
- Reviewed signed app: `/private/tmp/vip-stage-b-signed-build5/StageBSandboxRunner.app`
- Main executable SHA-256 (reported): `d33579ff6d6f933c6b9000ceceb3c15188b9ae57745df28036ef510b52f28840`

## Security review

The terminal report records a fresh `security find-identity -v -p codesigning`, codeSign certificate verification, and entitlement-free signing probe as PASS. The signed app was independently inspected from the retained build output:

```
codesign --verify --deep --strict --verbose=4 /private/tmp/vip-stage-b-signed-build5/StageBSandboxRunner.app
valid on disk
satisfies its Designated Requirement
```

The bundle is arm64, identifier `org.centaurioun.video-intelligence-pipeline.gate0.stageb`, and reports the expected Apple Development authority chain and `TeamIdentifier=VF4LJB772J`. Its designated requirement binds the bundle identifier, Apple Development leaf common name, and Apple anchor.

Effective entitlements include `com.apple.security.app-sandbox=true`, read-only temporary exceptions for the declared runtime/model/source/synthetic/tool roots, and the output read-write root. `com.apple.security.network.client`, `com.apple.security.network.server`, and `com.apple.security.inherit` are absent. This is consistent with the declared synthetic feasibility boundary; the report does not claim unrestricted filesystem access.

The worker receipt at `/private/tmp/vip-stage-b-signed-build5/output/worker-receipt.json` records OS-denied filesystem outcomes (`errno=1`) for repository write, model-root write, synthetic-root write, and the non-entitled deny-root read. Declared repository/model/synthetic reads, tool execution, and output read/write are recorded as allowed. Before/after immutable hashes match for the Python executable, model, synthetic media, and FFmpeg tools.

## Blocking evidence gaps

The retained worker receipt is a `stage-b-worker.v1` receipt and does **not** contain the Stage-B contract fields required by `src/gate0/feasibility/macos_stage_b_contract.py`. Running the fail-closed verifier with the repository source path configured:

```
PYTHONPATH=src python3 scripts/verify-stage-b-sandbox.py /private/tmp/vip-stage-b-signed-build5/output/worker-receipt.json
BLOCKED:MISSING_REQUIRED_FIELDS:backend_id,bundle,certified_stage_a_candidate_sha,entitlements,ffmpeg,lifecycle,model,network,prohibited_actions,repeatability,runtime_identity,signing
exit=20
```

The receipt has no materialized probe records for all five required network classes: `remote_tcp`, `loopback_tcp`, `dns_udp`, `proxy_shaped`, and `provider_shaped`. Therefore there is no measured OS/App-Sandbox denial, zero-byte application-payload evidence, or successful-connection handling for these required classes in the retained run. The source-side probe implementation is not execution evidence; no inference from it is accepted.

The receipt also has no explicit lifecycle/no-orphan record. `macos/stage_b/Sources/StageBSandboxRunner/Lifecycle.swift` defines a controller and tests, but `main.swift` launches the child and writes attestation without invoking that controller or materializing a lifecycle record. Consequently child PID ownership, signal behavior, bounded forced cleanup, cleanup duration, and post-cleanup liveness are not measured in this run.

No second execution of the unchanged signed app and no repeat-receipt comparison was retained. Repeatability, final Stage-B receipt validation, review-wave closure, and three-certifier closure therefore remain unobserved.

## Verdict

`NEEDS_WORK`

This is a justified terminal disposition, not a signing or entitlement failure. Signing/App Sandbox and filesystem evidence are materially positive, but the missing five network records, explicit lifecycle record, same-signed-app repeatability, and fail-closed Stage-B receipt/verifier closure prevent PASS under the user-specified strict criteria. No risky network probe or keychain mutation was performed by this lane.

