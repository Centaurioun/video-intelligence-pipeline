# Lane C — Local Artifact Inventory (mechanical, read-only)

`run_id=run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`
`lane_id=C-local-artifact-inventory`
`write_mode=REVIEW_ONLY`
`declared_model=deepseek-flash`, `declared_reasoning=off`

Scope discipline: this memo contains mechanical enumeration and measurement only.
No interpretation, no root-cause reasoning, no reproducibility judgement, no
recommendation, no design, no security analysis.

---

## 1. Preflight tuple (observed)

| Field | Contract value | Observed value | Match |
|---|---|---|---|
| run_id | run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery | (contract) | — |
| lane_id | C-local-artifact-inventory | (contract) | — |
| repository_root | /Users/yusuf/Repos/video-intelligence-pipeline-gate0 | /Users/yusuf/Repos/video-intelligence-pipeline-gate0 | MATCH |
| worktree_path | /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/lanes/C-local-artifact-inventory | same | MATCH |
| branch | agent/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/C-local-artifact-inventory | agent/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/C-local-artifact-inventory | MATCH |
| base_sha | 425d4b100d83ff42bac66817c7dc30ea0bbda78c | HEAD = 425d4b100d83ff42bac66817c7dc30ea0bbda78c | MATCH |
| `git status --porcelain` (lane worktree, pre-write) | (clean) | empty output | MATCH |
| write_mode | REVIEW_ONLY | REVIEW_ONLY | MATCH |
| allowed_write_paths | docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/C-local-artifact-inventory.md | (contract) | — |

Preflight result: PASS. No BLOCKED condition.

### Observed effective model / reasoning

`effective_model_verification=NOT_OBSERVED_VIA_RUNTIME_SURFACE`

Mechanical basis: the only `DSH_*` runtime variables exposed in this session are:

```
DSH_HOME=/Users/yusuf/.dsh
DSH_SESSION_ID=dece6d28-0677-4975-ae03-97a20c0634b0
DSH_SHELL=1
DSH_WEB_URL=http://127.0.0.1:3080
```

No variable carrying an effective model name or reasoning level is exposed.
`declared_model=deepseek-flash` and `declared_reasoning=off` are recorded as
declared only; they were NOT verified from a runtime surface.

---

## 2. Inventory — `.stage-b-build/` (gate0 repo root)

Root: `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build`
All paths below are repo-relative. SHA-256 computed with `shasum -a 256`.
mtime formatted ISO-8601 with local offset (+03:00).

| # | Path | Type | Size (bytes) | SHA-256 | mtime | Tracked | Run identity from own fields |
|---|---|---|---|---|---|---|---|
| 1 | `.stage-b-build` | dir | (dir) | — | 2026-09-14T01:27:39+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 2 | `.stage-b-build/StageBSandboxRunner.app` | dir | (dir) | — | 2026-09-14T01:17:44+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 3 | `.stage-b-build/StageBSandboxRunner.app/Contents` | dir | (dir) | — | 2026-09-14T01:17:44+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 4 | `.stage-b-build/StageBSandboxRunner.app/Contents/Info.plist` | file | 514 | `eeca4de87622d3415e88a968a1b3faf7df458ca44789c42bda80a9afff154318` | 2026-09-15T20:23:54+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 5 | `.stage-b-build/StageBSandboxRunner.app/Contents/MacOS` | dir | (dir) | — | 2026-09-15T20:23:54+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 6 | `.stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner` | file (Mach-O, exec) | 279856 | `fa016551103e239a5335d8cf45e62f9b558d2b11d3a83ad2c423a1df9a6e63ef` | 2026-09-15T20:23:54+03:00 | UNTRACKED | binary contains byte sequence `run_id`; no JSON `run_id` field value extractable |
| 7 | `.stage-b-build/StageBSandboxRunner.app/Contents/_CodeSignature` | dir | (dir) | — | 2026-09-14T01:17:44+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 8 | `.stage-b-build/StageBSandboxRunner.app/Contents/_CodeSignature/CodeResources` | file | 2200 | `6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b` | 2026-09-15T20:23:54+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 9 | `.stage-b-build/StageBSandboxRunner.entitlements` | file | 803 | `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1` | 2026-09-15T20:23:54+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 10 | `.stage-b-build/codesign-entitlements.txt` | file | 1861 | `93dfdaa2b8f98f043d7f2572d1dbcea13731cd4e752ff80e9af4054c12ebf866` | 2026-09-15T20:23:54+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 11 | `.stage-b-build/deny` | dir (empty) | 0 | — | 2026-09-14T01:27:36+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 12 | `.stage-b-build/designated-requirement.txt` | file | 396 | `7a386ca89a01d9f85002226d9fc5a1deca90d24eb50fa9af54111b9d27e468d2` | 2026-09-15T20:23:54+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 13 | `.stage-b-build/host-discovery.json` | file | 1383 | `1f2bb47064243d58b8739c0ae843c3fea798e3629ee4f1818af2b7f12013a39f` | 2026-09-15T20:23:54+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 14 | `.stage-b-build/output` | dir | (dir) | — | 2026-09-14T01:27:36+03:00 | UNTRACKED (ignored by `.gitignore:30:output/`) | NONE_IDENTIFIED |
| 15 | `.stage-b-build/output/task9-live` | dir (empty) | 0 | — | 2026-09-14T01:27:36+03:00 | UNTRACKED (ignored by `.gitignore:30:output/`) | NONE_IDENTIFIED |
| 16 | `.stage-b-build/stage-b-v2-run-config.json` | file | 1139 | `38e3496e12b10b6b61ffa1ab5b8c307a52ec49a479bcd4d30d9f39b25841320b` | 2026-09-14T01:27:39+03:00 | UNTRACKED | `"run_id": "stage-b-task9-synthetic-live-1"` (line 2) |
| 17 | `.stage-b-build/synthetic` | dir (empty) | 0 | — | 2026-09-14T01:27:36+03:00 | UNTRACKED | NONE_IDENTIFIED |

