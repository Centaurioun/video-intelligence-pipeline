# T5: Evidence-Gated Representation Admission

**Goal:** Add a deterministic, read-only admission decision over existing semantic-space, generation, source-manifest and verified-attestation contracts.

**Authority:** Goal 02 section 11; canonical persistent index model and generation provenance; isolated candidate at base `137fb38de6527ddfda81a7fef52f3676560322a2`.

**Scope:** New decision module and synthetic unit tests only. No EG2 adoption, vector mutation, new persistence, or claim that an adapter has executed.

**Required dispositions:** verified reuse, evidence-preserving adaptation (same content and source-native timing under a distinct verified occurrence), incompatibility, insufficient evidence, and separate qualification (same embedding space but a different generation/sampling policy).

**Evidence gates:** canonical manifest digest and membership; verified generation attestation and source-hash membership; recomputed space/generation identity; verified occurrence and selected stream; integer source-native PTS and positive rational timebase. Unknown or malformed evidence fails closed.

**Verification:** tests for every disposition and missing/forged attestation, manifest membership, model/weights/processor/dimension mismatches, sampling differences, occurrence and native timing differences. Run the smallest relevant suite and compile check.

**Boundary:** The evaluator returns a decision only. It does not create a vector alias or write/activate generations; those need separate lifecycle integration and review.

**Evidence:** The six-test synthetic admission suite now builds schema-v2 generations and invokes the real `verify_generation_attestation` over content-addressed receipt/review artifacts. Coverage includes exact verified reuse, same-content occurrence adaptation, semantic-space incompatibility, sampling-policy separation, missing attestation, persisted timing mismatch, self-asserted occurrence rejection, and malformed specs. The suite passed 6 tests after this schema-v2 fixture change. The expected attestation digest remains an independently trusted input; the canonical verifier checks artifact integrity, not reviewer identity. Fixtures use synthetic identities and do not qualify an EmbeddingGemma 2 model, runtime, or vector compatibility. The evaluator returns decisions only; no vector or generation write path consumes them yet.
