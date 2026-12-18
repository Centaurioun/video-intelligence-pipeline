# VIP — Evidence Index and Coverage

**Mission:** `VIP-SWARM-RECOVERY-2026-12-18` | **Results Branch:** `audit/vip-swarm-recovery-20261218-results`

---

## 1. Verified Git Anchors

- `origin/main`: `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`
- `audit/vip-swarm-recovery-20261218-brief`: `eec80c7bb032f94b933894040cb32b973d8a20b1`
- `codex/vip-fin-26-f23-rul233-doc-remediation` (F23 successor): `78246b60a6dfa66eeadee02918872b866e5f2568`
- F23 product candidate: `50589cf5bd56f240ad3303724a958ee94f9c6858`
- `codex/vipfin26-e11-20261217` (E11 MCP): `33cd0c270`
- `codex/vipfin26-e12-20261217` (E12 parity): `0d7f19c0b`
- Earlier engineering anchor: `f0f2238a063a93f9da214907b0abcf28aef00896`
- Historic qualification anchor: `0061c8c6b23f9a16175d309344f4d0d24f4a9b0b`

---

## 2. Swarm Lane, Model & Effort Records

*(Zero Carbon models used; all lanes ran static/read-only in `workspace:"inherit"`.)*

| Lane | Model | Role / Scope | Board Seq | Status |
|---|---|---|---|---|
| `coordinator` | Gemini 4 Neon (Medium) [Plan] / Gemini 4 Hydrogen (Low) [Exec] | Orchestration, synthesis, report publication | `#1–#7`, `#11`, `#20` | Active |
| `inventory` | Gemini 4 Hydrogen (Low) | Refs, 31 H3 packets, F23 manifest, receipts | `#8` | `[done]` |
| `architecture` | Gemini 4 Neon (Medium) | Decisions, contracts, as-built map | `#12` | `[done]` |
| `delivery` | Gemini 4 Neon (Medium) | 31-packet portfolio & critical path | `#13` | `[done]` |
| `mcp` | Gemini 4 Neon (Medium) | MCP stdio, `mcp_tools.py`, `E11`/`E12`/`E21` | `#14` | `[done]` |
| `evidence` | Gemini 4 Neon (Medium) | CI/test scope, false-green seams | `#15` | `[done]` |
| `retrieval` | Gemini 4 Neon (Medium) | Stack A/B, terminology, `C11`/`C12`/`C21` | `#16` | `[done]` |
| `media` | Gemini 4 Neon (Medium) | `ffprobe`, PTS/timebase, previews, `O_NOFOLLOW` | `#17` | `[done]` |
| `desktop` | Gemini 4 Neon (Medium) | SwiftUI, Bridge, Defects A–E, `F12`/`D23`/`D24` | `#18` | `[done]` |
| `runtime` | Gemini 4 Neon (Medium) | EG2, B12, RUL273, P1.3/Stage C/R223 | `#19` | `[done]` |
| `verifier` | Gemini 4 Neon (Medium) | Independent adversarial verification | `#21` | `[done]` |
| `monitor` | Gemini 4 Hydrogen (Low) | Stall monitor | — | Waiting |

---

## 3. Coverage, Limitations & Pre-Publication Checks

- **Covered (`VERIFIED_SOURCE` / `VERIFIED_RECEIPT_SCOPE`):** All active `src/vip_fvs/`, `src/gate0/media/`, `apps/macos/VIPDesktop/`, `experiments/persistent_local_index/`, `experiments/retrieval_quality/`, `tests/vip_fvs/`, `.github/workflows/`, and governing `docs/`.
- **Omissions & Limitations (`NOT_OBSERVED` / `REPORTED_ONLY`):** Private Codex logs/worktrees, local media directories, model weights, and live macOS/MPS/SwiftUI/MCP runtime execution were intentionally not accessed or executed per static-only audit rules.
- **Pre-Publication Checks:** Verified `origin/main` unchanged (`4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`), diff restricted to `AUDIT-MISSION.md` + 7 `results/*.md` files, and zero private paths or secrets in published reports.
