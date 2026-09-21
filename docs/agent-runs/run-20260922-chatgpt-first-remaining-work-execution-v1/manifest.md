# ChatGPT-First Remaining-Work — Launch Manifest

**Status:** OWNER-APPROVED FOR A–E LAUNCH  
**Canonical base observed:** `main@12e3b199591511f46c9e885008ad69237f462fb7`  
**Approved hardened plan parent:** `cc90987ec0db2b5e1601c340122f678f16dc3a49`

## Launch topology

| Lane | Branch | Plan |
|---|---|---|
| A | `chatgpt/gate0-prep-v1` | `docs/superpowers/plans/2026-09-22-chatgpt-a-gate0-preparation-plan.md` |
| B | `chatgpt/gate1-prep-v1` | `docs/superpowers/plans/2026-09-22-chatgpt-b-gate1-preparation-plan.md` |
| C | `chatgpt/gate2-prep-v1` | `docs/superpowers/plans/2026-09-22-chatgpt-c-gate2-preparation-plan.md` |
| D | `chatgpt/gate3-prep-v1` | `docs/superpowers/plans/2026-09-22-chatgpt-d-gate3-preparation-plan.md` |
| E | `chatgpt/cross-cutting-portable-v1` | `docs/superpowers/plans/2026-09-22-chatgpt-e-portable-verification-plan.md` |
| F | `chatgpt/portfolio-synthesis-v1` | `docs/superpowers/plans/2026-09-22-chatgpt-f-portfolio-synthesis-plan.md` |

F is not launched until A–E and their cold reviews are durable.

## Review topology

- R1: `review/chatgpt-a-c-e-v1`
- R2: `review/chatgpt-b-d-v1`
- F cold review: `review/chatgpt-f-synthesis-v1`

## Authority

- Every A–E work branch starts from freshly verified canonical `main`.
- Workers read design/plan from the immutable planning ref supplied by the launch prompt.
- GitHub repository and Project-file access required by the lane are allowed.
- Provider/model inference/API execution, unrelated external egress, real/protected-media execution, Gate promotion, production/export, destructive Git and canonical-main mutation are not authorized.
- Candidate code/tests are allowed only under the approved candidate-implementation boundary in the design.

## Mutable Gate refs

The coordinator connector confirmed the named Gate controller branches exist but did not expose a reliable branch-head SHA through its branch-search interface during manifest creation. Therefore exact Gate-controller head SHAs are deliberately **NOT_OBSERVED in this manifest**.

Each lane must independently resolve and record its relevant mutable Gate-controller head at execution start using repository evidence. It must not inherit a stale SHA from prior chat.

## Portable execution

Portable runtime claims require:
- exact repository commit snapshot;
- acquisition/materialization method;
- environment/tool identities;
- exact commands/results.

If exact snapshot execution cannot be performed safely, runtime coverage is `NOT_OBSERVED`, not PASS.

## Uploaded FFmpeg assets available in the Project

- `ffmpeg-9.0.1.tar.xz`
  - SHA-256 `cf38e0e28c7e5605942c4a77755349b0145804a397af37eb1fb4c77cb237f635`
  - exact source archive for FFmpeg 9.0.1.

- `ffmpeg-n9.0-latest-linux64-gpl-9.0.tar.xz`
  - SHA-256 `0fdfc7026aa120390715a88f13aa367b583f91ca2d94808ab1a5ec381b10aacb`
  - extracted binary observed as `n9.0.2-3-ga5923073bf-20260921`;
  - portable Linux aid, not macOS/Homebrew equivalence.

## Owner approval

Owner approved the hardened design/plan package and requested A–E launch prompts after Brainstorming + Six-Cycle refinement.

No canonical-main mutation is authorized by this manifest.
