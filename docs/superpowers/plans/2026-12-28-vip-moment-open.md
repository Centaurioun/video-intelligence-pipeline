# VIP Moment Open Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans task by task within the VIP repository execution policy.

**Goal** — Open one verified result on explicit request and measure silent retrieval quality.
**Architecture** — The local MCP capability resolves an authorized hit before handing the target to an AVPlayer process. A hidden test mode validates the decoded sample and exits.
**Tech Stack** — Python MCP stdio, Swift AVFoundation, AppKit, AVKit.
**Spec** — docs/superpowers/specs/2026-12-28-vip-moment-open-design.md

## Global Constraints

No path argument, editing, export, public media or unsolicited window. Preserve existing V1 and V2 readers and local settings. Run tests with the shared interpreter and isolated worktree source paths.

## Review Focus

- Missing or revoked permission must deny before source access.
- Stale generation or wrong occurrence must never launch.
- A second request cannot supersede an active open without coordination.
- Nonzero track offsets and edit lists require presentation mapping.
- A successful seek with no decoded image is unverified.

## Tasks

- [ ] Native. In apps/macos/VIPMomentPlayer build a standalone helper with a JSON stdin contract. Check hidden mode with prepared VFR, edit-list and nonzero fixtures. Confirm paused state and observed sample. Reject malformed or unplayable inputs. Commit only source and tests.
- [ ] MCP. Extend tests/vip_fvs/unit/test_personal_frame_evidence.py to require a gated library_open_moment with four required IDs and no path. Confirm failure, then wire mcp_server.py, _personal_mcp_session.py and personal_delivery.py to a private playback adapter. Cover revocation, stale input, concurrent use and timeout. Run focused pytest and commit.
- [ ] Install the verified helper and Python modules in the private Codex adapter. Retain rollback. Test without windows using the actual MCP client, including read-only regression checks.
- [ ] Freeze discovery queries “Ayna önünde bale barına tutunarak çalışan öğrenciler” and “Ballet students holding the barre in front of a mirror”. Hold out “Aynaya dönük, elleri barda yan yana dizilmiş bale öğrencileri” and “A line of ballet students facing the mirror with hands on the barre”. Compare first five per mode on mirror, contact and unobstructed framing. No inference of age or motion from a still. Publish aggregate observations only.
