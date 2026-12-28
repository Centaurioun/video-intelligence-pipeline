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

## Acceptance trace and dependencies

The current acceptance gate is tasks 1–4 above. The spec's later deliveries are independently tracked below. Preserve background silence across all adapters.

- [ ] Q1 after task 4. Freeze query and opaque source/window IDs. Blind pooled images before judging mirror, contact, legibility and occlusion. Count missing evidence separately and retain it in denominators. Require three ordered distinct samples to support motion. Record first-hit latency, call count, top-five confirmed count, unique sources and duplicate share. Compare bilingual rank fusion and source caps on held-out queries. Without independent labels keep exploratory status and original ranking defaults.
- [ ] P1 after task 3. Add a CLI client for the same MCP operations and exercise identical library IDs, rank, generation, errors and playback target in CLI, MCP and desktop. Compare exact PTS/timebase and denied cases. Keep UI secondary.
- [ ] P2 after P1. Federate authorized libraries and cap repeated occurrences. Expose names only by permission. Test duplicate sources across libraries, partial unavailability, reference frame similarity and side-by-side comparison with trusted references only.
- [ ] M1 after P1. Separate grants for collection writes and folder management. Test idempotent create/save, scoped folder admission, job progress, cancellation, retries and revocation without source mutation.
- [ ] S1 after Q1 and P2. Suggest 10–15 distinct selections for 30 or 45 seconds with cited intervals. Measure duration, overlap and evidence gaps. Return fewer with explanation on scarce evidence. No edit plan, media cuts, export or rendering.
- [ ] S2 after P2. Benchmark warm/cold latency, peak memory, storage and incremental indexing with measured corpus sizes. Treat 400 hours / 1000 videos as unverified until observed. Check Stitch PRs and current base before each workstream. Reserve one writer per contract and never auto-merge.
