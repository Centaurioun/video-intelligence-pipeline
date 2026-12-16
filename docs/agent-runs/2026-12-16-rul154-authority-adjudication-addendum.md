# RUL-154 authority adjudication addendum

This additive record completes the RUL-153 incident record without changing the historical RUL-150 or RUL-153 receipts.

## RUL-152 conflict resolution

RUL-152's statement that the original Stage 2 attempt was unused is withdrawn. The attempt `rul147-20261216-a` began at `2026-12-16 19:50:27 UTC`, when the attempt clock and initial fixture preparation began. The malformed timeout argument caused exit 125 about three seconds later, before `hdiutil` launched. The one attempt is **CONSUMED**. RUL-152's instruction to execute that attempt was revoked by RUL-154. No retry is authorized.

## F22 — Exact adjudication

Target: `/Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13`

- `AUTHORIZATION_BOUNDARY_DEVIATION`: CONFIRMED.
- `PRIOR_EXACT_TARGET_AUTHORITY`: INSUFFICIENT.
- `ARCHITECT_DIRECTIVE_AMBIGUITY`: CONTRIBUTING_FACTOR.
- `INTENTIONAL_VIOLATION`: NOT_ESTABLISHED.
- `RETROSPECTIVE_AUTHORIZATION`: NOT_GRANTED.
- `STATIC_EXECUTABLE_EVIDENCE`: PRESERVED; SHA-256 `747ca8797fea0949368e9e39d0f75b1eeadbae6c24edadda792ae22299e47a01`, size 17,593,392 bytes, Mach-O arm64 EXECUTE.
- `REPEAT_INSPECTION`: NOT_REQUIRED; do not inspect the target again.
- `PYTHON_EXECUTION_COMPATIBILITY`: NOT_OBSERVED.

RUL-151's general continuation wording did not expand the earlier exact-path grant beyond the newly discovered symlink target. The Architect acknowledged that RUL-151's wording contributed to the ambiguity. The static evidence remains preserved; no retrospective authorization is implied.

The two prerequisite directories were created under RUL-151 authority, mode 0700. Their creation duration is `NOT_RECORDED`.

## Preservation and continuing holds

The original attempt receipt and evidence, raw local attempt log, preserved `/tmp/rul150-start-record`, static Python identity report, and accepted Stage 1 artifacts remain unchanged. This addendum does not access those local artifacts. Stage 2 remains consumed and no retry is authorized. RUL-059 and RUL-060 remain unresolved.
