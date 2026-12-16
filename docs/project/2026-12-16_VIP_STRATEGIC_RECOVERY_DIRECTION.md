# VIP Strategic Recovery Direction — 2026-12-16

**Authority:** Owner decision in VIP-UI04-D6-RUL-126. This record adopts the bounded recovery direction and corrected product scope. It authorizes preparation only where stated; it does not grant real-media, model, provider, production, Gate, or native-qualification authority.

## Active product

VIP is a local-first, selectively hybrid, AI-assisted video archive discovery, retrieval, browsing, and inspection product. The active direction covers deterministic inventory and provenance; natural-language video and moment retrieval; native macOS and independent MCP access to shared retrieval capabilities; previews and visual browsing; playback and navigation; and retained collections/selections. Image-reference, video-reference, and advanced multimodal retrieval remain product direction, not a release from this closeout.

Editing, automated montage, Reels generation, automated video production, rendering/export, NLE integration, and editing-specific QC are **out of current product scope**. They are not committed post-MVP milestones or acceptance prerequisites. Preserve their historical specifications, implementations, experiments, Gate 3 artifacts, and rejected alternatives without reopening them absent a new explicit Owner decision.

Scalability means measured performance and reliability of discovery across larger archives. It does not authorize speculative distributed infrastructure, Redis, new queueing systems, cloud services, or full-archive execution.

## Independent qualification surfaces

Track these surfaces separately and allow independent work to proceed without treating mounted GUI qualification as a global prerequisite:

1. **Metadata-only browsing** — source/catalog identity, full-scope filtering, counts, and paging without media authority or byte access.
2. **Synthetic component and CLI/MCP verification** — existing synthetic automated contract remains unchanged; its evidence does not establish real retrieval utility.
3. **Human-judged real retrieval utility** — a separately authorized, rights-cleared pilot with independent human judgments; not Gate 0 certification.
4. **Mounted sandboxed native macOS qualification** — actual native/Bridge behavior under a bounded, evidenced OS boundary; still distinct from a GUI component test.
5. **Authorized real-media browsing and playback** — requires source-specific rights, access, retention, and operational authority.

Keep `CODE_INTEGRATED`, `COMPONENT_VERIFIED`, `NATIVE_SYNTHETIC_QUALIFIED`, `REAL_OPERATION_QUALIFIED`, and `PRODUCT_ACCEPTED` distinct. A result at one surface does not silently promote another.

## OS-native recovery direction

Use phased, operation-decoupled recovery. The September 2026 Stage-B App Sandbox experiment is historical feasibility evidence, not proof of current complete isolation. The next Orchestrator should first prepare and, under a separate execution release, run a bounded App Sandbox and inherited-Python smoke probe before investing in permanent packaging.

Security-Scoped Bookmarks are a candidate for read-only archive access. Verify subprocess behavior; do not assume dynamically acquired access propagates to Python. App Sandbox results must not be generalized to universal host/system-service isolation or all network denial. Preserve application-level authority, integrity, provenance, and source-native PTS/timebase safeguards unless a separately approved dependency analysis justifies a change.

Do not automatically activate VM, new-user-account, firewall, or deprecated `sandbox-exec` fallbacks. RUL-126 cancels the Parallels provisioning/upgrade/external-storage path and states that the RUL-069 through RUL-073 infrastructure prerequisites no longer block ordinary engineering.

## Real retrieval utility pilot — preparation only

Prepare the smallest useful proposal around approximately 5–10 Owner-authorized, rights-cleared representative videos; one pinned local runtime/model profile; frozen representative natural-language queries; a transparent metadata-only baseline; independent human relevance judgments; Top-K usefulness and failure analysis; source attribution and native temporal evidence; and a resource, retention, and abort budget. Report operational readiness separately from retrieval quality.

Do not access source media, download/load a model, call a provider, or execute inference under RUL-126. The pilot does not require mounted GUI qualification first. AI-generated labels are not human gold. A human-judged pilot is not Gate 0 certification.

## Current execution boundary

RUL-126 authorizes the bounded RUL-124 closeout, this strategic record, and succession preparation. Candidate integration requires Principal Architect adjudication. Canonical `main` remains untouched. Real/protected media, model downloads or queries, providers/cloud, mounted app/Bridge qualification, App Sandbox experiment execution, VM/user provisioning, security-setting changes, production promotion, Gate promotion, and destructive cleanup remain prohibited by RUL-126.

**Evidence references:** Owner-approved product direction in [`PRODUCT.md`](../../PRODUCT.md) and [`00_PROJECT_CHARTER.md`](00_PROJECT_CHARTER.md); RUL-125 full-project review in [`PROJECT-STATE-AND-STRATEGIC-REVIEW.md`](PROJECT-STATE-AND-STRATEGIC-REVIEW.md); the September Stage-B record is retained under `docs/agent-runs/run-20260913-macos-stage-b-signed-continuation/`. The current handoff links this record in its newest dated block; historical entries below it are not rewritten.
