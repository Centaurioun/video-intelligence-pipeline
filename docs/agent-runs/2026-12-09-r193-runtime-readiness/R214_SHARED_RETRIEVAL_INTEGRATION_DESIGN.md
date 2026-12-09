# R214 — Versioned Direct-Modality Retrieval Integration

## Decision

Accept the R213 direct-modality embedding result as experimental evidence and carry it into the existing shared retrieval architecture as a distinct, explicitly versioned candidate. Preserve the P1.3 profile pair and both historical fingerprints unchanged. Do not maintain a parallel retrieval implementation, mutate the historical loader behavior under its existing IDs, or change model/backend.

Candidate identifiers proposed by the Principal Architect:

```text
vip07-real-eg2-point-direct-modality-v2
vip07-real-eg2-video-direct-modality-v2
```

A repository search at the R214 base found no existing collision for these IDs. Freeze them only in the implementation after confirming the full identifier family (profile, encoder contract, preprocessing, generation and receipt schemas) and their uniqueness in tests.

## Source-grounded architecture

The code already has two different paths, which must remain explicit:

1. `load_controlled_local_eg2_runtime()` loads one physical SentenceTransformer and constructs POINT and VIDEO_WINDOW runtimes from `_build_real_eg2_profiles()`. `run_bounded_eg2_qualification()` uses this controlled loader directly, then exercises text/image/video embeddings and provisional POINT/VIDEO_WINDOW persistence and retrieval.
2. `load_real_eg2_session_bundle()` is the ordinary serving path. It reads and digest-checks a qualification receipt, reconstructs the expected historical POINT/VIDEO_WINDOW pair, runs fail-closed admission **before** loading weights, then caches one model load in `trusted_discovery_context.py` for the two runtime capabilities.

The first path is the non-circular place to qualify a new profile. R214 should add a distinct candidate pre-call binding, verify it before the controlled qualification loader invokes the model, create the two versioned runtime profiles, and run only bounded synthetic provisional indexing/retrieval. The provisional result is evidence for later normal admission; it does not grant normal index admission or serving. Keep `load_real_eg2_session_bundle()` receipt-gated for ordinary serving and extend it to resolve the versioned candidate only after it validates the matching trusted binding and qualification receipt.

No qualification receipt is required to construct the *provisional qualification-only* runtime because the exact candidate pre-call binding authorizes that one synthetic qualification attempt. The same attempt uses a one-load bundle for POINT and VIDEO_WINDOW, builds the expected synthetic index identities from the profiles before model invocation, and records the output qualification receipt. That receipt is then checked against the pre-call binding and the expected profile and index identities. Normal serving remains a separate, receipt-first startup that can load the same versioned representation in one process-local bundle. No synthetic receipt is promoted to real-media or production authority.

## Versioned identity and compatibility

Keep `RealEG2Profile` and its current canonical fingerprint payload intact for the existing P1.3 profile IDs. Add an optional, versioned direct-modality identity block that is absent for legacy instances and included in the fingerprint only for the new profiles. This preserves historical serialized inputs and fingerprints while making accidental compatibility with the new representation fail closed.

The new POINT and VIDEO_WINDOW profiles must bind, at minimum:

- Representation/profile ID, versioned encoder contract, capability kind and preprocessing policy.
- Pinned model revision, complete model inventory commitment, and weight digest.
- Processor identity/digest, tokenizer identity plus the exact tokenizer artifact commitments, and effective modality-configuration digest (including the instance-local omission of `message`).
- Retrieval query prompt name/text/task, direct image/video routing, video grouping and ordered-frame policy, pooling behavior, output dimension/dtype and float32 L2 normalization.
- Exact V2 runtime lock digest and complete package-version set; lexical interpreter path, environment prefix and executable digest for each execution binding.
- Encoder implementation identity and candidate source commit/tree plus the relevant source digests; exact processor and tokenizer implementation source identities used by the pinned runtime.
- Existing sampling, window-construction, stream-selection and source-PTS/timebase policies for VIDEO_WINDOW.

Use the shared runtime's stricter `1e-6` output normalization tolerance for the new profiles. R213 used `1e-5` in its isolated experimental validator; its measured output norms were near 1.0, but that looser experimental tolerance cannot be carried into shared retrieval admission.

Keep the pre-call run binding separate from profile fingerprints to avoid a circular identity. The binding should commit to the two profile fingerprints, the trusted runtime/model/source identity, explicit synthetic-only authority and resource policy, campaign/run identity, and the expected POINT and VIDEO_WINDOW generation/revision/space identities and configuration digests. Compute those generation identities from the profiles before inference, then include the binding digest in the qualification receipt and index/admission evidence. Do not include the binding digest in a profile fingerprint whose value is itself an input to the generation identity.