Directory listing confirms exactly 11 entries in `.stage-b-build/`: 1 `.app`
bundle dir, 5 regular files (`StageBSandboxRunner.entitlements`,
`codesign-entitlements.txt`, `designated-requirement.txt`, `host-discovery.json`,
`stage-b-v2-run-config.json`), 4 directories (`app`, `deny`, `output`,
`synthetic`), plus `.`/`..`. Three directories are empty: `deny/`,
`output/task9-live/`, `synthetic/`.

### Recorded content of `.stage-b-build` leaves (literal, verbatim)

`.stage-b-build/StageBSandboxRunner.entitlements` (803 bytes) — plist dict keys
present, in order: `com.apple.security.app-sandbox` = `true`;
`com.apple.security.temporary-exception.files.absolute-path.read-only` = array
`["/Users/yusuf/Repos/video-intelligence-pipeline-gate0/",
"/Users/yusuf/Repos/video-intelligence-pipeline-gate0/src/",
"/opt/homebrew/Cellar/mpg123/1.33.7/lib/",
"/opt/homebrew/Cellar/zstd/1.5.7_1/lib/"]`;
`com.apple.security.temporary-exception.files.absolute-path.read-write` = array
`["/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/output/"]`.
File contains no `run_id`, no `run-`, no digest field.

`.stage-b-build/host-discovery.json` (1383 bytes) — records
`schema_version = "stage-b-host-discovery.v1"`, `status = "OBSERVED"`,
`signing.common_name = "Apple Development: yiseri@gmail.com (67CW4SFWPM)"`,
`signing.sha1 = "b1b36c5e3c14afba93088bedca6600ab8c0c99c7"`,
`tools.swiftc.digest = "b8763cf250e607a778bb4603cecb5b90338814d0a3dfcba0d57b1de242f610e9"`,
`tools.ffmpeg/ffprobe/python.status = "NOT_OBSERVED"`,
`roots.worktree = "/Users/yusuf/Repos/video-intelligence-pipeline-gate0"`.
File contains no `run_id` field.

`.stage-b-build/stage-b-v2-run-config.json` (1139 bytes) — recorded fields
include `"run_id": "stage-b-task9-synthetic-live-1"`,
`"repo_root": "/Users/yusuf/Repos/video-intelligence-pipeline-gate0"`,
`"synthetic_root": ".../.stage-b-build/synthetic"`,
`"synthetic_media": ".../.stage-b-build/synthetic/synthetic.mp4"`,
`"output_root": ".../.stage-b-build/output/task9-live"`,
`"deny_root": ".../.stage-b-build/deny"`, `"loopback_port": 41871`,
`"proxy_port": 41872`, `"expected_weights_sha256": ""`.

