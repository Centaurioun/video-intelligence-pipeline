# Mac Verification Bundle v1

## Purpose

A future Codex task collects only Mac-local evidence ChatGPT cannot establish in Linux. The bundle is evidence input, not canonical repository authority. Run from an exact identified target SHA; preserve failures and exit codes rather than fixing them during collection.

## Structure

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

`MANIFEST.json` records target Git SHA, collection timestamp, command, exit code, SHA-256 and sensitivity label for every included file.

## Environment

```bash
sw_vers
uname -a
uname -m
system_profiler SPHardwareDataType
python3 -VV
python3 -m pip list --format=json
```

Record the actual project Python executable if different.

## Repository

```bash
git rev-parse HEAD
git rev-parse --verify refs/remotes/origin/main
git status --porcelain=v1 -b
git diff --check
git for-each-ref --format='%(refname) %(objectname)' refs/heads refs/remotes/origin
bash scripts/verify-workspace.sh
```

Do not capture credential-bearing remote URLs. Static review found a legacy Gate-0-only `src/**` check in `verify-workspace.sh`; preserve its output exactly and do not silently reinterpret or patch it in the collection task.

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

Keep exact version string, hash, buildconf and linked libraries together.

## Mac-sensitive generated-media tests

At the reviewed Git SHA and intended Python environment:

```bash
PYTHONPATH=src:experiments:. python -m pytest -q \
  tests/vip_fvs/integration/test_exact_interval_generated_media.py \
  tests/vip_fvs/integration/test_local_preview_real_tools_generated.py \
  --junitxml=<bundle>/tests/vip-fvs-mac-sensitive.xml
```

These use generated media only. Do not repeat broad pure-Python suites in Codex when ChatGPT has already executed and cold-reviewed them at the same SHA. If portable execution is still NOT_OBSERVED, retain it in `CHATGPT_PORTABLE_EXECUTABLE`; do not relabel it Mac-only.

## Optional Gate-0 macOS evidence — separately authorized only

```bash
codesign -dv --verbose=4 <authorized-binary>
codesign -d --entitlements :- <authorized-binary>
spctl --assess --type execute --verbose=4 <authorized-binary>
```

Any live hostname/provider-shaped probe remains separately authorization-gated.

## Bounded runtime evidence

Include only relevant JUnit/test summaries, bounded logs with hashes, relevant receipt/probe JSON, tool/model identity manifests, workspace-verifier output and exact target refs. JSON fields remain claims until the governing verifier revalidates them.

## Explicit exclusions

Never include by default: API keys/tokens/passwords/credentials; private signing keys; Keychain exports; real/private/archive video; model weights; venvs; caches/vector stores; large unrelated outputs; personal files. Redact unrelated personal path components when path identity is not load-bearing.

## Consumption rule

The bundle proves only the represented Mac tool hashes, Git SHA, commands and artifacts. It is not repository authority and does not prove another machine/tool build or later commit.
