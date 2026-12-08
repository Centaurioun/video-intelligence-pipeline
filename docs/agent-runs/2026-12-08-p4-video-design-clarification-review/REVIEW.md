# Independent P4 Video Design Clarification Review

**Disposition:** `READY_FOR_P4_VIDEO_DESIGN_ADJUDICATION`
**Run/lane:** `VIP07-P4-VIDEO-DESIGN-CLARIFICATION-REVIEW-20261208`
**Candidate:** `085de608cf22b58057d6a9eb38d8c273c2402f1f`
**Parent:** `aeef88441ab7fbc617456a8a30e092de6098b8d6`
**Tree:** `7488609f1cc783da0cba6e36aa84753f8c665ff4`

## Review result

No blocking or high-priority design defect found in the proposal or its one-commit CLI discovery clarification relative to the repaired predecessor.

The earlier startup-binding finding is resolved at the design level. Sections 3 and 8 specify a complete `VideoReferenceServingContext` binding: registry and independently trusted commitment, lifecycle and scope, runtime/profile, build spec, target generation/revision/space, index root, admission receipt, and matching startup authority. Construction is a proposed single startup-owned factory; the same frozen context/capability is injected into adapters. The proposal expressly says no current video-reference registry loader or adapter startup path exists, identifies `load_trusted_video_config` as insufficient, and does not claim the existing CLI/MCP/Bridge paths already provide the new route.

The capability remains unavailable and unregistered until separately trusted commitment, provisioning/lifecycle, and startup-config authority are decided. Proposed registry entries are explicitly synthetic-only and scoped to synthetic local test clients. The text neither recommends production registration nor permits creation/population of entries. P3 stays the sole serving/scoring authority; POINT/text compatibility and WP-NT-3's explicit inspection and session-bound provenance boundaries remain intact. Query-source and candidate-source PTS/timebases remain separate.

The new CLI wording clearly separates parser/help command-name visibility from handler registration, dispatch, and execution. In the disabled state, the visible stable command name does not enable the route; invoking it yields `status=UNAVAILABLE, error_code=VIDEO_REFERENCE_DISABLED` before reference I/O, encoding, or scoring. MCP and Bridge omit the disabled route from discovery and return their existing unknown-tool/unknown-operation result if called by name. These statements use one startup capability state and disclose no configuration details. The changed acceptance and open-decision text agrees with the route table and failure semantics.

The proposal remains design-only: it calls for adjudication and a separately authorized implementation plan, and continues to exclude implementation, P5/T4, model/provider/media activity, production use, and Gate qualification. The current product scope and parked editing/export work are not expanded.

## Remaining decisions (non-blocking for design adjudication)

The proposal correctly leaves trusted commitment/configuration sources and entry provisioning/revocation authority open and keeps the capability disabled pending those decisions. Session lifetime and bounds, CLI session behavior, sensitive provenance retention, and exact parity serialization also remain for adjudication or a later implementation plan. These are explicitly surfaced as open decisions and do not invalidate the clarification.

## Verification and limits

- Reverified the worktree at `/Users/yusuf/.codex/worktrees/e1e1/video-intelligence-pipeline`: requested branch `codex/vip07-p4-video-design-clarification-review-20261208`, exact HEAD/tree/parent above, and clean status before writing.
- Reviewed the proposal and its focused predecessor-to-candidate diff. The candidate commit changes only `docs/superpowers/specs/2026-12-08-vip-wp-nt5-p4-video-route-and-session-design.md` (6 insertions, 5 deletions); `git diff HEAD^ HEAD --check` passed.
- No tests, implementation, runtime, provider, reference-media, production, or Gate checks were run. This is a document design review, not implementation or operational qualification.