`.stage-b-build/codesign-entitlements.txt` (1861 bytes) — records
`Identifier=org.centaurioun.video-intelligence-pipeline.gate0.stageb`,
`Format=app bundle with Mach-O thin (arm64)`,
`CandidateCDHashFull sha256=7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc`,
`CDHash=7620baf7f1883f4778da1f1b4d99d7b54b5e11cc`,
`Authority=Apple Development: yiseri@gmail.com (67CW4SFWPM)`,
`TeamIdentifier=VF4LJB772J`, `Signed Time=15 Sep 2026 at 20:23:54`,
`Sealed Resources version=2 rules=13 files=0`. The file appends the rendered
entitlement plist XML. No `run_id` field.

`.stage-b-build/designated-requirement.txt` (396 bytes) — records
`Executable=.../StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner` and a
`designated =>` requirement clause containing
`identifier "org.centaurioun.video-intelligence-pipeline.gate0.stageb"` and
`certificate leaf[subject.CN] = "Apple Development: yiseri@gmail.com (67CW4SFWPM)"`.
No `run_id` field.

`.stage-b-build/StageBSandboxRunner.app/Contents/Info.plist` (514 bytes) —
`CFBundleIdentifier = org.centaurioun.video-intelligence-pipeline.gate0.stageb`,
`CFBundleExecutable = StageBSandboxRunner`, `CFBundlePackageType = APPL`,
`CFBundleName = StageBSandboxRunner`, `LSBackgroundOnly = true`. No `run_id` field.

Referenced-but-absent paths recorded inside `.stage-b-build` artifacts
(existence check only):

| Path referenced by artifact | Exists |
|---|---|
| `.stage-b-build/synthetic/synthetic.mp4` | ABSENT |
| `.stage-b-build/output/task9-live/worker.json` | ABSENT |
| `.stage-b-build/output/task9-live/runner.json` | ABSENT |

---

## 3. Inventory — `docs/gate0/runs/`

Root: `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/docs/gate0/runs`
Exactly one run directory exists.

| # | Path | Type | Size (bytes) | SHA-256 | mtime | Tracked | Run identity from own fields |
|---|---|---|---|---|---|---|---|
| 18 | `docs/gate0/runs` | dir | (dir) | — | 2026-09-15T20:25:25+03:00 | UNTRACKED (`?? docs/gate0/runs/`) | NONE_IDENTIFIED |
| 19 | `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive` | dir | (dir) | — | 2026-09-15T20:25:56+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 20 | `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.json` | file | 1367 | `4be51d783cc795537de9981e18bf337528f6e971616dcf808854547fb1096076` | 2026-09-15T20:25:25+03:00 | UNTRACKED | `"run_id": "run-20260915-stage-b-c2-v3-prelive"` (line 14) |
| 21 | `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.sha256` | file | 65 | `46680f953dcbf234913d2c85de8ad8767435cd8fc05afc8a8ffd936dddebdcd9` | 2026-09-15T20:25:25+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 22 | `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/source-identity.json` | file | 3917 | `647f471070d4c7e55db9d0d29696d5781bfef1bf3fd06dfc089729811a18cb6f` | 2026-09-15T20:25:56+03:00 | UNTRACKED | NONE_IDENTIFIED |
| 23 | `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/target-safety-artifact.json` | file | 2207 | `0653a10485af6420da89b5555347d45af0cad65c636bd887af5897a556d4c65c` | 2026-09-15T20:25:56+03:00 | UNTRACKED | NONE_IDENTIFIED |

`run-config.sha256` content is exactly `4be51d783cc795537de9981e18bf337528f6e971616dcf808854547fb1096076`
followed by a newline (65 bytes = 64 hex chars + newline).

`source-identity.json` recorded literal fields:
`"git_commit_sha": "ffbfc807387e0e56702236ac2cf55834d6b22c29"`,
`"git_dirty_in_scope": false`,
`"module_scope_id": "stage-b-gate0-network-only-closure.v1"`,
`"source_schema": "stage-b-execution-source.v1"`,
`"source_digest": "sha256:b58a4164905439c06804d929a7edf239dad753070386139598d3f38d8e03be67"`,
`"python_version": "3.11.9"`, `"pycache_present": false`,
`"third_party_in_scope": false`, 12 `modules[]` entries each with
`module`/`path`/`sha256`, and
`"unexpected_modules": ["gate0.feasibility.macos_stage_b_target_safety"]`.
No `run_id` field.

