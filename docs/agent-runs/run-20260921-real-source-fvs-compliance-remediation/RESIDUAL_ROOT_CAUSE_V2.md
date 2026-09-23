# Residual root cause — V2 independent-authority correction

The V1 preview chain was present, but its verifier boundary accepted producer-derived source authority. `cli._preview_real` passed the producer artifact's stream, timebase, and measured PTS values back as verifier expectations; the verifier did not reload the pinned refinement evidence or independently probe the source. Sparse/VFR intervals were also checked with the invalid `end_pts - 1` adjacency assumption. Technical QC observed stream count but not timing contradiction, and a successful receipt accepted ReviewBundle/HumanDecision digests typed into `PreviewAuthorization` without resolving those sealed artifacts.

The residual root-cause token is:

`TASK7_SCOPE_NARROWING_OVERRAN_APPROVED_SPEC_PLAN`

The V2 correction keeps the approved architecture and adds only the missing authority edges:

`sealed REAL plan + authorization + pinned evidence + fresh source probe -> independent verifier -> measured technical QC -> loader-validated preview receipt`

Generated-fixture tests reproduce the former self-reference and now prove source revision, stream, timebase, sparse PTS, evidence digest, output timing, full public CLI execution, and upstream lifecycle revalidation. No real media, provider activity, model download, or production/export operation is used.
