# Lane A1 — Source identity

- Run: `run-20260921-local-semantic-real-pilot`
- Lane: `A1-source-identity`
- Executor: GPT-5.6 Luna, Medium
- Base SHA: `c74a5206bb234b4168a4058d081a7d7bc6d827cf`
- Scope: read-only source identity check; no media decoding performed.

## Observed file

| Field | Value |
|---|---|
| Path | `/Users/yusuf/Movies/kolaj-1-uzun.mp4` |
| Size | `841521389` bytes |
| Modification time | `1789495404.0199847` Unix seconds |
| Modification time | `1789495404019984763` ns since Unix epoch |
| SHA-256 | `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139` |

The observed SHA-256 exactly matches the authorized/reference digest
`3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`.

## Verdict

`PASS` — local source identity is confirmed by exact SHA-256 match. No claim is
made about media contents or decodability because the file was not decoded.