`target-safety-artifact.json` recorded literal fields:
`"artifact_digest": "3393a38645f341b670868783b6a20a2bd3f9e7abbdf1f40af3a2ebae0642359a"`,
`"artifact_role": "VALIDATION_ATTEMPT"`, 8 `checks[]` entries
(C01…C08, all `"status": "PASS"`, all with `"evidence": []`),
`configuration_binding.entitlement_inventory_digest = "3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1"`,
`configuration_binding.execution_mode = "STAGE_B_NETWORK_EVIDENCE_ONLY"`,
`configuration_binding.execution_source_identity_digest = "b58a4164905439c06804d929a7edf239dad753070386139598d3f38d8e03be67"`,
`configuration_binding.receipt_schema_version = "stage-b-app-sandbox.v3"`,
`configuration_binding.run_config_digest = "4be51d783cc795537de9981e18bf337528f6e971616dcf808854547fb1096076"`,
`configuration_binding.run_config_path = "docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.json"`,
`host_state_binding.hosts_digest = null`,
`host_state_binding.read_at = "2026-09-15T17:25:56.608065+00:00"`,
`validity.created_at = "2026-09-15T17:25:56.608065+00:00"`,
`validity.expires_at = "2026-09-16T17:25:56.608065+00:00"`,
`validity.max_window_seconds = 86400`,
`target_class = "RFC6761_INVALID"`,
`target_literal = "stage-b-synthetic-resolver-probe.invalid"`.
No `run_id` field.

`run-config.json` recorded literal fields include
`"run_id": "run-20260915-stage-b-c2-v3-prelive"`,
`"asserted_stage": "RESOLVER_SUPPORT"`,
`"execution_mode": "STAGE_B_NETWORK_EVIDENCE_ONLY"`,
`"output_root": "<repo>/.stage-b-build/v3-prelive-output"`,
`"deny_root": "<repo>/.stage-b-build/v3-prelive-deny"`,
`"ffmpeg_path": "<repo>/.stage-b-build/inert/ffmpeg"`,
`"ffprobe_path": "<repo>/.stage-b-build/inert/ffprobe"`,
`"model_root": "<repo>/.stage-b-build/inert/model"`,
`"synthetic_root": "<repo>/.stage-b-build/inert/synthetic"`,
`"synthetic_media": "<repo>/.stage-b-build/inert/media.mp4"`,
`"loopback_port": 18080`, `"proxy_port": 18081`,
`"expected_weights_sha256": ""`.

Referenced-in-`run-config.json` paths, existence check only:

| Path referenced | Exists |
|---|---|
| `.stage-b-build/v3-prelive-output` | ABSENT |
| `.stage-b-build/v3-prelive-deny` | ABSENT |
| `.stage-b-build/inert` | ABSENT |

---

## 4. Inventory — `docs/gate0/target-safety/`

| # | Path | Type | Size (bytes) | SHA-256 | mtime | Tracked | Run identity from own fields |
|---|---|---|---|---|---|---|---|
| 24 | `docs/gate0/target-safety` | dir | (dir) | — | 2026-09-14T01:27:45+03:00 | TRACKED | NONE_IDENTIFIED |
| 25 | `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation-attempt.json` | file | 2040 | `25786c9718b16624f9a0181b7a3ec95c845a9cd2b9b8dd9f145453f8a2bcd02c` | 2026-09-13T23:08:13+03:00 | TRACKED | NONE_IDENTIFIED |
| 26 | `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json` | file | 2392 | `5abf03a8f62d1044c8c7dcf96e1b4ad5b8a8c02bc9d0bd0786f06207d53675c2` | 2026-09-14T01:27:45+03:00 | TRACKED | NONE_IDENTIFIED |

