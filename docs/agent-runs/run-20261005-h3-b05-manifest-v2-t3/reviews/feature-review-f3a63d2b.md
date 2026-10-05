# H3-B05 T3 Feature Review

- Run/lane: `run-20261005-h3-b05-manifest-v2-t3` / `VERIFY-T3-FEATURE-f3a63d2b`
- Base: `a90f9d6b16d170c7f6a2f4c3f7ad01f14afe6673`
- Candidate: `f3a63d2b3960bd64eaace1a97950d20e1c956e3e`
- Candidate tree: `9bb1fa8a441496d99ae38edc44d8398c78ff24e6`
- Reviewed files: `experiments/persistent_local_index/protected_model_release.py`; `experiments/persistent_local_index/tests/test_protected_model_release.py`
- Mode: read-only feature review; no candidate edits.

## Disposition

**ACCEPT — no Critical or Important findings.** The T3 code implements a fail-closed closed-file-set verifier and a deliberately narrow copy-or-omit transformation check. Source and release inputs must carry process-local seals; scans bind paths to opened directory/file identities, reject symlinks, hardlinks and special files, recheck tree state, and verify exact bytes. Unicode collision checks use NFC plus full casefold and require the exact runtime Unicode database version. Transformation checks require complete source accounting, byte-identical copies, auxiliary-only omissions, exact source/release projections and digests, all six processor assets, authorized processor/preprocessor digests, and recomputation of `space_id` from the fixed semantic-space inputs. The verifier performs no writes, model loading, or network access.

The authority boundary is consistent with the design’s separate-pin model: `verify_transformation_authority` compares authority bytes with a supplied expected digest and documents that this digest must come from an independently verified owner-authority channel. As the design states, a digest match alone is integrity, not issuer authentication. The caller must therefore supply the independently trusted pin; the T3 helper cannot establish the provenance of an arbitrary caller-supplied digest by itself. This is an explicit trust boundary, not a finding against the T3 implementation.

Coverage includes authority reference/expectation tampering, immutable identity binding, auxiliary omission, path/role/link/closed-set attacks, Unicode aliases, content and processor/preprocessor mismatch, root and TOCTOU swaps, semantic-space laundering, source/release mismatch, and incomplete transformation accounting. Tests are synthetic and do not touch protected model bytes.

## Verification

Command:

```text
PYTHONPATH=experiments:. /tmp/h3-b05-t3-venv/bin/python -m pytest -q experiments/persistent_local_index/tests/test_protected_model_release.py experiments/persistent_local_index/tests/test_model_release_manifest.py
```

Result: **90 passed**. No install, model access, or network request was made.
