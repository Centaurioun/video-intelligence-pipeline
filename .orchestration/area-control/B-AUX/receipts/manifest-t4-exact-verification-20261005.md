# B-AUX Manifest-v2 T4 exact-candidate verification receipt

- **Disposition:** NEEDS_WORK
- **Mode:** PEER_THREAD
- **Requested model / reasoning:** `gpt-6-luna` / `medium`
- **Effective model / reasoning:** NOT_OBSERVED / NOT_OBSERVED
- **Candidate:** `44133305a852ddb4be4896f5d209409347feb37a`
- **Tree:** `b4e02288758dff0305d5408a2027b588d03d29f4`
- **Required base:** `547bffd0bb819bf31ad23b592ac7dac985ef0525`
- **Changed paths (exactly the four authorized paths):**
  - `experiments/persistent_local_index/protected_model_release.py`
  - `scripts/verify-protected-model-release.py`
  - `experiments/persistent_local_index/tests/test_protected_model_release.py`
  - `experiments/persistent_local_index/tests/test_protected_model_release_cli.py`

## Verification evidence

All commands ran in a separate detached checkout at `/private/tmp/baux-t4-independent-verification-20261005`. The candidate checkout was not modified and no push was attempted.

- `git rev-parse HEAD HEAD^{tree}` — exact SHA/tree match.
- `git diff --name-only 547bffd0bb819bf31ad23b592ac7dac985ef0525..HEAD` — exactly the four authorized paths above.
- `git diff --check 547bffd0bb819bf31ad23b592ac7dac985ef0525..HEAD` — PASS (no output).
- `PYTHONPATH=experiments uv run --with pytest --python 3.14 pytest -q experiments/persistent_local_index/tests/test_protected_model_release.py experiments/persistent_local_index/tests/test_protected_model_release_cli.py` — PASS, 36 passed in 0.18s.
- `PYTHONPATH=experiments python3 -m compileall -q experiments/persistent_local_index/protected_model_release.py scripts/verify-protected-model-release.py` — PASS.
- Tracked secret-pattern scan over the four changed paths using `git grep -n -I -E 'AIza…|AKIA…|github_pat_…|sk-…|BEGIN … PRIVATE KEY' HEAD -- <four paths>` — PASS, no matches.
- Platform: Darwin arm64, macOS 25.6.0; filesystem at `/private/tmp` reports filesystem type `/` and device id `16777230` via `stat -f 'filesystem=%T device=%d' /private/tmp`.
- Direct `ctypes` probe found `renameatx_np`; publishing a directory with flag `0x4` succeeded, then a second publication to the occupied name returned `-1`, errno `17` (`EEXIST`). The test `test_atomic_directory_publish_primitive_race_has_one_winner` also passed as part of the focused suite.
- Source preservation is covered by `test_root_and_file_identity_are_pinned_and_source_is_not_mutated` and `test_stage_and_publish_verified_bytes_preserves_source_and_reverifies`; both passed.

## Finding

**P-T4-PUBLISH-PRIMITIVE-PORTABILITY remains open: destination-root no-follow is not race-safe during staging.** `stage_and_publish_synthetic_release` checks `destination_root` via `_open_root`, closes the descriptor, then calls path-based `tempfile.mkdtemp(dir=dest)`. A concurrent replacement of `dest` with a symlink between these operations causes the staging directory to be created in the symlink target; the code later refuses when reopening the target parent and cleans up, but it has already traversed the swapped destination path. I reproduced this by replacing the destination with a symlink immediately before `mkdtemp`: the raised refusal was `ROOT:ROOT_ESCAPE_OR_SYMLINK`, while the stage creation's real parent was the symlink target. Use a descriptor-relative creation path anchored to the already-verified directory, or an equivalent race-safe design, then add a deterministic regression test and rerun the focused suite. The current macOS no-replace primitive itself worked in the direct probe; the remaining issue is the staging root race, not an observed replacing-rename fallback.

No tests used protected media, model loading, network access, downloads, admission, or production paths. Integrity status remains distinct from admission. No other out-of-scope paths were changed.
