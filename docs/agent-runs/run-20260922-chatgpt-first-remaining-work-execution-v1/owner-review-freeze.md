# Portfolio Graph — Owner Review Freeze

**Status:** READY FOR OWNER REVIEW  
**Canonical main:** `12e3b199591511f46c9e885008ad69237f462fb7`  
**Corrected F synthesis:** `chatgpt/portfolio-synthesis-v1@0778c99c39a0ed65d039c659378a0b454b90e623`  
**Controlling R3 targeted review:** `review/chatgpt-f-synthesis-v1@ffd4530956d1c3ce3dc52aa1117ae287b95a813a`

## Review disposition

- `F_FINAL_VERDICT=PASS_WITH_FINDINGS`
- `BLOCKING_FINDINGS=NONE`
- `F_OWNER_REVIEW_READY=YES`

Closed:
- `R3-B01`
- `R3-B02`
- `R3-B03`
- `R3-B04`

Residual non-blocking:
- `R3-N01`: one stale downstream phrase says `frozen Mac-measured artifacts` for Gate-2 disposition replay. The load-bearing graph already permits another exact accepted environment if the frozen study selects one. Normalize that phrase to `frozen measured artifacts from the exact accepted environment` during later controlled synthesis integration or the next bounded F maintenance edit.

## Meaning of owner graph approval

Approval of this portfolio graph authorizes the routing/allocation framework only.

It unlocks the next ChatGPT wave:
- `NW-G0-PLAN` — authoritative Gate-0 plan revision + fresh clean review;
- `NW-X-PORTABILITY` — bounded workspace-verifier and FFmpeg-test portability work.

It does NOT itself authorize:
- Gate-0 implementation;
- Gate-0 runtime policy or live Stage-B probe;
- provider/model execution;
- model downloads;
- real/protected-media work;
- Gate promotion;
- production/export;
- destructive Git;
- canonical-main integration.

Those remain separately gated by the graph.

## Critical path after approval

`NW-G0-PLAN`
→ clean Gate-0 plan review
→ owner plan approval
→ separately explicit Gate-0 implementation authorization
→ portable/static implementation
→ safe Mac preflight + runtime-policy preparation
→ explicit live-probe authorization
→ live Stage-B/App-Sandbox evidence
→ terminal Gate-0 reconciliation
→ Gate-1 upstream provenance.

`NW-X-PORTABILITY` may proceed in parallel and is non-critical-path.

No Codex residual Goal should start before the corresponding ChatGPT/owner prerequisites close.
