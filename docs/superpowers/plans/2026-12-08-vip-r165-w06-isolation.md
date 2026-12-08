# VIP W06 Native Isolation Diagnosis Plan

> **For agentic workers:** Use this plan only after a separate read-only diagnostic release. It does not authorize native application launch or host database access.

**Goal:** Determine from existing evidence what must be true before a safe, isolated synthetic GUI execution path can be qualified.

**Architecture:** Diagnose W06 from preserved records, process/configuration provenance and static path resolution. Produce a minimal isolation decision record. No attempt to reproduce the historic unsafe launch; no GUI launch or host collection database access in this packet.

**Tech Stack:** Existing W06 receipts and native isolation documentation, Git provenance, static source/config review.

**Spec:** Architect R165 design ruling; canonical R164 publication `988d89d8ba31d5cc87e393b1a13d04699c51bc81`; W06 identity `VIP06-PROBLEM-W06-A-001`.

## Global Constraints

- W06 is OPEN: reported host-default collection DB access; persistent side effects NOT_OBSERVED; containment reported; safe GUI launch/attachment NOT_ESTABLISHED.
- Do not access or inspect the host collection database.
- Do not repeat the previously unsafe launch procedure.
- Do not run any GUI/MCP process or change machine state under this plan.
- A later temporary-root probe requires its own explicit authority.

## Review Focus

- Historical observations conflated with independently verified state: label source and confidence separately.
- Static path resolution can fall back to host defaults: trace every config/root precedence path.
- Database path symlinks or aliases conceal persistence: require path canonicalization checks before any later process.
- GUI/app attachment state is unknown: do not infer isolation from process startup alone.
- A clean diagnosis is mistaken for runtime qualification: receipt must state no launch occurred.

---

### Task 1: Reconcile existing W06 evidence

**Files:**
- Read: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
- Read: `docs/project/VIP-06_TERMINAL_HANDOFF_2026-12-03.md`
- Read: existing W06 issue/receipt artifacts named by those records
- Create: `docs/agent-runs/<authorized-diagnostic-id>/W06_DIAGNOSIS.md`

**Interfaces:** Consumes preserved report, independent review, commit and process/config provenance. Produces an evidence table separating observed, reported, contradicted and `NOT_OBSERVED` facts.

- [ ] Resolve each W06 claim to a dated artifact, source and commit; leave unlocated evidence `NOT_OBSERVED`.
- [ ] Identify the exact reported configuration/default resolution and what prior containment evidence did and did not establish.
- [ ] Do not access host application databases, enumerate sensitive data, launch, attach or mutate state.
- [ ] Peer-check all conclusions against cited primary artifacts and preserve contradictory records.

### Task 2: Define the minimum future isolated probe contract

**Files:**
- Modify: `docs/agent-runs/<authorized-diagnostic-id>/W06_DIAGNOSIS.md`

**Interfaces:** Consumes Task 1 evidence. Produces prerequisites for a separate synthetic-only probe: explicit temporary database/config/artifact roots, path canonicalization, process/environment provenance, observable startup refusal, teardown without touching host defaults, and safe GUI attachment requirements.

- [ ] Specify pre-launch proof of all writable roots under the designated temporary directory and rejection when any path resolves outside it.
- [ ] Specify that test data are generated synthetic fixtures and that the host collection DB is never opened.
- [ ] Define observable proof needed for startup, process attachment and persistence boundary; mark runtime requirements not statically provable.
- [ ] State the exact stop condition for any mismatch, unknown fallback or hidden host-default path.

**Dependencies:** read-only diagnostic release only. Any subprocess, MCP or native GUI probe is a separate future task requiring explicit authority.

**Acceptance:** a traceable diagnosis and bounded isolation contract make no runtime claims; every W06 claim has evidence/status; no host database, GUI or app state was touched.

**Stop condition:** relevant W06 evidence is missing, contradictory or inseparable from protected host state. Return unresolved status without attempting reproduction.
