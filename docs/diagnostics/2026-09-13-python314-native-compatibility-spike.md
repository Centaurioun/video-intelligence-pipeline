# Python 3.14.7 Native Compatibility Spike

**Status:** diagnostic result only; this does not resume or certify Stage A.  
**Base preserved:** `implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`  
**Spike branch:** `diagnostic/python314-compat-spike-20260913`

## Interpreter

The requested existing interpreter was verified read-only:

- executable: `/opt/homebrew/opt/python@3.14/bin/python3.14`
- version: Python 3.14.7
- machine: `arm64`
- platform: `macosx-26.0-arm64`
- `/opt/homebrew/bin/python3`: Mach-O arm64

## Dependency compatibility

The Stage-A direct intent was resolved using:

```text
/opt/homebrew/bin/python3 -m pip install --dry-run --ignore-installed --only-binary=:all: --report resolve.json -r requirements/gate0-macos-stage-a.in
```

Resolution succeeded with 40 binary-wheel distributions. The run-scoped lock digest was `f316b28076e8b4ee7f0e36369d91c819d30bd32e185dca2ac7d4a6c548c6f1c7`; report digest was `6e59dd862da50c403e96bbe8c9df5c550fd7d97befd0857eab3bde41c3a52123`.

The isolated venv was installed with `--no-index --find-links --no-deps --require-hashes`; `pip check` returned clean. Main package versions:

`torch 2.14.0`, `transformers 5.17.0`, `tokenizers 0.23.2`, `sentencepiece 0.2.2`, `safetensors 0.8.0`, `Pillow 12.3.0`, `numpy 2.5.3`, `psutil 7.2.2`, `pytest 8.3.3`.

## Frozen local SigLIP smoke

The frozen local model root was used; no model download or revision change occurred. Offline controls were set: `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, controlled `HF_HOME`, `TRANSFORMERS_CACHE`, `local_files_only=True`, and `trust_remote_code=False`.

The first load exposed one missing transitive runtime dependency: `protobuf`. Systematic debugging isolated this to `SiglipTokenizer` backend requirements. A compatible `protobuf 7.36.1` universal2 abi3 wheel (`sha256:3cf2ee25d006cee57294a1196ea43b37feb78e0dcd1e8af5c1aeddb777655aca`) was resolved and installed only into the run-scoped venv. No repository dependency file was changed.

With protobuf present, two separate OS processes loaded the frozen model on CPU and embedded the same deterministic synthetic 224×224 PNG:

- image vector: finite, non-zero, shape `(1, 768)`, digest `9f85592d0f6046d72d459991099bd10e936adce1c3f11b9ff3cc6dd751f89148`
- text vector: finite, non-zero, shape `(1, 768)`, digest `a5e7670231f9fc9e970d7641d99cf718924bfa83d7f3fd07be7ce1daedd5b1f0`
- image/text dimensions equal: yes
- repeat 1 and repeat 2 identities: equal
- model asset hashes before/after: unchanged

Transformers 5.17.0 API note: `SiglipModel.get_image_features()` and `get_text_features()` returned `BaseModelOutputWithPooling`; the usable representation is its `pooler_output` tensor. This is a compatibility finding for a future adapter review, not a Stage-A promotion.

## Native FFmpeg synthetic check

Using `/opt/homebrew/bin/ffmpeg` and `/opt/homebrew/bin/ffprobe`, a deterministic synthetic MP4 was generated outside Git. ffprobe reported:

- stream index: `0`
- codec type: `video`
- time base: `1/16384`
- best-effort PTS: `[0, 8192, 16384]`
- media SHA-256: `6a25a4ac68b4ed4402286492cc83c922262c187c7f0a1c8d77cee5b5be8b91b9`

## Result and boundaries

**Diagnostic answer:** the required native ML stack can load and execute on the existing Apple-Silicon Python 3.14.7 environment after adding the missing `protobuf` runtime dependency and accounting for the Transformers 5.17 pooled-output API. This is compatibility evidence only.

This spike did not modify the blocked Stage-A attempt, canonical `main`, preservation refs, or historical receipts; did not access protected media; did not run scored Gate-0; did not activate Issue #17; did not begin Stage B; and did not promote any gate.

Run-scoped venv, wheelhouse, cache, synthetic media, and raw logs remain outside Git under `/tmp/gate0-python314-spike.Ls7XzK/` and are not automatically deleted.
