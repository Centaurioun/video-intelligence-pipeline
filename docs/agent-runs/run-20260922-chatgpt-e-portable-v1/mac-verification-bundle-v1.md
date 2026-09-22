# Mac Verification Bundle v1

## Purpose

A future Codex task collects only load-bearing Mac-local evidence ChatGPT cannot establish in Linux. The bundle is evidence input, not canonical repository authority. Run from an exact identified target SHA; preserve failures and exit codes rather than repairing them during collection.

## Structure and manifest contract

```text
chatgpt-verification-bundle/
  MANIFEST.json
  README.md
  environment/
  tools/
  repository/
  tests/
  gate-runtime/
  manifests/
```

For **every retained artifact**, `MANIFEST.json` records: relative path; SHA-256 of retained bytes; command or source; exit code where applicable; sensitivity class; sanitization/redaction performed; exact target Git SHA; and collection timestamp.

Raw intermediate output containing excluded fields is not a bundle artifact and should be deleted after deriving the allowlisted record when safe under the governing task.

## Privacy-minimal environment facts

### OS and architecture

```bash
sw_vers -productVersion
uname -m
```

Retain only the OS version and architecture tokens.

### Hardware allowlist

Do **not** retain raw `system_profiler SPHardwareDataType` output. If chip/model class or memory is load-bearing, an allowlisted collector may read `system_profiler -json SPHardwareDataType` only as ephemeral input and emit only:

- architecture;
- chip type;
- machine model or non-unique model class/name;
- physical memory;
- OS version.

The retained artifact explicitly excludes/redacts serial number, hardware/platform UUID, provisioning UDID, equivalent unique device identifiers, and unrelated hardware inventory. Its manifest entry records that raw profiler output was not retained and names the allowlist/redaction.

### Filesystem fact — only if load-bearing

If E-M2 requires a filesystem-type claim, retain only the filesystem-type token for the **exact test location**:

```bash
stat -f '%T' <exact-test-location>
```

Do not retain volume UUIDs, device serials, unrelated mounts, full disk inventories, or unnecessary filesystem metadata.

### Project Python only

Record the actual project interpreter used by the selected tests rather than a machine-wide package inventory:

```bash
<project-python> -VV
<project-python> -c 'import json,sys,pytest; print(json.dumps({"executable":sys.executable,"python":sys.version,"pytest":pytest.__version__},sort_keys=True))'
```

If an additional Python package is load-bearing, add only an explicit package-name allowlist justified by the selected test's imports. Do not retain a broad machine `pip list` by default.

## Repository facts

```bash
git rev-parse HEAD
git rev-parse --verify refs/remotes/origin/main
git status --porcelain=v1 -b
git diff --check
git for-each-ref --format='%(refname) %(objectname)' refs/heads refs/remotes/origin
bash scripts/verify-workspace.sh
```

Do not capture credential-bearing remote URLs. The generic workspace verifier has a known legacy Gate-0-only `src/**` boundary; preserve its output exactly and do not silently reinterpret or patch it in the collection task. Retain local path text only when load-bearing; otherwise redact unrelated personal path components and record the sanitization.

## Exact Mac FFmpeg / ffprobe

```bash
/opt/homebrew/bin/ffmpeg -version
/opt/homebrew/bin/ffmpeg -buildconf
shasum -a 256 /opt/homebrew/bin/ffmpeg
file /opt/homebrew/bin/ffmpeg
otool -L /opt/homebrew/bin/ffmpeg

/opt/homebrew/bin/ffprobe -version
shasum -a 256 /opt/homebrew/bin/ffprobe
file /opt/homebrew/bin/ffprobe
otool -L /opt/homebrew/bin/ffprobe
```

Retain exact version string, binary hash, build configuration, architecture/file identity and linked-library list. Sanitize unrelated user paths if any appear.

## Mac-sensitive generated-media tests

At the reviewed Git SHA and intended project interpreter:

```bash
PYTHONPATH=src:experiments:. <project-python> -m pytest -q \
  tests/vip_fvs/integration/test_exact_interval_generated_media.py \
  tests/vip_fvs/integration/test_local_preview_real_tools_generated.py \
  --junitxml=<bundle>/tests/vip-fvs-mac-sensitive.xml
```

These use generated media only. Retain concise pytest summary, JUnit, exact command and exit code. Do not repeat broad pure-Python suites in Codex if ChatGPT has already executed and cold-reviewed them at the same SHA. If portable execution is still `NOT_OBSERVED`, keep it in `CHATGPT_PORTABLE_EXECUTABLE`; do not relabel it Mac-only.

## Optional Gate-0 signing/App-Sandbox evidence — separately authorized only

The generic ChatGPT verification bundle does **not** retain raw verbose signing identity by default.

A separately owner-authorized Gate-0 signing/App-Sandbox task must use the governing privacy-reduced/derived evidence contract. The generic bundle may retain only derived facts that contract authorizes, with hashes/provenance and sanitization recorded in `MANIFEST.json`.

Do not generically collect or retain certificate common names or signing-authority display names, personal names, email fields, redundant human-readable signing identity, private signing keys/material, or Keychain exports.

If a governing Gate-0 task needs raw command output transiently to derive approved evidence, that raw output remains local/ephemeral unless the exact governing contract explicitly authorizes retention. Any live hostname/provider-shaped probe remains separately authorization-gated.

## Bounded runtime evidence

Include only review-relevant JUnit/test summaries, bounded logs with hashes, relevant receipt/probe JSON, tool/model identity manifests, workspace-verifier output and exact target refs. JSON fields remain claims until the governing verifier revalidates them.

## Explicit exclusions

Never include by default: API keys/tokens/passwords/credentials; private signing keys; Keychain exports; serial numbers; hardware/platform UUIDs; provisioning UDIDs; equivalent unique device identifiers; raw human-readable signing identity; real/private/archive video; model weights; venvs; caches/vector stores; large unrelated outputs; personal files; broad machine inventories.

## Consumption rule

The bundle proves only the represented sanitized Mac facts, tool hashes, Git SHA, commands and artifacts. It is not repository authority and does not prove another machine/tool build or later commit.
