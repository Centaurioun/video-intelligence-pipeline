# ChatGPT Next Wave — Owner-Approved Launch Freeze

**Status:** OWNER-APPROVED FOR NW-G0-PLAN + NW-X-PORTABILITY  
**Owner approval record:** `planning/chatgpt-first-remaining-work-v1@692aff4f62c40caf790e14b013a3d2537074e235`  
**Reviewed portfolio graph:** `chatgpt/portfolio-synthesis-v1@0778c99c39a0ed65d039c659378a0b454b90e623`  
**Controlling R3 targeted review:** `review/chatgpt-f-synthesis-v1@ffd4530956d1c3ce3dc52aa1117ae287b95a813a`

## Current bases

- canonical main: `12e3b199591511f46c9e885008ad69237f462fb7`
- Gate-0 controller authority: `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`

## NW-G0-PLAN

Branch:
`chatgpt/gate0-plan-revision-v1`

Base:
`246bc4abadbc74a7ff0690cd45b7b606c5354bbc`

The worker must revise the single authoritative Gate-0 plan surface:
`docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`

Frozen broken-plan identity:
- plan freeze: `7e849a4f76060b05961c2b6041a267db6fb0f6bf`
- plan blob: `827ad4e19f56812562dc93376a36f33204800a8d`

Governing certified/owner-approved design:
`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
- certified revision-7 freeze: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`
- spec blob: `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`

Preparation source:
`chatgpt/gate0-prep-v1@2833c24364db1b4a57db7d80fa7db47037e36e0f`
including `plan-remediation-packet.md`.

This Goal authorizes plan revision and plan-review preparation only. It does not authorize implementation.

## NW-X-PORTABILITY

Branch:
`chatgpt/cross-cutting-portability-implementation-v1`

Base:
`12e3b199591511f46c9e885008ad69237f462fb7`

Primary bounded targets:
- `scripts/verify-workspace.sh`
- `tests/vip_fvs/integration/test_exact_interval_generated_media.py`
- `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py`

Source behavior already supports explicit executable paths at relevant production seams; this Goal is test/verifier portability, not a generalized production-tool abstraction.

Preparation source:
`chatgpt/cross-cutting-portable-v1@1e46352bc12cafd5745f48268e711d44b12171d1`

This Goal uses RED-GREEN TDD and exact-snapshot portable execution where available.

## Parallelism

NW-G0-PLAN and NW-X-PORTABILITY are dependency-safe and may run in parallel.

## Hard boundaries

Neither Goal authorizes:
- Gate-0 product implementation from the revised plan;
- Gate-0 live Stage-B/App-Sandbox execution;
- provider/model calls or downloads;
- real/protected media;
- Gate promotion;
- production/export;
- destructive Git;
- canonical-main integration.
