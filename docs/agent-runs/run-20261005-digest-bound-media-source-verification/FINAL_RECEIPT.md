# Digest-Bound Media Source Tasks 1–3 Exact-Candidate Verification

Date: 2026-10-05 (Europe/Istanbul)

## FINAL RECEIPT

- TASK: `DIGEST-BOUND-MEDIA-SOURCE-TASKS1-3-EXACT-CANDIDATE-VERIFICATION`
- STATUS: `NEEDS_WORK` — exact-candidate verification found a concurrent cleanup/lifetime gap; see Problem `DBMS-VERIFY-001`.
- CANDIDATE_SHA: `212a00a96f100d94b741ad5c42cfe524e96ff853`
- CANDIDATE_TREE: `473c6a5a200e4437b979e8200fb223ba13bd6ab1`
- CANDIDATE_HYGIENE: Exact tree observed. Design HEAD `3c684851eda0a7039eb1855bd4363f5222114dba` is an ancestor. Design-to-candidate delta is exactly the four authorized product/test paths. Candidate is an ancestor of implementation evidence HEAD `02573ea980e46b36613a5f20a79b3450b45ca117`; that later delta contains only `.orchestration/remaining-work/runs/digest-bound-media-source/` JSON and no product/test changes. `compileall` and `git diff --check <design> <candidate>` passed. `scripts/verify-workspace.sh` exited 1 with four failure groups: branch is not `main`; reference-pack source/map integrity; prototype `.env.local` absent; stale workspace source allowlist labels the two candidate source files unauthorized. Its tracked high-confidence secret scan passed. These verifier failures were not altered.
- ACQUISITION: PASS for unique attempt-private directory mode `0700`, snapshot mode `0600`, regular-file/symlink refusal, bounded copy, source-preserving cleanup, and independent attempts. Focused acquisition tests cover short writes, write failure, byte cap, wrong digest, truncation, source replacement/in-place mutation during acquisition, and post-acquisition snapshot corruption.
- COPY_DIGEST: PASS. Copied bytes are incrementally hashed; wrong expected digest yields no lease/capability. A separate dynamic check set the read chunk limit to 7 bytes and observed every `os.read` request at 7 bytes while reproducing the complete 64-byte fixture.
- REOPEN_REHASH: PASS. Truncation injected after copy was rejected by reopened snapshot rehash before capability publication; runtime compatibility also rehashed before and after tool use.
- CAPABILITY_FORGERY: PASS against ordinary constructors, field assignment, blank `object.__new__` instances, and durable-record restoration. Python reflection/in-process hostile mutation is outside the stated boundary.
- LIFETIME: PARTIAL. Expired capabilities are rejected, and the reproduced concurrent-close race minted no evidence. The lease does not retain the snapshot until an in-flight runner exits; see `CLEANUP` and Problem `DBMS-VERIFY-001`.
- CLEANUP: FAIL against the requested in-flight cleanup condition. A deterministic blocked-runner check called `lease.close()` while `run_tool` was blocked; the snapshot was removed before the runner exited. After release, the runner refused with `CAPABILITY_EXPIRED` and minted no evidence, so this was fail-closed but did not satisfy the required wait/retain behavior.
- TOOL_INPUT_FIREWALL: PASS for live-capability-only input; bare locator, arbitrary `Path`, expired/blank capability, wrong slot/role, locator alias/extra input, unsupported operation/config, and shell execution are refused. Captured real-run argv used `shell=False` and contained the private snapshot path, not the fixture locator.
- EVIDENCE_BINDING: PASS for parser-to-stdout and source occurrence/attempt/acquisition/input slot/role/digest/count/invocation joins; fabricated parser output, wrong acquisition, wrong attempt, wrong digest/count, and runner-evidence forgery are rejected. Durable records omit the raw snapshot path. `actual_invocation_sha256` is a one-way hash of actual argv, which includes the ephemeral path; it is distinct from the path-independent configuration recipe digest.
- FFPROBE_COMPATIBILITY: PASS. Generated `testsrc2` fixture (96×64, 2 fps, 1 s; 7,087 bytes; SHA-256 `55fae8f5011a7137596b657b7aba450aacfab71ae44a4e65cbe3ffa96b4f0bb7`), private snapshot mode `0600`; ffprobe `9.0.2`, resolved path `/opt/homebrew/Cellar/ffmpeg/9.0.2/bin/ffprobe`, SHA-256 `258fa480850eec6cf7b6831b2d3edd164cdd2f9ddb7a14965dc9fdaf9d175ff7`, 253,488 bytes; probe exit code 0. Runner argv used the snapshot path and excluded the external fixture path.
- FFMPEG_COMPATIBILITY: PASS. Same generated fixture and snapshot; ffmpeg `9.0.2`, resolved path `/opt/homebrew/Cellar/ffmpeg/9.0.2/bin/ffmpeg`, SHA-256 `1ede5c7fd4e97d832ec69c97c78231875de7d69c55423158f5f4a4d923227dd5`, 426,512 bytes; seek/decode at 0.5 s exit code 0. Runner argv used the snapshot path and excluded the external fixture path.
- THREAT_BOUNDARY: Implementation explicitly excludes malicious same-UID mutation, root/admin, and host compromise. It closes ordinary external-locator TOCTOU by copying and consuming the verified private snapshot. Executable digest is labeled `PRELAUNCH_PATH_OBSERVATION` and `executed_bytes_proven: false`; no executed-bytes claim is made.
- FOCUSED_TESTS: `31 passed` — `tests/vip_fvs/unit/test_media_source.py` and `tests/vip_fvs/unit/test_media_tool_input_binding.py`.
- REGRESSIONS: `11 passed` — `tests/vip_fvs/unit/test_real_source_probe.py` and `tests/vip_fvs/unit/test_local_preview.py`.
- CODE_REVIEW: Independent GPT-6 Luna Medium Code Reviewer inspected exact candidate SHA read-only and reported no concrete findings in its checklist. Main-agent adversarial cleanup-race reproduction found `DBMS-VERIFY-001`, which the independent review did not identify.
- PROBLEMS: `DBMS-VERIFY-001` (OPEN, P2): `MediaSourceLease.close()` expires and unlinks the snapshot without coordinating with in-flight `run_tool` calls (`src/vip_fvs/media_source.py:258-264`; `src/vip_fvs/media_tool_input_binding.py:229-253`). Closing while the synchronous runner is blocked removes its pathname before child completion. The runner later refuses because the capability is expired, so no false evidence was minted, but the requested snapshot lifetime/cleanup guarantee is not met. The task is read-only; no product fix was made.
- PUSH_STATUS: SUCCESS — non-force push to the requested branch completed; final fetch will verify local/remote ref equality before this receipt is treated as terminal.
- NEXT_ACTION: `E04/E05 integration may consume primitive only after their own hard dependencies permit`; resolve `DBMS-VERIFY-001` and rerun exact-candidate verification before treating this primitive as accepted.

## Commands and observed results

- Focused: `PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/vip_fvs/unit/test_media_source.py tests/vip_fvs/unit/test_media_tool_input_binding.py` → 31 passed.
- Regressions: same command with `test_real_source_probe.py test_local_preview.py` → 11 passed.
- `python -m compileall -q` on the four candidate files and two regression files → exit 0.
- `git diff --check 3c684851eda0a7039eb1855bd4363f5222114dba 212a00a96f100d94b741ad5c42cfe524e96ff853` → exit 0.
- Generated-fixture ffprobe/ffmpeg compatibility harness → both exit 0; executable versions, resolved paths, byte counts, SHA-256 values, argv snapshot binding, and non-shell mode recorded above.
- `bash scripts/verify-workspace.sh` → exit 1; four failure groups and secret-scan pass recorded above.
- No protected/archive media used. No product/test file was modified by this verification task.