The binding must be validated from an explicit trusted startup/qualification input, with a canonical digest, before the single model load. Ambient environment variables or user request fields cannot supply or override its model, representation, runtime, source-code, index-generation or authority values. An R213 experimental receipt alone is not a trusted pre-call binding or a normal qualification receipt.

## Shared call path and evidence

Use the existing shared runtime, qualification session, persistence and admission code. POINT uses the versioned POINT profile for text query and image indexing. VIDEO_WINDOW uses the versioned VIDEO_WINDOW profile for video encoding and for the text query vector at `search_admitted_video()`. Both capability wrappers share the same physical model load; their distinct profile fingerprints keep vectors/indexes separated.

Preserve existing pre-load checks, authority token, runtime type checks, test-double refusal, exact profile/receipt digest comparison, generation identity checks and synthetic-vs-real qualification mode checks. Add a versioned dispatch branch in loader/startup/CLI resolution; do not replace the historical profile builder or make the new profile an implicit default.

At the model-entry observation boundary, compute immutable CPU-side tensor commitments immediately from the observed arguments, before returning control to the model. Preserve argument names, shapes, dtype, frame grouping and ordered row digests. Test a backbone that mutates an input tensor after entry and prove the recorded entry commitment remains unchanged. Continue to label this evidence `model_entry_arguments`; internal model-layer consumption remains `NOT_OBSERVED` unless a separate valid measurement establishes it.

Use existing `video_persistence.py` provisional publication and qualified retrieval paths for synthetic qualification. Expected generation/revision/space identities and trusted binding digests must agree before provisional writes. Keep source-native integer PTS and rational timebase in VIDEO_WINDOW records. Do not change immutable source or historical indexes.

## Acceptance boundary and retained R191 blockers

The R214 synthetic qualification proves that the versioned candidate can be constructed, index and retrieve across its declared POINT and VIDEO_WINDOW profiles under its exact trusted binding. It does not prove ballet-moment usefulness, distinguish a pirouette from an arabesque, or qualify the real query “Sahnenin ortasında piruet yapan balerini bul.” A synthetic Turkish text query can establish execution-path coverage only; relevance must remain `NOT_OBSERVED`.

The integration should make a future trusted Text→VIDEO_WINDOW evaluation identity expressible before model invocation, including representation, runtime, model/tokenizer, source-code and index-generation commitments. It does not release any R191 real-evaluation blocker: genuine query-to-source crosswalk; ordered gold judgments and candidate-pool commitments; accepted-schema compatibility; exact-source rights/consent and lineage; disjoint holdout; qualified review/adjudication; disclosure, retention and resource rules; or separate operational/run authority. No protected media, archive indexing, provider, production or Gate action is included.

## Six-Cycle Iterative Refinement

1. **Preserve the historical route.** Reusing the existing IDs was rejected because the in-memory `message` omission and V2 runtime change the encoder contract. Use distinct POINT and VIDEO_WINDOW v2 IDs and keep the legacy fingerprint serializer byte-for-byte equivalent for v1 profiles.
2. **Choose a non-circular qualification path.** Requiring a normal qualification receipt before the load that creates that receipt is circular. Use a digest-bound synthetic candidate pre-call binding for the one provisional qualification loader; keep ordinary serving receipt-first and keep provisional runtimes/indexes inadmissible outside qualification.
3. **Share one model load, retain two spaces.** A second model load per capability adds cost and drift. Reuse one physical load and shared encoder callables, but bind POINT and VIDEO_WINDOW to different profile fingerprints, generation identities, preprocessing contracts and admissions.
4. **Bind what can change behavior.** The current profile omits tokenizer, lock/package and implementation identities. Bind the exact model inventory, processor/tokenizer, effective modality config, prompt, runtime lock, interpreter, package set, code source and PTS/window policy before inference; leave upstream authenticity `NOT_ESTABLISHED` where the artifact has no prior commitment.
5. **Preserve trust and evidence boundaries.** Test-double admission, profile/receipt mixing, stale generation identities and synthetic-to-real promotion must fail closed. Model-entry commitments are captured at call entry; they do not claim internal consumption. Require the shared `1e-6` vector norm contract.
6. **Advance only to the next evidenced frontier.** First build versioned shared integration and model-free compatibility tests. Then, only under a specific Architect-issued execution identity, resource ceilings and evidence contract, allow one actual-model-load, synthetic-only POINT/VIDEO_WINDOW indexing and retrieval qualification. Real-video retrieval and ballet usefulness assessment remain separate blocked frontiers.

## Design result

Proceed to the source-grounded implementation plan in [R214 Shared Retrieval Implementation Plan](R214_SHARED_RETRIEVAL_IMPLEMENTATION_PLAN.md). The immediate implementation is one coordinated shared-contract change; independent profile/admission and trusted-identity research is complete. The plan identifies which code tasks have independent test seams and which must remain serialized around the profile/binding contract.
