# ChatGPT Verification Bundle — Proposed Contract

A future Codex task should prepare a sanitized archive for user upload when ChatGPT needs local-only evidence.

Suggested structure:

```text
chatgpt-verification-bundle/
  MANIFEST.json
  README.md
  environment/
    sw_vers.txt
    uname.txt
    hardware-summary.txt
    python-version.txt
    python-environment.txt
  tools/
    ffmpeg-version.txt
    ffmpeg-buildconf.txt
    ffmpeg-sha256.txt
    ffprobe-version.txt
    ffprobe-sha256.txt
    ffmpeg-linked-libraries.txt
  repository/
    git-status.txt
    git-refs.txt
    workspace-verifier.txt
    secret-scan-summary.txt
  tests/
    commands.json
    pytest-summary.txt
    junit.xml
  gate-runtime/
    relevant-bounded-logs/
    relevant-json-receipts/
    relevant-probe-json/
  manifests/
    model-identities-and-hashes.json
    tool-identities.json
```

## Exclusions

Never include by default:
- source/private/archive video;
- API keys, tokens, passwords;
- private signing keys;
- raw keychains;
- model weights;
- virtual environments;
- caches/vector stores;
- huge generated outputs;
- unrelated user files.

## Purpose

The bundle lets ChatGPT inspect local-only facts without pretending Linux execution equals Mac execution.

The bundle is evidence input, not repository authority unless separately integrated and reviewed.