Literal recorded fields, attempt file (#25):
`"artifact_digest": "caabdee33d9048ed1fa78eeea0e0248295f89b0edce873540c299a7e3f11e042"`,
`artifact_role = "VALIDATION_ATTEMPT"`, checks C01–C08 where
`C04 = {"observation": "NOT_OBSERVED", "reason": "PROBE_CALL_SITE_NOT_PRESENT", "status": "NOT_OBSERVED"}` and
`C07 = {"observation": "NOT_OBSERVED", "reason": "SIGNED_BUNDLE_NOT_PRESENT", "status": "NOT_OBSERVED"}`,
remaining six `PASS`;
`configuration_binding.entitlement_inventory_digest = null`,
`configuration_binding.run_config_digest = null`,
`configuration_binding.run_config_path = null`,
`configuration_binding.receipt_schema_version = "stage-b-app-sandbox.v2"`;
`host_state_binding.hosts_digest = "c7dd0e2ed261ce76d76f852596c5b54026b9a894fa481381ffd399b556c0e2da"`,
`read_at = "2026-09-13T20:08:13+00:00"`;
`validity.created_at = "2026-09-13T20:08:13+00:00"`,
`validity.expires_at = "2026-09-14T20:08:13+00:00"`;
`target_literal = "stage-b-synthetic-resolver-probe.invalid"`.
No `run_id` field.

Literal recorded fields, validation file (#26):
`"artifact_digest": "9d431186a0179a416de3bb0b79b7f1b5406853007815cc24efdc24cd5938cc9d"`,
all 8 checks `"status": "PASS"` with non-empty `evidence[]` entries (e.g.
`C07` evidence `source = "/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/StageBSandboxRunner.entitlements"`),
`configuration_binding.entitlement_inventory_digest = "c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4"`,
`configuration_binding.run_config_digest = "38e3496e12b10b6b61ffa1ab5b8c307a52ec49a479bcd4d30d9f39b25841320b"`,
`configuration_binding.run_config_path = "/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/stage-b-v2-run-config.json"`,
`configuration_binding.receipt_schema_version = "stage-b-app-sandbox.v2"`,
`host_state_binding.read_at = "2026-09-13T22:27:45+00:00"`,
`validity.created_at = "2026-09-13T22:27:45+00:00"`,
`validity.expires_at = "2026-09-14T22:27:45+00:00"`,
`target_literal = "stage-b-synthetic-resolver-probe.invalid"`.
No `run_id` field.

---

## 5. Inventory — `docs/gate0/` top-level files (list only, 9 files)

| # | Path | Size (bytes) | SHA-256 | mtime | Tracked |
|---|---|---|---|---|---|
| 27 | `docs/gate0/implementation-receipt.md` | 6008 | `cfa04d29179778ae571fe28dde899b7cd395a349b1a55b0bfd466aa3e2a1be06` | 2026-09-13T19:58:25+03:00 | TRACKED |
| 28 | `docs/gate0/macos-stage-a-feasibility-receipt.md` | 2938 | `9a0f4163a2b0772329da85aab13cc6ba6f6085809d353ee10ca466d473fa6fd1` | 2026-09-13T19:58:25+03:00 | TRACKED |
| 29 | `docs/gate0/macos-stage-a-py314-feasibility-receipt.md` | 2533 | `b56846e73a5c4b462ee74ee4b2262758b0e17f03738b2276354537804b0865c8` | 2026-09-13T19:58:25+03:00 | TRACKED |
| 30 | `docs/gate0/macos-stage-a-py314-post-remediation-certification-receipt.md` | 417 | `bbf8fd10d035997ed72f20f280bcb6d52febd97041db18c3527b3c91db016eef` | 2026-09-13T19:58:25+03:00 | TRACKED |
| 31 | `docs/gate0/macos-stage-a-py314-runtime-receipt.md` | 3218 | `c89053d4e8af67d2d0fc97508d0608f1d82ac63a5b972bdf86db803359f50ef7` | 2026-09-13T19:58:25+03:00 | TRACKED |
| 32 | `docs/gate0/macos-stage-a-runtime-receipt.md` | 4943 | `c10b63d5117c2812340b60c80886243a66c43a32c6ac73c8f85515f402cd3399` | 2026-09-13T19:58:25+03:00 | TRACKED |
| 33 | `docs/gate0/macos-stage-b-app-sandbox-feasibility-receipt.md` | 1085 | `9cfe815e9c5e8b3bb2e9402ede71256468f00db2ef668b90afb1cc38a448d06d` | 2026-09-13T19:58:25+03:00 | TRACKED |
| 34 | `docs/gate0/macos-stage-b-c2-v2-receipt.md` | 19301 | `d806b448479f4a8b859d5970b4878f61a11a78dcc62405b72ed298978fefc804` | 2026-09-14T01:32:13+03:00 | TRACKED |
| 35 | `docs/gate0/macos-stage-b-evidence-closure-receipt.md` | 2708 | `9c483516089c9c87809d77f1968236114967b0bcf60ee2f1e97ac0927ccf9edb` | 2026-09-13T19:58:25+03:00 | TRACKED |

Two subdirectories also present at top level: `docs/gate0/runs` (#18) and
`docs/gate0/target-safety` (#24).

---

## 6. Inventory — `macos/stage_b/.build/` (bounded listing)

Root: `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/macos/stage_b/.build`
Bounded top-level listing only; the full SwiftPM tree was NOT recursed beyond
depth 2. Aggregate measured numbers:

| Metric | Value |
|---|---|
| Total file count under `macos/stage_b/.build` | 2632 |
| Total directory count under `macos/stage_b/.build` | 1057 |
| Total apparent file bytes (sum of `stat -f '%z'`) | 440938611 |
| `du -sk` | 436560 KB |
| Deepest listing performed | depth 2 |
| Tracked files under `.build` (`git ls-files`) | 0 |
| Status | UNTRACKED (`?? macos/stage_b/.build/`) |

Top-level entries (`macos/stage_b/.build/*` plus `.lock`):

| # | Path | Type | Size (bytes) | SHA-256 | mtime | Tracked |
|---|---|---|---|---|---|---|
| 36 | `macos/stage_b/.build` | dir | (dir, see totals) | — | 2026-09-15T20:23:35+03:00 | UNTRACKED |
| 37 | `macos/stage_b/.build/.lock` | file | 5 | `92d1a06e348037158986a5730d5790450caa36a754d3bc7301b6417d58e0d9bd` | 2026-09-15T20:23:35+03:00 | UNTRACKED |
| 38 | `macos/stage_b/.build/arm64-apple-macosx` | dir | 440776309 (recursive apparent bytes) | — | 2026-09-15T19:45:44+03:00 | UNTRACKED |
| 39 | `macos/stage_b/.build/artifacts` | dir (empty) | 0 | — | 2026-09-14T01:17:32+03:00 | UNTRACKED |
| 40 | `macos/stage_b/.build/build.db` | file | 65536 | `67214ef9a7cc0482d550dfa93591015a2c44fdf43089ee5dc4d32eb27ce1ccdd` | 2026-09-15T20:23:35+03:00 | UNTRACKED (ignored by `.gitignore:16:*.db`) |
| 41 | `macos/stage_b/.build/checkouts` | dir (empty) | 0 | — | 2026-09-14T01:17:32+03:00 | UNTRACKED |
| 42 | `macos/stage_b/.build/debug` | symlink → `arm64-apple-macosx/debug` | — | — | 2026-09-15T20:23:35+03:00 | UNTRACKED |
| 43 | `macos/stage_b/.build/debug.yaml` | file | 32928 | `c697e21083b5fc9724bc90043b65fbb3cdcff0d60e7118860c977a0ee7b96b78` | 2026-09-15T19:46:38+03:00 | UNTRACKED |
| 44 | `macos/stage_b/.build/plugin-tools.yaml` | file | 32928 | `c697e21083b5fc9724bc90043b65fbb3cdcff0d60e7118860c977a0ee7b96b78` | 2026-09-15T19:46:38+03:00 | UNTRACKED |
| 45 | `macos/stage_b/.build/release` | symlink → `arm64-apple-macosx/release` | — | — | 2026-09-14T01:17:41+03:00 | UNTRACKED |
| 46 | `macos/stage_b/.build/release.yaml` | file | 30780 | `d082909bc420bb24a60cd788a42bf7317b37d44cdf93404789af61c4eb975ae6` | 2026-09-14T01:17:32+03:00 | UNTRACKED |
| 47 | `macos/stage_b/.build/repositories` | dir (empty) | 0 | — | 2026-09-14T01:17:32+03:00 | UNTRACKED |
| 48 | `macos/stage_b/.build/workspace-state.json` | file | 125 | `ec16aca52867cd83a5331c6d05a2cc3d930ab25179f77469715c144773e9d5c6` | 2026-09-14T01:17:32+03:00 | UNTRACKED |

Depth-2 listing enumerated (all UNTRACKED):
`arm64-apple-macosx/debug`, `arm64-apple-macosx/release`.

Note: `debug.yaml` and `plugin-tools.yaml` have identical size and identical
SHA-256 (recorded as measured, no interpretation).

Files under `.build` containing the byte sequence `run_id` (matches only,
bounded to the first 20; grep -rl over the tree):
`arm64-apple-macosx/release/StageBSandboxRunner.build/main.swift.o`,
`arm64-apple-macosx/release/stage-b-sandbox-runner`,
`arm64-apple-macosx/debug/StageBSandboxRunner.build/RunnerConfig.swift.o`,
`arm64-apple-macosx/debug/StageBSandboxRunnerPackageTests.xctest/Contents/MacOS/StageBSandboxRunnerPackageTests`,
`arm64-apple-macosx/debug/stage-b-sandbox-runner`,
`arm64-apple-macosx/debug/StageBSandboxRunnerTests.build/ChildLauncherTests.swift.o`,
`arm64-apple-macosx/debug/StageBSandboxRunnerTests.build/RunnerConfigTests.swift.o`.
No `.build` file carries a JSON `run_id` field with an extractable literal value
in a text format.

Referenced interpreter path existence check (recorded because `.stage-b-build`
and `docs/gate0/runs` config artifacts name it):
`/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` → EXISTS
(symlink → `python3.11`).

---

## 7. Other repository-root artifact directories matching the required patterns

Checks run: `find . -maxdepth 1 -name '.stage-b-build*'`, and
`find . -maxdepth 3 -name '*stage-b*' -not -path './.git/*'`.

`.stage-b-build*` matches (depth 1): exactly one → `./.stage-b-build`.

`*stage-b*` matches (depth ≤ 3), including the required `docs/gate0/**` set:

| Path | Type |
|---|---|
| `./.stage-b-build` | dir |
| `./.stage-b-build/stage-b-v2-run-config.json` | file |
| `./docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation` | dir |
| `./docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation-planning` | dir |
| `./docs/agent-runs/run-20260913-gate0-stage-b-c2-specification` | dir |
| `./docs/agent-runs/run-20260913-gate0-stage-b-provider-probe-architecture-review` | dir |
| `./docs/agent-runs/run-20260913-macos-stage-b-app-sandbox-feasibility` | dir |
| `./docs/agent-runs/run-20260913-macos-stage-b-evidence-closure` | dir |
| `./docs/agent-runs/run-20260913-macos-stage-b-signed-continuation` | dir |
| `./docs/agent-runs/run-20260913-stage-b-provider-probe-diagnostic` | dir |
| `./docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation` | dir |
| `./docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery` | dir |
| `./docs/audits/2026-09-13-macos-stage-b-app-sandbox-verification.md` | file |
| `./docs/audits/2026-09-13-macos-stage-b-evidence-closure-verification.md` | file |
| `./docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review-revision-2.md` | file |
| `./docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review.md` | file |
| `./docs/audits/2026-09-13-stage-b-provider-probe-architecture-review.md` | file |
| `./docs/diagnostics/2026-09-13-stage-b-provider-probe-observability.md` | file |
| `./docs/gate0/macos-stage-b-app-sandbox-feasibility-receipt.md` | file |
| `./docs/gate0/macos-stage-b-c2-v2-receipt.md` | file |
| `./docs/gate0/macos-stage-b-evidence-closure-receipt.md` | file |
| `./schemas/gate0/stage-b-app-sandbox-receipt.schema.json` | file |
| `./schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json` | file |
| `./scripts/__pycache__/stage-b-render-entitlements.cpython-314.pyc` | file |
| `./scripts/run-stage-b-feasibility.sh` | file |
| `./scripts/stage-b-build-app.sh` | file |
| `./scripts/stage-b-discover-host.py` | file |
| `./scripts/stage-b-loopback-sentinel.py` | file |
| `./scripts/stage-b-render-entitlements.py` | file |
| `./scripts/stage-b-signed-controller.py` | file |
| `./scripts/verify-stage-b-sandbox.py` | file |

`docs/gate0/**` full recursive enumeration is recorded in sections 3–5 above
(9 top-level files, 4 files under `runs/`, 2 files under `target-safety/`).

Lane worktree root (`/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/lanes/C-local-artifact-inventory`)
contains no `.stage-b-build`, `.build`, or `docs/gate0` artifact entry:
NO_MATCH_IN_LANE_WORKTREE_ROOT.

---

## 8. Repository-wide literal-string search (mechanical, no interpretation)

Method: `grep -rn --binary-files=without-match -F "<string>" . --exclude-dir=.git`
followed by a binary-inclusive `grep -rl --binary-files=text -F` pass. The two
passes returned the same file sets: no binary file matched any of the four
strings. Line numbers are 1-based.

### 8.1 `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`

| File | Line(s) | Tracked |
|---|---|---|
| `tests/gate0/conftest.py` | 141 | TRACKED |
| `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py` | 32 | TRACKED |
| `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md` | 95, 165, 209, 241, 297 | TRACKED |
| `docs/gate0/macos-stage-b-c2-v2-receipt.md` | 117 | TRACKED |
| `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json` | 1 | TRACKED |
| `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` | 40, 1653 | TRACKED |

Found in 6 files, all TRACKED. Not present in any file under `.stage-b-build/`
or `docs/gate0/runs/`.

### 8.2 `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1`

| File | Line(s) | Tracked |
|---|---|---|
| `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md` | 94, 163 | TRACKED |
| `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/target-safety-artifact.json` | 55 | UNTRACKED |

Found in 2 files (1 TRACKED, 1 UNTRACKED).

### 8.3 `4be51d783cc795537de9981e18bf337528f6e971616dcf808854547fb1096076`

| File | Line(s) | Tracked |
|---|---|---|
| `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md` | 146 | TRACKED |
| `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.sha256` | 1 | UNTRACKED |
| `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/target-safety-artifact.json` | 59 | UNTRACKED |

Found in 3 files (1 TRACKED, 2 UNTRACKED).

### 8.4 `38e3496e12b10b6b61ffa1ab5b8c307a52ec49a479bcd4d30d9f39b25841320b`

| File | Line(s) | Tracked |
|---|---|---|
| `docs/gate0/macos-stage-b-c2-v2-receipt.md` | 116, 149, 370 | TRACKED |
| `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json` | 1 | TRACKED |

Found in 2 files, both TRACKED.

### 8.5 Coincident measured values (recorded as measurement only, no interpretation)

Independently of the string search, the SHA-256 values measured in section 2–3
for three artifacts are byte-identical to three of the four searched strings:

| Artifact | Measured SHA-256 | Searched string |
|---|---|---|
| `.stage-b-build/StageBSandboxRunner.entitlements` | `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1` | #8.2 |
| `.stage-b-build/stage-b-v2-run-config.json` | `38e3496e12b10b6b61ffa1ab5b8c307a52ec49a479bcd4d30d9f39b25841320b` | #8.4 |
| `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.json` | `4be51d783cc795537de9981e18bf337528f6e971616dcf808854547fb1096076` | #8.3 |

The fourth searched string, `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`,
was NOT measured as the SHA-256 of any file inside the inventory scope
(sections 2–7). No file in the inventory scope other than the six listed in
#8.1 contains that string.

---

## 9. Mechanical summary counts

| Category | Count |
|---|---|
| Inventory rows recorded (files + dirs + symlinks) | 48 |
| Regular files measured with SHA-256 | 20 |
| Directories enumerated | 20 |
| Symlinks recorded | 2 |
| Empty directories | 6 |
| Artifacts UNTRACKED | 45 |
| Artifacts TRACKED | 3 |
| Artifacts carrying an extractable `run_id` field value | 2 (`stage-b-task9-synthetic-live-1`, `run-20260915-stage-b-c2-v3-prelive`) |
| `docs/gate0/**` files | 15 (9 top-level + 4 in `runs/` + 2 in `target-safety/`) |

Empty directories (exact list): `.stage-b-build/deny`,
`.stage-b-build/output/task9-live`, `.stage-b-build/synthetic`,
`macos/stage_b/.build/artifacts`, `macos/stage_b/.build/checkouts`,
`macos/stage_b/.build/repositories`.

TRACKED rows (exact list): #24 `docs/gate0/target-safety` (dir),
#25 `...validation-attempt.json`, #26 `...validation.json`. All other inventory
rows are UNTRACKED. `macos/stage_b/.build/build.db` is UNTRACKED and additionally
ignored; `.stage-b-build/output` and `.stage-b-build/output/task9-live` are
UNTRACKED and additionally ignored.

---

## 10. Side-effect statement

No live probe was run. No network access, no provider call, no model access, no
dependency install, no MPS/CUDA use, no git write operation other than the
single commit of this memo in the lane worktree. No file in the Gate-0
repository root or the lane worktree was created, modified, or deleted other
than this memo. Every other command executed was read-only enumeration,
measurement, or content display.

---

## VERDICT

`INVENTORY_COMPLETE`
