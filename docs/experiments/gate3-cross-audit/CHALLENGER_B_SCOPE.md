# Gate 3 Cross-Audit — Challenger B Scope

**Role:** independent targeted challenger, not a second Gate-3 implementer  
**Writable branch:** `experiment/gate3-challenger-b-v1`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Branch setup commit observed before work:** `8bd703977fe3f0d96b7fd16f0d579eeadca7c2b0`  
**Planning authority:** `planning/gate3-sandbox-cross-audit-v1`  
**Gate-3 maturity:** `M1_CONTRACTED` — unchanged

## Sealed-independence statement

Before the first Candidate B freeze, this challenger did **not** inspect:

- `experiment/gate3-builder-a-reuse-v1`;
- Builder A reports;
- Master Auditor reports; or
- Cold Auditor reports.

The challenger read only the common/frozen authority, planning packet, canonical contracts, Gate-3 design/plan, and the targeted certified residual packet permitted by the role assignment. No other branch or ref is writable from this role.

## Targeted question

Can a small independent implementation make the load-bearing residuals fail closed without reopening T1–T11 or duplicating the 38-task Gate-3 implementation?

The challenger therefore concentrates on five seams:

1. **B2 named-byte remeasurement and discriminating-VFR authority.** The decisive VFR verdict must be re-derived from the named container bytes, never accepted from caller-authored strings or a renamed authority channel.
2. **Exact B2 adversarial verification.** Preserve the exact defeat cases: tampered VFR strings with real digests, expected classifications over wrong bytes, invented digests, absent paths, honest-chain success, and a mandatory fixture-discriminator check.
3. **M-8 dependency-safe ingress constraints.** Reject malformed constrained fields deterministically, including the six reproduced mutations, without requiring a Task-15-time schema dependency and without raising `TypeError`.
4. **Receipt/verifier/source/stream binding.** A receipt must bind the subject, named source digest, verifier entry-point distinctness, agreement, and measured `stream_index`; self-asserted independence is insufficient.
5. **Run-manifest durability.** Run-manifest bytes must actually be persisted, content-addressed, and included in the explicit durable-artifact staging set.

## Deliberate non-scope

This branch does **not**:

- implement the full Gate-3 Tasks 1–38;
- reopen or reinterpret T1–T11;
- create a competing full `src/gate3` implementation;
- modify canonical contracts or other Gates;
- use protected/archive media;
- perform provider/cloud calls or model downloads;
- perform production editing/export/QC;
- claim a Gate-3 maturity promotion; or
- duplicate mechanical plan repairs where a second implementation would add no evidence.

Accordingly, Task-6 block labelling, the `.gitignore` plan prerequisite, and other purely mechanical plan-text corrections are recorded as integration findings rather than reimplemented here. Section-2 receipt-path drift and `stream_index` binding are covered only where they intersect the challenger seams above.

## Candidate layout

The independent code lives under `src/gate3_challenger_b/` and `tests/gate3_challenger_b/`. This namespace is intentional: the output is an auditable alternative/probe surface, not a claim that the canonical Gate-3 implementation has been materialized.

Targeted modules:

- `measurement.py` — narrow, byte-opening ISO-BMFF timing remeasurement and T7 classification;
- `discriminating.py` — report construction plus verifier-side remeasurement and exact B2 attacks;
- `ingress.py` — M-8 constrained-field enforcement;
- `receipt.py` — receipt-side verifier/digest/subject/stream/entry-point binding;
- `runmanifest.py` — atomic persistence and explicit durable-artifact set.

The measurement parser is intentionally narrower than a production container parser. It supports the synthetic `mdhd` + `stts` timing profile needed for the challenge and **fails closed** rather than pretending to support composition offsets (`ctts`), edit-list origin mapping, or ambiguous multiple timing-bearing tracks. A selected canonical implementation must support or explicitly reject those cases under its own contract.

## Verification environment and evidence boundary

Observed in the ChatGPT execution sandbox:

- Linux x86_64;
- Python `3.13.5`;
- standard-library-only unit tests;
- no protected/archive media;
- no network/provider/model execution;
- no FFmpeg/ffprobe-dependent runtime evidence.

The target project environment recorded by the Gate-3 plan is macOS / Python 3.14.7 with FFmpeg/ffprobe 9.0.1 for later local validation. Those target-runtime claims remain **`NOT_OBSERVED` / `RUNTIME_REVALIDATION_REQUIRED`** on Candidate B.
