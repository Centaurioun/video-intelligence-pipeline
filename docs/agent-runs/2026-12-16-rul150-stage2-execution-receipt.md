# VIP-RUL-150 — Stage 2 execution and static identity receipt

**Status:** `STAGE2_ATTEMPT_FAILED_ABORTED_NO_RETRY`
**Authority:** RUL-150; exact prerequisite-directory amendment RUL-151
**Attempt ID:** `rul147-20261216-a`
**Qualification branch:** `codex/vip-rul145-sandbox-qualification-stage1-20261216`

## Summary

The single authorized Stage 2 attempt started, created its authorized local attempt evidence directory, and aborted on its first bounded command. The GNU `timeout` command rejected a literal `${cap}s` argument with exit code 125 before launching `hdiutil create`. No image, mount, sentinels, receiver, positive control, app, helper, or MPS operation was created or run. The attempt is consumed. No retry is authorized or performed.

This is an execution-wrapper failure, not a measured sandbox or runtime result. The accepted app/helper/controller artifacts were not changed.

## Authority and prerequisite directories

RUL-151 authorized creating only:

- `/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels`
- `/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user`

Before creation, `/Users/yusuf/VIP-Workspace` was observed as a real directory (device `16777229`, inode `264451974`, owner `501:20`, mode `0700`); both targets were absent. No competing Stage 2 process was observed. The two directories were created sequentially with non-recursive `mkdir -m 700`, without `sudo` or permission changes to existing parents.

Observed resulting identities:

| Path | Type and mode | Owner | Device | Inode | Birth epoch |
|---|---|---:|---:|---:|---:|
| `/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels` | directory `0700` | `501:20` | `16777229` | `289731413` | `1797450302` |
| `/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user` | directory `0700` | `501:20` | `16777229` | `289731414` | `1797450302` |

The exact preparation duration was not recorded at creation time (`NOT_RECORDED`). These directories are preserved.

## Stage 2 attempt evidence

- Frozen protocol commit/tree: `cffa6edbe7db987b047afe8e45a24cb6c02805ad` / `0334d32d4a43e288b7799d370c1e5f6c6e4cc4d6`.
- Accepted source commit/tree: `a34b3bd0b47ea082d946668abcba026583dbf262` / `3a614a634dbe38daabdf04ebf3df7baf147c4c4a`.
- Attempt start UTC: `2026-12-16T19:50:27Z`.
- Monotonic start: `1428315073080` microseconds; deadline: `1428495073080` microseconds.
- First bounded command: `/usr/bin/hdiutil create -size 256m -fs APFS -volname VIPRUL142-rul147-20261216-a -type SPARSE <exact attempt path>`.
- The command wrapper passed the literal argument `${cap}s`; GNU `timeout` rejected it before starting `hdiutil` (exit `125`). Wrapper command end monotonic value: `1428315101914` microseconds, approximately `2.883` seconds after the recorded start.
- No second command was attempted. No automatic retry occurred.
- Raw ignored local log: `apps/macos/VIPSandboxQualification/.build/stage2/rul147-20261216-a/attempt.log`, SHA-256 `627113e795ca9b792b2df4d477fe94a40faddfd3df914f78268eb40a7222d085`.
- `exit-status.txt` was not created. Post-abort read-only inspection observed the sparse image, mountpoint, both sentinel attempt paths and sentinel files absent; no matching mount appeared in `hdiutil info`; no qualification/control process remained.
- The post-abort read-only inspection was completed approximately 31 seconds after command failure, beyond the RUL-148 30-second evidence-capture limit. This timing deviation is recorded; the available output confirmed absence of the listed attempt artifacts and processes.

### Required result categories

