# Task 9 tree review

- Run/lane: `run-20260927-g0r/task9-tree-review`
- Review target: `5ac908cf46ce19076af66f2926fd32ceccc9d291`
- Base advertised by dispatch: `8397fad934cf5ba6e8d8dcf14e6e13920e283b1c`
- Mode: review only; no product paths changed

## Disposition

**FAIL / do not accept.** The candidate has useful post-commit Git identity and
payload rereads, but the frozen tree contract is not demonstrated and the
candidate cannot currently execute its own seal tests.

## Findings

1. **🔴 Blocker — projection source bytes are silently replaced by synthetic
   defaults.** `macos_stage_b_evidence_seal.py:77-82` maps the required
   `code-region.bin` and `superblob-index.bin` members through `getattr(...,
   default)`, producing `b""` and 52 zero bytes when those members are absent
   from the projection. That violates exact source-to-S9 mapping and makes
   rereading the staged bytes at `:112-114` vacuous: it only proves the bytes
   equal the defaults the seal invented. The implementation must obtain the
   exact measured source members and fail closed when they are unavailable.

2. **🔴 Blocker — S7 preservation is checked only by path names, not by the
   inherited blob identities.** `_validate_s7_tree` (`:21-37`) parses OIDs but
   discards them; the later `expected_paths` check (`:96-111`) likewise checks
   only the set of names. A changed `S1.json`, `S2.plist`, `S3.json`, or
   `S4.json` blob could therefore be accepted if the path set is unchanged.
   Capture the exact S7 `(path, mode, type, oid)` map and compare every
   inherited entry in B after commit/tree reread.

3. **🔴 Blocker — the published tests do not establish the required tree
   contract and fail before reaching seal.** `tests/gate0/unit/test_evidence_seal.py:21-30`
   creates `S1.json`, `S2.plist`, and `S7.marker`, not the required four-file
   S7 anchor (`S1.json`, `S2.plist`, `S3.json`, `S4.json`). Thus
   `_validate_s7_tree` would reject this fixture. Separately, every seal test
   calls `project_signed_image` with a short `codedirectory` and no
   `superblob_index` (`:33-35`, `:42-44`, `:48-50`), so the projection function
   raises before `seal_n4b` is exercised. The tests need a valid synthetic
   signed-image fixture and explicit assertions for parent, commit tree,
   inherited OID/byte preservation, exact S9 path names, and source-member
   rereads.

4. **🟡 Suggestion — the S7 `S9` guard is unreachable/redundant.** At
   `:32-36`, a root entry named `S9` would already make the exact-name tuple
   differ from the four allowed names, so the dedicated check can never be the
   reported failure. This is minor, but a direct check before the exact-name
   comparison would make the intended rejection explicit.

5. **🟡 Suggestion — self-identity verification is narrower than the object
   invariant.** The payload scan at `:115-117` checks the new commit and tree
   IDs but does not verify every B tree/blob object against the exact S7 and S9
   OIDs returned by plumbing. Add assertions that `commit_tree(B) == result`
   tree, `parent(B) == S7`, each S9 path has the expected blob OID, and each
   inherited path retains the exact S7 OID. The current commit/tree reread is a
   good start.

## Verification

Command:

```text
PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/pytest -q tests/gate0/unit/test_evidence_seal.py tests/gate0/unit/test_evidence_projection.py
```

Result on `5ac908cf46ce19076af66f2926fd32ceccc9d291`: **6 failed, 1 passed**.
The failures begin with the required `superblob_index`/CodeDirectory validation;
the seal tests therefore do not reach the new tree checks. The review was
otherwise static against the exact candidate source and tests.

## Required follow-up

Make the projection-to-seal source binding explicit, remove default byte
substitution, repair the S7 fixture and signed-image fixture, compare inherited
blob OIDs and bytes after commit, and add falsifiers for altered inherited
bytes, wrong source member bytes, missing S9 paths, and self-identity payloads.

