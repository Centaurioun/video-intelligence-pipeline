# B-AUX T4 Exact Candidate Verification Receipt

**Disposition: NEEDS_WORK**

**Mode:** PEER_THREAD exact-candidate verifier (read-only)

**Requested model / reasoning:** `gpt-6-luna` / `medium`

**Effective model / reasoning:** `NOT_OBSERVED` / `NOT_OBSERVED` (the runtime did not expose effective routing metadata)

## Candidate identity and scope

- Checkout: `/private/tmp/baux-t4-repair-exact-verify-20261005`
- Required base: `547bffd0bb819bf31ad23b592ac7dac985ef0525`
- Candidate HEAD: `5e39e91baf3fa07073b74f9fcab21c32ba929e68`
- Candidate tree: `9d469b768db0ee533c358cc559e3d73563f211ab`
- `git merge-base HEAD <base>` returned the required base SHA.
- Working tree was clean; no repository files were changed.
- Changed paths (all four are within the authorized T4 domain):
  - `experiments/persistent_local_index/protected_model_release.py`
  - `experiments/persistent_local_index/tests/test_protected_model_release.py`
  - `experiments/persistent_local_index/tests/test_protected_model_release_cli.py`
  - `scripts/verify-protected-model-release.py`

## Environment

`sw_vers` reported macOS 26.6.2 (build 25G83); kernel `Darwin 25.6.0`, arm64. `diskutil info /System/Volumes/Data` reported APFS. The tested temporary trees were created directly under `/private/tmp` on that APFS volume.

## Verification commands and results

| Command or probe | Result |
|---|---|
| `git rev-parse HEAD HEAD^{tree}` | Exact candidate SHA and tree matched request. |
| `git merge-base HEAD 547bffd0bb819bf31ad23b592ac7dac985ef0525` | Required base returned. |
| `git status --porcelain=v1` | Empty before and after verification. |
| `git diff --name-only <base>...HEAD` | Exactly the four authorized paths above. |
| `git diff --check <base>...HEAD` | PASS, no whitespace errors. |
| `python3 -m compileall -q experiments/persistent_local_index/protected_model_release.py scripts/verify-protected-model-release.py` | PASS. |
| `PYTHONPATH=experiments:. python3 -m pytest -q experiments/persistent_local_index/tests/test_protected_model_release.py experiments/persistent_local_index/tests/test_protected_model_release_cli.py` | NOT RUN: Python 3.14.7 has no pytest. `.venv/bin/python` is absent; Xcode Python 3.9.6 and the bundled workspace Python also lack pytest. |
| `PYTHONPATH=experiments:. python3 scripts/verify-protected-model-release.py --help` | PASS; command-line help renders. |
| CLI unknown-version probe using a temporary v99 manifest and nonexistent source/release roots | Exit 2, `UNKNOWN_SCHEMA_VERSION`; both roots remained absent, confirming version refusal before root access. |
| Direct successful synthetic stage/publish probe | PASS; published bytes matched, source inode and bytes remained unchanged. |
| Deterministic destination-root symlink swap during `os.mkdir` stage creation | PASS; output was published beneath the originally pinned directory (now renamed `old-dst`); no staging directory appeared beneath the symlink target. |
| Injected post-publication verification failure | PASS for withdrawal behavior; error propagated and final generation name was absent. |
| Concurrent `_publish_directory_noreplace` probe on APFS | PASS; outcomes `[False, True]`, exactly one target publication. |
| Changed-path high-confidence secret scan | PASS, `NO_MATCHES` (AWS access-key shape, private-key header, and quoted API-key/password assignment patterns). |

Exact attempted focused test command was `PYTHONPATH=experiments:. /Users/yusuf/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 -m pytest -q experiments/persistent_local_index/tests/test_protected_model_release.py experiments/persistent_local_index/tests/test_protected_model_release_cli.py`; it stopped immediately with `No module named pytest`.

## Findings

1. **P2 — CLI contract and coverage are incomplete.** The approved plan requires a `--verify-only` option and calls for valid CLI verify-only and synthetic-publication coverage. `scripts/verify-protected-model-release.py` has no `--verify-only` argument; the CLI test module covers only unknown-version refusal and absence of network/model override options. The default behavior is verification-only, but the explicitly planned interface and successful CLI coverage are missing.
2. **Verification remains incomplete.** The focused pytest modules could not be executed in this checkout due to the missing pytest dependency. Manual probes exercised the key publication and failure paths, but do not replace the required focused suite.
3. **Primitive support was directly demonstrated only for this macOS/APFS environment.** `renameatx_np(RENAME_EXCL)` behaved atomically in the local two-writer probe. Other filesystems/platforms were not tested; the implementation fails closed when Darwin or the primitive is unavailable.

## Boundary confirmation

No model load/inference/download, provider/network activity, protected/archive media access, deployment, Gate promotion, push, or canonical-main integration was performed. The integrity result remains `NOT_ADMITTED` absent separate selection, license/use, and acquisition authority.