| Category | Result |
|---|---|
| `STAGE2_ATTEMPT_STATUS` | `FAILED_ABORTED_NO_RETRY`; command wrapper failed before `hdiutil` launch |
| `GLOBAL_DEADLINE_ENFORCEMENT` | `FAILED`; monotonic start/deadline were recorded, but the first timeout invocation was invalid; the 180-second experiment was not run |
| `FILESYSTEM_DENIAL_EVIDENCE` | `NOT_OBSERVED`; app/helper never launched |
| `LOOPBACK_TCP_DENIAL_EVIDENCE` | `NOT_OBSERVED`; listener and probes never started |
| `LOOPBACK_UDP_DENIAL_EVIDENCE` | `NOT_OBSERVED`; listener and probes never started |
| `POSITIVE_CONTROL_STATUS` | `NOT_RUN` |
| `SCRATCH_CAPACITY_EVIDENCE` | `NOT_OBSERVED`; sparse image was absent |
| `PROCESS_TERMINATION_AND_REAP_STATUS` | No app/helper/control child was launched; timeout wrapper exited `125`; no qualification child needed termination or reap |
| `DESCENDANT_STATUS` | `NOT_OBSERVED`; no app/helper launched |
| `NATIVE_MPS_OPERATION_STATUS` | `NOT_RUN` |
| `VOLUME_DETACH_STATUS` | `NOT_APPLICABLE`; no attempt volume existed or was mounted; no detach command issued |
| `AGGREGATE_WRITABLE_STATE_ENFORCEMENT` | `NOT_ESTABLISHED` |
| `PYTHON_PYTORCH_COMPATIBILITY` | `EXCLUDED`; no Python execution or package import |
| `SECURITY_SCOPED_RUNTIME_ACCESS` | `EXCLUDED` |

## Static external Python executable identity

RUL-150 authorized static inspection of the escaped executable, and RUL-151 directed continuation of that independent lane. The previously observed parent symlink redirected from `cpython-3.13-macos-aarch64-none` to the exact inspected target below; no further symlink was present in the inspected target path components.

- Target: `/Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13`.
- `lstat`: regular file, mode `0755`, owner `501:20`, device `16777229`, inode `258251277`, size `17,593,392` bytes.
- SHA-256: `747ca8797fea0949368e9e39d0f75b1eeadbae6c24edadda792ae22299e47a01`.
- Static type: 64-bit Mach-O executable, arm64; `otool -hv` reported `MH_MAGIC_64`, `ARM64`, `EXECUTE`, 23 load commands; `lipo -info` reported non-fat arm64.
- Exact static inspection commands: `lstat`/`readlink` over the necessary path components, `shasum -a 256`, `file`, `otool -hv`, and `lipo -info` on the exact target.
- `EXTERNAL_PYTHON_EXECUTABLE_IDENTITY=VERIFIED_STATIC_IDENTITY`; execution compatibility remains `NOT_OBSERVED`.

## Artifact revalidation and preservation

Before the Stage 2 attempt, local revalidation matched every frozen identity:

| Artifact | Observed SHA-256 | Result |
|---|---|---|
| App executable | `6c0afc9dc8eab27dfbf3740f2b7797f75ba7bc4fc2edc3106c172f5520992f36` | `MATCHED` |
| Helper executable | `8f31a7a7f1c0ee0bfd102f9e76750955f95c40220bcd075351d08d2ecd41aac9` | `MATCHED` |
| Loopback control | `cd1e7297681e28fbce0d6463610fef1e29dd4146a1033a9120c1161b331b0564` | `MATCHED` |
| Bundle manifest v1 | `1da17c68fde6fa405a90d64ae8525cc87141facfeaf722b444a346dc10006ce4` | `MATCHED` |
| App effective entitlements | `266f07f1f0cbe818aa41489ef1273c15e9cadfcb1885f827c4e056f7af818ee9` | `MATCHED` |
| Helper effective entitlements | `367fd06da553732455876f7e31bd0abc7862848d7f1464f41eeadb6121efb568` | `MATCHED` |

Strict signature verification passed for the app bundle and embedded helper. No rebuild, re-sign, artifact launch or artifact mutation occurred. The standalone control's source-to-binary provenance remains `NOT_OBSERVED`, as accepted by the Architect only for this inert feasibility experiment.

## Incident and deviation

The execution wrapper also wrote a monotonic start marker to `/tmp/rul150-start-record`, outside the authorized attempt path. Its SHA-256 is `536ede891f9542e830370d9ee255a74da998e98665450329cb60a0a748f9642f`. It is preserved and has not been deleted. This was an unauthorized write-scope deviation. No additional external path was written by the wrapper.

## Repository and remaining restrictions

At receipt preparation, the qualification branch remained at protocol commit `cffa6edbe7db987b047afe8e45a24cb6c02805ad`; the fresh GitHub readback showed the same qualification branch tip and canonical `main` `8b726fdb38835b808deddf6a654b22575abb3889`. No engineering or canonical-main change was made. Final signed receipt publication and remote readback are pending.

No second Stage 2 attempt, Python/PyTorch execution, model inference, protected runtime access, real-media processing, provider/cloud operation, external network operation, production integration, host security change, destructive cleanup, Gate promotion or product acceptance is authorized by this receipt. RUL-059 and RUL-060 remain unresolved.
