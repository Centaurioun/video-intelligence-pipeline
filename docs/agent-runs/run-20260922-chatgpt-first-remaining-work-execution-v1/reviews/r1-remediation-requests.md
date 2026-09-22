# R1 Remediation Requests

## Scope rule

This document requests bounded corrections only. R1 does not implement them, does not modify the reviewed lane branches, and does not authorize product/runtime architecture changes.

## RR-E1 — close E-B1 FFmpeg durable-provenance gap

**Owner:** original Lane E lineage / later explicitly authorized correction worker.

**Why:** the Lane-E plan requires exact commands/results for portable execution; the frozen package records only a descriptive command shape and summarized probe values.

**Bounded correction:**

Add one durable evidence file under:

`docs/agent-runs/run-20260922-chatgpt-e-portable-v1/`

containing, for each behavioral FFmpeg comparison:

1. exact FFmpeg and ffprobe version strings;
2. exact binary SHA-256 values;
3. exact argv arrays for source generation, interval trim/re-encode and probing;
4. command return codes;
5. bounded raw ffprobe JSON, or SHA-256 plus a committed bounded extraction that contains every field used in the conclusion;
6. source PTS list, source/output time base, frame count, first output PTS, frame duration and stream `duration_ts`;
7. evidence qualification:
   `CHATGPT_LINUX_SANDBOX / MEASURED`;
8. explicit conclusion:
   `FFMPEG_VERSION_SENSITIVE` only;
9. explicit exclusions:
   no inference to exact 9.0.1, macOS/Homebrew or source-frame correctness beyond the measured shape.

Do not alter repository production/test code merely to close this documentation/provenance defect.

**Acceptance test:**

An independent reviewer can reconstruct the exact commands and every value used to derive the 1-vs-10 observation from the corrected lane branch without relying on conversational history.

## RR-E2 — close E-B2 Mac-bundle privacy/minimality gap

**Owner:** original Lane E lineage / later explicitly authorized correction worker.

**Why:** raw `system_profiler SPHardwareDataType` may retain unique device identifiers; raw verbose codesign evidence can expose human-readable signing identity inconsistent with the project's evidence-minimization direction.

**Bounded correction:**

Revise `mac-verification-bundle-v1.md` so that:

1. hardware collection is allowlist-based and retains only load-bearing properties;
2. serial number, hardware UUID, provisioning/UDID and equivalent unique device identifiers are explicitly excluded/redacted;
3. if filesystem type is load-bearing for a Mac/APFS claim, collect only the filesystem type for the exact test location, without volume UUID or unrelated mount metadata;
4. environment-package capture is limited to the actual project interpreter/environment needed for the selected tests rather than a broad machine inventory where practicable;
5. Gate-0 signing evidence remains separately authorized and follows the governing privacy-reduced derived-evidence contract;
6. raw human-readable certificate authority/common-name/personal-name/email fields are not included in the generic verification bundle by default;
7. bundle manifest records sensitivity class and sanitization performed for each retained artifact.

**Acceptance test:**

The corrected bundle contract can establish the needed Mac-local tool/test facts without retaining unique device identifiers, credentials, private media, model weights, private signing material or unnecessary human-readable signing identity.

## RR-C1 — reconcile DEP-4 state token later; no Lane-C code change

**Finding:** C-N1.

**Owner:** owning Gate-2/state-maintenance authority, not Lane C autonomously.

Reconcile whether the authoritative current token is
`PARKED_UPSTREAM_GATE0` or `PARKED_GATE0_REMEDIATION`, while preserving the already-agreed substantive facts:

- missing Gate-0 projection-rebuild entrypoint;
- no Gate-2 repair authority;
- synthetic fake only at M3;
- no real Gate-2 unblock.

This is bookkeeping/state reconciliation. It must not be used to widen Gate-2 authority.

## RR-C2 — future real-admission hardening remains gated

**Finding:** C-N2.

No immediate code change is requested by R1.

Before any future scored real Gate-2 run, the owning authority must ensure P1/P2/P4/P6/P7/P8 are semantically enforced in the real admission path:

- simplest admissible configuration;
- exact bounded authorized workload;
- effective dispatch-time `ALLOW`;
- freeze-bound and semantically validated exact upstream identities;
- explicit deterministic producer;
- explicit resource/concurrency settings.

Whether this is a bounded behavior fix within an existing interface or a new architecture/interface must be decided by the owning design process at that time. The current exhausted M2/M3 implementation authorization does not authorize R1 or Lane C to implement it now.

## Lane A

No remediation request.

The next Gate-0 action remains the already-authorized workflow step described by Lane A: author a complete revised implementation plan against the certified rev7 spec, freeze it, obtain a clean required review, and only then present that actual frozen plan for owner review.

R1 does not authorize or execute that downstream plan revision in this review.

## Required re-review boundary

- Lane A requires no correction generation from R1.
- Lane C requires no correction generation before synthesis if C-N1/C-N2 remain explicit.
- Lane E requires a bounded correction generation closing RR-E1 and RR-E2.
- Freeze the corrected Lane-E head and perform a fresh cold review of those corrections before accepting Lane E into portfolio synthesis.


---

## Targeted closure status — Lane E corrected head `1e46352b...`

R1 targeted re-review at
`docs/agent-runs/run-20260922-chatgpt-first-remaining-work-execution-v1/reviews/lane-e-targeted-rereview.md`
finds:

- `RR-E1 / E-B1 = CLOSED`.
  The correction's `ffmpeg-portable-provenance.md` satisfies the bounded-provenance acceptance test through a fresh, explicitly labeled `BOUNDED_REPLAY`. R1 independently reproduced the same common-source SHA-256, raw source-probe SHA-256, both output-probe SHA-256 values and the 1-vs-10 timing result.
- `RR-E2 / E-B2 = CLOSED`.
  The corrected Mac bundle is allowlist-based and privacy-minimal, excludes unique device identifiers and generic raw signing identity, scopes filesystem/Python evidence, and records retained-artifact sensitivity/sanitization.

No further Lane-E blocker remediation is requested by R1.

The original RR-E1/RR-E2 text above remains preserved as the historical acceptance contract that the corrected head was tested against.
