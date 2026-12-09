# R213 Evidence Closure Receipt

**Disposition:** `READY_FOR_R213_EXPERIMENTAL_REPRESENTATION_REVIEW`

R213's eight pre-invocation gates were verified. The single conditional attempt completed on the pinned local model and V2 runtime: one model load, four accounted input units, finite normalized text/image/video embeddings, and exact four-row correspondence between expected video preprocessing and the video model-entry arguments. All six resource ceilings were respected. The output is synthetic experimental evidence only; it does not qualify retrieval quality, real-world use, production, or internal model-layer consumption (`NOT_OBSERVED`). No fifth load is authorized by R213.

- Candidate: `4c15282aba6086ace2ddfc968b9af3d2d40dcb02` (tree `680aa43f2fdabe1f3e6ca50ae53e066122a74400`), signed and directly confirmed on the execution branch remote before invocation.
- Attempt: `vip07-r213-eg2-direct-modality-004`; model loads `1/1`; encoded input units `4/16`.
- Runtime: V2, CPython 3.13.18, exact 49-package set, MPS/bfloat16, lock SHA `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`.
- Immutable attempt identity SHA-256: `a519cb1e94bf98c66992ba7de2d1458b9cb43f5a572ea974597fc1b521bc1a0e`.
- Raw receipt SHA-256: `23b1467b24ea3d80a3e3c8aa8f53bc2d22754a05e9528ca3f54638f2a63329f6`.
- Focused tests: 15 passed. Workspace verifier: passed with one skipped/not-observed external reference integrity check; development source authorization remains `DISABLED_BY_OWNER`.
- Full evidence and limitations: [R213 Evidence Closure Report](R213_EVIDENCE_CLOSURE_REPORT.md).
