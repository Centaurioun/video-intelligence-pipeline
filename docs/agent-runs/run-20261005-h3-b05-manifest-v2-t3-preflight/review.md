# H3-B05 Manifest-v2 T3 attack portability preflight

## Disposition

`PREFLIGHT_COMPLETE`. This is a read-only preparatory audit of the approved design, implementation plan, A01–A22 attack matrix, plan test matrix, F2 parser API, and the current Python/macOS runtime. It makes no product or test edits and does not verify F3, modify F3, or authorize/unlock T4.

## Authority and evidence

- Approved design: commit `2cd4e7393c15b216ce155a7418c955963423d2f3`, `docs/superpowers/specs/2026-10-05-h3-b05-protected-model-release-manifest-v2-design.md`.
- Approved implementation plan: `docs/superpowers/plans/2026-10-05-h3-b05-protected-model-release-manifest-v2-implementation-plan.md`.
- Attack and test matrices: `docs/agent-runs/run-20261005-h3-b05-manifest-v2-design/attack-matrix.json` and `docs/agent-runs/run-20261005-h3-b05-manifest-v2-plan/test-matrix.json`.
- F2 implementation base: `a90f9d6b16d170c7f6a2f4c3f7ad01f14afe6673`; exact verification evidence: `e1840fc983be6097552b9048a972f37c676d9d32`, whose committed receipt records `VERIFIED_PASS`, 61 focused tests and 39 model-space tests, plus the frozen parser/schema/digest evidence. These historical test results were read from the receipt; this preflight did not rerun tests.
- Current runtime capability probe: macOS 26.6.2 arm64, Python 3.14.7, UCD 16.0.0; `os.open` and `os.stat` support `dir_fd`; `os.stat` supports `follow_symlinks`; `O_NOFOLLOW=256`, `O_DIRECTORY=1048576`, `O_CLOEXEC=16777216`, `O_PATH` absent; `stat.S_ISREG` available; `os.path.normcase("A") == "A"`.

## F2 interface boundary

`experiments/persistent_local_index/model_release_manifest.py` exposes the approved strict manifest loaders and canonical/digest helpers. The module parses bytes, validates schema/cross-field constraints, and computes record digests. It does not walk source/release trees, open verified files, or produce stable descriptor-bound file identities. T3 must therefore implement the plan APIs in `protected_model_release.py` and consume the F2 typed manifest and digest helpers without treating F2 path-string validation as filesystem safety.

## Portability decisions

The full per-attack mapping is in `attack-portability-map.json`. It preserves the approved refusal stage/reason and expected test mapping for every design attack A01–A22, including multiple tests where the matrix specifies them.

- **No-follow traversal:** The current runtime has the needed Python interfaces. T3 should open the trusted root once, walk each parent component using descriptor-relative `open` with `O_DIRECTORY | O_NOFOLLOW`, then open the leaf relative to its verified parent using `O_NOFOLLOW`. `O_NOFOLLOW` only on a full pathname's final component does not protect its parents. `O_PATH` is not available here and is not required when `O_DIRECTORY`, descriptor-relative operations, `fstat`, and no-follow leaf opens work. If any required primitive is absent or rejected, refuse the relevant scan; path-only `lstat` followed by `open` is not a safe fallback.
- **Links and regular files:** Use `stat.S_ISREG` on the opened descriptor metadata, require `st_nlink == 1`, and compare `(st_dev, st_ino)` across the descriptor and its no-follow path entry. If link count or identity cannot be obtained, fail closed. FIFO/socket tests should run only when their constructors work; device rejection can use the plan-approved injected stat metadata without privileges. An unsupported fixture constructor is an environment limitation, not a passing verifier result.
- **Hash-time mutation:** Hash only bytes read from the opened descriptor. Record pre-read and post-read `fstat`, bytes consumed, and a no-follow `dir_fd`-relative path stat; compare device, inode, link count, type, owner/mode and size, and available nanosecond timestamps. Any changed identity, size, timestamps, path-to-descriptor binding, read exception, or incomplete byte count refuses. Preserve the operation/error and last completed stage so an OS/runtime failure cannot be reported as the intended attack refusal. No metadata check can prove an unobserved transient mutation; the descriptor is the binding anchor and observable changes must refuse.
- **Unicode collisions:** Compute `NFC(full default casefold(NFC(path)))` exactly, while retaining the original path spelling. Current Python supports NFC and full `str.casefold()` with UCD `16.0.0`; record `unicodedata.unidata_version` in verifier identity and require equality with the authority-pinned version. If mismatched/unavailable, refuse collision validation. Do not substitute `os.path.normcase`, locale casing, simple lowercase, or filesystem normalization. If the platform cannot create two colliding directory entries, exercise collision logic on synthetic record inputs; record the fixture limitation separately from verifier refusal.
- **Source/release authority:** Source and release verification are independent exact-set scans. Null transformation is valid only for identical `{path, role, size, sha256}` projections. Any change or omission requires the separately immutable, digest-bound and authority-bound transformation manifest, exact source/release bindings, and disposition for every source path. T3 can verify these bindings only when a trusted resolver supplies an independently established authority object identity; a matching digest alone is not issuer trust. No source or release tree is modified by T3 inspection.

## Failure classification

A **fail-closed attack result** requires the planned deterministic refusal stage/reason, completed evidence through the point of detection, and evidence that the prohibited later action (payload read, copy, or publication where applicable) did not occur. An **environment failure** requires a capability probe or concrete operation error (including errno/exception class), exact primitive and runtime identity, and the last completed stage. It remains a failure/unavailable outcome; it is never reclassified as attack-test success and must not lead to a weakened assertion. The JSON matrix repeats this evidence requirement for each case.

## Scope boundary

A15 publication atomicity, A16 network/cache enforcement, and most of A14 staging mechanics are T4 concerns. The map includes them to preserve complete approved-design traceability and identifies their API/ownership boundary; T3 must not claim to verify those behaviors. A03/A04/A05/A10/A11/A12/A17/A20 include parser/authority or identity work shared with earlier/later tasks; their mapped test names remain the approved plan's names, while this map states the T3 touchpoint or marks the item as non-filesystem. The detailed owner/test mapping is machine-readable in the JSON artifact.
