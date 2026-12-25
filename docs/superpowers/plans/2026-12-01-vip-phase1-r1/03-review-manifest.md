# VIP Phase 1 — R1 review manifest and Architect publication receipt

**Date:** 2026-12-01  
**Decision:** VIP-P1-ADR-005 — Phase 1 ACCEPTED_WITH_LIMITATIONS; architecture APPROVED.  
**Owner authorization:** alternative Architect-side documentation publication on an isolated branch; no canonical main merge.  
**Source:** sanitized R1 manifest and actual reviewed documents in the [Architect coordination conversation](https://chatgpt.com/g/g-p-6aa5998f50548191bfb2bdbfdea57bda-video-intelligence-pipeline/c/6b0dffff-0618-83eb-932c-88c42aa0bcb2). This is an Architect-authored publication derivative, not a byte-identical copy of the original local manifest.

## Accepted immutable documents

| Document | SHA-256 of accepted R1 bytes | Independently matched Git blob |
|---|---|---|
| [01-reconciliation.md](./01-reconciliation.md) | 85d41985a4b38ac273acf8e216bd634762a0107a2d3f622a40f0e415c52cd113 | 43cf37b1b36e96ad082f8c69830e82986b5e44e9 |
| [02-implementation-plan.md](./02-implementation-plan.md) | f421c06e2a686b89cc668d9229f8f9d15434783e9902ed6d4a8c9ecc693e9795 | dfde7080b6f6f17425d41c04345ef5a40f8bc462 |

The Architect reconstructed the transmitted inventory from the prior attachment and the exact R1 changes, and independently computed its SHA-256; it matched the reported R1 digest. The plan attachment also matched its reported SHA-256. Both Git blob identities were then verified by independent remote fetch at commit f193f3b2c536b46247d0aae803b060bd3b43a066. The documents' internal historical pending-publication language is preserved byte-for-byte; this receipt supplies the superseding terminal disposition.

The Codex-reported sanitized review-manifest digest was 4c9a08fdd75b6df5be4533674159e3864a2008fb13deaf0cdeabb5aa9f58e4ee. Its original bytes were not available for independent verification. The private-path original manifest remains NOT_OBSERVED and is not published.

## Bases

- Canonical VIP main: 3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d.
- EG2/MediaPipe spike main: 78a34995af8521955924200ae314b7d474107b02.
- Video Hub reference: 0340da6366b0c7d6309d7df08338e1abfa5e4b16.

## R1 remediation closure

F01 shared discovery contract; F02 executable task precision; F03 block-level authorization; F04 independent visual deliverables; F05 deterministic terminology, fusion and optional AI separation; F06 pre-measurement quality decision rule; F07 product capability mapping: all accepted for planning under ADR-005.

## Binding implementation clarifications (ADR-005)

- Trusted internal execution context must supply required generation attestation and propagate it along the compatible query path.
- Metadata filters constrain eligibility before top-k selection, not after truncation.
- Similar retrieval requires a typed reference-based input and explicit representation compatibility before T2c implementation.
- Distinguish global availability from candidate-specific source, preview and evidence availability.
- Extend independent MCP access to approved discovery capabilities as delivered; GUI alone is not MCP coverage.
- Freeze unresolved signatures, responsibilities, fixtures and commands in bounded implementation briefs before coding. No R2 master plan required.

## Evidence and operational limitations

The planning candidate is not a runtime certification. Phase 1 ran no implementation tests, inference, provider execution or archive processing. Model/index/runtime compatibility, actual retrieval quality and archive-scale performance remain NOT_OBSERVED. Local checkout equivalence is MATCH_NOT_ESTABLISHED. The affected Codex Git lane remains suspended under ADR-001; this explicitly authorized remote connector publication does not lift that restriction. No source data, local paths, credentials, private derived artifacts, or original manifest are included. No canonical main merge, production or Gate promotion is authorized by this receipt. The plan alone grants no implementation or operational execution; subsequent Owner block authorization controls.
